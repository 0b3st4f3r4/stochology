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
      simp only [List.map_cons, List.length_cons, rSum, natCast_succ_rat]; rcases hx with h0 | h1 <;> grind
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
    simp only [List.map_cons, List.length_cons, rSum, natCast_succ_rat, ih']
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
      simp only [List.map_cons, List.length_cons, rSum, natCast_succ_rat,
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
  have hn : (xs.length : Rat) ≠ 0 := Rat.ne_of_gt (natCast_pos_rat (Nat.pos_of_ne_zero hne))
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


/-! # Appendix A.3 (#18–#20b): Chouldechova, Oracle Disjointness, Bateson, PRI, Solvency -/

-- 3. A.3 #18: Chouldechova Fairness Trilemma
def ppvOf (tpr fpr p : Rat) : Rat := (tpr * p) / (tpr * p + fpr * (1 - p))
def chouldechovaRhs (p ppv fnr : Rat) : Rat := (p / (1 - p)) * ((1 - ppv) / ppv) * (1 - fnr)

theorem chouldechova_identity (p fpr fnr : Rat)
    (hp1 : 1 - p ≠ 0) (htpr : 1 - fnr ≠ 0) (hden : (1 - fnr) * p + fpr * (1 - p) ≠ 0)
    (hp : p ≠ 0) :
    fpr = chouldechovaRhs p (ppvOf (1 - fnr) fpr p) fnr := by
  unfold chouldechovaRhs ppvOf
  have h1 := Rat.mul_inv_cancel ((1 - fnr) * p + fpr * (1 - p)) hden
  have hppv_ne : (1 - fnr) * p / ((1 - fnr) * p + fpr * (1 - p)) ≠ 0 := by
    intro h0; simp only [Rat.div_def] at h0
    have hnum : (1 - fnr) * p = 0 := by grind
    rcases Rat.mul_eq_zero.mp hnum with ha | hb
    · exact htpr ha
    · exact hp hb
  have h2 := Rat.mul_inv_cancel (1 - p) hp1
  have h3 := Rat.mul_inv_cancel ((1 - fnr) * p / ((1 - fnr) * p + fpr * (1 - p))) hppv_ne
  simp only [Rat.div_def] at *; grind

theorem chouldechova_ratio (pA pB fprA fprB fnr ppv : Rat)
    (hpA0 : pA ≠ 0) (hpA1 : 1 - pA ≠ 0) (hpB0 : pB ≠ 0) (hpB1 : 1 - pB ≠ 0)
    (hppv0 : ppv ≠ 0) (hppv1 : 1 - ppv ≠ 0) (htpr : 1 - fnr ≠ 0)
    (hA : fprA = chouldechovaRhs pA ppv fnr) (hB : fprB = chouldechovaRhs pB ppv fnr) :
    fprA / fprB = (pA / (1 - pA)) / (pB / (1 - pB)) := by
  have h1 := Rat.mul_inv_cancel (1 - pA) hpA1
  have h2 := Rat.mul_inv_cancel (1 - pB) hpB1
  have h3 := Rat.mul_inv_cancel ppv hppv0
  have hfB_ne : fprB ≠ 0 := by
    rw [hB]; unfold chouldechovaRhs; intro h0; simp only [Rat.div_def] at h0
    have hnum : pB * (1 - ppv) * (1 - fnr) = 0 := by grind
    rcases Rat.mul_eq_zero.mp hnum with h12 | h4
    · rcases Rat.mul_eq_zero.mp h12 with ha | hb
      · exact hpB0 ha
      · exact hppv1 hb
    · exact htpr h4
  have h4 := Rat.mul_inv_cancel fprB hfB_ne
  have hpBdiv_ne : pB / (1 - pB) ≠ 0 := by
    intro h0; simp only [Rat.div_def] at h0; exact hpB0 (by grind)
  have h5 := Rat.mul_inv_cancel (pB / (1 - pB)) hpBdiv_ne
  rw [hA, hB]; unfold chouldechovaRhs
  simp only [Rat.div_def] at *; grind

theorem chouldechova_trilemma (pA pB fprA fprB fnr ppv : Rat)
    (hpA1 : 1 - pA ≠ 0) (hpB1 : 1 - pB ≠ 0) (hppv0 : ppv ≠ 0) (hppv1 : 1 - ppv ≠ 0)
    (htpr : 1 - fnr ≠ 0) (hp_ne : pA ≠ pB)
    (hA : fprA = chouldechovaRhs pA ppv fnr) (hB : fprB = chouldechovaRhs pB ppv fnr) :
    fprA ≠ fprB := by
  intro heq; rw [hA, hB] at heq; unfold chouldechovaRhs at heq
  have h1 := Rat.mul_inv_cancel (1 - pA) hpA1
  have h2 := Rat.mul_inv_cancel (1 - pB) hpB1
  have h3 := Rat.mul_inv_cancel ppv hppv0
  simp only [Rat.div_def] at heq
  have hprod : (pA - pB) * ((1 - ppv) * (1 - fnr)) = 0 := by grind
  rcases Rat.mul_eq_zero.mp hprod with hl | hr
  · exact hp_ne (by grind)
  · rcases Rat.mul_eq_zero.mp hr with ha | hb
    · exact hppv1 ha
    · exact htpr hb

theorem chouldechova_witness_m10 :
    chouldechovaRhs (1 / 5 : Rat) (3 / 4 : Rat) (1 / 5 : Rat) = (1 / 15 : Rat) ∧
      chouldechovaRhs (1 / 2 : Rat) (3 / 4 : Rat) (1 / 5 : Rat) = (4 / 15 : Rat) ∧
      chouldechovaRhs (1 / 5 : Rat) (3 / 4 : Rat) (1 / 5 : Rat) <
        chouldechovaRhs (1 / 2 : Rat) (3 / 4 : Rat) (1 / 5 : Rat) := by
  unfold chouldechovaRhs; grind

-- 4. A.3 #19a Oracle Disjointness + #20 Bateson / #20a PRI / #20b Solvency
theorem oracle_gauntlet_disjoint {α : Type} (vGauntlet spec harm : α → Prop)
    (hsub : ∀ x, vGauntlet x → spec x) (x : α) :
    ¬ (vGauntlet x ∧ (harm x ∧ ¬ spec x)) := fun ⟨hv, _, hns⟩ => hns (hsub x hv)

theorem oracle_hit_unspec_zero {α : Type} (xs : List (α × Rat)) (vGauntlet spec harm : α → Bool)
    (hsub : ∀ x, vGauntlet x = true → spec x = true) :
    rSum (xs.map fun p => if vGauntlet p.1 && (harm p.1 && !spec p.1) then p.2 else 0) = 0 := by
  induction xs with
  | nil => simp [rSum]
  | cons p ps ih =>
    simp only [List.map_cons, rSum, ih]
    by_cases hv : vGauntlet p.1 = true
    · simp [hv, hsub p.1 hv]; grind
    · simp [hv]; grind

theorem ruin_rate_scaling (m lam0 pRuin pRuin0 W : Rat)
    (hm : 0 < m) (hlam : 0 < lam0) (hW : 0 < W) :
    m * (lam0 * pRuin * W) ≤ lam0 * pRuin0 * W ↔ pRuin ≤ pRuin0 / m := by
  have hm_ne : m ≠ 0 := by grind
  have hinv := Rat.mul_inv_cancel m hm_ne
  have hlw : 0 < lam0 * W := Rat.mul_pos hlam hW
  have hlwm : 0 < m * (lam0 * W) := Rat.mul_pos hm hlw
  have hdiff : lam0 * pRuin0 * W - m * (lam0 * pRuin * W) =
      (m * (lam0 * W)) * (pRuin0 / m - pRuin) := by
    simp only [Rat.div_def]; grind
  constructor <;> intro h
  · have hsub : 0 ≤ lam0 * pRuin0 * W - m * (lam0 * pRuin * W) := by grind
    rw [hdiff] at hsub
    exact rat_le_of_sub_nonneg (rat_nonneg_of_mul_pos hlwm hsub)
  · have hsub : 0 ≤ pRuin0 / m - pRuin := by grind
    exact rat_le_of_sub_nonneg (by rw [hdiff]; exact Rat.mul_nonneg (by grind) hsub)

def dbScore (β_proxy δ_status : Rat) (brake : Bool) : Rat :=
  β_proxy * δ_status * (if brake then 0 else 1)

def deltaScapegoat (b_frontline L_oper : Rat) : Rat :=
  if L_oper ≤ b_frontline then b_frontline - L_oper else 0

theorem dbScore_bounds (β δ : Rat) (brake : Bool) (hβ0 : 0 ≤ β) (hβ1 : β ≤ 1)
    (hδ0 : 0 ≤ δ) (hδ1 : δ ≤ 1) :
    0 ≤ dbScore β δ brake ∧ dbScore β δ brake ≤ 1 ∧ (brake = true → dbScore β δ brake = 0) := by
  unfold dbScore; cases brake <;> simp only [↓reduceIte, Bool.false_eq_true]
  · have hnn : 0 ≤ β * δ := Rat.mul_nonneg hβ0 hδ0
    have hle : 0 ≤ (1 - β) + β * (1 - δ) :=
      Rat.add_nonneg (by grind) (Rat.mul_nonneg hβ0 (by grind))
    refine ⟨by grind, ?_, fun h => by contradiction⟩; grind
  · refine ⟨by grind, by grind, fun _ => by grind⟩

theorem deltaScapegoat_props (b L : Rat) :
    0 ≤ deltaScapegoat b L ∧ (deltaScapegoat b L = 0 ↔ b ≤ L) ∧ (L < b → 0 < deltaScapegoat b L) := by
  unfold deltaScapegoat; by_cases h : L ≤ b <;> simp only [h, ↓reduceIte] <;> grind

def cEpi (w_disp w_true : Rat) : Rat := 1 - w_disp / w_true
def cSpill (d_disp d_true : Rat) : Rat := if 0 < d_true then 1 - d_disp / d_true else 0
def priScore (w_disp w_true d_disp d_true : Rat) : Rat := max (cEpi w_disp w_true) (cSpill d_disp d_true)

theorem priScore_bounds (wd wt dd dt : Rat) (hw0 : 0 ≤ wd) (hwt : wd ≤ wt) (hwtp : 0 < wt)
    (hd0 : 0 ≤ dd) (hdt : dd ≤ dt) :
    0 ≤ priScore wd wt dd dt ∧ priScore wd wt dd dt ≤ 1 := by
  unfold priScore cEpi cSpill
  have hwt_inv := Rat.mul_inv_cancel wt (by grind)
  have he0 : 0 ≤ 1 - wd / wt := by
    have : 1 - wd / wt = (wt - wd) / wt := by simp only [Rat.div_def]; grind
    rw [this]; exact rat_div_nonneg (by grind) (by grind)
  have he1 : 1 - wd / wt ≤ 1 := by have := rat_div_nonneg hw0 (by grind : 0 ≤ wt); grind
  have hs0 : 0 ≤ if 0 < dt then 1 - dd / dt else 0 := by
    split
    · rename_i hdtp; have hdt_inv := Rat.mul_inv_cancel dt (by grind)
      have : 1 - dd / dt = (dt - dd) / dt := by simp only [Rat.div_def]; grind
      rw [this]; exact rat_div_nonneg (by grind) (by grind)
    · exact Rat.le_refl
  have hs1 : (if 0 < dt then 1 - dd / dt else 0) ≤ 1 := by
    split
    · rename_i hdtp; have := rat_div_nonneg hd0 (by grind : 0 ≤ dt); grind
    · grind
  grind

def bSolvency (e_harm γ_consent γ_voice : Rat) : Rat := e_harm * γ_consent * γ_voice

theorem bSolvency_ge_harm (e_harm γc γv : Rat) (he : 0 ≤ e_harm) (hc : 1 ≤ γc) (hv : 1 ≤ γv) :
    e_harm ≤ bSolvency e_harm γc γv := by
  unfold bSolvency
  have h1 : 0 ≤ (γc - 1) * γv + (γv - 1) :=
    Rat.add_nonneg (Rat.mul_nonneg (by grind) (by grind)) (by grind)
  have h2 : 0 ≤ e_harm * (γc * γv - 1) := Rat.mul_nonneg he (by grind)
  grind

theorem tripartite_shares_bounds (v_s v_o v_e : Rat)
    (h0s : 0 ≤ v_s) (h0o : 0 ≤ v_o) (h0e : 0 ≤ v_e) (hsum : v_s + v_o + v_e = 1) :
    v_s ≤ 1 ∧ v_o ≤ 1 ∧ v_e ≤ 1 ∧ v_s + v_o = 1 - v_e := by
  grind


/-! # Appendix A.4, A.7 & Symbolic Checks M07–M08 -/

-- 5. A.4: Sen OLC Invariance, Counterexample, and Restricted Affine Monoid Box-Volume Ratio
def min3r (e v g : Rat) : Rat :=
  if e ≤ v then (if e ≤ g then e else g) else (if v ≤ g then v else g)

theorem min3r_le (e v g : Rat) : min3r e v g ≤ e ∧ min3r e v g ≤ v ∧ min3r e v g ≤ g := by
  unfold min3r; split <;> split <;> grind

theorem le_min3r {x e v g : Rat} (he : x ≤ e) (hv : x ≤ v) (hg : x ≤ g) : x ≤ min3r e v g := by
  unfold min3r; split <;> split <;> grind

theorem min3r_eq_min (e v g : Rat) : min3r e v g = min e (min v g) := by
  unfold min3r
  change _ = if e ≤ (if v ≤ g then v else g) then e else (if v ≤ g then v else g)
  split <;> split <;> grind

theorem leontief_olc_invariance (f : Rat → Rat)
    (hf : ∀ a b : Rat, a ≤ b → f a ≤ f b) (e v g : Rat) :
    f (min3r e v g) = min3r (f e) (f v) (f g) := by
  simp only [min3r_eq_min, rat_min_map_mono f hf]

theorem leontief_strict_argmin_preserved (f : Rat → Rat)
    (hf : ∀ a b : Rat, a < b → f a < f b) (e v g : Rat) :
    (e < v ∧ e < g) ↔ (f e < f v ∧ f e < f g) := by
  constructor
  · intro ⟨hev, heg⟩; exact ⟨hf e v hev, hf e g heg⟩
  · intro ⟨hfev, hfeg⟩
    refine ⟨?_, ?_⟩
    · by_cases hve : v < e
      · have := hf v e hve; grind
      · by_cases heq : e = v <;> grind
    · by_cases hge : g < e
      · have := hf g e hge; grind
      · by_cases heq : e = g <;> grind

def psiAff (α x : Rat) : Rat := α * x + (1 - α)

theorem psiAff_monoid (α₁ α₂ x : Rat) :
    psiAff α₁ (psiAff α₂ x) = psiAff (α₁ * α₂) x ∧ psiAff 1 x = x := by
  unfold psiAff; constructor <;> grind

theorem psiAff_strict_mono (α : Rat) (hα : 0 < α) {a b : Rat} (hab : a < b) :
    psiAff α a < psiAff α b := by
  unfold psiAff
  have h : 0 < α * (b - a) := Rat.mul_pos hα (by grind)
  grind

theorem common_affine_preserves_min3r (α : Rat) (hα : 0 ≤ α) (e v g : Rat) :
    psiAff α (min3r e v g) = min3r (psiAff α e) (psiAff α v) (psiAff α g) :=
  leontief_olc_invariance (psiAff α) (fun a b hab => by
    unfold psiAff; have := Rat.mul_nonneg hα (by grind : (0 : Rat) ≤ b - a); grind) e v g

theorem distinct_slope_cardinal_counterexample :
    let se : Rat := 1 / 2; let sv : Rat := 3 / 4; let sg : Rat := 1
    let αe : Rat := 1 / 4; let αv : Rat := 1; let αg : Rat := 1
    (0 < αe ∧ αe ≤ 1 ∧ 0 < αv ∧ αv ≤ 1 ∧ 0 < αg ∧ αg ≤ 1) ∧
      (se < sv ∧ se < sg) ∧
      (psiAff αv sv < psiAff αe se ∧ psiAff αv sv < psiAff αg sg) := by
  unfold psiAff; grind

def boxVolPsi (αe αv αg τ : Rat) : Rat :=
  (1 - psiAff αe τ) * (1 - psiAff αv τ) * (1 - psiAff αg τ)

theorem boxVolPsi_eq (αe αv αg τ : Rat) :
    boxVolPsi αe αv αg τ = (αe * αv * αg) * (1 - τ) ^ 3 := by
  unfold boxVolPsi psiAff; grind

theorem boxVolPsi_ratio (αe αv αg τ₁ τ₂ : Rat)
    (he : αe ≠ 0) (hv : αv ≠ 0) (hg : αg ≠ 0) (hτ : 1 - τ₂ ≠ 0) :
    boxVolPsi αe αv αg τ₁ / boxVolPsi αe αv αg τ₂ = ((1 - τ₁) / (1 - τ₂)) ^ 3 := by
  rw [boxVolPsi_eq, boxVolPsi_eq]
  have ha : αe * αv * αg ≠ 0 := by
    intro h0; rcases Rat.mul_eq_zero.mp h0 with h12 | h3
    · rcases Rat.mul_eq_zero.mp h12 with h1 | h2 <;> grind
    · exact hg h3
  have ht3 : (1 - τ₂) ^ 3 ≠ 0 := by
    intro h0
    have hmul : (1 - τ₂) * ((1 - τ₂) * (1 - τ₂)) = 0 := by grind
    rcases Rat.mul_eq_zero.mp hmul with h1 | h2
    · exact hτ h1
    · rcases Rat.mul_eq_zero.mp h2 with ha1 | ha1 <;> exact hτ ha1
  have hden : αe * αv * αg * (1 - τ₂) ^ 3 ≠ 0 := by
    intro h0; rcases Rat.mul_eq_zero.mp h0 with h1 | h2 <;> grind
  have hinv1 := Rat.mul_inv_cancel (αe * αv * αg * (1 - τ₂) ^ 3) hden
  have hinv2 := Rat.mul_inv_cancel (1 - τ₂) hτ
  simp only [Rat.div_def]; grind

-- 6. A.7: D_diag^eff Contraction & Zero-Coupling Recovery
def posPart (u : Rat) : Rat := if 0 ≤ u then u else 0

theorem posPart_nonneg (u : Rat) : 0 ≤ posPart u := by
  unfold posPart; split <;> grind

abbrev clamp01 : Rat → Rat := clamp01Rat

def thetaBasinStep (τ_tol d_t ω s_t : Rat) : Rat :=
  clamp01 ((τ_tol - (d_t + ω * s_t)) / τ_tol)

def axisPenalty (Λ₁ Λ₂ dξ₁ dξ₂ dS₁ dS₂ : Rat) : Rat :=
  posPart Λ₁ * posPart dξ₁ + posPart (-Λ₁) * posPart dS₁ +
    posPart Λ₂ * posPart dξ₂ + posPart (-Λ₂) * posPart dS₂

def sEff (S Λ₁ Λ₂ dξ₁ dξ₂ dS₁ dS₂ : Rat) : Rat :=
  posPart (S - axisPenalty Λ₁ Λ₂ dξ₁ dξ₂ dS₁ dS₂)

def thetaEff (Θ lamE lamV lamG dξe dξv dξg dSe dSv dSg : Rat) : Rat :=
  posPart (Θ - (posPart lamE * posPart dξe + posPart (-lamE) * posPart dSe +
    posPart lamV * posPart dξv + posPart (-lamV) * posPart dSv +
    posPart lamG * posPart dξg + posPart (-lamG) * posPart dSg))

theorem axisPenalty_nonneg (Λ₁ Λ₂ dξ₁ dξ₂ dS₁ dS₂ : Rat) :
    0 ≤ axisPenalty Λ₁ Λ₂ dξ₁ dξ₂ dS₁ dS₂ := by
  unfold axisPenalty
  have h1 := Rat.mul_nonneg (posPart_nonneg Λ₁) (posPart_nonneg dξ₁)
  have h2 := Rat.mul_nonneg (posPart_nonneg (-Λ₁)) (posPart_nonneg dS₁)
  have h3 := Rat.mul_nonneg (posPart_nonneg Λ₂) (posPart_nonneg dξ₂)
  have h4 := Rat.mul_nonneg (posPart_nonneg (-Λ₂)) (posPart_nonneg dS₂)
  grind

private theorem posPart_sub_le (x p : Rat) (hx : 0 ≤ x) (hp : 0 ≤ p) :
    0 ≤ posPart (x - p) ∧ posPart (x - p) ≤ x := by
  unfold posPart; split <;> grind

theorem sEff_contraction (S Λ₁ Λ₂ dξ₁ dξ₂ dS₁ dS₂ : Rat) (hS : 0 ≤ S) :
    0 ≤ sEff S Λ₁ Λ₂ dξ₁ dξ₂ dS₁ dS₂ ∧ sEff S Λ₁ Λ₂ dξ₁ dξ₂ dS₁ dS₂ ≤ S :=
  posPart_sub_le S _ hS (axisPenalty_nonneg Λ₁ Λ₂ dξ₁ dξ₂ dS₁ dS₂)

theorem leontiefEff_contraction (Se Sv Sg Se' Sv' Sg' : Rat)
    (he : Se' ≤ Se) (hv : Sv' ≤ Sv) (hg : Sg' ≤ Sg) :
    min3r Se' Sv' Sg' ≤ min3r Se Sv Sg := by
  have h := min3r_le Se' Sv' Sg'
  exact le_min3r (by grind) (by grind) (by grind)

theorem thetaEff_contraction (Θ lamE lamV lamG dξe dξv dξg dSe dSv dSg : Rat) (hΘ : 0 ≤ Θ) :
    0 ≤ thetaEff Θ lamE lamV lamG dξe dξv dξg dSe dSv dSg ∧
      thetaEff Θ lamE lamV lamG dξe dξv dξg dSe dSv dSg ≤ Θ := by
  have hp : 0 ≤ posPart lamE * posPart dξe + posPart (-lamE) * posPart dSe +
      posPart lamV * posPart dξv + posPart (-lamV) * posPart dSv +
      posPart lamG * posPart dξg + posPart (-lamG) * posPart dSg := by
    have h1 := Rat.mul_nonneg (posPart_nonneg lamE) (posPart_nonneg dξe)
    have h2 := Rat.mul_nonneg (posPart_nonneg (-lamE)) (posPart_nonneg dSe)
    have h3 := Rat.mul_nonneg (posPart_nonneg lamV) (posPart_nonneg dξv)
    have h4 := Rat.mul_nonneg (posPart_nonneg (-lamV)) (posPart_nonneg dSv)
    have h5 := Rat.mul_nonneg (posPart_nonneg lamG) (posPart_nonneg dξg)
    have h6 := Rat.mul_nonneg (posPart_nonneg (-lamG)) (posPart_nonneg dSg)
    grind
  exact posPart_sub_le Θ _ hΘ hp

theorem ddiagEff_zero_coupling_recovery (S Θ dξ₁ dξ₂ dS₁ dS₂ dξe dξv dξg dSe dSv dSg : Rat)
    (hS : 0 ≤ S) (hΘ : 0 ≤ Θ) :
    sEff S 0 0 dξ₁ dξ₂ dS₁ dS₂ = S ∧
      thetaEff Θ 0 0 0 dξe dξv dξg dSe dSv dSg = Θ := by
  unfold sEff axisPenalty thetaEff posPart
  have hz : (0 : Rat) ≤ 0 := Rat.le_refl
  have hneg : -(0 : Rat) = 0 := by grind
  simp only [hneg, hz, ↓reduceIte]; grind

-- 7. check_symbolic_math.py M07–M08: Chamfered Cube & Leontief 8/27 < 5/6
def chamferV1 (B : Rat) : Rat := B ^ 3 / 6
def chamferV2 (B : Rat) : Rat := (B ^ 3 - 3 * (B - 1) ^ 3) / 6
def chamferV3 (B : Rat) : Rat := 1 - (3 - B) ^ 3 / 6
def chamferDV1 (B : Rat) : Rat := B ^ 2 / 2
def chamferDV2 (B : Rat) : Rat := (B ^ 2 - 3 * (B - 1) ^ 2) / 2
def chamferDV3 (B : Rat) : Rat := (3 - B) ^ 2 / 2

theorem chamfer_formal_derivatives (B h : Rat) :
    chamferV1 (B + h) - chamferV1 B = chamferDV1 B * h + (B / 2 + h / 6) * h ^ 2 ∧
      chamferV2 (B + h) - chamferV2 B =
        chamferDV2 B * h + ((B - 3 * (B - 1)) / 2 - h / 3) * h ^ 2 ∧
      chamferV3 (B + h) - chamferV3 B = chamferDV3 B * h + ((B - 3) / 2 + h / 6) * h ^ 2 := by
  unfold chamferV1 chamferV2 chamferV3 chamferDV1 chamferDV2 chamferDV3
  simp only [Rat.div_def]; grind

theorem chamfer_knots_and_midpoint :
    chamferV1 1 = (1 / 6 : Rat) ∧ chamferV2 1 = (1 / 6 : Rat) ∧
      chamferDV1 1 = (1 / 2 : Rat) ∧ chamferDV2 1 = (1 / 2 : Rat) ∧
      chamferV2 2 = (5 / 6 : Rat) ∧ chamferV3 2 = (5 / 6 : Rat) ∧
      chamferDV2 2 = (1 / 2 : Rat) ∧ chamferDV3 2 = (1 / 2 : Rat) ∧
      chamferV2 (3 / 2 : Rat) = (1 / 2 : Rat) := by
  unfold chamferV1 chamferV2 chamferV3 chamferDV1 chamferDV2 chamferDV3; grind

theorem m07_leontief_lt_five_sixths :
    (1 - (1 / 3 : Rat)) ^ 3 = (8 / 27 : Rat) ∧ (8 / 27 : Rat) < (5 / 6 : Rat) := by
  grind

def reservedGovBoxVol (τ b_gov k_gov : Rat) : Rat := (1 - τ) ^ 2 * (1 - b_gov / k_gov)

def reservedGovSingleVol (τ b_gov k_gov k_epi k_vit d_cut : Rat) : Rat :=
  reservedGovBoxVol τ b_gov k_gov - d_cut ^ 3 / (6 * k_epi * k_vit * k_gov)

theorem reservedGov_boundary_eq (τ k_gov k_epi k_vit d_cut : Rat) (hk : k_gov ≠ 0) :
    reservedGovSingleVol τ (k_gov * τ) k_gov k_epi k_vit d_cut =
      (1 - τ) ^ 3 - d_cut ^ 3 / (6 * k_epi * k_vit * k_gov) := by
  unfold reservedGovSingleVol reservedGovBoxVol
  have hinv := Rat.mul_inv_cancel k_gov hk
  simp only [Rat.div_def]; grind

end Stochology.AlgebraFilter3
