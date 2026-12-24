import Stochology.RatAlgebra

namespace Stochology.AlgebraFilter2


/-! # Filter II Rational Algebra — Part A (Appendix A.2 #14)
Itô/Kelly quadratic growth optimality and epistemic shrinkage monotonicity. -/

def kellyGrowth (μ σ2 f : Rat) : Rat :=
  μ * f - (1 / 2 : Rat) * σ2 * (f * f)

def itoTimeGrowth (r μ σ2 f : Rat) : Rat :=
  r + f * (μ - r) - (1 / 2 : Rat) * σ2 * (f * f)

theorem itoTimeGrowth_eq_add_kelly (r μ σ2 f : Rat) :
    itoTimeGrowth r μ σ2 f = r + kellyGrowth (μ - r) σ2 f := by
  unfold itoTimeGrowth kellyGrowth
  grind

theorem kelly_peak_diff (μ σ2 f : Rat) (hσ : σ2 ≠ 0) :
    kellyGrowth μ σ2 (μ / σ2) - kellyGrowth μ σ2 f =
      (1 / 2 : Rat) * σ2 * ((f - μ / σ2) * (f - μ / σ2)) := by
  unfold kellyGrowth
  have hdiv : (μ / σ2) * σ2 = μ := Rat.div_mul_cancel hσ
  have ha : σ2 * ((μ / σ2) * (μ / σ2)) = μ * (μ / σ2) := by
    calc σ2 * ((μ / σ2) * (μ / σ2))
        = ((μ / σ2) * σ2) * (μ / σ2) := by grind
      _ = μ * (μ / σ2) := by rw [hdiv]
  have hb : σ2 * (f * (μ / σ2)) = f * μ := by
    calc σ2 * (f * (μ / σ2)) = f * ((μ / σ2) * σ2) := by grind
      _ = f * μ := by rw [hdiv]
  have h1 : μ * (μ / σ2) - (1 / 2 : Rat) * σ2 * ((μ / σ2) * (μ / σ2)) =
      (1 / 2 : Rat) * μ * (μ / σ2) := by
    have hassoc : (1 / 2 : Rat) * σ2 * ((μ / σ2) * (μ / σ2)) =
        (1 / 2 : Rat) * (σ2 * ((μ / σ2) * (μ / σ2))) := by grind
    rw [hassoc, ha]; grind
  have h2 : σ2 * ((f - μ / σ2) * (f - μ / σ2)) =
      σ2 * (f * f) - 2 * μ * f + μ * (μ / σ2) := by
    have hmul : σ2 * ((f - μ / σ2) * (f - μ / σ2)) =
        σ2 * (f * f) - 2 * (σ2 * (f * (μ / σ2))) + σ2 * ((μ / σ2) * (μ / σ2)) := by grind
    rw [hmul, hb, ha]; grind
  have h3 : (1 / 2 : Rat) * σ2 * ((f - μ / σ2) * (f - μ / σ2)) =
      (1 / 2 : Rat) * (σ2 * ((f - μ / σ2) * (f - μ / σ2))) := by grind
  rw [h1, h3, h2]
  grind

theorem kelly_optimal (μ σ2 f : Rat) (hσ : 0 < σ2) :
    kellyGrowth μ σ2 f ≤ kellyGrowth μ σ2 (μ / σ2) := by
  apply rat_le_of_sub_nonneg
  rw [kelly_peak_diff μ σ2 f (by grind)]
  exact Rat.mul_nonneg (Rat.mul_nonneg (by grind) (by grind)) (rat_sq_nonneg _)

theorem kelly_strict_suboptimal (μ σ2 f : Rat) (hσ : 0 < σ2) (hne : f ≠ μ / σ2) :
    kellyGrowth μ σ2 f < kellyGrowth μ σ2 (μ / σ2) := by
  have hdiff_pos : 0 < kellyGrowth μ σ2 (μ / σ2) - kellyGrowth μ σ2 f := by
    rw [kelly_peak_diff μ σ2 f (by grind)]
    have hsq_pos : 0 < (f - μ / σ2) * (f - μ / σ2) := by
      rcases @Rat.le_total 0 (f - μ / σ2) with h | h
      · exact Rat.mul_pos (by grind) (by grind)
      · have heq : (f - μ / σ2) * (f - μ / σ2) = (-(f - μ / σ2)) * (-(f - μ / σ2)) := by grind
        rw [heq]; exact Rat.mul_pos (by grind) (by grind)
    exact Rat.mul_pos (Rat.mul_pos (by grind) hσ) hsq_pos
  grind

