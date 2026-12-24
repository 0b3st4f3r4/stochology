#!/usr/bin/env python3
"""Pre-registered empirical pilot runner for Stochology Tier-E cells.

Executes strictly outside ``book-src/`` (``AGENTS.md`` §IV):
- ``--mode dry-run``: validates ``PROTOCOL.toml``, emits a sealed SHA-256
  pre-registration manifest, cross-validates Layers 0-2, runs a deterministic
  fixed-seed negative permutation control, and prints a structured JSON report.
- ``--mode live``: inspects and orchestrates clean Tier-E hooks across the five
  ``science-overview`` plugin families (``scientific-literature``, ``genomics``,
  ``structural-biology``, ``chemistry``, ``mass-spectrometry``) with bitemporal
  stamping and Layer 0 anti-pseudoscience gates.
"""

from __future__ import annotations

import argparse
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tomllib
from typing import Any

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from adapters import (  # noqa: E402
    AxisMask,
    BoundedLinearChart,
    GateRoute,
    PreSealManifest,
    SCALE,
    UnboundedRationalChart,
    binding_set_within_fwer,
    ensure_bitemporal_order,
    evaluate_layer0_gate,
    evaluate_without_olc,
    mask_leiden_brackets,
)

EXPECTED_CELLS: tuple[str, ...] = (
    "scientific-literature",
    "genomics",
    "structural-biology",
    "chemistry",
    "mass-spectrometry",
)
EXPECTED_FALSIFIERS: tuple[str, ...] = ("F1", "F2", "F3", "F4", "F5")

LIVE_HOOK_SPECS: dict[str, dict[str, Any]] = {
    "scientific-literature": {
        "plugin_dir": "scientific-literature",
        "skills": [
            "literature_search_openalex",
            "pubmed_database",
            "literature_search_europepmc",
            "clinical_trials_database",
            "openfda_database",
            "citation_checker",
            "dataset_curator",
            "predictingthepast",
        ],
        "wrapper": "mask_leiden_brackets before predictingthepast/scripts/preprocess.py",
        "falsifiers": ["F2", "F3"],
    },
    "genomics": {
        "plugin_dir": "genomics",
        "skills": [
            "clinvar_database",
            "gnomad_database",
            "opentargets_database",
            "alphagenome_variant_impact_score",
            "quickgo_database",
        ],
        "wrapper": "Layer 0 VUS (pi_i=1), ClinVar conflict, AlphaGenome |raw_score| gate",
        "falsifiers": ["F1"],
    },
    "structural-biology": {
        "plugin_dir": "structural-biology",
        "skills": [
            "pdb_database",
            "alphafold_database_fetch_and_analyze",
            "reactome_database",
            "string_database",
            "uniprot_database",
        ],
        "wrapper": "4-level ladder PDB>AF>Reactome>STRING + IDP pLDDT<50 + STRING escore=0 gate",
        "falsifiers": ["F4"],
    },
    "chemistry": {
        "plugin_dir": "chemistry",
        "skills": [
            "chembl_database",
            "cheminformatics_core",
            "cheminformatics_ml",
            "cheminformatics_physics",
            "rdkit_general",
        ],
        "wrapper": "Dual AD (S_max >= tau_AD) + --col-map IC50!=Ki gate + Bemis-Murcko/temporal split",
        "falsifiers": ["F1", "F4", "F5"],
    },
    "mass-spectrometry": {
        "plugin_dir": "mass-spectrometry",
        "skills": [
            "spectrum_preprocessing",
            "spectral_coverage",
            "adduct_mass",
            "rdkit_smiles_validation",
            "metfrag",
            "magma",
        ],
        "wrapper": "PreSealManifest (non-commutative, no silent defaults) + Schymanski 1-5 + no score=1.0",
        "falsifiers": ["F1", "F3", "F4"],
    },
}


