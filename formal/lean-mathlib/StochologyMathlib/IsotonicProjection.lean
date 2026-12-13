module

public import Mathlib.Analysis.InnerProductSpace.PiL2
public import Mathlib.Analysis.Convex.Cone.Basic

/-!
# Isotonic Cone, Moreau Projection Characterization, and CORP-PAV Orthogonality

Defines the closed convex cone of non-decreasing vectors in `EuclideanSpace ℝ (Fin n)`,
establishes existence, uniqueness, and Moreau cone-polar orthogonality, and derives
CORP-PAV orthogonality, the Brier score decomposition, and block-average constancy.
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
  have hnorm : ‖x₁ - x₂‖ = 0 := sq_eq_zero_iff.mp (le_antisymm hsq (sq_nonneg _))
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

/-- Polar-cone residuals sum to zero (mean preservation of isotonic projection). -/
lemma polar_sum_eq_zero {n : ℕ} {u : EuclideanSpace ℝ (Fin n)} (hu : u ∈ polarIsotonicCone n) :
    ∑ i : Fin n, u.ofLp i = 0 := by
  have hpos : inner ℝ u (constVec n 1) ≤ 0 := hu _ (constVec_mem_isotonicCone n 1)
  have hneg : inner ℝ u (constVec n (-1)) ≤ 0 := hu _ (constVec_mem_isotonicCone n (-1))
  rw [PiLp.inner_apply] at hpos hneg
  simp only [constVec, real_inner_eq_re_inner, RCLike.re_to_real] at hpos hneg
  have h1 : (∑ i : Fin n, u.ofLp i) ≤ 0 := by
    simpa [RCLike.inner_apply, conj_trivial] using hpos
  have h2 : -(∑ i : Fin n, u.ofLp i) ≤ 0 := by
    simpa [RCLike.inner_apply, conj_trivial, Finset.sum_neg_distrib] using hneg
  linarith

/-- CORP-PAV orthogonality: `⟪y - xhat, xhat - c · 1⟫ = 0` for any constant `c`. -/
theorem isotonicProjection_corp_orthogonality {n : ℕ} {y xhat : EuclideanSpace ℝ (Fin n)}
    (hx : xhat ∈ isotonicCone n)
    (hproj : ∀ z ∈ isotonicCone n, inner ℝ (y - xhat) (z - xhat) ≤ 0) (c : ℝ) :
    inner ℝ (y - xhat) (xhat - constVec n c) = 0 := by
  obtain ⟨hpol, horth⟩ := (isotonicProjection_iff_moreau hx).mp hproj
  have hsum : ∑ i : Fin n, (y - xhat).ofLp i = 0 := polar_sum_eq_zero hpol
  have hconst : inner ℝ (y - xhat) (constVec n c) = 0 := by
    rw [PiLp.inner_apply]
    simp only [constVec, RCLike.inner_apply, conj_trivial]
    rw [← Finset.mul_sum]
    simpa using congrArg (c * ·) hsum
  rw [inner_sub_right, horth, hconst, sub_zero]

/-- Mean Brier score of forecast vector `u` against outcomes `y`. -/
noncomputable def meanBrier (n : ℕ) (u y : EuclideanSpace ℝ (Fin n)) : ℝ :=
  (1 / (n : ℝ)) * ‖u - y‖ ^ 2