theorem itoTimeGrowth_optimal (r μ σ2 f : Rat) (hσ : 0 < σ2) :
    itoTimeGrowth r μ σ2 f ≤ itoTimeGrowth r μ σ2 ((μ - r) / σ2) := by
  rw [itoTimeGrowth_eq_add_kelly, itoTimeGrowth_eq_add_kelly]
  have h := kelly_optimal (μ - r) σ2 f hσ
  grind

theorem itoTimeGrowth_double_breakeven (r μ σ2 : Rat) (hσ : σ2 ≠ 0) :
    itoTimeGrowth r μ σ2 (2 * ((μ - r) / σ2)) = r := by
  rw [itoTimeGrowth_eq_add_kelly]
  unfold kellyGrowth
  have hdiv : ((μ - r) / σ2) * σ2 = μ - r := Rat.div_mul_cancel hσ
  have h1 : σ2 * ((2 * ((μ - r) / σ2)) * (2 * ((μ - r) / σ2))) =
      4 * (μ - r) * ((μ - r) / σ2) := by
    calc σ2 * ((2 * ((μ - r) / σ2)) * (2 * ((μ - r) / σ2)))
        = 4 * (((μ - r) / σ2) * σ2) * ((μ - r) / σ2) := by grind
      _ = 4 * (μ - r) * ((μ - r) / σ2) := by rw [hdiv]
  have h2 : (1 / 2 : Rat) * σ2 * ((2 * ((μ - r) / σ2)) * (2 * ((μ - r) / σ2))) =
      (1 / 2 : Rat) * (σ2 * ((2 * ((μ - r) / σ2)) * (2 * ((μ - r) / σ2)))) := by grind
  rw [h2, h1]
  grind

def epistemicShrinkage (nEff c : Rat) : Rat :=
  nEff / (nEff + c)

theorem epistemicShrinkage_eq_inv (nEff : Rat) (hn : 0 < nEff) :
    epistemicShrinkage nEff 1 = 1 / (1 + 1 / nEff) := by
  unfold epistemicShrinkage
  have h1 : nEff * (1 + 1 / nEff) = nEff + 1 := by
    have hmul : nEff * (1 + 1 / nEff) = nEff + nEff * (1 / nEff) := by grind
    rw [hmul, rat_mul_div_cancel 1 nEff (by grind)]
  have hnz : 1 + 1 / nEff ≠ 0 := by
    have hp : 0 < 1 / nEff := rat_div_pos (by grind) hn
    grind
  have h2 : (nEff + 1) * (1 / (1 + 1 / nEff)) = nEff := by
    calc (nEff + 1) * (1 / (1 + 1 / nEff))
        = (nEff * (1 + 1 / nEff)) * (1 / (1 + 1 / nEff)) := by rw [h1]
      _ = nEff * ((1 + 1 / nEff) * (1 / (1 + 1 / nEff))) := by grind
      _ = nEff * 1 := by rw [rat_mul_div_cancel 1 (1 + 1 / nEff) hnz]
      _ = nEff := by grind
  have h3 : (nEff + 1) * (nEff / (nEff + 1)) = nEff :=
    rat_mul_div_cancel nEff (nEff + 1) (by grind)
  exact rat_eq_of_mul_nz (nEff + 1) _ _ (by grind) (by rw [h3, h2])

theorem epistemicShrinkage_pos (nEff c : Rat) (hn : 0 < nEff) (hc : 0 ≤ c) :
    0 < epistemicShrinkage nEff c :=
  rat_div_pos hn (by grind)

theorem epistemicShrinkage_lt_one (nEff c : Rat) (hn : 0 ≤ nEff) (hc : 0 < c) :
    epistemicShrinkage nEff c < 1 := by
  unfold epistemicShrinkage
  have hden : 0 < nEff + c := by grind
  have hdiff : 1 - nEff / (nEff + c) = c / (nEff + c) := by
    have h1 : (nEff + c) * (1 - nEff / (nEff + c)) = c := by
      have hsub : (nEff + c) * (1 - nEff / (nEff + c)) =
          (nEff + c) - (nEff + c) * (nEff / (nEff + c)) := by grind
      rw [hsub, rat_mul_div_cancel nEff (nEff + c) (by grind)]; grind
    have h2 : (nEff + c) * (c / (nEff + c)) = c :=
      rat_mul_div_cancel c (nEff + c) (by grind)
    exact rat_eq_of_mul_nz (nEff + c) _ _ (by grind) (by rw [h1, h2])
  have hpos : 0 < c / (nEff + c) := rat_div_pos hc hden
  grind

