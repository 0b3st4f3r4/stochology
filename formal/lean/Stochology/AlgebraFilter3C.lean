import Stochology.Basic
import Stochology.RatAlgebra

namespace Stochology.AlgebraFilter3

/-! # Appendix A.4, A.7 & Symbolic Checks M07–M08 -/

-- 5. A.4: Sen OLC Invariance, Counterexample, and Restricted Affine Monoid Box-Volume Ratio
def min3r (e v g : Rat) : Rat :=
  if e ≤ v then (if e ≤ g then e else g) else (if v ≤ g then v else g)

theorem min3r_le (e v g : Rat) : min3r e v g ≤ e ∧ min3r e v g ≤ v ∧ min3r e v g ≤ g := by
  unfold min3r; split <;> split <;> grind

theorem le_min3r {x e v g : Rat} (he : x ≤ e) (hv : x ≤ v) (hg : x ≤ g) : x ≤ min3r e v g := by
  unfold min3r; split <;> split <;> grind

theorem leontief_olc_invariance (f : Rat → Rat)
    (hf : ∀ a b : Rat, a ≤ b → f a ≤ f b) (e v g : Rat) :
    f (min3r e v g) = min3r (f e) (f v) (f g) := by
  unfold min3r
  by_cases hev : e ≤ v <;> by_cases heg : e ≤ g <;> by_cases hvg : v ≤ g
  · have := hf e v hev; have := hf e g heg; simp only [hev, heg, ↓reduceIte]; repeat' split <;> grind
  · have := hf e v hev; have := hf e g heg; simp only [hev, heg, ↓reduceIte]; repeat' split <;> grind
  · have := hf e v hev; have := hf g e (by grind); have := hf g v (by grind)
    simp only [hev, heg, ↓reduceIte]; repeat' split <;> grind
  · have := hf e v hev; have := hf g e (by grind); have := hf g v (by grind)
    simp only [hev, heg, ↓reduceIte]; repeat' split <;> grind
  · have := hf v e (by grind); have := hf v g hvg; simp only [hev, hvg, ↓reduceIte]; repeat' split <;> grind
  · have := hf v e (by grind); have := hf g v (by grind); have := hf g e (by grind)
    simp only [hev, hvg, ↓reduceIte]; repeat' split <;> grind
  · have := hf v e (by grind); have := hf v g hvg; simp only [hev, hvg, ↓reduceIte]; repeat' split <;> grind
  · have := hf v e (by grind); have := hf g v (by grind); have := hf g e (by grind)
    simp only [hev, hvg, ↓reduceIte]; repeat' split <;> grind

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

def clamp01 (x : Rat) : Rat := if x ≤ 0 then 0 else if 1 ≤ x then 1 else x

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
