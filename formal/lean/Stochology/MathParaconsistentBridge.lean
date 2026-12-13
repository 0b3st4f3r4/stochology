import Stochology.MathParaconsistentCore
import Stochology.MathParaconsistentLpa
import Stochology.MathEpistemicTypes
import Stochology.StepTypes
import Stochology.Step
import Stochology.Accept
import Stochology.PartsVI_VII

namespace Stochology

/-! ## 1. LPA2v → FDE / Filter1Claim Projection (`paraconsistent.rs`) -/

namespace AnnotatedEvidence

/-- Projects `LPA2v` coordinates onto `(FdeState, LocalConsistency)` under thresholds in `[0, scale]`. -/
def projectFde (e : AnnotatedEvidence) (certaintyThreshold contradictionThreshold : Int) :
    Except MathError (FdeState × LocalConsistency) :=
  if certaintyThreshold < 0 || certaintyThreshold > scale ||
     contradictionThreshold < 0 || contradictionThreshold > scale then
    .error (.invalidDomain "LPA2v projection thresholds must lie in [0, UNIT]")
  else if e.contradictionDegree > contradictionThreshold then
    .ok (.both, .contested)
  else if e.certaintyDegree ≥ certaintyThreshold && e.certaintyDegree > 0 then
    .ok (.true, .consistent)
  else if e.certaintyDegree ≤ -certaintyThreshold && e.certaintyDegree < 0 then
    .ok (.false, .consistent)
  else
    .ok (.neither, .contested)

/-- Projects `LPA2v` coordinates into a pre-decisional `Filter1Claim`. -/
def toFilter1Claim (e : AnnotatedEvidence) (knownValue certaintyThreshold contradictionThreshold : Int) :
    Except MathError Filter1Claim :=
  match e.projectFde certaintyThreshold contradictionThreshold with
  | .error err => .error err
  | .ok (fde, consistency) =>
    let val := match fde with
      | .true | .false => CoddValue.known knownValue
      | .both | .neither => CoddValue.applicableUnknown
    .ok { value := val, fde := fde, consistency := consistency }

theorem projectFde_invalid_domain (e : AnnotatedEvidence)
    (certaintyThreshold contradictionThreshold : Int)
    (hInv : certaintyThreshold < 0 ∨ certaintyThreshold > scale ∨
            contradictionThreshold < 0 ∨ contradictionThreshold > scale) :
    e.projectFde certaintyThreshold contradictionThreshold =
      .error (.invalidDomain "LPA2v projection thresholds must lie in [0, UNIT]") := by
  unfold projectFde
  have hcond :
      (certaintyThreshold < 0 || certaintyThreshold > scale ||
       contradictionThreshold < 0 || contradictionThreshold > scale) = true := by
    rcases hInv with h | h | h | h <;> simp [h]
  simp [hcond]

private theorem threshold_cond_false {cThresh ctThresh : Int}
    (hDom : 0 ≤ cThresh ∧ cThresh ≤ scale ∧ 0 ≤ ctThresh ∧ ctThresh ≤ scale) :
    (cThresh < 0 || cThresh > scale || ctThresh < 0 || ctThresh > scale) = false := by
  rcases hDom with ⟨h1, h2, h3, h4⟩
  simp [show ¬(cThresh < 0) by omega, show ¬(cThresh > scale) by omega,
        show ¬(ctThresh < 0) by omega, show ¬(ctThresh > scale) by omega]

/-- Overdetermination (`G_ct > contradictionThreshold`) always projects to `(both, contested)` and blocks sealing. -/
theorem overdetermined_projects_both_cannot_seal
    (e : AnnotatedEvidence) (knownValue certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hOver : e.contradictionDegree > contradictionThreshold) :
    e.projectFde certaintyThreshold contradictionThreshold = .ok (.both, .contested) ∧
    e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .both, .contested⟩ ∧
    ∀ c, e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold = .ok c →
      c.canSeal = false := by
  have hcond := threshold_cond_false hDom
  have hp : e.projectFde certaintyThreshold contradictionThreshold = .ok (.both, .contested) := by
    unfold projectFde
    simp [hcond, hOver]
  have hc : e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .both, .contested⟩ := by
    simp [toFilter1Claim, hp]
  refine ⟨hp, hc, ?_⟩
  intro c hEq
  rw [hc] at hEq
  cases hEq
  decide