theorem epistemicShrinkage_diff (n1 n2 c : Rat) (hn1 : n1 + c ≠ 0) (hn2 : n2 + c ≠ 0) :
    epistemicShrinkage n2 c - epistemicShrinkage n1 c =
      (c * (n2 - n1)) / ((n1 + c) * (n2 + c)) := by
  unfold epistemicShrinkage
  have hd : (n1 + c) * (n2 + c) ≠ 0 := by
    intro h; rcases Rat.mul_eq_zero.mp h with h0 | h0 <;> contradiction
  have hL : ((n1 + c) * (n2 + c)) * (n2 / (n2 + c) - n1 / (n1 + c)) = c * (n2 - n1) := by
    calc ((n1 + c) * (n2 + c)) * (n2 / (n2 + c) - n1 / (n1 + c))
        = (n1 + c) * ((n2 + c) * (n2 / (n2 + c))) - (n2 + c) * ((n1 + c) * (n1 / (n1 + c))) := by grind
      _ = (n1 + c) * n2 - (n2 + c) * n1 := by
          rw [rat_mul_div_cancel n2 (n2 + c) hn2, rat_mul_div_cancel n1 (n1 + c) hn1]
      _ = c * (n2 - n1) := by grind
  have hR : ((n1 + c) * (n2 + c)) * ((c * (n2 - n1)) / ((n1 + c) * (n2 + c))) = c * (n2 - n1) :=
    rat_mul_div_cancel (c * (n2 - n1)) ((n1 + c) * (n2 + c)) hd
  exact rat_eq_of_mul_nz ((n1 + c) * (n2 + c)) _ _ hd (by rw [hL, hR])

theorem epistemicShrinkage_mono_nEff (n1 n2 c : Rat)
    (hn1 : 0 ≤ n1) (hle : n1 ≤ n2) (hc : 0 < c) :
    epistemicShrinkage n1 c ≤ epistemicShrinkage n2 c := by
  apply rat_le_of_sub_nonneg
  rw [epistemicShrinkage_diff n1 n2 c (by grind) (by grind)]
  exact rat_div_nonneg (Rat.mul_nonneg (by grind) (by grind))
    (Rat.mul_nonneg (by grind) (by grind))

theorem epistemicShrinkage_strictMono_nEff (n1 n2 c : Rat)
    (hn1 : 0 ≤ n1) (hlt : n1 < n2) (hc : 0 < c) :
    epistemicShrinkage n1 c < epistemicShrinkage n2 c := by
  have hpos : 0 < epistemicShrinkage n2 c - epistemicShrinkage n1 c := by
    rw [epistemicShrinkage_diff n1 n2 c (by grind) (by grind)]
    exact rat_div_pos (Rat.mul_pos hc (by grind)) (Rat.mul_pos (by grind) (by grind))
  grind

def epistemicKelly (nEff c μHat r σ2 : Rat) : Rat :=
  epistemicShrinkage nEff c * ((μHat - r) / σ2)

theorem epistemicKelly_bounds (nEff c μHat r σ2 : Rat)
    (hn : 0 < nEff) (hc : 0 < c) (hσ : 0 < σ2) (hμ : r < μHat) :
    0 < epistemicKelly nEff c μHat r σ2 ∧ epistemicKelly nEff c μHat r σ2 < (μHat - r) / σ2 := by
  have hk_pos : 0 < epistemicShrinkage nEff c := epistemicShrinkage_pos nEff c hn (by grind)
  have hk_lt : epistemicShrinkage nEff c < 1 := epistemicShrinkage_lt_one nEff c (by grind) hc
  have hf_pos : 0 < (μHat - r) / σ2 := rat_div_pos (by grind) hσ
  have hgap : (μHat - r) / σ2 - epistemicKelly nEff c μHat r σ2 =
      (1 - epistemicShrinkage nEff c) * ((μHat - r) / σ2) := by
    unfold epistemicKelly; grind
  have hgap_pos : 0 < (μHat - r) / σ2 - epistemicKelly nEff c μHat r σ2 := by
    rw [hgap]; exact Rat.mul_pos (by grind) hf_pos
  exact ⟨Rat.mul_pos hk_pos hf_pos, by grind⟩


/-! # Filter II Rational Algebra — Part B (Appendix A.2 #15a)
Star-plus-leaf spectral locality counterexample: all edges satisfy local degree
budgets while the Rayleigh quotient exceeds the uniform global budget `B_global`. -/

def getCoord (x : List Rat) (i : Nat) : Rat :=
  x.getD i 0

def graphDeg (edges : List (Nat × Nat)) (v : Nat) : Nat :=
  edges.foldl (fun acc e => acc + (if e.1 == v then 1 else 0) + (if e.2 == v then 1 else 0)) 0

def laplacianQuad (edges : List (Nat × Nat)) (x : List Rat) : Rat :=
  rSum (edges.map fun e => (getCoord x e.1 - getCoord x e.2) ^ 2)

def weightedLaplacianQuad (edges : List (Nat × Nat × Rat)) (x : List Rat) : Rat :=
  rSum (edges.map fun e => e.2.2 * (getCoord x e.1 - getCoord x e.2.1) ^ 2)

