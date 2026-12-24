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

/-- No-tie monotone-cone orthogonality: `⟪y - xhat, xhat - c · 1⟫ = 0` for any constant `c`
over `isotonicCone n`. (Tie-pooled CORP-PAV orthogonality and Brier decomposition live in
`section PreorderCone` below.) -/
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

/-- Mean Brier score of forecast vector `u` against outcomes `y` (meaningful for `0 < n`,
as enforced by `corp_brier_decomposition` in `section PreorderCone`). -/
noncomputable def meanBrier (n : ℕ) (u y : EuclideanSpace ℝ (Fin n)) : ℝ :=
  (1 / (n : ℝ)) * ‖u - y‖ ^ 2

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

section PreorderCone

/-- The preorder-isotonic cone induced by a tie-bearing score vector `p : Fin n → ℝ`:
every `x ∈ preorderCone p` respects `p i ≤ p j → x i ≤ x j` (and hence collapses ties `p i = p j → x i = x j`). -/
def preorderCone {n : ℕ} (p : Fin n → ℝ) : Set (EuclideanSpace ℝ (Fin n)) :=
  {x | ∀ i j : Fin n, p i ≤ p j → x.ofLp i ≤ x.ofLp j}

/-- The polar cone of `preorderCone p`. -/
def polarPreorderCone {n : ℕ} (p : Fin n → ℝ) : Set (EuclideanSpace ℝ (Fin n)) :=
  {u | ∀ z ∈ preorderCone p, inner ℝ u z ≤ 0}

/-- Indicator vector `1_S` in `EuclideanSpace ℝ (Fin n)`. -/
def indicatorVec {n : ℕ} (S : Finset (Fin n)) : EuclideanSpace ℝ (Fin n) :=
  WithLp.toLp 2 (fun j => if j ∈ S then (1 : ℝ) else 0)

/-- `U` is upward-closed under the preorder induced by `p`. -/
def isPreorderUpper {n : ℕ} (p : Fin n → ℝ) (U : Finset (Fin n)) : Prop :=
  ∀ i j : Fin n, i ∈ U → p i ≤ p j → j ∈ U

/-- `L` is downward-closed under the preorder induced by `p`. -/
def isPreorderLower {n : ℕ} (p : Fin n → ℝ) (L : Finset (Fin n)) : Prop :=
  ∀ i j : Fin n, j ∈ L → p i ≤ p j → i ∈ L

/-- Upper level-set indicator `1_{t ≤ p j}` in `EuclideanSpace ℝ (Fin n)`. -/
noncomputable def upperLevelVec {n : ℕ} (p : Fin n → ℝ) (t : ℝ) : EuclideanSpace ℝ (Fin n) :=
  WithLp.toLp 2 (fun j => if t ≤ p j then (1 : ℝ) else 0)

/-- `preorderCone p` bundled as a `ConvexCone ℝ`. -/
def preorderConvexCone {n : ℕ} (p : Fin n → ℝ) : ConvexCone ℝ (EuclideanSpace ℝ (Fin n)) where
  carrier := preorderCone p
  smul_mem' _ hc _ hx i j hij := mul_le_mul_of_nonneg_left (hx i j hij) (le_of_lt hc)
  add_mem' _ hx _ hy i j hij := add_le_add (hx i j hij) (hy i j hij)

lemma preorderCone_tie_eq {n : ℕ} {p : Fin n → ℝ} {x : EuclideanSpace ℝ (Fin n)}
    (hx : x ∈ preorderCone p) {i j : Fin n} (htie : p i = p j) : x.ofLp i = x.ofLp j :=
  le_antisymm (hx i j htie.le) (hx j i htie.symm.le)

/-- `CE-5`: `isotonicCone 2` is strictly larger than `preorderCone p` when `p` has ties (`p = ![0, 0]`). -/
theorem isotonicCone_strictly_larger_than_preorderCone_tie :
    let p : Fin 2 → ℝ := ![0, 0]
    let x : EuclideanSpace ℝ (Fin 2) := WithLp.toLp 2 ![0, 1]
    x ∈ isotonicCone 2 ∧ x ∉ preorderCone p := by
  refine ⟨?_, ?_⟩
  · intro i j hij
    fin_cases i <;> fin_cases j <;> simp_all
  · intro hx
    have h10 : (WithLp.toLp 2 (![0, 1] : Fin 2 → ℝ)).ofLp 1 ≤
        (WithLp.toLp 2 (![0, 1] : Fin 2 → ℝ)).ofLp 0 :=
      hx 1 0 (by simp)
    norm_num at h10

lemma zero_mem_preorderCone {n : ℕ} (p : Fin n → ℝ) :
    (0 : EuclideanSpace ℝ (Fin n)) ∈ preorderCone p :=
  fun _ _ _ => le_rfl

lemma constVec_mem_preorderCone {n : ℕ} (p : Fin n → ℝ) (c : ℝ) :
    constVec n c ∈ preorderCone p :=
  fun _ _ _ => le_rfl

lemma indicatorVec_mem_preorderCone_of_upper {n : ℕ} {p : Fin n → ℝ} {U : Finset (Fin n)}
    (hU : isPreorderUpper p U) : indicatorVec U ∈ preorderCone p := by
  intro i j hij
  dsimp [indicatorVec]
  split_ifs with hi hj hj
  · exact le_rfl
  · exact absurd (hU i j hi hij) hj
  · exact zero_le_one
  · exact le_rfl

lemma upperLevelVec_mem_preorderCone {n : ℕ} (p : Fin n → ℝ) (t : ℝ) :
    upperLevelVec p t ∈ preorderCone p := by
  intro i j hij
  dsimp [upperLevelVec]
  split_ifs with hi hj hj
  · exact le_rfl
  · exact absurd (le_trans hi hij) hj
  · exact zero_le_one
  · exact le_rfl

lemma preorderCone_nonempty {n : ℕ} (p : Fin n → ℝ) : (preorderCone p).Nonempty :=
  ⟨0, zero_mem_preorderCone p⟩

lemma preorderCone_convex {n : ℕ} (p : Fin n → ℝ) : Convex ℝ (preorderCone p) :=
  (preorderConvexCone p).convex

