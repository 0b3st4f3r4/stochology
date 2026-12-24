"""Zero-dependency Python 3.12+ reference adapter for the Stochology ABI v3 cdylib."""

from __future__ import annotations

import ctypes
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import threading
import tomllib
from typing import ClassVar, Final, Sequence

ABI_KEYS: Final[tuple[str, ...]] = (
    "abi_version",
    "e_caller_contract",
    "state_rec_bytes",
    "regime_out_bytes",
    "verdict_out_bytes",
    "step_triple_bytes",
    "diagnosis_out_bytes",
    "bilateral_coupling_bytes",
    "bilateral_out_bytes",
    "digest_bytes",
    "arena_step_bytes",
    "arena_header_bytes",
    "max_steps",
)

REQUIRED_EXPORTS: Final[tuple[str, ...]] = (
    "abi_version",
    "vectors_hash",
    "step",
    "step_bilateral",
    "accept",
    "accept_sentence",
    "diagnose",
)

REGIME_NAMES: Final[tuple[str, ...]] = (
    "BufferedAction",
    "ReversibleFractionalProbe",
    "InwardAction",
    "Quarantine",
    "AlgedonicHalt",
    "NoAction",
)

VERDICT_NAMES: Final[tuple[str, ...]] = (
    "Interior",
    "Boundary",
    "Collapse",
    "Unparsable",
)

I64_MIN: Final[int] = -(1 << 63)
I64_MAX: Final[int] = (1 << 63) - 1
I32_MIN: Final[int] = -(1 << 31)
I32_MAX: Final[int] = (1 << 31) - 1
SAFE_INT_LIMIT = 9007199254740991
MAX_ABS: Final[int] = 1_000_000_000

AXIS_MASK_EPI: Final[int] = 1
AXIS_MASK_VITAL: Final[int] = 2
AXIS_MASK_GOV: Final[int] = 4

_PROT_READ_WRITE: Final[int] = 0x1 | 0x2
_MAP_PRIVATE_ANON_32BIT: Final[int] = 0x02 | 0x20 | 0x40
_MAP_PRIVATE_ANON_FIXED_NOREPLACE: Final[int] = 0x02 | 0x20 | 0x100000
_PAGE_SIZE: Final[int] = 4096
_PTR32_LIMIT: Final[int] = 0x8000_0000
_MAP_FAILED: Final[int] = (1 << (ctypes.sizeof(ctypes.c_void_p) * 8)) - 1

# Exact little-endian wire layouts matching `crates/stoch-abi/src/codec.rs`.
STATE_REC_STRUCT: Final[struct.Struct] = struct.Struct("<iiqqqqqqqqqiiiiiiqq7qqqiiiiiiiii28s")
REGIME_OUT_STRUCT: Final[struct.Struct] = struct.Struct("<qii48s")
VERDICT_OUT_STRUCT: Final[struct.Struct] = struct.Struct("<iiqqi36s")
STEP_TRIPLE_STRUCT: Final[struct.Struct] = struct.Struct("<qqqqii")
DIAGNOSIS_OUT_STRUCT: Final[struct.Struct] = struct.Struct("<iiqqqqqq")
BILATERAL_COUPLING_STRUCT: Final[struct.Struct] = struct.Struct("<qqqqqq")
BILATERAL_OUT_STRUCT: Final[struct.Struct] = struct.Struct("<ii64s64sqiii4s")


class AbiError(Exception):
    """Named refusal raised at the Python ABI boundary."""

    def __init__(self, abi_code: str, message: str, core_code: int | None = None) -> None:
        super().__init__(f"{abi_code}: {message}")
        self.abi_code = abi_code
        self.core_code = core_code


def is_strict_int(value: object) -> bool:
    """Return True only for exact Python int values (excluding bool)."""
    return isinstance(value, int) and not isinstance(value, bool)


def find_repo_root() -> Path:
    """Locate the repository root containing `crates/stoch-abi/abi.toml`."""
    env_root = os.environ.get("STOCH_REPO_ROOT")
    if env_root:
        return Path(env_root).resolve()
    here = Path(__file__).resolve().parent
    for candidate in (here, *here.parents):
        if (candidate / "crates" / "stoch-abi" / "abi.toml").is_file():
            return candidate
    cwd = Path.cwd().resolve()
    for candidate in (cwd, *cwd.parents):
        if (candidate / "crates" / "stoch-abi" / "abi.toml").is_file():
            return candidate
    return here.parent.parent


def load_abi_config(path: Path | None = None) -> dict[str, int]:
    """Load and validate `[abi]` constants from `crates/stoch-abi/abi.toml`."""
    resolved = path or Path(
        os.environ.get("STOCH_ABI_PATH") or find_repo_root() / "crates" / "stoch-abi" / "abi.toml"
    )
    with resolved.open("rb") as handle:
        parsed = tomllib.load(handle)
    abi_table = parsed.get("abi")
    if not isinstance(abi_table, dict):
        raise AbiError("E_ABI_VERSION", f"missing [abi] section in {resolved}")

    out: dict[str, int] = {}
    for key in ABI_KEYS:
        val = abi_table.get(key)
        if not is_strict_int(val):
            raise AbiError("E_ABI_VERSION", f"abi.toml missing integer key [abi].{key}")
        out[key] = int(val)

    min_header = (
        out["state_rec_bytes"]
        + out["regime_out_bytes"]
        + out["verdict_out_bytes"]
        + out["diagnosis_out_bytes"]
        + out["digest_bytes"]
    )
    if (
        out["digest_bytes"] <= 0
        or out["max_steps"] < 0
        or out["arena_header_bytes"] < min_header
        or out["arena_step_bytes"] < out["state_rec_bytes"] + out["regime_out_bytes"]
    ):
        raise AbiError("E_ARENA_OVERFLOW", "abi.toml declares inconsistent layout dimensions")

    expected_sizes = (
        ("state_rec_bytes", STATE_REC_STRUCT.size),
        ("regime_out_bytes", REGIME_OUT_STRUCT.size),
        ("verdict_out_bytes", VERDICT_OUT_STRUCT.size),
        ("step_triple_bytes", STEP_TRIPLE_STRUCT.size),
        ("diagnosis_out_bytes", DIAGNOSIS_OUT_STRUCT.size),
        ("bilateral_coupling_bytes", BILATERAL_COUPLING_STRUCT.size),
        ("bilateral_out_bytes", BILATERAL_OUT_STRUCT.size),
    )
    for key, struct_size in expected_sizes:
        if out[key] != struct_size:
            raise AbiError(
                "E_ARENA_OVERFLOW",
                f"abi.toml {key}={out[key]} disagrees with wire struct size {struct_size}",
            )
    return out


