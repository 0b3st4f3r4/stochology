#!/usr/bin/env python3
"""Wave 0 regression and executable counterexample tests (stdlib only).

Covers:
  1. G1 DAG hardening in `.agents/scripts/check_graphs.py` (unknown parents, duplicate
     parents, stratum monotonicity, full 35-cone checks, and continuous non-zero paths).
  2. Executable falsifiers CE-1..CE-5 from the 7-round reform plan and the closed
     Package I arbitration (`1A-tight`, `2B-ii`, `3A`, `5B`).
"""

from __future__ import annotations

import copy
import itertools
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / ".agents" / "scripts"
TOOLS_DIR = ROOT / "tools"
for _p in (SCRIPTS_DIR, TOOLS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import _stoch_corpus as sc  # noqa: E402
import check_graphs as cg  # noqa: E402

UNIT = 1_000_000


def _lpa2v_project(mu: int, lam: int, c_th: int, ct_th: int) -> str:
    """Reference Package I (`2B-ii` + `3A` + `5B`) LPA2v projection."""
    if not (0 <= mu <= UNIT and 0 <= lam <= UNIT and 0 <= c_th <= UNIT and 0 <= ct_th <= UNIT):
        raise ValueError("coordinates/thresholds must lie in [0, UNIT]")
    g_ct = mu + lam - UNIT
    g_c = mu - lam
    if g_ct >= ct_th and g_ct > 0:
        return "Both"
    if g_ct > 0:
        return "SubThresholdOverdetermined"
    if g_c >= c_th and g_c > 0:
        return "True"
    if g_c <= -c_th and g_c < 0:
        return "False"
    if g_c == 0 and g_ct == 0:
        return "SaturatedTie"
    if mu > 0 and lam > 0:
        return "BilateralUnderdetermined"
    return "PureGap"


def _canonicalize_1a_tight(claim: tuple[str, str, str]) -> tuple[str, str, str]:
    """Reference `1A-tight` canonicalization over `(CoddValue, FdeState, LocalConsistency)`."""
    val, fde, cons = claim
    if val == "NotAskable":
        if fde != "Neither":
            return ("NotAskable", "Both", "Contested")
        return ("NotAskable", "Neither", cons)
    if fde == "Both":
        return ("ApplicableUnknown", "Both", "Contested")
    if (val.startswith("Known") and fde == "Neither") or (val == "ApplicableUnknown" and fde in ("True", "False")):
        return (val, fde, "Contested")
    return (val, fde, cons)


def _can_seal(claim: tuple[str, str, str]) -> bool:
    val, fde, cons = claim
    return val.startswith("Known") and fde in ("True", "False") and cons == "Consistent"


def _merge_1a_tight(a: tuple[str, str, str], b: tuple[str, str, str]) -> tuple[str, str, str]:
    """Reference `1A-tight` join preserving `NotAskable + Both + Contested` and ACI."""
    va, fa, ca = _canonicalize_1a_tight(a)
    vb, fb, cb = _canonicalize_1a_tight(b)
    cons_join = "Contested" if (ca == "Contested" or cb == "Contested") else "Consistent"

    if va == "NotAskable" or vb == "NotAskable":
        other_v, other_f = (vb, fb) if va == "NotAskable" else (va, fa)
        if fa != "Neither" or fb != "Neither" or other_v not in ("NotAskable", "ApplicableUnknown"):
            return ("NotAskable", "Both", "Contested")
        return ("NotAskable", "Neither", cons_join)

    # Without NotAskable: Belnap-Dunn info_join + CoddValue conflict check.
    if fa == "Both" or fb == "Both":
        return ("ApplicableUnknown", "Both", "Contested")
    if fa == "Neither":
        fde_join = fb
    elif fb == "Neither" or fa == fb:
        fde_join = fa
    else:
        return ("ApplicableUnknown", "Both", "Contested")

    if va == "ApplicableUnknown":
        val_join = vb
    elif vb == "ApplicableUnknown" or va == vb:
        val_join = va
    else:
        return ("ApplicableUnknown", "Both", "Contested")

    return _canonicalize_1a_tight((val_join, fde_join, cons_join))


class TestCheckGraphsInvariants(unittest.TestCase):
    """Verify G1 DAG checks reject subtle topology corruptions cleanly."""

    def setUp(self) -> None:
        self.all_triples = [frozenset(c) for c in itertools.combinations(cg.ALL_SITES, 3)]
        self.base_chs = cg.parse_part_v_chapters()
        if not self.base_chs:
            self.base_chs = {
                qid: {
                    **row,
                    "parents": list(sc._CANONICAL_G1_PARENTS.get(qid, ())),
                }
                for qid, row in cg.parse_table_b1().items()
            }

    def test_live_corpus_passes(self) -> None:
        rep = cg.validate_graphs()
        self.assertEqual(rep["summary"]["status"], "PASS")
        self.assertEqual(rep["blocking"], [])
        self.assertEqual(rep["summary"]["p7_j73_edges"], 1680)
        self.assertEqual(rep["summary"]["k7_j73_edges"], 2205)

    def test_unknown_parent_does_not_trigger_false_cycle_or_keyerror(self) -> None:
        chs = copy.deepcopy(self.base_chs)
        chs["S1R2"]["parents"].append("S9R9")
        blocking: list[str] = []
        cg.audit_g1_topology(chs, self.all_triples, blocking)
        self.assertTrue(any("unknown parent S9R9" in msg for msg in blocking), blocking)
        self.assertFalse(any("contains a cycle" in msg for msg in blocking), blocking)

    def test_duplicate_parent_does_not_inflate_edge_count(self) -> None:
        chs = copy.deepcopy(self.base_chs)
        # Drop 1 real edge from S7R5 and add 1 duplicate edge to S1R2; total real edges must be 82.
        chs["S7R5"]["parents"].pop()
        chs["S1R2"]["parents"].append("S1R1")
        blocking: list[str] = []
        cg.audit_g1_topology(chs, self.all_triples, blocking)
        self.assertTrue(any("duplicate parent S1R1" in msg for msg in blocking), blocking)
        self.assertTrue(any("G1 edge count is 82, expected 83." in msg for msg in blocking), blocking)

    def test_stratum_non_monotonicity_blocked(self) -> None:
        chs = copy.deepcopy(self.base_chs)
        chs["S1R2"]["parents"].append("S2R1")
        blocking: list[str] = []
        cg.audit_g1_topology(chs, self.all_triples, blocking)
        self.assertTrue(any("non-monotone stratum parent S2R1" in msg for msg in blocking), blocking)

    def test_zero_axis_requires_nonzero_path_not_merely_cone_ancestor(self) -> None:
        chs = copy.deepcopy(self.base_chs)
        # Force S2R4 (Epistemic Axial Exposure, zero_axes=('E',)) to depend only on S1R4 (also 'E'-zeroed),
        # so S1R1 remains in Cone(S2R4) via S1R4 -> S1R1, yet every path from S2R4 passes through an E-zeroed node.
        chs["S2R4"]["parents"] = ["S1R4"]
        blocking: list[str] = []
        cg.audit_g1_topology(chs, self.all_triples, blocking)
        self.assertTrue(
            any("S2R4 (Epistemic Axial Exposure) lacks non-zero upstream path to S1R1 for zero axis E" in msg for msg in blocking),
            blocking,
        )


class TestWave0Counterexamples(unittest.TestCase):
    """Executable verification of CE-1..CE-5 and Package I algebraic laws."""

    def test_ce1_lpa2v_precedence_and_1a_tight_aci_exhaustive(self) -> None:
        # Precedence & boundary checks under 2B-ii + 3A + 5B
        self.assertEqual(_lpa2v_project(900_000, 500_000, 200_000, 200_000), "Both")
        self.assertEqual(_lpa2v_project(UNIT, UNIT, 0, UNIT), "Both")
        self.assertEqual(_lpa2v_project(UNIT, 0, UNIT, 0), "True")
        self.assertEqual(_lpa2v_project(550_000, 550_000, 300_000, 200_000), "SubThresholdOverdetermined")
        self.assertEqual(_lpa2v_project(500_000, 500_000, 0, 0), "SaturatedTie")
        self.assertEqual(_lpa2v_project(200_000, 200_000, 0, 0), "BilateralUnderdetermined")
        self.assertEqual(_lpa2v_project(0, 0, 0, 0), "PureGap")

        # Concrete C1-a and C1-b unequal-operand tests
        c1_a = _merge_1a_tight(("Known(100)", "True", "Consistent"), ("ApplicableUnknown", "Neither", "Consistent"))
        self.assertEqual(c1_a, ("Known(100)", "True", "Consistent"))

        c1_b = _merge_1a_tight(("NotAskable", "Neither", "Consistent"), ("ApplicableUnknown", "Both", "Contested"))
        self.assertEqual(c1_b, ("NotAskable", "Both", "Contested"))

        # Exhaustive ACI and zero-seal-fabrication verification over all 40^3 = 64,000 triples
        values = ("Known(100)", "Known(200)", "ApplicableUnknown", "Inapplicable", "NotAskable")
        fdes = ("Neither", "True", "False", "Both")
        cons = ("Consistent", "Contested")
        universe = [(v, f, c) for v in values for f in fdes for c in cons]
        self.assertEqual(len(universe), 40)

        for x in universe:
            self.assertEqual(_merge_1a_tight(x, x), _canonicalize_1a_tight(x))
            for y in universe:
                m_xy = _merge_1a_tight(x, y)
                self.assertEqual(m_xy, _merge_1a_tight(y, x))
                if not _can_seal(_canonicalize_1a_tight(x)) and not _can_seal(_canonicalize_1a_tight(y)):
                    self.assertFalse(_can_seal(m_xy), f"seal fabricated from {(x, y)} -> {m_xy}")

        for x in universe:
            for y in universe:
                xy = _merge_1a_tight(x, y)
                for z in universe:
                    self.assertEqual(_merge_1a_tight(xy, z), _merge_1a_tight(x, _merge_1a_tight(y, z)))

    def test_ce2_kingman_dd1_and_pareto_heavy_tail(self) -> None:
        rho_q = 0.99
        c_a2 = 0.0
        c_s2 = 0.0
        t_s = 1.0
        kingman_multiplier = rho_q / (1.0 - rho_q)
        e_wq = kingman_multiplier * ((c_a2 + c_s2) / 2.0) * t_s
        self.assertAlmostEqual(kingman_multiplier, 99.0)
        self.assertEqual(e_wq, 0.0)

        # Pareto(alpha=1.5, x_m=1): finite mean 3, infinite variance/MGF (no Lundberg R > 0)
        alpha = 1.5
        x_m = 1.0
        mean = (alpha * x_m) / (alpha - 1.0)
        self.assertAlmostEqual(mean, 3.0)
        self.assertLessEqual(alpha, 2.0)
        # Moment integral for r > 0 diverges since exp(r x) * x^(-alpha-1) -> inf as x -> inf
        r = 0.01
        self.assertGreater(math.exp(r * 5000.0) * (5000.0 ** (-(alpha + 1.0))), 1e10)

    def test_ce3_ch96_fold_bifurcation_vs_weak_nonlinearity(self) -> None:
        # Fold collapse with rho(A) = a = 0.5 < 1
        a, gamma, b, s, sigma2 = 0.5, 1.0, 1.0, 0.0, 1.0 / 3.0
        l_eff = 1.0 - b + s + a * gamma * sigma2
        delta_fold = (1.0 - a) ** 2 - 4.0 * a * gamma * l_eff
        self.assertAlmostEqual(l_eff, 1.0 / 6.0)
        self.assertAlmostEqual(delta_fold, -1.0 / 12.0)
        self.assertLess(delta_fold, 0.0)

        # Weak nonlinearity: no interior fold
        a_w, gamma_w = 0.25, 0.5
        self.assertLess(2.0 * a_w * gamma_w, 1.0 - a_w)
        d_fold_w = (1.0 - a_w) / (2.0 * a_w * gamma_w)
        j_at_1 = a_w * (1.0 + 2.0 * gamma_w * 1.0)
        self.assertAlmostEqual(d_fold_w, 3.0)
        self.assertAlmostEqual(j_at_1, 0.5)

    def test_ce4_wirtinger_edge_local_failure_on_broom_graph(self) -> None:
        # Broom graph on 5 vertices: edges {(0,1),(0,2),(0,3),(3,4)}, degrees (3,1,1,2,1)
        edges = [(0, 1), (0, 2), (0, 3), (3, 4)]
        deg = [0] * 5
        lap = [[0.0] * 5 for _ in range(5)]
        for u, v in edges:
            deg[u] += 1
            deg[v] += 1
            lap[u][u] += 1.0
            lap[v][v] += 1.0
            lap[u][v] -= 1.0
            lap[v][u] -= 1.0

        # Deterministic power iteration for lambda_max(L_G)
        vec = [1.0, -1.0, 1.0, -1.0, 1.0]
        lam_max = 0.0
        for _ in range(200):
            nxt = [sum(lap[i][j] * vec[j] for j in range(5)) for i in range(5)]
            norm = math.sqrt(sum(val * val for val in nxt))
            vec = [val / norm for val in nxt]
            lam_max = sum(vec[i] * sum(lap[i][j] * vec[j] for j in range(5)) for i in range(5))

        self.assertAlmostEqual(lam_max, 4.170086, places=4)
        theta_safe = 0.99
        h_thm3 = math.sqrt(2.0)
        tau_hub = 0.25
        tau_leaf = 0.45
        budget_hub = theta_safe * h_thm3 / tau_hub
        budget_leaf = theta_safe * h_thm3 / tau_leaf
        self.assertLessEqual(deg[0] + deg[3], budget_hub)
        self.assertLessEqual(deg[3] + deg[4], budget_leaf)
        global_ceiling = h_thm3 / lam_max
        self.assertGreater(tau_leaf, global_ceiling)

    def test_ce5_deploy_comonotone_ruin_and_preorder_cone_tie(self) -> None:
        s_1 = math.exp(-1.0 * 0.01 * 10.0)
        s_indep = s_1 ** 10
        p_indep_all = (1.0 - s_1) ** 10
        p_comonotone_all = 1.0 - s_1
        self.assertAlmostEqual(s_indep, math.exp(-1.0), places=6)
        self.assertGreater(p_comonotone_all / p_indep_all, 1.5e9)

        # Isotonic tie counterexample: p=(0,0), x=(0,1) is Monotone on Fin 2 yet outside preorderCone(p)
        p = (0.0, 0.0)
        x = (0.0, 1.0)
        monotone_fin2 = all(x[i] <= x[j] for i in range(2) for j in range(2) if i <= j)
        in_preorder_cone = all(x[i] <= x[j] for i in range(2) for j in range(2) if p[i] <= p[j])
        self.assertTrue(monotone_fin2)
        self.assertFalse(in_preorder_cone)


if __name__ == "__main__":
    unittest.main()
