import Stochology.PartsVI_VII
import Stochology.RatAlgebra

namespace Stochology

/-! ### 1. TempoWindow (Ch. 24 Formal Note §§1–3, exact `Rat`) -/

/-- Exact rational parameters for the feasible *kairós* tempo window (Ch. 24 Formal Note §§2–3).
Enforces `tauLoopA ≤ ttrEffA` so effective recovery latency cannot drop below the nominal cycle
interval (`TTR_eff = tau_loop_A + W_q` with nonnegative queueing wait `W_q ≥ 0`). -/
structure TempoWindow where
  (muA tauDwell tauLoopA tauLoopB ttsA ttrEffA : Rat)
  (hmuPos : 0 < muA)
  (hdwellNonneg : 0 ≤ tauDwell)
  (hloopAPos : 0 < tauLoopA)
  (hloopBPos : 0 < tauLoopB)
  (httsPos : 0 < ttsA)
  (httrPos : 0 < ttrEffA)
  (httrGeLoop : tauLoopA ≤ ttrEffA)

/-- Queueing stability: arrival interval strictly exceeds bottleneck service time (`ρ_q < 1`). -/
def TempoWindow.stable (w : TempoWindow) : Prop := 1 / w.muA < w.tauLoopA

/-- Anti-chattering dwell floor: cycle spacing strictly exceeds minimum dwell time. -/
def TempoWindow.antiChatter (w : TempoWindow) : Prop := w.tauDwell < w.tauLoopA

/-- Boydian loop dominance: actor `A` completes its cycle strictly inside rival `B`'s loop. -/
def TempoWindow.insideRivalLoop (w : TempoWindow) : Prop := w.tauLoopA < w.tauLoopB

/-- Vital survival floor: effective recovery clears strictly before survival exhaustion. -/
def TempoWindow.vitalFloorCleared (w : TempoWindow) : Prop := w.ttrEffA < w.ttsA

/-- Combined interior feasible *kairós* window (Ch. 24 Formal Note §3). -/
def TempoWindow.kairosFeasible (w : TempoWindow) : Prop :=
  w.stable ∧ w.antiChatter ∧ w.insideRivalLoop ∧ w.vitalFloorCleared

/-- Worst-case pre-update orientation discrepancy imposed on rival `B` (Ch. 24 Formal Note §1). -/
def orientationDiscrepancyB (psi deltaA tauLoopA tauLoopB : Rat) : Rat :=
  psi * tauLoopB + deltaA * (tauLoopB / tauLoopA)

theorem faster_tempo_raises_rival_discrepancy {psi deltaA tauFast tauSlow tauLoopB : Rat}
    (hDelta : 0 < deltaA) (hB : 0 < tauLoopB) (hFast : 0 < tauFast) (hLt : tauFast < tauSlow) :
    orientationDiscrepancyB psi deltaA tauSlow tauLoopB <
      orientationDiscrepancyB psi deltaA tauFast tauLoopB := by
  have hSlow : 0 < tauSlow := by grind
  have hdiff : tauLoopB / tauFast - tauLoopB / tauSlow =
      (tauLoopB * tauSlow - tauLoopB * tauFast) / (tauFast * tauSlow) :=
    rat_div_sub_div (by grind) (by grind)
  have hnum : 0 < tauLoopB * tauSlow - tauLoopB * tauFast := by
    have hmul : 0 < tauLoopB * (tauSlow - tauFast) := Rat.mul_pos hB (by grind)
    grind
  have hden : 0 < tauFast * tauSlow := Rat.mul_pos hFast hSlow
  have hq : 0 < tauLoopB / tauFast - tauLoopB / tauSlow := by
    rw [hdiff]; exact rat_div_pos hnum hden
  have hstep : 0 < deltaA * (tauLoopB / tauFast - tauLoopB / tauSlow) :=
    Rat.mul_pos hDelta hq
  unfold orientationDiscrepancyB; grind

