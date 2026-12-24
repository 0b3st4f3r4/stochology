import Stochology.Accept
import Stochology.RatAlgebra

namespace Stochology

/-! ### 1. ReopenContract (Ch. 58 / Ch. 64 & Accept.lean) -/

/-- Typed state for attested counter-inductive reopening (`CounterInductiveReopen`). -/
structure ReopenContract where
  priorDigest : Nat
  (reopenFlag quarantined futureSealed : Bool)
  escrow : Rat
  (quorumVotes quorumThreshold : Nat)
  (deltaStatusZero frameExpanded : Bool)
  deriving DecidableEq

def ReopenContract.isAttested (c : ReopenContract) : Bool :=
  decide (0 < c.escrow) && decide (0 < c.quorumThreshold) &&
    decide (c.quorumThreshold ≤ c.quorumVotes) && c.deltaStatusZero && c.frameExpanded
def ReopenContract.canRelease (c : ReopenContract) : Bool :=
  !c.quarantined && !c.reopenFlag && c.futureSealed
def ReopenContract.triggerReopen (c : ReopenContract) : ReopenContract :=
  { c with reopenFlag := true, quarantined := true, futureSealed := false }
def ReopenContract.reseal (c : ReopenContract) (newDigest : Nat) : Option ReopenContract :=
  if c.quarantined && c.isAttested then
    some { c with priorDigest := newDigest, reopenFlag := false, quarantined := false, futureSealed := true }
  else none
def ReopenContract.toTx (c : ReopenContract) (tx : Tx) : Tx :=
  { tx with reopen := c.reopenFlag || c.quarantined }

theorem reopen_quarantines_and_blocks_release (c : ReopenContract) :
    let c' := c.triggerReopen
    c'.priorDigest = c.priorDigest ∧ c'.quarantined = true ∧
    c'.futureSealed = false ∧ c'.canRelease = false := by
  simp [ReopenContract.triggerReopen, ReopenContract.canRelease]

theorem reopen_accept_unparsable (c : ReopenContract) (tx : Tx)
    (hSeal : sealCheck tx = none) (hPre : prestageCheck tx = none)
    (hSkel : tx.attested = true ∧ tx.l ≤ tx.u ∧ 0 < tx.c ∧ 0 ≤ tx.r ∧ 0 < tx.band)
    (hBud : tx.elapsed ≤ tx.limit) :
    accept ((c.triggerReopen).toTx tx) = .ok (.unparsable .reopen) := by
  have hre : (c.triggerReopen).toTx tx = { tx with reopen := true } := by
    simp [ReopenContract.toTx, ReopenContract.triggerReopen]
  rw [hre]; unfold accept acceptOrder
  have hs : sealCheck { tx with reopen := true } = none := hSeal
  have hp : prestageCheck { tx with reopen := true } = none := hPre
  rw [hs, hp]; rcases hSkel with ⟨hatt, hlu, hc, hr, hband⟩
  have h1 : evalStage false { tx with reopen := true } 1 = some (.ok (.unparsable .reopen)) := by
    simp [evalStage, hatt, show ¬(tx.l > tx.u) by omega, show ¬(tx.c ≤ 0) by omega,
      show ¬(tx.r < 0) by omega, show ¬(tx.band ≤ 0) by omega, show ¬(tx.elapsed > tx.limit) by omega]
  simp [List.findSome?, h1]

