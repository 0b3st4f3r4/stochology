module

public import Mathlib.Analysis.Convex.Deriv
public import Mathlib.Analysis.SpecialFunctions.Log.Deriv
public import Mathlib.NumberTheory.ZetaValues

@[expose] public section

namespace StochologyMathlib.Calculus

open Real Topology

section Brake2KKT

/-- Brake 2 ex-post welfare audit objective `W_wel(R) = κ_prec * ln(1 + R / R_ref) - c_urg * (R / R_ref)`
(`Ch. 50 §9.3.2`, `M11`). -/
noncomputable def brake2Welfare (R_ref k_prec c_urg R : ℝ) : ℝ :=
  k_prec * Real.log (1 + R / R_ref) - c_urg * (R / R_ref)

/-- Unique covariant KKT hoarding ceiling `R* = max(R_floor, R_ref * (κ_prec / c_urg - 1))`. -/
noncomputable def brake2Star (R_floor R_ref k_prec c_urg : ℝ) : ℝ :=
  max R_floor (R_ref * (k_prec / c_urg - 1))

/-- Stevens ratio-scale covariance: rescaling `(R, R_ref) ↦ (s * R, s * R_ref)` preserves `W_wel`. -/
theorem brake2Welfare_scale_invariant {s R_ref k_prec c_urg R : ℝ} (hs : s ≠ 0) :
    brake2Welfare (s * R_ref) k_prec c_urg (s * R) = brake2Welfare R_ref k_prec c_urg R := by
  unfold brake2Welfare
  rw [mul_div_mul_left R R_ref hs]

