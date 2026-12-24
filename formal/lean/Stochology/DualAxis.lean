import Stochology.Basic
import Stochology.Accept
import Stochology.Topology

namespace Stochology

/-- Directed plane-crossing topology across `P₁` (World), `P₂` (Archive), and `P₃` (Institution),
    plus the single integral closure binding all three planes simultaneously (Ch. 06 §2; Appendix E, Table E.1 & Table E.3a). -/
inductive DualTransit
  | p3ToP2
  | p2ToP1
  | p1ToP2
  | p2ToP3
  | p1ToP3
  | p3ToP1
  | closure
  deriving DecidableEq

/-- Generative initiative pole of each dual axis `T1`–`T7` (Appendix E, Table E.1 & Table E.3a). -/
inductive InitiativeOp
  | reframeArena
  | reversibleProbe
  | outwardMetis
  | asymmetricConvexity
  | kairosTempo
  | activeSteering
  | committedExecution
  deriving DecidableEq

/-- Integrity guard pole of each dual axis `T1`–`T7` (Appendix E, Table E.1 & Table E.3a). -/
inductive GuardBound
  | antidogmaticReserve
  | severeTesting
  | archiveFirewall
  | tailFormalization
  | survivalClockFloor
  | performativeCalibration
  | liabilityBasinClosure
  deriving DecidableEq

/-- Dual-axis specification pairing a canonical guard site with its triad axis, plane transit,
    generative initiative pole, and integrity guard pole without adding an eighth site. -/
structure DualAxisSpec where
  site : Site
  axis : Axis
  transit : DualTransit
  initiative : InitiativeOp
  guard : GuardBound
  deriving DecidableEq

/-- Canonical bijection assigning each guard site `t1`–`t7` its dual-axis specification. -/
def dualAxisOf : Site → DualAxisSpec
  | .t1 => ⟨.t1, .epi, .p3ToP2, .reframeArena, .antidogmaticReserve⟩
  | .t2 => ⟨.t2, .epi, .p2ToP1, .reversibleProbe, .severeTesting⟩
  | .t3 => ⟨.t3, .epi, .p1ToP2, .outwardMetis, .archiveFirewall⟩
  | .t4 => ⟨.t4, .vital, .p2ToP3, .asymmetricConvexity, .tailFormalization⟩
  | .t5 => ⟨.t5, .vital, .p1ToP3, .kairosTempo, .survivalClockFloor⟩
  | .t6 => ⟨.t6, .gov, .p3ToP1, .activeSteering, .performativeCalibration⟩
  | .t7 => ⟨.t7, .gov, .closure, .committedExecution, .liabilityBasinClosure⟩

/-- Complete seven-element dual-axis atlas induced by `allSites`. -/
def allDualAxes : List DualAxisSpec := allSites.map dualAxisOf

/-- Constitutive ordered plane-crossing count `n(p) = p(p - 1) + 1` (Ch. 06 §2). -/
def planeCrossingCount (p : Nat) : Nat := p * (p - 1) + 1

/-- Step transcript annotated with an active generative initiative pole. -/
structure DualTx where
  tx : Tx
  activeInitiative : Option InitiativeOp := none
  deriving DecidableEq

/-- Canonical acceptance over a dual-axis transcript: initiative annotation never alters `accept`. -/
def acceptDual (dtx : DualTx) : Out := accept dtx.tx

/-- Three distinct mediation planes yield exactly seven dual axes: `n(3) = 3(3 - 1) + 1 = 7`. -/
theorem dualAxis_preserves_seven_sites :
    allDualAxes.length = 7 ∧ planeCrossingCount 3 = 7 := by
  decide

/-- On `p ≥ 1`, `n(p) = p(p - 1) + 1` is strictly increasing (hence injective). -/
theorem planeCrossingCount_strict_mono (p q : Nat) (hq : 1 ≤ q) (hlt : q < p) :
    planeCrossingCount q < planeCrossingCount p := by
  unfold planeCrossingCount
  have h1 : q * (q - 1) ≤ p * (q - 1) := Nat.mul_le_mul_right (q - 1) (Nat.le_of_lt hlt)
  have h2 : p * (q - 1) < p * (p - 1) :=
    Nat.mul_lt_mul_of_pos_left (by omega) (by omega)
  omega

/-- Each guard site carries a unique generative initiative operator. -/
theorem dualAxis_bijective_initiative :
    Function.Injective (fun s => (dualAxisOf s).initiative) ∧
    Function.Surjective (fun s => (dualAxisOf s).initiative) := by
  constructor
  · intro a b h
    cases a <;> cases b <;> cases h <;> rfl
  · intro op
    cases op with
    | reframeArena => exact ⟨.t1, rfl⟩
    | reversibleProbe => exact ⟨.t2, rfl⟩
    | outwardMetis => exact ⟨.t3, rfl⟩
    | asymmetricConvexity => exact ⟨.t4, rfl⟩
    | kairosTempo => exact ⟨.t5, rfl⟩
    | activeSteering => exact ⟨.t6, rfl⟩
    | committedExecution => exact ⟨.t7, rfl⟩