def rayleighQuotient (edges : List (Nat × Nat)) (x : List Rat) : Rat :=
  laplacianQuad edges x / rSqSum x

def edgeBudget (num tau : Rat) : Rat :=
  num / tau

def localEdgeSafe (edges : List (Nat × Nat)) (num : Rat) (delayFn : Nat × Nat → Rat)
    (e : Nat × Nat) : Prop :=
  ((graphDeg edges e.1 + graphDeg edges e.2 : Nat) : Rat) ≤ edgeBudget num (delayFn e)

def starPlusLeafEdges : List (Nat × Nat) :=
  [(0, 1), (0, 2), (0, 3), (3, 4)]

def starPlusLeafWeighted (w : Rat) : List (Nat × Nat × Rat) :=
  starPlusLeafEdges.map fun e => (e.1, e.2, w)

theorem laplacianQuad_eq_unit_weighted (x : List Rat) :
    laplacianQuad starPlusLeafEdges x = weightedLaplacianQuad (starPlusLeafWeighted 1) x := by
  simp only [laplacianQuad, weightedLaplacianQuad, starPlusLeafWeighted, starPlusLeafEdges,
    List.map_cons, List.map_nil, rSum, Rat.one_mul]

def starPlusLeafDelay : Nat × Nat → Rat
  | (3, 4) => 2
  | _ => 1

def starPlusLeafNum : Rat := 6
def starPlusLeafTauGlobal : Rat := 2
def starPlusLeafBGlobal : Rat := edgeBudget starPlusLeafNum starPlusLeafTauGlobal

theorem starPlusLeaf_degrees :
    graphDeg starPlusLeafEdges 0 = 3 ∧
    graphDeg starPlusLeafEdges 1 = 1 ∧
    graphDeg starPlusLeafEdges 2 = 1 ∧
    graphDeg starPlusLeafEdges 3 = 2 ∧
    graphDeg starPlusLeafEdges 4 = 1 := by
  decide

private theorem six_div_one : (6 : Rat) / 1 = 6 := by grind
private theorem six_div_two : (6 : Rat) / 2 = 3 := by
  rw [Rat.div_def]; have := Rat.mul_inv_cancel (2 : Rat) (by grind); grind

theorem starPlusLeaf_tauGlobal_worst_case :
    (∀ e ∈ starPlusLeafEdges, starPlusLeafDelay e ≤ starPlusLeafTauGlobal) ∧
    ((3, 4) ∈ starPlusLeafEdges ∧ starPlusLeafDelay (3, 4) = starPlusLeafTauGlobal) := by
  refine ⟨?_, by simp [starPlusLeafEdges], rfl⟩
  intro e he
  simp only [starPlusLeafEdges, List.mem_cons, List.not_mem_nil, or_false] at he
  rcases he with rfl | rfl | rfl | rfl <;>
    simp only [starPlusLeafDelay, starPlusLeafTauGlobal] <;> grind

theorem starPlusLeaf_local_budgets_pass :
    ∀ e ∈ starPlusLeafEdges, localEdgeSafe starPlusLeafEdges starPlusLeafNum starPlusLeafDelay e := by
  obtain ⟨hd0, hd1, hd2, hd3, hd4⟩ := starPlusLeaf_degrees
  intro e he
  simp only [starPlusLeafEdges, List.mem_cons, List.not_mem_nil, or_false] at he
  rcases he with rfl | rfl | rfl | rfl
  · simp only [localEdgeSafe, hd0, hd1, starPlusLeafNum, starPlusLeafDelay, edgeBudget, six_div_one]; grind
  · simp only [localEdgeSafe, hd0, hd2, starPlusLeafNum, starPlusLeafDelay, edgeBudget, six_div_one]; grind
  · simp only [localEdgeSafe, hd0, hd3, starPlusLeafNum, starPlusLeafDelay, edgeBudget, six_div_one]; grind
  · simp only [localEdgeSafe, hd3, hd4, starPlusLeafNum, starPlusLeafDelay, edgeBudget, six_div_two]; grind

theorem starPlusLeaf_global_budget_val : starPlusLeafBGlobal = 3 := by
  simp only [starPlusLeafBGlobal, edgeBudget, starPlusLeafNum, starPlusLeafTauGlobal, six_div_two]

theorem starPlusLeaf_global_budget_fails_hub :
    ¬ localEdgeSafe starPlusLeafEdges starPlusLeafNum (fun _ => starPlusLeafTauGlobal) (0, 3) := by
  obtain ⟨hd0, _, _, hd3, _⟩ := starPlusLeaf_degrees
  simp only [localEdgeSafe, hd0, hd3, starPlusLeafNum, starPlusLeafTauGlobal, edgeBudget, six_div_two]
  grind