_CFG: Final[dict[str, int]] = load_abi_config()
ABI_VERSION: Final[int] = _CFG["abi_version"]
E_CALLER_CONTRACT: Final[int] = _CFG["e_caller_contract"]
STATE_REC_BYTES: Final[int] = _CFG["state_rec_bytes"]
REGIME_OUT_BYTES: Final[int] = _CFG["regime_out_bytes"]
VERDICT_OUT_BYTES: Final[int] = _CFG["verdict_out_bytes"]
STEP_TRIPLE_BYTES: Final[int] = _CFG["step_triple_bytes"]
DIAGNOSIS_OUT_BYTES: Final[int] = _CFG["diagnosis_out_bytes"]
BILATERAL_COUPLING_BYTES: Final[int] = _CFG["bilateral_coupling_bytes"]
BILATERAL_OUT_BYTES: Final[int] = _CFG["bilateral_out_bytes"]
DIGEST_BYTES: Final[int] = _CFG["digest_bytes"]
ARENA_STEP_BYTES: Final[int] = _CFG["arena_step_bytes"]
ARENA_HEADER_BYTES: Final[int] = _CFG["arena_header_bytes"]
MAX_STEPS: Final[int] = _CFG["max_steps"]

_REGIME_OUT_AT: Final[int] = STATE_REC_BYTES
_VERDICT_OUT_AT: Final[int] = _REGIME_OUT_AT + REGIME_OUT_BYTES
_DIAGNOSIS_OUT_AT: Final[int] = _VERDICT_OUT_AT + VERDICT_OUT_BYTES
_DIGEST_AT: Final[int] = _DIAGNOSIS_OUT_AT + DIAGNOSIS_OUT_BYTES


def to_safe_number(value: int) -> int:
    """Validate an integer fits within the exact 53-bit IEEE-754 integer domain."""
    if not is_strict_int(value):
        raise AbiError("E_INT_REQUIRED", f"expected int, got {type(value).__name__}")
    limit = SAFE_INT_LIMIT
    if value > limit or value < -limit:
        raise AbiError(
            "E_SAFE_INT_PRECISION",
            f"{value} exceeds exact 53-bit integer limit ±{limit}",
        )
    return value


def check_i64(value: int, field: str) -> int:
    """Validate a strict signed 64-bit integer field."""
    if not is_strict_int(value):
        raise AbiError("E_INT_REQUIRED", f"{field} must be an int, got {type(value).__name__}")
    if value < I64_MIN or value > I64_MAX:
        raise AbiError("E_INT64_RANGE", f"{field} value {value} is outside signed i64 bounds")
    return value


def check_i32(value: int, field: str) -> int:
    """Validate a strict signed 32-bit integer field."""
    if not is_strict_int(value):
        raise AbiError("E_INT_REQUIRED", f"{field} must be an int, got {type(value).__name__}")
    if value < I32_MIN or value > I32_MAX:
        raise AbiError("E_INT32_RANGE", f"{field} value {value} is outside signed i32 bounds")
    return value


@dataclass(frozen=True, slots=True)
class AxisMask:
    """Bitmask over the three triad axes (`1=Epistemic, 2=Vital, 4=Governance`)."""

    bits: int

    NONE: ClassVar[AxisMask]  # populated below class definition
    EPI: ClassVar[AxisMask]
    VITAL: ClassVar[AxisMask]
    GOV: ClassVar[AxisMask]

    def __post_init__(self) -> None:
        if not is_strict_int(self.bits) or self.bits < 0 or self.bits > 0b111:
            raise AbiError("E_UNKNOWN_TAG", f"axis mask bits {self.bits!r} outside 0..=7")

    @classmethod
    def empty(cls) -> AxisMask:
        """Return an empty mask with no axes marked."""
        return cls(0)

    @classmethod
    def from_bits(cls, bits: int) -> AxisMask:
        """Construct a mask from raw bits, masking to the three triad axes (`& 0b111`)."""
        if not is_strict_int(bits):
            raise AbiError("E_INT_REQUIRED", f"axis mask bits must be int, got {type(bits).__name__}")
        return cls(bits & (AXIS_MASK_EPI | AXIS_MASK_VITAL | AXIS_MASK_GOV))

    def contains(self, axis: int) -> bool:
        """Return True if axis tag (`1=epi, 2=vital, 3=gov`) is marked."""
        if axis == 1:
            bit = AXIS_MASK_EPI
        elif axis == 2:
            bit = AXIS_MASK_VITAL
        elif axis == 3:
            bit = AXIS_MASK_GOV
        else:
            raise AbiError("E_UNKNOWN_TAG", f"axis tag {axis} is outside 1..=3")
        return (self.bits & bit) != 0

    def count(self) -> int:
        """Return number of marked axes (`0..=3`)."""
        return self.bits.bit_count()

    def is_empty(self) -> bool:
        """Return True when no axis is marked."""
        return self.bits == 0

    def is_tied(self) -> bool:
        """Return True when two or more axes are marked."""
        return self.count() > 1

    def __or__(self, other: AxisMask | int) -> AxisMask:
        if isinstance(other, AxisMask):
            return AxisMask(self.bits | other.bits)
        if is_strict_int(other):
            return AxisMask.from_bits(self.bits | other)
        return NotImplemented

    def __and__(self, other: AxisMask | int) -> AxisMask:
        if isinstance(other, AxisMask):
            return AxisMask(self.bits & other.bits)
        if is_strict_int(other):
            return AxisMask.from_bits(self.bits & other)
        return NotImplemented

    def __int__(self) -> int:
        return self.bits


AxisMask.NONE = AxisMask(0)
AxisMask.EPI = AxisMask(AXIS_MASK_EPI)
AxisMask.VITAL = AxisMask(AXIS_MASK_VITAL)
AxisMask.GOV = AxisMask(AXIS_MASK_GOV)


