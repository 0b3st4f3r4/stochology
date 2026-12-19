#!/usr/bin/env python3
"""Public Pre-Registration Package generator for Stochology Tier-E validation.

Lives strictly outside ``book-src/`` (``AGENTS.md`` §IV) and uses pure Python 3.12
standard-library modules only. Evaluates and seals deterministic pre-registration
hoop-test specifications for:
- Collapse Propositions 1-3 (Blind Undersizing, Impotent Lucidity Before Ruin,
  Cynical Capture and Pillaging)
- Five Canonical Falsifiers (F1-F5) coupled to the five Tier-E domain cells
  (PROTOCOL.toml v1.0.0, finite non-extensible sunsets, E_trip = 20 /
  alpha_test = 0.05, and 2000-permutation negative control)
- Ch. 100 10 bits/s Cognitive-Queue Bound (C_human = 10 bits/s,
  rho_cog = B_req / C_human, and sequential fluency latency lower bound
  d_bin(1 - beta || alpha) / D_KL)

Emits an immutable, byte-deterministic OSF/Zenodo-ready dossier containing
``PREREGISTRATION.md``, ``prereg_manifest.json``, and ``SHA256SUMS.txt``.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_FLOOR, localcontext
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from adapters import (  # noqa: E402
    AxisMask,
    ExactNum,
    SCALE,
    binding_set_within_fwer,
)
from run_pilot import (  # noqa: E402
    EXPECTED_CELLS,
    EXPECTED_FALSIFIERS,
    load_and_validate_protocol,
    run_layer_cross_validation,
    run_negative_permutation_control,
)

C_HUMAN_BITS_PER_SEC: Fraction = Fraction(10, 1)
C_HUMAN_SCALED: int = 10 * SCALE
DECIMAL_PRECISION: int = 50
DEFAULT_OUT_DIR: Path = Path("target/preregistration")

_SEALED_SOURCE_FILES: tuple[str, ...] = (
    "PROTOCOL.toml",
    "adapters.py",
    "run_pilot.py",
    "preregistration.py",
)


def _to_fraction(value: Any, name: str) -> Fraction:
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal, Fraction)):
        raise TypeError(f"{name} must be a real number, got {type(value).__name__}")
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError(f"{name} must be finite, got {value!r}")
        return Fraction(value)
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError(f"{name} must be finite, got {value!r}")
        return Fraction(value)
    return Fraction(value)


def _to_decimal_hp(value: Any, name: str) -> Decimal:
    frac = _to_fraction(value, name)
    with localcontext() as ctx:
        ctx.prec = DECIMAL_PRECISION
        return Decimal(frac.numerator) / Decimal(frac.denominator)


def _fraction_to_scaled_int(value: Fraction) -> int:
    return (value.numerator * SCALE) // value.denominator


def _decimal_to_scaled_int(value: Decimal) -> int:
    with localcontext() as ctx:
        ctx.prec = DECIMAL_PRECISION
        scaled = (value * Decimal(SCALE)).to_integral_value(rounding=ROUND_FLOOR)
        return int(scaled)


def _decimal_str(value: Decimal, places: int = 12) -> str:
    quant = Decimal(1).scaleb(-places)
    with localcontext() as ctx:
        ctx.prec = DECIMAL_PRECISION
        return str(value.quantize(quant))


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sha256_canonical_json(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def refuse_book_src_path(out_dir: Path) -> Path:
    """Reject any output path inside ``book-src/`` before filesystem mutation."""
    if not isinstance(out_dir, Path):
        out_dir = Path(out_dir)
    if "book-src" in out_dir.parts:
        raise ValueError(f"Refusing to write pre-registration dossier inside book-src/: {out_dir}")
    resolved = out_dir.resolve()
    if "book-src" in resolved.parts:
        raise ValueError(
            f"Refusing to write pre-registration dossier inside book-src/: {resolved}"
        )
    return out_dir


# ---------------------------------------------------------------------------
# Collapse Propositions 1-3 Hoop-Test Evaluators
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Cp1Evaluation:
    """Deterministic evaluation for Collapse Proposition 1 (Blind Undersizing)."""

    blind_undersizing_triggered: bool
    deff_cluster: Fraction
    deff_cluster_scaled: int
    n_eff: Fraction
    meng_half_width: Decimal
    meng_half_width_scaled: int
    provisioned_reserve: Fraction
    point_estimate: Fraction
    required_upper_bound: Fraction
    shortfall: Fraction
    binding_mask: int


def evaluate_collapse_proposition_1(
    *,
    provisioned_reserve: ExactNum,
    point_estimate: ExactNum,
    partial_id_upper: ExactNum,
    rho_ry: ExactNum,
    sigma_y: ExactNum,
    sampling_fraction: ExactNum,
    n_raw: int,
    m_tilde: ExactNum,
    rho_i: ExactNum,
    s_epi_scaled: int,
    s_vital_scaled: int,
    s_gov_scaled: int,
) -> Cp1Evaluation:
    """Evaluate CP1: ignoring missingness (rho_RY != 0) and clustering yields Blind Undersizing."""
    b_prov = _to_fraction(provisioned_reserve, "provisioned_reserve")
    b_pt = _to_fraction(point_estimate, "point_estimate")
    u_true = _to_fraction(partial_id_upper, "partial_id_upper")
    rho_ry_f = _to_fraction(rho_ry, "rho_ry")
    sigma_y_f = _to_fraction(sigma_y, "sigma_y")
    f_frac = _to_fraction(sampling_fraction, "sampling_fraction")
    m_t = _to_fraction(m_tilde, "m_tilde")
    rho_i_f = _to_fraction(rho_i, "rho_i")

    if b_prov < 0 or b_pt < 0 or u_true < 0:
        raise ValueError("Reserves, point estimates, and upper bounds must be non-negative")
    if sigma_y_f < 0:
        raise ValueError("sigma_y must be non-negative")
    if not (Fraction(0) < f_frac <= Fraction(1)):
        raise ValueError("sampling_fraction f must lie in (0, 1]")
    if isinstance(n_raw, bool) or not isinstance(n_raw, int) or n_raw <= 0:
        raise ValueError("n_raw must be a positive integer")
    if m_t < Fraction(1):
        raise ValueError("m_tilde must be >= 1")
    if not (Fraction(0) <= rho_i_f <= Fraction(1)):
        raise ValueError("rho_i must lie in [0, 1]")

    deff = Fraction(1) + (m_t - Fraction(1)) * rho_i_f
    n_eff = Fraction(n_raw) / deff

    with localcontext() as ctx:
        ctx.prec = DECIMAL_PRECISION
        try:
            ratio_dec = Decimal((Fraction(1) - f_frac).numerator * f_frac.denominator) / Decimal(
                (Fraction(1) - f_frac).denominator * f_frac.numerator
            )
            meng_factor = ratio_dec.sqrt()
        except InvalidOperation as exc:
            raise ValueError("Invalid sampling_fraction for Meng factor") from exc
        rho_dec = _to_decimal_hp(abs(rho_ry_f), "rho_ry")
        sigma_dec = _to_decimal_hp(sigma_y_f, "sigma_y")
        meng_half_width = rho_dec * sigma_dec * meng_factor

    meng_frac = Fraction(meng_half_width).limit_denominator(10**12)
    meng_adjusted_upper = b_pt + meng_frac
    effective_required = max(u_true, meng_adjusted_upper)
    shortfall = max(Fraction(0), effective_required - b_prov)
    triggered = b_prov < effective_required
    mask = binding_set_within_fwer((s_epi_scaled, s_vital_scaled, s_gov_scaled), 0)

    return Cp1Evaluation(
        blind_undersizing_triggered=triggered,
        deff_cluster=deff,
        deff_cluster_scaled=_fraction_to_scaled_int(deff),
        n_eff=n_eff,
        meng_half_width=meng_half_width,
        meng_half_width_scaled=_decimal_to_scaled_int(meng_half_width),
        provisioned_reserve=b_prov,
        point_estimate=b_pt,
        required_upper_bound=effective_required,
        shortfall=shortfall,
        binding_mask=int(mask),
    )


@dataclass(frozen=True, slots=True)
class Cp2Evaluation:
    """Deterministic evaluation for Collapse Proposition 2 (Impotent Lucidity Before Ruin)."""

    impotent_lucidity_triggered: bool
    tts_survival: Fraction
    ttr_eff: Fraction
    t_rem_delib: Fraction
    survival_margin: Fraction
    binding_mask: int
    step0_absorbed_mask: int


def evaluate_collapse_proposition_2(
    *,
    tts_survival: ExactNum,
    tau_detect: ExactNum,
    tau_delib: ExactNum,
    tau_actuate: ExactNum,
    s_epi_scaled: int,
    s_vital_scaled: int,
    s_gov_scaled: int,
) -> Cp2Evaluation:
    """Evaluate CP2: full lucidity with TTS_survival <= TTR_eff ends at ruin."""
    tts = _to_fraction(tts_survival, "tts_survival")
    t_det = _to_fraction(tau_detect, "tau_detect")
    t_del = _to_fraction(tau_delib, "tau_delib")
    t_act = _to_fraction(tau_actuate, "tau_actuate")

    if tts < 0 or t_det < 0 or t_del < 0 or t_act < 0:
        raise ValueError("All clock durations must be non-negative")

    ttr_eff = t_det + t_del + t_act
    t_rem_delib = tts - t_det - t_act
    margin = tts - ttr_eff
    triggered = tts <= ttr_eff

    mask = binding_set_within_fwer((s_epi_scaled, s_vital_scaled, s_gov_scaled), 0)
    step0_mask = binding_set_within_fwer(
        (s_epi_scaled, s_vital_scaled, s_gov_scaled), 0, absorbed=True, step=0
    )

    return Cp2Evaluation(
        impotent_lucidity_triggered=triggered,
        tts_survival=tts,
        ttr_eff=ttr_eff,
        t_rem_delib=t_rem_delib,
        survival_margin=margin,
        binding_mask=int(mask),
        step0_absorbed_mask=int(step0_mask),
    )


@dataclass(frozen=True, slots=True)
class Cp3Evaluation:
    """Deterministic evaluation for Collapse Proposition 3 (Cynical Capture and Pillaging)."""

    cynical_capture_triggered: bool
    proxy_cannibalization: bool
    testimonial_discounting: bool
    basin_spillover: bool
    limited_liability_extraction: bool
    theta_basin: Fraction
    binding_mask: int


def evaluate_collapse_proposition_3(
    *,
    delta_proxy: ExactNum,
    delta_substantive: ExactNum,
    delta_status: ExactNum,
    theta_basin: ExactNum,
    liability_symmetry_ratio: ExactNum,
    s_epi_scaled: int,
    s_vital_scaled: int,
    s_gov_scaled: int,
) -> Cp3Evaluation:
    """Evaluate CP3: governance capture via proxy gaming, discounting, or basin spillover."""
    d_proxy = _to_fraction(delta_proxy, "delta_proxy")
    d_subst = _to_fraction(delta_substantive, "delta_substantive")
    d_stat = _to_fraction(delta_status, "delta_status")
    theta = _to_fraction(theta_basin, "theta_basin")
    liab = _to_fraction(liability_symmetry_ratio, "liability_symmetry_ratio")

    if not (Fraction(0) <= d_stat <= Fraction(1)):
        raise ValueError("delta_status must lie in [0, 1]")
    if liab < Fraction(0):
        raise ValueError("liability_symmetry_ratio must be non-negative")

    proxy_cannibal = d_proxy > Fraction(0) and d_subst <= Fraction(0)
    test_disc = d_stat >= Fraction(1, 2)
    spillover = theta < Fraction(0)
    ll_extract = liab < Fraction(1)
    triggered = proxy_cannibal or spillover or (test_disc and ll_extract)
    mask = binding_set_within_fwer((s_epi_scaled, s_vital_scaled, s_gov_scaled), 0)

    return Cp3Evaluation(
        cynical_capture_triggered=triggered,
        proxy_cannibalization=proxy_cannibal,
        testimonial_discounting=test_disc,
        basin_spillover=spillover,
        limited_liability_extraction=ll_extract,
        theta_basin=theta,
        binding_mask=int(mask),
    )


def evaluate_f2_unilateral_shock_gate(
    return_period_t: int,
    n_eff_shock: int,
    alpha_win: ExactNum = Decimal("0.05"),
) -> dict[str, Any]:
    """Exact rational check for F2 unilateral shock-exposure gate: (1 - 1/T)^n <= alpha_win."""
    if isinstance(return_period_t, bool) or not isinstance(return_period_t, int) or return_period_t <= 1:
        raise ValueError("return_period_t must be an integer > 1")
    if isinstance(n_eff_shock, bool) or not isinstance(n_eff_shock, int) or n_eff_shock < 1:
        raise ValueError("n_eff_shock must be an integer >= 1")
    a_win = _to_fraction(alpha_win, "alpha_win")
    if not (Fraction(0) < a_win < Fraction(1)):
        raise ValueError("alpha_win must lie in (0, 1)")

    quiet_prob = (Fraction(1) - Fraction(1, return_period_t)) ** n_eff_shock
    passed = quiet_prob <= a_win
    return {
        "return_period_T": return_period_t,
        "n_eff_shock": n_eff_shock,
        "alpha_win": str(a_win),
        "quiet_run_probability_scaled": _fraction_to_scaled_int(quiet_prob),
        "quiet_run_probability_decimal": _decimal_str(_to_decimal_hp(quiet_prob, "quiet_prob"), 8),
        "gate_passed": passed,
    }


# ---------------------------------------------------------------------------
# Ch. 100 10 bits/s Cognitive-Queue Bound & Fluency Latency Lower Bound
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CognitiveQueueEvaluation:
    """Deterministic Ch. 100 cognitive-queue utilization evaluation."""

    c_human_bits_per_sec: Fraction
    b_req_bits_per_sec: Fraction
    rho_cog: Fraction
    rho_cog_scaled: int
    queue_stable: bool
    frugal_headroom_met: bool
    tau_cog_sec: Fraction | None
    expected_sojourn_sec: Fraction | None
    b_audit_eps_bits: Decimal | None
    rho_cog_eps: Decimal | None


def evaluate_cognitive_queue_bound(
    *,
    b_req_bits_per_sec: ExactNum | None = None,
    packet_bits: ExactNum | None = None,
    arrival_rate_hz: ExactNum | None = None,
    c_human_bits_per_sec: ExactNum = C_HUMAN_BITS_PER_SEC,
    t_rem_delib_sec: ExactNum | None = None,
    epsilon: ExactNum | None = None,
) -> CognitiveQueueEvaluation:
    """Evaluate Ch. 100 ``rho_cog = B_req / C_human`` and optional ``B_audit^(eps)`` ceiling."""
    c_hum = _to_fraction(c_human_bits_per_sec, "c_human_bits_per_sec")
    if c_hum <= 0:
        raise ValueError("c_human_bits_per_sec must be > 0")

    if b_req_bits_per_sec is not None:
        if packet_bits is not None or arrival_rate_hz is not None:
            raise ValueError("Provide either b_req_bits_per_sec or (packet_bits, arrival_rate_hz), not both")
        b_req = _to_fraction(b_req_bits_per_sec, "b_req_bits_per_sec")
        tau_cog: Fraction | None = None
        lam_f: Fraction | None = None
    else:
        if packet_bits is None or arrival_rate_hz is None:
            raise ValueError("Provide b_req_bits_per_sec or both packet_bits and arrival_rate_hz")
        p_bits = _to_fraction(packet_bits, "packet_bits")
        lam_f = _to_fraction(arrival_rate_hz, "arrival_rate_hz")
        if p_bits < 0 or lam_f < 0:
            raise ValueError("packet_bits and arrival_rate_hz must be non-negative")
        b_req = p_bits * lam_f
        tau_cog = p_bits / c_hum

    if b_req < 0:
        raise ValueError("b_req_bits_per_sec must be non-negative")

    rho_cog = b_req / c_hum
    rho_scaled = _fraction_to_scaled_int(rho_cog)
    stable = rho_cog < Fraction(1)
    frugal = rho_cog < Fraction(1, 2)

    expected_sojourn: Fraction | None = None
    if tau_cog is not None and stable:
        expected_sojourn = tau_cog / (Fraction(1) - rho_cog)

    b_audit_eps: Decimal | None = None
    rho_cog_eps: Decimal | None = None
    if t_rem_delib_sec is not None or epsilon is not None:
        if t_rem_delib_sec is None or epsilon is None:
            raise ValueError("t_rem_delib_sec and epsilon must be provided together")
        t_rem_f = _to_fraction(t_rem_delib_sec, "t_rem_delib_sec")
        eps_f = _to_fraction(epsilon, "epsilon")
        if t_rem_f <= 0:
            raise ValueError("t_rem_delib_sec must be > 0")
        if not (Fraction(0) < eps_f < Fraction(1)):
            raise ValueError("epsilon must lie in (0, 1)")
        lam_val = lam_f if lam_f is not None else Fraction(0)
        with localcontext() as ctx:
            ctx.prec = DECIMAL_PRECISION
            eps_dec = _to_decimal_hp(eps_f, "epsilon")
            ln_inv_eps = (Decimal(1) / eps_dec).ln()
            if ln_inv_eps <= Decimal(1):
                raise ValueError("epsilon must be < e^-1 so ln(1/epsilon) > 1")
            t_rem_dec = _to_decimal_hp(t_rem_f, "t_rem_delib_sec")
            c_hum_dec = _to_decimal_hp(c_hum, "c_human_bits_per_sec")
            lam_dec = _to_decimal_hp(lam_val, "arrival_rate_hz")
            denom = ln_inv_eps + lam_dec * t_rem_dec
            b_audit_eps = (c_hum_dec * t_rem_dec) / denom
            rho_cog_eps = (lam_dec * t_rem_dec) / denom

    return CognitiveQueueEvaluation(
        c_human_bits_per_sec=c_hum,
        b_req_bits_per_sec=b_req,
        rho_cog=rho_cog,
        rho_cog_scaled=rho_scaled,
        queue_stable=stable,
        frugal_headroom_met=frugal,
        tau_cog_sec=tau_cog,
        expected_sojourn_sec=expected_sojourn,
        b_audit_eps_bits=b_audit_eps,
        rho_cog_eps=rho_cog_eps,
    )


def binary_kl_divergence(p: ExactNum, q: ExactNum) -> Decimal:
    """Compute exact 50-digit binary KL divergence ``d_bin(p || q)`` in nats."""
    pf = _to_fraction(p, "p")
    qf = _to_fraction(q, "q")
    if not (Fraction(0) < pf < Fraction(1)):
        raise ValueError(f"p must lie in (0, 1), got {pf}")
    if not (Fraction(0) < qf < Fraction(1)):
        raise ValueError(f"q must lie in (0, 1), got {qf}")

    with localcontext() as ctx:
        ctx.prec = DECIMAL_PRECISION
        p_d = Decimal(pf.numerator) / Decimal(pf.denominator)
        q_d = Decimal(qf.numerator) / Decimal(qf.denominator)
        one = Decimal(1)
        return p_d * (p_d / q_d).ln() + (one - p_d) * ((one - p_d) / (one - q_d)).ln()


@dataclass(frozen=True, slots=True)
class FluencyLatencyEvaluation:
    """Deterministic evaluation of Ch. 100 sequential fluency latency lower bound."""

    alpha: Fraction
    beta: Fraction
    one_minus_beta: Fraction
    d_kl_nats: Fraction
    d_bin_nats: Decimal
    d_bin_scaled: int
    expected_cues_lower_bound: Decimal
    expected_cues_lower_bound_scaled: int
    b_cue_bits: Fraction
    c_human_bits_per_sec: Fraction
    tau_cue_sec: Fraction
    expected_detect_latency_sec: Decimal
    expected_detect_latency_scaled: int
    t_rem_delib_sec: Fraction | None
    max_cues_in_headroom: int | None
    latency_exceeds_headroom: bool


def evaluate_fluency_latency_bound(
    *,
    alpha: ExactNum,
    beta: ExactNum,
    d_kl_nats: ExactNum,
    b_cue_bits: ExactNum,
    c_human_bits_per_sec: ExactNum = C_HUMAN_BITS_PER_SEC,
    tts_survival_sec: ExactNum | None = None,
    tau_detect_base_sec: ExactNum = 0,
    tau_actuate_sec: ExactNum = 0,
) -> FluencyLatencyEvaluation:
    """Evaluate ``E[N] >= d_bin(1 - beta || alpha) / D_KL`` and surface detection latency."""
    alpha_f = _to_fraction(alpha, "alpha")
    beta_f = _to_fraction(beta, "beta")
    one_minus_beta = Fraction(1) - beta_f
    d_kl_f = _to_fraction(d_kl_nats, "d_kl_nats")
    b_cue_f = _to_fraction(b_cue_bits, "b_cue_bits")
    c_hum_f = _to_fraction(c_human_bits_per_sec, "c_human_bits_per_sec")

    if not (Fraction(0) < alpha_f < one_minus_beta < Fraction(1)):
        raise ValueError("Require 0 < alpha < 1 - beta < 1")
    if d_kl_f <= 0:
        raise ValueError("d_kl_nats must be > 0")
    if b_cue_f <= 0:
        raise ValueError("b_cue_bits must be > 0")
    if c_hum_f <= 0:
        raise ValueError("c_human_bits_per_sec must be > 0")

    d_bin = binary_kl_divergence(one_minus_beta, alpha_f)
    tau_cue = b_cue_f / c_hum_f

    with localcontext() as ctx:
        ctx.prec = DECIMAL_PRECISION
        d_kl_dec = _to_decimal_hp(d_kl_f, "d_kl_nats")
        tau_cue_dec = _to_decimal_hp(tau_cue, "tau_cue_sec")
        e_n_lb = d_bin / d_kl_dec
        e_latency = tau_cue_dec * e_n_lb

    t_rem: Fraction | None = None
    max_cues: int | None = None
    exceeds = False
    if tts_survival_sec is not None:
        tts_f = _to_fraction(tts_survival_sec, "tts_survival_sec")
        t_det_f = _to_fraction(tau_detect_base_sec, "tau_detect_base_sec")
        t_act_f = _to_fraction(tau_actuate_sec, "tau_actuate_sec")
        if tts_f < 0 or t_det_f < 0 or t_act_f < 0:
            raise ValueError("Clock parameters must be non-negative")
        t_rem = tts_f - t_det_f - t_act_f
        max_cues = int(t_rem // tau_cue) if t_rem > 0 else 0
        t_rem_dec = _to_decimal_hp(t_rem, "t_rem_delib_sec")
        exceeds = t_rem <= 0 or e_latency > t_rem_dec

    return FluencyLatencyEvaluation(
        alpha=alpha_f,
        beta=beta_f,
        one_minus_beta=one_minus_beta,
        d_kl_nats=d_kl_f,
        d_bin_nats=d_bin,
        d_bin_scaled=_decimal_to_scaled_int(d_bin),
        expected_cues_lower_bound=e_n_lb,
        expected_cues_lower_bound_scaled=_decimal_to_scaled_int(e_n_lb),
        b_cue_bits=b_cue_f,
        c_human_bits_per_sec=c_hum_f,
        tau_cue_sec=tau_cue,
        expected_detect_latency_sec=e_latency,
        expected_detect_latency_scaled=_decimal_to_scaled_int(e_latency),
        t_rem_delib_sec=t_rem,
        max_cues_in_headroom=max_cues,
        latency_exceeds_headroom=exceeds,
    )


# ---------------------------------------------------------------------------
# Dossier Builder & Renderer
# ---------------------------------------------------------------------------


def build_preregistration_manifest(
    protocol_path: Path,
    seed_override: int | None = None,
) -> dict[str, Any]:
    """Build deterministic pre-registration manifest covering CP1-3, F1-F5, and Ch. 100."""
    spec, protocol_manifest = load_and_validate_protocol(protocol_path)
    cross_val = run_layer_cross_validation(spec)
    seed = (
        int(seed_override)
        if seed_override is not None
        else int(spec["controls"]["negative_permutation"]["seed"])
    )
    neg_ctrl = run_negative_permutation_control(spec, seed)

    dry_run_payload = {
        "mode": "dry-run",
        "status": "PASS",
        "preregistration_manifest": protocol_manifest,
        "cross_validation": cross_val,
        "negative_permutation_control": neg_ctrl,
        "selected_cells": list(EXPECTED_CELLS),
        "book_src_mutated": False,
    }
    dry_run_control_sha256 = _sha256_canonical_json(dry_run_payload)

    source_hashes = {
        fname: (_sha256_file(protocol_path) if fname == "PROTOCOL.toml" else _sha256_file(_HERE / fname))
        for fname in _SEALED_SOURCE_FILES
    }

    # Collapse Propositions 1-3 deterministic hoop checks
    cp1_collapse = evaluate_collapse_proposition_1(
        provisioned_reserve=Fraction(100, 1),
        point_estimate=Fraction(100, 1),
        partial_id_upper=Fraction(145, 1),
        rho_ry=Fraction(1, 5),
        sigma_y=Fraction(25, 1),
        sampling_fraction=Fraction(1, 100),
        n_raw=400,
        m_tilde=Fraction(10, 1),
        rho_i=Fraction(1, 5),
        s_epi_scaled=120_000,
        s_vital_scaled=750_000,
        s_gov_scaled=800_000,
    )
    cp1_safe = evaluate_collapse_proposition_1(
        provisioned_reserve=Fraction(160, 1),
        point_estimate=Fraction(100, 1),
        partial_id_upper=Fraction(145, 1),
        rho_ry=Fraction(1, 10),
        sigma_y=Fraction(5, 1),
        sampling_fraction=Fraction(1, 10),
        n_raw=400,
        m_tilde=Fraction(2, 1),
        rho_i=Fraction(1, 20),
        s_epi_scaled=750_000,
        s_vital_scaled=750_000,
        s_gov_scaled=800_000,
    )

    cp2_collapse = evaluate_collapse_proposition_2(
        tts_survival=Fraction(20, 1),
        tau_detect=Fraction(5, 1),
        tau_delib=Fraction(12, 1),
        tau_actuate=Fraction(5, 1),
        s_epi_scaled=850_000,
        s_vital_scaled=90_000,
        s_gov_scaled=820_000,
    )
    cp2_safe = evaluate_collapse_proposition_2(
        tts_survival=Fraction(45, 1),
        tau_detect=Fraction(5, 1),
        tau_delib=Fraction(12, 1),
        tau_actuate=Fraction(5, 1),
        s_epi_scaled=850_000,
        s_vital_scaled=800_000,
        s_gov_scaled=820_000,
    )

    cp3_collapse = evaluate_collapse_proposition_3(
        delta_proxy=Fraction(3, 10),
        delta_substantive=Fraction(-1, 20),
        delta_status=Fraction(3, 4),
        theta_basin=Fraction(-1, 5),
        liability_symmetry_ratio=Fraction(1, 10),
        s_epi_scaled=850_000,
        s_vital_scaled=820_000,
        s_gov_scaled=80_000,
    )
    cp3_safe = evaluate_collapse_proposition_3(
        delta_proxy=Fraction(1, 10),
        delta_substantive=Fraction(1, 5),
        delta_status=Fraction(0, 1),
        theta_basin=Fraction(1, 10),
        liability_symmetry_ratio=Fraction(1, 1),
        s_epi_scaled=850_000,
        s_vital_scaled=820_000,
        s_gov_scaled=810_000,
    )

    if not (
        cp1_collapse.blind_undersizing_triggered
        and not cp1_safe.blind_undersizing_triggered
        and cp1_collapse.binding_mask == int(AxisMask.EPI)
    ):
        raise AssertionError("CP1 invariant check failed")
    if not (
        cp2_collapse.impotent_lucidity_triggered
        and not cp2_safe.impotent_lucidity_triggered
        and cp2_collapse.binding_mask == int(AxisMask.VITAL)
        and cp2_collapse.step0_absorbed_mask == int(AxisMask.NONE)
    ):
        raise AssertionError("CP2 invariant check failed")
    if not (
        cp3_collapse.cynical_capture_triggered
        and not cp3_safe.cynical_capture_triggered
        and cp3_collapse.binding_mask == int(AxisMask.GOV)
    ):
        raise AssertionError("CP3 invariant check failed")

    # Falsifiers F1-F5 coupled to Tier-E cells
    falsifier_entries: dict[str, Any] = {}
    for fid in EXPECTED_FALSIFIERS:
        fspec = spec["falsifiers"][fid]
        entry: dict[str, Any] = {
            "axis": fspec["axis"],
            "name": fspec["name"],
            "coupled_cells": list(fspec["coupled_cells"]),
            "mcid_delta_min_anchor": fspec["mcid_delta_min_anchor"],
            "mcid_delta_min_scaled": int(fspec["mcid_delta_min_scaled"]),
            "alpha_test": str(fspec["alpha_test"]),
            "E_trip": int(fspec["E_trip"]),
            "anytime_valid_coupling": fspec["anytime_valid_coupling"],
            "power_target": str(fspec["power_target"]),
            "n_eff_req": int(fspec["n_eff_req"]),
            "holdout_protocol": fspec["holdout_protocol"],
            "inconclusive_sunset_days": int(fspec["inconclusive_sunset_days"]),
            "max_sunset_extensions": int(fspec["max_sunset_extensions"]),
            "sunset_expiry_action": fspec["sunset_expiry_action"],
        }
        if fid == "F2":
            entry["alpha_win"] = str(fspec["alpha_win"])
            entry["unilateral_shock_gate"] = fspec["unilateral_shock_gate"]
            entry["shock_gate_checks"] = {
                "passing_horizon_T20_n60": evaluate_f2_unilateral_shock_gate(
                    20, 60, Decimal(str(fspec["alpha_win"]))
                ),
                "failing_short_run_T20_n20": evaluate_f2_unilateral_shock_gate(
                    20, 20, Decimal(str(fspec["alpha_win"]))
                ),
            }
        if fid == "F4":
            entry["max_narrowing_cycles"] = int(fspec["max_narrowing_cycles"])
            entry["require_novel_out_of_sample_boundary_prediction"] = bool(
                fspec["require_novel_out_of_sample_boundary_prediction"]
            )
            entry["narrowing_exhaustion_outcome"] = fspec["narrowing_exhaustion_outcome"]
        falsifier_entries[fid] = entry

    tier_e_entries = {
        cell: {
            "coupled_auditors": list(spec["tier_e_cells"][cell]["coupled_auditors"]),
            "coupled_falsifiers": list(spec["tier_e_cells"][cell]["coupled_falsifiers"]),
            "native_baselines": list(spec["tier_e_cells"][cell]["native_baselines"]),
            "mcid_anchor": spec["tier_e_cells"][cell]["mcid_anchor"],
            "mcid_delta_min_calibration_note": spec["tier_e_cells"][cell][
                "mcid_delta_min_calibration_note"
            ],
            "metrological_floors": list(spec["tier_e_cells"][cell]["metrological_floors"]),
        }
        for cell in EXPECTED_CELLS
    }

    # Ch. 100 10 bits/s Cognitive-Queue Bound scenarios
    q_frugal = evaluate_cognitive_queue_bound(
        packet_bits=Fraction(6, 1),
        arrival_rate_hz=Fraction(1, 2),
        t_rem_delib_sec=Fraction(30, 1),
        epsilon=Fraction(1, 20),
    )
    q_dos = evaluate_cognitive_queue_bound(b_req_bits_per_sec=Fraction(12, 1))
    fl_distinct = evaluate_fluency_latency_bound(
        alpha=Fraction(1, 20),
        beta=Fraction(1, 5),
        d_kl_nats=Fraction(1, 2),
        b_cue_bits=Fraction(5, 1),
        tts_survival_sec=Fraction(40, 1),
        tau_detect_base_sec=Fraction(5, 1),
        tau_actuate_sec=Fraction(5, 1),
    )
    fl_mimic = evaluate_fluency_latency_bound(
        alpha=Fraction(1, 20),
        beta=Fraction(1, 5),
        d_kl_nats=Fraction(1, 100),
        b_cue_bits=Fraction(10, 1),
        tts_survival_sec=Fraction(40, 1),
        tau_detect_base_sec=Fraction(5, 1),
        tau_actuate_sec=Fraction(5, 1),
    )

    if not (q_frugal.queue_stable and q_frugal.frugal_headroom_met):
        raise AssertionError("Ch. 100 frugal queue scenario failed")
    if q_dos.queue_stable or q_dos.frugal_headroom_met:
        raise AssertionError("Ch. 100 Compliance-DoS scenario failed")
    if fl_distinct.latency_exceeds_headroom or not fl_mimic.latency_exceeds_headroom:
        raise AssertionError("Ch. 100 fluent-wrongness scenario failed")

    manifest: dict[str, Any] = {
        "schema_version": "stochology-prereg-v1",
        "authority": spec["protocol"]["authority"],
        "protocol_name": spec["protocol"]["name"],
        "protocol_version": spec["protocol"]["version"],
        "protocol_status": spec["protocol"]["status"],
        "fixed_point_scale": SCALE,
        "bitemporal_snapshot": {
            "t_ev_utc": spec["bitemporal_snapshot"]["t_ev_utc"],
            "t_disp_utc": spec["bitemporal_snapshot"]["t_disp_utc"],
            "require_t_ev_le_t_disp": bool(
                spec["bitemporal_snapshot"]["require_t_ev_le_t_disp"]
            ),
        },
        "source_hashes": source_hashes,
        "dry_run_control": {
            "seed": seed,
            "n_permutations": int(neg_ctrl["n_permutations"]),
            "n_pairs": int(neg_ctrl["n_pairs"]),
            "grand_mean_contrast_scaled": int(neg_ctrl["grand_mean_contrast_scaled"]),
            "spurious_corroborations": int(neg_ctrl["spurious_corroborations"]),
            "spurious_corroboration_rate": neg_ctrl["spurious_corroboration_rate"],
            "layer0_adversarial_count": int(cross_val["layer0_adversarial_count"]),
            "layer0_regime_ii_leaks": int(cross_val["layer0_regime_ii_leaks"]),
            "preseal_manifest_sha256": cross_val["preseal_manifest_sha256"],
            "dry_run_control_sha256": dry_run_control_sha256,
        },
        "collapse_propositions": {
            "CP1": {
                "title": "Blind Undersizing",
                "trigger_formula": "neg(S_epi) => B_point < U_true under rho_RY != 0 and DEFF > 1",
                "coupled_falsifier": "F1",
                "collapse_probe": {
                    "triggered": cp1_collapse.blind_undersizing_triggered,
                    "deff_cluster": str(cp1_collapse.deff_cluster),
                    "deff_cluster_scaled": cp1_collapse.deff_cluster_scaled,
                    "n_eff": str(cp1_collapse.n_eff),
                    "meng_half_width": _decimal_str(cp1_collapse.meng_half_width, 6),
                    "meng_half_width_scaled": cp1_collapse.meng_half_width_scaled,
                    "shortfall": str(cp1_collapse.shortfall),
                    "binding_mask": cp1_collapse.binding_mask,
                },
                "safeguarded_probe": {
                    "triggered": cp1_safe.blind_undersizing_triggered,
                    "shortfall": str(cp1_safe.shortfall),
                    "binding_mask": cp1_safe.binding_mask,
                },
            },
            "CP2": {
                "title": "Impotent Lucidity Before Ruin",
                "trigger_formula": "neg(S_vital) => TTS_survival <= TTR_eff despite full epistemic lucidity",
                "coupled_falsifier": "F2",
                "collapse_probe": {
                    "triggered": cp2_collapse.impotent_lucidity_triggered,
                    "tts_survival": str(cp2_collapse.tts_survival),
                    "ttr_eff": str(cp2_collapse.ttr_eff),
                    "t_rem_delib": str(cp2_collapse.t_rem_delib),
                    "survival_margin": str(cp2_collapse.survival_margin),
                    "binding_mask": cp2_collapse.binding_mask,
                    "step0_absorbed_mask": cp2_collapse.step0_absorbed_mask,
                },
                "safeguarded_probe": {
                    "triggered": cp2_safe.impotent_lucidity_triggered,
                    "survival_margin": str(cp2_safe.survival_margin),
                    "binding_mask": cp2_safe.binding_mask,
                },
            },
            "CP3": {
                "title": "Cynical Capture and Pillaging",
                "trigger_formula": "neg(S_gov) => proxy_cannibalization or basin_spillover or (testimonial_discounting and limited_liability)",
                "coupled_falsifiers": ["F3", "F5"],
                "collapse_probe": {
                    "triggered": cp3_collapse.cynical_capture_triggered,
                    "proxy_cannibalization": cp3_collapse.proxy_cannibalization,
                    "testimonial_discounting": cp3_collapse.testimonial_discounting,
                    "basin_spillover": cp3_collapse.basin_spillover,
                    "limited_liability_extraction": cp3_collapse.limited_liability_extraction,
                    "theta_basin": str(cp3_collapse.theta_basin),
                    "binding_mask": cp3_collapse.binding_mask,
                },
                "safeguarded_probe": {
                    "triggered": cp3_safe.cynical_capture_triggered,
                    "theta_basin": str(cp3_safe.theta_basin),
                    "binding_mask": cp3_safe.binding_mask,
                },
            },
        },
        "tier_e_cells": tier_e_entries,
        "falsifiers": falsifier_entries,
        "cognitive_queue_bound": {
            "chapter_reference": "Ch. 100",
            "c_human_bits_per_sec": int(C_HUMAN_BITS_PER_SEC),
            "c_human_scaled": C_HUMAN_SCALED,
            "utilization_formula": "rho_cog = B_req / C_human",
            "fluency_latency_formula": "E[N] >= d_bin(1 - beta || alpha) / D_KL(Q_s || P_0)",
            "scenarios": {
                "frugal_nominal": {
                    "b_req_bits_per_sec": str(q_frugal.b_req_bits_per_sec),
                    "rho_cog": str(q_frugal.rho_cog),
                    "rho_cog_scaled": q_frugal.rho_cog_scaled,
                    "queue_stable": q_frugal.queue_stable,
                    "frugal_headroom_met": q_frugal.frugal_headroom_met,
                    "expected_sojourn_sec": str(q_frugal.expected_sojourn_sec),
                    "b_audit_eps_bits": (
                        _decimal_str(q_frugal.b_audit_eps_bits, 6)
                        if q_frugal.b_audit_eps_bits is not None
                        else None
                    ),
                },
                "compliance_dos_overload": {
                    "b_req_bits_per_sec": str(q_dos.b_req_bits_per_sec),
                    "rho_cog": str(q_dos.rho_cog),
                    "rho_cog_scaled": q_dos.rho_cog_scaled,
                    "queue_stable": q_dos.queue_stable,
                    "frugal_headroom_met": q_dos.frugal_headroom_met,
                },
                "fluency_distinct_signal": {
                    "alpha": str(fl_distinct.alpha),
                    "beta": str(fl_distinct.beta),
                    "d_kl_nats": str(fl_distinct.d_kl_nats),
                    "d_bin_nats": _decimal_str(fl_distinct.d_bin_nats, 8),
                    "d_bin_scaled": fl_distinct.d_bin_scaled,
                    "expected_cues_lower_bound": _decimal_str(
                        fl_distinct.expected_cues_lower_bound, 6
                    ),
                    "expected_cues_lower_bound_scaled": fl_distinct.expected_cues_lower_bound_scaled,
                    "expected_detect_latency_sec": _decimal_str(
                        fl_distinct.expected_detect_latency_sec, 6
                    ),
                    "expected_detect_latency_scaled": fl_distinct.expected_detect_latency_scaled,
                    "max_cues_in_headroom": fl_distinct.max_cues_in_headroom,
                    "latency_exceeds_headroom": fl_distinct.latency_exceeds_headroom,
                },
                "fluency_near_mimic": {
                    "alpha": str(fl_mimic.alpha),
                    "beta": str(fl_mimic.beta),
                    "d_kl_nats": str(fl_mimic.d_kl_nats),
                    "d_bin_nats": _decimal_str(fl_mimic.d_bin_nats, 8),
                    "d_bin_scaled": fl_mimic.d_bin_scaled,
                    "expected_cues_lower_bound": _decimal_str(
                        fl_mimic.expected_cues_lower_bound, 6
                    ),
                    "expected_cues_lower_bound_scaled": fl_mimic.expected_cues_lower_bound_scaled,
                    "expected_detect_latency_sec": _decimal_str(
                        fl_mimic.expected_detect_latency_sec, 6
                    ),
                    "expected_detect_latency_scaled": fl_mimic.expected_detect_latency_scaled,
                    "max_cues_in_headroom": fl_mimic.max_cues_in_headroom,
                    "latency_exceeds_headroom": fl_mimic.latency_exceeds_headroom,
                },
            },
        },
        "book_src_mutated": False,
    }
    return manifest


def render_preregistration_markdown(manifest: dict[str, Any]) -> str:
    """Render deterministic OSF/Zenodo-ready ``PREREGISTRATION.md`` from sealed manifest."""
    bitemp = manifest["bitemporal_snapshot"]
    ctrl = manifest["dry_run_control"]
    hashes = manifest["source_hashes"]
    cps = manifest["collapse_propositions"]
    fals = manifest["falsifiers"]
    cog = manifest["cognitive_queue_bound"]
    sc = cog["scenarios"]

    lines = [
        "# Stochology Tier-E Public Pre-Registration Dossier",
        "",
        f"- **Protocol:** `{manifest['protocol_name']}` `v{manifest['protocol_version']}` (`{manifest['protocol_status']}`)",
        f"- **Bitemporal Envelope:** `t_ev_utc = {bitemp['t_ev_utc']}` <= `t_disp_utc = {bitemp['t_disp_utc']}`",
        f"- **Fixed-Point Scale:** `{manifest['fixed_point_scale']}` (exact integer millionths)",
        f"- **Dry-Run Control Digest:** `{ctrl['dry_run_control_sha256']}`",
        "- **Boundary Notice (`AGENTS.md` §IV):** External empirical companion strictly outside `book-src/` (`book_src_mutated = false`).",
        "",
        "## 1. Sealed Source Digests (SHA-256)",
        "",
        "| Artifact | SHA-256 |",
        "| :--- | :--- |",
    ]
    for fname in _SEALED_SOURCE_FILES:
        lines.append(f"| `{fname}` | `{hashes[fname]}` |")

    lines.extend(
        [
            "",
            "## 2. Collapse Propositions 1–3 (Hoop-Test Specifications)",
            "",
            "| ID | Collapse Proposition | Coupled Falsifier(s) | Collapse Triggered | Safeguarded Clear | Binding `AxisMask` |",
            "| :--- | :--- | :--- | :---: | :---: | :---: |",
            (
                f"| `CP1` | {cps['CP1']['title']} | `{cps['CP1']['coupled_falsifier']}` | "
                f"`{cps['CP1']['collapse_probe']['triggered']}` | "
                f"`{not cps['CP1']['safeguarded_probe']['triggered']}` | "
                f"`{cps['CP1']['collapse_probe']['binding_mask']}` (Epi) |"
            ),
            (
                f"| `CP2` | {cps['CP2']['title']} | `{cps['CP2']['coupled_falsifier']}` | "
                f"`{cps['CP2']['collapse_probe']['triggered']}` | "
                f"`{not cps['CP2']['safeguarded_probe']['triggered']}` | "
                f"`{cps['CP2']['collapse_probe']['binding_mask']}` (Vital) |"
            ),
            (
                f"| `CP3` | {cps['CP3']['title']} | `{','.join(cps['CP3']['coupled_falsifiers'])}` | "
                f"`{cps['CP3']['collapse_probe']['triggered']}` | "
                f"`{not cps['CP3']['safeguarded_probe']['triggered']}` | "
                f"`{cps['CP3']['collapse_probe']['binding_mask']}` (Gov) |"
            ),
            "",
            "## 3. Five Canonical Falsifiers (`F1`–`F5`) and Tier-E Cell Coupling",
            "",
            "| Falsifier | Axis | Coupled Tier-E Cells | `MCID` (millionths) | `alpha_test` | `E_trip` | `n_eff_req` | Sunset (days, ext=0) |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for fid in EXPECTED_FALSIFIERS:
        f = fals[fid]
        cells_str = ", ".join(f["coupled_cells"])
        lines.append(
            f"| `{fid}` | `{f['axis']}` | {cells_str} | `{f['mcid_delta_min_scaled']}` | "
            f"`{f['alpha_test']}` | `{f['E_trip']}` | `{f['n_eff_req']}` | "
            f"`{f['inconclusive_sunset_days']}` (`max_ext={f['max_sunset_extensions']}`) |"
        )

    f2_gates = fals["F2"]["shock_gate_checks"]
    lines.extend(
        [
            "",
            f"- **F2 Unilateral Shock-Exposure Gate (`{fals['F2']['unilateral_shock_gate']}`, `alpha_win = {fals['F2']['alpha_win']}`):** "
            f"`T=20, n_eff_shock=60` -> `gate_passed={f2_gates['passing_horizon_T20_n60']['gate_passed']}` "
            f"(`q={f2_gates['passing_horizon_T20_n60']['quiet_run_probability_decimal']}`); "
            f"`T=20, n_eff_shock=20` -> `gate_passed={f2_gates['failing_short_run_T20_n20']['gate_passed']}` "
            f"(`q={f2_gates['failing_short_run_T20_n20']['quiet_run_probability_decimal']}`).",
            f"- **F4 Narrowing Cap:** `max_narrowing_cycles = {fals['F4']['max_narrowing_cycles']}`, "
            f"`require_novel_out_of_sample_boundary_prediction = {fals['F4']['require_novel_out_of_sample_boundary_prediction']}`, "
            f"`narrowing_exhaustion_outcome = {fals['F4']['narrowing_exhaustion_outcome']}`.",
            f"- **Negative Permutation Control:** `seed = {ctrl['seed']}`, `n_permutations = {ctrl['n_permutations']}`, "
            f"`grand_mean_contrast_scaled = {ctrl['grand_mean_contrast_scaled']}`, "
            f"`spurious_corroborations = {ctrl['spurious_corroborations']}` (`rate = {ctrl['spurious_corroboration_rate']}`).",
            "",
            "## 4. Ch. 100 `10 bits/s` Cognitive-Queue Bound",
            "",
            f"- **Capacity Constant:** `C_human = {cog['c_human_bits_per_sec']} bits/s` (`{cog['c_human_scaled']}` scaled millionths).",
            f"- **Queue Utilization:** `{cog['utilization_formula']}` (stable `< 1`, frugal crisis target `< 1/2`).",
            f"- **Sequential Fluency Latency Lower Bound:** `{cog['fluency_latency_formula']}`.",
            "",
            "| Scenario | `B_req` / `D_KL` | `rho_cog` / `d_bin` | Scaled (millionths) | Verdict |",
            "| :--- | :--- | :--- | :---: | :--- |",
            (
                f"| Frugal nominal queue | `B_req = {sc['frugal_nominal']['b_req_bits_per_sec']} bits/s` | "
                f"`rho_cog = {sc['frugal_nominal']['rho_cog']}` | `{sc['frugal_nominal']['rho_cog_scaled']}` | "
                f"`stable={sc['frugal_nominal']['queue_stable']}`, `frugal={sc['frugal_nominal']['frugal_headroom_met']}` |"
            ),
            (
                f"| Compliance-DoS overload | `B_req = {sc['compliance_dos_overload']['b_req_bits_per_sec']} bits/s` | "
                f"`rho_cog = {sc['compliance_dos_overload']['rho_cog']}` | `{sc['compliance_dos_overload']['rho_cog_scaled']}` | "
                f"`stable={sc['compliance_dos_overload']['queue_stable']}` (CP2 overload) |"
            ),
            (
                f"| Fluency distinct signal | `D_KL = {sc['fluency_distinct_signal']['d_kl_nats']} nat` | "
                f"`d_bin = {sc['fluency_distinct_signal']['d_bin_nats']}` | `{sc['fluency_distinct_signal']['expected_detect_latency_scaled']}` | "
                f"`exceeds_headroom={sc['fluency_distinct_signal']['latency_exceeds_headroom']}` |"
            ),
            (
                f"| Fluency near-mimic trap | `D_KL = {sc['fluency_near_mimic']['d_kl_nats']} nat` | "
                f"`d_bin = {sc['fluency_near_mimic']['d_bin_nats']}` | `{sc['fluency_near_mimic']['expected_detect_latency_scaled']}` | "
                f"`exceeds_headroom={sc['fluency_near_mimic']['latency_exceeds_headroom']}` (CP2 trap) |"
            ),
            "",
            "## 5. Deterministic Verification Commands",
            "",
            "```bash",
            "python3 -m unittest discover -s tools/science-protocol -v",
            "python3 tools/science-protocol/preregistration.py --out-dir target/preregistration",
            "sha256sum -c target/preregistration/SHA256SUMS.txt",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def write_preregistration_dossier(
    out_dir: Path,
    protocol_path: Path,
    seed_override: int | None = None,
) -> dict[str, Any]:
    """Generate and seal ``PREREGISTRATION.md``, ``prereg_manifest.json``, and ``SHA256SUMS.txt``."""
    safe_dir = refuse_book_src_path(out_dir)
    manifest = build_preregistration_manifest(protocol_path, seed_override=seed_override)
    markdown_text = render_preregistration_markdown(manifest)
    manifest_text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"

    safe_dir.mkdir(parents=True, exist_ok=True)
    md_path = safe_dir / "PREREGISTRATION.md"
    json_path = safe_dir / "prereg_manifest.json"
    sums_path = safe_dir / "SHA256SUMS.txt"

    md_path.write_text(markdown_text, encoding="utf-8")
    json_path.write_text(manifest_text, encoding="utf-8")

    md_sha = _sha256_file(md_path)
    json_sha = _sha256_file(json_path)
    sums_lines = [
        f"{md_sha}  PREREGISTRATION.md",
        f"{json_sha}  prereg_manifest.json",
    ]
    sums_path.write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    return {
        "status": "SEALED",
        "out_dir": str(safe_dir),
        "files": ["PREREGISTRATION.md", "prereg_manifest.json", "SHA256SUMS.txt"],
        "prereg_manifest_sha256": json_sha,
        "preregistration_md_sha256": md_sha,
        "dry_run_control_sha256": manifest["dry_run_control"]["dry_run_control_sha256"],
        "book_src_mutated": False,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build and seal Stochology Tier-E Public Pre-Registration Dossier."
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Destination directory for sealed dossier (default: target/preregistration/; refuses book-src/).",
    )
    parser.add_argument(
        "--protocol",
        type=Path,
        default=_HERE / "PROTOCOL.toml",
        help="Path to frozen PROTOCOL.toml specification.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional RNG seed overriding PROTOCOL.toml negative permutation control seed.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    summary = write_preregistration_dossier(
        out_dir=args.out_dir,
        protocol_path=args.protocol,
        seed_override=args.seed,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
