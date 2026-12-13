import Stochology.Basic

namespace Stochology

structure StepReading where
  sEpi : Option Int
  sVital : Option Int
  sGov : Option Int
  thetaBasin : Option Int
  absorbed : Bool
  reserve : Int
  deriving DecidableEq

structure Diagnosis where
  bindingAxis : Option Axis
  absorbed : Bool
  ruinStep : Option Nat
  terminalReserve : Option Int
  sEpi : Option Int
  sVital : Option Int
  sGov : Option Int
  thetaBasin : Option Int
  deriving DecidableEq

/-- Fold readings over selected steps; any `none` poisons the fold (`diagnose.rs:159-179`). -/
def foldScores : List (Option Int) → Option Int
  | [] | none :: _ => none
  | [some v] => some v
  | some v :: r :: rs => (foldScores (r :: rs)).map (min v)

/-- Select the binding axis from active axes, ties to the earlier (`diagnose.rs:187-211`). -/
def bindingAxisGo (best : Option (Axis × Int)) : List (Axis × Option Int) → Option Axis
  | [] => best.map (·.1)
  | (_, none) :: _ => none
  | (ax, some val) :: rest =>
    let next := match best with
      | some (bAx, cur) => if cur ≤ val then some (bAx, cur) else some (ax, val)
      | none => some (ax, val)
    bindingAxisGo next rest

def bindingAxis (absorbed : Bool) (e v g : Option Int) : Option Axis :=
  bindingAxisGo none (if absorbed then [(.epi, e), (.gov, g)] else [(.epi, e), (.vital, v), (.gov, g)])

def firstAbsorbedGo (idx : Nat) : List StepReading → Option Nat
  | [] => none
  | s :: rest => if s.absorbed then some idx else firstAbsorbedGo (idx + 1) rest

/-- First step index where `absorbed = true` (`diagnose.rs:261-272`). -/
def firstAbsorbed? (steps : List StepReading) : Option Nat := firstAbsorbedGo 0 steps

/-- Reserve of the final step, or `none` if empty (`diagnose.rs:274-277`). -/
def terminalReserveOf : List StepReading → Option Int
  | [] => none
  | [s] => some s.reserve
  | _ :: rest => terminalReserveOf rest

/-- Total diagnostic fold over a finished trajectory (`diagnose.rs:257-298`). -/
def diagnose (steps : List StepReading) : Diagnosis :=
  let absorbed := steps.any (·.absorbed)
  let ruinStep := firstAbsorbed? steps
  let sEpi := foldScores (steps.map (·.sEpi))
  let sVital := foldScores ((steps.filter (fun s => !s.absorbed)).map (·.sVital))
  let sGov := foldScores (steps.map (·.sGov))
  let binding := if ruinStep == some 0 then none else bindingAxis absorbed sEpi sVital sGov
  { bindingAxis := binding, absorbed
    ruinStep := ruinStep, terminalReserve := terminalReserveOf steps
    sEpi, sVital, sGov, thetaBasin := foldScores (steps.map (·.thetaBasin)) }
theorem foldScores_append_none (xs ys : List (Option Int)) :
    foldScores (xs ++ none :: ys) = none := by
  induction xs with
  | nil => simp [foldScores]
  | cons x xs ih =>
    cases x with
    | none => simp [foldScores]
    | some v =>
      cases h : xs ++ none :: ys with
      | nil => exact absurd h (by simp)
      | cons r rs => rw [List.cons_append]; simp only [foldScores, h]; rw [← h, ih]; rfl

theorem ruin_step_isSome_eq_absorbed (steps : List StepReading) :
    (diagnose steps).ruinStep.isSome = (diagnose steps).absorbed := by
  suffices h : ∀ idx, (firstAbsorbedGo idx steps).isSome = steps.any (·.absorbed) from h 0
  intro idx; induction steps generalizing idx with
  | nil => simp [firstAbsorbedGo]
  | cons s rest ih => cases hs : s.absorbed <;> simp [firstAbsorbedGo, hs, ih]

private theorem firstAbsorbedGo_spec (idx k : Nat) (steps : List StepReading)
    (hk : firstAbsorbedGo idx steps = some k) :
    idx ≤ k ∧ ∃ h : k - idx < steps.length,
      steps[k - idx].absorbed = true ∧ ∀ j (hj : j < k - idx), steps[j].absorbed = false := by
  induction steps generalizing idx with
  | nil => simp [firstAbsorbedGo] at hk
  | cons s rest ih =>
    unfold firstAbsorbedGo at hk
    by_cases ha : s.absorbed = true
    · simp only [ha, ↓reduceIte, Option.some.injEq] at hk
      subst hk; exact ⟨Nat.le_refl _, by simp, by simp [ha], fun j hj => by omega⟩
    · have haf : s.absorbed = false := Bool.eq_false_iff.mpr ha
      simp only [haf, Bool.false_eq_true, ↓reduceIte] at hk
      rcases ih (idx + 1) hk with ⟨hge, hlt, htrue, hprev⟩
      have heq : k - idx = (k - (idx + 1)) + 1 := by omega
      refine ⟨by omega, by simp; omega, by simpa [heq] using htrue, fun j hj => ?_⟩
      cases j with | zero => simpa using haf | succ j' => exact hprev j' (by omega)