@dataclass(frozen=True, slots=True)
class StateRec:
    """Wire `StateRec` (`256B`, 8-byte aligned) passed to `step` and `accept`."""

    instrument: int = 0
    missing_slot: int = 0
    l: int = 0  # noqa: E741
    u: int = 0
    c: int = 0
    b: int = 0
    r: int = 0
    tts: int = 0
    ttr_eff: int = 0
    n_eff: int = 1000
    defect: int = 0
    reversible: int = 1
    gov_corrupt: int = 0
    vital_floor: int = 0
    gov_floor: int = 0
    tape: int = 1
    site: int = 0
    accept_threshold: int = 100_000
    band_width: int = 50_000
    guard: Sequence[int] = (-1, -1, -1, -1, -1, -1, -1)
    budget: int = 1000
    elapsed: int = 10
    proposition: int = 0
    step_index: int = -1
    lethal_omission: int = 0
    reopen_sealed: int = 0
    clocks_missing: int = 0
    basin_unverified: int = 0
    initiative: int = 0
    metis_firewall_breached: int = 0
    commitment_unbonded: int = 0


@dataclass(frozen=True, slots=True)
class BilateralCoupling:
    """Wire `BilateralCouplingRec` (`48B`, 8-byte aligned) passed to `step_bilateral`."""

    tau_loop_a: int
    tau_loop_b: int
    tau_dwell_a: int
    basin_tol_b: int
    basin_load_b: int
    spillover_a_to_b: int


@dataclass(frozen=True, slots=True)
class BilateralOutcome:
    """Decoded `step_bilateral` result and `BilateralOut` (`160B`) payload."""

    regime_a: Regime
    regime_b: Regime
    basin_b_margin: int
    tempo_advantage_a: bool
    basin_b_breached: bool
    chattering_a: bool


@dataclass(frozen=True, slots=True)
class StepTriple:
    """Wire `StepTriple` (`40B`, 8-byte aligned) passed to `diagnose`."""

    s_epi: int
    s_vital: int
    s_gov: int
    theta_basin: int
    absorbed: int
    reserve: int


@dataclass(frozen=True, slots=True)
class Regime:
    """Decoded `step` result and `RegimeOut` (`64B`) payload."""

    tag: int
    name: str
    fraction: int | None = None
    cause: int | None = None
    constraint: int | None = None
    missing: int | None = None


@dataclass(frozen=True, slots=True)
class VerdictOutWire:
    """Unpacked `VerdictOut` (`64B`) payload."""

    proposition: int
    site: int
    margin: int
    at_step: int
    reason: int


@dataclass(frozen=True, slots=True)
class Verdict:
    """Decoded `accept` result and `VerdictOut` payload."""

    tag: int
    name: str
    proposition: int
    site: int
    margin: int
    at_step: int
    reason: int


@dataclass(frozen=True, slots=True)
class DiagnosisView:
    """Frozen ex-post `diagnose` fold (`56B` `DiagnosisOut` + derived `binding_mask`).

    Strict ex-post separation: `DiagnosisView` is immutable and carries zero
    conversion path back to `StateRec`; `step` and `accept` explicitly reject it.
    """

    binding_axis: int
    binding_mask: AxisMask
    absorbed: int
    s_epi: int
    s_vital: int
    s_gov: int
    ruin_step: int
    terminal_reserve: int
    theta_basin: int

    def binding_set_within(self, fwer_band: int) -> AxisMask:
        """Return active axes within `fwer_band` of the binding minimum."""
        return binding_set_within(self, fwer_band)


def binding_set_within(diagnosis: DiagnosisView, fwer_band: int) -> AxisMask:
    """Compute active triad axes (`1=epi, 2=vital, 4=gov`) within `fwer_band` of minimum."""
    if not is_strict_int(fwer_band):
        raise AbiError("E_INT_REQUIRED", f"fwer_band must be an int, got {type(fwer_band).__name__}")
    if fwer_band < 0 or fwer_band > MAX_ABS:
        raise AbiError("E_CORE", f"fwer_band {fwer_band} is outside 0..={MAX_ABS}", -5)
    if diagnosis.binding_axis == 0 or diagnosis.ruin_step == 0:
        return AxisMask.empty()
    if diagnosis.binding_axis == 1:
        m_min = diagnosis.s_epi
    elif diagnosis.binding_axis == 2:
        m_min = diagnosis.s_vital
    elif diagnosis.binding_axis == 3:
        m_min = diagnosis.s_gov
    else:
        raise AbiError("E_UNKNOWN_TAG", f"binding_axis {diagnosis.binding_axis} is outside 0..=3")
    if m_min < 0:
        return AxisMask.empty()
    threshold = m_min + fwer_band
    bits = 0
    if 0 <= diagnosis.s_epi <= threshold:
        bits |= AXIS_MASK_EPI
    if diagnosis.absorbed == 0 and 0 <= diagnosis.s_vital <= threshold:
        bits |= AXIS_MASK_VITAL
    if 0 <= diagnosis.s_gov <= threshold:
        bits |= AXIS_MASK_GOV
    return AxisMask.from_bits(bits)


def action_set(tag: int) -> int:
    """Derive `ActionSet` (`0=External, 1=InwardOnly, 2=None`) locally from regime tag."""
    if not is_strict_int(tag) or tag < 0 or tag > 5:
        raise AbiError("E_UNKNOWN_TAG", f"regime tag {tag} is outside 0..=5")
    if tag == 5:
        return 2  # ActionSet::None
    if tag in (2, 3, 4):
        return 1  # ActionSet::InwardOnly
    return 0  # ActionSet::External


