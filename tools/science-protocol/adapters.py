"""External anti-pseudoscience adapters (Layers 0-2) for Stochology Tier-E cells.

This module lives strictly outside ``book-src/`` (``AGENTS.md`` §IV) and provides
pure Python 3.12 standard-library implementations of:
- Layer 0 discrete anti-pseudoscience gates (``evaluate_layer0_gate``)
- Layer 1 native unaggregated fallback without OLC (``evaluate_without_olc``)
- Layer 2 strictly increasing charts into ``[0, 1]`` (``BoundedLinearChart``,
  ``UnboundedRationalChart``) and exact integer-scaled FWER ``AxisMask``
  computation (``binding_set_within_fwer``) aligned bit-for-bit with ``stoch-core``
- Non-commutative ``PreSealManifest`` rejecting silent speciation defaults
- Safe Leiden bracket masking wrapper (``mask_leiden_brackets``) for epigraphy
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from enum import Enum, IntFlag
from fractions import Fraction
import hashlib
import json
import math
import re
from typing import Any, Literal

SCALE: int = 1_000_000
MAX_ABS: int = 1_000_000_000

EPI_BIT: int = 1
VITAL_BIT: int = 2
GOV_BIT: int = 4

ExactNum = int | Decimal | Fraction | float

CANONICAL_PREPROCESS_ORDER: tuple[str, ...] = (
    "speciation_explicit",
    "monomer_reduction",
    "precursor_isolation_check",
    "noise_floor_filter",
    "relative_intensity_filter",
    "centroid_and_deisotope",
)
_PREPROCESS_RANK: dict[str, int] = {
    step: idx for idx, step in enumerate(CANONICAL_PREPROCESS_ORDER)
}

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_ADDUCT_RE = re.compile(r"^\[(?:\d*M)(?:[+-][A-Za-z0-9]+)+\][+-]?\d*[+-]?$")
_FORBIDDEN_DEFAULT_TOKENS = frozenset({"", "default", "auto", "unknown", "none", "null", "na", "n/a"})
_UNKNOWN_LACUNA_TOKEN_RE = re.compile(r"(?:\.\.\.|…|--+|#|vac\.?|ca?\.?\s*\d+)", re.IGNORECASE)
_DOUBLE_SQUARE_RE = re.compile(r"\[\[([^\[\]]*)\]\]")
_SINGLE_SQUARE_RE = re.compile(r"\[([^\[\]]*)\]")
_PAREN_RE = re.compile(r"\(([^()]*)\)")
_ANGLE_RE = re.compile(r"<([^<>]*)>")


def _is_real_number(value: Any) -> bool:
    return isinstance(value, (int, float, Decimal, Fraction)) and not isinstance(value, bool)


def _check_finite_number(value: Any, name: str) -> ExactNum:
    if not _is_real_number(value):
        raise TypeError(f"{name} must be a real number, got {type(value).__name__}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value!r}")
    if isinstance(value, Decimal) and not value.is_finite():
        raise ValueError(f"{name} must be finite, got {value!r}")
    return value


def _to_fraction(value: Any, name: str) -> Fraction:
    num = _check_finite_number(value, name)
    if isinstance(num, Fraction):
        return num
    if isinstance(num, int):
        return Fraction(num)
    if isinstance(num, Decimal):
        return Fraction(num)
    return Fraction(num)


def _to_decimal_for_comparison(value: Any, name: str) -> Decimal:
    num = _check_finite_number(value, name)
    if isinstance(num, Decimal):
        return num
    if isinstance(num, int):
        return Decimal(num)
    if isinstance(num, float):
        try:
            return Decimal(str(num))
        except InvalidOperation as exc:
            raise ValueError(f"{name} is not a valid decimal: {value!r}") from exc
    return Decimal(num.numerator) / Decimal(num.denominator)


def _parse_iso_utc(ts: str, name: str) -> datetime:
    if not isinstance(ts, str) or not ts.strip():
        raise ValueError(f"{name} must be a non-empty ISO-8601 timestamp")
    normalized = ts.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        raise ValueError(f"{name} must include a timezone offset or 'Z'")
    return dt.astimezone(timezone.utc)


def ensure_bitemporal_order(t_ev_utc: str, t_disp_utc: str) -> None:
    """Verify bitemporal event-before-display ordering ``t_ev <= t_disp``."""
    t_ev = _parse_iso_utc(t_ev_utc, "t_ev_utc")
    t_disp = _parse_iso_utc(t_disp_utc, "t_disp_utc")
    if t_ev > t_disp:
        raise ValueError(
            f"Bitemporal violation: t_ev ({t_ev_utc}) > t_disp ({t_disp_utc})"
        )


# ---------------------------------------------------------------------------
# Layer 0: Discrete Anti-Pseudoscience Gates
# ---------------------------------------------------------------------------


class GateRoute(str, Enum):
    """Discrete routing outcomes for Layer 0 anti-pseudoscience gates."""

    CLEAR_FOR_LAYER1 = "ClearForLayer1"
    QUARANTINE_III_A = "Quarantine (Regime III-A)"
    REGIME_III_B = "Regime III-B"
    UNILATERAL_PROBE_REFUSAL = "UnilateralProbeRefusal"
    STANDPOINT_ESCALATION = "StandpointEscalation"


@dataclass(frozen=True, slots=True)
class Layer0Input:
    """Discrete and bounded domain-adapter observations checked before continuous scaling."""

    unverified_attestation: bool = False
    tampering: bool = False
    paraconsistent_both: bool = False
    clinvar_conflicting: bool = False
    is_vus: bool = False
    pi_i: int | None = None
    variant_classification: str | None = None
    string_tscore: ExactNum | None = None
    string_escore: ExactNum | None = None
    string_taxon_missing: bool = False
    s_max: ExactNum | None = None
    tau_ad: ExactNum | None = None
    extrapolated_beyond_train: bool = False
    plddt: ExactNum | None = None
    plddt_threshold: ExactNum = Decimal("50")
    schymanski_level: int | None = None
    col_map_source: str | None = None
    col_map_target: str | None = None
    col_map_incompatible: bool = False
    alphagenome_quantile: ExactNum | None = None
    alphagenome_raw_score: ExactNum | None = None
    tau_q: ExactNum = Decimal("0.99")
    delta_raw_min: ExactNum = Decimal("0.1")
    library_spectra_truncated: bool = False
    relative_score_only: bool = False
    d_rev_satisfied: bool = True
    lethal_omission_impasse: bool = False
    preseal_valid: bool = True


@dataclass(frozen=True, slots=True)
class Layer0Decision:
    """Immutable Layer 0 routing verdict; forbids Regime II on any gate failure."""

    route: GateRoute
    regime_ii_allowed: bool
    reasons: tuple[str, ...]
    quarantine_triggers: tuple[str, ...]
    refusal_triggers: tuple[str, ...]
    lethal_omission_impasse: bool
    summary: str


def _normalize_assay_token(token: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", token.strip().lower())


def evaluate_layer0_gate(record: Layer0Input | None = None, /, **kwargs: Any) -> Layer0Decision:
    """Evaluate Layer 0 discrete anti-pseudoscience gates.

    Any paraconsistent ``Both`` conflict, unverified provenance, out-of-AD sample,
    ``VUS`` (``pi_i = 1``), ``IDP pLDDT < 50``, ``Schymanski >= 3``, ``--col-map``
    assay mismatch, or ``AlphaGenome`` high-quantile/low-raw artifact strictly
    forbids ``Regime II`` (``a*_MMR > 0``) and routes to ``Quarantine (Regime III-A)``,
    ``Regime III-B``, ``UnilateralProbeRefusal``, or ``StandpointEscalation``.
    """
    if record is not None and kwargs:
        raise TypeError("Pass either a Layer0Input positional argument or keyword arguments, not both")
    inp = record if record is not None else Layer0Input(**kwargs)

    quarantine_triggers: list[str] = []
    refusal_triggers: list[str] = []

    if inp.tampering:
        quarantine_triggers.append("ACTIVE_TAMPERING")
    if inp.unverified_attestation:
        quarantine_triggers.append("UNVERIFIED_ATTESTATION")
    if not inp.preseal_valid:
        quarantine_triggers.append("INVALID_PRESEAL_MANIFEST")
    if inp.paraconsistent_both:
        quarantine_triggers.append("PARACONSISTENT_BOTH_CONFLICT")
    if inp.clinvar_conflicting:
        quarantine_triggers.append("CLINVAR_CONFLICTING_BOTH")

    if inp.string_tscore is not None:
        tscore = _to_decimal_for_comparison(inp.string_tscore, "string_tscore")
        escore = (
            Decimal("0")
            if inp.string_escore is None
            else _to_decimal_for_comparison(inp.string_escore, "string_escore")
        )
        if tscore > Decimal("0") and escore == Decimal("0"):
            quarantine_triggers.append("STRING_ASYMMETRIC_BOTH_TSCORE_WITHOUT_ESCORE")
    if inp.string_taxon_missing:
        quarantine_triggers.append("STRING_MISSING_TAXON_ID")

    norm_cls = (
        inp.variant_classification.strip().upper()
        if isinstance(inp.variant_classification, str)
        else ""
    )
    if inp.is_vus or (norm_cls == "VUS" and (inp.pi_i is None or inp.pi_i == 1)):
        refusal_triggers.append("GENOMICS_VUS_PI_1")

    if inp.s_max is not None or inp.tau_ad is not None:
        if inp.s_max is None or inp.tau_ad is None:
            raise ValueError("s_max and tau_ad must both be provided when checking Applicability Domain")
        s_max = _to_decimal_for_comparison(inp.s_max, "s_max")
        tau_ad = _to_decimal_for_comparison(inp.tau_ad, "tau_ad")
        if s_max < tau_ad:
            refusal_triggers.append("OUT_OF_AD_S_MAX_LT_TAU")

    if inp.extrapolated_beyond_train:
        refusal_triggers.append("OUT_OF_AD_EXTRAPOLATED_BEYOND_TRAIN")

    if inp.plddt is not None:
        plddt = _to_decimal_for_comparison(inp.plddt, "plddt")
        plddt_thr = _to_decimal_for_comparison(inp.plddt_threshold, "plddt_threshold")
        if plddt < plddt_thr:
            refusal_triggers.append("STRUCTURAL_IDP_PLDDT_LT_50")

    if inp.schymanski_level is not None:
        if isinstance(inp.schymanski_level, bool) or not isinstance(inp.schymanski_level, int):
            raise TypeError("schymanski_level must be an integer in 1..5")
        if not (1 <= inp.schymanski_level <= 5):
            raise ValueError(f"schymanski_level must be in 1..5, got {inp.schymanski_level}")
        if inp.schymanski_level >= 3:
            refusal_triggers.append(f"MS_SCHYMANSKI_LEVEL_{inp.schymanski_level}_GE_3")

    if inp.col_map_incompatible:
        refusal_triggers.append("CHEMISTRY_COL_MAP_INCOMPATIBLE")
    elif inp.col_map_source is not None or inp.col_map_target is not None:
        if inp.col_map_source is None or inp.col_map_target is None:
            raise ValueError("col_map_source and col_map_target must both be provided")
        if _normalize_assay_token(inp.col_map_source) != _normalize_assay_token(inp.col_map_target):
            refusal_triggers.append(
                f"CHEMISTRY_COL_MAP_MISMATCH:{inp.col_map_source}_VS_{inp.col_map_target}"
            )

    if inp.alphagenome_quantile is not None or inp.alphagenome_raw_score is not None:
        if inp.alphagenome_quantile is None or inp.alphagenome_raw_score is None:
            raise ValueError(
                "alphagenome_quantile and alphagenome_raw_score must both be provided"
            )
        q_val = _to_decimal_for_comparison(inp.alphagenome_quantile, "alphagenome_quantile")
        raw_val = _to_decimal_for_comparison(inp.alphagenome_raw_score, "alphagenome_raw_score")
        tau_q = _to_decimal_for_comparison(inp.tau_q, "tau_q")
        delta_raw_min = _to_decimal_for_comparison(inp.delta_raw_min, "delta_raw_min")
        if q_val > tau_q and abs(raw_val) < delta_raw_min:
            refusal_triggers.append("ALPHAGENOME_HIGH_QUANTILE_LOW_RAW_ARTIFACT")

    if inp.library_spectra_truncated:
        refusal_triggers.append("MS_LIBRARY_SPECTRA_TRUNCATED")
    if inp.relative_score_only:
        refusal_triggers.append("MS_INTRA_RUN_RELATIVE_SCORE_PROHIBITED")
    if not inp.d_rev_satisfied:
        refusal_triggers.append("D_REV_NOT_SATISFIED")

    all_reasons = tuple(quarantine_triggers + refusal_triggers)
    if inp.tampering:
        route = GateRoute.REGIME_III_B
        regime_ii_allowed = False
        summary = "Active tampering or alarm corruption routed to Regime III-B; Regime II forbidden."
    elif quarantine_triggers:
        route = GateRoute.QUARANTINE_III_A
        regime_ii_allowed = False
        summary = (
            "Asymmetric conflict or unverified provenance routed to Quarantine (Regime III-A); "
            "Regime II forbidden."
        )
    elif refusal_triggers:
        if inp.lethal_omission_impasse:
            route = GateRoute.STANDPOINT_ESCALATION
            summary = (
                "Non-identifiability or AD failure under lethal omission impasse routed to "
                "StandpointEscalation; Regime II forbidden."
            )
        else:
            route = GateRoute.UNILATERAL_PROBE_REFUSAL
            summary = (
                "Non-identifiability, AD failure, or metrological floor breach routed to "
                "UnilateralProbeRefusal; Regime II forbidden."
            )
        regime_ii_allowed = False
    elif inp.lethal_omission_impasse:
        route = GateRoute.STANDPOINT_ESCALATION
        regime_ii_allowed = False
        summary = "Binary lethal omission impasse routed to StandpointEscalation; Regime II forbidden."
    else:
        route = GateRoute.CLEAR_FOR_LAYER1
        regime_ii_allowed = True
        summary = "Layer 0 discrete anti-pseudoscience gates cleared."

    return Layer0Decision(
        route=route,
        regime_ii_allowed=regime_ii_allowed,
        reasons=all_reasons,
        quarantine_triggers=tuple(quarantine_triggers),
        refusal_triggers=tuple(refusal_triggers),
        lethal_omission_impasse=inp.lethal_omission_impasse,
        summary=summary,
    )


# ---------------------------------------------------------------------------
# Layer 1: Native Unaggregated Fallback Without OLC
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class NoOlcReport:
    """Layer 1 unaggregated native report when Sen's OLC does not hold."""

    olc_satisfied: Literal[False]
    argmin_forbidden: Literal[True]
    binding_axis: None
    binding_mask: int
    diagnostic_status: str
    native_ratios: dict[str, dict[str, Any]]
    notes: tuple[str, ...]