theorem empty_kairos_window_when_floor_exceeds_rival (w : TempoWindow)
    (hEmpty : w.tauLoopB ≤ max (1 / w.muA) w.tauDwell) :
    ¬ w.kairosFeasible := by
  intro ⟨hStab, hDwell, hIn, _⟩
  unfold TempoWindow.stable at hStab
  unfold TempoWindow.antiChatter at hDwell
  unfold TempoWindow.insideRivalLoop at hIn
  change w.tauLoopB ≤ (if 1 / w.muA ≤ w.tauDwell then w.tauDwell else 1 / w.muA) at hEmpty
  split at hEmpty <;> grind

theorem vital_floor_preempts_tempo_advantage (w : TempoWindow)
    (hBreach : w.ttsA ≤ w.ttrEffA) :
    ¬ w.kairosFeasible := by
  intro ⟨_, _, _, hVit⟩
  unfold TempoWindow.vitalFloorCleared at hVit
  grind

/-- Vital-floor emptiness disjunct (Ch. 24 Formal Note §3): if survival exhaustion arrives at or
before the nominal cycle interval, `httrGeLoop` forces `ttsA ≤ ttrEffA`, emptying the window. -/
theorem empty_kairos_window_when_loop_exceeds_tts (w : TempoWindow)
    (hBreach : w.ttsA ≤ w.tauLoopA) :
    ¬ w.kairosFeasible := by
  intro hK
  have hGe : w.tauLoopA ≤ w.ttrEffA := w.httrGeLoop
  exact vital_floor_preempts_tempo_advantage w (by grind) hK

/-- Adding any nonnegative queue wait `wq ≥ 0` satisfies `tauLoopA ≤ tauLoopA + wq`. -/
theorem ttrEff_ge_loop_of_nonneg_wait {tauLoopA wq : Rat} (hwq : 0 ≤ wq) :
    tauLoopA ≤ tauLoopA + wq := by
  grind

/-- Heavy-traffic Kingman wait coupling (`PartsVI_VII.lean:kingmanQueueRat`): whenever `1 / muA < tauLoopA`
(`ρ_q < 1`) and `0 ≤ ca2 + cs2`, the Kingman queue wait `W_q^{HT} = kingmanQueueRat - 1 / muA` is
nonnegative, so `tauLoopA ≤ tauLoopA + W_q^{HT}`. -/
theorem ttrEff_ge_loop_of_kingman_wait (muA tauLoopA ca2 cs2 : Rat)
    (hmuPos : 0 < muA) (hloopPos : 0 < tauLoopA) (hStab : 1 / muA < tauLoopA)
    (hc : 0 ≤ ca2 + cs2) :
    tauLoopA ≤
      tauLoopA + (kingmanQueueRat (1 / (muA * tauLoopA)) ca2 cs2 (1 / muA) - 1 / muA) := by
  have hdenPos : 0 < muA * tauLoopA := Rat.mul_pos hmuPos hloopPos
  have hrho0 : 0 ≤ 1 / (muA * tauLoopA) := rat_div_nonneg (by decide) (by grind)
  have hprod : 1 < muA * tauLoopA := by
    have hm := Rat.mul_pos hmuPos (by grind : 0 < tauLoopA - 1 / muA)
    have hcan : muA * (1 / muA) = 1 := rat_mul_div_cancel 1 muA (by grind)
    grind
  have hrho1 : 1 / (muA * tauLoopA) < 1 := by
    have hsub := rat_one_sub_div (a := 1) (b := muA * tauLoopA) (by grind)
    have hpos : 0 < (muA * tauLoopA - 1) / (muA * tauLoopA) := rat_div_pos (by grind) hdenPos
    grind
  have hts : 0 ≤ 1 / muA := rat_div_nonneg (by decide) (by grind)
  have hkq := kingmanQueueRat_ge_tauS hrho0 hrho1 hc hts
  grind