/-- CORP-PAV Brier score decomposition (`BS(p) = REL_CORP - RES_CORP + UNC_0`)
and non-negativity of the cross-term and `REL_CORP` when `p` is isotonic. -/
theorem corp_brier_decomposition {n : ℕ} {p y xhat : EuclideanSpace ℝ (Fin n)}
    (hx : xhat ∈ isotonicCone n)
    (hproj : ∀ z ∈ isotonicCone n, inner ℝ (y - xhat) (z - xhat) ≤ 0) (c : ℝ) :
    meanBrier n p y =
      (meanBrier n p y - meanBrier n xhat y) -
        meanBrier n xhat (constVec n c) + meanBrier n y (constVec n c) ∧
    meanBrier n p y - meanBrier n xhat y =
      (1 / (n : ℝ)) * (‖p - xhat‖ ^ 2 + 2 * inner ℝ (p - xhat) (xhat - y)) ∧
    (p ∈ isotonicCone n →
      0 ≤ inner ℝ (p - xhat) (xhat - y) ∧ 0 ≤ meanBrier n p y - meanBrier n xhat y) := by
  have horth : inner ℝ (y - xhat) (xhat - constVec n c) = 0 :=
    isotonicProjection_corp_orthogonality hx hproj c
  have hpyth : ‖y - constVec n c‖ ^ 2 = ‖y - xhat‖ ^ 2 + ‖xhat - constVec n c‖ ^ 2 := by
    have hsplit : y - constVec n c = (y - xhat) + (xhat - constVec n c) := by abel
    rw [hsplit, norm_add_sq_real, horth]
    ring
  have hrel : ‖p - y‖ ^ 2 - ‖xhat - y‖ ^ 2 =
      ‖p - xhat‖ ^ 2 + 2 * inner ℝ (p - xhat) (xhat - y) := by
    have hsplit : p - y = (p - xhat) + (xhat - y) := by abel
    rw [hsplit, norm_add_sq_real]
    ring
  refine ⟨?_, ?_, ?_⟩
  · simp only [meanBrier]
    rw [norm_sub_rev xhat y, hpyth]
    ring
  · simp only [meanBrier, ← mul_sub, hrel]
  · intro hp
    have hcross : 0 ≤ inner ℝ (p - xhat) (xhat - y) := by
      have h1 := hproj p hp
      have hneg : xhat - y = -(y - xhat) := by abel
      rw [real_inner_comm] at h1
      rw [hneg, inner_neg_right]
      linarith
    refine ⟨hcross, ?_⟩
    simp only [meanBrier, ← mul_sub, hrel]
    positivity

/-- At any strict jump `xhat (k - 1) < xhat k`, the upper-tail residual sum vanishes. -/
theorem isotonicProjection_jump_tail_sum_zero {n : ℕ} {y xhat : EuclideanSpace ℝ (Fin n)}
    (hx : xhat ∈ isotonicCone n)
    (hproj : ∀ z ∈ isotonicCone n, inner ℝ (y - xhat) (z - xhat) ≤ 0)
    (k : Fin n) (hk : 0 < k.val)
    (hjump : xhat.ofLp ⟨k.val - 1, Nat.lt_trans (Nat.sub_lt hk one_pos) k.isLt⟩ < xhat.ofLp k) :
    ∑ j : Fin n, (if k ≤ j then y.ofLp j - xhat.ofLp j else 0) = 0 := by
  let kprev : Fin n := ⟨k.val - 1, Nat.lt_trans (Nat.sub_lt hk one_pos) k.isLt⟩
  let eps : ℝ := xhat.ofLp k - xhat.ofLp kprev
  have heps : 0 < eps := sub_pos.mpr hjump
  have hpol : y - xhat ∈ polarIsotonicCone n :=
    ((isotonicProjection_iff_moreau hx).mp hproj).1
  have hle : inner ℝ (y - xhat) (stepVec n k) ≤ 0 := hpol _ (stepVec_mem_isotonicCone n k)
  have hsub_mem : xhat - eps • stepVec n k ∈ isotonicCone n := by
    intro i j hij
    simp only [PiLp.sub_apply, PiLp.smul_apply, smul_eq_mul, stepVec]
    split_ifs with hi hj hj
    · linarith [hx hij]
    · exact absurd (le_trans hi hij) hj
    · have hik : i ≤ kprev := Nat.le_sub_one_of_lt (not_le.mp hi)
      have h1 : xhat.ofLp i ≤ xhat.ofLp kprev := hx hik
      have h2 : xhat.ofLp k ≤ xhat.ofLp j := hx hj
      dsimp [eps]; linarith
    · linarith [hx hij]
  have hge : 0 ≤ inner ℝ (y - xhat) (stepVec n k) := by
    have h0 := hproj (xhat - eps • stepVec n k) hsub_mem
    have heq : (xhat - eps • stepVec n k) - xhat = -(eps • stepVec n k) := by abel
    rw [heq, inner_neg_right, inner_smul_right] at h0
    exact nonneg_of_mul_nonneg_right (neg_nonpos.mp h0) heps
  have hinner : inner ℝ (y - xhat) (stepVec n k) = 0 := le_antisymm hle hge
  rw [PiLp.inner_apply] at hinner
  simpa [stepVec, RCLike.inner_apply, conj_trivial, mul_ite, mul_one, mul_zero] using hinner