def starPlusLeafVec : List Rat := [3, -1, -1, -2, 1]

theorem starPlusLeafVec_nonzero : starPlusLeafVec ≠ [0, 0, 0, 0, 0] := by
  decide

theorem starPlusLeafVec_norm_sq : rSqSum starPlusLeafVec = 16 ∧ 0 < rSqSum starPlusLeafVec := by
  simp only [starPlusLeafVec, rSqSum]
  grind

theorem starPlusLeafVec_quad : laplacianQuad starPlusLeafEdges starPlusLeafVec = 66 := by
  simp only [laplacianQuad, starPlusLeafEdges, starPlusLeafVec, List.map_cons, List.map_nil,
    rSum, getCoord, List.getD_eq_getElem?_getD, List.getElem?_cons_zero, List.getElem?_cons_succ,
    Option.getD_some]
  grind

theorem starPlusLeaf_rayleigh_exceeds_global :
    starPlusLeafBGlobal < rayleighQuotient starPlusLeafEdges starPlusLeafVec ∧
    starPlusLeafBGlobal * rSqSum starPlusLeafVec < laplacianQuad starPlusLeafEdges starPlusLeafVec := by
  rw [starPlusLeaf_global_budget_val, rayleighQuotient, starPlusLeafVec_quad,
    starPlusLeafVec_norm_sq.1]
  have hlt : (3 : Rat) < 66 / 16 := by
    have hdiff : (66 : Rat) / 16 - 3 / 1 = ((66 : Rat) * 1 - 3 * 16) / (16 * 1) :=
      rat_div_sub_div (by grind) (by grind)
    have hpos : 0 < ((66 : Rat) * 1 - 3 * 16) / (16 * 1) := rat_div_pos (by grind) (by grind)
    grind
  exact ⟨hlt, by grind⟩

theorem starPlusLeaf_anderson_morley (x0 x1 x2 x3 x4 : Rat) :
    laplacianQuad starPlusLeafEdges [x0, x1, x2, x3, x4] ≤
      5 * rSqSum [x0, x1, x2, x3, x4] := by
  apply rat_le_of_sub_nonneg
  have hexpand :
      5 * rSqSum [x0, x1, x2, x3, x4] - laplacianQuad starPlusLeafEdges [x0, x1, x2, x3, x4] =
        4 * (x1 + x0 / 4) * (x1 + x0 / 4) +
        4 * (x2 + x0 / 4) * (x2 + x0 / 4) +
        4 * (x4 + x3 / 4) * (x4 + x3 / 4) +
        (3 / 2 : Rat) * (x0 + (2 / 3 : Rat) * x3) * (x0 + (2 / 3 : Rat) * x3) +
        (25 / 12 : Rat) * (x3 * x3) := by
    simp only [laplacianQuad, starPlusLeafEdges, List.map_cons, List.map_nil, rSum, rSqSum,
      getCoord, List.getD_eq_getElem?_getD, List.getElem?_cons_zero, List.getElem?_cons_succ,
      Option.getD_some]
    grind
  rw [hexpand]
  have hmul_sq : ∀ c x : Rat, 0 ≤ c → 0 ≤ c * x * x := fun c x hc => by
    rw [Rat.mul_assoc]; exact Rat.mul_nonneg hc (rat_sq_nonneg x)
  have h1 := hmul_sq 4 (x1 + x0 / 4) (by grind)
  have h2 := hmul_sq 4 (x2 + x0 / 4) (by grind)
  have h3 := hmul_sq 4 (x4 + x3 / 4) (by grind)
  have h4 := hmul_sq (3 / 2 : Rat) (x0 + (2 / 3 : Rat) * x3) (by grind)
  have h5 : 0 ≤ (25 / 12 : Rat) * (x3 * x3) :=
    Rat.mul_nonneg (by grind) (rat_sq_nonneg x3)
  grind

theorem starPlusLeaf_uniform_budget_sound (B : Rat)
    (hB : ∀ e ∈ starPlusLeafEdges, ((graphDeg starPlusLeafEdges e.1 +
      graphDeg starPlusLeafEdges e.2 : Nat) : Rat) ≤ B)
    (x0 x1 x2 x3 x4 : Rat) :
    laplacianQuad starPlusLeafEdges [x0, x1, x2, x3, x4] ≤
      B * rSqSum [x0, x1, x2, x3, x4] := by
  have h03 := hB (0, 3) (by simp [starPlusLeafEdges])
  obtain ⟨hd0, _, _, hd3, _⟩ := starPlusLeaf_degrees
  rw [hd0, hd3] at h03
  have h5B : (5 : Rat) ≤ B := by grind
  have ham := starPlusLeaf_anderson_morley x0 x1 x2 x3 x4
  have hsq : 0 ≤ rSqSum [x0, x1, x2, x3, x4] := rSqSum_nonneg _
  have hdiff : B * rSqSum [x0, x1, x2, x3, x4] - 5 * rSqSum [x0, x1, x2, x3, x4] =
      (B - 5) * rSqSum [x0, x1, x2, x3, x4] := by grind
  have hge := Rat.mul_nonneg (by grind : 0 ≤ B - 5) hsq
  grind


