module

public import Mathlib.Analysis.InnerProductSpace.PiL2
public import Mathlib.Analysis.InnerProductSpace.Projection.Minimal
public import Mathlib.Analysis.Convex.Cone.Basic

/-!
# Isotonic Cone and Moreau Projection Characterization

Defines the closed convex cone of non-decreasing vectors in `EuclideanSpace ℝ (Fin n)`,
proves closedness, completeness, convexity, existence and uniqueness of the Euclidean
projection, and establishes the Moreau cone-polar orthogonality characterization.
-/

@[expose] public section

namespace StochologyMathlib.Isotonic

/-- The cone of non-decreasing vectors in `EuclideanSpace ℝ (Fin n)`. -/
def isotonicCone (n : ℕ) : Set (EuclideanSpace ℝ (Fin n)) :=
  {x | Monotone x.ofLp}

/-- The polar cone of `isotonicCone n`. -/
def polarIsotonicCone (n : ℕ) : Set (EuclideanSpace ℝ (Fin n)) :=
  {u | ∀ z ∈ isotonicCone n, inner ℝ u z ≤ 0}

/-- Constant vector `(c, …, c)` in `EuclideanSpace ℝ (Fin n)`. -/
def constVec (n : ℕ) (c : ℝ) : EuclideanSpace ℝ (Fin n) :=
  WithLp.toLp 2 (fun _ => c)

/-- Upper step indicator vector `1_{j ≥ k}` in `EuclideanSpace ℝ (Fin n)`. -/
def stepVec (n : ℕ) (k : Fin n) : EuclideanSpace ℝ (Fin n) :=
  WithLp.toLp 2 (fun j => if k ≤ j then (1 : ℝ) else 0)

/-- The isotonic cone bundled as a `ConvexCone ℝ`. -/
def isotonicConvexCone (n : ℕ) : ConvexCone ℝ (EuclideanSpace ℝ (Fin n)) where
  carrier := isotonicCone n
  smul_mem' c hc x hx := by
    intro i j hij
    exact mul_le_mul_of_nonneg_left (hx hij) (le_of_lt hc)
  add_mem' x hx y hy := by
    intro i j hij
    exact add_le_add (hx hij) (hy hij)

lemma zero_mem_isotonicCone (n : ℕ) : (0 : EuclideanSpace ℝ (Fin n)) ∈ isotonicCone n :=
  fun _ _ _ => le_rfl

lemma constVec_mem_isotonicCone (n : ℕ) (c : ℝ) : constVec n c ∈ isotonicCone n :=
  fun _ _ _ => le_rfl

lemma stepVec_mem_isotonicCone (n : ℕ) (k : Fin n) : stepVec n k ∈ isotonicCone n := by
  intro i j hij
  dsimp [stepVec]
  split_ifs with hi hj hj
  · exact le_rfl
  · exact absurd (le_trans hi hij) hj
  · exact zero_le_one
  · exact le_rfl

lemma isotonicCone_nonempty (n : ℕ) : (isotonicCone n).Nonempty :=
  ⟨0, zero_mem_isotonicCone n⟩

lemma isotonicCone_convex (n : ℕ) : Convex ℝ (isotonicCone n) :=
  (isotonicConvexCone n).convex

lemma isotonicCone_isClosed (n : ℕ) : IsClosed (isotonicCone n) := by
  have hEq : isotonicCone n =
      ⋂ (i : Fin n) (j : Fin n) (_ : i ≤ j),
        {x : EuclideanSpace ℝ (Fin n) | x.ofLp i ≤ x.ofLp j} := by
    ext x
    simp [isotonicCone, Monotone]
  rw [hEq]
  refine isClosed_iInter fun i => isClosed_iInter fun j => isClosed_iInter fun _ => ?_
  exact isClosed_le (PiLp.continuous_apply 2 (fun _ => ℝ) i)
    (PiLp.continuous_apply 2 (fun _ => ℝ) j)

lemma isotonicCone_isComplete (n : ℕ) : IsComplete (isotonicCone n) :=
  (isotonicCone_isClosed n).isComplete

/-- Existence of the Euclidean projection onto `isotonicCone n`. -/
theorem exists_isotonicProjection (n : ℕ) (y : EuclideanSpace ℝ (Fin n)) :
    ∃ xhat ∈ isotonicCone n, ‖y - xhat‖ = ⨅ w : isotonicCone n, ‖y - w‖ :=
  exists_norm_eq_iInf_of_complete_convex (isotonicCone_nonempty n)
    (isotonicCone_isComplete n) (isotonicCone_convex n) y

