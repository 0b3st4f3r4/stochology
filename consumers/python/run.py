"""Python ABI v3 reference consumer driving `vectors.kv`, AxisMask parity, step_bilateral, and ex-post separation."""

from __future__ import annotations

import argparse
from dataclasses import FrozenInstanceError, dataclass
import hashlib
from pathlib import Path
import re
import sys
import tomllib
from typing import Final

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from adapter import (
    AXIS_MASK_EPI,
    AXIS_MASK_VITAL,
    AbiError,
    AxisMask,
    BilateralCoupling,
    Core,
    DiagnosisView,
    MAX_ABS,
    StateRec,
    StepTriple,
    binding_set_within,
    encode_bilateral_coupling,
    encode_state_rec,
    find_repo_root,
    open_core,
    to_safe_number,
)

DECLARED_SKIPS: Final[frozenset[str]] = frozenset({"a10", "a11"})
_INT_RE: Final[re.Pattern[str]] = re.compile(r"^-?\d+$")
_HEAD_RE: Final[re.Pattern[str]] = re.compile(r"\b(err=-?\d+|regime=\d+|verdict=\d+)")


@dataclass(frozen=True, slots=True)
class FixtureConfig:
    """Schema, defaults, and function tags parsed from `crates/stoch-vectors/fixture.toml`."""

    columns: tuple[str, ...]
    col_index: dict[str, int]
    absent_marker: int
    fn_step: int
    fn_accept: int
    fn_diagnose: int
    fn_seal: int
    default_n_eff: int
    default_defect: int
    default_accept_threshold: int
    default_band_width: int
    default_budget_limit: int
    default_budget_elapsed: int


@dataclass(frozen=True, slots=True)
class FixtureRow:
    """Single parsed row from `crates/stoch-core/vectors.kv`."""

    row_id: str
    values: tuple[int, ...]


def load_fixture_config(path: Path | None = None) -> FixtureConfig:
    """Parse `crates/stoch-vectors/fixture.toml` via `tomllib`."""
    resolved = path or (find_repo_root() / "crates" / "stoch-vectors" / "fixture.toml")
    with resolved.open("rb") as handle:
        raw = tomllib.load(handle)
    schema = raw["schema"]
    functions = raw["functions"]
    defaults = raw["defaults"]
    columns = tuple(schema["columns"])
    col_index = {name: idx for idx, name in enumerate(columns)}
    return FixtureConfig(
        columns=columns,
        col_index=col_index,
        absent_marker=int(schema["absent"]),
        fn_step=int(functions["step"]),
        fn_accept=int(functions["accept"]),
        fn_diagnose=int(functions["diagnose"]),
        fn_seal=int(functions["seal"]),
        default_n_eff=int(defaults["n_eff"]),
        default_defect=int(defaults["defect"]),
        default_accept_threshold=int(defaults["accept_threshold"]),
        default_band_width=int(defaults["band_width"]),
        default_budget_limit=int(defaults["budget_limit"]),
        default_budget_elapsed=int(defaults["budget_elapsed"]),
    )


def parse_vectors(text: str, cfg: FixtureConfig) -> list[FixtureRow]:
    """Parse `vectors.kv` lines into `FixtureRow` records."""
    rows: list[FixtureRow] = []
    width = len(cfg.columns)
    for line_no, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        values = [cfg.absent_marker] * width
        row_id = ""
        for field in line.split(" "):
            if "=" not in field:
                raise ValueError(f"line {line_no}: {field!r} is not key=value")
            key, spelling = field.split("=", 1)
            col = cfg.col_index.get(key)
            if col is None:
                raise ValueError(f"line {line_no}: unknown key {key!r}")
            if col == 0:
                row_id = spelling
                continue
            if not _INT_RE.match(spelling):
                raise ValueError(f"line {line_no}: key {key!r} is not an integer: {spelling!r}")
            values[col] = int(spelling)
        if not row_id:
            raise ValueError(f"line {line_no}: record without an id")
        rows.append(FixtureRow(row_id=row_id, values=tuple(values)))
    return rows


def _at(row: FixtureRow, cfg: FixtureConfig, key: str) -> int:
    return row.values[cfg.col_index[key]]