lemma preorderCone_isClosed {n : ℕ} (p : Fin n → ℝ) : IsClosed (preorderCone p) := by
  have hEq : preorderCone p =
      ⋂ (i : Fin n) (j : Fin n) (_ : p i ≤ p j),
        {x : EuclideanSpace ℝ (Fin n) | x.ofLp i ≤ x.ofLp j} := by
    ext x
    simp [preorderCone]
  rw [hEq]
  refine isClosed_iInter fun i => isClosed_iInter fun j => isClosed_iInter fun _ => ?_
  exact isClosed_le (PiLp.continuous_apply 2 (fun _ => ℝ) i)
    (PiLp.continuous_apply 2 (fun _ => ℝ) j)

lemma preorderCone_isComplete {n : ℕ} (p : Fin n → ℝ) : IsComplete (preorderCone p) :=
  (preorderCone_isClosed p).isComplete

/-- Existence of the Euclidean projection onto `preorderCone p`. -/
theorem exists_preorderProjection {n : ℕ} (p : Fin n → ℝ) (y : EuclideanSpace ℝ (Fin n)) :
    ∃ xhat ∈ preorderCone p, ‖y - xhat‖ = ⨅ w : preorderCone p, ‖y - w‖ :=
  exists_norm_eq_iInf_of_complete_convex (preorderCone_nonempty p)
    (preorderCone_isComplete p) (preorderCone_convex p) y

/-- Variational inequality characterizing the `preorderCone p` projection. -/
theorem preorderProjection_iff_inner_le_zero {n : ℕ} {p : Fin n → ℝ}
    {y xhat : EuclideanSpace ℝ (Fin n)} (hx : xhat ∈ preorderCone p) :
    (‖y - xhat‖ = ⨅ w : preorderCone p, ‖y - w‖) ↔
      ∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0 :=
  norm_eq_iInf_iff_real_inner_le_zero (preorderCone_convex p) hx

/-- Uniqueness of the `preorderCone p` Euclidean projection. -/
theorem preorderProjection_unique {n : ℕ} {p : Fin n → ℝ}
    {y x₁ x₂ : EuclideanSpace ℝ (Fin n)} (hx₁ : x₁ ∈ preorderCone p) (hx₂ : x₂ ∈ preorderCone p)
    (h₁ : ∀ z ∈ preorderCone p, inner ℝ (y - x₁) (z - x₁) ≤ 0)
    (h₂ : ∀ z ∈ preorderCone p, inner ℝ (y - x₂) (z - x₂) ≤ 0) : x₁ = x₂ :=
  have ha : inner ℝ (y - x₁) (x₂ - x₁) ≤ 0 := h₁ x₂ hx₂
  have hb : inner ℝ (y - x₂) (x₁ - x₂) ≤ 0 := h₂ x₁ hx₁
  have hsq : ‖x₁ - x₂‖ ^ 2 ≤ 0 := by
    have hsum : inner ℝ (y - x₁) (x₂ - x₁) + inner ℝ (y - x₂) (x₁ - x₂) = ‖x₁ - x₂‖ ^ 2 := by
      have hneg : x₁ - x₂ = -(x₂ - x₁) := by abel
      have h1 : (y - x₁) - (y - x₂) = x₂ - x₁ := by abel
      rw [hneg, inner_neg_right, ← sub_eq_add_neg, ← inner_sub_left, h1,
        real_inner_self_eq_norm_sq, norm_neg]
    linarith
  sub_eq_zero.mp (norm_eq_zero.mp (sq_eq_zero_iff.mp (le_antisymm hsq (sq_nonneg _))))

/-- Moreau/KKT characterization of the `preorderCone p` projection:
`∀ z ∈ K_p, ⟪y - xhat, z - xhat⟫ ≤ 0` iff `y - xhat ∈ K_p°` and `⟪y - xhat, xhat⟫ = 0`. -/
theorem preorderProjection_iff_moreau {n : ℕ} {p : Fin n → ℝ}
    {y xhat : EuclideanSpace ℝ (Fin n)} (hx : xhat ∈ preorderCone p) :
    (∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0) ↔
      (y - xhat ∈ polarPreorderCone p ∧ inner ℝ (y - xhat) xhat = 0) := by
  constructor
  · intro h
    have h0 : inner ℝ (y - xhat) (-xhat) ≤ 0 := by
      simpa using h 0 (zero_mem_preorderCone p)
    have hge : 0 ≤ inner ℝ (y - xhat) xhat := by
      rw [inner_neg_right] at h0; linarith
    have h2 : (2 : ℝ) • xhat ∈ preorderCone p :=
      (preorderConvexCone p).smul_mem zero_lt_two hx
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

/-- Polar residuals of `preorderCone p` sum to zero. -/
lemma preorder_polar_sum_eq_zero {n : ℕ} {p : Fin n → ℝ}
    {u : EuclideanSpace ℝ (Fin n)} (hu : u ∈ polarPreorderCone p) :
    ∑ i : Fin n, u.ofLp i = 0 := by
  have hpos : inner ℝ u (constVec n 1) ≤ 0 := hu _ (constVec_mem_preorderCone p 1)
  have hneg : inner ℝ u (constVec n (-1)) ≤ 0 := hu _ (constVec_mem_preorderCone p (-1))
  rw [PiLp.inner_apply] at hpos hneg
  simp only [constVec, RCLike.inner_apply, conj_trivial] at hpos hneg
  have h1 : (∑ i : Fin n, u.ofLp i) ≤ 0 := by simpa using hpos
  have h2 : -(∑ i : Fin n, u.ofLp i) ≤ 0 := by simpa [Finset.sum_neg_distrib] using hneg
  linarith

private lemma inner_indicatorVec_eq {n : ℕ} (u : EuclideanSpace ℝ (Fin n)) (S : Finset (Fin n)) :
    inner ℝ u (indicatorVec S) = ∑ j ∈ S, u.ofLp j := by
  rw [PiLp.inner_apply]
  simp only [indicatorVec, RCLike.inner_apply, conj_trivial, ite_mul, one_mul, zero_mul,
    Finset.sum_ite_mem, Finset.univ_inter]

/-- KKT upper-set inequality: for every `p`-upper set `U`, `∑ j ∈ U, (y j - xhat j) ≤ 0`. -/
theorem preorderProjection_upperSet_sum_nonpos {n : ℕ} {p : Fin n → ℝ}
    {y xhat : EuclideanSpace ℝ (Fin n)} (hx : xhat ∈ preorderCone p)
    (hproj : ∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0)
    {U : Finset (Fin n)} (hU : isPreorderUpper p U) :
    ∑ j ∈ U, (y.ofLp j - xhat.ofLp j) ≤ 0 := by
  have hpol : y - xhat ∈ polarPreorderCone p := ((preorderProjection_iff_moreau hx).mp hproj).1
  have hle := hpol (indicatorVec U) (indicatorVec_mem_preorderCone_of_upper hU)
  simpa [inner_indicatorVec_eq] using hle