theorem unattested_reopen_cannot_reseal (c : ReopenContract) (newDigest : Nat)
    (hUnatt : c.isAttested = false) : (c.triggerReopen).reseal newDigest = none := by
  have hAtt' : (c.triggerReopen).isAttested = false := hUnatt
  simp [ReopenContract.reseal, hAtt']

theorem attested_reseal_restores_future_seal (c : ReopenContract) (newDigest : Nat)
    (hAtt : c.isAttested = true) :
    ∃ c', (c.triggerReopen).reseal newDigest = some c' ∧ c'.priorDigest = newDigest ∧
      c'.quarantined = false ∧ c'.futureSealed = true ∧ c'.canRelease = true := by
  have hAtt' : (c.triggerReopen).isAttested = true := hAtt
  unfold ReopenContract.reseal
  rw [show (c.triggerReopen).quarantined = true from rfl, hAtt']
  simp [ReopenContract.canRelease]

/-! ### 2. Brake3Sunset (Ch. 38 / Ch. 62 Invariant 3) -/

inductive Brake3Mode | normal | fastPath | haltIII_B deriving DecidableEq

/-- Reflexive Brake 3 with hysteresis deadband, ordinary recovery guard, and non-self-extending sunset (Ch. 38, Ch. 62). -/
structure Brake3Sunset where
  (tauFast tauBureauc deltaHyst ttrOrd elapsed sunsetLimit : Rat)
  (ratifiedByForum active : Bool)
  deriving DecidableEq

def Brake3Sunset.exitThresh (b : Brake3Sunset) : Rat :=
  max b.tauBureauc b.ttrOrd + b.deltaHyst

def Brake3Sunset.eval (b : Brake3Sunset) (tts : Rat) : Brake3Mode :=
  if tts ≤ b.tauFast then .haltIII_B
  else if b.sunsetLimit ≤ b.elapsed && !b.ratifiedByForum then
    if b.exitThresh ≤ tts && b.ttrOrd < tts then .normal else .haltIII_B
  else if b.active then
    if b.exitThresh ≤ tts && b.ttrOrd < tts then .normal else .fastPath
  else if tts < b.tauBureauc then .fastPath
  else if tts ≤ b.ttrOrd then .haltIII_B
  else .normal

theorem brake3_cd1_equality_halts (b : Brake3Sunset) (tts : Rat)
    (h : tts ≤ b.tauFast) : b.eval tts = .haltIII_B := by
  simp [Brake3Sunset.eval, h]

theorem brake3_no_fastpath_outside_window (b : Brake3Sunset) (tts : Rat)
    (hInactive : b.active = false) (hOut : b.tauBureauc ≤ tts) :
    b.eval tts ≠ .fastPath ∧ (tts ≤ b.ttrOrd → b.eval tts = .haltIII_B) := by
  by_cases h1 : tts ≤ b.tauFast <;> by_cases h2 : b.sunsetLimit ≤ b.elapsed && !b.ratifiedByForum <;>
    by_cases h3 : b.exitThresh ≤ tts && b.ttrOrd < tts <;> by_cases h4 : tts ≤ b.ttrOrd <;>
    simp [Brake3Sunset.eval, hInactive, h1, h2, h3, h4] <;> grind

theorem brake3_normal_requires_strict_ttrOrd (b : Brake3Sunset) (tts : Rat)
    (h : b.eval tts = .normal) : b.ttrOrd < tts := by
  unfold Brake3Sunset.eval at h
  split at h
  · cases h
  · split at h
    · split at h <;> simp_all
    · split at h
      · split at h <;> simp_all
      · split at h
        · cases h
        · split at h <;> simp_all <;> grind

theorem brake3_sunset_prevents_lock_in (b : Brake3Sunset) (tts : Rat)
    (hExp : b.sunsetLimit ≤ b.elapsed) (hUnrat : b.ratifiedByForum = false) :
    b.eval tts ≠ .fastPath ∧
      ((tts < b.exitThresh ∨ tts ≤ b.ttrOrd) → b.eval tts = .haltIII_B) := by
  by_cases h1 : tts ≤ b.tauFast <;> by_cases h2 : b.exitThresh ≤ tts <;>
    by_cases h3 : b.ttrOrd < tts <;>
    simp [Brake3Sunset.eval, h1, hExp, hUnrat, h2, h3] <;> grind

theorem brake3_hysteresis_prevents_chatter (b : Brake3Sunset) (tts : Rat)
    (hFast : b.tauFast < tts) (hOrd : max b.tauBureauc b.ttrOrd < tts)
    (hOpen : b.elapsed < b.sunsetLimit) (hDead : tts < b.exitThresh) :
    ({ b with active := true }.eval tts = .fastPath) ∧
    ({ b with active := false }.eval tts = .normal) := by
  have hNotExit : ¬({ b with active := true }.exitThresh ≤ tts) := by
    change ¬(b.exitThresh ≤ tts)
    grind
  simp [Brake3Sunset.eval, hNotExit, show ¬(tts ≤ b.tauFast) by grind,
    show ¬(b.sunsetLimit ≤ b.elapsed) by grind, show ¬(tts < b.tauBureauc) by grind,
    show ¬(tts ≤ b.ttrOrd) by grind]

/-! ### 3. TwoArcherBasin (Ch. 63, Rat exact) -/

/-- Two-Archer Inter-Triadic Externalization parameters in exact `Rat` arithmetic (Ch. 63). -/
structure TwoArcherParams where
  (tauTolB dB omegaB kappa : Rat)
  (hTauPos : 0 < tauTolB) (hdBNonneg : 0 ≤ dB) (hOmegaPos : 0 < omegaB) (hKappaPos : 0 < kappa)

def TwoArcherParams.bACrit (p : TwoArcherParams) : Rat := (p.tauTolB - p.dB) / (p.omegaB * p.kappa)
def TwoArcherParams.thetaBasinStep (p : TwoArcherParams) (bA : Rat) : Rat :=
  clamp01Rat ((p.tauTolB - (p.dB + p.omegaB * (p.kappa * bA))) / p.tauTolB)
def foldMinRat : List Rat → Rat
  | [] => 1 | [x] => x | x :: y :: rest => let m := foldMinRat (y :: rest); if x ≤ m then x else m
def TwoArcherParams.thetaBasinTraj (p : TwoArcherParams) (bs : List Rat) : Rat :=
  foldMinRat (bs.map p.thetaBasinStep)

private theorem foldMinRat_nonneg {xs : List Rat} (h : ∀ x ∈ xs, 0 ≤ x) : 0 ≤ foldMinRat xs := by
  induction xs with
  | nil => decide
  | cons a rest ih => cases rest with
    | nil => exact h a (by simp)
    | cons b bs =>
      have ha : 0 ≤ a := h a (by simp); have hr : 0 ≤ foldMinRat (b :: bs) := ih fun x hx => h x (by simp [hx])
      dsimp [foldMinRat]; split <;> assumption

private theorem foldMinRat_eq_zero_of_mem {xs : List Rat}
    (hNonneg : ∀ x ∈ xs, 0 ≤ x) (hZero : (0 : Rat) ∈ xs) : foldMinRat xs = 0 := by
  induction xs with
  | nil => simp at hZero
  | cons a rest ih => cases rest with
    | nil => simp at hZero; subst hZero; rfl
    | cons b bs =>
      have ha : 0 ≤ a := hNonneg a (by simp)
      have hr : ∀ x ∈ b :: bs, 0 ≤ x := fun x hx => hNonneg x (by simp [hx])
      have hrm : 0 ≤ foldMinRat (b :: bs) := foldMinRat_nonneg hr
      dsimp [foldMinRat]; rcases List.mem_cons.mp hZero with rfl | hmem
      · split <;> grind
      · have ihz := ih hr hmem; rw [ihz]; split <;> grind

private theorem foldMinRat_pos_of_all_pos {xs : List Rat} (hne : xs ≠ [])
    (hPos : ∀ x ∈ xs, 0 < x) : 0 < foldMinRat xs := by
  induction xs with
  | nil => contradiction
  | cons a rest ih => cases rest with
    | nil => exact hPos a (by simp)
    | cons b bs =>
      have ha : 0 < a := hPos a (by simp); have hr : 0 < foldMinRat (b :: bs) := ih (by simp) fun x hx => hPos x (by simp [hx])
      dsimp [foldMinRat]; split <;> assumption

theorem two_archer_step_zero_of_ge_crit (p : TwoArcherParams) {bA : Rat}
    (hGe : p.bACrit ≤ bA ∨ (p.tauTolB ≤ p.dB ∧ 0 ≤ bA)) : p.thetaBasinStep bA = 0 := by
  have hokPos : 0 < p.omegaB * p.kappa := Rat.mul_pos p.hOmegaPos p.hKappaPos
  have hload : p.tauTolB ≤ p.dB + p.omegaB * (p.kappa * bA) := by
    rcases hGe with hCrit | ⟨hSat, hbNonneg⟩
    · unfold TwoArcherParams.bACrit at hCrit
      have hmul : 0 ≤ (p.omegaB * p.kappa) * (bA - (p.tauTolB - p.dB) / (p.omegaB * p.kappa)) :=
        Rat.mul_nonneg (by grind) (by grind)
      have hcan : ((p.tauTolB - p.dB) / (p.omegaB * p.kappa)) * (p.omegaB * p.kappa) = p.tauTolB - p.dB :=
        rat_div_mul_cancel (by grind)
      grind
    · have : 0 ≤ p.omegaB * (p.kappa * bA) :=
        Rat.mul_nonneg (by grind [p.hOmegaPos]) (Rat.mul_nonneg (by grind [p.hKappaPos]) hbNonneg)
      grind
  have hdiv : (p.tauTolB - (p.dB + p.omegaB * (p.kappa * bA))) / p.tauTolB ≤ 0 := by
    rw [Rat.div_def]; have hinv : 0 < p.tauTolB⁻¹ := Rat.inv_pos.mpr p.hTauPos
    have : 0 ≤ (-(p.tauTolB - (p.dB + p.omegaB * (p.kappa * bA)))) * p.tauTolB⁻¹ := Rat.mul_nonneg (by grind) (by grind)
    grind
  simp [TwoArcherParams.thetaBasinStep, clamp01Rat, hdiv]

theorem two_archer_collapse_while_upstream_viable (p : TwoArcherParams) (bs : List Rat)
    {bA : Rat} (hMem : bA ∈ bs) (hGe : p.bACrit ≤ bA ∨ (p.tauTolB ≤ p.dB ∧ 0 ≤ bA))
    (eA vA gA tau δE δV δG : Int) (_hδE : 0 ≤ δE) (_hδV : 0 ≤ δV) (_hδG : 0 ≤ δG)
    (hUp : tau < min3 eA vA gA) :
    p.thetaBasinTraj bs = 0 ∧ tau < min3 (eA + δE) (vA + δV) (gA + δG) := by
  have hz : (0 : Rat) ∈ bs.map p.thetaBasinStep :=
    List.mem_map.mpr ⟨bA, hMem, two_archer_step_zero_of_ge_crit p hGe⟩
  have hnn : ∀ x ∈ bs.map p.thetaBasinStep, 0 ≤ x := fun x hx => by
    rcases List.mem_map.mp hx with ⟨_, _, rfl⟩; exact clamp01Rat_nonneg _
  refine ⟨foldMinRat_eq_zero_of_mem hnn hz, ?_⟩; unfold min3 at hUp ⊢; omega

theorem two_archer_positive_when_below_crit (p : TwoArcherParams) (bs : List Rat)
    (_hHead : p.dB < p.tauTolB) (hne : bs ≠ []) (hAll : ∀ b ∈ bs, b < p.bACrit) :
    0 < p.thetaBasinTraj bs := by
  have hokPos : 0 < p.omegaB * p.kappa := Rat.mul_pos p.hOmegaPos p.hKappaPos
  refine foldMinRat_pos_of_all_pos (by simp [hne]) fun x hx => ?_
  rcases List.mem_map.mp hx with ⟨b, hb, rfl⟩
  have hcrit := hAll b hb; unfold TwoArcherParams.bACrit at hcrit
  have hmul : 0 < (p.omegaB * p.kappa) * ((p.tauTolB - p.dB) / (p.omegaB * p.kappa) - b) := Rat.mul_pos hokPos (by grind)
  have hcan : ((p.tauTolB - p.dB) / (p.omegaB * p.kappa)) * (p.omegaB * p.kappa) = p.tauTolB - p.dB :=
    rat_div_mul_cancel (by grind)
  have hdiv : 0 < (p.tauTolB - (p.dB + p.omegaB * (p.kappa * b))) / p.tauTolB := rat_div_pos (by grind) p.hTauPos
  unfold TwoArcherParams.thetaBasinStep clamp01Rat
  by_cases h1 : (p.tauTolB - (p.dB + p.omegaB * (p.kappa * b))) / p.tauTolB ≤ 0
  · exfalso; grind
  · by_cases h2 : 1 ≤ (p.tauTolB - (p.dB + p.omegaB * (p.kappa * b))) / p.tauTolB
    · simp [h1, h2]; decide
    · simp [h1, h2, hdiv]

/-! ### 4. SocialChoice: List–Pettit Discursive Paradox & Condorcet Witness (`Fin 3`) -/

def maj3 (f : Fin 3 → Bool) : Bool :=
  ((if f 0 then 1 else 0) + (if f 1 then 1 else 0) + (if f 2 then 1 else 0) : Nat) ≥ 2

def indivConclusion (p : Fin 3 → Fin 3 → Bool) (i : Fin 3) : Bool := p i 0 && p i 1 && p i 2
def premiseMajConclusion (p : Fin 3 → Fin 3 → Bool) : Bool :=
  maj3 (fun i => p i 0) && maj3 (fun i => p i 1) && maj3 (fun i => p i 2)
def conclusionMaj (p : Fin 3 → Fin 3 → Bool) : Bool := maj3 (indivConclusion p)
def conjunctiveVeto (p : Fin 3 → Fin 3 → Bool) : Bool :=
  indivConclusion p 0 && indivConclusion p 1 && indivConclusion p 2

def listPettitWitness (i j : Fin 3) : Bool :=
  if i == 0 then (j == 0 || j == 1) else if i == 1 then (j == 0 || j == 2) else (j == 1 || j == 2)

theorem list_pettit_discursive_paradox :
    premiseMajConclusion listPettitWitness = true ∧ conclusionMaj listPettitWitness = false ∧
    conjunctiveVeto listPettitWitness = false ∧ (∀ i : Fin 3, indivConclusion listPettitWitness i = false) := by
  decide

theorem conjunctive_veto_eliminates_paradox (p : Fin 3 → Fin 3 → Bool) (hv : conjunctiveVeto p = true) :
    premiseMajConclusion p = true ∧ conclusionMaj p = true := by
  simp only [conjunctiveVeto, indivConclusion, Bool.and_eq_true] at hv
  rcases hv with ⟨⟨⟨⟨h00, h01⟩, h02⟩, ⟨⟨h10, h11⟩, h12⟩⟩, ⟨⟨h20, h21⟩, h22⟩⟩
  simp [premiseMajConclusion, conclusionMaj, maj3, indivConclusion, h00, h01, h02, h10, h11, h12, h20, h21, h22]

def condorcetCyclePref (v a b : Fin 3) : Bool :=
  if v == 0 then (a == 0 && b != 0) || (a == 1 && b == 2)
  else if v == 1 then (a == 1 && b != 1) || (a == 2 && b == 0)
  else (a == 2 && b != 2) || (a == 0 && b == 1)

def pairwiseBeats (pref : Fin 3 → Fin 3 → Fin 3 → Bool) (a b : Fin 3) : Bool := maj3 (fun v => pref v a b)

theorem condorcet_cycle_witness :
    pairwiseBeats condorcetCyclePref 0 1 = true ∧ pairwiseBeats condorcetCyclePref 1 2 = true ∧
    pairwiseBeats condorcetCyclePref 2 0 = true ∧
    (∀ x : Fin 3, ∃ y : Fin 3, pairwiseBeats condorcetCyclePref y x = true) := by decide

/-! ### 5. Kingman Queue Formulas (Ch. 24 / Ch. 55 / App. A.2 #15) -/

/-- Heavy-traffic VUT sojourn-time approximation
`τ_s * (1 + (ρ / (1 - ρ)) * ((c_a^2 + c_s^2) / 2))`.
This surrogate is strictly monotone in `ρ < 1`, and for `c_a^2 > 0` it omits the exact
`GI/G/1` `1 / ρ^2` factor and can strictly underestimate `𝔼[W_q]` at low utilization.
Use `kingmanGig1WaitBoundRat` / `kingmanGig1SojournBoundRat` for the exact `GI/G/1` bound. -/
def kingmanQueueRat (rho ca2 cs2 tauS : Rat) : Rat :=
  tauS * (1 + (rho / (1 - rho)) * ((ca2 + cs2) / 2))

/-- Exact `GI/G/1` Kingman expected waiting-time upper bound (`App. A.2 #15`,
matching `StochasticKingman.kingman_gig1_bound`):
`((c_a^2 / ρ^2 + c_s^2) / 2) * (ρ / (1 - ρ)) * τ_s`.
Unlike `kingmanQueueRat`, this exact bound is non-monotone in `ρ` when `c_a^2 > 0`. -/
def kingmanGig1WaitBoundRat (rho ca2 cs2 tauS : Rat) : Rat :=
  ((ca2 / (rho * rho) + cs2) / 2) * (rho / (1 - rho)) * tauS

/-- Exact `GI/G/1` Kingman sojourn-time upper bound `τ_s + W_q^{GI/G/1}`. -/
def kingmanGig1SojournBoundRat (rho ca2 cs2 tauS : Rat) : Rat :=
  tauS + kingmanGig1WaitBoundRat rho ca2 cs2 tauS

theorem kingmanQueueRat_strict_mono {r1 r2 ca2 cs2 tauS : Rat}
    (hr : r1 < r2) (hr2 : r2 < 1) (hc : 0 < ca2 + cs2) (ht : 0 < tauS) :
    kingmanQueueRat r1 ca2 cs2 tauS < kingmanQueueRat r2 ca2 cs2 tauS := by
  have hd1 : 0 < 1 - r1 := by grind
  have hd2 : 0 < 1 - r2 := by grind
  have hden : 0 < (1 - r1) * (1 - r2) := Rat.mul_pos hd1 hd2
  have hcan1 : (r1 / (1 - r1)) * (1 - r1) = r1 := rat_div_mul_cancel (by grind)
  have hcan2 : (r2 / (1 - r2)) * (1 - r2) = r2 := rat_div_mul_cancel (by grind)
  have heq : r2 / (1 - r2) - r1 / (1 - r1) = (r2 - r1) * ((1 - r1) * (1 - r2))⁻¹ := by
    have hinv : ((1 - r1) * (1 - r2)) * ((1 - r1) * (1 - r2))⁻¹ = 1 := Rat.mul_inv_cancel _ (by grind)
    grind
  have hpos : 0 < (r2 - r1) * ((1 - r1) * (1 - r2))⁻¹ := Rat.mul_pos (by grind) (Rat.inv_pos.mpr hden)
  have hc2 : 0 < (ca2 + cs2) / 2 := rat_div_pos hc (by decide)
  have hstep : 0 < tauS * ((r2 / (1 - r2) - r1 / (1 - r1)) * ((ca2 + cs2) / 2)) :=
    Rat.mul_pos ht (Rat.mul_pos (by grind) hc2)
  unfold kingmanQueueRat; grind

theorem kingmanQueueRat_ge_tauS {rho ca2 cs2 tauS : Rat}
    (hr0 : 0 ≤ rho) (hr1 : rho < 1) (hc : 0 ≤ ca2 + cs2) (ht : 0 ≤ tauS) :
    tauS ≤ kingmanQueueRat rho ca2 cs2 tauS := by
  have hq : 0 ≤ rho / (1 - rho) := rat_div_nonneg hr0 (by grind)
  have hc2 : 0 ≤ (ca2 + cs2) / 2 := rat_div_nonneg hc (by decide)
  have hprod : 0 ≤ tauS * ((rho / (1 - rho)) * ((ca2 + cs2) / 2)) := Rat.mul_nonneg ht (Rat.mul_nonneg hq hc2)
  unfold kingmanQueueRat; grind

theorem kingmanGig1WaitBoundRat_nonneg {rho ca2 cs2 tauS : Rat}
    (hr0 : 0 < rho) (hr1 : rho < 1) (hca : 0 ≤ ca2) (hcs : 0 ≤ cs2) (ht : 0 ≤ tauS) :
    0 ≤ kingmanGig1WaitBoundRat rho ca2 cs2 tauS := by
  have hr2 : 0 < rho * rho := Rat.mul_pos hr0 hr0
  have h1 : 0 ≤ (ca2 / (rho * rho) + cs2) / 2 :=
    rat_div_nonneg (by have := rat_div_nonneg hca (by grind : 0 ≤ rho * rho); grind) (by decide)
  have h2 : 0 ≤ rho / (1 - rho) := rat_div_nonneg (by grind) (by grind)
  exact Rat.mul_nonneg (Rat.mul_nonneg h1 h2) ht

theorem kingmanGig1SojournBoundRat_ge_tauS {rho ca2 cs2 tauS : Rat}
    (hr0 : 0 < rho) (hr1 : rho < 1) (hca : 0 ≤ ca2) (hcs : 0 ≤ cs2) (ht : 0 ≤ tauS) :
    tauS ≤ kingmanGig1SojournBoundRat rho ca2 cs2 tauS := by
  have hw := kingmanGig1WaitBoundRat_nonneg hr0 hr1 hca hcs ht
  unfold kingmanGig1SojournBoundRat; grind

/-- For `0 < ρ < 1` and nonnegative `c_a^2, c_s^2, τ_s`, the heavy-traffic VUT surrogate
never exceeds the exact `GI/G/1` Kingman sojourn bound (`1 / ρ^2 > 1`). -/
theorem kingmanHeavyTraffic_le_gig1_sojourn {rho ca2 cs2 tauS : Rat}
    (hr0 : 0 < rho) (hr1 : rho < 1) (hca : 0 ≤ ca2) (_hcs : 0 ≤ cs2) (ht : 0 ≤ tauS) :
    kingmanQueueRat rho ca2 cs2 tauS ≤ kingmanGig1SojournBoundRat rho ca2 cs2 tauS := by
  have hr2 : 0 < rho * rho := Rat.mul_pos hr0 hr0
  have hrho_sq_lt : rho * rho < 1 := by
    have hmul : 0 < rho * (1 - rho) := Rat.mul_pos hr0 (by grind)
    grind
  have hcan : (ca2 / (rho * rho)) * (rho * rho) = ca2 := rat_div_mul_cancel (by grind)
  have hca_le : ca2 ≤ ca2 / (rho * rho) := by
    have hdiff : 0 ≤ ca2 * (1 - rho * rho) := Rat.mul_nonneg hca (by grind)
    have hdiv : 0 ≤ (ca2 * (1 - rho * rho)) / (rho * rho) := rat_div_nonneg hdiff (by grind)
    have hEq : ca2 / (rho * rho) - ca2 = (ca2 * (1 - rho * rho)) / (rho * rho) := by
      have hinv := Rat.mul_inv_cancel (rho * rho) (by grind)
      rw [Rat.div_def, Rat.div_def]; grind
    grind
  have hcoeff : (ca2 + cs2) / 2 ≤ (ca2 / (rho * rho) + cs2) / 2 := by
    have hsub : (ca2 / (rho * rho) + cs2) / 2 - (ca2 + cs2) / 2 =
        (ca2 / (rho * rho) - ca2) / 2 := by
      rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
    have hpos : 0 ≤ (ca2 / (rho * rho) - ca2) / 2 := rat_div_nonneg (by grind) (by decide)
    grind
  have hfact : 0 ≤ (rho / (1 - rho)) * tauS :=
    Rat.mul_nonneg (rat_div_nonneg (by grind) (by grind)) ht
  have hmul := Rat.mul_le_mul_of_nonneg_right hcoeff hfact
  unfold kingmanQueueRat kingmanGig1SojournBoundRat kingmanGig1WaitBoundRat
  grind

/-- Exact rational witnesses showing (1) `kingmanQueueRat` heavy-traffic wait strictly
underestimates `kingmanGig1WaitBoundRat` at `ρ = 1/5` (`1/8 < 25/8`) and `ρ = 1/20`
(`2/19 < 800/19`), and (2) `kingmanGig1WaitBoundRat` is non-monotone in `ρ` (`2 < 25/8`
from `ρ = 1/5` to `ρ = 1/2`). -/
theorem kingmanHeavyTraffic_underestimates_gig1_witness :
    kingmanQueueRat (1 / 5) 1 0 1 - 1 = 1 / 8 ∧
    kingmanGig1WaitBoundRat (1 / 5) 1 0 1 = 25 / 8 ∧
    kingmanQueueRat (1 / 20) 4 0 1 - 1 = 2 / 19 ∧
    kingmanGig1WaitBoundRat (1 / 20) 4 0 1 = 800 / 19 ∧
    kingmanGig1WaitBoundRat (1 / 2) 1 0 1 = 2 ∧
    kingmanGig1WaitBoundRat (1 / 2) 1 0 1 < kingmanGig1WaitBoundRat (1 / 5) 1 0 1 := by
  have h2ne : (2 : Rat) ≠ 0 := by decide
  have h4ne : (4 : Rat) ≠ 0 := by decide
  have h5ne : (5 : Rat) ≠ 0 := by decide
  have h8ne : (8 : Rat) ≠ 0 := by decide
  have h19ne : (19 : Rat) ≠ 0 := by decide
  have h20ne : (20 : Rat) ≠ 0 := by decide
  have h2i : (2 : Rat) * (2 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel _ h2ne
  have h4i : (4 : Rat) * (4 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel _ h4ne
  have h5i : (5 : Rat) * (5 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel _ h5ne
  have h8i : (8 : Rat) * (8 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel _ h8ne
  have h19i : (19 : Rat) * (19 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel _ h19ne
  have h20i : (20 : Rat) * (20 : Rat)⁻¹ = 1 := Rat.mul_inv_cancel _ h20ne
  have h1m5 : (1 : Rat) - 1 / 5 = 4 / 5 := by rw [rat_one_sub_div h5ne]; grind
  have h1m20 : (1 : Rat) - 1 / 20 = 19 / 20 := by rw [rat_one_sub_div h20ne]; grind
  have h1m2 : (1 : Rat) - 1 / 2 = 1 / 2 := by rw [rat_one_sub_div h2ne]; grind
  have hq1 : (1 / 5 : Rat) / (4 / 5) = 1 / 4 := by
    have hne : (4 / 5 : Rat) ≠ 0 := Rat.ne_of_gt (rat_div_pos (by decide) (by decide))
    apply rat_eq_of_mul_nz (4 / 5) _ _ hne
    rw [rat_mul_div_cancel _ _ hne]
    simp only [Rat.div_def]; grind
  have hq2 : (1 / 20 : Rat) / (19 / 20) = 1 / 19 := by
    have hne : (19 / 20 : Rat) ≠ 0 := Rat.ne_of_gt (rat_div_pos (by decide) (by decide))
    apply rat_eq_of_mul_nz (19 / 20) _ _ hne
    rw [rat_mul_div_cancel _ _ hne]; simp only [Rat.div_def]; grind
  have hq3 : (1 / 2 : Rat) / (1 / 2) = 1 := by
    have hne : (1 / 2 : Rat) ≠ 0 := Rat.ne_of_gt (rat_div_pos (by decide) (by decide))
    rw [Rat.div_def]; exact Rat.mul_inv_cancel _ hne
  have hinv5 : (1 : Rat) / ((1 / 5) * (1 / 5)) = 25 := by
    have hne : ((1 / 5 : Rat) * (1 / 5)) ≠ 0 :=
      Rat.ne_of_gt (Rat.mul_pos (rat_div_pos (by decide) (by decide)) (rat_div_pos (by decide) (by decide)))
    apply rat_eq_of_mul_nz ((1 / 5) * (1 / 5)) _ _ hne
    rw [rat_mul_div_cancel _ _ hne]; simp only [Rat.div_def]; grind
  have hinv20 : (4 : Rat) / ((1 / 20) * (1 / 20)) = 1600 := by
    have hne : ((1 / 20 : Rat) * (1 / 20)) ≠ 0 :=
      Rat.ne_of_gt (Rat.mul_pos (rat_div_pos (by decide) (by decide)) (rat_div_pos (by decide) (by decide)))
    apply rat_eq_of_mul_nz ((1 / 20) * (1 / 20)) _ _ hne
    rw [rat_mul_div_cancel _ _ hne]; simp only [Rat.div_def]; grind
  have hinv2 : (1 : Rat) / ((1 / 2) * (1 / 2)) = 4 := by
    have hne : ((1 / 2 : Rat) * (1 / 2)) ≠ 0 :=
      Rat.ne_of_gt (Rat.mul_pos (rat_div_pos (by decide) (by decide)) (rat_div_pos (by decide) (by decide)))
    apply rat_eq_of_mul_nz ((1 / 2) * (1 / 2)) _ _ hne
    rw [rat_mul_div_cancel _ _ hne]; simp only [Rat.div_def]; grind
  have hw1 : kingmanQueueRat (1 / 5) 1 0 1 - 1 = 1 / 8 := by
    simp only [kingmanQueueRat, h1m5, hq1]
    apply rat_eq_of_mul_nz 8 _ _ h8ne; simp only [Rat.div_def]; grind
  have hg1 : kingmanGig1WaitBoundRat (1 / 5) 1 0 1 = 25 / 8 := by
    simp only [kingmanGig1WaitBoundRat, h1m5, hq1, hinv5]
    apply rat_eq_of_mul_nz 8 _ _ h8ne; simp only [Rat.div_def]; grind
  have hw2 : kingmanQueueRat (1 / 20) 4 0 1 - 1 = 2 / 19 := by
    simp only [kingmanQueueRat, h1m20, hq2]
    apply rat_eq_of_mul_nz 19 _ _ h19ne; simp only [Rat.div_def]; grind
  have hg2 : kingmanGig1WaitBoundRat (1 / 20) 4 0 1 = 800 / 19 := by
    simp only [kingmanGig1WaitBoundRat, h1m20, hq2, hinv20]
    apply rat_eq_of_mul_nz 19 _ _ h19ne; simp only [Rat.div_def]; grind
  have hg3 : kingmanGig1WaitBoundRat (1 / 2) 1 0 1 = 2 := by
    simp only [kingmanGig1WaitBoundRat, h1m2, hq3, hinv2]
    apply rat_eq_of_mul_nz 2 _ _ h2ne; simp only [Rat.div_def]; grind
  have hlt : (2 : Rat) < 25 / 8 := by
    have hdiff : (25 / 8 : Rat) - 2 = 9 / 8 := by
      apply rat_eq_of_mul_nz 8 _ _ h8ne; simp only [Rat.div_def]; grind
    have hpos : (0 : Rat) < 9 / 8 := rat_div_pos (by decide) (by decide)
    grind
  exact ⟨hw1, hg1, hw2, hg2, hg3, by rw [hg3, hg1]; exact hlt⟩

end Stochology