def _flag(row: FixtureRow, cfg: FixtureConfig, key: str) -> int:
    return 1 if _at(row, cfg, key) == 1 else 0


def _score(value: int) -> int:
    return -1 if value < 0 else value


def _dash(value: int | None) -> str:
    return "-" if value is None or value < 0 else str(value)


def _fn_name(fn_tag: int, cfg: FixtureConfig) -> str:
    if fn_tag == cfg.fn_step:
        return "step"
    if fn_tag == cfg.fn_accept:
        return "accept"
    if fn_tag == cfg.fn_diagnose:
        return "diagnose"
    if fn_tag == cfg.fn_seal:
        return "seal"
    return f"fn={fn_tag}"


def expected_line(row: FixtureRow, cfg: FixtureConfig) -> str:
    """Format the row's canonical expected output string matching the Rust harness."""
    fn_tag = _at(row, cfg, "fn")
    error = _at(row, cfg, "expect_error")
    if error != 0:
        return f"{_fn_name(fn_tag, cfg)} err={error}"
    if fn_tag == cfg.fn_step:
        variant = _at(row, cfg, "expect_variant")
        missing = str(_at(row, cfg, "missing_slot")) if variant == 3 else "-"
        return (
            f"step regime={variant} "
            f"cause={_dash(_at(row, cfg, 'expect_cause'))} "
            f"constraint={_dash(_at(row, cfg, 'expect_constraint'))} "
            f"fraction={_dash(_at(row, cfg, 'expect_fraction'))} "
            f"missing={missing}"
        )
    if fn_tag == cfg.fn_accept:
        verdict = _at(row, cfg, "expect_verdict")
        if verdict == 0:
            return "accept verdict=0"
        if verdict == 1:
            site = _at(row, cfg, "site")
            if site <= 3:
                margin = _at(row, cfg, "m_epi")
            elif site <= 5:
                margin = _at(row, cfg, "m_vital")
            else:
                margin = _at(row, cfg, "m_gov")
            return f"accept verdict=1 site={site} margin={margin}"
        if verdict == 2:
            return (
                f"accept verdict=2 proposition={_at(row, cfg, 'proposition')} "
                f"site={_at(row, cfg, 'site')} step={_at(row, cfg, 'step_index')}"
            )
        return f"accept verdict={verdict} reason={_at(row, cfg, 'expect_reason')}"
    if fn_tag == cfg.fn_diagnose:
        absorbed = _at(row, cfg, "absorbed") == 1
        binding = _at(row, cfg, "expect_binding_axis")
        reserve = _at(row, cfg, "r")
        return (
            f"diagnose binding={'-' if binding <= 0 else binding} "
            f"absorbed={1 if absorbed else 0} "
            f"ruin={'0' if absorbed else '-'} "
            f"reserve={reserve if reserve > 0 else 0} "
            f"epi={_dash(_at(row, cfg, 'epi'))} "
            f"vital={'-' if absorbed else _dash(_at(row, cfg, 'vital'))} "
            f"gov={_dash(_at(row, cfg, 'gov'))} "
            f"basin={_dash(_at(row, cfg, 'basin'))}"
        )
    if fn_tag == cfg.fn_seal:
        return "seal sealed"
    return f"fn={fn_tag}"