/-- Each guard site carries a unique integrity guard boundary. -/
theorem dualAxis_bijective_guard :
    Function.Injective (fun s => (dualAxisOf s).guard) ∧
    Function.Surjective (fun s => (dualAxisOf s).guard) := by
  constructor
  · intro a b h
    cases a <;> cases b <;> cases h <;> rfl
  · intro gb
    cases gb with
    | antidogmaticReserve => exact ⟨.t1, rfl⟩
    | severeTesting => exact ⟨.t2, rfl⟩
    | archiveFirewall => exact ⟨.t3, rfl⟩
    | tailFormalization => exact ⟨.t4, rfl⟩
    | survivalClockFloor => exact ⟨.t5, rfl⟩
    | performativeCalibration => exact ⟨.t6, rfl⟩
    | liabilityBasinClosure => exact ⟨.t7, rfl⟩

/-- Each guard site corresponds to a unique directed plane crossing or the integral closure. -/
theorem dualAxis_bijective_transit :
    Function.Injective (fun s => (dualAxisOf s).transit) ∧
    Function.Surjective (fun s => (dualAxisOf s).transit) := by
  constructor
  · intro a b h
    cases a <;> cases b <;> cases h <;> rfl
  · intro tr
    cases tr with
    | p3ToP2 => exact ⟨.t1, rfl⟩
    | p2ToP1 => exact ⟨.t2, rfl⟩
    | p1ToP2 => exact ⟨.t3, rfl⟩
    | p2ToP3 => exact ⟨.t4, rfl⟩
    | p1ToP3 => exact ⟨.t5, rfl⟩
    | p3ToP1 => exact ⟨.t6, rfl⟩
    | closure => exact ⟨.t7, rfl⟩

/-- The dual-axis atlas partitions exactly `3 / 2 / 2` across `.epi`, `.vital`, `.gov`,
    agreeing pointwise with `Site.axis`. -/
theorem dualAxis_axis_partition :
    (allDualAxes.filter (fun spec => spec.axis == .epi)).length = 3 ∧
    (allDualAxes.filter (fun spec => spec.axis == .vital)).length = 2 ∧
    (allDualAxes.filter (fun spec => spec.axis == .gov)).length = 2 ∧
    (∀ s : Site, (dualAxisOf s).axis = s.axis) := by
  refine ⟨by decide, by decide, by decide, ?_⟩
  intro s
  cases s <;> rfl

/-- No eighth guard site is introduced: every dual-axis specification maps onto `allSites`
    (cardinality `7`), and every canonical site appears in `allDualAxes`. -/
theorem dualAxis_no_eighth_site :
    allSites.length = 7 ∧
    (∀ spec ∈ allDualAxes, spec.site ∈ allSites) ∧
    (∀ s : Site, dualAxisOf s ∈ allDualAxes) := by
  refine ⟨allSites_spec.1, ?_, ?_⟩
  · intro spec hspec
    simp only [allDualAxes, List.mem_map] at hspec
    rcases hspec with ⟨s, hs, rfl⟩
    cases s <;> exact hs
  · intro s
    simp only [allDualAxes, List.mem_map]
    exact ⟨s, by cases s <;> decide, rfl⟩

/-- Changing or clearing the active initiative pole never changes `acceptDual`. -/
theorem dual_initiative_preserves_accept (tx : Tx) (op1 op2 : Option InitiativeOp) :
    acceptDual ⟨tx, op1⟩ = acceptDual ⟨tx, op2⟩ :=
  rfl

/-- All 119 non-identity permutations of `[1, 2, 3, 4, 5]` remain separated under `acceptDual`,
    regardless of which generative initiative pole is active. -/
theorem dual_initiative_preserves_non_commutation_119 :
    (perms [1, 2, 3, 4, 5]).length = 120 ∧
    (perms [1, 2, 3, 4, 5]).all separatesPerm = true ∧
    (∀ (op : Option InitiativeOp) (p : List Nat), p ∈ perms [1, 2, 3, 4, 5] →
      if p == [1, 2, 3, 4, 5] then
        witnesses.all (fun w => acceptDual ⟨w.2.2, op⟩ == acceptOrder p true w.2.2) = true
      else
        witnesses.any (fun w =>
          precedes p w.2.1 w.1 && acceptDual ⟨w.2.2, op⟩ != acceptOrder p true w.2.2) = true) := by
  refine ⟨stage_non_commutation_119.1, stage_non_commutation_119.2, ?_⟩
  intro op p hp
  have hsep := List.all_eq_true.mp stage_non_commutation_119.2 p hp
  simpa [separatesPerm, acceptDual] using hsep