/-- When contradiction is bounded and net certainty fails threshold (gap / zero certainty), projection yields `(neither, contested)` and blocks sealing. -/
theorem underdetermined_projects_neither_cannot_seal
    (e : AnnotatedEvidence) (knownValue certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hNotOver : e.contradictionDegree ≤ contradictionThreshold)
    (hGap : ¬(certaintyThreshold ≤ e.certaintyDegree ∧ 0 < e.certaintyDegree) ∧
            ¬(e.certaintyDegree ≤ -certaintyThreshold ∧ e.certaintyDegree < 0)) :
    e.projectFde certaintyThreshold contradictionThreshold = .ok (.neither, .contested) ∧
    e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .neither, .contested⟩ ∧
    ∀ c, e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold = .ok c →
      c.canSeal = false := by
  have hcond := threshold_cond_false hDom
  have hnotOver' : ¬(e.contradictionDegree > contradictionThreshold) := by omega
  have hPos : (decide (e.certaintyDegree ≥ certaintyThreshold) && decide (e.certaintyDegree > 0)) = false := by
    rw [Bool.and_eq_false_iff]
    by_cases h1 : certaintyThreshold ≤ e.certaintyDegree
    · right; apply decide_eq_false; intro h2; exact hGap.1 ⟨h1, h2⟩
    · left; apply decide_eq_false; omega
  have hNeg : (decide (e.certaintyDegree ≤ -certaintyThreshold) && decide (e.certaintyDegree < 0)) = false := by
    rw [Bool.and_eq_false_iff]
    by_cases h1 : e.certaintyDegree ≤ -certaintyThreshold
    · right; apply decide_eq_false; intro h2; exact hGap.2 ⟨h1, h2⟩
    · left; apply decide_eq_false; omega
  have hp : e.projectFde certaintyThreshold contradictionThreshold = .ok (.neither, .contested) := by
    unfold projectFde
    simp only [hcond, Bool.false_eq_true, ↓reduceIte, hnotOver']
    rw [hPos]
    simp only [Bool.false_eq_true, ↓reduceIte]
    rw [hNeg]
    simp
  have hc : e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold =
      .ok ⟨.applicableUnknown, .neither, .contested⟩ := by
    simp [toFilter1Claim, hp]
  refine ⟨hp, hc, ?_⟩
  intro c hEq
  rw [hc] at hEq
  cases hEq
  decide

/-- Strong underdetermination (`mu + lambda < certaintyThreshold`) implies an unsealable `(neither, contested)` gap. -/
theorem total_evidence_below_threshold_projects_neither
    (e : AnnotatedEvidence) (knownValue certaintyThreshold contradictionThreshold : Int)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hLow : e.mu + e.lambda < certaintyThreshold) :
    e.isUnderdetermined = true ∧
    e.projectFde certaintyThreshold contradictionThreshold = .ok (.neither, .contested) ∧
    ∀ c, e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold = .ok c →
      c.canSeal = false := by
  have hmu := e.mu_nonneg
  have hlam := e.lambda_nonneg
  have hUnder : e.isUnderdetermined = true := by
    rw [isUnderdetermined_iff]
    omega
  have hNotOver : e.contradictionDegree ≤ contradictionThreshold := by
    unfold contradictionDegree
    omega
  have hGap : ¬(certaintyThreshold ≤ e.certaintyDegree ∧ 0 < e.certaintyDegree) ∧
              ¬(e.certaintyDegree ≤ -certaintyThreshold ∧ e.certaintyDegree < 0) := by
    unfold certaintyDegree
    omega
  have hRes := underdetermined_projects_neither_cannot_seal
    e knownValue certaintyThreshold contradictionThreshold hDom hNotOver hGap
  exact ⟨hUnder, hRes.1, hRes.2.2⟩