def _validate_native_reading(value: Any, name: str) -> Any:
    if value is None:
        return None
    if isinstance(value, bool):
        raise TypeError(f"{name} cannot be bool")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value!r}")
    if isinstance(value, Decimal) and not value.is_finite():
        raise ValueError(f"{name} must be finite, got {value!r}")
    return value


def evaluate_without_olc(
    epi_native: Any,
    vital_native: Any,
    gov_native: Any,
    *,
    units: Mapping[str, str] | None = None,
    notes: Iterable[str] = (),
) -> NoOlcReport:
    """Return unaggregated physical/domain ratios and forbid ``argmin`` election.

    Used whenever common ordinal comparability across the three Triad axes has
    not been established out-of-sample (Ch. 41 §5, ``Sen OLC`` fallback).
    """
    unit_map = dict(units or {})
    checked = {
        "epi": _validate_native_reading(epi_native, "epi_native"),
        "vital": _validate_native_reading(vital_native, "vital_native"),
        "gov": _validate_native_reading(gov_native, "gov_native"),
    }
    native_ratios: dict[str, dict[str, Any]] = {}
    for axis, val in checked.items():
        native_ratios[axis] = {
            "present": val is not None,
            "value": val,
            "unit": unit_map.get(axis, "native_unspecified"),
        }

    return NoOlcReport(
        olc_satisfied=False,
        argmin_forbidden=True,
        binding_axis=None,
        binding_mask=0,
        diagnostic_status="UNAGGREGATED_NATIVE_ONLY_NO_OLC",
        native_ratios=native_ratios,
        notes=tuple(notes),
    )


