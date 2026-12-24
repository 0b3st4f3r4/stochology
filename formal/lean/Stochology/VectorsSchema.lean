import Stochology.Accept
import Stochology.StepTypes
import Stochology.Diagnose

namespace Stochology

/-- Verbatim schema for a single `crates/stoch-core/vectors.kv` record (37 keys; `-1` = absent). -/
structure VectorRow where
  id : String
  fn : Int := -1
  tape : Int := -1
  instrument : Int := -1
  missing_slot : Int := -1
  tts : Int := -1
  ttr : Int := -1
  l : Int := -1
  u : Int := -1
  c : Int := -1
  r : Int := -1
  reversible : Int := -1
  gov_corrupt : Int := -1
  vital_floor : Int := -1
  gov_floor : Int := -1
  epi : Int := -1
  vital : Int := -1
  gov : Int := -1
  site : Int := -1
  proposition : Int := -1
  step_index : Int := -1
  m_epi : Int := -1
  m_vital : Int := -1
  m_gov : Int := -1
  absorbed : Int := -1
  lethal_omission : Int := -1
  reopen_sealed : Int := -1
  basin_unverified : Int := -1
  basin : Int := -1
  expect_variant : Int := -1
  expect_cause : Int := -1
  expect_constraint : Int := -1
  expect_fraction : Int := -1
  expect_verdict : Int := -1
  expect_binding_axis : Int := -1
  expect_reason : Int := -1
  expect_error : Int := -1
  deriving Inhabited

def tapeOf (v : Int) : ControlTape :=
  if v == 1 then .attested else .unattested

def siteOfOpt (v : Int) : Option Site :=
  match v with
  | 1 => some .t1 | 2 => some .t2 | 3 => some .t3 | 4 => some .t4
  | 5 => some .t5 | 6 => some .t6 | 7 => some .t7 | _ => none

def propOfOpt (v : Int) : Option PropId :=
  match v with
  | 1 => some .p1 | 2 => some .p2 | 3 => some .p3 | _ => none

def axisOfOpt (v : Int) : Option Axis :=
  match v with
  | 1 => some .epi | 2 => some .vital | 3 => some .gov | _ => none

def scoreOf (v : Int) : Option Int :=
  if v < 0 then none else some v

def nonNeg (v : Int) : Int :=
  if v < 0 then 0 else v

def nonNegNat (v : Int) : Nat :=
  if v < 0 then 0 else v.toNat

def stepIdxOf (v : Int) : Option Nat :=
  if v < 0 then none else some v.toNat

def flag (v : Int) : Bool := v == 1

def verdictTag : Verdict → Int
  | .interior => 0 | .boundary _ _ => 1 | .collapse _ _ _ => 2 | .unparsable _ => 3

def reasonCode : Reason → Int
  | .skeleton => 1 | .axial => 2 | .marginMissing => 3 | .budget => 4 | .reopen => 5

def propCode : PropId → Int
  | .p1 => 1 | .p2 => 2 | .p3 => 3

def axisMargin (row : VectorRow) (s : Site) : Int :=
  match s.axis with | .epi => row.m_epi | .vital => row.m_vital | .gov => row.m_gov

def mkStepInstrument (row : VectorRow) (defaultMargin : Int) : Option Instrument :=
  if row.instrument == 1 then
    (siteOfOpt row.missing_slot).map .incomplete
  else
    some (.sealed (SevenReadings.all defaultMargin))

def mkStepParams (row : VectorRow) : Params :=
  let rev := flag row.reversible
  { tts := row.tts, ttrEff := row.ttr, reversible := rev,
    divisible := rev, linear := rev, externallyVerifiedReversible := rev,
    vitalFloorBreached := flag row.vital_floor, govFloorBreached := flag row.gov_floor,
    govCorrupt := flag row.gov_corrupt, lethalOmission := flag row.lethal_omission,
    basinUnverified := flag row.basin_unverified,
    thresholds := ⟨100000, 50000⟩ }

