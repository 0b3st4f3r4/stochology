"""Unit tests for the external Stochology Tier-E science protocol."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import preregistration  # noqa: E402
import run_pilot  # noqa: E402
from adapters import (  # noqa: E402
    AxisMask,
    BoundedLinearChart,
    CANONICAL_PREPROCESS_ORDER,
    GateRoute,
    Layer0Input,
    MAX_ABS,
    PreSealManifest,
    SCALE,
    UnboundedRationalChart,
    binding_set_within_fwer,
    ensure_bitemporal_order,
    evaluate_layer0_gate,
    evaluate_without_olc,
    mask_leiden_brackets,
)


class ChartMonotonicityTests(unittest.TestCase):
    def test_bounded_linear_chart_anchors_and_strict_monotonicity(self) -> None:
        chart = BoundedLinearChart(s_max=10, tau_native=4, tau_unit=Fraction(1, 2))
        self.assertEqual(chart.evaluate(0), Fraction(0))
        self.assertEqual(chart.evaluate(4), Fraction(1, 2))
        self.assertEqual(chart.evaluate(10), Fraction(1))
        self.assertTrue(
            chart.verify_strict_monotonicity([0, 1, 2, 4, 6, 8, 10])
        )
        self.assertEqual(chart.to_scaled_int(4), 500_000)
        self.assertEqual(chart.to_scaled_int(10), SCALE)

    def test_bounded_linear_chart_rejects_out_of_domain_and_nan(self) -> None:
        chart = BoundedLinearChart(1, Decimal("0.5"), Decimal("0.5"))
        with self.assertRaises(ValueError):
            chart.evaluate(-0.1)
        with self.assertRaises(ValueError):
            chart.evaluate(1.1)
        with self.assertRaises(ValueError):
            chart.evaluate(float("nan"))
        with self.assertRaises(ValueError):
            BoundedLinearChart(1, 1, Decimal("0.5"))
        with self.assertRaises(ValueError):
            BoundedLinearChart(1, Decimal("0.5"), 1)

    def test_unbounded_rational_chart_never_reaches_one_and_stays_strict(self) -> None:
        chart = UnboundedRationalChart(tau_native=2, tau_unit=Fraction(1, 2), scale_k=2)
        self.assertEqual(chart.evaluate(0), Fraction(0))
        self.assertEqual(chart.evaluate(2), Fraction(1, 2))
        samples = [0, Fraction(1, 2), 1, 2, 5, 50, 10**6, 10**18, 10**30]
        self.assertTrue(chart.verify_strict_monotonicity(samples))
        # Even at 10^30 (well past IEEE-754 float64 1.0 saturation), Fraction stays < 1.
        val_huge = chart.evaluate(10**30)
        self.assertLess(val_huge, Fraction(1))
        self.assertGreater(val_huge, chart.evaluate(10**18))
        self.assertLess(chart.to_scaled_int(10**18), SCALE)

    def test_unbounded_rational_chart_default_scale_k_and_validation(self) -> None:
        chart = UnboundedRationalChart(tau_native=3, tau_unit=Fraction(3, 5))
        self.assertEqual(chart.scale_k, Fraction(2))
        self.assertTrue(chart.verify_strict_monotonicity([0, 1, 3, 10, 100]))
        with self.assertRaises(ValueError):
            chart.evaluate(-1)
        with self.assertRaises(ValueError):
            UnboundedRationalChart(tau_native=0, tau_unit=Fraction(1, 2), scale_k=1)
        with self.assertRaises(ValueError):
            UnboundedRationalChart(tau_native=2, tau_unit=Fraction(1, 2), scale_k=0)


class AxisMaskAndFwerTests(unittest.TestCase):
    def test_stoch_core_bit_constants_and_methods(self) -> None:
        self.assertEqual(int(AxisMask.NONE), 0)
        self.assertEqual(int(AxisMask.EPI), 1)
        self.assertEqual(int(AxisMask.VITAL), 2)
        self.assertEqual(int(AxisMask.GOV), 4)
        tied = AxisMask.EPI | AxisMask.GOV
        self.assertEqual(tied.bits(), 5)
        self.assertEqual(tied.count(), 2)
        self.assertTrue(tied.is_tied())
        self.assertFalse(tied.is_empty())
        self.assertTrue(tied.contains("epi"))
        self.assertFalse(tied.contains("vital"))
        self.assertTrue(tied.contains("governance"))

    def test_step0_absorption_and_post_absorption_skip_vital(self) -> None:
        # Absorption at step 0 yields 0 even if epi and gov are present.
        self.assertEqual(
            binding_set_within_fwer((400_000, 400_000, 800_000), 0, absorbed=True, step=0),
            AxisMask.NONE,
        )
        # Absorption at step >= 1 skips Vital (even when Vital is None) and folds Epi/Gov.
        self.assertEqual(
            binding_set_within_fwer((400_000, None, 400_000), 0, absorbed=True, step=1),
            AxisMask.EPI | AxisMask.GOV,
        )
        # Non-absorbed trajectory with missing Vital poisons the fold -> 0.
        self.assertEqual(
            binding_set_within_fwer((400_000, None, 800_000), 0, absorbed=False, step=1),
            AxisMask.NONE,
        )

    def test_fwer_band_monotonicity_and_exact_ties(self) -> None:
        scores = {"epi": 500_000, "vital": 520_000, "gov": 560_000}
        m0 = binding_set_within_fwer(scores, 0)
        m1 = binding_set_within_fwer(scores, 20_000)
        m2 = binding_set_within_fwer(scores, 60_000)
        self.assertEqual(m0, AxisMask.EPI)
        self.assertEqual(m1, AxisMask.EPI | AxisMask.VITAL)
        self.assertEqual(m2, AxisMask.EPI | AxisMask.VITAL | AxisMask.GOV)
        self.assertEqual(m0 & m1, m0)
        self.assertEqual(m1 & m2, m1)

    def test_forbids_float_and_out_of_range_inputs(self) -> None:
        with self.assertRaises(TypeError):
            binding_set_within_fwer((0.5, 0.5, 0.8), 0)
        with self.assertRaises(TypeError):
            binding_set_within_fwer((500_000, 500_000, 800_000), 0.1)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            binding_set_within_fwer((500_000, 500_000, 800_000), -1)
        with self.assertRaises(ValueError):
            binding_set_within_fwer((500_000, 500_000, 800_000), MAX_ABS + 1)
        with self.assertRaises(ValueError):
            binding_set_within_fwer((SCALE + 1, 500_000, 800_000), 0)

    def test_forbids_mixed_int_and_exact_unit_inputs(self) -> None:
        with self.assertRaises(TypeError):
            binding_set_within_fwer(
                (500_000, Fraction(1, 2), Decimal("0.8")),
                Fraction(0),
            )
        with self.assertRaises(TypeError):
            binding_set_within_fwer(
                (Fraction(1, 2), Fraction(1, 2), Fraction(4, 5)),
                0,
            )


class Layer0AndLayer1Tests(unittest.TestCase):
    def test_all_adversarial_triggers_block_regime_ii(self) -> None:
        blocking_cases = [
            (Layer0Input(is_vus=True, pi_i=1), GateRoute.UNILATERAL_PROBE_REFUSAL),
            (
                Layer0Input(variant_classification="VUS", pi_i=1),
                GateRoute.UNILATERAL_PROBE_REFUSAL,
            ),
            (Layer0Input(paraconsistent_both=True), GateRoute.QUARANTINE_III_A),
            (Layer0Input(clinvar_conflicting=True), GateRoute.QUARANTINE_III_A),
            (
                Layer0Input(string_tscore=Decimal("0.92"), string_escore=Decimal("0")),
                GateRoute.QUARANTINE_III_A,
            ),
            (
                Layer0Input(s_max=Decimal("0.31"), tau_ad=Decimal("0.50")),
                GateRoute.UNILATERAL_PROBE_REFUSAL,
            ),
            (
                Layer0Input(extrapolated_beyond_train=True),
                GateRoute.UNILATERAL_PROBE_REFUSAL,
            ),
            (Layer0Input(plddt=Decimal("49.9")), GateRoute.UNILATERAL_PROBE_REFUSAL),
            (Layer0Input(schymanski_level=3), GateRoute.UNILATERAL_PROBE_REFUSAL),
            (Layer0Input(schymanski_level=4), GateRoute.UNILATERAL_PROBE_REFUSAL),
            (
                Layer0Input(col_map_source="IC50", col_map_target="Ki"),
                GateRoute.UNILATERAL_PROBE_REFUSAL,
            ),
            (
                Layer0Input(
                    alphagenome_quantile=Decimal("0.995"),
                    alphagenome_raw_score=Decimal("0.05"),
                ),
                GateRoute.UNILATERAL_PROBE_REFUSAL,
            ),
            (
                Layer0Input(library_spectra_truncated=True),
                GateRoute.UNILATERAL_PROBE_REFUSAL,
            ),
            (
                Layer0Input(relative_score_only=True),
                GateRoute.UNILATERAL_PROBE_REFUSAL,
            ),
            (
                Layer0Input(is_vus=True, lethal_omission_impasse=True),
                GateRoute.STANDPOINT_ESCALATION,
            ),
            (Layer0Input(tampering=True), GateRoute.REGIME_III_B),
        ]
        for inp, expected_route in blocking_cases:
            decision = evaluate_layer0_gate(inp)
            self.assertFalse(decision.regime_ii_allowed)
            self.assertEqual(decision.route, expected_route)
            self.assertTrue(len(decision.reasons) >= 1)

    def test_clean_gates_and_nan_rejection(self) -> None:
        clean = evaluate_layer0_gate(
            s_max=Decimal("0.80"),
            tau_ad=Decimal("0.50"),
            plddt=Decimal("91.0"),
            schymanski_level=1,
            col_map_source="Ki",
            col_map_target="Ki",
            string_tscore=Decimal("0.4"),
            string_escore=Decimal("0.7"),
            alphagenome_quantile=Decimal("0.995"),
            alphagenome_raw_score=Decimal("0.45"),
        )
        self.assertEqual(clean.route, GateRoute.CLEAR_FOR_LAYER1)
        self.assertTrue(clean.regime_ii_allowed)

        with self.assertRaises(ValueError):
            evaluate_layer0_gate(plddt=float("nan"))

    def test_layer1_without_olc_forbids_argmin(self) -> None:
        rep = evaluate_without_olc(
            Decimal("0.0547"),
            None,
            Decimal("0.72"),
            units={"epi": "gnomad_faf95", "vital": "TTS/TTR_eff", "gov": "1-delta_status"},
        )
        self.assertFalse(rep.olc_satisfied)
        self.assertTrue(rep.argmin_forbidden)
        self.assertIsNone(rep.binding_axis)
        self.assertEqual(rep.binding_mask, 0)
        self.assertTrue(rep.native_ratios["epi"]["present"])
        self.assertFalse(rep.native_ratios["vital"]["present"])


class PreSealManifestTests(unittest.TestCase):
    def _valid_kwargs(self) -> dict:
        return {
            "raw_sha256": "f" * 64,
            "preprocessing_steps": CANONICAL_PREPROCESS_ORDER,
            "adduct": "[M+H]+",
            "charge": 1,
            "ms_level": 2,
            "peaks_before": 100,
            "peaks_after": 40,
            "coverage_count_ratio": Fraction(3, 5),
            "coverage_intensity_ratio": Fraction(7, 10),
            "library_spectra_truncated": False,
            "t_ev_utc": "2026-12-13T00:00:00Z",
            "t_disp_utc": "2026-12-13T01:00:00Z",
        }

    def test_immutability_and_canonical_non_commutative_order(self) -> None:
        kw = self._valid_kwargs()
        m1 = PreSealManifest(**kw)
        with self.assertRaises(FrozenInstanceError):
            m1.peaks_after = 10  # type: ignore[misc]

        # Swapping relative_intensity_filter before precursor_isolation_check fails!
        swapped = dict(kw)
        swapped["preprocessing_steps"] = (
            "speciation_explicit",
            "relative_intensity_filter",
            "precursor_isolation_check",
        )
        with self.assertRaises(ValueError):
            PreSealManifest(**swapped)

        # Subsequence omitting noise_floor_filter hashes differently than full pipeline.
        sub = dict(kw)
        sub["preprocessing_steps"] = (
            "speciation_explicit",
            "precursor_isolation_check",
            "relative_intensity_filter",
        )
        m2 = PreSealManifest(**sub)
        self.assertNotEqual(m1.manifest_sha256(), m2.manifest_sha256())

    def test_rejects_silent_defaults_and_bitemporal_inversion(self) -> None:
        base = self._valid_kwargs()
        for bad_adduct in ("", "default", "auto", "unknown", "M+H"):
            bad = dict(base)
            bad["adduct"] = bad_adduct
            with self.assertRaises(ValueError):
                PreSealManifest(**bad)

        bad_dimer = dict(base)
        bad_dimer["adduct"] = "[2M+Na]+"
        bad_dimer["dimer_reduced_to_monomer"] = False
        with self.assertRaises(ValueError):
            PreSealManifest(**bad_dimer)

        for field, val in (("charge", 0), ("ms_level", 0), ("peaks_after", 101)):
            bad = dict(base)
            bad[field] = val
            with self.assertRaises(ValueError):
                PreSealManifest(**bad)

        bad_time = dict(base)
        bad_time["t_ev_utc"] = "2026-12-13T05:00:00Z"
        bad_time["t_disp_utc"] = "2026-12-13T01:00:00Z"
        with self.assertRaises(ValueError):
            PreSealManifest(**bad_time)

        with self.assertRaises(ValueError):
            ensure_bitemporal_order("2026-12-13T02:00:00Z", "2026-12-13T01:00:00Z")


class LeidenMaskingTests(unittest.TestCase):
    def test_masks_square_and_paren_without_leaking_restored_text(self) -> None:
        raw = "imp(eratori) [caesari] [---] [[rasura]] aug(usto) <et>"
        masked = mask_leiden_brackets(raw)
        self.assertNotIn("caesari", masked)
        self.assertNotIn("eratori", masked)
        self.assertNotIn("rasura", masked)
        self.assertNotIn("usto", masked)
        self.assertNotIn("et", masked)
        for ch in "[]()<>":
            self.assertNotIn(ch, masked)
        self.assertIn("???????", masked)  # len("caesari") == 7
        self.assertIn("#", masked)
        self.assertNotIn("##", masked)
        self.assertNotIn("?#", masked)
        self.assertNotIn("#?", masked)

    def test_adjacent_brackets_avoid_marker_collisions_and_unbalanced_raises(self) -> None:
        masked = mask_leiden_brackets("[abc][...]")
        self.assertEqual(masked, "#")
        with self.assertRaises(ValueError):
            mask_leiden_brackets("imp [caesari")

    def test_spaces_preserved_inside_known_length_square_brackets(self) -> None:
        masked = mask_leiden_brackets("senatus [populus que] \u301arasura\u301b romanus")
        self.assertEqual(masked, "senatus ??????? ??? # romanus")
        self.assertFalse(re.search(r"##|\?#|\#\?", masked))


class DryRunAndLiveCliTests(unittest.TestCase):
    def test_dry_run_cli_clean_exit_and_deterministic_seal(self) -> None:
        cmd = [
            sys.executable,
            str(_HERE / "run_pilot.py"),
            "--mode",
            "dry-run",
        ]
        p1 = subprocess.run(cmd, capture_output=True, text=True, check=False)
        p2 = subprocess.run(cmd, capture_output=True, text=True, check=False)
        self.assertEqual(p1.returncode, 0, msg=p1.stderr)
        self.assertEqual(p2.returncode, 0, msg=p2.stderr)
        data1 = json.loads(p1.stdout)
        data2 = json.loads(p2.stdout)
        self.assertEqual(data1["status"], "PASS")
        self.assertFalse(data1["book_src_mutated"])
        self.assertEqual(
            data1["preregistration_manifest"]["canonical_spec_sha256"],
            data2["preregistration_manifest"]["canonical_spec_sha256"],
        )
        self.assertEqual(data1["cross_validation"]["layer0_regime_ii_leaks"], 0)
        self.assertTrue(data1["negative_permutation_control"]["passed"])
        self.assertEqual(data1["negative_permutation_control"]["n_permutations"], 2000)
        self.assertEqual(
            data1["negative_permutation_control"]["grand_mean_contrast_scaled"],
            data2["negative_permutation_control"]["grand_mean_contrast_scaled"],
        )

    def test_protocol_permutation_calibration_and_etrip_coupling(self) -> None:
        import tempfile

        spec, manifest = run_pilot.load_and_validate_protocol(_HERE / "PROTOCOL.toml")
        self.assertEqual(spec["controls"]["negative_permutation"]["n_permutations"], 2000)
        for cell in run_pilot.EXPECTED_CELLS:
            note = spec["tier_e_cells"][cell].get("mcid_delta_min_calibration_note", "")
            self.assertTrue(isinstance(note, str) and len(note.strip()) > 0, cell)
        for fid in run_pilot.EXPECTED_FALSIFIERS:
            fmanifest = manifest["falsifiers"][fid]
            self.assertEqual(
                Fraction(str(fmanifest["E_trip"])) * Fraction(str(fmanifest["alpha_test"])),
                Fraction(1),
            )

        raw_toml = (_HERE / "PROTOCOL.toml").read_text(encoding="utf-8")
        broken_toml = raw_toml.replace("E_trip = 20", "E_trip = 10", 1)
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_path = Path(tmpdir) / "PROTOCOL.toml"
            bad_path.write_text(broken_toml, encoding="utf-8")
            with self.assertRaises(ValueError):
                run_pilot.load_and_validate_protocol(bad_path)

            for label, target, repl in (
                ("bool_sunset", "inconclusive_sunset_days = 180", "inconclusive_sunset_days = true"),
                ("bool_f4_cycles", "max_narrowing_cycles = 1", "max_narrowing_cycles = true"),
                ("zero_perms", "n_permutations = 2000", "n_permutations = 0"),
                ("neg_perms", "n_permutations = 2000", "n_permutations = -5"),
                ("bool_perms", "n_permutations = 2000", "n_permutations = true"),
            ):
                with self.subTest(case=label):
                    self.assertIn(target, raw_toml)
                    mutated = raw_toml.replace(target, repl, 1)
                    bad_path.write_text(mutated, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        run_pilot.load_and_validate_protocol(bad_path)

    def test_live_mode_plan_and_book_src_write_guard(self) -> None:
        cmd = [
            sys.executable,
            str(_HERE / "run_pilot.py"),
            "--mode",
            "live",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(
            sorted(data["live_orchestration"]["cells"].keys()),
            sorted(run_pilot.EXPECTED_CELLS),
        )
        # Writing inside book-src/ must be refused.
        bad_out = _HERE.parents[1] / "book-src" / "should-never-exist.json"
        bad_proc = subprocess.run(
            [sys.executable, str(_HERE / "run_pilot.py"), "--mode", "dry-run", "--out", str(bad_out)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(bad_proc.returncode, 0)
        self.assertFalse(bad_out.exists())


class CollapsePropositionTests(unittest.TestCase):
    def test_cp1_blind_undersizing_and_deff_meng_checks(self) -> None:
        collapsed = preregistration.evaluate_collapse_proposition_1(
            provisioned_reserve=100,
            point_estimate=100,
            partial_id_upper=140,
            rho_ry=Fraction(1, 5),
            sigma_y=25,
            sampling_fraction=Fraction(1, 100),
            n_raw=400,
            m_tilde=10,
            rho_i=Fraction(1, 5),
            s_epi_scaled=100_000,
            s_vital_scaled=750_000,
            s_gov_scaled=800_000,
        )
        self.assertTrue(collapsed.blind_undersizing_triggered)
        self.assertEqual(collapsed.deff_cluster, Fraction(14, 5))
        self.assertEqual(collapsed.deff_cluster_scaled, 2_800_000)
        self.assertEqual(collapsed.n_eff, Fraction(1000, 7))
        self.assertGreater(collapsed.meng_half_width_scaled, 0)
        self.assertGreater(collapsed.shortfall, Fraction(0))
        self.assertEqual(collapsed.binding_mask, int(AxisMask.EPI))

        safe = preregistration.evaluate_collapse_proposition_1(
            provisioned_reserve=200,
            point_estimate=100,
            partial_id_upper=140,
            rho_ry=Fraction(1, 20),
            sigma_y=5,
            sampling_fraction=Fraction(1, 10),
            n_raw=400,
            m_tilde=2,
            rho_i=Fraction(1, 20),
            s_epi_scaled=750_000,
            s_vital_scaled=750_000,
            s_gov_scaled=800_000,
        )
        self.assertFalse(safe.blind_undersizing_triggered)
        self.assertEqual(safe.shortfall, Fraction(0))

    def test_cp2_impotent_lucidity_and_absorption_masks(self) -> None:
        collapsed = preregistration.evaluate_collapse_proposition_2(
            tts_survival=20,
            tau_detect=5,
            tau_delib=12,
            tau_actuate=5,
            s_epi_scaled=900_000,
            s_vital_scaled=100_000,
            s_gov_scaled=850_000,
        )
        self.assertTrue(collapsed.impotent_lucidity_triggered)
        self.assertEqual(collapsed.ttr_eff, Fraction(22))
        self.assertEqual(collapsed.t_rem_delib, Fraction(10))
        self.assertEqual(collapsed.survival_margin, Fraction(-2))
        self.assertEqual(collapsed.binding_mask, int(AxisMask.VITAL))
        self.assertEqual(collapsed.step0_absorbed_mask, int(AxisMask.NONE))

        boundary = preregistration.evaluate_collapse_proposition_2(
            tts_survival=22,
            tau_detect=5,
            tau_delib=12,
            tau_actuate=5,
            s_epi_scaled=900_000,
            s_vital_scaled=200_000,
            s_gov_scaled=850_000,
        )
        self.assertTrue(boundary.impotent_lucidity_triggered)
        self.assertEqual(boundary.survival_margin, Fraction(0))

        safe = preregistration.evaluate_collapse_proposition_2(
            tts_survival=45,
            tau_detect=5,
            tau_delib=12,
            tau_actuate=5,
            s_epi_scaled=850_000,
            s_vital_scaled=800_000,
            s_gov_scaled=820_000,
        )
        self.assertFalse(safe.impotent_lucidity_triggered)
        self.assertEqual(safe.survival_margin, Fraction(23))

    def test_cp3_cynical_capture_and_f2_unilateral_shock_gate(self) -> None:
        captured = preregistration.evaluate_collapse_proposition_3(
            delta_proxy=Fraction(3, 10),
            delta_substantive=Fraction(-1, 20),
            delta_status=Fraction(3, 4),
            theta_basin=Fraction(-1, 5),
            liability_symmetry_ratio=Fraction(1, 10),
            s_epi_scaled=850_000,
            s_vital_scaled=820_000,
            s_gov_scaled=50_000,
        )
        self.assertTrue(captured.cynical_capture_triggered)
        self.assertTrue(captured.proxy_cannibalization)
        self.assertTrue(captured.testimonial_discounting)
        self.assertTrue(captured.basin_spillover)
        self.assertTrue(captured.limited_liability_extraction)
        self.assertEqual(captured.binding_mask, int(AxisMask.GOV))

        safe = preregistration.evaluate_collapse_proposition_3(
            delta_proxy=Fraction(1, 10),
            delta_substantive=Fraction(1, 5),
            delta_status=0,
            theta_basin=Fraction(1, 10),
            liability_symmetry_ratio=1,
            s_epi_scaled=850_000,
            s_vital_scaled=820_000,
            s_gov_scaled=810_000,
        )
        self.assertFalse(safe.cynical_capture_triggered)

        gate_58 = preregistration.evaluate_f2_unilateral_shock_gate(20, 58, Decimal("0.05"))
        gate_59 = preregistration.evaluate_f2_unilateral_shock_gate(20, 59, Decimal("0.05"))
        self.assertFalse(gate_58["gate_passed"])
        self.assertTrue(gate_59["gate_passed"])


class CognitiveQueueAndFluencyTests(unittest.TestCase):
    def test_cognitive_queue_utilization_and_eps_ceiling(self) -> None:
        self.assertEqual(preregistration.C_HUMAN_BITS_PER_SEC, Fraction(10, 1))
        self.assertEqual(preregistration.C_HUMAN_SCALED, 10_000_000)

        frugal = preregistration.evaluate_cognitive_queue_bound(
            packet_bits=6,
            arrival_rate_hz=Fraction(1, 2),
            t_rem_delib_sec=30,
            epsilon=Fraction(1, 20),
        )
        self.assertEqual(frugal.b_req_bits_per_sec, Fraction(3))
        self.assertEqual(frugal.rho_cog, Fraction(3, 10))
        self.assertEqual(frugal.rho_cog_scaled, 300_000)
        self.assertTrue(frugal.queue_stable)
        self.assertTrue(frugal.frugal_headroom_met)
        self.assertEqual(frugal.tau_cog_sec, Fraction(3, 5))
        self.assertEqual(frugal.expected_sojourn_sec, Fraction(6, 7))
        self.assertIsNotNone(frugal.b_audit_eps_bits)
        self.assertIsNotNone(frugal.rho_cog_eps)

        boundary = preregistration.evaluate_cognitive_queue_bound(b_req_bits_per_sec=5)
        self.assertEqual(boundary.rho_cog, Fraction(1, 2))
        self.assertEqual(boundary.rho_cog_scaled, 500_000)
        self.assertTrue(boundary.queue_stable)
        self.assertFalse(boundary.frugal_headroom_met)

        overload = preregistration.evaluate_cognitive_queue_bound(b_req_bits_per_sec=12)
        self.assertEqual(overload.rho_cog, Fraction(6, 5))
        self.assertEqual(overload.rho_cog_scaled, 1_200_000)
        self.assertFalse(overload.queue_stable)
        self.assertFalse(overload.frugal_headroom_met)

        with self.assertRaises(ValueError):
            preregistration.evaluate_cognitive_queue_bound(
                b_req_bits_per_sec=3,
                t_rem_delib_sec=30,
                epsilon=Fraction(1, 2),  # >= e^-1 violates ln(1/eps) > 1
            )

    def test_sequential_fluency_latency_lower_bound(self) -> None:
        d_bin = preregistration.binary_kl_divergence(Fraction(4, 5), Fraction(1, 20))
        self.assertGreater(d_bin, Decimal("1.90"))
        self.assertLess(d_bin, Decimal("1.91"))

        distinct = preregistration.evaluate_fluency_latency_bound(
            alpha=Fraction(1, 20),
            beta=Fraction(1, 5),
            d_kl_nats=Fraction(1, 2),
            b_cue_bits=5,
            tts_survival_sec=40,
            tau_detect_base_sec=5,
            tau_actuate_sec=5,
        )
        self.assertEqual(distinct.tau_cue_sec, Fraction(1, 2))
        self.assertEqual(distinct.max_cues_in_headroom, 60)
        self.assertFalse(distinct.latency_exceeds_headroom)
        self.assertGreater(distinct.expected_cues_lower_bound_scaled, 3_800_000)

        near_mimic = preregistration.evaluate_fluency_latency_bound(
            alpha=Fraction(1, 20),
            beta=Fraction(1, 5),
            d_kl_nats=Fraction(1, 100),
            b_cue_bits=10,
            tts_survival_sec=40,
            tau_detect_base_sec=5,
            tau_actuate_sec=5,
        )
        self.assertEqual(near_mimic.tau_cue_sec, Fraction(1))
        self.assertTrue(near_mimic.latency_exceeds_headroom)
        self.assertGreater(near_mimic.expected_detect_latency_scaled, 190_000_000)

        with self.assertRaises(ValueError):
            preregistration.evaluate_fluency_latency_bound(
                alpha=Fraction(1, 2),
                beta=Fraction(3, 5),  # 1 - beta = 0.4 <= alpha = 0.5 invalid
                d_kl_nats=1,
                b_cue_bits=5,
            )


class PreregistrationBundleTests(unittest.TestCase):
    def test_deterministic_dossier_sealing_and_checksums(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out1 = Path(tmpdir) / "bundle1"
            out2 = Path(tmpdir) / "bundle2"
            cmd1 = [
                sys.executable,
                str(_HERE / "preregistration.py"),
                "--out-dir",
                str(out1),
            ]
            cmd2 = [
                sys.executable,
                str(_HERE / "preregistration.py"),
                "--out-dir",
                str(out2),
            ]
            p1 = subprocess.run(cmd1, capture_output=True, text=True, check=False)
            p2 = subprocess.run(cmd2, capture_output=True, text=True, check=False)
            self.assertEqual(p1.returncode, 0, msg=p1.stderr)
            self.assertEqual(p2.returncode, 0, msg=p2.stderr)

            sum1 = json.loads(p1.stdout)
            sum2 = json.loads(p2.stdout)
            self.assertEqual(sum1["status"], "SEALED")
            self.assertFalse(sum1["book_src_mutated"])
            self.assertEqual(sum1["prereg_manifest_sha256"], sum2["prereg_manifest_sha256"])
            self.assertEqual(sum1["preregistration_md_sha256"], sum2["preregistration_md_sha256"])
            self.assertEqual(sum1["dry_run_control_sha256"], sum2["dry_run_control_sha256"])

            for fname in ("PREREGISTRATION.md", "prereg_manifest.json", "SHA256SUMS.txt"):
                self.assertTrue((out1 / fname).is_file(), fname)
                self.assertEqual((out1 / fname).read_bytes(), (out2 / fname).read_bytes(), fname)

            manifest = json.loads((out1 / "prereg_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["protocol_version"], "1.0.0")
            self.assertEqual(
                set(manifest["collapse_propositions"].keys()),
                {"CP1", "CP2", "CP3"},
            )
            self.assertEqual(
                list(manifest["falsifiers"].keys()),
                list(run_pilot.EXPECTED_FALSIFIERS),
            )
            self.assertEqual(manifest["dry_run_control"]["n_permutations"], 2000)
            self.assertEqual(manifest["cognitive_queue_bound"]["c_human_bits_per_sec"], 10)
            for src_name, expected_hash in manifest["source_hashes"].items():
                actual_hash = hashlib.sha256((_HERE / src_name).read_bytes()).hexdigest()
                self.assertEqual(expected_hash, actual_hash, src_name)

            sums_lines = (out1 / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(sums_lines), 2)
            for line in sums_lines:
                digest, fname = line.split("  ", 1)
                self.assertEqual(digest, hashlib.sha256((out1 / fname).read_bytes()).hexdigest())

    def test_refuses_writing_inside_book_src(self) -> None:
        bad_dir = _HERE.parents[1] / "book-src" / "forbidden-prereg"
        with self.assertRaises(ValueError):
            preregistration.refuse_book_src_path(bad_dir)
        with self.assertRaises(ValueError):
            preregistration.write_preregistration_dossier(bad_dir, _HERE / "PROTOCOL.toml")

        proc = subprocess.run(
            [
                sys.executable,
                str(_HERE / "preregistration.py"),
                "--out-dir",
                str(bad_dir),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertFalse(bad_dir.exists())


if __name__ == "__main__":
    unittest.main()