/-- Variational inequality characterizing the isotonic Euclidean projection. -/
theorem isotonicProjection_iff_inner_le_zero {n : ℕ} {y xhat : EuclideanSpace ℝ (Fin n)}
    (hx : xhat ∈ isotonicCone n) :
    (‖y - xhat‖ = ⨅ w : isotonicCone n, ‖y - w‖) ↔
      ∀ z ∈ isotonicCone n, inner ℝ (y - xhat) (z - xhat) ≤ 0 :=
  norm_eq_iInf_iff_real_inner_le_zero (isotonicCone_convex n) hx

/-- Uniqueness of the isotonic Euclidean projection. -/
theorem isotonicProjection_unique {n : ℕ} {y x₁ x₂ : EuclideanSpace ℝ (Fin n)}
    (hx₁ : x₁ ∈ isotonicCone n) (hx₂ : x₂ ∈ isotonicCone n)
    (h₁ : ∀ z ∈ isotonicCone n, inner ℝ (y - x₁) (z - x₁) ≤ 0)
    (h₂ : ∀ z ∈ isotonicCone n, inner ℝ (y - x₂) (z - x₂) ≤ 0) : x₁ = x₂ := by
  have ha : inner ℝ (y - x₁) (x₂ - x₁) ≤ 0 := h₁ x₂ hx₂
  have hb : inner ℝ (y - x₂) (x₁ - x₂) ≤ 0 := h₂ x₁ hx₁
  have hsq : ‖x₁ - x₂‖ ^ 2 ≤ 0 := by
    have hsum : inner ℝ (y - x₁) (x₂ - x₁) + inner ℝ (y - x₂) (x₁ - x₂) = ‖x₁ - x₂‖ ^ 2 := by
      have hneg : x₁ - x₂ = -(x₂ - x₁) := by abel
      have h1 : (y - x₁) - (y - x₂) = x₂ - x₁ := by abel
      rw [hneg, inner_neg_right, ← sub_eq_add_neg, ← inner_sub_left, h1,
        real_inner_self_eq_norm_sq, norm_neg]
    linarith
  have hnorm : ‖x₁ - x₂‖ = 0 := by nlinarith [norm_nonneg (x₁ - x₂)]
  exact sub_eq_zero.mp (norm_eq_zero.mp hnorm)

/-- Moreau cone-polar characterization of the isotonic projection:
`∀ z ∈ K, ⟪y - xhat, z - xhat⟫ ≤ 0` iff `y - xhat ∈ K°` and `⟪y - xhat, xhat⟫ = 0`. -/
theorem isotonicProjection_iff_moreau {n : ℕ} {y xhat : EuclideanSpace ℝ (Fin n)}
    (hx : xhat ∈ isotonicCone n) :
    (∀ z ∈ isotonicCone n, inner ℝ (y - xhat) (z - xhat) ≤ 0) ↔
      (y - xhat ∈ polarIsotonicCone n ∧ inner ℝ (y - xhat) xhat = 0) := by
  constructor
  · intro h
    have h0 : inner ℝ (y - xhat) (-xhat) ≤ 0 := by
      simpa using h 0 (zero_mem_isotonicCone n)
    have hge : 0 ≤ inner ℝ (y - xhat) xhat := by
      rw [inner_neg_right] at h0; linarith
    have h2 : (2 : ℝ) • xhat ∈ isotonicCone n :=
      (isotonicConvexCone n).smul_mem zero_lt_two hx
    have hle : inner ℝ (y - xhat) xhat ≤ 0 := by
      have h2' := h ((2 : ℝ) • xhat) h2
      have heq : (2 : ℝ) • xhat - xhat = xhat := by rw [two_smul, add_sub_cancel_right]
      simpa [heq] using h2'
    have horth : inner ℝ (y - xhat) xhat = 0 := le_antisymm hle hge
    refine ⟨fun z hz => ?_, horth⟩
    have hz' := h z hz
    rw [inner_sub_right, horth, sub_zero] at hz'
    exact hz'
  · rintro ⟨hpol, horth⟩ z hz
    rw [inner_sub_right, horth, sub_zero]
    exact hpol z hz

end StochologyMathlib.Isotonic