/-- On any block `[a, b]` delimited by strict jumps (or endpoints), the block residual sum
vanishes, so the constant PAV block value equals the block average of `y`. -/
theorem isotonicProjection_block_sum_zero {n : ℕ} {y xhat : EuclideanSpace ℝ (Fin n)}
    (hx : xhat ∈ isotonicCone n)
    (hproj : ∀ z ∈ isotonicCone n, inner ℝ (y - xhat) (z - xhat) ≤ 0)
    (a b : Fin n) (hab : a ≤ b)
    (ha : a.val = 0 ∨
      ∃ (ha0 : 0 < a.val),
        xhat.ofLp ⟨a.val - 1, Nat.lt_trans (Nat.sub_lt ha0 one_pos) a.isLt⟩ < xhat.ofLp a)
    (hb : b.val + 1 = n ∨
      ∃ (hb1 : b.val + 1 < n), xhat.ofLp b < xhat.ofLp ⟨b.val + 1, hb1⟩) :
    ∑ j ∈ Finset.Icc a b, (y.ofLp j - xhat.ofLp j) = 0 := by
  have hpol : y - xhat ∈ polarIsotonicCone n :=
    ((isotonicProjection_iff_moreau hx).mp hproj).1
  have htot : ∑ j : Fin n, (y.ofLp j - xhat.ofLp j) = 0 := by
    simpa using polar_sum_eq_zero hpol
  have htailA : ∑ j : Fin n, (if a ≤ j then y.ofLp j - xhat.ofLp j else 0) = 0 := by
    rcases ha with ha0 | ⟨ha0, hjmp⟩
    · have ha_eq : ∀ j : Fin n, a ≤ j := fun j => Fin.le_def.mpr (by omega)
      simpa [ha_eq] using htot
    · exact isotonicProjection_jump_tail_sum_zero hx hproj a ha0 hjmp
  have htailB : ∑ j : Fin n, (if b < j then y.ofLp j - xhat.ofLp j else 0) = 0 := by
    rcases hb with hb1 | ⟨hb1, hjmp⟩
    · have hnot : ∀ j : Fin n, ¬ b < j := fun j => by
        intro hlt; have := j.isLt; exact absurd (Fin.lt_def.mp hlt) (by omega)
      simp [hnot]
    · let bnext : Fin n := ⟨b.val + 1, hb1⟩
      have hb0 : 0 < bnext.val := Nat.succ_pos _
      have hjmp' : xhat.ofLp ⟨bnext.val - 1, Nat.lt_trans (Nat.sub_lt hb0 one_pos) bnext.isLt⟩ <
          xhat.ofLp bnext := by simpa [bnext] using hjmp
      have hz := isotonicProjection_jump_tail_sum_zero hx hproj bnext hb0 hjmp'
      have heq : ∀ j : Fin n, (bnext ≤ j) ↔ (b < j) := fun j => by
        change bnext.val ≤ j.val ↔ b.val < j.val
        dsimp [bnext]; omega
      simpa [heq] using hz
  have hsplit : (∑ j ∈ Finset.Icc a b, (y.ofLp j - xhat.ofLp j)) =
      (∑ j : Fin n, (if a ≤ j then y.ofLp j - xhat.ofLp j else 0)) -
      (∑ j : Fin n, (if b < j then y.ofLp j - xhat.ofLp j else 0)) := by
    rw [← Finset.sum_filter (p := fun j => a ≤ j), ← Finset.sum_filter (p := fun j => b < j)]
    have hdisj : Disjoint (Finset.Icc a b) (Finset.univ.filter fun j => b < j) := by
      rw [Finset.disjoint_left]
      intro j hj1 hj2
      simp only [Finset.mem_Icc, Finset.mem_filter, Finset.mem_univ, true_and] at hj1 hj2
      exact absurd hj1.2 (not_le_of_gt hj2)
    have hunion : Finset.Icc a b ∪ (Finset.univ.filter fun j => b < j) =
        Finset.univ.filter fun j => a ≤ j := by
      ext j
      simp only [Finset.mem_union, Finset.mem_Icc, Finset.mem_filter, Finset.mem_univ, true_and]
      constructor
      · rintro (⟨h1, _⟩ | h2)
        · exact h1
        · exact le_trans hab (le_of_lt h2)
      · intro h1
        rcases le_or_gt j b with hjb | hjb
        · exact Or.inl ⟨h1, hjb⟩
        · exact Or.inr hjb
    rw [← hunion, Finset.sum_union hdisj, add_sub_cancel_right]
  rw [hsplit, htailA, htailB, sub_zero]

end StochologyMathlib.Isotonic