# ---------------------------------------------------------------------------
# Layer 2: Strictly Increasing Charts phi_a -> [0, 1] and FWER AxisMask
# ---------------------------------------------------------------------------


class BoundedLinearChart:
    """Strictly increasing piecewise-linear chart on bounded ``[0, s_max] -> [0, 1]``.

    Enforces ``phi(0) = 0``, ``phi(tau_native) = tau_unit``, ``phi(s_max) = 1``,
    and exact rational arithmetic free of floating-point saturation.
    """

    def __init__(self, s_max: ExactNum, tau_native: ExactNum, tau_unit: ExactNum) -> None:
        self.s_max = _to_fraction(s_max, "s_max")
        self.tau_native = _to_fraction(tau_native, "tau_native")
        self.tau_unit = _to_fraction(tau_unit, "tau_unit")

        if not (Fraction(0) < self.tau_native < self.s_max):
            raise ValueError("Require 0 < tau_native < s_max")
        if not (Fraction(0) < self.tau_unit < Fraction(1)):
            raise ValueError("Require 0 < tau_unit < 1")

    def evaluate(self, s: ExactNum) -> Fraction:
        """Evaluate ``phi_a(s)`` in ``[0, 1]`` using exact rational arithmetic."""
        x = _to_fraction(s, "s")
        if x < Fraction(0) or x > self.s_max:
            raise ValueError(f"s={x} outside declared bounded domain [0, {self.s_max}]")
        if x <= self.tau_native:
            return self.tau_unit * x / self.tau_native
        return self.tau_unit + (Fraction(1) - self.tau_unit) * (x - self.tau_native) / (
            self.s_max - self.tau_native
        )

    def __call__(self, s: ExactNum) -> Fraction:
        return self.evaluate(s)

    def to_scaled_int(self, s: ExactNum) -> int:
        """Convert ``phi_a(s)`` to ``stoch-core`` fixed-point millionths ``0..=1_000_000``."""
        val = self.evaluate(s)
        return (val.numerator * SCALE) // val.denominator

    def verify_strict_monotonicity(self, samples: Sequence[ExactNum]) -> bool:
        """Check anchor identities and strict monotonicity over sorted unique samples."""
        if self.evaluate(0) != Fraction(0):
            raise AssertionError("phi(0) != 0")
        if self.evaluate(self.tau_native) != self.tau_unit:
            raise AssertionError("phi(tau_native) != tau_unit")
        if self.evaluate(self.s_max) != Fraction(1):
            raise AssertionError("phi(s_max) != 1")

        pts = sorted({_to_fraction(x, "sample") for x in samples})
        if len(pts) < 2:
            raise ValueError("Need at least two distinct sample points to verify monotonicity")
        prev = self.evaluate(pts[0])
        for pt in pts[1:]:
            curr = self.evaluate(pt)
            if not (curr > prev):
                raise AssertionError(f"Non-monotonic step at {pt}: {prev} -> {curr}")
            prev = curr
        return True