private theorem sealCheck_ne_interior (tx : Tx) :
    sealCheck tx ≠ some (.ok .interior) := by
  unfold sealCheck
  split
  · simp
  · split <;> simp

private theorem prestageCheck_ne_interior (tx : Tx) :
    prestageCheck tx ≠ some (.ok .interior) := by
  unfold prestageCheck
  split
  · split <;> simp
  · simp

private theorem evalStage1_ne_interior (tx : Tx) :
    evalStage false tx 1 ≠ some (.ok .interior) := by
  simp only [evalStage]
  split
  · simp
  · split
    · simp
    · split <;> simp

private theorem evalStage2_ne_interior (tx : Tx) :
    evalStage false tx 2 ≠ some (.ok .interior) := by
  simp only [evalStage]
  split <;> simp

private theorem evalStage3_ne_interior (tx : Tx) :
    evalStage false tx 3 ≠ some (.ok .interior) := by
  simp only [evalStage]
  split <;> simp

private theorem mem_presentMargins_of_axis {tx : Tx} {m : Int}
    (h : tx.mEpi = some m ∨ tx.mVital = some m ∨ tx.mGov = some m) :
    m ∈ presentMargins tx := by
  unfold presentMargins
  rcases h with h1 | h2 | h3
  · rw [h1]; simp
  · rw [h2]; simp
  · rw [h3]; simp

private theorem evalStage4_some_and_ne_interior {tx : Tx} {m : Int}
    (hmem : m ∈ presentMargins tx) (hlt : m < tx.tau) :
    ∃ o, evalStage false tx 4 = some o ∧ o ≠ .ok .interior := by
  dsimp only [evalStage]
  simp only [Bool.not_false, Bool.true_and]
  split
  · exact ⟨.ok (.unparsable .marginMissing), rfl, by simp⟩
  · cases hps : presentMargins tx with
    | nil =>
      rw [hps] at hmem
      simp at hmem
    | cons hd tl =>
      have hfold : foldList (hd :: tl) = some (tl.foldl min hd) := rfl
      have hle : tl.foldl min hd ≤ m := foldList_le_mem hfold (hps ▸ hmem)
      have hftau : tl.foldl min hd < tx.tau := by omega
      simp only [hfold, hftau, ↓reduceIte]
      split
      · split
        · exact ⟨_, rfl, by simp⟩
        · exact ⟨_, rfl, by simp⟩
      · exact ⟨_, rfl, by simp⟩

/-- Active generative initiative can never force an `.ok .interior` verdict when any single
    axis margin lies strictly below `tx.tau` (unconditionally over `sealCheck`, `prestageCheck`,
    and Stages 1–4). -/
theorem dual_initiative_never_bypasses_collapse (dtx : DualTx) (m : Int)
    (h : dtx.tx.mEpi = some m ∨ dtx.tx.mVital = some m ∨ dtx.tx.mGov = some m)
    (hlt : m < dtx.tx.tau) :
    acceptDual dtx ≠ .ok .interior := by
  unfold acceptDual accept acceptOrder
  cases hseal : sealCheck dtx.tx with
  | some e =>
    intro heq
    exact sealCheck_ne_interior dtx.tx (by simpa [heq] using hseal)
  | none =>
    cases hpre : prestageCheck dtx.tx with
    | some e =>
      intro heq
      exact prestageCheck_ne_interior dtx.tx (by simpa [heq] using hpre)
    | none =>
      cases h1 : evalStage false dtx.tx 1 with
      | some o =>
        intro heq
        simp only [List.findSome?, h1, Option.getD_some] at heq
        exact evalStage1_ne_interior dtx.tx (by simpa [heq] using h1)
      | none =>
        cases h2 : evalStage false dtx.tx 2 with
        | some o =>
          intro heq
          simp only [List.findSome?, h1, h2, Option.getD_some] at heq
          exact evalStage2_ne_interior dtx.tx (by simpa [heq] using h2)
        | none =>
          cases h3 : evalStage false dtx.tx 3 with
          | some o =>
            intro heq
            simp only [List.findSome?, h1, h2, h3, Option.getD_some] at heq
            exact evalStage3_ne_interior dtx.tx (by simpa [heq] using h3)
          | none =>
            rcases evalStage4_some_and_ne_interior (mem_presentMargins_of_axis h) hlt with
              ⟨o4, h4, hne⟩
            simp only [List.findSome?, h1, h2, h3, h4, Option.getD_some]
            exact hne

end Stochology
