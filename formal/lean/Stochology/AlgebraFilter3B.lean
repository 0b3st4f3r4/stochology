import Stochology.Basic
import Stochology.RatAlgebra

namespace Stochology.AlgebraFilter3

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

end Stochology.AlgebraFilter3