def checkStepRow (row : VectorRow) : Bool :=
  match mkStepInstrument row (nonNeg row.m_epi) with
  | none => false
  | some inst =>
    let bounds : Bounds := ⟨row.l, row.u, 1000, 0⟩
    let cap : Capacity := ⟨row.c, 0, nonNeg row.r⟩
    match State.seal (tapeOf row.tape) bounds cap ⟨inst⟩ (mkStepParams row) with
    | .error err => err.code == row.expect_error
    | .ok st =>
      match step st with
      | .error err => err.code == row.expect_error
      | .ok reg =>
        row.expect_error == 0 && (reg.tag : Int) == row.expect_variant &&
        match reg with
        | .algedonicHalt cause => (cause.code : Int) == row.expect_cause
        | .inwardAction c => (c.code : Int) == row.expect_constraint
        | .reversibleFractionalProbe f => f == row.expect_fraction
        | .quarantine slot =>
          if row.instrument == 1 || row.basin_unverified == 1 then
            (slot.code : Int) == row.missing_slot
          else true
        | _ => true

def checkSealRow (row : VectorRow) : Bool :=
  match mkStepInstrument row 500000 with
  | none => false
  | some inst =>
    let bounds : Bounds := ⟨row.l, row.u, 1000, 0⟩
    let cap : Capacity := ⟨row.c, 0, row.r⟩
    match State.seal (tapeOf row.tape) bounds cap ⟨inst⟩ (mkStepParams row) with
    | .ok _ => row.expect_error == 0
    | .error err => err.code == row.expect_error

def rowToTx (row : VectorRow) : Tx :=
  { attested := row.tape != 0, contingency := 7, l := row.l, u := row.u, nEff := 1000
    defect := 0, c := row.c, b := 0, r := nonNeg row.r, limit := 1000, elapsed := 10
    epiR := nonNegNat row.epi, vitalR := nonNegNat row.vital, govR := nonNegNat row.gov
    mEpi := scoreOf row.m_epi, mVital := scoreOf row.m_vital, mGov := scoreOf row.m_gov
    prop := propOfOpt row.proposition, site := siteOfOpt row.site
    stepIdx := stepIdxOf row.step_index, reopen := flag row.reopen_sealed
    tau := 100000, band := 50000 }

def checkAcceptRow (row : VectorRow) : Bool :=
  match accept (rowToTx row) with
  | .err code => code == row.expect_error
  | .ok v =>
    row.expect_error == 0 && verdictTag v == row.expect_verdict &&
    match v with
    | .interior => true
    | .boundary s m => (s.code : Int) == row.site && m == axisMargin row s
    | .collapse p s k =>
      propCode p == row.proposition && (s.code : Int) == row.site && (k : Int) == row.step_index
    | .unparsable r => reasonCode r == row.expect_reason

def checkDiagnoseRow (row : VectorRow) : Bool :=
  let abs := row.absorbed == 1
  let d := diagnose [⟨scoreOf row.epi, scoreOf row.vital, scoreOf row.gov,
    scoreOf row.basin, abs, nonNeg row.r⟩]
  row.expect_error == 0 &&
  d.thetaBasin == scoreOf row.basin &&
  d.bindingAxis == axisOfOpt row.expect_binding_axis &&
  d.sEpi == scoreOf row.epi &&
  d.sVital == (if abs then none else scoreOf row.vital) &&
  d.sGov == scoreOf row.gov &&
  d.absorbed == abs &&
  d.ruinStep == (if abs then some 0 else none) &&
  d.terminalReserve == some (nonNeg row.r)

def checkRow (row : VectorRow) : Bool :=
  if row.fn == 0 then checkStepRow row
  else if row.fn == 1 then checkAcceptRow row
  else if row.fn == 2 then checkDiagnoseRow row
  else if row.fn == 3 then checkSealRow row
  else false

end Stochology