/-- Exact `GI/G/1` Kingman wait coupling (`PartsVI_VII.lean:kingmanGig1WaitBoundRat`): whenever
`1 / muA < tauLoopA` (`0 < ρ_q < 1`) and `0 ≤ ca2, 0 ≤ cs2`, the exact `GI/G/1` Kingman waiting-time
upper bound is nonnegative, preserving `tauLoopA ≤ tauLoopA + W_q^{GI/G/1}`. -/
theorem ttrEff_ge_loop_of_kingman_gig1_wait (muA tauLoopA ca2 cs2 : Rat)
    (hmuPos : 0 < muA) (hloopPos : 0 < tauLoopA) (hStab : 1 / muA < tauLoopA)
    (hca : 0 ≤ ca2) (hcs : 0 ≤ cs2) :
    tauLoopA ≤
      tauLoopA + kingmanGig1WaitBoundRat (1 / (muA * tauLoopA)) ca2 cs2 (1 / muA) := by
  have hdenPos : 0 < muA * tauLoopA := Rat.mul_pos hmuPos hloopPos
  have hrho0 : 0 < 1 / (muA * tauLoopA) := rat_div_pos (by decide) hdenPos
  have hprod : 1 < muA * tauLoopA := by
    have hm := Rat.mul_pos hmuPos (by grind : 0 < tauLoopA - 1 / muA)
    have hcan : muA * (1 / muA) = 1 := rat_mul_div_cancel 1 muA (by grind)
    grind
  have hrho1 : 1 / (muA * tauLoopA) < 1 := by
    have hsub := rat_one_sub_div (a := 1) (b := muA * tauLoopA) (by grind)
    have hpos : 0 < (muA * tauLoopA - 1) / (muA * tauLoopA) := rat_div_pos (by grind) hdenPos
    grind
  have hts : 0 ≤ 1 / muA := rat_div_nonneg (by decide) (by grind)
  have hw := kingmanGig1WaitBoundRat_nonneg hrho0 hrho1 hca hcs hts
  grind

/-! ### 2. EnduranceParams & Melian Preemption (Ch. 26 Formal Note §§1, 4, 6, exact `Rat`) -/

/-- Exact rational parameters for the asymmetric endurance ratio (Ch. 26 Formal Note §1).
Scope note: `endurance_ratio_iff` holds algebraically on all strictly positive rationals without
requiring the chapter's domain assumptions `rW < rS` or `thetaS, thetaW ≤ 1`. -/
structure EnduranceParams where
  (rS rW thetaS thetaW cS cW : Rat)
  (hrSPos : 0 < rS)
  (hrWPos : 0 < rW)
  (hthetaSPos : 0 < thetaS)
  (hthetaWPos : 0 < thetaW)
  (hcSPos : 0 < cS)
  (hcWPos : 0 < cW)

/-- Strong actor time-to-exhaustion `T_S = θ_S R_S / c_S`. -/
def EnduranceParams.tS (p : EnduranceParams) : Rat := p.thetaS * p.rS / p.cS

/-- Weak actor time-to-exhaustion `T_W = θ_W R_W / c_W`. -/
def EnduranceParams.tW (p : EnduranceParams) : Rat := p.thetaW * p.rW / p.cW

/-- Finite-horizon survival of the opening Melian shock (Ch. 26 Formal Note §4).
Scope note: omits the explicit shock-timing window hypothesis `t0 < p.tS` from Ch. 26:265, as
absorbing-barrier preemption depends only on the post-shock reserve and time inequalities. -/
def EnduranceParams.survivesMelianShock (p : EnduranceParams)
    (deltaR rFloor tts ttr : Rat) : Prop :=
  rFloor < p.rW - deltaR ∧ ttr < tts

