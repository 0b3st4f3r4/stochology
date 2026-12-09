import Stochology.Basic
import Stochology.RatAlgebra

namespace Stochology.AlgebraFilter2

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
  have h : (2 : Rat) * ((6 : Rat) / 2) = (2 : Rat) * 3 := by
    rw [Rat.mul_comm, Rat.div_mul_cancel (by grind)]; grind
  have hz : (2 : Rat) * ((6 : Rat) / 2 - 3) = 0 := by grind
  rcases Rat.mul_eq_zero.mp hz with h0 | h0
  · exfalso; grind
  · grind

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
  have h16 : (16 : Rat) * (66 / 16 - 3) = 18 := by
    have hmul : (16 : Rat) * (66 / 16) = 66 := by
      rw [Rat.mul_comm, Rat.div_mul_cancel (by grind)]
    grind
  have hnn : 0 ≤ (66 : Rat) / 16 - 3 :=
    rat_nonneg_of_mul_pos (by grind : (0 : Rat) < 16) (by rw [h16]; grind)
  refine ⟨?_, by grind⟩
  have hne : (66 : Rat) / 16 - 3 ≠ 0 := by
    intro hz; rw [hz] at h16; grind
  grind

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
  have h1 : 0 ≤ 4 * (x1 + x0 / 4) * (x1 + x0 / 4) := by
    have hs := rat_sq_nonneg (x1 + x0 / 4)
    have hm : 4 * (x1 + x0 / 4) * (x1 + x0 / 4) = 4 * ((x1 + x0 / 4) * (x1 + x0 / 4)) := by grind
    rw [hm]; exact Rat.mul_nonneg (by grind) hs
  have h2 : 0 ≤ 4 * (x2 + x0 / 4) * (x2 + x0 / 4) := by
    have hs := rat_sq_nonneg (x2 + x0 / 4)
    have hm : 4 * (x2 + x0 / 4) * (x2 + x0 / 4) = 4 * ((x2 + x0 / 4) * (x2 + x0 / 4)) := by grind
    rw [hm]; exact Rat.mul_nonneg (by grind) hs
  have h3 : 0 ≤ 4 * (x4 + x3 / 4) * (x4 + x3 / 4) := by
    have hs := rat_sq_nonneg (x4 + x3 / 4)
    have hm : 4 * (x4 + x3 / 4) * (x4 + x3 / 4) = 4 * ((x4 + x3 / 4) * (x4 + x3 / 4)) := by grind
    rw [hm]; exact Rat.mul_nonneg (by grind) hs
  have h4 : 0 ≤ (3 / 2 : Rat) * (x0 + (2 / 3 : Rat) * x3) * (x0 + (2 / 3 : Rat) * x3) := by
    have hs := rat_sq_nonneg (x0 + (2 / 3 : Rat) * x3)
    have hm : (3 / 2 : Rat) * (x0 + (2 / 3 : Rat) * x3) * (x0 + (2 / 3 : Rat) * x3) =
        (3 / 2 : Rat) * ((x0 + (2 / 3 : Rat) * x3) * (x0 + (2 / 3 : Rat) * x3)) := by grind
    rw [hm]; exact Rat.mul_nonneg (by grind) hs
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

end Stochology.AlgebraFilter2