def encode_state_rec(state: StateRec) -> bytes:
    """Encode a `StateRec` into exact 256-byte little-endian wire representation."""
    if isinstance(state, DiagnosisView):
        raise AbiError(
            "E_EX_POST_SEPARATION",
            "DiagnosisView is strictly ex-post and cannot be converted into StateRec",
        )
    if not isinstance(state, StateRec):
        raise AbiError(
            "E_CALLER_CONTRACT",
            f"expected StateRec, got {type(state).__name__}",
            E_CALLER_CONTRACT,
        )
    if len(state.guard) != 7:
        raise AbiError("E_CORE", f"guard has {len(state.guard)} readings, not 7")
    guard_vals = [check_i64(val, f"guard[{idx}]") for idx, val in enumerate(state.guard)]
    return STATE_REC_STRUCT.pack(
        check_i32(state.instrument, "instrument"),
        check_i32(state.missing_slot, "missing_slot"),
        check_i64(state.l, "l"),
        check_i64(state.u, "u"),
        check_i64(state.c, "c"),
        check_i64(state.b, "b"),
        check_i64(state.r, "r"),
        check_i64(state.tts, "tts"),
        check_i64(state.ttr_eff, "ttr_eff"),
        check_i64(state.n_eff, "n_eff"),
        check_i64(state.defect, "defect"),
        check_i32(state.reversible, "reversible"),
        check_i32(state.gov_corrupt, "gov_corrupt"),
        check_i32(state.vital_floor, "vital_floor"),
        check_i32(state.gov_floor, "gov_floor"),
        check_i32(state.tape, "tape"),
        check_i32(state.site, "site"),
        check_i64(state.accept_threshold, "accept_threshold"),
        check_i64(state.band_width, "band_width"),
        *guard_vals,
        check_i64(state.budget, "budget"),
        check_i64(state.elapsed, "elapsed"),
        check_i32(state.proposition, "proposition"),
        check_i32(state.step_index, "step_index"),
        check_i32(state.lethal_omission, "lethal_omission"),
        check_i32(state.reopen_sealed, "reopen_sealed"),
        check_i32(state.clocks_missing, "clocks_missing"),
        check_i32(state.basin_unverified, "basin_unverified"),
        check_i32(state.initiative, "initiative"),
        check_i32(state.metis_firewall_breached, "metis_firewall_breached"),
        check_i32(state.commitment_unbonded, "commitment_unbonded"),
        b"\x00" * 28,
    )


def decode_state_rec(data: bytes | bytearray | memoryview) -> StateRec:
    """Decode a 256-byte wire `StateRec` buffer."""
    fields = STATE_REC_STRUCT.unpack_from(data)
    if fields[37] != b"\x00" * 28:
        raise AbiError("E_CALLER_CONTRACT", "StateRec reserved1 padding is non-zero", E_CALLER_CONTRACT)
    return StateRec(
        instrument=fields[0],
        missing_slot=fields[1],
        l=fields[2],
        u=fields[3],
        c=fields[4],
        b=fields[5],
        r=fields[6],
        tts=fields[7],
        ttr_eff=fields[8],
        n_eff=fields[9],
        defect=fields[10],
        reversible=fields[11],
        gov_corrupt=fields[12],
        vital_floor=fields[13],
        gov_floor=fields[14],
        tape=fields[15],
        site=fields[16],
        accept_threshold=fields[17],
        band_width=fields[18],
        guard=fields[19:26],
        budget=fields[26],
        elapsed=fields[27],
        proposition=fields[28],
        step_index=fields[29],
        lethal_omission=fields[30],
        reopen_sealed=fields[31],
        clocks_missing=fields[32],
        basin_unverified=fields[33],
        initiative=fields[34],
        metis_firewall_breached=fields[35],
        commitment_unbonded=fields[36],
    )


def decode_regime_out(data: bytes | bytearray | memoryview) -> tuple[int, int]:
    """Decode a 64-byte `RegimeOut` wire record into `(payload_0, payload_1)`."""
    payload_0, payload_1, _payload_2, _reserved = REGIME_OUT_STRUCT.unpack_from(data)
    return payload_0, payload_1


def decode_regime(tag: int, payload_0: int, payload_1: int) -> Regime:
    """Decode a regime tag and its payloads, refusing unknown tags or payloads."""
    if not is_strict_int(tag) or tag < 0 or tag > 5:  # regime tag gate
        raise AbiError("E_UNKNOWN_TAG", f"regime tag {tag} is outside 0..=5")
    name = REGIME_NAMES[tag]
    if tag == 1:
        return Regime(
            tag=tag,
            name=name,
            fraction=payload_0,
        )
    if tag == 2:
        if payload_1 < 0 or payload_1 > 1:
            raise AbiError("E_UNKNOWN_PAYLOAD", f"constraint {payload_1} is outside 0..=1")
        return Regime(tag=tag, name=name, constraint=payload_1)
    if tag == 3:
        if payload_1 < 1 or payload_1 > 7:
            raise AbiError("E_UNKNOWN_PAYLOAD", f"missing slot {payload_1} is outside 1..=7")
        return Regime(tag=tag, name=name, missing=payload_1)
    if tag == 4:
        if payload_1 < 0 or payload_1 > 4:
            raise AbiError("E_UNKNOWN_PAYLOAD", f"halt cause {payload_1} is outside 0..=4")
        return Regime(tag=tag, name=name, cause=payload_1)
    return Regime(tag=tag, name=name)


def decode_verdict_out(data: bytes | bytearray | memoryview) -> VerdictOutWire:
    """Decode a 64-byte `VerdictOut` wire record."""
    proposition, site, margin, at_step, reason, _reserved = VERDICT_OUT_STRUCT.unpack_from(data)
    return VerdictOutWire(
        proposition=proposition,
        site=site,
        margin=margin,
        at_step=at_step,
        reason=reason,
    )


def decode_verdict(tag: int, out: VerdictOutWire) -> Verdict:
    """Decode a verdict tag and wire payload, refusing unknown tags or reasons."""
    if not is_strict_int(tag) or tag < 0 or tag > 3:
        raise AbiError("E_UNKNOWN_TAG", f"verdict tag {tag} is outside 0..=3")
    if tag == 3:
        if out.reason < 1 or out.reason > 5:
            raise AbiError("E_UNKNOWN_PAYLOAD", f"unparsable reason {out.reason} is outside 1..=5")
    elif out.reason != 0:
        raise AbiError(
            "E_UNKNOWN_PAYLOAD",
            f"non-unparsable verdict {tag} carried reason {out.reason}",
        )
    return Verdict(
        tag=tag,
        name=VERDICT_NAMES[tag],
        proposition=out.proposition,
        site=out.site,
        margin=out.margin,
        at_step=out.at_step,
        reason=out.reason,
    )


