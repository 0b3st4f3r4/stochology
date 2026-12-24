import Stochology.StepTypes

namespace Stochology

structure Geometry where
  (l u c : Int)
  reversible : Bool
  deriving DecidableEq

def gridGeometries : List Geometry :=
  [ ⟨400, 800, 200, true⟩,
    ⟨120, 400, 200, true⟩,
    ⟨120, 400, 200, false⟩,
    ⟨100, 150, 200, true⟩,
    ⟨200, 400, 200, true⟩,
    ⟨400, 200, 100, true⟩ ]

def rawState (g : Geometry) (tts ttr : Int) (vf gf gc : Bool) (inst : Instrument) : State :=
  { bounds := ⟨g.l, g.u, 1000, 0⟩
    capacity := ⟨g.c, 0, 0⟩
    guards := ⟨inst⟩
    params :=
      { tts := tts
        ttrEff := ttr
        reversible := g.reversible
        divisible := g.reversible
        linear := g.reversible
        externallyVerifiedReversible := g.reversible
        vitalFloorBreached := vf
        govFloorBreached := gf
        govCorrupt := gc
        thresholds := ⟨100000, 50000⟩ } }

def sealedInstrument : Instrument := .sealed (SevenReadings.all 500000)

def gridAInstruments : List Instrument :=
  [sealedInstrument, .incomplete .t1, .incomplete .t7]

def bitSet (n k : Nat) : Bool := (n / (2 ^ k)) % 2 == 1

def gridAStates : List State :=
  (List.range 32).flatMap fun bits =>
    let latency := bitSet bits 0
    let vf := bitSet bits 1
    let gf := bitSet bits 2
    let gc := bitSet bits 3
    let rev := bitSet bits 4
    let g1 : Geometry := ⟨400, 800, 200, rev⟩
    gridAInstruments.map fun inst =>
      rawState g1 (if latency then 5 else 11) 10 vf gf gc inst

def stepTag (s : State) : Option Nat :=
  match step s with
  | .ok r => some r.tag
  | .error _ => none

theorem grid_a_exhaustive_96 :
    gridAStates.length = 96 ∧
    gridAStates.all (fun s => (step s).toOption.isSome) = true ∧
    gridAStates.countP (fun s => stepTag s == some 3) = 16 ∧
    gridAStates.countP (fun s =>
      stepTag s == some 0 || stepTag s == some 2 || stepTag s == some 4) = 80 ∧
    gridAStates.countP (fun s => stepTag s == some 1) = 0 ∧
    gridAStates.countP (fun s => stepTag s == some 5) = 0 := by
  decide

structure GridBPoint where
  geom : Geometry
  (latency vf gf gc : Bool)
  state : State
  deriving DecidableEq

def gridBPoints : List GridBPoint :=
  gridGeometries.flatMap fun g =>
    (List.range 16).map fun bits =>
      let latency := bitSet bits 0
      let vf := bitSet bits 1
      let gf := bitSet bits 2
      let gc := bitSet bits 3
      ⟨g, latency, vf, gf, gc,
        rawState g (if latency then 5 else 11) 10 vf gf gc sealedInstrument⟩

def gridBGuardedCheck (pt : GridBPoint) : Bool :=
  let tag := stepTag pt.state
  let floor := pt.vf || pt.gf
  let straddle := pt.geom.l < pt.geom.c && pt.geom.c < pt.geom.u
  let latClean := !pt.latency
  let chClean := !pt.gc
  let flClear := !floor
  ((tag == some 2) == (floor && latClean && chClean)) &&
  ((tag == some 4) == (pt.latency || pt.gc ||
    (straddle && !pt.geom.reversible && latClean && chClean && flClear))) &&
  ((tag == some 5) == (pt.geom.u ≤ pt.geom.c && latClean && chClean && flClear)) &&
  ((tag == some 3) == !sealedInstrument.isSealed)

