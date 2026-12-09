module

public import StochologyMathlib.IsotonicCone

/-!
# CORP-PAV Orthogonality, Brier Decomposition, and Block Constancy

Derives mean preservation, CORP-PAV orthogonality (`⟪y - xhat, xhat - ybar · 1⟫ = 0`),
the CORP-PAV Brier score decomposition (`BS(p) = REL_CORP - RES_CORP + UNC_0`) with
non-negative cross-term, and block-average constancy across strict jumps of `xhat`.
-/

@[expose] public section

namespace StochologyMathlib.Isotonic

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
    nlinarith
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