/-! # Filter II Rational Algebra — Part C (Appendix A.2 #26)
Motter-Lai cascade model over finite graphs: step monotonicity, finite
termination in `<= |V|` steps, and local degree threshold equivalence. -/

def countFailed {n : Nat} (F : Fin n → Bool) : Nat :=
  (List.finRange n).countP F

theorem countFailed_le_card {n : Nat} (F : Fin n → Bool) : countFailed F ≤ n := by
  unfold countFailed
  simpa [List.length_finRange] using List.countP_le_length (p := F) (l := List.finRange n)

private theorem countP_le_of_imp {α : Type} (xs : List α) (p q : α → Bool)
    (h : ∀ x ∈ xs, p x = true → q x = true) : xs.countP p ≤ xs.countP q := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    simp only [List.countP_cons]
    have htail := ih (fun y hy => h y (by simp [hy]))
    have hhead := h x (by simp)
    cases hp : p x <;> cases hq : q x <;> simp_all <;> omega

private theorem countP_lt_of_imp_witness {α : Type} (xs : List α) (p q : α → Bool)
    (h : ∀ x ∈ xs, p x = true → q x = true)
    (hw : ∃ w ∈ xs, p w = false ∧ q w = true) : xs.countP p < xs.countP q := by
  induction xs with
  | nil => rcases hw with ⟨_, hmem, _⟩; simp at hmem
  | cons x xs ih =>
    rcases hw with ⟨w, hmem, hpw, hqw⟩
    simp only [List.mem_cons] at hmem
    simp only [List.countP_cons]
    rcases hmem with rfl | hmem_tail
    · have htail := countP_le_of_imp xs p q (fun y hy => h y (by simp [hy]))
      simp [hpw, hqw]; omega
    · have hhead := h x (by simp)
      have hlt := ih (fun y hy => h y (by simp [hy])) ⟨w, hmem_tail, hpw, hqw⟩
      cases hp : p x <;> cases hq : q x <;> simp_all <;> omega

def cascadeStep {n : Nat} (load : (Fin n → Bool) → Fin n → Rat) (cap : Fin n → Rat)
    (F : Fin n → Bool) : Fin n → Bool :=
  fun j => F j || decide (cap j < load F j)

def cascadeAt {n : Nat} (load : (Fin n → Bool) → Fin n → Rat) (cap : Fin n → Rat)
    (F0 : Fin n → Bool) : Nat → (Fin n → Bool)
  | 0 => F0
  | t + 1 => cascadeStep load cap (cascadeAt load cap F0 t)

theorem cascadeStep_mono {n : Nat} (load : (Fin n → Bool) → Fin n → Rat) (cap : Fin n → Rat)
    (F : Fin n → Bool) {j : Fin n} (hj : F j = true) :
    cascadeStep load cap F j = true := by
  simp [cascadeStep, hj]

theorem cascadeAt_step_mono {n : Nat} (load : (Fin n → Bool) → Fin n → Rat) (cap : Fin n → Rat)
    (F0 : Fin n → Bool) (t : Nat) {j : Fin n} (hj : cascadeAt load cap F0 t j = true) :
    cascadeAt load cap F0 (t + 1) j = true :=
  cascadeStep_mono load cap (cascadeAt load cap F0 t) hj

theorem cascadeAt_mono {n : Nat} (load : (Fin n → Bool) → Fin n → Rat) (cap : Fin n → Rat)
    (F0 : Fin n → Bool) {t1 t2 : Nat} (hle : t1 ≤ t2) {j : Fin n}
    (hj : cascadeAt load cap F0 t1 j = true) :
    cascadeAt load cap F0 t2 j = true := by
  obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le hle
  induction k with
  | zero => simpa using hj
  | succ k ih => exact cascadeAt_step_mono load cap F0 (t1 + k) (ih (by omega))

theorem cascadeAt_countFailed_mono {n : Nat} (load : (Fin n → Bool) → Fin n → Rat)
    (cap : Fin n → Rat) (F0 : Fin n → Bool) {t1 t2 : Nat} (hle : t1 ≤ t2) :
    countFailed (cascadeAt load cap F0 t1) ≤ countFailed (cascadeAt load cap F0 t2) :=
  countP_le_of_imp (List.finRange n) _ _ fun _ _ hj => cascadeAt_mono load cap F0 hle hj

