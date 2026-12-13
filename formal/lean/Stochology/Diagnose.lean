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
  bindingMask : Nat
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

def axisScore (e v g : Option Int) : Axis → Option Int
  | .epi => e
  | .vital => v
  | .gov => g

def maskWithin (absorbed : Bool) (e v g : Option Int) (threshold : Int) : Nat :=
  (match e with | some x => if x ≤ threshold then 1 else 0 | none => 0) +
  (if absorbed then 0 else match v with | some x => if x ≤ threshold then 2 else 0 | none => 0) +
  (match g with | some x => if x ≤ threshold then 4 else 0 | none => 0)

/-- Bitmask (`1 = epi`, `2 = vital`, `4 = gov`, `0 = none`) of all active axes attaining the minimum score. -/
def bindingMask (ruinStep : Option Nat) (absorbed : Bool) (e v g : Option Int) : Nat :=
  if ruinStep == some 0 then 0
  else match bindingAxis absorbed e v g with
    | none => 0
    | some ax =>
      match axisScore e v g ax with
      | none => 0
      | some mMin => maskWithin absorbed e v g mMin

/-- Bitmask of active axes within `fwerBand` of the minimum; `none` outside `0 ..= maxAbs`. -/
def bindingSetWithin (d : Diagnosis) (fwerBand : Int) : Option Nat :=
  if fwerBand < 0 || fwerBand > maxAbs then none
  else match d.bindingAxis with
    | none => some 0
    | some ax =>
      match axisScore d.sEpi d.sVital d.sGov ax with
      | none => some 0
      | some mMin => some (maskWithin d.absorbed d.sEpi d.sVital d.sGov (mMin + fwerBand))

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
  let mask := bindingMask ruinStep absorbed sEpi sVital sGov
  { bindingAxis := binding, bindingMask := mask, absorbed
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
    (diagnose steps').sGov = (diagnose steps).sGov ∧ (diagnose steps').bindingMask = (diagnose steps).bindingMask := by
  rcases theta_basin_map_parts steps f with ⟨hA, hR, hT, hV⟩
  simp [diagnose, firstAbsorbed?, List.map_map, Function.comp_def, hA, hR 0, hT, hV]

private theorem maskWithin_absorbed_vital_zero (e v g : Option Int) (t : Int) :
    (maskWithin true e v g t &&& 2) = 0 := by
  have he : (match e with | some x => if x ≤ t then 1 else 0 | none => 0) = 0 ∨
            (match e with | some x => if x ≤ t then 1 else 0 | none => 0) = 1 := by
    cases e with | none => left; rfl | some x => by_cases h : x ≤ t <;> simp [h]
  have hg : (match g with | some x => if x ≤ t then 4 else 0 | none => 0) = 0 ∨
            (match g with | some x => if x ≤ t then 4 else 0 | none => 0) = 4 := by
    cases g with | none => left; rfl | some x => by_cases h : x ≤ t <;> simp [h]
  simp only [maskWithin, ↓reduceIte, Nat.add_zero]
  rcases he with he' | he' <;> rcases hg with hg' | hg' <;> rw [he', hg'] <;> decide

theorem absorbed_never_sets_vital_in_bindingMask (steps : List StepReading)
    (hAbs : (diagnose steps).absorbed = true) :
    ((diagnose steps).bindingMask &&& 2) = 0 := by
  simp only [diagnose] at hAbs ⊢
  simp only [bindingMask, hAbs]
  split
  · rfl
  · cases hba : bindingAxis true (foldScores (steps.map (·.sEpi)))
      (foldScores ((steps.filter (fun s => !s.absorbed)).map (·.sVital)))
      (foldScores (steps.map (·.sGov))) with
    | none => simp
    | some ax =>
      dsimp only
      cases has : axisScore (foldScores (steps.map (·.sEpi)))
        (foldScores ((steps.filter (fun s => !s.absorbed)).map (·.sVital)))
        (foldScores (steps.map (·.sGov))) ax with
      | none => simp
      | some mMin => dsimp only; exact maskWithin_absorbed_vital_zero _ _ _ mMin

theorem step0_absorption_bindingMask_zero (steps : List StepReading)
    (h0 : (diagnose steps).ruinStep = some 0) :
    (diagnose steps).bindingMask = 0 := by
  simp only [diagnose] at h0 ⊢
  simp [bindingMask, h0]

private theorem bindingMask_zero_iff_aux (ruinStep : Option Nat) (absorbed : Bool) (e v g : Option Int) :
    bindingMask ruinStep absorbed e v g = 0 ↔
      (if ruinStep == some 0 then none else bindingAxis absorbed e v g) = none := by
  by_cases h0 : ruinStep = some 0
  · simp [bindingMask, h0]
  · simp only [bindingMask, h0, beq_iff_eq, ↓reduceIte]
    cases absorbed with
    | true =>
      cases e with
      | none => simp [bindingAxis, bindingAxisGo]
      | some ev =>
        cases g with
        | none => simp [bindingAxis, bindingAxisGo]
        | some gv =>
          by_cases h : ev ≤ gv <;>
            simp [bindingAxis, bindingAxisGo, axisScore, maskWithin, h] <;> omega
    | false =>
      cases e with
      | none => simp [bindingAxis, bindingAxisGo]
      | some ev =>
        cases v with
        | none => simp [bindingAxis, bindingAxisGo]
        | some vv =>
          cases g with
          | none => simp [bindingAxis, bindingAxisGo]
          | some gv =>
            by_cases h1 : ev ≤ vv <;> by_cases h2 : ev ≤ gv <;> by_cases h3 : vv ≤ gv <;>
              simp [bindingAxis, bindingAxisGo, axisScore, maskWithin, h1, h2, h3] <;> omega

theorem bindingMask_zero_iff_bindingAxis_none (steps : List StepReading) :
    (diagnose steps).bindingMask = 0 ↔ (diagnose steps).bindingAxis = none := by
  simpa [diagnose] using bindingMask_zero_iff_aux (firstAbsorbed? steps) (steps.any (·.absorbed))
    (foldScores (steps.map (·.sEpi)))
    (foldScores ((steps.filter (fun s => !s.absorbed)).map (·.sVital)))
    (foldScores (steps.map (·.sGov)))

theorem bindingSetWithin_zero_eq_bindingMask (steps : List StepReading) :
    bindingSetWithin (diagnose steps) 0 = some (diagnose steps).bindingMask := by
  have hcond : (0 < (0 : Int) || 0 > maxAbs) = false := by decide
  simp only [diagnose, bindingSetWithin, hcond, Bool.false_eq_true, ↓reduceIte, bindingMask]
  by_cases h0 : firstAbsorbed? steps = some 0
  · simp [h0]
  · simp only [h0, beq_iff_eq, ↓reduceIte]
    cases hba : bindingAxis (steps.any (·.absorbed)) (foldScores (steps.map (·.sEpi)))
      (foldScores ((steps.filter (fun s => !s.absorbed)).map (·.sVital)))
      (foldScores (steps.map (·.sGov))) with
    | none => simp
    | some ax =>
      dsimp only
      cases has : axisScore (foldScores (steps.map (·.sEpi)))
        (foldScores ((steps.filter (fun s => !s.absorbed)).map (·.sVital)))
        (foldScores (steps.map (·.sGov))) ax with
      | none => simp
      | some mMin => simp

private theorem term_mono (x : Option Int) (w : Nat) {t₁ t₂ : Int} (ht : t₁ ≤ t₂) :
    let a := match x with | some v => if v ≤ t₁ then w else 0 | none => 0
    let b := match x with | some v => if v ≤ t₂ then w else 0 | none => 0
    (a = 0 ∧ b = 0) ∨ (a = 0 ∧ b = w) ∨ (a = w ∧ b = w) := by
  cases x with
  | none => exact Or.inl ⟨rfl, rfl⟩
  | some v =>
    by_cases h1 : v ≤ t₁
    · have h2 : v ≤ t₂ := Int.le_trans h1 ht
      exact Or.inr (Or.inr ⟨by simp [h1], by simp [h2]⟩)
    · by_cases h2 : v ≤ t₂
      · exact Or.inr (Or.inl ⟨by simp [h1], by simp [h2]⟩)
      · exact Or.inl ⟨by simp [h1], by simp [h2]⟩

private theorem maskWithin_mono (absorbed : Bool) (e v g : Option Int) {t₁ t₂ : Int} (ht : t₁ ≤ t₂) :
    maskWithin absorbed e v g t₁ ≤ maskWithin absorbed e v g t₂ ∧
    (maskWithin absorbed e v g t₁ &&& maskWithin absorbed e v g t₂) = maskWithin absorbed e v g t₁ := by
  have he := term_mono e 1 ht
  have hg := term_mono g 4 ht
  cases absorbed with
  | true =>
    simp only [maskWithin, ↓reduceIte]
    rcases he with ⟨he1, he2⟩ | ⟨he1, he2⟩ | ⟨he1, he2⟩ <;>
      rcases hg with ⟨hg1, hg2⟩ | ⟨hg1, hg2⟩ | ⟨hg1, hg2⟩ <;>
      rw [he1, he2, hg1, hg2] <;> decide
  | false =>
    have hv := term_mono v 2 ht
    simp only [maskWithin, Bool.false_eq_true, ↓reduceIte]
    rcases he with ⟨he1, he2⟩ | ⟨he1, he2⟩ | ⟨he1, he2⟩ <;>
      rcases hv with ⟨hv1, hv2⟩ | ⟨hv1, hv2⟩ | ⟨hv1, hv2⟩ <;>
      rcases hg with ⟨hg1, hg2⟩ | ⟨hg1, hg2⟩ | ⟨hg1, hg2⟩ <;>
      rw [he1, he2, hv1, hv2, hg1, hg2] <;> decide

theorem bindingSetWithin_monotone (d : Diagnosis) (b₁ b₂ : Int) (m₁ m₂ : Nat)
    (hb₁ : 0 ≤ b₁) (h12 : b₁ ≤ b₂) (hb₂ : b₂ ≤ maxAbs)
    (h₁ : bindingSetWithin d b₁ = some m₁) (h₂ : bindingSetWithin d b₂ = some m₂) :
    m₁ ≤ m₂ ∧ (m₁ &&& m₂) = m₁ := by
  have hc1 : (b₁ < 0 || b₁ > maxAbs) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  have hc2 : (b₂ < 0 || b₂ > maxAbs) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  simp only [bindingSetWithin, hc1, hc2, Bool.false_eq_true, ↓reduceIte] at h₁ h₂
  cases hax : d.bindingAxis with
  | none =>
    simp only [hax, Option.some.injEq] at h₁ h₂
    subst h₁; subst h₂; decide
  | some ax =>
    simp only [hax] at h₁ h₂
    cases has : axisScore d.sEpi d.sVital d.sGov ax with
    | none =>
      simp only [has, Option.some.injEq] at h₁ h₂
      subst h₁; subst h₂; decide
    | some mMin =>
      simp only [has, Option.some.injEq] at h₁ h₂
      subst h₁; subst h₂
      exact maskWithin_mono d.absorbed d.sEpi d.sVital d.sGov (by omega)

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