/-- Even at `certaintyThreshold = 0`, zero certainty (`G_c = 0`) stays `(neither, contested)` and cannot seal. -/
theorem zero_certainty_at_zero_threshold_projects_neither
    (e : AnnotatedEvidence) (knownValue contradictionThreshold : Int)
    (hCtDom : 0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hNotOver : e.contradictionDegree ≤ contradictionThreshold)
    (hZero : e.certaintyDegree = 0) :
    e.projectFde 0 contradictionThreshold = .ok (.neither, .contested) ∧
    ∀ c, e.toFilter1Claim knownValue 0 contradictionThreshold = .ok c → c.canSeal = false := by
  have hDom : 0 ≤ (0 : Int) ∧ (0 : Int) ≤ scale ∧ 0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale :=
    ⟨Int.le_refl 0, by decide, hCtDom.1, hCtDom.2⟩
  have hGap : ¬((0 : Int) ≤ e.certaintyDegree ∧ 0 < e.certaintyDegree) ∧
              ¬(e.certaintyDegree ≤ -(0 : Int) ∧ e.certaintyDegree < 0) := by
    omega
  have hRes := underdetermined_projects_neither_cannot_seal
    e knownValue 0 contradictionThreshold hDom hNotOver hGap
  exact ⟨hRes.1, hRes.2.2⟩

end AnnotatedEvidence


/-! ## 2. Bridge from `Filter1Claim.canSeal = false` to `ReopenContract` (`PartsVI_VII.lean`) -/

/-- Gates a `ReopenContract` by Filter I sealability: any unsealable claim triggers reopen quarantine. -/
def Filter1Claim.gateReopen (claim : Filter1Claim) (c : ReopenContract) : ReopenContract :=
  if claim.canSeal then c else c.triggerReopen

theorem unsealable_claim_triggers_reopen_quarantine
    (claim : Filter1Claim) (c : ReopenContract)
    (hNoSeal : claim.canSeal = false) :
    let c' := claim.gateReopen c
    c' = c.triggerReopen ∧
    c'.quarantined = true ∧
    c'.reopenFlag = true ∧
    c'.futureSealed = false ∧
    c'.canRelease = false := by
  have hGate : claim.gateReopen c = c.triggerReopen := by
    simp [Filter1Claim.gateReopen, hNoSeal]
  rw [hGate]
  have hQ := reopen_quarantines_and_blocks_release c
  refine ⟨rfl, hQ.2.1, rfl, hQ.2.2.1, hQ.2.2.2⟩

theorem reopen_release_requires_canSeal
    (claim : Filter1Claim) (c : ReopenContract)
    (hRel : (claim.gateReopen c).canRelease = true) :
    claim.canSeal = true := by
  by_cases h : claim.canSeal = true
  · exact h
  · have hFalse : claim.canSeal = false := Bool.eq_false_iff.mpr h
    have hBlk := (unsealable_claim_triggers_reopen_quarantine claim c hFalse).2.2.2.2
    rw [hBlk] at hRel
    cases hRel

theorem unsealable_claim_reopen_accept_unparsable
    (claim : Filter1Claim) (c : ReopenContract) (tx : Tx)
    (hNoSeal : claim.canSeal = false)
    (hSeal : sealCheck tx = none) (hPre : prestageCheck tx = none)
    (hSkel : tx.attested = true ∧ tx.l ≤ tx.u ∧ 0 < tx.c ∧ 0 ≤ tx.r ∧ 0 < tx.band)
    (hBud : tx.elapsed ≤ tx.limit) :
    accept ((claim.gateReopen c).toTx tx) = .ok (.unparsable .reopen) := by
  have hGate : claim.gateReopen c = c.triggerReopen := by
    simp [Filter1Claim.gateReopen, hNoSeal]
  rw [hGate]
  exact reopen_accept_unparsable c tx hSeal hPre hSkel hBud

theorem overdetermined_evidence_triggers_reopen
    (e : AnnotatedEvidence) (knownValue certaintyThreshold contradictionThreshold : Int)
    (claim : Filter1Claim) (c : ReopenContract)
    (hDom : 0 ≤ certaintyThreshold ∧ certaintyThreshold ≤ scale ∧
            0 ≤ contradictionThreshold ∧ contradictionThreshold ≤ scale)
    (hOver : e.contradictionDegree > contradictionThreshold)
    (hClaim : e.toFilter1Claim knownValue certaintyThreshold contradictionThreshold = .ok claim) :
    claim.canSeal = false ∧ (claim.gateReopen c).canRelease = false := by
  have hNoSeal := (AnnotatedEvidence.overdetermined_projects_both_cannot_seal
    e knownValue certaintyThreshold contradictionThreshold hDom hOver).2.2 claim hClaim
  exact ⟨hNoSeal, (unsealable_claim_triggers_reopen_quarantine claim c hNoSeal).2.2.2.2⟩


/-! ## 3. Logics of Formal Inconsistency (`LFI` / `mbC`) -/