class UnboundedRationalChart:
    """Strictly increasing chart on unbounded ``[0, inf) -> [0, 1)``.

    Uses a linear lower branch ``[0, tau_native]`` and a strictly concave
    rational upper branch ``tau_unit + (1 - tau_unit) * (s - tau_native) / ((s - tau_native) + scale_k)``.
    Guarantees ``phi(0) = 0``, ``phi(tau_native) = tau_unit``, strict monotonicity,
    ``phi(s) < 1`` for every finite ``s >= 0``, and ``lim_{s->inf} phi(s) = 1``.
    """

    def __init__(
        self,
        tau_native: ExactNum,
        tau_unit: ExactNum,
        scale_k: ExactNum | None = None,
    ) -> None:
        self.tau_native = _to_fraction(tau_native, "tau_native")
        self.tau_unit = _to_fraction(tau_unit, "tau_unit")

        if self.tau_native <= Fraction(0):
            raise ValueError("Require tau_native > 0")
        if not (Fraction(0) < self.tau_unit < Fraction(1)):
            raise ValueError("Require 0 < tau_unit < 1")

        if scale_k is None:
            self.scale_k = self.tau_native * (Fraction(1) - self.tau_unit) / self.tau_unit
        else:
            self.scale_k = _to_fraction(scale_k, "scale_k")
        if self.scale_k <= Fraction(0):
            raise ValueError("Require scale_k > 0")

    def evaluate(self, s: ExactNum) -> Fraction:
        """Evaluate ``phi_a(s)`` in ``[0, 1)`` using exact rational arithmetic."""
        x = _to_fraction(s, "s")
        if x < Fraction(0):
            raise ValueError(f"s={x} must be non-negative on [0, inf)")
        if x <= self.tau_native:
            return self.tau_unit * x / self.tau_native
        excess = x - self.tau_native
        return self.tau_unit + (Fraction(1) - self.tau_unit) * excess / (excess + self.scale_k)

    def __call__(self, s: ExactNum) -> Fraction:
        return self.evaluate(s)

    def to_scaled_int(self, s: ExactNum) -> int:
        """Convert ``phi_a(s)`` to ``stoch-core`` fixed-point millionths ``0..999_999``."""
        val = self.evaluate(s)
        return (val.numerator * SCALE) // val.denominator

    def verify_strict_monotonicity(self, samples: Sequence[ExactNum]) -> bool:
        """Check anchor identities, strict monotonicity, and strict ``< 1`` bound."""
        if self.evaluate(0) != Fraction(0):
            raise AssertionError("phi(0) != 0")
        if self.evaluate(self.tau_native) != self.tau_unit:
            raise AssertionError("phi(tau_native) != tau_unit")

        pts = sorted({_to_fraction(x, "sample") for x in samples})
        if len(pts) < 2:
            raise ValueError("Need at least two distinct sample points to verify monotonicity")
        prev = self.evaluate(pts[0])
        if not (Fraction(0) <= prev < Fraction(1)):
            raise AssertionError(f"Unbounded chart escaped [0, 1) at {pts[0]}: {prev}")
        for pt in pts[1:]:
            curr = self.evaluate(pt)
            if not (curr < Fraction(1)):
                raise AssertionError(f"Unbounded chart reached >= 1 at {pt}: {curr}")
            if not (curr > prev):
                raise AssertionError(f"Non-monotonic step at {pt}: {prev} -> {curr}")
            prev = curr
        return True