def state_of(row: FixtureRow, cfg: FixtureConfig) -> StateRec:
    """Build a wire-ready `StateRec` from a parsed `vectors.kv` row."""
    fn_tag = _at(row, cfg, "fn")
    instrument = 1 if _at(row, cfg, "instrument") == 1 else 0
    if fn_tag == cfg.fn_accept:
        guard = [-1] * 7
        if _at(row, cfg, "epi") >= 1:
            guard[0] = _score(_at(row, cfg, "m_epi"))
        if _at(row, cfg, "vital") >= 1:
            guard[3] = _score(_at(row, cfg, "m_vital"))
        if _at(row, cfg, "gov") >= 1:
            guard[5] = _score(_at(row, cfg, "m_gov"))
    else:
        m_epi = _at(row, cfg, "m_epi")
        fill = 500_000 if fn_tag == cfg.fn_seal else (m_epi if m_epi > 0 else 0)
        guard = [fill] * 7

    r_val = _at(row, cfg, "r")
    site_val = _at(row, cfg, "site")
    prop_val = _at(row, cfg, "proposition")
    return StateRec(
        instrument=instrument,
        missing_slot=to_safe_number(_at(row, cfg, "missing_slot")) if instrument == 1 else 0,
        l=_at(row, cfg, "l"),
        u=_at(row, cfg, "u"),
        c=_at(row, cfg, "c"),
        b=0,
        r=(r_val if r_val > 0 else 0) if fn_tag in (cfg.fn_accept, cfg.fn_step) else r_val,
        tts=_at(row, cfg, "tts"),
        ttr_eff=_at(row, cfg, "ttr"),
        n_eff=cfg.default_n_eff,
        defect=cfg.default_defect,
        reversible=_flag(row, cfg, "reversible"),
        gov_corrupt=_flag(row, cfg, "gov_corrupt"),
        vital_floor=_flag(row, cfg, "vital_floor"),
        gov_floor=_flag(row, cfg, "gov_floor"),
        tape=0 if _at(row, cfg, "tape") == 0 else 1,
        site=to_safe_number(site_val) if site_val > 0 else 0,
        accept_threshold=cfg.default_accept_threshold,
        band_width=cfg.default_band_width,
        guard=tuple(guard),
        budget=cfg.default_budget_limit,
        elapsed=cfg.default_budget_elapsed,
        proposition=to_safe_number(prop_val) if prop_val > 0 else 0,
        step_index=to_safe_number(_at(row, cfg, "step_index")),
        lethal_omission=_flag(row, cfg, "lethal_omission"),
        reopen_sealed=_flag(row, cfg, "reopen_sealed"),
        clocks_missing=0,
        basin_unverified=_flag(row, cfg, "basin_unverified"),
    )


def inexpressible(row: FixtureRow, cfg: FixtureConfig) -> str | None:
    """Return reason if an `accept` row cannot be expressed on the 7-slot guard wire."""
    if _at(row, cfg, "fn") != cfg.fn_accept:
        return None
    axes = (
        ("epistemic", "epi", "m_epi"),
        ("vital", "vital", "m_vital"),
        ("governance", "gov", "m_gov"),
    )
    for name, count_col, margin_col in axes:
        count = _at(row, cfg, count_col)
        margin = _at(row, cfg, margin_col)
        if count > 1:
            return f"{name} count {count} > 1 is not derivable from seven readings"
        if count == 1 and margin < 0:
            return f"{name} count 1 with an absent reading: the wire derives the count from the readings"
        if count == 0 and margin >= 0:
            return f"{name} count 0 with a present reading: the wire derives the count from the readings"
    return None


def observed_line(core: Core, row: FixtureRow, cfg: FixtureConfig) -> str:
    """Drive `step`, `accept`, or `diagnose` on `core` and format the canonical output."""
    fn_tag = _at(row, cfg, "fn")
    try:
        if fn_tag in (cfg.fn_step, cfg.fn_seal):
            regime = core.step(state_of(row, cfg))
            if fn_tag == cfg.fn_seal:
                return "seal sealed"
            return (
                f"step regime={regime.tag} "
                f"cause={_dash(regime.cause)} "
                f"constraint={_dash(regime.constraint)} "
                f"fraction={_dash(regime.fraction)} "
                f"missing={_dash(regime.missing)}"
            )
        if fn_tag == cfg.fn_accept:
            verdict = core.accept(state_of(row, cfg))
            if verdict.tag == 0:
                return "accept verdict=0"
            if verdict.tag == 1:
                return f"accept verdict=1 site={verdict.site} margin={verdict.margin}"
            if verdict.tag == 2:
                return (
                    f"accept verdict=2 proposition={verdict.proposition} "
                    f"site={verdict.site} step={verdict.at_step}"
                )
            return f"accept verdict={verdict.tag} reason={verdict.reason}"
        if fn_tag == cfg.fn_diagnose:
            absorbed = _at(row, cfg, "absorbed") == 1
            r_val = _at(row, cfg, "r")
            view = core.diagnose(
                [
                    StepTriple(
                        s_epi=_score(_at(row, cfg, "epi")),
                        s_vital=_score(_at(row, cfg, "vital")),
                        s_gov=_score(_at(row, cfg, "gov")),
                        theta_basin=_score(_at(row, cfg, "basin")),
                        absorbed=1 if absorbed else 0,
                        reserve=to_safe_number(r_val) if r_val > 0 else 0,
                    )
                ]
            )
            return (
                f"diagnose binding={'-' if view.binding_axis == 0 else view.binding_axis} "
                f"absorbed={view.absorbed} "
                f"ruin={_dash(view.ruin_step)} "
                f"reserve={_dash(view.terminal_reserve)} "
                f"epi={_dash(view.s_epi)} "
                f"vital={'-' if absorbed else _dash(view.s_vital)} "
                f"gov={_dash(view.s_gov)} "
                f"basin={_dash(view.theta_basin)}"
            )
        return f"fn={fn_tag}"
    except AbiError as exc:
        if exc.abi_code == "E_CORE" and exc.core_code is not None:
            return f"{_fn_name(fn_tag, cfg)} err={exc.core_code}"
        raise