def load_and_validate_protocol(protocol_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """Load ``PROTOCOL.toml``, verify invariants, and compute sealed SHA-256 digests."""
    raw_bytes = protocol_path.read_bytes()
    protocol_file_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    spec = tomllib.loads(raw_bytes.decode("utf-8"))

    proto = spec.get("protocol", {})
    if proto.get("version") != "1.0.0":
        raise ValueError(f"Expected protocol version '1.0.0', got {proto.get('version')!r}")
    if proto.get("fixed_point_scale") != SCALE:
        raise ValueError("Protocol fixed_point_scale must match adapters.SCALE (1_000_000)")

    bitemp = spec.get("bitemporal_snapshot", {})
    if not bitemp.get("require_t_ev_le_t_disp"):
        raise ValueError("bitemporal_snapshot.require_t_ev_le_t_disp must be true")
    ensure_bitemporal_order(bitemp["t_ev_utc"], bitemp["t_disp_utc"])

    cells = spec.get("tier_e_cells", {})
    missing_cells = [c for c in EXPECTED_CELLS if c not in cells]
    if missing_cells:
        raise ValueError(f"Missing Tier-E cells in PROTOCOL.toml: {missing_cells}")
    for cell in EXPECTED_CELLS:
        cal_note = cells[cell].get("mcid_delta_min_calibration_note")
        if not isinstance(cal_note, str) or not cal_note.strip():
            raise ValueError(
                f"tier_e_cells.{cell}.mcid_delta_min_calibration_note must be a non-empty string"
            )

    falsifiers = spec.get("falsifiers", {})
    missing_falsifiers = [f for f in EXPECTED_FALSIFIERS if f not in falsifiers]
    if missing_falsifiers:
        raise ValueError(f"Missing falsifiers in PROTOCOL.toml: {missing_falsifiers}")

    for fid in EXPECTED_FALSIFIERS:
        fspec = falsifiers[fid]
        alpha_raw = fspec.get("alpha_test")
        e_trip_raw = fspec.get("E_trip")
        if alpha_raw is None or isinstance(alpha_raw, bool):
            raise ValueError(f"{fid}.alpha_test must be declared")
        if e_trip_raw is None or isinstance(e_trip_raw, bool):
            raise ValueError(f"{fid}.E_trip must be declared")
        alpha_frac = Fraction(str(alpha_raw))
        e_trip_frac = Fraction(str(e_trip_raw))
        if not (Fraction(0) < alpha_frac <= Fraction(1)):
            raise ValueError(f"{fid}.alpha_test must be in (0, 1], got {alpha_raw!r}")
        if e_trip_frac * alpha_frac != Fraction(1):
            raise ValueError(
                f"{fid}.E_trip ({e_trip_raw!r}) must satisfy E_trip * alpha_test == 1 (alpha_test={alpha_raw!r})"
            )
        sunset = fspec.get("inconclusive_sunset_days")
        if isinstance(sunset, bool) or not isinstance(sunset, int) or sunset <= 0:
            raise ValueError(f"{fid}.inconclusive_sunset_days must be a positive integer")
        max_ext = fspec.get("max_sunset_extensions")
        if isinstance(max_ext, bool) or max_ext != 0:
            raise ValueError(f"{fid}.max_sunset_extensions must be 0 (no indefinite extension)")
        if fid == "F4":
            cycles = fspec.get("max_narrowing_cycles")
            if isinstance(cycles, bool) or not isinstance(cycles, int) or cycles < 1 or cycles > 2:
                raise ValueError(f"F4.max_narrowing_cycles must be pre-registered in 1..2, got {cycles!r}")

    neg_ctrl = spec.get("controls", {}).get("negative_permutation", {})
    if isinstance(neg_ctrl, dict) and "n_permutations" in neg_ctrl:
        n_perms = neg_ctrl.get("n_permutations")
        if isinstance(n_perms, bool) or not isinstance(n_perms, int) or n_perms < 1:
            raise ValueError(
                f"controls.negative_permutation.n_permutations must be an integer >= 1, got {n_perms!r}"
            )

    holdouts = spec.get("holdout_protocols", {})
    if holdouts.get("chemistry", {}).get("split_strategy") != "bemis_murcko_scaffold":
        raise ValueError("Chemistry holdout must enforce bemis_murcko_scaffold")
    if holdouts.get("chemistry", {}).get("temporal_invariant") != "max(t_train) < min(t_test)":
        raise ValueError("Chemistry holdout must enforce max(t_train) < min(t_test)")
    if set(holdouts.get("genomics", {}).get("disjoint_dimensions", [])) != {
        "chromosome",
        "gene",
        "ancestry",
    }:
        raise ValueError("Genomics holdout must enforce chromosome/gene/ancestry disjoint dimensions")

    canonical_json = json.dumps(spec, sort_keys=True, separators=(",", ":")).encode("utf-8")
    canonical_spec_sha256 = hashlib.sha256(canonical_json).hexdigest()

    manifest = {
        "protocol_name": proto["name"],
        "protocol_version": proto["version"],
        "status": proto["status"],
        "t_ev_utc": bitemp["t_ev_utc"],
        "t_disp_utc": bitemp["t_disp_utc"],
        "protocol_file_sha256": protocol_file_sha256,
        "canonical_spec_sha256": canonical_spec_sha256,
        "tier_e_cells": list(EXPECTED_CELLS),
        "falsifiers": {
            fid: {
                "axis": falsifiers[fid]["axis"],
                "alpha_test": str(falsifiers[fid]["alpha_test"]),
                "E_trip": falsifiers[fid]["E_trip"],
                "inconclusive_sunset_days": falsifiers[fid]["inconclusive_sunset_days"],
                "max_sunset_extensions": falsifiers[fid]["max_sunset_extensions"],
                **(
                    {"max_narrowing_cycles": falsifiers[fid]["max_narrowing_cycles"]}
                    if fid == "F4"
                    else {}
                ),
            }
            for fid in EXPECTED_FALSIFIERS
        },
    }
    return spec, manifest


def run_layer_cross_validation(spec: dict[str, Any]) -> dict[str, Any]:
    """Cross-validate Layers 0-2, PreSealManifest, and Leiden bracket masking."""
    adversarial_cases: list[tuple[str, dict[str, Any], GateRoute]] = [
        ("vus_pi_1", {"is_vus": True, "pi_i": 1}, GateRoute.UNILATERAL_PROBE_REFUSAL),
        ("clinvar_both", {"clinvar_conflicting": True}, GateRoute.QUARANTINE_III_A),
        (
            "string_tscore_only",
            {"string_tscore": Decimal("0.85"), "string_escore": Decimal("0")},
            GateRoute.QUARANTINE_III_A,
        ),
        (
            "out_of_ad_s_max",
            {"s_max": Decimal("0.25"), "tau_ad": Decimal("0.40")},
            GateRoute.UNILATERAL_PROBE_REFUSAL,
        ),
        (
            "extrapolated_beyond_train",
            {"extrapolated_beyond_train": True},
            GateRoute.UNILATERAL_PROBE_REFUSAL,
        ),
        (
            "idp_plddt_lt_50",
            {"plddt": Decimal("42.3")},
            GateRoute.UNILATERAL_PROBE_REFUSAL,
        ),
        (
            "schymanski_level_3",
            {"schymanski_level": 3},
            GateRoute.UNILATERAL_PROBE_REFUSAL,
        ),
        (
            "col_map_ic50_vs_ki",
            {"col_map_source": "IC50", "col_map_target": "Ki"},
            GateRoute.UNILATERAL_PROBE_REFUSAL,
        ),
        (
            "alphagenome_artifact",
            {
                "alphagenome_quantile": Decimal("0.995"),
                "alphagenome_raw_score": Decimal("0.04"),
            },
            GateRoute.UNILATERAL_PROBE_REFUSAL,
        ),
        (
            "vus_lethal_escalation",
            {"is_vus": True, "lethal_omission_impasse": True},
            GateRoute.STANDPOINT_ESCALATION,
        ),
    ]

    layer0_results: list[dict[str, Any]] = []
    for label, params, expected_route in adversarial_cases:
        dec = evaluate_layer0_gate(**params)
        if dec.regime_ii_allowed:
            raise AssertionError(f"Layer 0 leaked Regime II for {label}")
        if dec.route != expected_route:
            raise AssertionError(f"Expected {expected_route} for {label}, got {dec.route}")
        layer0_results.append(
            {
                "case": label,
                "route": dec.route.value,
                "regime_ii_allowed": dec.regime_ii_allowed,
                "reasons": list(dec.reasons),
            }
        )

    clear_dec = evaluate_layer0_gate(
        s_max=Decimal("0.75"),
        tau_ad=Decimal("0.40"),
        plddt=Decimal("88.5"),
        schymanski_level=1,
        col_map_source="Ki",
        col_map_target="Ki",
    )
    if clear_dec.route != GateRoute.CLEAR_FOR_LAYER1:
        raise AssertionError(f"Expected ClearForLayer1, got {clear_dec.route}")

    no_olc = evaluate_without_olc(
        Decimal("0.0547"),
        Decimal("1.4"),
        Decimal("0.85"),
        units={"epi": "faf95", "vital": "TTS/TTR_eff", "gov": "1-delta_status"},
    )
    if no_olc.olc_satisfied or not no_olc.argmin_forbidden or no_olc.binding_axis is not None:
        raise AssertionError("Layer 1 No-OLC invariant violated")

    l2_cfg = spec["layer2_charts"]
    tau_unit = Fraction(l2_cfg["common_tau_unit_num"], l2_cfg["common_tau_unit_den"])
    b_chart = BoundedLinearChart(
        Decimal(l2_cfg["bounded_defaults"]["s_max"]),
        Decimal(l2_cfg["bounded_defaults"]["tau_native"]),
        tau_unit,
    )
    u_chart = UnboundedRationalChart(
        Decimal(l2_cfg["unbounded_defaults"]["tau_native"]),
        tau_unit,
        Decimal(l2_cfg["unbounded_defaults"]["scale_k"]),
    )
    b_chart.verify_strict_monotonicity([0, Decimal("0.2"), Decimal("0.5"), Decimal("0.8"), 1])
    u_chart.verify_strict_monotonicity([0, 1, 2, 10, 1000, 10**18])

    mask_tie = binding_set_within_fwer((500_000, 500_000, 800_000), 0)
    mask_band = binding_set_within_fwer((500_000, 520_000, 800_000), 25_000)
    mask_step0_abs = binding_set_within_fwer((500_000, 500_000, 800_000), 0, absorbed=True, step=0)
    mask_step1_abs = binding_set_within_fwer((500_000, None, 500_000), 0, absorbed=True, step=1)
    mask_missing = binding_set_within_fwer((500_000, None, 800_000), 0, absorbed=False, step=1)
    if (
        mask_tie != (AxisMask.EPI | AxisMask.VITAL)
        or mask_band != (AxisMask.EPI | AxisMask.VITAL)
        or mask_step0_abs != AxisMask.NONE
        or mask_step1_abs != (AxisMask.EPI | AxisMask.GOV)
        or mask_missing != AxisMask.NONE
    ):
        raise AssertionError("Layer 2 AxisMask parity check failed")

    manifest = PreSealManifest(
        raw_sha256="a" * 64,
        preprocessing_steps=(
            "speciation_explicit",
            "precursor_isolation_check",
            "noise_floor_filter",
            "relative_intensity_filter",
        ),
        adduct="[M+H]+",
        charge=1,
        ms_level=2,
        peaks_before=120,
        peaks_after=48,
        coverage_count_ratio=Fraction(3, 4),
        coverage_intensity_ratio=Fraction(4, 5),
        library_spectra_truncated=False,
        t_ev_utc=spec["bitemporal_snapshot"]["t_ev_utc"],
        t_disp_utc=spec["bitemporal_snapshot"]["t_disp_utc"],
    )
    leiden_masked = mask_leiden_brackets("imp(eratori) [caesari] [...] aug(usto)")
    if "caesari" in leiden_masked or "eratori" in leiden_masked or "???????" not in leiden_masked:
        raise AssertionError(f"Unexpected Leiden masking output: {leiden_masked!r}")

    return {
        "layer0_adversarial_count": len(layer0_results),
        "layer0_regime_ii_leaks": 0,
        "layer0_cases": layer0_results,
        "layer1_no_olc": {
            "olc_satisfied": no_olc.olc_satisfied,
            "argmin_forbidden": no_olc.argmin_forbidden,
            "binding_axis": no_olc.binding_axis,
        },
        "layer2": {
            "bounded_chart_at_tau": str(b_chart.evaluate(b_chart.tau_native)),
            "unbounded_chart_at_1e18_lt_1": bool(u_chart.evaluate(10**18) < Fraction(1)),
            "axis_mask_tie_bits": int(mask_tie),
            "axis_mask_step0_absorbed_bits": int(mask_step0_abs),
            "axis_mask_step1_absorbed_bits": int(mask_step1_abs),
            "axis_mask_missing_bits": int(mask_missing),
        },
        "preseal_manifest_sha256": manifest.manifest_sha256(),
        "leiden_masking_sample": leiden_masked,
    }


def run_negative_permutation_control(spec: dict[str, Any], seed: int) -> dict[str, Any]:
    """Run deterministic axis/label permutation control using exact integer arithmetic."""
    ctrl = spec["controls"]["negative_permutation"]
    n_perms_raw = ctrl["n_permutations"]
    if isinstance(n_perms_raw, bool) or not isinstance(n_perms_raw, int) or n_perms_raw < 1:
        raise ValueError(
            f"controls.negative_permutation.n_permutations must be an integer >= 1, got {n_perms_raw!r}"
        )
    n_perms = n_perms_raw
    max_abs_mean_scaled = int(ctrl["max_null_abs_mean_contrast_scaled"])
    max_spurious_rate = Fraction(ctrl["max_spurious_corroboration_rate"])
    mcid_f1 = int(spec["falsifiers"]["F1"]["mcid_delta_min_scaled"])

    rng = random.Random(seed)
    # Paired null cohort in scaled millionths (balanced symmetric deviations around 0).
    base_diffs_scaled = [
        -40_000,
        40_000,
        -25_000,
        25_000,
        -15_000,
        15_000,
        -10_000,
        10_000,
        -30_000,
        30_000,
        -20_000,
        20_000,
        -35_000,
        35_000,
        -5_000,
        5_000,
        -45_000,
        45_000,
        -12_000,
        12_000,
    ]
    n_pairs = len(base_diffs_scaled)

    perm_means_scaled: list[int] = []
    spurious_corroborations = 0
    for _ in range(n_perms):
        # Randomly flip arm/axis assignments (+1 / -1) and permute order.
        signed = [d * rng.choice((-1, 1)) for d in base_diffs_scaled]
        rng.shuffle(signed)
        mean_scaled = sum(signed) // n_pairs
        perm_means_scaled.append(mean_scaled)
        if mean_scaled >= mcid_f1:
            spurious_corroborations += 1

    grand_mean_scaled = sum(perm_means_scaled) // n_perms
    spurious_rate = Fraction(spurious_corroborations, n_perms)

    if abs(grand_mean_scaled) > max_abs_mean_scaled:
        raise AssertionError(
            f"Negative permutation grand mean {grand_mean_scaled} exceeded {max_abs_mean_scaled}"
        )
    if spurious_rate > max_spurious_rate:
        raise AssertionError(
            f"Negative permutation spurious rate {spurious_rate} exceeded {max_spurious_rate}"
        )

    return {
        "seed": seed,
        "n_permutations": n_perms,
        "n_pairs": n_pairs,
        "grand_mean_contrast_scaled": grand_mean_scaled,
        "max_allowed_abs_mean_scaled": max_abs_mean_scaled,
        "spurious_corroborations": spurious_corroborations,
        "spurious_corroboration_rate": str(spurious_rate),
        "passed": True,
    }


def inspect_live_hooks(
    spec: dict[str, Any],
    cells: list[str],
    plugins_root: Path,
    execute_live: bool,
) -> dict[str, Any]:
    """Inspect and optionally execute safe Tier-E plugin hooks."""
    bitemp = spec["bitemporal_snapshot"]
    ensure_bitemporal_order(bitemp["t_ev_utc"], bitemp["t_disp_utc"])

    cell_reports: dict[str, Any] = {}
    for cell in cells:
        hook = LIVE_HOOK_SPECS[cell]
        cell_dir = plugins_root / hook["plugin_dir"]
        skills_dir = cell_dir / "skills"
        found_skills = [
            skill for skill in hook["skills"] if (skills_dir / skill / "SKILL.md").is_file()
        ]
        report: dict[str, Any] = {
            "plugin_root_present": cell_dir.is_dir(),
            "skills_configured": hook["skills"],
            "skills_detected": found_skills,
            "coupled_falsifiers": hook["falsifiers"],
            "anti_pseudoscience_wrapper": hook["wrapper"],
            "execution_status": "dry-plan-ready",
        }
        if execute_live and cell == "scientific-literature":
            pre_script = skills_dir / "predictingthepast" / "scripts" / "preprocess.py"
            if pre_script.is_file():
                masked = mask_leiden_brackets(
                    "imperator caesar [augustus] pontifex maximus tribunic(ia) potest[ate]"
                )
                proc = subprocess.run(
                    [sys.executable, str(pre_script), "--language", "latin", "--input", masked],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
                report["execution_status"] = "executed-readonly" if proc.returncode == 0 else "error"
                report["probe_exit_code"] = proc.returncode
                report["masked_input"] = masked
                report["probe_stdout"] = proc.stdout.strip()
            else:
                report["execution_status"] = "skipped-plugin-script-not-found"
        elif execute_live:
            report["execution_status"] = (
                "ready-requires-explicit-db-query-args"
                if cell_dir.is_dir()
                else "skipped-plugin-not-installed"
            )
        cell_reports[cell] = report

    return {
        "mode": "live",
        "execute_live": execute_live,
        "plugins_root": str(plugins_root),
        "bitemporal_envelope": {
            "t_ev_utc": bitemp["t_ev_utc"],
            "t_disp_utc": bitemp["t_disp_utc"],
            "verified": True,
        },
        "cells": cell_reports,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run Stochology pre-registered Tier-E science protocol."
    )
    parser.add_argument(
        "--mode",
        choices=("dry-run", "live"),
        default="dry-run",
        help="Execution mode: dry-run (offline validation & permutation) or live (Tier-E hooks).",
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
        help="Optional explicit RNG seed overriding PROTOCOL.toml negative control seed.",
    )
    parser.add_argument(
        "--cells",
        default="all",
        help="Comma-separated Tier-E cells or 'all' (default: all).",
    )
    parser.add_argument(
        "--plugins-root",
        type=Path,
        default=Path(
            os.environ.get(
                "STOCH_SCIENCE_PLUGINS_DIR",
                str(Path.home() / ".gemini" / "config" / "plugins"),
            )
        ),
        help="Root directory of installed science plugins for --mode live.",
    )
    parser.add_argument(
        "--execute-live",
        action="store_true",
        help="In --mode live, run safe read-only probes when plugin scripts exist locally.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional output file path for JSON report (never inside book-src/).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    spec, manifest = load_and_validate_protocol(args.protocol)
    if args.cells == "all":
        selected_cells = list(EXPECTED_CELLS)
    else:
        selected_cells = [c.strip() for c in args.cells.split(",") if c.strip()]
        invalid = [c for c in selected_cells if c not in EXPECTED_CELLS]
        if invalid or not selected_cells:
            raise ValueError(f"Invalid Tier-E cell selection: {selected_cells!r}")

    seed = (
        int(args.seed)
        if args.seed is not None
        else int(spec["controls"]["negative_permutation"]["seed"])
    )

    if args.mode == "dry-run":
        report: dict[str, Any] = {
            "mode": "dry-run",
            "status": "PASS",
            "preregistration_manifest": manifest,
            "cross_validation": run_layer_cross_validation(spec),
            "negative_permutation_control": run_negative_permutation_control(spec, seed),
            "selected_cells": selected_cells,
            "book_src_mutated": False,
        }
    else:
        report = {
            "status": "PASS",
            "preregistration_manifest": manifest,
            "cross_validation": run_layer_cross_validation(spec),
            "live_orchestration": inspect_live_hooks(
                spec, selected_cells, args.plugins_root, args.execute_live
            ),
            "book_src_mutated": False,
        }

    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.out is not None:
        resolved = args.out.resolve()
        if "book-src" in resolved.parts:
            raise ValueError("Refusing to write pilot output inside book-src/")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    sys.exit(main())