theorem ruin_step_is_first_absorbed (steps : List StepReading) (k : Nat)
    (hk : (diagnose steps).ruinStep = some k) :
    ∃ h : k < steps.length, steps[k].absorbed = true ∧ ∀ j (hj : j < k), steps[j].absorbed = false :=
  (firstAbsorbedGo_spec 0 k steps hk).2

theorem terminal_reserve_empty : (diagnose []).terminalReserve = none := rfl
theorem terminal_reserve_snoc (pfx : List StepReading) (last : StepReading) :
    (diagnose (pfx ++ [last])).terminalReserve = some last.reserve := by
  induction pfx with
  | nil => rfl
  | cons s rest ih =>
    simp only [diagnose, List.cons_append] at ih ⊢; cases h : rest ++ [last] with
    | nil => exact absurd h (by simp) | cons r rs => simpa [terminalReserveOf, h] using ih

theorem pre_absorption_vital_ignores_absorbed (pfx sfx : List StepReading)
    (absStep : StepReading) (hAbs : absStep.absorbed = true) :
    (diagnose (pfx ++ absStep :: sfx)).sVital = (diagnose (pfx ++ sfx)).sVital := by
  simp [diagnose, List.filter_append, hAbs]

theorem missing_nonabsorbed_vital_poisons_fold (pfx sfx : List StepReading)
    (missStep : StepReading) (hNotAbs : missStep.absorbed = false) (hNone : missStep.sVital = none) :
    (diagnose (pfx ++ missStep :: sfx)).sVital = none := by
  simp only [diagnose, List.filter_append, List.filter_cons, hNotAbs,
    Bool.not_false, ↓reduceIte, List.map_append, List.map_cons, hNone]
  exact foldScores_append_none _ _

theorem step0_absorption_omits_bindingAxis (steps : List StepReading)
    (h0 : (diagnose steps).ruinStep = some 0) :
    (diagnose steps).bindingAxis = none := by
  simp only [diagnose] at h0 ⊢
  simp [h0]

theorem absorbed_never_binds_vital (steps : List StepReading)
    (hAbs : (diagnose steps).absorbed = true) : (diagnose steps).bindingAxis ≠ some .vital := by
  simp only [diagnose] at hAbs ⊢
  by_cases h0 : firstAbsorbed? steps = some 0
  · simp [h0]
  · simp only [h0, beq_iff_eq, ↓reduceIte, hAbs]
    cases foldScores (steps.map (·.sEpi)) <;> cases foldScores (steps.map (·.sGov)) <;>
      simp [bindingAxis, bindingAxisGo]; split <;> simp

theorem missing_nonabsorbed_vital_poisons_binding (pfx sfx : List StepReading)
    (missStep : StepReading) (hNotAbs : missStep.absorbed = false)
    (hNone : missStep.sVital = none) (hNoAbs : (pfx ++ missStep :: sfx).any (·.absorbed) = false) :
    (diagnose (pfx ++ missStep :: sfx)).bindingAxis = none := by
  have hruin_none : firstAbsorbed? (pfx ++ missStep :: sfx) = none := by
    have hsome : (diagnose (pfx ++ missStep :: sfx)).ruinStep.isSome = false := by
      rw [ruin_step_isSome_eq_absorbed]
      simp [diagnose, hNoAbs]
    cases hr : firstAbsorbed? (pfx ++ missStep :: sfx) with
    | none => rfl
    | some _ => simp [diagnose, hr] at hsome
  have hv := missing_nonabsorbed_vital_poisons_fold pfx sfx missStep hNotAbs hNone
  simp only [diagnose] at hv ⊢
  rw [hruin_none, hNoAbs, hv]
  cases foldScores ((pfx ++ missStep :: sfx).map (·.sEpi)) <;> simp [bindingAxis, bindingAxisGo]