inductive LfiForm where
  | atom (n : Nat)
  | neg (a : LfiForm)
  | cons (a : LfiForm)   -- consistency connective `○A`
  | conj (a b : LfiForm)
  | disj (a b : LfiForm)
  | impl (a b : LfiForm)
  deriving DecidableEq, Repr

structure MbcValuation where
  val : LfiForm → Bool
  conj_law : ∀ a b, val (.conj a b) = (val a && val b)
  disj_law : ∀ a b, val (.disj a b) = (val a || val b)
  impl_law : ∀ a b, val (.impl a b) = (!val a || val b)
  neg_law  : ∀ a, val a = false → val (.neg a) = true
  cons_law : ∀ a, val (.cons a) = true → val a = true → val (.neg a) = false

def mbcWitnessVal : LfiForm → Bool
  | .atom 0 => true
  | .atom _ => false
  | .neg (.atom 0) => true
  | .neg a => !mbcWitnessVal a
  | .cons (.atom 0) => false
  | .cons _ => true
  | .conj a b => mbcWitnessVal a && mbcWitnessVal b
  | .disj a b => mbcWitnessVal a || mbcWitnessVal b
  | .impl a b => !mbcWitnessVal a || mbcWitnessVal b

def mbcWitness : MbcValuation where
  val := mbcWitnessVal
  conj_law _ _ := rfl
  disj_law _ _ := rfl
  impl_law _ _ := rfl
  neg_law a ha := by
    cases a with
    | atom n =>
      cases n with
      | zero => simp [mbcWitnessVal] at ha
      | succ k => rfl
    | neg x => change (!mbcWitnessVal (.neg x)) = true; rw [ha]; rfl
    | cons x => change (!mbcWitnessVal (.cons x)) = true; rw [ha]; rfl
    | conj x y => change (!mbcWitnessVal (.conj x y)) = true; rw [ha]; rfl
    | disj x y => change (!mbcWitnessVal (.disj x y)) = true; rw [ha]; rfl
    | impl x y => change (!mbcWitnessVal (.impl x y)) = true; rw [ha]; rfl
  cons_law a hcons ha := by
    cases a with
    | atom n =>
      cases n with
      | zero => simp [mbcWitnessVal] at hcons
      | succ k => simp [mbcWitnessVal] at ha
    | neg x => change (!mbcWitnessVal (.neg x)) = false; rw [ha]; rfl
    | cons x => change (!mbcWitnessVal (.cons x)) = false; rw [ha]; rfl
    | conj x y => change (!mbcWitnessVal (.conj x y)) = false; rw [ha]; rfl
    | disj x y => change (!mbcWitnessVal (.disj x y)) = false; rw [ha]; rfl
    | impl x y => change (!mbcWitnessVal (.impl x y)) = false; rw [ha]; rfl

/-- Local containment in `mbC`: `atom 0` is contradictory without `○(atom 0)` and does not explode `atom 1`. -/
theorem non_explosion_without_circ :
    ∃ v : MbcValuation,
      v.val (.atom 0) = true ∧
      v.val (.neg (.atom 0)) = true ∧
      v.val (.cons (.atom 0)) = false ∧
      v.val (.atom 1) = false ∧
      v.val (.cons (.atom 1)) = true :=
  ⟨mbcWitness, rfl, rfl, rfl, rfl, rfl⟩

/-- Gentle explosion in `mbC`: once `○a = true` is attested, contradiction in `a` yields arbitrary `b`. -/
theorem gentle_explosion_with_circ (v : MbcValuation) (a b : LfiForm)
    (ha : v.val a = true) (hneg : v.val (.neg a) = true) (hcons : v.val (.cons a) = true) :
    v.val b = true := by
  have h := v.cons_law a hcons ha
  rw [h] at hneg
  cases hneg

/-- Local classicality recovered whenever consistency `○a = true` holds. -/
theorem mbc_local_classicality_under_circ (v : MbcValuation) (a : LfiForm)
    (hcons : v.val (.cons a) = true) :
    v.val (.neg a) = !v.val a := by
  cases ha : v.val a with
  | false => rw [v.neg_law a ha]; rfl
  | true => rw [v.cons_law a hcons ha]; rfl


/-! ## 4. Paraconsistent Operational Coupling (`FdeState` × `Accept` / `Step`) -/