theorem grid_b_exhaustive_96 :
    gridBPoints.length = 96 ∧
    gridBPoints.all (fun pt => (step pt.state).toOption.isSome) = true ∧
    gridBPoints.all gridBGuardedCheck = true ∧
    gridBPoints.any (fun pt =>
      let straddle := pt.geom.l < pt.geom.c && pt.geom.c < pt.geom.u
      (stepTag pt.state == some 4) != (pt.latency || pt.gc || (straddle && !pt.geom.reversible))) = true ∧
    gridBPoints.any (fun pt =>
      (stepTag pt.state == some 5) != decide (pt.geom.u ≤ pt.geom.c)) = true ∧
    gridBPoints.any (fun pt => stepTag pt.state == some 0) = true ∧
    gridBPoints.any (fun pt => stepTag pt.state == some 1) = true ∧
    gridBPoints.any (fun pt => stepTag pt.state == some 2) = true ∧
    gridBPoints.any (fun pt => stepTag pt.state == some 4) = true ∧
    gridBPoints.any (fun pt => stepTag pt.state == some 5) = true := by
  decide

private instance [DecidableEq ε] [DecidableEq α] : DecidableEq (Except ε α)
  | .error e1, .error e2 =>
    if h : e1 = e2 then isTrue (by subst h; rfl) else isFalse (by intro h'; cases h'; exact h rfl)
  | .ok a1, .ok a2 =>
    if h : a1 = a2 then isTrue (by subst h; rfl) else isFalse (by intro h'; cases h'; exact h rfl)
  | .error _, .ok _ => isFalse (by intro h; cases h)
  | .ok _, .error _ => isFalse (by intro h; cases h)

theorem ten_reach_and_overlap_rows :
    let g := Geometry.mk 200 400 120 true
    step (rawState g 11 10 false false false (.incomplete .t3)) = .ok (.quarantine .t3) ∧
    step (rawState g 100 200 false false false sealedInstrument) = .ok (.algedonicHalt .survivalLatency) ∧
    step (rawState g 11 10 true false false sealedInstrument) = .ok (.inwardAction .vitalFloor) ∧
    step (rawState g 11 10 false true false sealedInstrument) = .ok (.inwardAction .governanceFloor) ∧
    step (rawState g 11 10 false false true sealedInstrument) = .ok (.algedonicHalt .governanceChannel) ∧
    step (rawState ⟨400, 800, 200, true⟩ 11 10 false false false sealedInstrument) = .ok .bufferedAction ∧
    step (rawState ⟨120, 400, 200, true⟩ 11 10 false false false sealedInstrument) = .ok (.reversibleFractionalProbe 714285) ∧
    step (rawState ⟨120, 400, 200, false⟩ 11 10 false false false sealedInstrument) = .ok (.algedonicHalt .irreversibleProbeRefused) ∧
    step (rawState ⟨50, 100, 200, true⟩ 11 10 false false false sealedInstrument) = .ok .noAction ∧
    step (rawState ⟨200, 400, 200, true⟩ 11 10 false false false sealedInstrument) = .ok .bufferedAction ∧
    step (rawState ⟨100, 200, 200, true⟩ 11 10 false false false sealedInstrument) = .ok .noAction ∧
    step (rawState ⟨200, 200, 200, true⟩ 11 10 false false false sealedInstrument) = .ok .noAction ∧
    step (rawState g 5 10 true false false sealedInstrument) = .ok (.algedonicHalt .survivalLatency) ∧
    step (rawState g 10 10 true false false sealedInstrument) = .ok (.algedonicHalt .survivalLatency) ∧
    step (rawState g 11 10 true false true sealedInstrument) = .ok (.algedonicHalt .governanceChannel) ∧
    step (rawState g 5 10 true true true sealedInstrument) = .ok (.algedonicHalt .survivalAndGovernance) := by
  decide

theorem abi_v3_guard_and_drev_witnesses :
    let bufBase := rawState ⟨400, 800, 200, true⟩ 11 10 false false false sealedInstrument
    let straddleBase := rawState ⟨120, 400, 200, true⟩ 11 10 false false false sealedInstrument
    step { bufBase with params := { bufBase.params with metisFirewallIntact := false } } =
      .ok (.quarantine .t3) ∧
    step { bufBase with params := { bufBase.params with commitmentBonded := false } } =
      .ok (.quarantine .t7) ∧
    step { straddleBase with params := { straddleBase.params with divisible := false } } =
      .ok (.algedonicHalt .irreversibleProbeRefused) ∧
    step { straddleBase with params := { straddleBase.params with linear := false } } =
      .ok (.algedonicHalt .irreversibleProbeRefused) ∧
    step { straddleBase with params := { straddleBase.params with externallyVerifiedReversible := false } } =
      .ok (.algedonicHalt .irreversibleProbeRefused) := by
  decide

end Stochology