/-- First derivative of `W_wel` on `R > -R_ref`. -/
theorem brake2Welfare_hasDerivAt {R_ref k_prec c_urg R : ℝ}
    (hRef : 0 < R_ref) (hR : -R_ref < R) :
    HasDerivAt (brake2Welfare R_ref k_prec c_urg)
      (k_prec / (R_ref + R) - c_urg / R_ref) R := by
  have hpos : 0 < 1 + R / R_ref := by
    have : -1 < R / R_ref := by rwa [lt_div_iff₀ hRef, neg_one_mul]
    linarith
  have hlin : HasDerivAt (fun r : ℝ => 1 + r / R_ref) (R_ref⁻¹) R := by
    have hdiv : HasDerivAt (fun r : ℝ => r / R_ref) (1 / R_ref) R :=
      (hasDerivAt_id R).div_const R_ref
    convert hdiv.const_add 1 using 1
    simp [one_div]
  have hlog : HasDerivAt (fun r : ℝ => k_prec * Real.log (1 + r / R_ref))
      (k_prec * ((1 + R / R_ref)⁻¹ * R_ref⁻¹)) R := by
    convert ((Real.hasDerivAt_log hpos.ne').scomp R hlin).const_mul k_prec using 1
    · rfl
    · ring
  have hurg : HasDerivAt (fun r : ℝ => c_urg * (r / R_ref)) (c_urg * (1 / R_ref)) R :=
    ((hasDerivAt_id R).div_const R_ref).const_mul c_urg
  unfold brake2Welfare
  convert hlog.sub hurg using 1
  have hne : R_ref + R ≠ 0 := by linarith
  field_simp [hRef.ne', hne]

/-- Second derivative of `W_wel` is strictly negative on `R > -R_ref`. -/
theorem brake2Welfare_deriv2_neg {R_ref k_prec c_urg R : ℝ}
    (hRef : 0 < R_ref) (hk : 0 < k_prec) (hR : -R_ref < R) :
    (deriv^[2] (brake2Welfare R_ref k_prec c_urg)) R < 0 := by
  have hmem : deriv (brake2Welfare R_ref k_prec c_urg) =ᶠ[𝓝 R]
      (fun r => k_prec / (R_ref + r) - c_urg / R_ref) := by
    filter_upwards [Ioi_mem_nhds hR] with r hr
    exact (brake2Welfare_hasDerivAt hRef hr).deriv
  have hadd : HasDerivAt (fun r : ℝ => R_ref + r) 1 R :=
    (hasDerivAt_id R).const_add R_ref
  have hne : R_ref + R ≠ 0 := by linarith
  have hinv : HasDerivAt (fun r : ℝ => (R_ref + r)⁻¹) (-(1 / (R_ref + R) ^ 2)) R := by
    convert (hasDerivAt_inv hne).scomp R hadd using 1
    · rfl
    · simp [div_eq_mul_inv]
  have hd2 : HasDerivAt (fun r : ℝ => k_prec / (R_ref + r) - c_urg / R_ref)
      (-(k_prec / (R_ref + R) ^ 2)) R := by
    have hm : HasDerivAt (fun r : ℝ => k_prec * (R_ref + r)⁻¹)
        (k_prec * -(1 / (R_ref + R) ^ 2)) R := hinv.const_mul k_prec
    convert hm.sub_const (c_urg / R_ref) using 1
    · ext r; simp [div_eq_mul_inv]
    · ring
  have hd_eq : deriv (deriv (brake2Welfare R_ref k_prec c_urg)) R = -(k_prec / (R_ref + R) ^ 2) :=
    (hd2.congr_of_eventuallyEq hmem).deriv
  change deriv (deriv (brake2Welfare R_ref k_prec c_urg)) R < 0
  rw [hd_eq]
  have hsq : 0 < (R_ref + R) ^ 2 := sq_pos_of_ne_zero hne
  linarith [div_pos hk hsq]

/-- **Brake 2 Strict Concavity (`M11`)**: `W_wel` is strictly concave on `[0, ∞)`. -/
theorem brake2Welfare_strictConcaveOn {R_ref k_prec c_urg : ℝ}
    (hRef : 0 < R_ref) (hk : 0 < k_prec) :
    StrictConcaveOn ℝ (Set.Ici 0) (brake2Welfare R_ref k_prec c_urg) := by
  refine strictConcaveOn_of_deriv2_neg' (convex_Ici 0) ?_ fun R hR => ?_
  · intro R hR
    have hgt : -R_ref < R := by linarith [Set.mem_Ici.mp hR]
    exact (brake2Welfare_hasDerivAt hRef hgt).continuousAt.continuousWithinAt
  · exact brake2Welfare_deriv2_neg hRef hk (by linarith [Set.mem_Ici.mp hR])

/-- **Brake 2 KKT Optimality (`M11`)**: Over `R ≥ R_floor ≥ 0`, `R*` satisfies primal feasibility,
dual feasibility `λ_KKT ≥ 0`, KKT stationarity, complementary slackness, and strict global
optimality `W_wel(R) < W_wel(R*)` for all `R ≥ R_floor` with `R ≠ R*`. -/
theorem brake2_kkt_optimality {R_floor R_ref k_prec c_urg : ℝ}
    (hFloor : 0 ≤ R_floor) (hRef : 0 < R_ref) (hk : 0 < k_prec) (hc : 0 < c_urg) :
    let R_star := brake2Star R_floor R_ref k_prec c_urg
    let lam_kkt := max 0 (-(k_prec / (R_ref + R_star) - c_urg / R_ref))
    R_floor ≤ R_star ∧
    0 ≤ lam_kkt ∧
    deriv (brake2Welfare R_ref k_prec c_urg) R_star + lam_kkt = 0 ∧
    lam_kkt * (R_star - R_floor) = 0 ∧
    ∀ R, R_floor ≤ R → R ≠ R_star →
      brake2Welfare R_ref k_prec c_urg R < brake2Welfare R_ref k_prec c_urg R_star := by
  intro R_star lam_kkt
  have hfeas : R_floor ≤ R_star := le_max_left _ _
  have hunc : R_ref * (k_prec / c_urg - 1) ≤ R_star := le_max_right _ _
  have hstar_nonneg : 0 ≤ R_star := le_trans hFloor hfeas
  have hderiv_star : deriv (brake2Welfare R_ref k_prec c_urg) R_star =
      k_prec / (R_ref + R_star) - c_urg / R_ref :=
    (brake2Welfare_hasDerivAt hRef (by linarith)).deriv
  have hderiv_nonpos : k_prec / (R_ref + R_star) - c_urg / R_ref ≤ 0 := by
    have hpos : 0 < R_ref + R_star := by linarith
    rw [sub_nonpos, div_le_div_iff₀ hpos hRef]
    have h1 : k_prec * R_ref / c_urg ≤ R_ref + R_star := by
      calc k_prec * R_ref / c_urg = R_ref + R_ref * (k_prec / c_urg - 1) := by field_simp [hc.ne']; ring
        _ ≤ R_ref + R_star := by linarith
    calc k_prec * R_ref = (k_prec * R_ref / c_urg) * c_urg := by field_simp [hc.ne']
      _ ≤ (R_ref + R_star) * c_urg := mul_le_mul_of_nonneg_right h1 hc.le
      _ = c_urg * (R_ref + R_star) := mul_comm _ _
  have hlam_eq : lam_kkt = -(k_prec / (R_ref + R_star) - c_urg / R_ref) :=
    max_eq_right (neg_nonneg.mpr hderiv_nonpos)
  have hcomp : lam_kkt * (R_star - R_floor) = 0 := by
    rcases le_or_gt (R_ref * (k_prec / c_urg - 1)) R_floor with hle | hlt
    · have hrs : R_star = R_floor := max_eq_left hle
      simp [hrs]
    · have hrs : R_star = R_ref * (k_prec / c_urg - 1) := max_eq_right hlt.le
      have hz : k_prec / (R_ref + R_star) - c_urg / R_ref = 0 := by
        rw [hrs]
        have hpos : 0 < R_ref + R_ref * (k_prec / c_urg - 1) := by linarith
        field_simp [hpos.ne', hRef.ne', hc.ne', hk.ne']; ring
      simp [hlam_eq, hz]
  refine ⟨hfeas, le_max_left _ _, by rw [hderiv_star, hlam_eq]; ring, hcomp, ?_⟩
  intro R hR hne
  have hposR : 0 < R_ref + R := by linarith
  have hposS : 0 < R_ref + R_star := by linarith
  let u : ℝ := (R_ref + R) / (R_ref + R_star)
  have hu_pos : 0 < u := div_pos hposR hposS
  have hu_ne : u ≠ 1 := fun hu1 => hne (by linarith [(div_eq_one_iff_eq hposS.ne').mp hu1])
  have hlog_lt : Real.log u < u - 1 := Real.log_lt_sub_one_of_pos hu_pos hu_ne
  have hlog_eq : Real.log (1 + R / R_ref) - Real.log (1 + R_star / R_ref) = Real.log u := by
    rw [show 1 + R / R_ref = (R_ref + R) / R_ref by field_simp [hRef.ne'],
      show 1 + R_star / R_ref = (R_ref + R_star) / R_ref by field_simp [hRef.ne'],
      ← Real.log_div (div_pos hposR hRef).ne' (div_pos hposS hRef).ne']
    congr 1; dsimp [u]; field_simp [hRef.ne', hposS.ne']
  have hu_sub : u - 1 = (R - R_star) / (R_ref + R_star) := by
    dsimp [u]; field_simp [hposS.ne']; ring
  have hdiff_log : k_prec * (Real.log (1 + R / R_ref) - Real.log (1 + R_star / R_ref)) <
      k_prec / (R_ref + R_star) * (R - R_star) := by
    rw [hlog_eq]
    calc k_prec * Real.log u < k_prec * (u - 1) := mul_lt_mul_of_pos_left hlog_lt hk
      _ = k_prec / (R_ref + R_star) * (R - R_star) := by rw [hu_sub]; ring
  have hdiff_W : brake2Welfare R_ref k_prec c_urg R - brake2Welfare R_ref k_prec c_urg R_star <
      (k_prec / (R_ref + R_star) - c_urg / R_ref) * (R - R_star) := by
    unfold brake2Welfare
    linarith [show c_urg * (R / R_ref) - c_urg * (R_star / R_ref) = c_urg / R_ref * (R - R_star) by ring]
  have hbound : (k_prec / (R_ref + R_star) - c_urg / R_ref) * (R - R_star) ≤ 0 := by
    have h1 : -(lam_kkt * (R - R_star)) = -(lam_kkt * (R - R_floor)) := by linarith [hcomp]
    have h2 : 0 ≤ lam_kkt * (R - R_floor) := mul_nonneg (le_max_left _ _) (by linarith)
    rw [show k_prec / (R_ref + R_star) - c_urg / R_ref = -lam_kkt by linarith [hlam_eq]]
    linarith [h1, h2]
  linarith

end Brake2KKT

section Basel

/-- **Basel Identity (`M12`)**: `∑' k : ℕ, 1 / k^2 = π^2 / 6` (with `1 / 0^2 = 0`). -/
theorem basel_hasSum_nat : HasSum (fun k : ℕ => (1 : ℝ) / (k : ℝ) ^ 2) (π ^ 2 / 6) :=
  hasSum_zeta_two

/-- **Basel Identity (`k ≥ 1`, `M12`)**: `∑_{k=0}^∞ 1 / (k + 1)^2 = π^2 / 6`. -/
theorem basel_hasSum_succ : HasSum (fun k : ℕ => (1 : ℝ) / ((k + 1 : ℕ) : ℝ) ^ 2) (π ^ 2 / 6) := by
  have h := (hasSum_nat_add_iff 1 (f := fun k : ℕ => (1 : ℝ) / (k : ℝ) ^ 2)).mpr
    (by simpa using hasSum_zeta_two)
  simpa [add_comm] using h

/-- **Basel Identity over `ℕ+` (`M12`)**: `∑_{k ∈ ℕ+} 1 / k^2 = π^2 / 6`. -/
theorem basel_hasSum_pnat : HasSum (fun k : ℕ+ => (1 : ℝ) / (k : ℝ) ^ 2) (π ^ 2 / 6) := by
  have heq : (fun k : ℕ => (1 : ℝ) / ((k + 1 : ℕ) : ℝ) ^ 2) =
      (fun k : ℕ => (1 : ℝ) / ((⟨k + 1, Nat.succ_pos k⟩ : ℕ+) : ℝ) ^ 2) := rfl
  have h := basel_hasSum_succ
  rw [heq] at h
  exact (Equiv.pnatEquivNat.symm.hasSum_iff).mp h

theorem basel_tsum_pnat : (∑' k : ℕ+, (1 : ℝ) / (k : ℝ) ^ 2) = π ^ 2 / 6 :=
  basel_hasSum_pnat.tsum_eq

/-- Every finite Gerstgrasser partial sum `∑_{k=1}^N 1/k^2` is strictly bounded above by `π^2 / 6`. -/
theorem basel_partial_sum_lt (N : ℕ) :
    ∑ k ∈ Finset.Icc 1 N, (1 : ℝ) / (k : ℝ) ^ 2 < π ^ 2 / 6 := by
  have hsum : ∑ k ∈ Finset.Icc 1 N, (1 : ℝ) / (k : ℝ) ^ 2 =
      ∑ k ∈ Finset.range (N + 1), (1 : ℝ) / (k : ℝ) ^ 2 := by
    have hsplit : Finset.range (N + 1) = insert 0 (Finset.Icc 1 N) := by
      ext k; simp only [Finset.mem_range, Finset.mem_insert, Finset.mem_Icc]; omega
    rw [hsplit, Finset.sum_insert (by simp)]
    simp
  have hlt : ∑ k ∈ Finset.range (N + 1), (1 : ℝ) / (k : ℝ) ^ 2 <
      ∑ k ∈ Finset.range (N + 2), (1 : ℝ) / (k : ℝ) ^ 2 := by
    nth_rw 2 [Finset.sum_range_succ]
    linarith [show (0 : ℝ) < 1 / ((N + 1 : ℕ) : ℝ) ^ 2 by positivity]
  have hle : ∑ k ∈ Finset.range (N + 2), (1 : ℝ) / (k : ℝ) ^ 2 ≤ π ^ 2 / 6 := by
    rw [← basel_hasSum_nat.tsum_eq]
    exact hasSum_zeta_two.summable.sum_le_tsum (Finset.range (N + 2)) (fun k _ => by positivity)
  rw [hsum]
  exact lt_of_lt_of_le hlt hle

end Basel

end StochologyMathlib.Calculus
