import Stochology.Basic
import Stochology.RatAlgebra

namespace Stochology.AlgebraFilter3

/-! # Appendix A.3 (#16–#17): CORP-PAV Brier & Perdomo Performative Prediction -/

-- 1. A.3 #16: CORP-PAV Algebraic Brier Score Decomposition
def yBar (xs : List (Rat × Rat × Rat)) : Rat :=
  rSum (xs.map (·.2.2)) / (xs.length : Rat)

def brierP (xs : List (Rat × Rat × Rat)) : Rat :=
  rSum (xs.map fun t => (t.1 - t.2.2) ^ 2) / (xs.length : Rat)

def brierPi (xs : List (Rat × Rat × Rat)) : Rat :=
  rSum (xs.map fun t => (t.2.1 - t.2.2) ^ 2) / (xs.length : Rat)

def relCorp (xs : List (Rat × Rat × Rat)) : Rat := brierP xs - brierPi xs

def resCorp (xs : List (Rat × Rat × Rat)) : Rat :=
  rSum (xs.map fun t => (t.2.1 - yBar xs) ^ 2) / (xs.length : Rat)

def unc0 (xs : List (Rat × Rat × Rat)) : Rat := yBar xs * (1 - yBar xs)

theorem relCorp_expansion (xs : List (Rat × Rat × Rat)) :
    relCorp xs =
      (rSum (xs.map fun t => (t.1 - t.2.1) ^ 2) +
        2 * rSum (xs.map fun t => (t.1 - t.2.1) * (t.2.1 - t.2.2))) / (xs.length : Rat) := by
  unfold relCorp brierP brierPi
  have hsum : rSum (xs.map fun t => (t.1 - t.2.2) ^ 2) - rSum (xs.map fun t => (t.2.1 - t.2.2) ^ 2) =
      rSum (xs.map fun t => (t.1 - t.2.1) ^ 2) +
        2 * rSum (xs.map fun t => (t.1 - t.2.1) * (t.2.1 - t.2.2)) := by
    induction xs with
    | nil => simp [rSum]; grind
    | cons x xs ih => simp only [List.map_cons, rSum]; grind
  simp only [Rat.div_def] at *; grind

theorem relCorp_nonneg (xs : List (Rat × Rat × Rat))
    (hcross : 0 ≤ rSum (xs.map fun t => (t.1 - t.2.1) * (t.2.1 - t.2.2))) :
    0 ≤ relCorp xs := by
  rw [relCorp_expansion]
  refine rat_div_nonneg (Rat.add_nonneg (rSum_nonneg fun _ hm => by
    rcases List.mem_map.mp hm with ⟨_, _, rfl⟩; exact rat_pow2_nonneg _) (by grind)) (by grind)

theorem resCorp_nonneg (xs : List (Rat × Rat × Rat)) : 0 ≤ resCorp xs := by
  unfold resCorp
  refine rat_div_nonneg (rSum_nonneg fun _ hm => by
    rcases List.mem_map.mp hm with ⟨_, _, rfl⟩; exact rat_pow2_nonneg _) (by grind)

theorem unc0_nonneg (xs : List (Rat × Rat × Rat)) (hbin : ∀ t ∈ xs, t.2.2 = 0 ∨ t.2.2 = 1) :
    0 ≤ unc0 xs := by
  have hsum : 0 ≤ rSum (xs.map (·.2.2)) ∧ rSum (xs.map (·.2.2)) ≤ (xs.length : Rat) := by
    induction xs with
    | nil => simp [rSum]
    | cons x xs ih =>
      have hx := hbin x (by simp); have ih' := ih fun t ht => hbin t (by simp [ht])
      have hnat : ((xs.length + 1 : Nat) : Rat) = (xs.length : Rat) + 1 := by grind
      simp only [List.map_cons, List.length_cons, rSum, hnat]; rcases hx with h0 | h1 <;> grind
  unfold unc0 yBar
  have hy0 : 0 ≤ rSum (xs.map (·.2.2)) / (xs.length : Rat) := rat_div_nonneg hsum.1 (by grind)
  have hy1 : rSum (xs.map (·.2.2)) / (xs.length : Rat) ≤ 1 := by
    by_cases hn : (xs.length : Rat) = 0
    · simp [hn]; grind
    · have hinv := Rat.mul_inv_cancel (xs.length : Rat) hn
      have hsub := rat_div_nonneg
        (by grind : 0 ≤ (xs.length : Rat) - rSum (xs.map (·.2.2)))
        (by grind : 0 ≤ (xs.length : Rat))
      simp only [Rat.div_def] at hsub ⊢; grind
  exact Rat.mul_nonneg hy0 (by grind)