def verify_axis_mask_parity(core: Core) -> None:
    """Verify `AxisMask` and `binding_set_within` parity against Rust core semantics."""
    tied = core.diagnose([StepTriple(400_000, 400_000, 450_000, 500_000, 0, 10)])
    assert tied.binding_axis == 1
    assert tied.binding_mask == (AxisMask.EPI | AxisMask.VITAL)
    assert tied.binding_set_within(0) == tied.binding_mask
    assert tied.binding_set_within(49_999) == (AxisMask.EPI | AxisMask.VITAL)
    assert tied.binding_set_within(50_000) == (AxisMask.EPI | AxisMask.VITAL | AxisMask.GOV)
    assert tied.binding_mask.bits == (AXIS_MASK_EPI | AXIS_MASK_VITAL)

    delayed = core.diagnose(
        [
            StepTriple(400_000, 200_000, 450_000, 500_000, 0, 20),
            StepTriple(400_000, -1, 450_000, 500_000, 1, 0),
        ]
    )
    assert delayed.binding_axis == 1
    assert delayed.binding_mask == AxisMask.EPI
    assert delayed.binding_set_within(50_000) == (AxisMask.EPI | AxisMask.GOV)
    assert delayed.binding_set_within(MAX_ABS) == (AxisMask.EPI | AxisMask.GOV)
    assert not delayed.binding_set_within(MAX_ABS).contains(2)

    step0_abs = core.diagnose([StepTriple(400_000, -1, 600_000, -1, 1, 0)])
    assert step0_abs.binding_axis == 0
    assert step0_abs.binding_mask == AxisMask.NONE
    assert step0_abs.binding_set_within(100_000) == AxisMask.NONE

    empty = core.diagnose([])
    assert empty.binding_axis == 0
    assert empty.binding_mask == AxisMask.NONE
    assert binding_set_within(empty, 0) == AxisMask.NONE


def verify_ex_post_separation(core: Core) -> None:
    """Verify `DiagnosisView` is frozen with zero conversion back to `StateRec`."""
    view = core.diagnose([StepTriple(500_000, 600_000, 700_000, 800_000, 0, 10)])
    assert isinstance(view, DiagnosisView)

    try:
        view.binding_axis = 2  # type: ignore[misc]
    except FrozenInstanceError:
        pass
    else:
        raise AssertionError("DiagnosisView must be frozen")

    for forbidden_attr in ("to_state_rec", "to_state", "as_state", "into_state"):
        assert not hasattr(view, forbidden_attr), f"unexpected conversion method {forbidden_attr}"

    for fn in (core.step, core.accept, encode_state_rec):
        try:
            fn(view)  # type: ignore[arg-type]
        except AbiError as exc:
            assert exc.abi_code == "E_EX_POST_SEPARATION", f"unexpected error code {exc.abi_code}"
        else:
            raise AssertionError(f"{fn.__name__} failed to reject DiagnosisView")
    try:
        core.accept_sentence([view])  # type: ignore[list-item]
    except AbiError as exc:
        assert exc.abi_code == "E_EX_POST_SEPARATION", f"unexpected error code {exc.abi_code}"
    else:
        raise AssertionError("accept_sentence failed to reject DiagnosisView")
    coupling = BilateralCoupling(10, 20, 5, 100, 0, 0)
    for bad_call in (
        lambda: core.step_bilateral(view, StateRec(), coupling),  # type: ignore[arg-type]
        lambda: core.step_bilateral(StateRec(), view, coupling),  # type: ignore[arg-type]
        lambda: core.step_bilateral(StateRec(), StateRec(), view),  # type: ignore[arg-type]
        lambda: encode_bilateral_coupling(view),  # type: ignore[arg-type]
    ):
        try:
            bad_call()
        except AbiError as exc:
            assert exc.abi_code == "E_EX_POST_SEPARATION", f"unexpected error code {exc.abi_code}"
        else:
            raise AssertionError("step_bilateral failed to reject DiagnosisView")