/-- Upper level sets `{j | t ≤ p j}` are `p`-upper, so `∑_{t ≤ p j} (y j - xhat j) ≤ 0`. -/
theorem preorderProjection_upperLevel_sum_nonpos {n : ℕ} {p : Fin n → ℝ}
    {y xhat : EuclideanSpace ℝ (Fin n)} (hx : xhat ∈ preorderCone p)
    (hproj : ∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0) (t : ℝ) :
    ∑ j ∈ Finset.univ.filter (fun j => t ≤ p j), (y.ofLp j - xhat.ofLp j) ≤ 0 := by
  refine preorderProjection_upperSet_sum_nonpos hx hproj ?_
  intro i j hi hij
  simp only [Finset.mem_filter, Finset.mem_univ, true_and] at hi ⊢
  exact le_trans hi hij

/-- Dual KKT lower-set inequality: for every `p`-lower set `L`, `0 ≤ ∑ j ∈ L, (y j - xhat j)`. -/
theorem preorderProjection_lowerSet_sum_nonneg {n : ℕ} {p : Fin n → ℝ}
    {y xhat : EuclideanSpace ℝ (Fin n)} (hx : xhat ∈ preorderCone p)
    (hproj : ∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0)
    {L : Finset (Fin n)} (hL : isPreorderLower p L) :
    0 ≤ ∑ j ∈ L, (y.ofLp j - xhat.ofLp j) := by
  have hU : isPreorderUpper p (Finset.univ \ L) := by
    intro i j hi hij
    simp only [Finset.mem_sdiff, Finset.mem_univ, true_and] at hi ⊢
    intro hj
    exact hi (hL i j hj hij)
  have hup := preorderProjection_upperSet_sum_nonpos hx hproj hU
  have hpol : y - xhat ∈ polarPreorderCone p := ((preorderProjection_iff_moreau hx).mp hproj).1
  have htot : ∑ j : Fin n, (y.ofLp j - xhat.ofLp j) = 0 := by
    simpa using preorder_polar_sum_eq_zero hpol
  have hsplit : ∑ j ∈ Finset.univ \ L, (y.ofLp j - xhat.ofLp j) +
      ∑ j ∈ L, (y.ofLp j - xhat.ofLp j) = ∑ j : Fin n, (y.ofLp j - xhat.ofLp j) :=
    Finset.sum_sdiff (Finset.subset_univ L)
  linarith