private theorem binary_y_var_identity (xs : List (Rat × Rat × Rat)) (μ : Rat)
    (hbin : ∀ t ∈ xs, t.2.2 = 0 ∨ t.2.2 = 1) :
    rSum (xs.map fun t => (t.2.2 - μ) ^ 2) =
      (1 - 2 * μ) * rSum (xs.map (·.2.2)) + (xs.length : Rat) * μ ^ 2 := by
  induction xs with
  | nil => simp [rSum]; grind
  | cons x xs ih =>
    have hx := hbin x (by simp)
    have ih' := ih fun t ht => hbin t (by simp [ht])
    have hnat : ((xs.length + 1 : Nat) : Rat) = (xs.length : Rat) + 1 := by grind
    simp only [List.map_cons, List.length_cons, rSum, hnat, ih']
    rcases hx with h0 | h1 <;> grind

theorem pav_block_orthogonality (blk : List (Rat × Rat × Rat)) (π c : Rat)
    (hconst : ∀ t ∈ blk, t.2.1 = π) (havg : rSum (blk.map (·.2.2)) = (blk.length : Rat) * π) :
    rSum (blk.map fun t => (t.2.2 - t.2.1) * (t.2.1 - c)) = 0 := by
  have hlin : ∀ zs : List (Rat × Rat × Rat), (∀ t ∈ zs, t.2.1 = π) →
      rSum (zs.map fun t => (t.2.2 - t.2.1) * (t.2.1 - c)) =
        (π - c) * (rSum (zs.map (·.2.2)) - (zs.length : Rat) * π) := by
    intro zs hzs; induction zs with
    | nil => simp [rSum]; grind
    | cons z zs ihz =>
      have hz := hzs z (by simp)
      have hnat : ((zs.length + 1 : Nat) : Rat) = (zs.length : Rat) + 1 := by grind
      simp only [List.map_cons, List.length_cons, rSum, hnat,
        ihz fun t ht => hzs t (by simp [ht]), hz]; grind
  rw [hlin blk hconst, havg]; grind

private theorem brier_orth_sum_id (xs : List (Rat × Rat × Rat)) (μ : Rat) :
    rSum (xs.map fun t => (t.2.2 - μ) ^ 2) =
      rSum (xs.map fun t => (t.2.1 - t.2.2) ^ 2) + rSum (xs.map fun t => (t.2.1 - μ) ^ 2) +
        2 * rSum (xs.map fun t => (t.2.2 - t.2.1) * (t.2.1 - μ)) := by
  induction xs with
  | nil => simp [rSum]; grind
  | cons x xs ih => simp only [List.map_cons, rSum, ih]; grind

theorem brier_corp_decomposition (xs : List (Rat × Rat × Rat)) (hne : xs.length ≠ 0)
    (hbin : ∀ t ∈ xs, t.2.2 = 0 ∨ t.2.2 = 1)
    (horth : rSum (xs.map fun t => (t.2.2 - t.2.1) * (t.2.1 - yBar xs)) = 0) :
    brierP xs = relCorp xs - resCorp xs + unc0 xs := by
  have hn : (xs.length : Rat) ≠ 0 := by
    cases h : xs with
    | nil => exact absurd (congrArg List.length h) hne
    | cons _ ys =>
      have hpos : (0 : Rat) ≤ (ys.length : Rat) := by
        clear hne hbin horth h; induction ys with
        | nil => exact Rat.le_refl
        | cons _ ts ih =>
          have h1 : ((ts.length + 1 : Nat) : Rat) = (ts.length : Rat) + 1 := by grind
          simp only [List.length_cons, h1]; grind
      have hnat : ((ys.length + 1 : Nat) : Rat) = (ys.length : Rat) + 1 := by grind
      simp only [List.length_cons, hnat]; grind
  have hinv := Rat.mul_inv_cancel (xs.length : Rat) hn
  have hyvar : rSum (xs.map fun t => (t.2.2 - yBar xs) ^ 2) / (xs.length : Rat) = unc0 xs := by
    rw [binary_y_var_identity xs (yBar xs) hbin]
    unfold unc0 yBar; simp only [Rat.div_def]; grind
  have hpi : brierPi xs + resCorp xs = unc0 xs := by
    rw [← hyvar]; unfold brierPi resCorp
    rw [brier_orth_sum_id xs (yBar xs), horth]
    simp only [Rat.div_def]; grind
  unfold relCorp; grind

-- 2. A.3 #17: Perdomo et al. Performative Prediction
def decRisk (μ₀ ε lam σ θ θ' : Rat) : Rat :=
  (1 / 2 : Rat) * (σ ^ 2 + (μ₀ + ε * θ - θ') ^ 2 + lam * θ' ^ 2)

def perfRisk (μ₀ ε lam σ θ : Rat) : Rat := decRisk μ₀ ε lam σ θ θ
def thetaPS (μ₀ ε lam : Rat) : Rat := μ₀ / (1 + lam - ε)
def thetaPO (μ₀ ε lam : Rat) : Rat := (1 - ε) * μ₀ / ((1 - ε) ^ 2 + lam)
def rrmMap (μ₀ ε lam θ : Rat) : Rat := (μ₀ + ε * θ) / (1 + lam)
def ratAbs (x : Rat) : Rat := if 0 ≤ x then x else -x
def kappaRRM (ε lam : Rat) : Rat := ratAbs ε / (1 + lam)

theorem rrm_fixed_point (μ₀ ε lam : Rat) (hden : 1 + lam - ε ≠ 0) (hlam : 1 + lam ≠ 0) :
    rrmMap μ₀ ε lam (thetaPS μ₀ ε lam) = thetaPS μ₀ ε lam := by
  unfold rrmMap thetaPS; simp only [Rat.div_def]
  have h1 := Rat.mul_inv_cancel (1 + lam - ε) hden
  have h2 := Rat.mul_inv_cancel (1 + lam) hlam
  grind

theorem rrm_contraction_sq (μ₀ ε lam θ₁ θ₂ : Rat) (hlam : 1 + lam ≠ 0) :
    (rrmMap μ₀ ε lam θ₁ - rrmMap μ₀ ε lam θ₂) ^ 2 =
      (ε / (1 + lam)) ^ 2 * (θ₁ - θ₂) ^ 2 := by
  unfold rrmMap; simp only [Rat.div_def]
  have h := Rat.mul_inv_cancel (1 + lam) hlam; grind

theorem kappaRRM_lt_one_iff (ε lam : Rat) (hlam : 0 < 1 + lam) :
    kappaRRM ε lam < 1 ↔ ratAbs ε < 1 + lam := by
  unfold kappaRRM ratAbs
  have hinv_pos : 0 < (1 + lam)⁻¹ := Rat.inv_pos.mpr hlam
  have hmul := Rat.mul_inv_cancel (1 + lam) (by grind)
  simp only [Rat.div_def]
  by_cases he : 0 ≤ ε
  · simp only [he, ↓reduceIte]
    constructor <;> intro h
    · have := Rat.mul_lt_mul_of_pos_right h hlam; grind
    · have := Rat.mul_lt_mul_of_pos_right h hinv_pos; grind
  · simp only [he, ↓reduceIte]
    constructor <;> intro h
    · have := Rat.mul_lt_mul_of_pos_right h hlam; grind
    · have := Rat.mul_lt_mul_of_pos_right h hinv_pos; grind

theorem perfRisk_quad_gap (μ₀ ε lam σ θ : Rat) (hden : (1 - ε) ^ 2 + lam ≠ 0) :
    perfRisk μ₀ ε lam σ θ - perfRisk μ₀ ε lam σ (thetaPO μ₀ ε lam) =
      (1 / 2 : Rat) * ((1 - ε) ^ 2 + lam) * (θ - thetaPO μ₀ ε lam) ^ 2 := by
  unfold perfRisk decRisk thetaPO; simp only [Rat.div_def]
  have h := Rat.mul_inv_cancel ((1 - ε) ^ 2 + lam) hden; grind

theorem thetaPS_sub_thetaPO (μ₀ ε lam : Rat)
    (hd1 : 1 + lam - ε ≠ 0) (hd2 : (1 - ε) ^ 2 + lam ≠ 0) :
    thetaPS μ₀ ε lam - thetaPO μ₀ ε lam =
      (ε * lam * μ₀) / ((1 + lam - ε) * ((1 - ε) ^ 2 + lam)) := by
  unfold thetaPS thetaPO; simp only [Rat.div_def]
  have h1 := Rat.mul_inv_cancel (1 + lam - ε) hd1
  have h2 := Rat.mul_inv_cancel ((1 - ε) ^ 2 + lam) hd2
  have h3 := Rat.mul_inv_cancel ((1 + lam - ε) * ((1 - ε) ^ 2 + lam))
    (fun h0 => by rcases Rat.mul_eq_zero.mp h0 with ha | hb <;> grind)
  grind

theorem perdomo_strict_gap (μ₀ ε lam σ : Rat) (hε : ε ≠ 0) (hlam : 0 < lam) (hμ : μ₀ ≠ 0)
    (hd1 : 1 + lam - ε ≠ 0) :
    thetaPS μ₀ ε lam ≠ thetaPO μ₀ ε lam ∧
      perfRisk μ₀ ε lam σ (thetaPO μ₀ ε lam) < perfRisk μ₀ ε lam σ (thetaPS μ₀ ε lam) := by
  have hd2 : 0 < (1 - ε) ^ 2 + lam := by have := rat_pow2_nonneg (1 - ε); grind
  have hdiff := thetaPS_sub_thetaPO μ₀ ε lam hd1 (by grind)
  have hden_ne : (1 + lam - ε) * ((1 - ε) ^ 2 + lam) ≠ 0 := by
    intro h0; rcases Rat.mul_eq_zero.mp h0 with ha | hb <;> grind
  have h12 := Rat.mul_inv_cancel ((1 + lam - ε) * ((1 - ε) ^ 2 + lam)) hden_ne
  have hne : thetaPS μ₀ ε lam - thetaPO μ₀ ε lam ≠ 0 := by
    rw [hdiff]; intro hz; simp only [Rat.div_def] at hz
    have hmul : ε * lam * μ₀ = 0 := by grind
    rcases Rat.mul_eq_zero.mp hmul with h1 | h3
    · rcases Rat.mul_eq_zero.mp h1 with h1a | h1b <;> grind
    · exact hμ h3
  have hsq : 0 < (thetaPS μ₀ ε lam - thetaPO μ₀ ε lam) ^ 2 := by
    have hle := rat_pow2_nonneg (thetaPS μ₀ ε lam - thetaPO μ₀ ε lam)
    have hnz : (thetaPS μ₀ ε lam - thetaPO μ₀ ε lam) * (thetaPS μ₀ ε lam - thetaPO μ₀ ε lam) ≠ 0 := by
      intro hz; rcases Rat.mul_eq_zero.mp hz with h | h <;> exact hne h
    have hpow : (thetaPS μ₀ ε lam - thetaPO μ₀ ε lam) ^ 2 =
        (thetaPS μ₀ ε lam - thetaPO μ₀ ε lam) * (thetaPS μ₀ ε lam - thetaPO μ₀ ε lam) := by grind
    grind
  have hgap := perfRisk_quad_gap μ₀ ε lam σ (thetaPS μ₀ ε lam) (by grind)
  have hpos : 0 < perfRisk μ₀ ε lam σ (thetaPS μ₀ ε lam) - perfRisk μ₀ ε lam σ (thetaPO μ₀ ε lam) := by
    rw [hgap]; exact Rat.mul_pos (Rat.mul_pos (by grind) hd2) hsq
  exact ⟨by grind, by grind⟩

end Stochology.AlgebraFilter3