inductive ParaconsistentVerdict where
  | classical (out : Out)
  | quarantineGap
  | quarantineGlut
  deriving DecidableEq

/-- Pre-decisional Filter I wrapper around `accept` using Belnap--Dunn `FdeState`. -/
def acceptTxParaconsistent (tx : Tx) (epistemicState : FdeState) : ParaconsistentVerdict :=
  match epistemicState with
  | .neither => .quarantineGap
  | .both    => .quarantineGlut
  | .true | .false => .classical (accept tx)

/-- Fuses deterministic-pole and stochological-pole `FdeState` testimony via information-order join. -/
def fusePoles (detPole stochPole : FdeState) : FdeState :=
  detPole.infoJoin stochPole

theorem fusePoles_preserves_contradiction :
    fusePoles .true .false = .both := by
  decide

/-- Neither gaps (`neither`) nor gluts (`both`) can obtain `classical (.ok .interior)` approval. -/
theorem glut_and_gap_block_interior_approval (tx : Tx) :
    acceptTxParaconsistent tx .both ≠ .classical (.ok .interior) ∧
    acceptTxParaconsistent tx .neither ≠ .classical (.ok .interior) := by
  constructor <;> simp [acceptTxParaconsistent]

/-- Regime operator coupled with `FdeState`: vital preemption (`tts < ttrEff`) precedes conflict quarantine. -/
def stepParaconsistent (s : State) (epistemicState : FdeState) : Except CoreError Regime :=
  if s.params.clocksMissing || s.params.tts < 0 || s.params.ttrEff < 0 then
    if s.params.govCorrupt then .ok (.algedonicHalt .governanceChannel)
    else .ok (.quarantine .t5)
  else if s.params.tts < s.params.ttrEff then
    if s.params.govCorrupt then .ok (.algedonicHalt .survivalAndGovernance)
    else .ok (.algedonicHalt .survivalLatency)
  else if s.params.govCorrupt then
    .ok (.algedonicHalt .governanceChannel)
  else match epistemicState with
    | .both => .ok (.quarantine .t1)
    | .neither => .ok (.quarantine .t2)
    | .true | .false => step s

/-- Vital preemption (`tts < ttrEff`) overrides any epistemic state, including active `both` glut. -/
theorem vital_preemption_overrides_glut (s : State) (st : FdeState)
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hruin : s.params.tts < s.params.ttrEff) :
    stepParaconsistent s st =
      .ok (.algedonicHalt (if s.params.govCorrupt then .survivalAndGovernance else .survivalLatency)) := by
  have hb : (s.params.clocksMissing || s.params.tts < 0 || s.params.ttrEff < 0) = false := by
    simp [hclk.1, show ¬(s.params.tts < 0) by omega, show ¬(s.params.ttrEff < 0) by omega]
  unfold stepParaconsistent
  simp [hb, hruin]
  cases s.params.govCorrupt <;> rfl

/-- Under active glut (`both`), ordinary external actions (`bufferedAction`, `reversibleFractionalProbe`) are blocked. -/
theorem glut_quarantines_ordinary_action (s : State) :
    stepParaconsistent s .both ≠ .ok .bufferedAction ∧
    ∀ q, stepParaconsistent s .both ≠ .ok (.reversibleFractionalProbe q) := by
  unfold stepParaconsistent
  split
  · split <;> simp
  · split
    · split <;> simp
    · split <;> simp


/-! ## 5. Limit Clause Contract Theorems (Koopman, Closed Stochastics, Leontief, OLC, MNAR) -/

/-- Koopman operator over integer observables along an arbitrary map `Φ : X → X`. -/
def koopman {X : Type} (Φ : X → X) (f : X → Int) : X → Int :=
  fun x => f (Φ x)

theorem koopman_linear {X : Type} (Φ : X → X) (a b : Int) (f g : X → Int) :
    koopman Φ (fun x => a * f x + b * g x) =
      fun x => a * koopman Φ f x + b * koopman Φ g x := by
  funext x
  rfl

theorem koopman_comp {X : Type} (Φ Ψ : X → X) (f : X → Int) :
    koopman (fun x => Ψ (Φ x)) f = koopman Φ (koopman Ψ f) := by
  funext x
  rfl

/-- Expectation over a closed, known finite-support distribution with integer weights. -/
def finiteExpectation {X : Type} : List (Int × X) → (X → Int) → Int
  | [], _ => 0
  | (w, x) :: rest, f => w * f x + finiteExpectation rest f