class AxisMask(IntFlag):
    """Bitmask of binding triad axes aligned bit-for-bit with ``stoch-core``."""

    NONE = 0
    EPI = EPI_BIT
    VITAL = VITAL_BIT
    GOV = GOV_BIT

    def bits(self) -> int:
        return int(self)

    def count(self) -> int:
        return int(self).bit_count()

    def is_empty(self) -> bool:
        return int(self) == 0

    def is_tied(self) -> bool:
        return int(self).bit_count() > 1

    def contains(self, axis: str | int | AxisMask) -> bool:
        if isinstance(axis, str):
            lookup = {
                "epi": AxisMask.EPI,
                "epistemic": AxisMask.EPI,
                "vital": AxisMask.VITAL,
                "gov": AxisMask.GOV,
                "governance": AxisMask.GOV,
            }
            key = axis.strip().lower()
            if key not in lookup:
                raise ValueError(f"Unknown axis name {axis!r}")
            flag = lookup[key]
            return bool(self & flag)
        return bool(int(self) & int(axis))


def _unpack_triad_scores(
    scores: Sequence[Any] | Mapping[str, Any],
) -> tuple[Any, Any, Any]:
    if isinstance(scores, Mapping):
        epi = scores.get("epi", scores.get("s_epi"))
        vital = scores.get("vital", scores.get("s_vital"))
        gov = scores.get("gov", scores.get("s_gov"))
        return epi, vital, gov
    if isinstance(scores, (str, bytes)) or not isinstance(scores, Sequence) or len(scores) != 3:
        raise TypeError("scores must be a 3-element sequence (epi, vital, gov) or axis mapping")
    return scores[0], scores[1], scores[2]