theorem cascadeStep_strict_countFailed {n : Nat} (load : (Fin n → Bool) → Fin n → Rat)
    (cap : Fin n → Rat) (F : Fin n → Bool) (hne : cascadeStep load cap F ≠ F) :
    countFailed F < countFailed (cascadeStep load cap F) := by
  have hw : ∃ j : Fin n, F j = false ∧ cascadeStep load cap F j = true := by
    exact Classical.byContradiction fun hnone => by
      apply hne; funext j
      cases hF : F j
      · cases hS : cascadeStep load cap F j
        · rfl
        · exfalso; exact hnone ⟨j, hF, hS⟩
      · exact cascadeStep_mono load cap F hF
  rcases hw with ⟨w, hFw, hSw⟩
  exact countP_lt_of_imp_witness (List.finRange n) F (cascadeStep load cap F)
    (fun j _ hj => cascadeStep_mono load cap F hj) ⟨w, List.mem_finRange w, hFw, hSw⟩

theorem cascadeAt_fixed_from {n : Nat} (load : (Fin n → Bool) → Fin n → Rat)
    (cap : Fin n → Rat) (F0 : Fin n → Bool) (t : Nat)
    (hfix : cascadeAt load cap F0 (t + 1) = cascadeAt load cap F0 t) (k : Nat) :
    cascadeAt load cap F0 (t + k) = cascadeAt load cap F0 t := by
  induction k with
  | zero => rfl
  | succ k ih =>
    change cascadeStep load cap (cascadeAt load cap F0 (t + k)) = cascadeAt load cap F0 t
    rw [ih]; exact hfix

private theorem cascade_strict_prefix_lb {n : Nat} (load : (Fin n → Bool) → Fin n → Rat)
    (cap : Fin n → Rat) (F0 : Fin n → Bool) (m : Nat)
    (hne : ∀ t < m, cascadeAt load cap F0 (t + 1) ≠ cascadeAt load cap F0 t) :
    m ≤ countFailed (cascadeAt load cap F0 m) := by
  induction m with
  | zero => exact Nat.zero_le _
  | succ m ih =>
    have hm := ih (fun t ht => hne t (by omega))
    have hlt := cascadeStep_strict_countFailed load cap (cascadeAt load cap F0 m) (hne m (by omega))
    change countFailed (cascadeAt load cap F0 m) < countFailed (cascadeAt load cap F0 (m + 1)) at hlt
    omega

theorem cascadeAt_stabilizes_at_card {n : Nat} (load : (Fin n → Bool) → Fin n → Rat)
    (cap : Fin n → Rat) (F0 : Fin n → Bool) :
    cascadeAt load cap F0 (n + 1) = cascadeAt load cap F0 n := by
  exact Classical.byContradiction fun hne => by
    have hpref : ∀ t < n + 1, cascadeAt load cap F0 (t + 1) ≠ cascadeAt load cap F0 t := by
      intro t ht heq
      obtain ⟨k, hk⟩ := Nat.exists_eq_add_of_le (by omega : t ≤ n)
      have hs1 := cascadeAt_fixed_from load cap F0 t heq (k + 1)
      have hs2 := cascadeAt_fixed_from load cap F0 t heq k
      rw [(by omega : t + (k + 1) = n + 1)] at hs1
      rw [(by omega : t + k = n)] at hs2
      exact hne (hs1.trans hs2.symm)
    have hlb := cascade_strict_prefix_lb load cap F0 (n + 1) hpref
    have hub := countFailed_le_card (cascadeAt load cap F0 (n + 1))
    omega

theorem cascade_terminates_le_card {n : Nat} (load : (Fin n → Bool) → Fin n → Rat)
    (cap : Fin n → Rat) (F0 : Fin n → Bool) :
    ∃ t ≤ n, ∀ k ≥ t, cascadeAt load cap F0 k = cascadeAt load cap F0 t := by
  refine ⟨n, Nat.le_refl n, fun k hk => ?_⟩
  obtain ⟨m, rfl⟩ := Nat.exists_eq_add_of_le hk
  exact cascadeAt_fixed_from load cap F0 n (cascadeAt_stabilizes_at_card load cap F0) m

def capFromTol (tol L0 : Rat) : Rat := (1 + tol) * L0
def tolFromLoad (ρ : Rat) : Rat := (1 - ρ) / ρ
def rhoCrit (z : Rat) : Rat := z / (z + 1)

theorem tolFromLoad_nonneg {ρ : Rat} (hpos : 0 < ρ) (hle : ρ ≤ 1) : 0 ≤ tolFromLoad ρ :=
  rat_div_nonneg (by grind) (by grind)