/-- Closed stochastic expectation over a fixed distribution `μ` is strictly linear in observables. -/
theorem closedStochastic_linear {X : Type} (μ : List (Int × X)) (a b : Int) (f g : X → Int) :
    finiteExpectation μ (fun x => a * f x + b * g x) =
      a * finiteExpectation μ f + b * finiteExpectation μ g := by
  induction μ with
  | nil => simp [finiteExpectation]
  | cons hd tl ih =>
    rcases hd with ⟨w, x⟩
    simp only [finiteExpectation]
    rw [ih]
    simp only [Int.mul_add]
    have h1 : a * (w * f x) = w * (a * f x) := by
      rw [← Int.mul_assoc, Int.mul_comm a w, Int.mul_assoc]
    have h2 : b * (w * g x) = w * (b * g x) := by
      rw [← Int.mul_assoc, Int.mul_comm b w, Int.mul_assoc]
    have h3 : w * (a * f x + b * g x) = w * (a * f x) + w * (b * g x) := Int.mul_add w (a * f x) (b * g x)
    omega

structure TriadState where
  epi : Int
  vital : Int
  gov : Int
  deriving DecidableEq, Repr

def leontiefMin (s : TriadState) : Int :=
  min s.epi (min s.vital s.gov)

theorem leontiefMin_eq_min3 (s : TriadState) :
    leontiefMin s = min3 s.epi s.vital s.gov :=
  (min3_eq_min s.epi s.vital s.gov).symm

private theorem le_min_iff_int (x y z : Int) : x ≤ min y z ↔ x ≤ y ∧ x ≤ z := by
  change x ≤ (if y ≤ z then y else z) ↔ x ≤ y ∧ x ≤ z
  split <;> omega

private theorem min_le_iff_int (x y z : Int) : min x y ≤ z ↔ x ≤ z ∨ y ≤ z := by
  change (if x ≤ y then x else y) ≤ z ↔ x ≤ z ∨ y ≤ z
  split <;> omega

/-- Leontief threshold satisfaction equals membership in the non-compensatory product box `[τ, ∞)³`. -/
theorem leontief_iff_box (s : TriadState) (τ : Int) :
    leontiefMin s ≥ τ ↔ s.epi ≥ τ ∧ s.vital ≥ τ ∧ s.gov ≥ τ := by
  unfold leontiefMin
  rw [ge_iff_le, le_min_iff_int, le_min_iff_int]

theorem leontief_non_compensatory (s : TriadState) :
    (s.epi ≤ 0 ∨ s.vital ≤ 0 ∨ s.gov ≤ 0) → leontiefMin s ≤ 0 := by
  unfold leontiefMin
  intro h
  rw [min_le_iff_int, min_le_iff_int]
  exact h

/-- Compensatory arithmetic mean masks total vital collapse (`s.vital = 0`) for any `τ > 0`. -/
theorem compensatory_mean_hides_collapse (τ : Int) (hτ : τ > 0) :
    ∃ s : TriadState, s.vital = 0 ∧ (s.epi + s.vital + s.gov) / 3 ≥ τ ∧ leontiefMin s < τ := by
  refine ⟨⟨3 * τ, 0, 3 * τ⟩, rfl, ?_, ?_⟩
  · dsimp only
    omega
  · unfold leontiefMin
    change min (3 * τ) (min 0 (3 * τ)) < τ
    have h1 : min 0 (3 * τ) = 0 := by
      change (if (0 : Int) ≤ 3 * τ then 0 else 3 * τ) = 0
      split <;> omega
    rw [h1]
    change (if 3 * τ ≤ (0 : Int) then 3 * τ else 0) < τ
    split <;> omega

def StrictMonoInt (ψ : Int → Int) : Prop :=
  ∀ a b, a < b → ψ a < ψ b

theorem strictMono_monotone {ψ : Int → Int} (hψ : StrictMonoInt ψ) {a b : Int} (hab : a ≤ b) :
    ψ a ≤ ψ b := by
  rcases Int.lt_or_eq_of_le hab with hlt | heq
  · exact Int.le_of_lt (hψ a b hlt)
  · subst heq
    exact Int.le_refl _