theorem endurance_ratio_iff (p : EnduranceParams) :
    p.tS < p.tW ↔ p.rS / p.rW < (p.cS / p.cW) * (p.thetaW / p.thetaS) := by
  have hcS_ne : p.cS ≠ 0 := by grind [p.hcSPos]
  have hcW_ne : p.cW ≠ 0 := by grind [p.hcWPos]
  have htS_ne : p.thetaS ≠ 0 := by grind [p.hthetaSPos]
  have hrW_ne : p.rW ≠ 0 := by grind [p.hrWPos]
  have hL_diff : p.tW - p.tS =
      (p.thetaW * p.rW * p.cS - p.thetaS * p.rS * p.cW) / (p.cW * p.cS) := by
    unfold EnduranceParams.tW EnduranceParams.tS
    exact rat_div_sub_div hcW_ne hcS_ne
  have hmul_div : (p.cS / p.cW) * (p.thetaW / p.thetaS) =
      (p.cS * p.thetaW) / (p.cW * p.thetaS) := by
    rw [Rat.div_def, Rat.div_def, Rat.div_def]
    have hinv : p.cW⁻¹ * p.thetaS⁻¹ = (p.cW * p.thetaS)⁻¹ := by
      have hne : p.cW * p.thetaS ≠ 0 := by
        intro h; rcases Rat.mul_eq_zero.mp h with h0 | h0 <;> contradiction
      apply rat_eq_of_mul_nz (p.cW * p.thetaS) _ _ hne
      rw [Rat.mul_inv_cancel _ hne]
      have h1 : p.cW * p.cW⁻¹ = 1 := Rat.mul_inv_cancel _ hcW_ne
      have h2 : p.thetaS * p.thetaS⁻¹ = 1 := Rat.mul_inv_cancel _ htS_ne
      calc (p.cW * p.thetaS) * (p.cW⁻¹ * p.thetaS⁻¹)
          = (p.cW * p.cW⁻¹) * (p.thetaS * p.thetaS⁻¹) := by grind
        _ = 1 := by rw [h1, h2]; exact Rat.mul_one 1
    calc p.cS * p.cW⁻¹ * (p.thetaW * p.thetaS⁻¹)
        = (p.cS * p.thetaW) * (p.cW⁻¹ * p.thetaS⁻¹) := by grind
      _ = (p.cS * p.thetaW) * (p.cW * p.thetaS)⁻¹ := by rw [hinv]
  have hR_diff : (p.cS / p.cW) * (p.thetaW / p.thetaS) - p.rS / p.rW =
      (p.cS * p.thetaW * p.rW - p.rS * (p.cW * p.thetaS)) / ((p.cW * p.thetaS) * p.rW) := by
    rw [hmul_div]
    have hcWtS_ne : p.cW * p.thetaS ≠ 0 := by
      intro h; rcases Rat.mul_eq_zero.mp h with h0 | h0 <;> contradiction
    exact rat_div_sub_div hcWtS_ne hrW_ne
  have hnum_eq : p.cS * p.thetaW * p.rW - p.rS * (p.cW * p.thetaS) =
      p.thetaW * p.rW * p.cS - p.thetaS * p.rS * p.cW := by grind
  have hdenL_pos : 0 < p.cW * p.cS := Rat.mul_pos p.hcWPos p.hcSPos
  have hdenR_pos : 0 < (p.cW * p.thetaS) * p.rW :=
    Rat.mul_pos (Rat.mul_pos p.hcWPos p.hthetaSPos) p.hrWPos
  constructor
  · intro h
    have hposL : 0 < (p.thetaW * p.rW * p.cS - p.thetaS * p.rS * p.cW) / (p.cW * p.cS) := by
      rw [← hL_diff]; grind
    have hnum_pos : 0 < p.thetaW * p.rW * p.cS - p.thetaS * p.rS * p.cW := by
      have hm := Rat.mul_pos hposL hdenL_pos
      rwa [rat_div_mul_cancel (by grind)] at hm
    have hposR : 0 < (p.cS / p.cW) * (p.thetaW / p.thetaS) - p.rS / p.rW := by
      rw [hR_diff, hnum_eq]; exact rat_div_pos hnum_pos hdenR_pos
    grind
  · intro h
    have hposR : 0 < (p.cS * p.thetaW * p.rW - p.rS * (p.cW * p.thetaS)) /
        ((p.cW * p.thetaS) * p.rW) := by
      rw [← hR_diff]; grind
    have hnum_pos : 0 < p.thetaW * p.rW * p.cS - p.thetaS * p.rS * p.cW := by
      rw [← hnum_eq]
      have hm := Rat.mul_pos hposR hdenR_pos
      rwa [rat_div_mul_cancel (by grind)] at hm
    have hposL : 0 < p.tW - p.tS := by
      rw [hL_diff]; exact rat_div_pos hnum_pos hdenL_pos
    grind

theorem melian_shock_preempts_endurance (p : EnduranceParams)
    (deltaR rFloor tts ttr : Rat)
    (hShock : p.rW - deltaR ≤ rFloor ∨ tts ≤ ttr) :
    ¬ p.survivesMelianShock deltaR rFloor tts ttr := by
  intro ⟨hRes, hTime⟩
  rcases hShock with hR | hT <;> grind