def binding_set_within_fwer(
    scores: Sequence[Any] | Mapping[str, Any],
    fwer_band: int | Fraction | Decimal,
    absorbed: bool = False,
    step: int = 0,
) -> AxisMask:
    """Compute the FWER-band tied bottleneck ``AxisMask`` matching ``stoch-core``.

    Bit assignments match ``stoch-core``: ``1 = epi``, ``2 = vital``, ``4 = gov``,
    and ``0`` on step-0 absorption (``absorbed=True, step=0``) or missing active score.
    Binary ``float`` inputs are strictly forbidden.
    """
    if not isinstance(absorbed, bool):
        raise TypeError("absorbed must be bool")
    if isinstance(step, bool) or not isinstance(step, int):
        raise TypeError("step must be int")
    if step < 0:
        raise ValueError(f"step must be >= 0, got {step}")

    if isinstance(fwer_band, (bool, float)):
        raise TypeError("float and bool are forbidden for fwer_band; use int millionths or Fraction/Decimal")
    if not isinstance(fwer_band, (int, Fraction, Decimal)):
        raise TypeError(f"Unsupported fwer_band type: {type(fwer_band).__name__}")

    raw_epi, raw_vital, raw_gov = _unpack_triad_scores(scores)
    raw_items = [("epi", raw_epi), ("vital", raw_vital), ("gov", raw_gov)]

    for name, val in raw_items:
        if val is None:
            continue
        if isinstance(val, (bool, float)):
            raise TypeError(f"float and bool are forbidden in scores ({name}); use int millionths or Fraction/Decimal")
        if not isinstance(val, (int, Fraction, Decimal)):
            raise TypeError(f"Unsupported score type for {name}: {type(val).__name__}")

    present_vals = [val for _, val in raw_items if val is not None]
    uses_exact_unit = isinstance(fwer_band, (Fraction, Decimal)) or any(
        isinstance(v, (Fraction, Decimal)) for v in present_vals
    )

    if uses_exact_unit:
        if isinstance(fwer_band, int) and fwer_band != 0:
            raise TypeError("Cannot mix int fwer_band with Fraction/Decimal scores")
        band = _to_fraction(fwer_band, "fwer_band")
        if band < Fraction(0) or band > Fraction(1000):
            raise ValueError(f"fwer_band={band} outside [0, 1000] in exact unit mode")

        def _norm_score(val: Any, axis: str) -> Fraction | None:
            if val is None:
                return None
            if isinstance(val, int) and val not in (0, 1):
                raise TypeError(f"Cannot mix fixed-point int score {val} with exact unit mode")
            fv = _to_fraction(val, axis)
            if fv < Fraction(0) or fv > Fraction(1):
                raise ValueError(f"score {axis}={fv} outside [0, 1]")
            return fv

        s_epi = _norm_score(raw_epi, "epi")
        s_vital = _norm_score(raw_vital, "vital")
        s_gov = _norm_score(raw_gov, "gov")
    else:
        band_int = int(fwer_band)
        if band_int < 0 or band_int > MAX_ABS:
            raise ValueError(f"fwer_band={band_int} outside 0..={MAX_ABS}")
        band = band_int

        def _norm_int_score(val: Any, axis: str) -> int | None:
            if val is None:
                return None
            iv = int(val)
            if iv < 0 or iv > SCALE:
                raise ValueError(f"score {axis}={iv} outside 0..={SCALE}")
            return iv

        s_epi = _norm_int_score(raw_epi, "epi")
        s_vital = _norm_int_score(raw_vital, "vital")
        s_gov = _norm_int_score(raw_gov, "gov")

    # CD-2: step-0 absorption has no surviving pre-absorption vital axis -> empty mask (0).
    if absorbed and step == 0:
        return AxisMask.NONE

    active: list[tuple[AxisMask, Any]] = [(AxisMask.EPI, s_epi)]
    if not absorbed:
        active.append((AxisMask.VITAL, s_vital))
    active.append((AxisMask.GOV, s_gov))

    # Missing active axis poisons the diagnostic fold -> empty mask (0).
    if any(val is None for _, val in active):
        return AxisMask.NONE

    m_min = min(val for _, val in active)
    threshold = m_min + band

    mask = AxisMask.NONE
    for bit, val in active:
        if val <= threshold:
            mask |= bit
    return mask


