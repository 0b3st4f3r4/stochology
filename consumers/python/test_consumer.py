"""Unit tests for the Python ABI v3 reference consumer (`D1`-`D14` + parity + separation)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
import hashlib
from pathlib import Path
import sys
import unittest

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from adapter import (
    ABI_VERSION,
    ARENA_HEADER_BYTES,
    ARENA_STEP_BYTES,
    AXIS_MASK_EPI,
    AXIS_MASK_GOV,
    AbiError,
    AxisMask,
    BILATERAL_COUPLING_BYTES,
    BILATERAL_COUPLING_STRUCT,
    BILATERAL_OUT_BYTES,
    BILATERAL_OUT_STRUCT,
    BilateralCoupling,
    Core,
    DIAGNOSIS_OUT_BYTES,
    DIAGNOSIS_OUT_STRUCT,
    DIGEST_BYTES,
    DiagnosisView,
    E_CALLER_CONTRACT,
    MAX_ABS,
    MAX_STEPS,
    REGIME_OUT_BYTES,
    REGIME_OUT_STRUCT,
    STATE_REC_BYTES,
    STATE_REC_STRUCT,
    STEP_TRIPLE_BYTES,
    STEP_TRIPLE_STRUCT,
    StateRec,
    StepTriple,
    VERDICT_OUT_BYTES,
    VERDICT_OUT_STRUCT,
    VerdictOutWire,
    action_set,
    arena_bytes,
    assert_base,
    binding_set_within,
    decode_bilateral_coupling,
    decode_bilateral_out,
    decode_diagnosis_out,
    decode_regime,
    decode_state_rec,
    decode_step_triple,
    decode_verdict,
    encode_bilateral_coupling,
    encode_state_rec,
    encode_step_triple,
    find_repo_root,
    load_abi_config,
    open_core,
    to_safe_number,
)


def base_state(**overrides: object) -> StateRec:
    """Return a valid sealed `StateRec` baseline with optional field overrides."""
    defaults = StateRec(
        instrument=0,
        missing_slot=0,
        l=0,
        u=1400,
        c=400,
        b=0,
        r=0,
        tts=11,
        ttr_eff=10,
        n_eff=1000,
        defect=0,
        reversible=1,
        gov_corrupt=0,
        vital_floor=0,
        gov_floor=0,
        tape=1,
        site=0,
        accept_threshold=100_000,
        band_width=50_000,
        guard=(500_000, 500_000, 500_000, 500_000, 500_000, 500_000, 500_000),
        budget=1000,
        elapsed=10,
        proposition=0,
        step_index=-1,
        lethal_omission=0,
        reopen_sealed=0,
        clocks_missing=0,
        basin_unverified=0,
    )
    return replace(defaults, **overrides)  # type: ignore[arg-type]


class TestDivergencePoints(unittest.TestCase):
    """Fourteen divergence-point tests (`D1`-`D14`) matching `adapters/ts/adapter.test.ts`."""

    _cached_core: Core | None = None

    @classmethod
    def tearDownClass(cls) -> None:
        if cls._cached_core is not None:
            cls._cached_core.close()
            cls._cached_core = None

    @property
    def core(self) -> Core:
        if type(self)._cached_core is None:
            type(self)._cached_core = open_core()
        return type(self)._cached_core

    def assertAbiError(
        self,
        fn: object,
        abi_code: str,
        core_code: int | None = None,
    ) -> AbiError:
        with self.assertRaises(AbiError) as ctx:
            fn()  # type: ignore[operator]
        self.assertEqual(ctx.exception.abi_code, abi_code)
        if core_code is not None:
            self.assertEqual(ctx.exception.core_code, core_code)
        return ctx.exception

    def test_D01_i64_crosses_as_int_and_safe_number_refuses_2_pow_53(self) -> None:
        self.assertIs(type(self.core.version), int)
        self.assertEqual(self.core.version, ABI_VERSION)
        self.assertEqual(to_safe_number(9007199254740991), 9007199254740991)
        self.assertAbiError(lambda: to_safe_number(9007199254740992), "E_SAFE_INT_PRECISION")
        self.assertAbiError(lambda: self.core.step(base_state(l=0.5)), "E_INT_REQUIRED")
        self.assertAbiError(lambda: self.core.step(base_state(l=True)), "E_INT_REQUIRED")
        regime = self.core.step(base_state(l=0, u=1_000_000_000, c=1))
        self.assertEqual(regime.tag, 1)
        self.assertEqual(regime.fraction, 999_999)

    def test_D02_probe_fraction_comes_from_module_truncating(self) -> None:
        regime = self.core.step(base_state(l=0, u=1400, c=400))
        self.assertEqual(regime.tag, 1)
        self.assertEqual(regime.fraction, 714_285)

    def test_D03_wire_records_are_little_endian(self) -> None:
        regime = self.core.step(base_state(l=1, u=3, c=2))
        self.assertEqual(regime.tag, 1)
        self.assertEqual(regime.fraction, 500_000)
        swapped_l = int.from_bytes((1).to_bytes(8, "little", signed=True), "big", signed=True)
        swapped_u = int.from_bytes((3).to_bytes(8, "little", signed=True), "big", signed=True)
        self.assertEqual(swapped_l, 72057594037927936)
        self.assertAbiError(
            lambda: self.core.step(base_state(l=swapped_l, u=swapped_u, c=2)),
            "E_CORE",
            -5,
        )

    def test_D04_minus_one_is_missing_not_zero(self) -> None:
        missing = (-1, -1, -1, -1, -1, -1, -1)
        verdict = self.core.accept(base_state(guard=missing))
        self.assertEqual(verdict.tag, 3)
        one = self.core.accept(base_state(guard=(500_000, -1, -1, -1, -1, -1, -1)))
        self.assertEqual(one.tag, 3)
        diagnosis = self.core.diagnose(
            [StepTriple(500_000, -1, 600_000, 250_000, 0, 0)]
        )
        self.assertEqual(diagnosis.s_vital, -1)
        self.assertNotEqual(diagnosis.s_vital, 0)
        self.assertEqual(diagnosis.theta_basin, 250_000)

    def test_D05_regime_tag_outside_0_to_5_refused(self) -> None:
        self.assertAbiError(lambda: decode_regime(6, 0, 0), "E_UNKNOWN_TAG")
        self.assertAbiError(lambda: decode_regime(-1, 0, 0), "E_UNKNOWN_TAG")
        self.assertAbiError(lambda: decode_regime(5.5, 0, 0), "E_UNKNOWN_TAG")  # type: ignore[arg-type]

    def test_D06_arena_grows_and_refreshes_view(self) -> None:
        with open_core() as isolated:
            before = isolated.memory_bytes()
            grown = isolated.reserve(1024)
            self.assertGreater(grown, before)
            self.assertEqual(isolated.memory_bytes(), grown)
            regime = isolated.step(base_state(l=0, u=1400, c=400))
            self.assertEqual(regime.fraction, 714_285)

    def test_D07_arena_base_alignment_and_floor_enforced(self) -> None:
        self.assertEqual(self.core.base % 8, 0)
        self.assertGreater(self.core.base, 0)
        self.assertLess(self.core.base, 0x8000_0000)
        self.assertAbiError(lambda: assert_base(100, 108), "E_ARENA_BASE")
        self.assertAbiError(lambda: assert_base(16, 1024), "E_ARENA_BASE")
        self.assertAbiError(lambda: assert_base(1028, 1024), "E_ARENA_BASE")
        self.assertAbiError(lambda: arena_bytes(MAX_STEPS + 1), "E_ARENA_OVERFLOW")
        self.assertAbiError(lambda: arena_bytes(-1), "E_ARENA_OVERFLOW")

    def test_D08_negative_return_raises_core_error(self) -> None:
        self.assertEqual(self.core.step(base_state(l=5, u=10, c=5)).tag, 0)
        self.assertEqual(self.core.step(base_state(l=1, u=5, c=5)).tag, 5)
        self.assertEqual(self.core.step(base_state(l=5, u=5, c=5)).tag, 5)
        self.assertAbiError(
            lambda: self.core.step(base_state(l=0, u=1_000_000_000, c=999_999_999)),
            "E_CORE",
            -9,
        )
        self.assertAbiError(
            lambda: self.core.step(base_state(l=10, u=5, c=5)),
            "E_CORE",
            -2,
        )

    def test_D09_latency_and_corruption_preempt_quarantine(self) -> None:
        halt = self.core.step(base_state(instrument=1, missing_slot=3, tts=5, ttr_eff=10))
        self.assertEqual(halt.tag, 4)
        self.assertEqual(halt.cause, 0)
        joint = self.core.step(
            base_state(instrument=1, missing_slot=3, tts=5, ttr_eff=10, gov_corrupt=1)
        )
        self.assertEqual(joint.tag, 4)
        self.assertEqual(joint.cause, 3)
        corrupt = self.core.step(
            base_state(instrument=1, missing_slot=3, tts=11, ttr_eff=10, gov_corrupt=1)
        )
        self.assertEqual(corrupt.tag, 4)
        self.assertEqual(corrupt.cause, 1)
        quarantine = self.core.step(
            base_state(instrument=1, missing_slot=3, tts=11, ttr_eff=10, gov_corrupt=0)
        )
        self.assertEqual(quarantine.tag, 3)
        self.assertEqual(quarantine.missing, 3)
        boundary = self.core.step(base_state(tts=10, ttr_eff=10))
        self.assertEqual(boundary.tag, 4)
        self.assertEqual(boundary.cause, 0)

    def test_D10_frontier_band_is_half_open(self) -> None:
        at_upper = self.core.accept(base_state(guard=(150_000,) * 7, site=1))
        self.assertEqual(at_upper.tag, 0)
        below = self.core.accept(base_state(guard=(149_999,) * 7, site=1))
        self.assertEqual(below.tag, 1)
        self.assertEqual(below.margin, 149_999)
        self.assertEqual(below.site, 1)

    def test_D11_required_exports_and_cdylib_surface(self) -> None:
        with open_core() as isolated:
            names = isolated.export_names()
            for name in (
                "abi_version",
                "vectors_hash",
                "step",
                "step_bilateral",
                "accept",
                "accept_sentence",
                "diagnose",
            ):
                self.assertIn(name, names)
            self.assertEqual(len(names), 7)

    def test_D12_vectors_hash_matches_fixture_on_disk(self) -> None:
        fixture = find_repo_root() / "crates" / "stoch-core" / "vectors.kv"
        expected = hashlib.sha256(fixture.read_bytes()).hexdigest()
        self.assertEqual(self.core.digest_hex(), expected)
        self.assertEqual(self.core.verify_vectors_hash(fixture), expected)
        self.assertEqual(len(self.core.digest()), 32)

    def test_D13_action_set_derived_locally(self) -> None:
        self.assertEqual([action_set(t) for t in range(6)], [0, 0, 1, 1, 1, 2])
        self.assertAbiError(lambda: action_set(6), "E_UNKNOWN_TAG")

    def test_D14_unknown_payload_refused_never_defaulted(self) -> None:
        self.assertEqual(decode_regime(4, 0, 3).cause, 3)
        self.assertEqual(decode_regime(4, 0, 4).cause, 4)
        self.assertAbiError(lambda: decode_regime(4, 0, 5), "E_UNKNOWN_PAYLOAD")
        self.assertAbiError(lambda: decode_regime(2, 0, 2), "E_UNKNOWN_PAYLOAD")
        self.assertAbiError(lambda: decode_regime(3, 0, 0), "E_UNKNOWN_PAYLOAD")


class TestCodecsParityAndSeparation(unittest.TestCase):
    """Comprehensive codec, `AxisMask`, `ESC-03`, handshake, and ex-post separation tests."""

    def test_wire_record_sizes_match_abi_toml(self) -> None:
        cfg = load_abi_config()
        self.assertEqual(STATE_REC_BYTES, 256)
        self.assertEqual(STATE_REC_STRUCT.size, 256)
        self.assertEqual(REGIME_OUT_BYTES, 64)
        self.assertEqual(REGIME_OUT_STRUCT.size, 64)
        self.assertEqual(VERDICT_OUT_BYTES, 64)
        self.assertEqual(VERDICT_OUT_STRUCT.size, 64)
        self.assertEqual(STEP_TRIPLE_BYTES, 40)
        self.assertEqual(STEP_TRIPLE_STRUCT.size, 40)
        self.assertEqual(DIAGNOSIS_OUT_BYTES, 56)
        self.assertEqual(DIAGNOSIS_OUT_STRUCT.size, 56)
        self.assertEqual(BILATERAL_COUPLING_BYTES, 48)
        self.assertEqual(BILATERAL_COUPLING_STRUCT.size, 48)
        self.assertEqual(BILATERAL_OUT_BYTES, 160)
        self.assertEqual(BILATERAL_OUT_STRUCT.size, 160)
        self.assertEqual(DIGEST_BYTES, 32)
        self.assertEqual(ARENA_STEP_BYTES, 320)
        self.assertEqual(ARENA_HEADER_BYTES, 472)
        self.assertEqual(cfg["e_caller_contract"], E_CALLER_CONTRACT)

    def test_state_rec_and_step_triple_roundtrips(self) -> None:
        rec = base_state(
            instrument=1,
            missing_slot=3,
            l=120,
            u=400,
            c=200,
            b=10,
            r=50,
            guard=(100, 200, -1, 400, 500, 600, 700),
            lethal_omission=1,
            reopen_sealed=1,
            clocks_missing=1,
            basin_unverified=1,
            initiative=3,
            metis_firewall_breached=1,
            commitment_unbonded=1,
        )
        wire = encode_state_rec(rec)
        self.assertEqual(len(wire), 256)
        self.assertEqual(decode_state_rec(wire), rec)

        for pad_off in (228, 255):
            mutated_pad = bytearray(wire)
            mutated_pad[pad_off] = 1
            with self.assertRaises(AbiError) as ctx:
                decode_state_rec(mutated_pad)
            self.assertEqual(ctx.exception.core_code, E_CALLER_CONTRACT)

        coupling = BilateralCoupling(9, 10, 5, 100, 10, 20)
        coupling_wire = encode_bilateral_coupling(coupling)
        self.assertEqual(len(coupling_wire), 48)
        self.assertEqual(decode_bilateral_coupling(coupling_wire), coupling)

        raw_reg = REGIME_OUT_STRUCT.pack(0, 0, 0, b"\x00" * 48)
        bad_reserved = BILATERAL_OUT_STRUCT.pack(0, 0, raw_reg, raw_reg, 0, 0, 0, 0, b"\x00\x00\x00\x01")
        with self.assertRaises(AbiError) as err_res:
            decode_bilateral_out(0, bad_reserved)
        self.assertEqual(err_res.exception.core_code, E_CALLER_CONTRACT)
        bad_flag = BILATERAL_OUT_STRUCT.pack(0, 0, raw_reg, raw_reg, 0, 2, 0, 0, b"\x00" * 4)
        with self.assertRaises(AbiError) as err_flag:
            decode_bilateral_out(0, bad_flag)
        self.assertEqual(err_flag.exception.core_code, E_CALLER_CONTRACT)
        bad_tag = BILATERAL_OUT_STRUCT.pack(1, 0, raw_reg, raw_reg, 0, 0, 0, 0, b"\x00" * 4)
        with self.assertRaises(AbiError) as err_tag:
            decode_bilateral_out(0, bad_tag)
        self.assertEqual(err_tag.exception.abi_code, "E_UNKNOWN_TAG")
        for bad_margin in (-1, 1_000_001):
            bad_m_wire = BILATERAL_OUT_STRUCT.pack(0, 0, raw_reg, raw_reg, bad_margin, 0, 0, 0, b"\x00" * 4)
            with self.assertRaises(AbiError) as err_margin:
                decode_bilateral_out(0, bad_m_wire)
            self.assertEqual(err_margin.exception.abi_code, "E_UNKNOWN_PAYLOAD")

        triple = StepTriple(100_000, -1, 200_000, 300_000, 1, 0)
        triple_wire = encode_step_triple(triple)
        self.assertEqual(len(triple_wire), 40)
        self.assertEqual(decode_step_triple(triple_wire), triple)

    def test_diagnosis_out_codec_and_axis_mask(self) -> None:
        empty = AxisMask.empty()
        self.assertTrue(empty.is_empty())
        self.assertEqual(empty.count(), 0)
        self.assertFalse(empty.is_tied())

        masked = AxisMask.from_bits(0b1111_1101)
        self.assertEqual(masked.bits, AXIS_MASK_EPI | AXIS_MASK_GOV)
        self.assertTrue(masked.contains(1))
        self.assertFalse(masked.contains(2))
        self.assertTrue(masked.contains(3))
        self.assertEqual(masked.count(), 2)
        self.assertTrue(masked.is_tied())
        self.assertEqual(int(AxisMask.EPI | AxisMask.VITAL), 3)
        self.assertEqual((AxisMask.EPI | AxisMask.GOV) & AxisMask.GOV, AxisMask.GOV)

        raw = DIAGNOSIS_OUT_STRUCT.pack(1, 0, 400_000, 400_000, 450_000, -1, 10, 500_000)
        view = decode_diagnosis_out(raw)
        self.assertEqual(view.binding_mask, AxisMask.EPI | AxisMask.VITAL)
        self.assertEqual(view.binding_set_within(49_999), AxisMask.EPI | AxisMask.VITAL)
        self.assertEqual(view.binding_set_within(50_000), AxisMask.EPI | AxisMask.VITAL | AxisMask.GOV)

    def test_esc03_and_fwer_binding_set_within_live(self) -> None:
        with open_core() as core:
            impasse = core.step(base_state(l=200, u=400, c=300, reversible=0, lethal_omission=1))
            self.assertEqual((impasse.tag, impasse.cause), (4, 4))

            reopened = core.accept(base_state(c=120, r=1000, reopen_sealed=1))
            self.assertEqual((reopened.tag, reopened.reason), (3, 5))

            step_reopen = core.step(base_state(reopen_sealed=1))
            self.assertEqual((step_reopen.tag, step_reopen.missing), (3, 1))

            step_clocks = core.step(base_state(clocks_missing=1))
            self.assertEqual((step_clocks.tag, step_clocks.missing), (3, 5))

            step_unverified = core.step(base_state(l=50, u=100, c=200, basin_unverified=1, lethal_omission=1))
            self.assertEqual((step_unverified.tag, step_unverified.missing), (3, 7))

            delayed = core.diagnose(
                [
                    StepTriple(400_000, 200_000, 450_000, 500_000, 0, 20),
                    StepTriple(400_000, -1, 450_000, 500_000, 1, 0),
                ]
            )
            self.assertEqual(delayed.binding_axis, 1)
            self.assertEqual(delayed.binding_mask, AxisMask.EPI)
            self.assertEqual(delayed.binding_set_within(50_000), AxisMask.EPI | AxisMask.GOV)
            self.assertEqual(delayed.binding_set_within(MAX_ABS), AxisMask.EPI | AxisMask.GOV)

            with self.assertRaises(AbiError) as err_neg:
                binding_set_within(delayed, -1)
            self.assertEqual((err_neg.exception.abi_code, err_neg.exception.core_code), ("E_CORE", -5))

            with self.assertRaises(AbiError) as err_over:
                binding_set_within(delayed, MAX_ABS + 1)
            self.assertEqual((err_over.exception.abi_code, err_over.exception.core_code), ("E_CORE", -5))

            with self.assertRaises(AbiError) as err_type:
                binding_set_within(delayed, True)
            self.assertEqual(err_type.exception.abi_code, "E_INT_REQUIRED")

            bad_axis = replace(delayed, binding_axis=4)
            with self.assertRaises(AbiError) as err_axis:
                binding_set_within(bad_axis, 0)
            self.assertEqual(err_axis.exception.abi_code, "E_UNKNOWN_TAG")

    def test_strict_ex_post_separation(self) -> None:
        with open_core() as core:
            view = core.diagnose([StepTriple(500_000, 600_000, 700_000, 800_000, 0, 10)])
            self.assertIsInstance(view, DiagnosisView)
            with self.assertRaises(FrozenInstanceError):
                view.binding_axis = 2  # type: ignore[misc]
            with self.assertRaises(AbiError) as err_step:
                core.step(view)  # type: ignore[arg-type]
            self.assertEqual(err_step.exception.abi_code, "E_EX_POST_SEPARATION")
            with self.assertRaises(AbiError) as err_accept:
                core.accept(view)  # type: ignore[arg-type]
            self.assertEqual(err_accept.exception.abi_code, "E_EX_POST_SEPARATION")
            with self.assertRaises(AbiError) as err_accept_sentence:
                core.accept_sentence([view])  # type: ignore[list-item]
            self.assertEqual(err_accept_sentence.exception.abi_code, "E_EX_POST_SEPARATION")
            with self.assertRaises(AbiError) as err_encode:
                encode_state_rec(view)  # type: ignore[arg-type]
            self.assertEqual(err_encode.exception.abi_code, "E_EX_POST_SEPARATION")
            coupling = BilateralCoupling(10, 20, 5, 100, 0, 0)
            with self.assertRaises(AbiError) as err_bilat_a:
                core.step_bilateral(view, base_state(), coupling)  # type: ignore[arg-type]
            self.assertEqual(err_bilat_a.exception.abi_code, "E_EX_POST_SEPARATION")
            with self.assertRaises(AbiError) as err_bilat_b:
                core.step_bilateral(base_state(), view, coupling)  # type: ignore[arg-type]
            self.assertEqual(err_bilat_b.exception.abi_code, "E_EX_POST_SEPARATION")
            with self.assertRaises(AbiError) as err_bilat_c:
                core.step_bilateral(base_state(), base_state(), view)  # type: ignore[arg-type]
            self.assertEqual(err_bilat_c.exception.abi_code, "E_EX_POST_SEPARATION")
            with self.assertRaises(AbiError) as err_enc_c:
                encode_bilateral_coupling(view)  # type: ignore[arg-type]
            self.assertEqual(err_enc_c.exception.abi_code, "E_EX_POST_SEPARATION")

    def test_initiative_flags_and_step_bilateral_live(self) -> None:
        with open_core() as core:
            ok_metis = core.step(
                base_state(l=400, u=800, c=200, initiative=3, metis_firewall_breached=0, commitment_unbonded=0)
            )
            self.assertEqual(ok_metis.tag, 0)
            bad_metis_none = core.step(base_state(l=400, u=800, c=200, initiative=0, metis_firewall_breached=1))
            self.assertEqual((bad_metis_none.tag, bad_metis_none.missing), (3, 3))
            bad_metis = core.step(base_state(l=400, u=800, c=200, initiative=3, metis_firewall_breached=1))
            self.assertEqual((bad_metis.tag, bad_metis.missing), (3, 3))
            ok_commit = core.step(
                base_state(l=400, u=800, c=200, initiative=4, metis_firewall_breached=0, commitment_unbonded=0)
            )
            self.assertEqual(ok_commit.tag, 0)
            bad_commit_none = core.step(base_state(l=400, u=800, c=200, initiative=0, commitment_unbonded=1))
            self.assertEqual((bad_commit_none.tag, bad_commit_none.missing), (3, 7))
            bad_commit = core.step(base_state(l=400, u=800, c=200, initiative=4, commitment_unbonded=1))
            self.assertEqual((bad_commit.tag, bad_commit.missing), (3, 7))

            for bad_state in (
                base_state(initiative=5),
                base_state(initiative=-1),
                base_state(metis_firewall_breached=2),
                base_state(commitment_unbonded=2),
            ):
                with self.assertRaises(AbiError) as err_gate:
                    core.step(bad_state)
                self.assertEqual((err_gate.exception.abi_code, err_gate.exception.core_code), ("E_CORE", -14))

            probe_a = base_state(l=0, u=1400, c=400, tts=11, ttr_eff=10)
            buf_a = base_state(l=400, u=800, c=200, tts=11, ttr_eff=10)
            halt_b = base_state(l=400, u=800, c=200, tts=5, ttr_eff=10)

            adv = core.step_bilateral(probe_a, halt_b, BilateralCoupling(9, 10, 5, 100, 10, 10))
            self.assertEqual((adv.regime_a.tag, adv.regime_a.fraction), (1, 714_285))
            self.assertEqual((adv.regime_b.tag, adv.regime_b.cause), (4, 0))
            self.assertEqual(adv.basin_b_margin, 800_000)
            self.assertTrue(adv.tempo_advantage_a)
            self.assertFalse(adv.basin_b_breached)
            self.assertFalse(adv.chattering_a)

            tie = core.step_bilateral(probe_a, halt_b, BilateralCoupling(10, 10, 5, 100, 10, 10))
            self.assertEqual(tie.regime_a.tag, 1)
            self.assertFalse(tie.tempo_advantage_a)

            chat = core.step_bilateral(buf_a, halt_b, BilateralCoupling(10, 20, 10, 100, 10, 10))
            self.assertEqual((chat.regime_a.tag, chat.regime_a.constraint), (2, 0))
            self.assertTrue(chat.chattering_a)
            self.assertFalse(chat.basin_b_breached)
            self.assertFalse(chat.tempo_advantage_a)

            breach = core.step_bilateral(buf_a, halt_b, BilateralCoupling(10, 20, 5, 100, 40, 60))
            self.assertEqual((breach.regime_a.tag, breach.regime_a.missing), (3, 7))
            self.assertEqual(breach.basin_b_margin, 0)
            self.assertTrue(breach.basin_b_breached)
            self.assertFalse(breach.chattering_a)
            self.assertFalse(breach.tempo_advantage_a)

            chat_over_breach = core.step_bilateral(buf_a, halt_b, BilateralCoupling(10, 20, 10, 100, 40, 60))
            self.assertEqual((chat_over_breach.regime_a.tag, chat_over_breach.regime_a.constraint), (2, 0))
            self.assertTrue(chat_over_breach.basin_b_breached)
            self.assertTrue(chat_over_breach.chattering_a)
            self.assertFalse(chat_over_breach.tempo_advantage_a)

            buf_a_t5 = base_state(l=400, u=800, c=200, tts=15, ttr_eff=10)
            t5_over_all = core.step_bilateral(buf_a_t5, halt_b, BilateralCoupling(11, 20, 11, 100, 40, 60))
            self.assertEqual((t5_over_all.regime_a.tag, t5_over_all.regime_a.missing), (3, 5))
            self.assertTrue(t5_over_all.basin_b_breached)
            self.assertTrue(t5_over_all.chattering_a)
            self.assertFalse(t5_over_all.tempo_advantage_a)

            surv_over_all = core.step_bilateral(buf_a, halt_b, BilateralCoupling(11, 20, 11, 100, 40, 60))
            self.assertEqual((surv_over_all.regime_a.tag, surv_over_all.regime_a.cause), (4, 0))
            self.assertTrue(surv_over_all.basin_b_breached)
            self.assertTrue(surv_over_all.chattering_a)
            self.assertFalse(surv_over_all.tempo_advantage_a)

            sub_q = core.step_bilateral(buf_a, halt_b, BilateralCoupling(10, 20, 5, MAX_ABS, MAX_ABS - 1, 0))
            self.assertEqual(sub_q.basin_b_margin, 0)
            self.assertFalse(sub_q.basin_b_breached)
            self.assertTrue(sub_q.tempo_advantage_a)

            kept = core.step_bilateral(halt_b, buf_a, BilateralCoupling(10, 20, 10, 100, 80, 30))
            self.assertEqual((kept.regime_a.tag, kept.regime_a.cause), (4, 0))

            with self.assertRaises(AbiError) as err_cap:
                core.step_bilateral(buf_a, buf_a, BilateralCoupling(0, 20, 5, 100, 0, 0))
            self.assertEqual((err_cap.exception.abi_code, err_cap.exception.core_code), ("E_CORE", -3))
            with self.assertRaises(AbiError) as err_neg:
                core.step_bilateral(buf_a, buf_a, BilateralCoupling(10, 20, 5, 100, -1, 0))
            self.assertEqual((err_neg.exception.abi_code, err_neg.exception.core_code), ("E_CORE", -5))

    def test_accept_sentence_preemption_and_bounds(self) -> None:
        with open_core() as core:
            empty = core.accept_sentence([])
            self.assertEqual((empty.tag, empty.reason), (3, 1))

            boundary_first = base_state(
                step_index=0,
                site=1,
                guard=(149_999, 500_000, 500_000, 500_000, 500_000, 500_000, 500_000),
            )
            missing_second = base_state(
                step_index=1,
                site=1,
                guard=(-1, -1, -1, 500_000, 500_000, 500_000, 500_000),
            )
            preempted_later = core.accept_sentence([boundary_first, missing_second])
            self.assertEqual((preempted_later.tag, preempted_later.reason), (3, 2))

            over = [base_state()] * (MAX_STEPS + 1)
            with self.assertRaises(AbiError) as err_over:
                core.accept_sentence(over)
            self.assertEqual(err_over.exception.abi_code, "E_ARENA_OVERFLOW")

            with self.assertRaises(AbiError) as err_core:
                core.accept_sentence([base_state(site=1, proposition=2)])
            self.assertEqual((err_core.exception.abi_code, err_core.exception.core_code), ("E_CORE", -11))

    def test_handshake_close_and_verdict_decoding(self) -> None:
        with self.assertRaises(AbiError) as err_ver:
            open_core(expected_version=ABI_VERSION + 1)
        self.assertEqual(err_ver.exception.abi_code, "E_ABI_VERSION")

        with self.assertRaises(AbiError) as err_path:
            open_core(lib_path=Path("/nonexistent/libstoch_abi.so"))
        self.assertEqual(err_path.exception.abi_code, "E_CDYLIB_LOAD")

        core = open_core()
        core.close()
        core.close()  # idempotent
        with self.assertRaises(AbiError) as err_closed:
            core.step(base_state())
        self.assertEqual(err_closed.exception.abi_code, "E_CLOSED")

        ok_verdict = decode_verdict(0, VerdictOutWire(1, 1, 0, 0, 0))
        self.assertEqual(ok_verdict.name, "Interior")
        for bad_tag in (-1, 4):
            with self.assertRaises(AbiError) as err_tag:
                decode_verdict(bad_tag, VerdictOutWire(1, 1, 0, 0, 0))
            self.assertEqual(err_tag.exception.abi_code, "E_UNKNOWN_TAG")
        for bad_tag, bad_reason in ((3, 0), (3, 6), (0, 1)):
            with self.assertRaises(AbiError) as err_pay:
                decode_verdict(bad_tag, VerdictOutWire(1, 1, 0, 0, bad_reason))
            self.assertEqual(err_pay.exception.abi_code, "E_UNKNOWN_PAYLOAD")

    def test_full_vectors_kv_parity_suite(self) -> None:
        from contextlib import redirect_stdout
        import io
        from run import run_consumer

        with redirect_stdout(io.StringIO()):
            self.assertEqual(run_consumer(), 0)

    def test_arena_releases_old_view_cleans_failed_growth_and_context_manager(self) -> None:
        from unittest import mock
        import adapter

        with adapter.Arena(initial_steps=0) as arena:
            v_old = arena.view
            arena.ensure(20)
            with self.assertRaises(ValueError):
                _ = bytes(v_old[:4])
            self.assertGreaterEqual(len(arena.view), arena_bytes(20))

            prev_base = arena.base
            prev_cap = arena.capacity_bytes
            orig_free = arena._libc.free
            freed: list[tuple[int, int]] = []

            def track_free(addr: int, size: int) -> None:
                freed.append((addr, size))
                orig_free(addr, size)

            with (
                mock.patch.object(arena._libc, "free", side_effect=track_free),
                mock.patch.object(adapter, "assert_base", side_effect=AbiError("E_ARENA_BASE", "boom")),
            ):
                with self.assertRaises(AbiError) as ctx:
                    arena.ensure(200)
                self.assertEqual(ctx.exception.abi_code, "E_ARENA_BASE")
            self.assertEqual(len(freed), 1)
            self.assertNotEqual(freed[0][0], prev_base)
            self.assertEqual(arena.base, prev_base)
            self.assertEqual(arena.capacity_bytes, prev_cap)

        self.assertEqual(arena.base, 0)
        with self.assertRaises(AbiError) as closed_ctx:
            _ = arena.view
        self.assertEqual(closed_ctx.exception.abi_code, "E_CLOSED")


if __name__ == "__main__":
    unittest.main()