def encode_step_triple(triple: StepTriple) -> bytes:
    """Encode a `StepTriple` into exact 40-byte little-endian wire representation."""
    return STEP_TRIPLE_STRUCT.pack(
        check_i64(triple.s_epi, "s_epi"),
        check_i64(triple.s_vital, "s_vital"),
        check_i64(triple.s_gov, "s_gov"),
        check_i64(triple.theta_basin, "theta_basin"),
        check_i32(triple.absorbed, "absorbed"),
        check_i32(triple.reserve, "reserve"),
    )


def decode_step_triple(data: bytes | bytearray | memoryview) -> StepTriple:
    """Decode a 40-byte wire `StepTriple` buffer."""
    s_epi, s_vital, s_gov, theta_basin, absorbed, reserve = STEP_TRIPLE_STRUCT.unpack_from(data)
    return StepTriple(
        s_epi=s_epi,
        s_vital=s_vital,
        s_gov=s_gov,
        theta_basin=theta_basin,
        absorbed=absorbed,
        reserve=reserve,
    )


def encode_bilateral_coupling(coupling: BilateralCoupling) -> bytes:
    """Encode a `BilateralCoupling` into exact 48-byte little-endian wire representation."""
    if isinstance(coupling, DiagnosisView):
        raise AbiError(
            "E_EX_POST_SEPARATION",
            "DiagnosisView is strictly ex-post and cannot be converted into BilateralCoupling",
        )
    if not isinstance(coupling, BilateralCoupling):
        raise AbiError(
            "E_CALLER_CONTRACT",
            f"expected BilateralCoupling, got {type(coupling).__name__}",
            E_CALLER_CONTRACT,
        )
    return BILATERAL_COUPLING_STRUCT.pack(
        check_i64(coupling.tau_loop_a, "tau_loop_a"),
        check_i64(coupling.tau_loop_b, "tau_loop_b"),
        check_i64(coupling.tau_dwell_a, "tau_dwell_a"),
        check_i64(coupling.basin_tol_b, "basin_tol_b"),
        check_i64(coupling.basin_load_b, "basin_load_b"),
        check_i64(coupling.spillover_a_to_b, "spillover_a_to_b"),
    )


def decode_bilateral_coupling(data: bytes | bytearray | memoryview) -> BilateralCoupling:
    """Decode a 48-byte wire `BilateralCouplingRec` buffer."""
    tau_loop_a, tau_loop_b, tau_dwell_a, basin_tol_b, basin_load_b, spillover_a_to_b = (
        BILATERAL_COUPLING_STRUCT.unpack_from(data)
    )
    return BilateralCoupling(
        tau_loop_a=tau_loop_a,
        tau_loop_b=tau_loop_b,
        tau_dwell_a=tau_dwell_a,
        basin_tol_b=basin_tol_b,
        basin_load_b=basin_load_b,
        spillover_a_to_b=spillover_a_to_b,
    )


def _decode_flag(value: int, field: str) -> bool:
    if not is_strict_int(value) or value not in (0, 1):
        raise AbiError(
            "E_CALLER_CONTRACT",
            f"{field} flag {value!r} must be 0 or 1",
            E_CALLER_CONTRACT,
        )
    return value == 1


def decode_bilateral_out(tag: int, data: bytes | bytearray | memoryview) -> BilateralOutcome:
    """Decode a 160-byte `BilateralOut` wire record, rejecting non-zero padding and invalid flags."""
    (
        regime_a_tag,
        regime_b_tag,
        regime_a_raw,
        regime_b_raw,
        basin_b_margin,
        tempo_advantage_a,
        basin_b_breached,
        chattering_a,
        reserved,
    ) = BILATERAL_OUT_STRUCT.unpack_from(data)
    if reserved != b"\x00" * 4:
        raise AbiError(
            "E_CALLER_CONTRACT",
            "BilateralOut reserved padding is non-zero",
            E_CALLER_CONTRACT,
        )
    if regime_a_tag != tag:
        raise AbiError(
            "E_UNKNOWN_TAG",
            f"BilateralOut regime_a_tag {regime_a_tag} disagrees with return tag {tag}",
        )
    if not is_strict_int(basin_b_margin) or basin_b_margin < 0 or basin_b_margin > 1_000_000:
        raise AbiError(
            "E_UNKNOWN_PAYLOAD",
            f"basin_b_margin {basin_b_margin!r} is outside 0..=1000000",
        )
    a_p0, a_p1 = decode_regime_out(regime_a_raw)
    b_p0, b_p1 = decode_regime_out(regime_b_raw)
    return BilateralOutcome(
        regime_a=decode_regime(regime_a_tag, a_p0, a_p1),
        regime_b=decode_regime(regime_b_tag, b_p0, b_p1),
        basin_b_margin=basin_b_margin,
        tempo_advantage_a=_decode_flag(tempo_advantage_a, "tempo_advantage_a"),
        basin_b_breached=_decode_flag(basin_b_breached, "basin_b_breached"),
        chattering_a=_decode_flag(chattering_a, "chattering_a"),
    )


def decode_diagnosis_out(data: bytes | bytearray | memoryview) -> DiagnosisView:
    """Decode a 56-byte `DiagnosisOut` wire record into a frozen `DiagnosisView`."""
    binding_axis, absorbed, s_epi, s_vital, s_gov, ruin_step, terminal_reserve, theta_basin = (
        DIAGNOSIS_OUT_STRUCT.unpack_from(data)
    )
    provisional = DiagnosisView(
        binding_axis=binding_axis,
        binding_mask=AxisMask.empty(),
        absorbed=absorbed,
        s_epi=s_epi,
        s_vital=s_vital,
        s_gov=s_gov,
        ruin_step=ruin_step,
        terminal_reserve=terminal_reserve,
        theta_basin=theta_basin,
    )
    mask = binding_set_within(provisional, 0)
    return DiagnosisView(
        binding_axis=binding_axis,
        binding_mask=mask,
        absorbed=absorbed,
        s_epi=s_epi,
        s_vital=s_vital,
        s_gov=s_gov,
        ruin_step=ruin_step,
        terminal_reserve=terminal_reserve,
        theta_basin=theta_basin,
    )


