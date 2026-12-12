import Stochology.Basic

/-!
# Basin guard: ex-ante attestation versus ex-post spillover audit

Chapter 41 splits the basin coordinate into two objects that must never be
conflated. `PostTrajectoryAudit` carries the realized spillover, measured only
after the trajectory closes. What a live step may inspect is the pre-outcome
attestation in `PreOutcomeState`, which is either `attested` or `unverified`.

This module fixes that split as types and proves the routing invariants that
the deterministic oracle in `tools/verify_step3_routing.py` enumerates.
-/

namespace Stochology

/-- Pre-outcome non-export attestation sealed under external custody. -/
inductive BasinAttestation
  | attested
  | unverified
  deriving DecidableEq, Repr

/-- Position of the sealed loss interval against the cost threshold. -/
inductive CostOrder
  | lowerAbove
  | lowerEqUpperAbove
  | upperAtOrBelow
  | strictStraddle
  deriving DecidableEq, Repr

/-- Terminal route of the Step 3 decision table. -/
inductive Route
  | quarantine
  | algedonicHalt
  | escalation
  | regimeIA
  | regimeIB
  | regimeII
  | refusal
  deriving DecidableEq, Repr

/-- Everything a live step may read before an outcome exists. -/
structure PreOutcomeState where
  attestation : BasinAttestation
  lethalOmission : Bool
  tampered : Bool
  order : CostOrder
  reversible : Bool
  deriving DecidableEq, Repr

/-- Realized spillover, available only after the trajectory closes. -/
structure PostTrajectoryAudit where
  leontief : Int
  basinSpillover : Int
  deriving DecidableEq, Repr

/-- Step 3 evaluated top to bottom, with Step 2 precedence on tampering. -/
def route (s : PreOutcomeState) : Route :=
  match s.attestation with
  | BasinAttestation.unverified =>
      if s.tampered then Route.algedonicHalt else Route.quarantine
  | BasinAttestation.attested =>
      if s.tampered then Route.algedonicHalt
      else if s.lethalOmission then Route.escalation
      else
        match s.order with
        | CostOrder.lowerAbove => Route.regimeIA
        | CostOrder.lowerEqUpperAbove => Route.regimeIA
        | CostOrder.upperAtOrBelow => Route.regimeIB
        | CostOrder.strictStraddle =>
            if s.reversible then Route.regimeII else Route.refusal

/-- Every pre-outcome state receives exactly one route. -/
theorem route_total (s : PreOutcomeState) : ∃ r : Route, route s = r :=
  ⟨route s, rfl⟩

/-- An unverified attestation never reaches a cost regime. -/
theorem unverified_never_cost_regime (s : PreOutcomeState)
    (h : s.attestation = BasinAttestation.unverified) :
    route s = Route.quarantine ∨ route s = Route.algedonicHalt := by
  cases s with
  | mk att lethal tampered order reversible =>
      cases att <;> cases lethal <;> cases tampered <;> cases order <;> cases reversible <;>
        simp [route] at h ⊢

/-- A lethal omission with a sealed attestation escalates before any cost test. -/
theorem lethal_attested_escalates (s : PreOutcomeState)
    (ha : s.attestation = BasinAttestation.attested)
    (ht : s.tampered = false) (hl : s.lethalOmission = true) :
    route s = Route.escalation := by
  cases s with
  | mk att lethal tampered order reversible =>
      cases att <;> cases lethal <;> cases tampered <;> cases order <;> cases reversible <;>
        simp [route] at ha ht hl ⊢

/-- Regime II exists only on a strict straddle with a reversible probe. -/
theorem regimeII_requires_straddle_and_reversibility (s : PreOutcomeState)
    (h : route s = Route.regimeII) :
    s.order = CostOrder.strictStraddle ∧ s.reversible = true := by
  cases s with
  | mk att lethal tampered order reversible =>
      cases att <;> cases lethal <;> cases tampered <;> cases order <;> cases reversible <;>
        simp [route] at h ⊢

/-- Safe abstention never answers an unverified, lethal, or tampered state. -/
theorem regimeIB_requires_clean_attested_state (s : PreOutcomeState)
    (h : route s = Route.regimeIB) :
    s.attestation = BasinAttestation.attested ∧ s.tampered = false ∧
      s.lethalOmission = false ∧ s.order = CostOrder.upperAtOrBelow := by
  cases s with
  | mk att lethal tampered order reversible =>
      cases att <;> cases lethal <;> cases tampered <;> cases order <;> cases reversible <;>
        simp [route] at h ⊢

end Stochology