def verify_initiative_and_bilateral_parity(core: Core) -> None:
    """Verify ABI v3 initiative posture guards and `step_bilateral` parity."""
    sealed_guard = (500_000,) * 7
    quar_t3 = core.step(
        StateRec(
            l=400,
            u=800,
            c=200,
            tts=11,
            ttr_eff=10,
            guard=sealed_guard,
            initiative=3,
            metis_firewall_breached=1,
        )
    )
    assert (quar_t3.tag, quar_t3.missing) == (3, 3)
    quar_t7 = core.step(
        StateRec(
            l=400,
            u=800,
            c=200,
            tts=11,
            ttr_eff=10,
            guard=sealed_guard,
            initiative=4,
            commitment_unbonded=1,
        )
    )
    assert (quar_t7.tag, quar_t7.missing) == (3, 7)

    quar_t3_none = core.step(
        StateRec(l=400, u=800, c=200, tts=11, ttr_eff=10, guard=sealed_guard, initiative=0, metis_firewall_breached=1)
    )
    assert (quar_t3_none.tag, quar_t3_none.missing) == (3, 3)
    quar_t7_none = core.step(
        StateRec(l=400, u=800, c=200, tts=11, ttr_eff=10, guard=sealed_guard, initiative=0, commitment_unbonded=1)
    )
    assert (quar_t7_none.tag, quar_t7_none.missing) == (3, 7)

    probe_a = StateRec(l=0, u=1400, c=400, tts=11, ttr_eff=10, guard=sealed_guard)
    buf_a = StateRec(l=400, u=800, c=200, tts=11, ttr_eff=10, guard=sealed_guard)
    halt_b = StateRec(l=400, u=800, c=200, tts=5, ttr_eff=10, guard=sealed_guard)

    adv = core.step_bilateral(probe_a, halt_b, BilateralCoupling(9, 10, 5, 100, 10, 10))
    assert (adv.regime_a.tag, adv.regime_a.fraction) == (1, 714_285)
    assert (adv.regime_b.tag, adv.regime_b.cause) == (4, 0)
    assert adv.basin_b_margin == 800_000 and adv.tempo_advantage_a and not adv.basin_b_breached

    chat = core.step_bilateral(buf_a, halt_b, BilateralCoupling(10, 20, 10, 100, 10, 10))
    assert (chat.regime_a.tag, chat.regime_a.constraint) == (2, 0) and chat.chattering_a

    breach = core.step_bilateral(buf_a, halt_b, BilateralCoupling(10, 20, 5, 100, 40, 60))
    assert (breach.regime_a.tag, breach.regime_a.missing) == (3, 7)
    assert breach.basin_b_breached and not breach.chattering_a and not breach.tempo_advantage_a

    chat_over_breach = core.step_bilateral(buf_a, halt_b, BilateralCoupling(10, 20, 10, 100, 40, 60))
    assert (chat_over_breach.regime_a.tag, chat_over_breach.regime_a.constraint) == (2, 0)
    assert chat_over_breach.basin_b_breached and chat_over_breach.chattering_a

    buf_a_t5 = StateRec(l=400, u=800, c=200, tts=15, ttr_eff=10, guard=sealed_guard)
    t5_over_all = core.step_bilateral(buf_a_t5, halt_b, BilateralCoupling(11, 20, 11, 100, 40, 60))
    assert (t5_over_all.regime_a.tag, t5_over_all.regime_a.missing) == (3, 5)
    assert t5_over_all.basin_b_breached and t5_over_all.chattering_a

    surv_over_all = core.step_bilateral(buf_a, halt_b, BilateralCoupling(11, 20, 11, 100, 40, 60))
    assert (surv_over_all.regime_a.tag, surv_over_all.regime_a.cause) == (4, 0)
    assert surv_over_all.basin_b_breached and surv_over_all.chattering_a