def arena_bytes(steps: int) -> int:
    """Return total bytes required for an arena holding `steps` strides."""
    if not is_strict_int(steps) or steps < 0 or steps > MAX_STEPS:
        raise AbiError("E_ARENA_OVERFLOW", f"{steps} steps is outside 0..={MAX_STEPS}")
    return ARENA_HEADER_BYTES + steps * ARENA_STEP_BYTES


def assert_base(base: int, floor: int) -> int:
    """Validate that an arena base pointer is 8-aligned, 31-bit safe, and >= `floor`."""
    if not is_strict_int(base) or not is_strict_int(floor):
        raise AbiError("E_INT_REQUIRED", "base and floor must be integers")
    if base <= 0 or base >= _PTR32_LIMIT:
        raise AbiError("E_ARENA_BASE", f"base {base:#x} is outside signed 32-bit pointer range")
    if base < floor:
        raise AbiError("E_ARENA_BASE", f"base {base} is below the floor {floor}")
    if base % 8 != 0:
        raise AbiError("E_ARENA_BASE", f"base {base} is not 8-aligned")
    return base


class _LibcMmap:
    """Minimal `libc` `mmap`/`munmap` wrapper for 31-bit-addressable native arenas."""

    def __init__(self) -> None:
        libc_name = ctypes.util.find_library("c") if hasattr(ctypes, "util") else None
        if not libc_name:
            libc_name = "libc.so.6"
        self._libc = ctypes.CDLL(libc_name, use_errno=True)
        self._libc.mmap.argtypes = [
            ctypes.c_void_p,
            ctypes.c_size_t,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_long,
        ]
        self._libc.mmap.restype = ctypes.c_void_p
        self._libc.munmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
        self._libc.munmap.restype = ctypes.c_int

    def alloc_32bit(self, size: int) -> tuple[int, int]:
        """Allocate page-rounded RW anonymous memory in `(0, 0x8000_0000)`."""
        alloc_size = ((size + _PAGE_SIZE - 1) // _PAGE_SIZE) * _PAGE_SIZE
        raw = self._libc.mmap(None, alloc_size, _PROT_READ_WRITE, _MAP_PRIVATE_ANON_32BIT, -1, 0)
        if raw is not None and raw != _MAP_FAILED and 0 < raw and raw + alloc_size <= _PTR32_LIMIT:
            return int(raw), alloc_size
        if raw is not None and raw != _MAP_FAILED:
            self._libc.munmap(ctypes.c_void_p(raw), alloc_size)
        for candidate in range(0x1000_0000, 0x7000_0000, 0x0010_0000):
            probe = self._libc.mmap(
                ctypes.c_void_p(candidate),
                alloc_size,
                _PROT_READ_WRITE,
                _MAP_PRIVATE_ANON_FIXED_NOREPLACE,
                -1,
                0,
            )
            if probe == candidate and candidate + alloc_size <= _PTR32_LIMIT:
                return candidate, alloc_size
            if probe is not None and probe != _MAP_FAILED:
                self._libc.munmap(ctypes.c_void_p(probe), alloc_size)
        raise AbiError("E_ARENA_BASE", f"failed to map {alloc_size} bytes in 31-bit address space")

    def free(self, addr: int, size: int) -> None:
        """Unmap a previously allocated arena region."""
        if addr:
            self._libc.munmap(ctypes.c_void_p(addr), size)


_LIBC: _LibcMmap | None = None
_LIBC_LOCK = threading.Lock()


def _get_libc() -> _LibcMmap:
    global _LIBC
    if _LIBC is None:
        with _LIBC_LOCK:
            if _LIBC is None:
                import ctypes.util  # noqa: F401 - ensures ctypes.util is initialized on demand

                _LIBC = _LibcMmap()
    return _LIBC


class Arena:
    """Growable 8-byte-aligned 31-bit-addressable native memory arena."""

    def __init__(self, initial_steps: int = 1) -> None:
        self._libc = _get_libc()
        self._base = 0
        self._alloc_size = 0
        self._array: ctypes.Array[ctypes.c_uint8] | None = None
        self._view: memoryview | None = None
        self.ensure(initial_steps)

    def __enter__(self) -> Arena:
        return self

    def __exit__(self, _exc_type: object, _exc: object, _tb: object) -> None:
        self.close()

    def __del__(self) -> None:
        if getattr(self, "_base", 0) or getattr(self, "_view", None) is not None:
            self.close()

    @property
    def base(self) -> int:
        """Return the base address of the current arena mapping."""
        return self._base

    @property
    def capacity_bytes(self) -> int:
        """Return allocated byte capacity of the arena mapping."""
        return self._alloc_size

    @property
    def view(self) -> memoryview:
        """Return writable `memoryview` over the live arena mapping."""
        if self._view is None:
            raise AbiError("E_CLOSED", "arena has been closed")
        return self._view

    def ensure(self, steps: int) -> int:
        """Ensure at least `arena_bytes(steps)` are available, growing if needed."""
        needed = arena_bytes(steps)
        if needed > self._alloc_size:
            new_base, new_size = self._libc.alloc_32bit(needed)
            try:
                assert_base(new_base, 1)
                new_array = (ctypes.c_uint8 * new_size).from_address(new_base)
                new_view = memoryview(new_array).cast("B")
                if self._view is not None:
                    self._view.release()
            except BaseException:
                self._libc.free(new_base, new_size)
                raise
            old_base, old_size = self._base, self._alloc_size
            self._base = new_base
            self._alloc_size = new_size
            self._array = new_array
            self._view = new_view
            if old_base:
                self._libc.free(old_base, old_size)
        return self._base

    def close(self) -> None:
        """Release the underlying native mapping."""
        if self._view is not None:
            self._view.release()
            self._view = None
        self._array = None
        if self._base:
            self._libc.free(self._base, self._alloc_size)
            self._base = 0
            self._alloc_size = 0


def default_cdylib_path(root: Path | None = None) -> Path:
    """Return the default path to `target/release/libstoch_abi.so`."""
    repo_root = root or find_repo_root()
    return repo_root / "target" / "release" / "libstoch_abi.so"


def ensure_cdylib_built(lib_path: Path | None = None) -> Path:
    """Load `libstoch_abi.so` path, building via offline Cargo if default is absent."""
    env_lib = os.environ.get("STOCH_CDYLIB_PATH")
    explicit = lib_path is not None or bool(env_lib)
    resolved = (lib_path or Path(env_lib)) if explicit else default_cdylib_path()
    if resolved.is_file():
        return resolved
    if explicit:
        raise AbiError("E_CDYLIB_LOAD", f"explicit cdylib path not found: {resolved}")

    repo_root = find_repo_root()
    env = dict(os.environ)
    if not env.get("TMPDIR"):
        fallback_tmp = Path.home() / ".cache" / "rs-tmp"
        fallback_tmp.mkdir(parents=True, exist_ok=True)
        env["TMPDIR"] = str(fallback_tmp)
    result = subprocess.run(
        ["cargo", "build", "--release", "--offline", "--locked", "-p", "stoch-abi"],
        cwd=repo_root,
        env=env,
        check=False,
    )
    if result.returncode != 0 or not resolved.is_file():
        raise AbiError("E_CDYLIB_LOAD", f"cargo build failed for {resolved}")
    return resolved


def load_cdylib(lib_path: Path | None = None) -> ctypes.CDLL:
    """Load `libstoch_abi.so`, verify exports, and configure exact C ABI signatures."""
    resolved = ensure_cdylib_built(lib_path)
    try:
        lib = ctypes.CDLL(str(resolved))
    except OSError as exc:
        raise AbiError("E_CDYLIB_LOAD", f"failed to load cdylib {resolved}: {exc}") from exc

    for name in REQUIRED_EXPORTS:
        if not hasattr(lib, name):
            raise AbiError("E_MISSING_EXPORT", f"cdylib does not export {name}")

    lib.abi_version.argtypes = []
    lib.abi_version.restype = ctypes.c_int64

    lib.vectors_hash.argtypes = [ctypes.c_int32]
    lib.vectors_hash.restype = ctypes.c_int32

    lib.step.argtypes = [ctypes.c_int32, ctypes.c_int32]
    lib.step.restype = ctypes.c_int32

    lib.step_bilateral.argtypes = [
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
    ]
    lib.step_bilateral.restype = ctypes.c_int32

    lib.accept.argtypes = [ctypes.c_int32, ctypes.c_int32]
    lib.accept.restype = ctypes.c_int32

    lib.accept_sentence.argtypes = [ctypes.c_int32, ctypes.c_int32, ctypes.c_int32]
    lib.accept_sentence.restype = ctypes.c_int32

    lib.diagnose.argtypes = [ctypes.c_int32, ctypes.c_int32, ctypes.c_int32]
    lib.diagnose.restype = ctypes.c_int32

    return lib


class Core:
    """Live ABI v3 native `cdylib` handle with strict arena and ex-post isolation."""

    def __init__(self, lib: ctypes.CDLL, version: int) -> None:
        self._lib = lib
        self._version = version
        self._arena = Arena(initial_steps=1)
        self._closed = False

    def __enter__(self) -> Core:
        return self

    def __exit__(self, _exc_type: object, _exc: object, _tb: object) -> None:
        self.close()

    def __del__(self) -> None:
        if not getattr(self, "_closed", True):
            self.close()

    @property
    def version(self) -> int:
        """Return handshake ABI version."""
        return self._version

    @property
    def base(self) -> int:
        """Return current arena base address."""
        return self._arena.base

    def _assert_open(self) -> None:
        if self._closed:
            raise AbiError("E_CLOSED", "core instance has been closed")

    def memory_bytes(self) -> int:
        """Return allocated arena byte capacity."""
        self._assert_open()
        return self._arena.capacity_bytes

    def reserve(self, steps: int) -> int:
        """Grow the arena to hold `steps` strides and return allocated byte capacity."""
        self._assert_open()
        self._arena.ensure(steps)
        return self._arena.capacity_bytes

    def export_names(self) -> tuple[str, ...]:
        """Return the required ABI symbol names verified on load."""
        self._assert_open()
        return REQUIRED_EXPORTS

    def digest(self) -> bytes:
        """Read the 32-byte fixture SHA-256 digest from `vectors_hash`."""
        self._assert_open()
        base = self._arena.ensure(1)
        digest_ptr = base + _DIGEST_AT
        status = self._lib.vectors_hash(digest_ptr)
        if status != 0:
            raise AbiError("E_CORE", f"vectors_hash refused with core code {status}", status)
        return bytes(self._arena.view[_DIGEST_AT : _DIGEST_AT + DIGEST_BYTES])

    def digest_hex(self) -> str:
        """Return lowercase 64-char hex fixture SHA-256 digest from `vectors_hash`."""
        return self.digest().hex()

    def verify_vectors_hash(self, vectors_path: Path | None = None) -> str:
        """Verify `vectors_hash` matches SHA-256 of `crates/stoch-core/vectors.kv` on disk."""
        resolved = vectors_path or Path(
            os.environ.get("STOCH_FIXTURE_PATH")
            or find_repo_root() / "crates" / "stoch-core" / "vectors.kv"
        )
        disk_hex = hashlib.sha256(resolved.read_bytes()).hexdigest()
        module_hex = self.digest_hex()
        if module_hex != disk_hex:
            raise AbiError(
                "E_DIGEST_MISMATCH",
                f"fixture digest diverges: module {module_hex}, file {disk_hex}",
            )
        return disk_hex

    def step(self, state: StateRec) -> Regime:
        """Evaluate `step` over a `StateRec` (explicitly rejecting `DiagnosisView`)."""
        self._assert_open()
        if isinstance(state, DiagnosisView):
            raise AbiError(
                "E_EX_POST_SEPARATION",
                "step cannot accept DiagnosisView (strict ex-post separation)",
            )
        encoded = encode_state_rec(state)
        base = self._arena.ensure(1)
        self._arena.view[0:STATE_REC_BYTES] = encoded
        tag = self._lib.step(base, base + _REGIME_OUT_AT)
        if tag < 0:  # step core refusal
            raise AbiError("E_CORE", f"step refused with core code {tag}", tag)
        payload_0, payload_1 = decode_regime_out(
            self._arena.view[_REGIME_OUT_AT : _REGIME_OUT_AT + REGIME_OUT_BYTES]
        )
        return decode_regime(tag, payload_0, payload_1)

    def step_bilateral(
        self,
        state_a: StateRec,
        state_b: StateRec,
        coupling: BilateralCoupling,
    ) -> BilateralOutcome:
        """Evaluate coupled `step_bilateral` over two `StateRec` inputs (rejecting `DiagnosisView`)."""
        self._assert_open()
        if isinstance(state_a, DiagnosisView):
            raise AbiError(
                "E_EX_POST_SEPARATION",
                "step_bilateral cannot accept DiagnosisView for state_a (strict ex-post separation)",
            )
        if isinstance(state_b, DiagnosisView):
            raise AbiError(
                "E_EX_POST_SEPARATION",
                "step_bilateral cannot accept DiagnosisView for state_b (strict ex-post separation)",
            )
        encoded_a = encode_state_rec(state_a)
        encoded_b = encode_state_rec(state_b)
        encoded_coupling = encode_bilateral_coupling(coupling)
        base = self._arena.ensure(3)
        rec_a_off = ARENA_HEADER_BYTES
        rec_b_off = rec_a_off + STATE_REC_BYTES
        coupling_off = rec_b_off + STATE_REC_BYTES
        out_off = coupling_off + BILATERAL_COUPLING_BYTES
        self._arena.view[rec_a_off : rec_a_off + STATE_REC_BYTES] = encoded_a
        self._arena.view[rec_b_off : rec_b_off + STATE_REC_BYTES] = encoded_b
        self._arena.view[coupling_off : coupling_off + BILATERAL_COUPLING_BYTES] = encoded_coupling
        tag = self._lib.step_bilateral(
            base + rec_a_off,
            base + rec_b_off,
            base + coupling_off,
            base + out_off,
        )
        if tag < 0:  # step_bilateral core refusal
            raise AbiError("E_CORE", f"step_bilateral refused with core code {tag}", tag)
        return decode_bilateral_out(
            tag,
            self._arena.view[out_off : out_off + BILATERAL_OUT_BYTES],
        )

    def accept(self, state: StateRec) -> Verdict:
        """Evaluate `accept` over a `StateRec` (explicitly rejecting `DiagnosisView`)."""
        self._assert_open()
        if isinstance(state, DiagnosisView):
            raise AbiError(
                "E_EX_POST_SEPARATION",
                "accept cannot accept DiagnosisView (strict ex-post separation)",
            )
        encoded = encode_state_rec(state)
        base = self._arena.ensure(1)
        self._arena.view[0:STATE_REC_BYTES] = encoded
        tag = self._lib.accept(base, base + _VERDICT_OUT_AT)
        if tag < 0:  # accept core refusal
            raise AbiError("E_CORE", f"accept refused with core code {tag}", tag)
        out = decode_verdict_out(
            self._arena.view[_VERDICT_OUT_AT : _VERDICT_OUT_AT + VERDICT_OUT_BYTES]
        )
        return decode_verdict(tag, out)

    def accept_sentence(self, states: Sequence[StateRec]) -> Verdict:
        """Evaluate 2-pass `accept_sentence` over sequential `StateRec` steps."""
        self._assert_open()
        count = len(states)
        if count > MAX_STEPS:
            raise AbiError("E_ARENA_OVERFLOW", f"{count} steps exceeds {MAX_STEPS}")
        encoded_states: list[bytes] = []
        for state in states:
            if isinstance(state, DiagnosisView):
                raise AbiError(
                    "E_EX_POST_SEPARATION",
                    "accept_sentence cannot accept DiagnosisView (strict ex-post separation)",
                )
            encoded_states.append(encode_state_rec(state))
        base = self._arena.ensure(count)
        stride_off = ARENA_HEADER_BYTES
        for idx, encoded in enumerate(encoded_states):
            offset = stride_off + idx * STATE_REC_BYTES
            self._arena.view[offset : offset + STATE_REC_BYTES] = encoded
        tag = self._lib.accept_sentence(base + stride_off, count, base + _VERDICT_OUT_AT)
        if tag < 0:  # accept_sentence core refusal
            raise AbiError("E_CORE", f"accept_sentence refused with core code {tag}", tag)
        out = decode_verdict_out(
            self._arena.view[_VERDICT_OUT_AT : _VERDICT_OUT_AT + VERDICT_OUT_BYTES]
        )
        return decode_verdict(tag, out)

    def diagnose(self, triples: Sequence[StepTriple]) -> DiagnosisView:
        """Fold a finished trajectory of `StepTriple` records into a frozen `DiagnosisView`."""
        self._assert_open()
        count = len(triples)
        if count > MAX_STEPS:
            raise AbiError("E_ARENA_OVERFLOW", f"{count} steps exceeds {MAX_STEPS}")
        base = self._arena.ensure(count)
        stride_off = ARENA_HEADER_BYTES
        for idx, triple in enumerate(triples):
            offset = stride_off + idx * STEP_TRIPLE_BYTES
            self._arena.view[offset : offset + STEP_TRIPLE_BYTES] = encode_step_triple(triple)
        status = self._lib.diagnose(base + stride_off, count, base + _DIAGNOSIS_OUT_AT)
        if status != 0:
            raise AbiError("E_CORE", f"diagnose refused with core code {status}", status)
        return decode_diagnosis_out(
            self._arena.view[_DIAGNOSIS_OUT_AT : _DIAGNOSIS_OUT_AT + DIAGNOSIS_OUT_BYTES]
        )

    def close(self) -> None:
        """Release the arena and mark this `Core` handle closed."""
        if not self._closed:
            self._closed = True
            self._arena.close()


def open_core(
    lib_path: Path | None = None,
    expected_version: int = ABI_VERSION,
) -> Core:
    """Open `libstoch_abi.so`, verify `abi_version()`, and return a live `Core`."""
    lib = load_cdylib(lib_path)
    version = int(lib.abi_version())
    if version != expected_version:
        raise AbiError(
            "E_ABI_VERSION",
            f"cdylib speaks ABI {version}, this adapter speaks {expected_version}",
        )
    return Core(lib, version)