private lemma level_gap_pos {n : ℕ} (xhat : EuclideanSpace ℝ (Fin n)) (c : ℝ) :
    ∃ ε : ℝ, 0 < ε ∧ ∀ j : Fin n, xhat.ofLp j ≠ c → 2 * ε ≤ |xhat.ofLp j - c| := by
  let diffs := Finset.univ.filter (fun j : Fin n => xhat.ofLp j ≠ c)
  by_cases hne : diffs.Nonempty
  · let δ := diffs.inf' hne (fun j => |xhat.ofLp j - c|)
    have hδ : 0 < δ := (Finset.lt_inf'_iff hne).mpr fun j hj => by
      have hne_c : xhat.ofLp j ≠ c := (Finset.mem_filter.mp hj).2
      exact abs_pos.mpr (sub_ne_zero.mpr hne_c)
    refine ⟨δ / 2, by linarith, fun j hj => ?_⟩
    have hj_mem : j ∈ diffs := Finset.mem_filter.mpr ⟨Finset.mem_univ j, hj⟩
    have hle : δ ≤ |xhat.ofLp j - c| := Finset.inf'_le (fun k => |xhat.ofLp k - c|) hj_mem
    linarith
  · refine ⟨1 / 2, by norm_num, fun j hj => ?_⟩
    exact absurd ⟨j, Finset.mem_filter.mpr ⟨Finset.mem_univ j, hj⟩⟩ hne

/-- PAV level-block zero-sum: on any level block `S = {j | xhat j = c}`, the residual sum vanishes. -/
theorem preorderProjection_level_block_sum_zero {n : ℕ} {p : Fin n → ℝ}
    {y xhat : EuclideanSpace ℝ (Fin n)} (hx : xhat ∈ preorderCone p)
    (hproj : ∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0) (c : ℝ) :
    ∑ j ∈ Finset.univ.filter (fun j => xhat.ofLp j = c), (y.ofLp j - xhat.ofLp j) = 0 := by
  let S := Finset.univ.filter (fun j : Fin n => xhat.ofLp j = c)
  obtain ⟨ε, hε, hgap⟩ := level_gap_pos xhat c
  have hmem_plus : xhat + ε • indicatorVec S ∈ preorderCone p := by
    intro i j hij
    have hxij : xhat.ofLp i ≤ xhat.ofLp j := hx i j hij
    simp only [PiLp.add_apply, PiLp.smul_apply, smul_eq_mul, indicatorVec]
    split_ifs with hi hj hj
    · linarith
    · have hi_eq : xhat.ofLp i = c := (Finset.mem_filter.mp hi).2
      have hj_ne : xhat.ofLp j ≠ c := fun h => hj (Finset.mem_filter.mpr ⟨Finset.mem_univ j, h⟩)
      have hj_gt : c < xhat.ofLp j := lt_of_le_of_ne (hi_eq ▸ hxij) hj_ne.symm
      have hg := hgap j hj_ne
      rw [abs_of_pos (sub_pos.mpr hj_gt)] at hg
      linarith
    · have hj_eq : xhat.ofLp j = c := (Finset.mem_filter.mp hj).2
      have hi_ne : xhat.ofLp i ≠ c := fun h => hi (Finset.mem_filter.mpr ⟨Finset.mem_univ i, h⟩)
      have hi_lt : xhat.ofLp i < c := lt_of_le_of_ne (hj_eq ▸ hxij) hi_ne
      have hg := hgap i hi_ne
      rw [abs_of_neg (sub_neg.mpr hi_lt)] at hg
      linarith
    · simpa using hxij
  have hmem_minus : xhat - ε • indicatorVec S ∈ preorderCone p := by
    intro i j hij
    have hxij : xhat.ofLp i ≤ xhat.ofLp j := hx i j hij
    simp only [PiLp.sub_apply, PiLp.smul_apply, smul_eq_mul, indicatorVec]
    split_ifs with hi hj hj
    · linarith
    · have hi_eq : xhat.ofLp i = c := (Finset.mem_filter.mp hi).2
      have hj_ne : xhat.ofLp j ≠ c := fun h => hj (Finset.mem_filter.mpr ⟨Finset.mem_univ j, h⟩)
      have hj_gt : c < xhat.ofLp j := lt_of_le_of_ne (hi_eq ▸ hxij) hj_ne.symm
      have hg := hgap j hj_ne
      rw [abs_of_pos (sub_pos.mpr hj_gt)] at hg
      linarith
    · have hj_eq : xhat.ofLp j = c := (Finset.mem_filter.mp hj).2
      have hi_ne : xhat.ofLp i ≠ c := fun h => hi (Finset.mem_filter.mpr ⟨Finset.mem_univ i, h⟩)
      have hi_lt : xhat.ofLp i < c := lt_of_le_of_ne (hj_eq ▸ hxij) hi_ne
      have hg := hgap i hi_ne
      rw [abs_of_neg (sub_neg.mpr hi_lt)] at hg
      linarith
    · simpa using hxij
  have hplus := hproj (xhat + ε • indicatorVec S) hmem_plus
  have hminus := hproj (xhat - ε • indicatorVec S) hmem_minus
  rw [add_sub_cancel_left, inner_smul_right, inner_indicatorVec_eq] at hplus
  rw [sub_sub_cancel_left, inner_neg_right, inner_smul_right, inner_indicatorVec_eq] at hminus
  simp only [PiLp.sub_apply] at hplus hminus
  have hle0 : ∑ j ∈ S, (y.ofLp j - xhat.ofLp j) ≤ 0 := nonpos_of_mul_nonpos_right hplus hε
  have hge0 : 0 ≤ ∑ j ∈ S, (y.ofLp j - xhat.ofLp j) := by
    have hnn : 0 ≤ ε * ∑ j ∈ S, (y.ofLp j - xhat.ofLp j) := by linarith
    exact nonneg_of_mul_nonneg_right hnn hε
  exact le_antisymm hle0 hge0

/-- Block-average constancy: every non-empty PAV level block `S = {j | xhat j = c}` satisfies
`c = (∑ j ∈ S, y j) / |S|`. -/
theorem preorderProjection_level_block_average {n : ℕ} {p : Fin n → ℝ}
    {y xhat : EuclideanSpace ℝ (Fin n)} (hx : xhat ∈ preorderCone p)
    (hproj : ∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0) (c : ℝ)
    (hne : (Finset.univ.filter (fun j => xhat.ofLp j = c)).Nonempty) :
    c = (∑ j ∈ Finset.univ.filter (fun j => xhat.ofLp j = c), y.ofLp j) /
      ((Finset.univ.filter (fun j => xhat.ofLp j = c)).card : ℝ) := by
  let S := Finset.univ.filter (fun j : Fin n => xhat.ofLp j = c)
  have hzero := preorderProjection_level_block_sum_zero hx hproj c
  have hsum_eq : ∑ j ∈ S, xhat.ofLp j = ∑ j ∈ S, y.ofLp j := by
    have hsub : ∑ j ∈ S, y.ofLp j - ∑ j ∈ S, xhat.ofLp j = 0 := by
      simpa [Finset.sum_sub_distrib] using hzero
    linarith
  have hx_const : ∑ j ∈ S, xhat.ofLp j = (S.card : ℝ) * c := by
    calc ∑ j ∈ S, xhat.ofLp j
        = ∑ _j ∈ S, c := Finset.sum_congr rfl fun j hj => (Finset.mem_filter.mp hj).2
      _ = (S.card : ℝ) * c := by simp [nsmul_eq_mul]
  have hcard : (0 : ℝ) < (S.card : ℝ) := Nat.cast_pos.mpr hne.card_pos
  rw [eq_div_iff hcard.ne']
  linarith

/-- Sample mean `(1 / n) * ∑ i, y i` of a vector in `EuclideanSpace ℝ (Fin n)`. -/
noncomputable def sampleMean {n : ℕ} (y : EuclideanSpace ℝ (Fin n)) : ℝ :=
  (1 / (n : ℝ)) * ∑ i : Fin n, y.ofLp i

/-- Tie-pooled CORP-PAV orthogonality over `preorderCone p`: `⟪y - xhat, xhat - c · 1⟫ = 0`
for any constant `c`. -/
theorem preorderProjection_corp_orthogonality {n : ℕ} {p : Fin n → ℝ}
    {y xhat : EuclideanSpace ℝ (Fin n)} (hx : xhat ∈ preorderCone p)
    (hproj : ∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0) (c : ℝ) :
    inner ℝ (y - xhat) (xhat - constVec n c) = 0 := by
  obtain ⟨hpol, horth⟩ := (preorderProjection_iff_moreau hx).mp hproj
  have hsum : ∑ i : Fin n, (y - xhat).ofLp i = 0 := preorder_polar_sum_eq_zero hpol
  have hconst : inner ℝ (y - xhat) (constVec n c) = 0 := by
    rw [PiLp.inner_apply]
    simp only [constVec, RCLike.inner_apply, conj_trivial]
    rw [← Finset.mul_sum]
    simpa using congrArg (c * ·) hsum
  rw [inner_sub_right, horth, hconst, sub_zero]

/-- For binary outcomes `y ∈ {0, 1}^n` with `0 < n`, sample Brier uncertainty equals
`yBar * (1 - yBar)`. -/
theorem meanBrier_binary_unc0 {n : ℕ} (hn : 0 < n) {y : EuclideanSpace ℝ (Fin n)}
    (hbin : ∀ i : Fin n, y.ofLp i = 0 ∨ y.ofLp i = 1) :
    meanBrier n y (constVec n (sampleMean y)) = sampleMean y * (1 - sampleMean y) := by
  have hn_pos : (0 : ℝ) < (n : ℝ) := Nat.cast_pos.mpr hn
  have hn_ne : (n : ℝ) ≠ 0 := hn_pos.ne'
  have hsum_y : ∑ i : Fin n, y.ofLp i = (n : ℝ) * sampleMean y := by
    unfold sampleMean
    field_simp [hn_ne]
  have hsq_eq : ∀ i : Fin n, y.ofLp i * y.ofLp i = y.ofLp i := fun i => by
    rcases hbin i with h0 | h1
    · simp [h0]
    · simp [h1]
  have hnorm : ‖y - constVec n (sampleMean y)‖ ^ 2 =
      (n : ℝ) * (sampleMean y * (1 - sampleMean y)) := by
    rw [← real_inner_self_eq_norm_sq, PiLp.inner_apply]
    have hterm : ∑ i : Fin n, inner ℝ ((y - constVec n (sampleMean y)).ofLp i)
        ((y - constVec n (sampleMean y)).ofLp i) =
        ∑ i : Fin n, (y.ofLp i - 2 * sampleMean y * y.ofLp i + sampleMean y ^ 2) := by
      refine Finset.sum_congr rfl fun i _ => ?_
      simp only [PiLp.sub_apply, constVec, RCLike.inner_apply, conj_trivial]
      linarith [hsq_eq i]
    rw [hterm, Finset.sum_add_distrib, Finset.sum_sub_distrib, ← Finset.mul_sum, hsum_y]
    simp only [Finset.sum_const, Finset.card_univ, Fintype.card_fin, nsmul_eq_mul]
    ring
  unfold meanBrier
  rw [hnorm]
  field_simp [hn_ne]

/-- Exact tie-pooled CORP-PAV Brier score decomposition (`BS(p) = REL_CORP - RES_CORP + UNC_0`;
Dimitriadis, Gneiting & Jordan 2021; Appendix A.3 #16) over `preorderCone p` for `0 < n` and
binary outcomes `y ∈ {0, 1}^n`, using `preorderProjection_corp_orthogonality` at
`c = sampleMean y` and `meanBrier_binary_unc0` to prove the decomposition with
`UNC_0 = yBar * (1 - yBar)`, non-negativity of the cross-term / `REL_CORP` / `RES_CORP` / `UNC_0`,
calibration mean preservation `sampleMean xhat = yBar`, and `xhat i ∈ [0, 1]`. -/
theorem corp_brier_decomposition {n : ℕ} (hn : 0 < n) {p : Fin n → ℝ}
    {y xhat : EuclideanSpace ℝ (Fin n)}
    (hbin : ∀ i : Fin n, y.ofLp i = 0 ∨ y.ofLp i = 1)
    (hx : xhat ∈ preorderCone p)
    (hproj : ∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0) :
    let pVec : EuclideanSpace ℝ (Fin n) := WithLp.toLp 2 p
    let yBar : ℝ := sampleMean y
    let relCorp : ℝ := meanBrier n pVec y - meanBrier n xhat y
    let resCorp : ℝ := meanBrier n xhat (constVec n yBar)
    let unc0 : ℝ := yBar * (1 - yBar)
    meanBrier n pVec y = relCorp - resCorp + unc0 ∧
    relCorp = (1 / (n : ℝ)) * (‖pVec - xhat‖ ^ 2 + 2 * inner ℝ (pVec - xhat) (xhat - y)) ∧
    0 ≤ inner ℝ (pVec - xhat) (xhat - y) ∧
    0 ≤ relCorp ∧ 0 ≤ resCorp ∧ 0 ≤ unc0 ∧
    sampleMean xhat = yBar ∧
    (∀ i : Fin n, 0 ≤ xhat.ofLp i ∧ xhat.ofLp i ≤ 1) := by
  dsimp only
  let pVec : EuclideanSpace ℝ (Fin n) := WithLp.toLp 2 p
  let yBar : ℝ := sampleMean y
  have hp_mem : pVec ∈ preorderCone p := fun _ _ h => h
  have horth : inner ℝ (y - xhat) (xhat - constVec n yBar) = 0 :=
    preorderProjection_corp_orthogonality hx hproj yBar
  have hpyth : ‖y - constVec n yBar‖ ^ 2 = ‖y - xhat‖ ^ 2 + ‖xhat - constVec n yBar‖ ^ 2 := by
    have hsplit : y - constVec n yBar = (y - xhat) + (xhat - constVec n yBar) := by abel
    rw [hsplit, norm_add_sq_real, horth]
    ring
  have hrel : ‖pVec - y‖ ^ 2 - ‖xhat - y‖ ^ 2 =
      ‖pVec - xhat‖ ^ 2 + 2 * inner ℝ (pVec - xhat) (xhat - y) := by
    have hsplit : pVec - y = (pVec - xhat) + (xhat - y) := by abel
    rw [hsplit, norm_add_sq_real]
    ring
  have hcross : 0 ≤ inner ℝ (pVec - xhat) (xhat - y) := by
    have h1 := hproj pVec hp_mem
    have hneg : xhat - y = -(y - xhat) := by abel
    rw [real_inner_comm] at h1
    rw [hneg, inner_neg_right]
    linarith
  have hunc_eq : meanBrier n y (constVec n yBar) = yBar * (1 - yBar) :=
    meanBrier_binary_unc0 hn hbin
  have hn_pos : (0 : ℝ) < (n : ℝ) := Nat.cast_pos.mpr hn
  have hy_bounds : ∀ i : Fin n, 0 ≤ y.ofLp i ∧ y.ofLp i ≤ 1 := fun i => by
    rcases hbin i with h0 | h1
    · simp [h0]
    · simp [h1]
  have hyBar0 : 0 ≤ yBar :=
    mul_nonneg (by positivity) (Finset.sum_nonneg fun i _ => (hy_bounds i).1)
  have hyBar1 : yBar ≤ 1 := by
    unfold yBar sampleMean
    have hsum_le : ∑ i : Fin n, y.ofLp i ≤ (n : ℝ) := by
      calc ∑ i : Fin n, y.ofLp i
          ≤ ∑ _i : Fin n, (1 : ℝ) := Finset.sum_le_sum fun i _ => (hy_bounds i).2
        _ = (n : ℝ) := by simp
    have := mul_le_mul_of_nonneg_left hsum_le (show (0 : ℝ) ≤ 1 / (n : ℝ) by positivity)
    field_simp [hn_pos.ne'] at this ⊢
    linarith
  have hmean_eq : sampleMean xhat = yBar := by
    have hpol : y - xhat ∈ polarPreorderCone p := ((preorderProjection_iff_moreau hx).mp hproj).1
    have hsum0 : ∑ i : Fin n, (y.ofLp i - xhat.ofLp i) = 0 := by
      simpa using preorder_polar_sum_eq_zero hpol
    rw [Finset.sum_sub_distrib] at hsum0
    unfold sampleMean yBar sampleMean
    congr 1
    linarith
  have hx_range : ∀ i : Fin n, 0 ≤ xhat.ofLp i ∧ xhat.ofLp i ≤ 1 := fun i => by
    let S := Finset.univ.filter (fun j : Fin n => xhat.ofLp j = xhat.ofLp i)
    have hne : S.Nonempty := ⟨i, Finset.mem_filter.mpr ⟨Finset.mem_univ i, rfl⟩⟩
    have havg : xhat.ofLp i = (∑ j ∈ S, y.ofLp j) / (S.card : ℝ) :=
      preorderProjection_level_block_average hx hproj (xhat.ofLp i) hne
    have hcard_pos : (0 : ℝ) < (S.card : ℝ) := Nat.cast_pos.mpr hne.card_pos
    rw [havg]
    refine ⟨div_nonneg (Finset.sum_nonneg fun j _ => (hy_bounds j).1) hcard_pos.le, ?_⟩
    rw [div_le_one hcard_pos]
    calc ∑ j ∈ S, y.ofLp j
        ≤ ∑ _j ∈ S, (1 : ℝ) := Finset.sum_le_sum fun j _ => (hy_bounds j).2
      _ = (S.card : ℝ) := by simp
  refine ⟨?_, ?_, hcross, ?_, ?_, mul_nonneg hyBar0 (sub_nonneg.mpr hyBar1), hmean_eq, hx_range⟩
  · rw [← hunc_eq]
    simp only [meanBrier]
    rw [norm_sub_rev xhat y, hpyth]
    ring
  · dsimp only [pVec] at hrel
    rw [meanBrier, meanBrier, ← mul_sub, hrel]
  · dsimp only [pVec] at hrel hcross
    rw [meanBrier, meanBrier, ← mul_sub, hrel]
    positivity
  · simp only [meanBrier]
    positivity

/-- Concrete tie-pooling witness (`n = 2`, `p = [1/2, 1/2]`, `y = [0, 1]`): projecting onto
`preorderCone p` pools the tied pair to `xhat = [1/2, 1/2]`, yielding `REL_CORP = 0`,
`RES_CORP = 0`, and `UNC_0 = 1/4` (eliminating the spurious `REL = 1/4` from `isotonicCone 2`). -/
theorem corp_brier_tie_pooling_witness :
    let p : Fin 2 → ℝ := ![1 / 2, 1 / 2]
    let y : EuclideanSpace ℝ (Fin 2) := WithLp.toLp 2 ![0, 1]
    let xhat : EuclideanSpace ℝ (Fin 2) := WithLp.toLp 2 ![1 / 2, 1 / 2]
    xhat ∈ preorderCone p ∧
    (∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0) ∧
    meanBrier 2 (WithLp.toLp 2 p) y - meanBrier 2 xhat y = 0 ∧
    meanBrier 2 xhat (constVec 2 (sampleMean y)) = 0 ∧
    sampleMean y * (1 - sampleMean y) = 1 / 4 := by
  dsimp only
  let p : Fin 2 → ℝ := ![1 / 2, 1 / 2]
  let y : EuclideanSpace ℝ (Fin 2) := WithLp.toLp 2 ![0, 1]
  let xhat : EuclideanSpace ℝ (Fin 2) := WithLp.toLp 2 ![1 / 2, 1 / 2]
  have hx : xhat ∈ preorderCone p := by
    intro i j _
    fin_cases i <;> fin_cases j <;> simp [xhat]
  have hproj : ∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0 := by
    intro z hz
    have htie : z.ofLp 0 = z.ofLp 1 := preorderCone_tie_eq hz (by simp [p])
    rw [PiLp.inner_apply, Fin.sum_univ_two]
    simp only [PiLp.sub_apply, RCLike.inner_apply, conj_trivial, y, xhat,
      Matrix.cons_val_zero, Matrix.cons_val_one]
    linarith
  have hmean : sampleMean y = 1 / 2 := by
    unfold sampleMean
    rw [Fin.sum_univ_two]
    simp only [y, Matrix.cons_val_zero, Matrix.cons_val_one]
    norm_num
  have hres0 : xhat - constVec 2 (sampleMean y) = 0 := by
    ext i
    fin_cases i <;> simp [xhat, constVec, hmean]
  refine ⟨hx, hproj, sub_self _, ?_, ?_⟩
  · rw [meanBrier, hres0]
    simp
  · rw [hmean]; norm_num

/-- Strict upper/weak-upper level cuts of `xhat` (`{j | c < xhat j}` and `{j | c ≤ xhat j}`) have zero residual sum. -/
theorem preorderProjection_strictUpper_sum_zero {n : ℕ} {p : Fin n → ℝ}
    {y xhat : EuclideanSpace ℝ (Fin n)} (hx : xhat ∈ preorderCone p)
    (hproj : ∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0) (c : ℝ) :
    ∑ j ∈ Finset.univ.filter (fun j => c < xhat.ofLp j), (y.ofLp j - xhat.ofLp j) = 0 ∧
    ∑ j ∈ Finset.univ.filter (fun j => c ≤ xhat.ofLp j), (y.ofLp j - xhat.ofLp j) = 0 := by
  let Ugt := Finset.univ.filter (fun j : Fin n => c < xhat.ofLp j)
  let S := Finset.univ.filter (fun j : Fin n => xhat.ofLp j = c)
  let Uge := Finset.univ.filter (fun j : Fin n => c ≤ xhat.ofLp j)
  obtain ⟨ε, hε, hgap⟩ := level_gap_pos xhat c
  have hmem_plus : xhat + ε • indicatorVec Ugt ∈ preorderCone p := by
    intro i j hij
    have hxij : xhat.ofLp i ≤ xhat.ofLp j := hx i j hij
    simp only [PiLp.add_apply, PiLp.smul_apply, smul_eq_mul, indicatorVec]
    split_ifs with hi hj hj
    · linarith
    · have hi_gt : c < xhat.ofLp i := (Finset.mem_filter.mp hi).2
      have hj_le : xhat.ofLp j ≤ c :=
        le_of_not_gt fun h => hj (Finset.mem_filter.mpr ⟨Finset.mem_univ j, h⟩)
      linarith
    · linarith
    · simpa using hxij
  have hmem_minus : xhat - ε • indicatorVec Ugt ∈ preorderCone p := by
    intro i j hij
    have hxij : xhat.ofLp i ≤ xhat.ofLp j := hx i j hij
    simp only [PiLp.sub_apply, PiLp.smul_apply, smul_eq_mul, indicatorVec]
    split_ifs with hi hj hj
    · linarith
    · have hi_gt : c < xhat.ofLp i := (Finset.mem_filter.mp hi).2
      have hj_le : xhat.ofLp j ≤ c :=
        le_of_not_gt fun h => hj (Finset.mem_filter.mpr ⟨Finset.mem_univ j, h⟩)
      linarith
    · have hj_gt : c < xhat.ofLp j := (Finset.mem_filter.mp hj).2
      have hi_le : xhat.ofLp i ≤ c :=
        le_of_not_gt fun h => hi (Finset.mem_filter.mpr ⟨Finset.mem_univ i, h⟩)
      have hj_ne : xhat.ofLp j ≠ c := ne_of_gt hj_gt
      have hg := hgap j hj_ne
      rw [abs_of_pos (sub_pos.mpr hj_gt)] at hg
      linarith
    · simpa using hxij
  have hplus := hproj (xhat + ε • indicatorVec Ugt) hmem_plus
  have hminus := hproj (xhat - ε • indicatorVec Ugt) hmem_minus
  rw [add_sub_cancel_left, inner_smul_right, inner_indicatorVec_eq] at hplus
  rw [sub_sub_cancel_left, inner_neg_right, inner_smul_right, inner_indicatorVec_eq] at hminus
  simp only [PiLp.sub_apply] at hplus hminus
  have hgt_sum : ∑ j ∈ Ugt, (y.ofLp j - xhat.ofLp j) = 0 := by
    have hle0 : ∑ j ∈ Ugt, (y.ofLp j - xhat.ofLp j) ≤ 0 := nonpos_of_mul_nonpos_right hplus hε
    have hge0 : 0 ≤ ∑ j ∈ Ugt, (y.ofLp j - xhat.ofLp j) := by
      have hnn : 0 ≤ ε * ∑ j ∈ Ugt, (y.ofLp j - xhat.ofLp j) := by linarith
      exact nonneg_of_mul_nonneg_right hnn hε
    exact le_antisymm hle0 hge0
  have hS_sum : ∑ j ∈ S, (y.ofLp j - xhat.ofLp j) = 0 :=
    preorderProjection_level_block_sum_zero hx hproj c
  have hdisj : Disjoint Ugt S := by
    rw [Finset.disjoint_left]
    intro j hj1 hj2
    have h1 : c < xhat.ofLp j := (Finset.mem_filter.mp hj1).2
    have h2 : xhat.ofLp j = c := (Finset.mem_filter.mp hj2).2
    linarith
  have hunion : Ugt ∪ S = Uge := by
    ext j
    simp only [Finset.mem_union, Finset.mem_filter, Finset.mem_univ, true_and, Ugt, S, Uge]
    constructor
    · rintro (h | h) <;> linarith
    · intro h
      rcases lt_or_eq_of_le h with hlt | heq
      · exact Or.inl hlt
      · exact Or.inr heq.symm
  refine ⟨hgt_sum, ?_⟩
  change ∑ j ∈ Uge, (y.ofLp j - xhat.ofLp j) = 0
  rw [← hunion, Finset.sum_union hdisj, hgt_sum, hS_sum, add_zero]

/-- PAV max-min / min-max characterization over `(U*, L*)` and arbitrary `p`-lower / `p`-upper cuts:
1. Fixing `U* = {j | xhat i ≤ xhat j}` (`isPreorderUpper p U*`), for every `p`-lower set `L`,
   `|U* ∩ L| * xhat i ≤ ∑_{U* ∩ L} y j` (and hence `xhat i ≤ avg(U* ∩ L)` whenever `U* ∩ L` is nonempty).
2. Fixing `L* = {j | xhat j ≤ xhat i}` (`isPreorderLower p L*`), for every `p`-upper set `U`,
   `∑_{U ∩ L*} y j ≤ |U ∩ L*| * xhat i` (and hence `avg(U ∩ L*) ≤ xhat i` whenever `U ∩ L*` is nonempty).
3. At `(U*, L*)`, the saddle interval `U* ∩ L*` equals the tie-block `{j | xhat j = xhat i}` and attains equality `xhat i = avg(U* ∩ L*)`. -/
theorem preorderProjection_maxmin_bounds {n : ℕ} {p : Fin n → ℝ}
    {y xhat : EuclideanSpace ℝ (Fin n)} (hx : xhat ∈ preorderCone p)
    (hproj : ∀ z ∈ preorderCone p, inner ℝ (y - xhat) (z - xhat) ≤ 0) (i : Fin n) :
    let Ustar := Finset.univ.filter (fun j : Fin n => xhat.ofLp i ≤ xhat.ofLp j)
    let Lstar := Finset.univ.filter (fun j : Fin n => xhat.ofLp j ≤ xhat.ofLp i)
    isPreorderUpper p Ustar ∧ isPreorderLower p Lstar ∧ i ∈ Ustar ∧ i ∈ Lstar ∧
    (∀ L : Finset (Fin n), isPreorderLower p L →
      ((Ustar ∩ L).card : ℝ) * xhat.ofLp i ≤ ∑ j ∈ Ustar ∩ L, y.ofLp j) ∧
    (∀ U : Finset (Fin n), isPreorderUpper p U →
      ∑ j ∈ U ∩ Lstar, y.ofLp j ≤ ((U ∩ Lstar).card : ℝ) * xhat.ofLp i) ∧
    (Ustar ∩ Lstar = Finset.univ.filter (fun j : Fin n => xhat.ofLp j = xhat.ofLp i) ∧
      xhat.ofLp i = (∑ j ∈ Ustar ∩ Lstar, y.ofLp j) / ((Ustar ∩ Lstar).card : ℝ)) := by
  let c := xhat.ofLp i
  let Ustar := Finset.univ.filter (fun j : Fin n => c ≤ xhat.ofLp j)
  let Lstar := Finset.univ.filter (fun j : Fin n => xhat.ofLp j ≤ c)
  obtain ⟨ε, hε, hgap⟩ := level_gap_pos xhat c
  have hUstar : isPreorderUpper p Ustar := by
    intro a b ha hab
    have hca : c ≤ xhat.ofLp a := (Finset.mem_filter.mp ha).2
    exact Finset.mem_filter.mpr ⟨Finset.mem_univ b, le_trans hca (hx a b hab)⟩
  have hLstar : isPreorderLower p Lstar := by
    intro a b hb hab
    have hbc : xhat.ofLp b ≤ c := (Finset.mem_filter.mp hb).2
    exact Finset.mem_filter.mpr ⟨Finset.mem_univ a, le_trans (hx a b hab) hbc⟩
  have hiU : i ∈ Ustar := Finset.mem_filter.mpr ⟨Finset.mem_univ i, le_rfl⟩
  have hiL : i ∈ Lstar := Finset.mem_filter.mpr ⟨Finset.mem_univ i, le_rfl⟩
  have hlower : ∀ L : Finset (Fin n), isPreorderLower p L →
      ((Ustar ∩ L).card : ℝ) * c ≤ ∑ j ∈ Ustar ∩ L, y.ofLp j := by
    intro L hL
    let A := Ustar ∩ L
    have hmem : xhat - ε • indicatorVec A ∈ preorderCone p := by
      intro a b hab
      have hxab : xhat.ofLp a ≤ xhat.ofLp b := hx a b hab
      simp only [PiLp.sub_apply, PiLp.smul_apply, smul_eq_mul, indicatorVec]
      split_ifs with ha hb hb
      · linarith
      · linarith
      · have hbU : b ∈ Ustar := (Finset.mem_inter.mp hb).1
        have hbL : b ∈ L := (Finset.mem_inter.mp hb).2
        have haL : a ∈ L := hL a b hbL hab
        have ha_notU : a ∉ Ustar := fun haU => ha (Finset.mem_inter.mpr ⟨haU, haL⟩)
        have ha_lt : xhat.ofLp a < c :=
          lt_of_not_ge fun h => ha_notU (Finset.mem_filter.mpr ⟨Finset.mem_univ a, h⟩)
        have hb_ge : c ≤ xhat.ofLp b := (Finset.mem_filter.mp hbU).2
        have hg := hgap a (ne_of_lt ha_lt)
        rw [abs_of_neg (sub_neg.mpr ha_lt)] at hg
        linarith
      · simpa using hxab
    have hle := hproj (xhat - ε • indicatorVec A) hmem
    rw [sub_sub_cancel_left, inner_neg_right, inner_smul_right, inner_indicatorVec_eq] at hle
    simp only [PiLp.sub_apply] at hle
    have hres : 0 ≤ ∑ j ∈ A, (y.ofLp j - xhat.ofLp j) := by
      have hnn : 0 ≤ ε * ∑ j ∈ A, (y.ofLp j - xhat.ofLp j) := by linarith
      exact nonneg_of_mul_nonneg_right hnn hε
    have hcard_le : (A.card : ℝ) * c ≤ ∑ j ∈ A, xhat.ofLp j := by
      calc (A.card : ℝ) * c
          = ∑ _j ∈ A, c := by simp [nsmul_eq_mul]
        _ ≤ ∑ j ∈ A, xhat.ofLp j :=
            Finset.sum_le_sum fun j hj => (Finset.mem_filter.mp (Finset.mem_inter.mp hj).1).2
    have hsum_le : ∑ j ∈ A, xhat.ofLp j ≤ ∑ j ∈ A, y.ofLp j := by
      rw [Finset.sum_sub_distrib] at hres; linarith
    exact hcard_le.trans hsum_le
  have hupper : ∀ U : Finset (Fin n), isPreorderUpper p U →
      ∑ j ∈ U ∩ Lstar, y.ofLp j ≤ ((U ∩ Lstar).card : ℝ) * c := by
    intro U hU
    let B := U ∩ Lstar
    have hmem : xhat + ε • indicatorVec B ∈ preorderCone p := by
      intro a b hab
      have hxab : xhat.ofLp a ≤ xhat.ofLp b := hx a b hab
      simp only [PiLp.add_apply, PiLp.smul_apply, smul_eq_mul, indicatorVec]
      split_ifs with ha hb hb
      · linarith
      · have haU : a ∈ U := (Finset.mem_inter.mp ha).1
        have haL : a ∈ Lstar := (Finset.mem_inter.mp ha).2
        have hbU : b ∈ U := hU a b haU hab
        have hb_notL : b ∉ Lstar := fun hbL => hb (Finset.mem_inter.mpr ⟨hbU, hbL⟩)
        have hb_gt : c < xhat.ofLp b :=
          lt_of_not_ge fun h => hb_notL (Finset.mem_filter.mpr ⟨Finset.mem_univ b, h⟩)
        have ha_le : xhat.ofLp a ≤ c := (Finset.mem_filter.mp haL).2
        have hg := hgap b (ne_of_gt hb_gt)
        rw [abs_of_pos (sub_pos.mpr hb_gt)] at hg
        linarith
      · linarith
      · simpa using hxab
    have hle := hproj (xhat + ε • indicatorVec B) hmem
    rw [add_sub_cancel_left, inner_smul_right, inner_indicatorVec_eq] at hle
    have hres : ∑ j ∈ B, (y.ofLp j - xhat.ofLp j) ≤ 0 := nonpos_of_mul_nonpos_right hle hε
    have hsum_le : ∑ j ∈ B, y.ofLp j ≤ ∑ j ∈ B, xhat.ofLp j := by
      rw [Finset.sum_sub_distrib] at hres; linarith
    have hle_card : ∑ j ∈ B, xhat.ofLp j ≤ (B.card : ℝ) * c := by
      calc ∑ j ∈ B, xhat.ofLp j
          ≤ ∑ _j ∈ B, c :=
            Finset.sum_le_sum fun j hj => (Finset.mem_filter.mp (Finset.mem_inter.mp hj).2).2
        _ = (B.card : ℝ) * c := by simp [nsmul_eq_mul]
    exact hsum_le.trans hle_card
  have hEqBlock : Ustar ∩ Lstar = Finset.univ.filter (fun j : Fin n => xhat.ofLp j = c) := by
    ext j
    simp only [Finset.mem_inter, Finset.mem_filter, Finset.mem_univ, true_and, Ustar, Lstar]
    constructor
    · rintro ⟨h1, h2⟩; exact le_antisymm h2 h1
    · intro h; exact ⟨h.symm.le, h.le⟩
  have hne : (Finset.univ.filter (fun j : Fin n => xhat.ofLp j = c)).Nonempty :=
    ⟨i, Finset.mem_filter.mpr ⟨Finset.mem_univ i, rfl⟩⟩
  have havg := preorderProjection_level_block_average hx hproj c hne
  refine ⟨hUstar, hLstar, hiU, hiL, hlower, hupper, hEqBlock, ?_⟩
  rw [hEqBlock]
  exact havg

end PreorderCone

end StochologyMathlib.Isotonic