theorem bindingAxis_nonabsorbed_spec (ev vv gv : Int) :
    bindingAxis false (some ev) (some vv) (some gv) =
      some (if ev ≤ vv then (if ev ≤ gv then .epi else .gov) else (if vv ≤ gv then .vital else .gov)) := by
  by_cases h1 : ev ≤ vv <;> by_cases h2 : ev ≤ gv <;> by_cases h3 : vv ≤ gv <;>
    simp [bindingAxis, bindingAxisGo, h1, h2, h3]

private theorem theta_basin_map_parts (steps : List StepReading) (f : StepReading → Option Int) :
    let steps' := steps.map (fun s => { s with thetaBasin := f s })
    steps'.any (·.absorbed) = steps.any (·.absorbed) ∧
    (∀ idx, firstAbsorbedGo idx steps' = firstAbsorbedGo idx steps) ∧
    terminalReserveOf steps' = terminalReserveOf steps ∧
    ((steps'.filter (fun s => !s.absorbed)).map (·.sVital)) =
      ((steps.filter (fun s => !s.absorbed)).map (·.sVital)) := by
  induction steps with
  | nil => exact ⟨rfl, fun _ => rfl, rfl, rfl⟩
  | cons s rest ih =>
    rcases ih with ⟨hA, hR, hT, hV⟩
    refine ⟨by simp [hA], fun idx => ?_, ?_, ?_⟩
    · simp only [List.map_cons, firstAbsorbedGo]; cases s.absorbed <;> simp [hR]
    · cases rest with | nil => rfl | cons r rs => simpa [terminalReserveOf] using hT
    · simp only [List.map_cons, List.filter_cons]; cases s.absorbed <;> simp [hV]

theorem theta_basin_non_interference (steps : List StepReading) (f : StepReading → Option Int) :
    let steps' := steps.map (fun s => { s with thetaBasin := f s })
    (diagnose steps').bindingAxis = (diagnose steps).bindingAxis ∧ (diagnose steps').absorbed = (diagnose steps).absorbed ∧
    (diagnose steps').ruinStep = (diagnose steps).ruinStep ∧ (diagnose steps').terminalReserve = (diagnose steps).terminalReserve ∧
    (diagnose steps').sEpi = (diagnose steps).sEpi ∧ (diagnose steps').sVital = (diagnose steps).sVital ∧
    (diagnose steps').sGov = (diagnose steps).sGov := by
  rcases theta_basin_map_parts steps f with ⟨hA, hR, hT, hV⟩
  simp [diagnose, firstAbsorbed?, List.map_map, Function.comp_def, hA, hR 0, hT, hV]

theorem theta_basin_missing_poisons_basin_only (pfx sfx : List StepReading)
    (missStep : StepReading) (hBasin : missStep.thetaBasin = none) :
    (diagnose (pfx ++ missStep :: sfx)).thetaBasin = none ∧
    (diagnose (pfx ++ missStep :: sfx)).bindingAxis =
      (diagnose ((pfx ++ missStep :: sfx).map (fun s => { s with thetaBasin := some 0 }))).bindingAxis :=
  ⟨by simp only [diagnose, List.map_append, List.map_cons, hBasin]; exact foldScores_append_none _ _,
   (theta_basin_non_interference (pfx ++ missStep :: sfx) (fun _ => some 0)).1.symm⟩

theorem diagnose_d01_to_d07_and_multistep_conformance :
    (diagnose [⟨some 500000, some 600000, some 700000, none, false, 0⟩]).bindingAxis = some .epi ∧
    (diagnose [⟨some 700000, some 400000, some 600000, none, false, 0⟩]).bindingAxis = some .vital ∧
    (diagnose [⟨some 600000, some 700000, some 300000, none, false, 0⟩]).bindingAxis = some .gov ∧
    (diagnose [⟨some 500000, none, some 600000, none, false, 0⟩]).bindingAxis = none ∧
    (diagnose [⟨some 400000, none, some 600000, none, true, 0⟩]).bindingAxis = none ∧
    (diagnose [⟨none, none, none, none, false, 0⟩]).bindingAxis = none ∧
    (diagnose [⟨some 800000, some 900000, some 950000, some 50000, false, 0⟩]).bindingAxis = some .epi ∧
    (diagnose [⟨some 800000, some 900000, some 950000, some 50000, false, 0⟩]).thetaBasin = some 50000 ∧
    let r := diagnose [⟨some 400000, some 300000, some 600000, some 500000, false, 900⟩,
      ⟨some 400000, none, some 600000, some 200000, true, 0⟩, ⟨some 400000, none, some 600000, some 150000, true, 0⟩]
    r.absorbed = true ∧ r.ruinStep = some 1 ∧ r.sVital = some 300000 ∧
    r.bindingAxis = some .epi ∧ r.thetaBasin = some 150000 ∧ r.terminalReserve = some 0 := by decide

end Stochology