def run_consumer(vectors_path: Path | None = None, lib_path: Path | None = None) -> int:
    """Execute full 60-row parity, AxisMask parity, and ex-post separation suite."""
    root = find_repo_root()
    resolved_vectors = vectors_path or (root / "crates" / "stoch-core" / "vectors.kv")
    cfg = load_fixture_config(root / "crates" / "stoch-vectors" / "fixture.toml")
    vectors_raw = resolved_vectors.read_bytes()
    digest = hashlib.sha256(vectors_raw).hexdigest()

    with open_core(lib_path=lib_path) as core:
        module_digest = core.digest_hex()
        if module_digest != digest:
            print(
                f"fixture digest diverges: module {module_digest}, file {digest}",
                file=sys.stderr,
            )
            return 1

        rows = parse_vectors(vectors_raw.decode("utf-8"), cfg)
        skipped: list[tuple[str, str]] = []
        diverged: list[tuple[str, str, str]] = []
        compared = 0

        print(f"— consumer python: {len(rows)} rows over the cdylib, digest {digest[:12]}… —")
        for row in rows:
            reason = inexpressible(row, cfg)
            if reason is not None:
                skipped.append((row.row_id, reason))
                print(f"{row.row_id} SKIP {reason}")
                continue
            expected = expected_line(row, cfg)
            actual = observed_line(core, row, cfg)
            compared += 1
            match = _HEAD_RE.search(actual)
            head = match.group(1) if match else ("fold" if _at(row, cfg, "fn") == cfg.fn_diagnose else "seal")
            print(f"{row.row_id} {head}")
            if expected != actual:
                diverged.append((row.row_id, expected, actual))
                print(
                    f"MISMATCH {row.row_id}\n  declared: {expected}\n  returned: {actual}",
                    file=sys.stderr,
                )

        print(
            f"\n{compared} rows compared, {len(skipped)} declared inexpressible, {len(diverged)} diverging"
        )
        skipped_ids = {row_id for row_id, _ in skipped}
        lost = sorted(DECLARED_SKIPS - skipped_ids)
        grown = sorted(skipped_ids - DECLARED_SKIPS)
        if lost or grown:
            print(
                f"the set of inexpressible rows changed: now writable [{', '.join(lost)}], "
                f"newly inexpressible [{', '.join(grown)}]",
                file=sys.stderr,
            )
            return 1
        if diverged:
            return 1

        verify_axis_mask_parity(core)
        verify_ex_post_separation(core)
        verify_initiative_and_bilateral_parity(core)
        empty_v = core.accept_sentence([])
        assert (empty_v.tag, empty_v.reason) == (3, 1), f"unexpected empty accept_sentence: {empty_v}"
        print("AxisMask/binding_set_within parity: PASS")
        print("ex-post separation (DiagnosisView): PASS")
        print("initiative flags and step_bilateral parity: PASS")
        print("consumer python agrees with the normative vectors")
        return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `consumers/python/run.py`."""
    parser = argparse.ArgumentParser(description="Python ABI v3 reference consumer.")
    parser.add_argument("--vectors", type=Path, default=None, help="Path to vectors.kv")
    parser.add_argument("--lib", type=Path, default=None, help="Path to libstoch_abi.so")
    args = parser.parse_args(argv)
    return run_consumer(vectors_path=args.vectors, lib_path=args.lib)


if __name__ == "__main__":
    raise SystemExit(main())