theorem melian_preemption_despite_endurance_advantage (p : EnduranceParams)
    (deltaR rFloor tts ttr : Rat)
    (hEndure : p.rS / p.rW < (p.cS / p.cW) * (p.thetaW / p.thetaS))
    (hShock : p.rW - deltaR ≤ rFloor ∨ tts ≤ ttr) :
    p.tS < p.tW ∧ ¬ p.survivesMelianShock deltaR rFloor tts ttr :=
  ⟨(endurance_ratio_iff p).mpr hEndure, melian_shock_preempts_endurance p deltaR rFloor tts ttr hShock⟩

/-- Ch. 26 Formal Note §6 co-diagnostic separation: endurance advantage (`T_W > T_S`) and positive
upstream Leontief viability (`tau < min3 eW vW gW`) can coexist with collapsed downstream
reception (`thetaBasinTraj bs = 0`), forbidding compensatory averaging in `D_diag`. Composes
`endurance_ratio_iff` with `two_archer_collapse_while_upstream_viable`. -/
theorem ch26_victory_vs_basin_separation (e : EnduranceParams) (p : TwoArcherParams)
    (bs : List Rat) {bA : Rat}
    (hEndure : e.rS / e.rW < (e.cS / e.cW) * (e.thetaW / e.thetaS))
    (hMem : bA ∈ bs) (hGe : p.bACrit ≤ bA ∨ (p.tauTolB ≤ p.dB ∧ 0 ≤ bA))
    (eW vW gW tau δE δV δG : Int) (hδE : 0 ≤ δE) (hδV : 0 ≤ δV) (hδG : 0 ≤ δG)
    (hUp : tau < min3 eW vW gW) :
    e.tS < e.tW ∧ p.thetaBasinTraj bs = 0 ∧ tau < min3 (eW + δE) (vW + δV) (gW + δG) := by
  have hT : e.tS < e.tW := (endurance_ratio_iff e).mpr hEndure
  have hSep :=
    two_archer_collapse_while_upstream_viable p bs hMem hGe eW vW gW tau δE δV δG hδE hδV hδG hUp
  exact ⟨hT, hSep.1, hSep.2⟩

/-! ### 3. BilateralStep Coupling Tempo & Two-Archer Basin (Chs. 24 & 63) -/

/-- Single bilateral step coupling actor `A`'s tempo window with external basin reception on `B`. -/
structure BilateralStep where
  tempo : TempoWindow
  archer : TwoArcherParams
  bA : Rat
  hbANonneg : 0 ≤ bA

/-- Bilateral admissibility requires both a feasible *kairós* window and positive downstream reception. -/
def BilateralStep.admissible (s : BilateralStep) : Prop :=
  s.tempo.kairosFeasible ∧ 0 < s.archer.thetaBasinStep s.bA

theorem bilateral_tempo_fails_on_basin_breach (s : BilateralStep)
    (hBreach : s.archer.bACrit ≤ s.bA ∨ (s.archer.tauTolB ≤ s.archer.dB ∧ 0 ≤ s.bA)) :
    ¬ s.admissible := by
  intro ⟨_, hBasin⟩
  have hZero : s.archer.thetaBasinStep s.bA = 0 :=
    two_archer_step_zero_of_ge_crit s.archer hBreach
  rw [hZero] at hBasin
  grind

theorem bilateral_tempo_fails_on_vital_breach (s : BilateralStep)
    (hBreach : s.tempo.ttsA ≤ s.tempo.ttrEffA) :
    ¬ s.admissible := by
  intro ⟨hK, _⟩
  exact vital_floor_preempts_tempo_advantage s.tempo hBreach hK

theorem bilateral_admissible_when_kairos_and_below_crit (s : BilateralStep)
    (hK : s.tempo.kairosFeasible) (hHead : s.archer.dB < s.archer.tauTolB)
    (hBelow : s.bA < s.archer.bACrit) :
    s.admissible := by
  refine ⟨hK, ?_⟩
  have hPos : 0 < s.archer.thetaBasinTraj [s.bA] :=
    two_archer_positive_when_below_crit s.archer [s.bA] hHead (by simp) (by simpa)
  exact hPos