theorem capFromTol_eq_div {ρ L0 : Rat} (hρ : 0 < ρ) :
    capFromTol (tolFromLoad ρ) L0 = L0 / ρ := by
  unfold capFromTol tolFromLoad
  have hm : ρ * (1 + (1 - ρ) / ρ) = 1 := by
    have hadd : ρ * (1 + (1 - ρ) / ρ) = ρ + ρ * ((1 - ρ) / ρ) := by grind
    rw [hadd, rat_mul_div_cancel (1 - ρ) ρ (by grind)]; grind
  have h1 : ρ * ((1 + (1 - ρ) / ρ) * L0) = L0 := by
    calc ρ * ((1 + (1 - ρ) / ρ) * L0) = (ρ * (1 + (1 - ρ) / ρ)) * L0 := by grind
      _ = L0 := by rw [hm]; grind
  have h2 : ρ * (L0 / ρ) = L0 := rat_mul_div_cancel L0 ρ (by grind)
  exact rat_eq_of_mul_nz ρ _ _ (by grind) (by rw [h1, h2])

theorem local_degree_threshold_iff {z ρ : Rat} (hz : 0 < z) (hρ : 0 < ρ) :
    rhoCrit z < ρ ↔ tolFromLoad ρ < 1 / z := by
  unfold rhoCrit tolFromLoad
  have h1 : (z + 1) * (ρ - z / (z + 1)) = ρ * (z + 1) - z := by
    have hsub : (z + 1) * (ρ - z / (z + 1)) = (z + 1) * ρ - (z + 1) * (z / (z + 1)) := by grind
    rw [hsub, rat_mul_div_cancel z (z + 1) (by grind)]; grind
  have h2 : (z * ρ) * (1 / z - (1 - ρ) / ρ) = ρ * (z + 1) - z := by
    have hsub : (z * ρ) * (1 / z - (1 - ρ) / ρ) =
        ρ * (z * (1 / z)) - z * (ρ * ((1 - ρ) / ρ)) := by grind
    rw [hsub, rat_mul_div_cancel 1 z (by grind), rat_mul_div_cancel (1 - ρ) ρ (by grind)]
    grind
  constructor <;> intro h
  · have hp1 : 0 < ρ * (z + 1) - z := by rw [← h1]; exact Rat.mul_pos (by grind) (by grind)
    have hp2 : 0 < (z * ρ) * (1 / z - (1 - ρ) / ρ) := by rw [h2]; exact hp1
    have hp3 := rat_pos_of_mul_pos (Rat.mul_pos hz hρ) hp2
    grind
  · have hp1 : 0 < ρ * (z + 1) - z := by rw [← h2]; exact Rat.mul_pos (Rat.mul_pos hz hρ) (by grind)
    have hp2 : 0 < (z + 1) * (ρ - z / (z + 1)) := by rw [h1]; exact hp1
    have hp3 := rat_pos_of_mul_pos (by grind : 0 < z + 1) hp2
    grind

theorem local_overload_iff {L0 z ρ : Rat} (hL : 0 < L0) (hz : 0 < z) (hρ : 0 < ρ) :
    L0 / ρ < L0 + L0 / z ↔ rhoCrit z < ρ := by
  have hdiff : (z * ρ) * ((L0 + L0 / z) - L0 / ρ) = L0 * (ρ * (z + 1) - z) := by
    have hsub : (z * ρ) * ((L0 + L0 / z) - L0 / ρ) =
        (z * ρ) * L0 + ρ * (z * (L0 / z)) - z * (ρ * (L0 / ρ)) := by grind
    rw [hsub, rat_mul_div_cancel L0 z (by grind), rat_mul_div_cancel L0 ρ (by grind)]; grind
  have h1 : (z + 1) * (ρ - z / (z + 1)) = ρ * (z + 1) - z := by
    have hsub : (z + 1) * (ρ - z / (z + 1)) = (z + 1) * ρ - (z + 1) * (z / (z + 1)) := by grind
    rw [hsub, rat_mul_div_cancel z (z + 1) (by grind)]; grind
  unfold rhoCrit
  constructor <;> intro h
  · have hp : 0 < L0 * (ρ * (z + 1) - z) := by rw [← hdiff]; exact Rat.mul_pos (Rat.mul_pos hz hρ) (by grind)
    have hp_num := rat_pos_of_mul_pos hL hp
    have hp3 := rat_pos_of_mul_pos (by grind : 0 < z + 1) (by rw [h1]; exact hp_num)
    grind
  · have hp_num : 0 < ρ * (z + 1) - z := by rw [← h1]; exact Rat.mul_pos (by grind) (by grind)
    have hp : 0 < (z * ρ) * ((L0 + L0 / z) - L0 / ρ) := by rw [hdiff]; exact Rat.mul_pos hL hp_num
    have hp3 := rat_pos_of_mul_pos (Rat.mul_pos hz hρ) hp
    grind

end Stochology.AlgebraFilter2