# ---------------------------------------------------------------------------
# Non-Commutative Pre-Seal Manifest (Mass Spectrometry / T1-T3)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PreSealManifest:
    """Immutable pre-seal preprocessing manifest enforcing non-commutative order.

    Refuses silent speciation defaults (``adduct``, ``charge``, ``ms_level``),
    tracks ``before``/``after`` peak & spectrum counts, binds orthogonal bivariate
    coverage (``coverage_count_ratio`` + ``coverage_intensity_ratio``), and
    records ``library_spectra_truncated``.
    """

    raw_sha256: str
    preprocessing_steps: tuple[str, ...]
    adduct: str
    charge: int
    ms_level: int
    peaks_before: int
    peaks_after: int
    coverage_count_ratio: ExactNum
    coverage_intensity_ratio: ExactNum
    library_spectra_truncated: bool
    dimer_reduced_to_monomer: bool = False
    spectra_before: int = 1
    spectra_after: int = 1
    library_max_candidates_hit: bool = False
    t_ev_utc: str | None = None
    t_disp_utc: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.raw_sha256, str) or not _SHA256_RE.fullmatch(self.raw_sha256):
            raise ValueError("raw_sha256 must be a 64-character lowercase hex SHA-256 digest")

        if isinstance(self.preprocessing_steps, (str, bytes)) or not isinstance(
            self.preprocessing_steps, tuple
        ):
            steps = tuple(self.preprocessing_steps)
            object.__setattr__(self, "preprocessing_steps", steps)
        else:
            steps = self.preprocessing_steps

        if not steps:
            raise ValueError("preprocessing_steps must be non-empty")

        prev_rank = -1
        for step in steps:
            if step not in _PREPROCESS_RANK:
                raise ValueError(
                    f"Unknown preprocessing step {step!r}; allowed: {CANONICAL_PREPROCESS_ORDER}"
                )
            rank = _PREPROCESS_RANK[step]
            if rank <= prev_rank:
                raise ValueError(
                    "Non-commutative preprocessing order violated: "
                    f"{steps!r} is not strictly ordered along {CANONICAL_PREPROCESS_ORDER!r}"
                )
            prev_rank = rank

        if steps[0] != "speciation_explicit":
            raise ValueError("First preprocessing step must be 'speciation_explicit'")

        if not isinstance(self.adduct, str):
            raise TypeError("adduct must be an explicit string, never None or default")
        adduct_clean = self.adduct.strip()
        if adduct_clean.lower() in _FORBIDDEN_DEFAULT_TOKENS or not _ADDUCT_RE.fullmatch(adduct_clean):
            raise ValueError(
                f"Invalid or default-like adduct {self.adduct!r}; explicit adduct notation like '[M+H]+' required"
            )
        object.__setattr__(self, "adduct", adduct_clean)

        if adduct_clean.startswith("[2M") and not self.dimer_reduced_to_monomer:
            raise ValueError(
                f"Dimeric adduct {adduct_clean!r} requires dimer_reduced_to_monomer=True before sealing"
            )

        if isinstance(self.charge, bool) or not isinstance(self.charge, int) or self.charge == 0:
            raise ValueError("charge must be an explicit non-zero integer")
        if (
            isinstance(self.ms_level, bool)
            or not isinstance(self.ms_level, int)
            or self.ms_level < 1
        ):
            raise ValueError("ms_level must be an explicit integer >= 1")

        for fname in ("peaks_before", "peaks_after", "spectra_before", "spectra_after"):
            val = getattr(self, fname)
            if isinstance(val, bool) or not isinstance(val, int) or val < 0:
                raise ValueError(f"{fname} must be a non-negative integer, got {val!r}")
        if self.peaks_after > self.peaks_before:
            raise ValueError(
                f"peaks_after ({self.peaks_after}) cannot exceed peaks_before ({self.peaks_before})"
            )
        if self.spectra_after > self.spectra_before:
            raise ValueError(
                f"spectra_after ({self.spectra_after}) cannot exceed spectra_before ({self.spectra_before})"
            )

        cov_count = _to_fraction(self.coverage_count_ratio, "coverage_count_ratio")
        cov_int = _to_fraction(self.coverage_intensity_ratio, "coverage_intensity_ratio")
        if not (Fraction(0) <= cov_count <= Fraction(1)):
            raise ValueError(f"coverage_count_ratio={cov_count} outside [0, 1]")
        if not (Fraction(0) <= cov_int <= Fraction(1)):
            raise ValueError(f"coverage_intensity_ratio={cov_int} outside [0, 1]")
        object.__setattr__(self, "coverage_count_ratio", cov_count)
        object.__setattr__(self, "coverage_intensity_ratio", cov_int)

        if not isinstance(self.library_spectra_truncated, bool):
            raise TypeError("library_spectra_truncated must be an explicit bool")
        if not isinstance(self.dimer_reduced_to_monomer, bool):
            raise TypeError("dimer_reduced_to_monomer must be bool")
        if not isinstance(self.library_max_candidates_hit, bool):
            raise TypeError("library_max_candidates_hit must be bool")

        if self.t_ev_utc is not None or self.t_disp_utc is not None:
            if self.t_ev_utc is None or self.t_disp_utc is None:
                raise ValueError("t_ev_utc and t_disp_utc must both be provided together")
            ensure_bitemporal_order(self.t_ev_utc, self.t_disp_utc)

    def manifest_sha256(self) -> str:
        """Compute deterministic SHA-256 digest over canonical manifest payload."""
        payload = {
            "raw_sha256": self.raw_sha256,
            "preprocessing_steps": list(self.preprocessing_steps),
            "adduct": self.adduct,
            "charge": self.charge,
            "ms_level": self.ms_level,
            "dimer_reduced_to_monomer": self.dimer_reduced_to_monomer,
            "peaks_before": self.peaks_before,
            "peaks_after": self.peaks_after,
            "spectra_before": self.spectra_before,
            "spectra_after": self.spectra_after,
            "coverage_count_ratio": str(self.coverage_count_ratio),
            "coverage_intensity_ratio": str(self.coverage_intensity_ratio),
            "library_spectra_truncated": self.library_spectra_truncated,
            "library_max_candidates_hit": self.library_max_candidates_hit,
            "t_ev_utc": self.t_ev_utc,
            "t_disp_utc": self.t_disp_utc,
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()


# ---------------------------------------------------------------------------
# Epigraphy Wrapper: Leiden Bracket Masking for predictingthepast
# ---------------------------------------------------------------------------


def _mask_square_content(inner: str) -> str:
    stripped = inner.strip()
    if not stripped or _UNKNOWN_LACUNA_TOKEN_RE.search(stripped):
        return "#"
    return "".join(ch if ch.isspace() else "?" for ch in inner)


def _mask_editorial_span(inner: str, mode: str) -> str:
    if mode == "drop":
        return ""
    if mode == "mask_question":
        return "".join(ch if ch.isspace() else "?" for ch in inner)
    if mode == "mask_hash":
        return "#"
    raise ValueError(f"Unsupported masking mode {mode!r}; expected 'drop', 'mask_question', or 'mask_hash'")


def mask_leiden_brackets(
    text: str,
    *,
    paren_mode: Literal["drop", "mask_question", "mask_hash"] = "drop",
    angle_mode: Literal["drop", "mask_question", "mask_hash"] = "drop",
) -> str:
    """Safely mask Leiden epigraphic brackets before ``predictingthepast`` preprocessing.

    ``predictingthepast/scripts/preprocess.py`` strips ``[]``, ``()``, and ``<>`` while
    retaining their inner letters, laundering editorial conjectures into attested stone
    text. This wrapper:
    1. Converts ``[[...]]`` (erased text / rasura) to ``#``.
    2. Converts ``[abc]`` to ``?`` markers preserving character count (or ``#`` for
       unknown-length lacunae like ``[...]``, ``[---]``, or ``[]``).
    3. Masks/drops ``(...)`` abbreviation expansions and ``<...>`` editorial insertions
       so uncarved restorations never leak into plaintext.
    4. Normalizes adjacent ``#``/``?`` markers so ``predictingthepast``'s
       ``validate_restoration_markers`` sees zero ``##``, ``?#``, or ``#?`` collisions.
    """
    if not isinstance(text, str):
        raise TypeError("text must be str")

    normalized = text.replace("\u301a", "[[").replace("\u301b", "]]")
    out = _DOUBLE_SQUARE_RE.sub("#", normalized)
    out = _SINGLE_SQUARE_RE.sub(lambda m: _mask_square_content(m.group(1)), out)
    out = _PAREN_RE.sub(lambda m: _mask_editorial_span(m.group(1), paren_mode), out)
    out = _ANGLE_RE.sub(lambda m: _mask_editorial_span(m.group(1), angle_mode), out)

    # Reject dangling unbalanced brackets rather than letting downstream silently strip them.
    if any(ch in out for ch in "[]()<>"):
        raise ValueError(f"Unbalanced Leiden bracket detected after masking: {out!r}")

    # Normalize marker sequences for predictingthepast validate_restoration_markers:
    # collapse consecutive '#' and merge adjacent '?'/'#' combinations into '#'.
    out = re.sub(r"[?#]*#+[?#]*", "#", out)
    return out