/-! ### 4. Third-Perimeter Spillover Blindness Witness (Ch. 63 Formal Note §2) -/

/-- Exact rational witness from Ch. 63 Formal Note §2: symmetric bilateral margins remain
`7/10 > 0` while deflected spillover collapses unmonitored third perimeter `C` to `0`.
Scope note: `thetaC` is computed inline via `clamp01Rat` rather than through a separate
multi-input basin helper. -/
theorem third_perimeter_spillover_blindness_witness :
    let archerA : TwoArcherParams :=
      { tauTolB := 1, dB := 0, omegaB := 1, kappa := 1 / 2
        hTauPos := by decide, hdBNonneg := by decide, hOmegaPos := by decide
        hKappaPos := rat_div_pos (by decide) (by decide) }
    let archerB : TwoArcherParams :=
      { tauTolB := 1, dB := 0, omegaB := 1, kappa := 1 / 2
        hTauPos := by decide, hdBNonneg := by decide, hOmegaPos := by decide
        hKappaPos := rat_div_pos (by decide) (by decide) }
    let thetaA := archerA.thetaBasinStep (3 / 5)
    let thetaB := archerB.thetaBasinStep (3 / 5)
    let thetaC : Rat := clamp01Rat ((1 - (1 / 2 + (1 / 2) * (3 / 5 + 3 / 5))) / 1)
    thetaA = 7 / 10 ∧ thetaB = 7 / 10 ∧ 0 < thetaA ∧ 0 < thetaB ∧ thetaC = 0 := by
  have h2ne : (2 : Rat) ≠ 0 := by decide
  have h5ne : (5 : Rat) ≠ 0 := by decide
  have h10ne : (10 : Rat) ≠ 0 := by decide
  have h2i : (2 : Rat) * (2 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel _ h2ne
  have h5i : (5 : Rat) * (5 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel _ h5ne
  have h10i : (10 : Rat) * (10 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel _ h10ne
  have h10eq : (2 : Rat) * 5 = 10 := by grind
  have h7pos : (0 : Rat) < 7 / 10 := rat_div_pos (by decide) (by decide)
  have hAB_val : (1 - (0 + 1 * ((1 / 2 : Rat) * (3 / 5)))) / 1 = 7 / 10 := by
    rw [Rat.div_def, Rat.div_def, Rat.div_def, Rat.div_def]
    apply rat_eq_of_mul_nz 10 _ _ h10ne
    grind
  have hAB_clamp : clamp01Rat ((1 - (0 + 1 * ((1 / 2 : Rat) * (3 / 5)))) / 1) = 7 / 10 := by
    rw [hAB_val]
    have hnot1 : ¬ ((7 / 10 : Rat) ≤ 0) := by grind
    have hnot2 : ¬ (1 ≤ (7 / 10 : Rat)) := by
      have : (1 - (7 / 10 : Rat)) = 3 / 10 := by
        rw [rat_one_sub_div h10ne]; grind
      have h3pos : (0 : Rat) < 3 / 10 := rat_div_pos (by decide) (by decide)
      grind
    simp [clamp01Rat, hnot1, hnot2]
  have hC_val : (1 - (1 / 2 + (1 / 2 : Rat) * (3 / 5 + 3 / 5))) / 1 = (-1 : Rat) / 10 := by
    rw [Rat.div_def, Rat.div_def, Rat.div_def, Rat.div_def]
    apply rat_eq_of_mul_nz 10 _ _ h10ne
    grind
  have hC_le : ((-1 : Rat) / 10) ≤ 0 := by
    have hpos : (0 : Rat) < 1 / 10 := rat_div_pos (by decide) (by decide)
    rw [Rat.div_def] at hpos ⊢
    grind
  have hC_clamp : clamp01Rat ((1 - (1 / 2 + (1 / 2 : Rat) * (3 / 5 + 3 / 5))) / 1) = 0 := by
    rw [hC_val]
    simp [clamp01Rat, hC_le]
  dsimp only [TwoArcherParams.thetaBasinStep]
  exact ⟨hAB_clamp, hAB_clamp, by rw [hAB_clamp]; exact h7pos, by rw [hAB_clamp]; exact h7pos, hC_clamp⟩

end Stochology