theorem strictMono_iff_le {ψ : Int → Int} (hψ : StrictMonoInt ψ) (a b : Int) :
    a ≤ b ↔ ψ a ≤ ψ b := by
  constructor
  · exact strictMono_monotone hψ
  · intro hψab
    cases Int.lt_or_le b a with
    | inl hba =>
      have := hψ b a hba
      omega
    | inr hab => exact hab

theorem strictMono_min {ψ : Int → Int} (hψ : StrictMonoInt ψ) (a b : Int) :
    ψ (min a b) = min (ψ a) (ψ b) := by
  change ψ (if a ≤ b then a else b) = if ψ a ≤ ψ b then ψ a else ψ b
  by_cases hab : a ≤ b
  · have hψab : ψ a ≤ ψ b := strictMono_monotone hψ hab
    simp [hab, hψab]
  · have hba : b ≤ a := by omega
    have hψba : ψ b ≤ ψ a := strictMono_monotone hψ hba
    have hnot : ¬ (ψ a ≤ ψ b) := by
      intro hle
      exact hab ((strictMono_iff_le hψ a b).2 hle)
    simp [hab, hnot]

def mapCommon (ψ : Int → Int) (s : TriadState) : TriadState :=
  ⟨ψ s.epi, ψ s.vital, ψ s.gov⟩

theorem common_olc_preserves_min_and_order {ψ : Int → Int} (hψ : StrictMonoInt ψ) (s : TriadState) :
    leontiefMin (mapCommon ψ s) = ψ (leontiefMin s) ∧
    (s.epi ≤ s.vital ↔ (mapCommon ψ s).epi ≤ (mapCommon ψ s).vital) := by
  constructor
  · unfold leontiefMin mapCommon
    dsimp only
    rw [← strictMono_min hψ, ← strictMono_min hψ]
  · exact strictMono_iff_le hψ s.epi s.vital

/-- Without OLC (shared ordinal scale), independent zero-anchored rescalings flip the bottleneck axis. -/
theorem uncalibrated_charts_flip_bottleneck :
    ∃ (ψ_epi ψ_vital : Int → Int) (s : TriadState),
      StrictMonoInt ψ_epi ∧ StrictMonoInt ψ_vital ∧
      ψ_epi 0 = 0 ∧ ψ_vital 0 = 0 ∧
      s.epi < s.vital ∧ ψ_epi s.epi > ψ_vital s.vital := by
  refine ⟨(fun x => 3 * x), (fun x => x), ⟨1, 2, 5⟩, ?_, ?_, rfl, rfl, by decide, by decide⟩
  · intro a b hab; dsimp only; omega
  · intro a b hab; dsimp only; omega

/-- MNAR archive missingness (`r(y) = (y < 10)`) hides true losses above any bound `K`. -/
theorem mnar_archive_hides_true_loss (K : Int) :
    ∃ (y1 y2 : Int) (observedMean trueMean : Int),
      let record : Int → Bool := fun y => decide (y < 10)
      record y1 = true ∧ record y2 = false ∧
      observedMean = y1 ∧
      trueMean = (y1 + y2) / 2 ∧
      observedMean = 1 ∧
      trueMean > K := by
  refine ⟨1, if K < 4 then 10 else 2 * K + 2, 1, (1 + (if K < 4 then 10 else 2 * K + 2)) / 2, ?_⟩
  dsimp only
  refine ⟨by decide, ?_, rfl, rfl, rfl, ?_⟩
  · split <;> apply decide_eq_false <;> omega
  · split <;> omega

/-- Absorbing ruin (`w1 ≤ 0`) can occur even while the ensemble average strictly exceeds initial reserve `R0`. -/
theorem ensemble_mean_hides_absorbing_ruin :
    ∃ (R0 w1 w2 : Int),
      R0 = 2 ∧ w1 ≤ 0 ∧ (w1 + w2) / 2 > R0 :=
  ⟨2, 0, 6, rfl, by omega, by omega⟩

/-- Performative shift reverses the offline optimal decision under reactive feedback. -/
theorem performative_shift_breaks_offline_optimum :
    ∃ (lossOffline lossReactive : Bool → Int),
      lossOffline true < lossOffline false ∧
      lossReactive true > lossReactive false := by
  let lossOffline : Bool → Int := fun a => if a then 1 else 5
  let lossReactive : Bool → Int := fun a => if a then 10 else 5
  exact ⟨lossOffline, lossReactive, by decide, by decide⟩

end Stochology
