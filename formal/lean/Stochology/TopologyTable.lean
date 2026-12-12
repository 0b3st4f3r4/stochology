import Stochology.Basic

namespace Stochology

inductive Stratum where
  | s1 | s2 | s3 | s4 | s5 | s6 | s7
  deriving DecidableEq, Repr

inductive ExposureRegime where
  | transTriadicKeystone
  | governanceAxialExposure
  | vitalAxialExposure
  | epistemicAxialExposure
  | pureEpistemicConcentration
  deriving DecidableEq, Repr

/-- Canonical quotient cell identifier `S1R1..S7R5` (`Fin 35`, ordered row-major `0..34`). -/
abbrev QuotientId := Fin 35

/-- Backwards-compatible alias for `QuotientId` (`0..34`). -/
abbrev OrderId := QuotientId

/-- Construct `QuotientId` from 1-based Part V index `1..35` (`S1R1 = layer 1`, `S7R5 = layer 35`). -/
def layer (n : Nat) : QuotientId :=
  ⟨(n - 1) % 35, Nat.mod_lt _ (by decide)⟩

def allAxes : List Axis := [.epi, .vital, .gov]

def allSites : List Site := [.t1, .t2, .t3, .t4, .t5, .t6, .t7]

def allStrata : List Stratum := [.s1, .s2, .s3, .s4, .s5, .s6, .s7]

def allOrders : List OrderId := List.finRange 35

def allRegimes : List ExposureRegime :=
  [ .transTriadicKeystone
  , .governanceAxialExposure
  , .vitalAxialExposure
  , .epistemicAxialExposure
  , .pureEpistemicConcentration
  ]

def Stratum.idx : Stratum → Nat
  | .s1 => 0 | .s2 => 1 | .s3 => 2 | .s4 => 3 | .s5 => 4 | .s6 => 5 | .s7 => 6

def Site.rank : Site → Nat
  | .t1 => 1 | .t2 => 2 | .t3 => 3 | .t4 => 4 | .t5 => 5 | .t6 => 6 | .t7 => 7

def ExposureRegime.idx : ExposureRegime → Nat
  | .transTriadicKeystone => 0
  | .governanceAxialExposure => 1
  | .vitalAxialExposure => 2
  | .epistemicAxialExposure => 3
  | .pureEpistemicConcentration => 4

def ExposureRegime.fiberSize : ExposureRegime → Nat
  | .transTriadicKeystone => 12
  | .governanceAxialExposure => 9
  | .vitalAxialExposure => 9
  | .epistemicAxialExposure => 4
  | .pureEpistemicConcentration => 1

def quotientOf (s : Stratum) (r : ExposureRegime) : QuotientId :=
  ⟨5 * s.idx + r.idx, by
    cases s <;> cases r <;> decide⟩

abbrev Triple := Site × Site × Site

def tripleToList (tr : Triple) : List Site := [tr.1, tr.2.1, tr.2.2]

def tripleSig (tr : Triple) : Nat × Nat × Nat :=
  let xs := tripleToList tr
  ( (xs.filter (fun s => s.axis == .epi)).length
  , (xs.filter (fun s => s.axis == .vital)).length
  , (xs.filter (fun s => s.axis == .gov)).length )

def tripleContains (tr : Triple) (s : Site) : Bool :=
  tr.1 == s || tr.2.1 == s || tr.2.2 == s

def exposureOf (sig : Nat × Nat × Nat) : ExposureRegime :=
  match sig with
  | (1, 1, 1) => .transTriadicKeystone
  | (3, 0, 0) => .pureEpistemicConcentration
  | (_, _, 0) => .governanceAxialExposure
  | (_, 0, _) => .vitalAxialExposure
  | _ => .epistemicAxialExposure

/-- Row of Table B.1 for Quotient 1 (`35` stratum–regime quotient chapters `51`–`85`). -/
structure TableRow where
  idx : Nat
  chapter : Nat
  stratum : Stratum
  anchor : Site
  regime : ExposureRegime
  fiberSize : Nat
  endoCount : Nat
  exoCount : Nat
  deriving DecidableEq, Repr

/-- Stratum anchor designations (recorded rather than derived; Table B.1 / §B.2). -/
def stratumAnchors : List (Stratum × Site) :=
  [ (.s1, .t5)
  , (.s2, .t1)
  , (.s3, .t4)
  , (.s4, .t2)
  , (.s5, .t3)
  , (.s6, .t6)
  , (.s7, .t7)
  ]

def stratumAnchor (s : Stratum) : Site :=
  match s with
  | .s1 => .t5
  | .s2 => .t1
  | .s3 => .t4
  | .s4 => .t2
  | .s5 => .t3
  | .s6 => .t6
  | .s7 => .t7

/-- Canonical 35-row Table B.1 mapping `(S_i, R_j) -> Chapter (51..85)` with fiber counts. -/
def tableB1 : List TableRow :=
  [ ⟨0,  51, .s1, .t5, .transTriadicKeystone,       12, 6, 6⟩
  , ⟨1,  52, .s1, .t5, .governanceAxialExposure,    9,  6, 3⟩
  , ⟨2,  53, .s1, .t5, .vitalAxialExposure,         9,  0, 9⟩
  , ⟨3,  54, .s1, .t5, .epistemicAxialExposure,     4,  3, 1⟩
  , ⟨4,  55, .s1, .t5, .pureEpistemicConcentration, 1,  0, 1⟩
  , ⟨5,  56, .s2, .t1, .transTriadicKeystone,       12, 4, 8⟩
  , ⟨6,  57, .s2, .t1, .governanceAxialExposure,    9,  5, 4⟩
  , ⟨7,  58, .s2, .t1, .vitalAxialExposure,         9,  5, 4⟩
  , ⟨8,  59, .s2, .t1, .epistemicAxialExposure,     4,  0, 4⟩
  , ⟨9,  60, .s2, .t1, .pureEpistemicConcentration, 1,  1, 0⟩
  , ⟨10, 61, .s3, .t4, .transTriadicKeystone,       12, 6, 6⟩
  , ⟨11, 62, .s3, .t4, .governanceAxialExposure,    9,  6, 3⟩
  , ⟨12, 63, .s3, .t4, .vitalAxialExposure,         9,  0, 9⟩
  , ⟨13, 64, .s3, .t4, .epistemicAxialExposure,     4,  3, 1⟩
  , ⟨14, 65, .s3, .t4, .pureEpistemicConcentration, 1,  0, 1⟩
  , ⟨15, 66, .s4, .t2, .transTriadicKeystone,       12, 4, 8⟩
  , ⟨16, 67, .s4, .t2, .governanceAxialExposure,    9,  5, 4⟩
  , ⟨17, 68, .s4, .t2, .vitalAxialExposure,         9,  5, 4⟩
  , ⟨18, 69, .s4, .t2, .epistemicAxialExposure,     4,  0, 4⟩
  , ⟨19, 70, .s4, .t2, .pureEpistemicConcentration, 1,  1, 0⟩
  , ⟨20, 71, .s5, .t3, .transTriadicKeystone,       12, 4, 8⟩
  , ⟨21, 72, .s5, .t3, .governanceAxialExposure,    9,  5, 4⟩
  , ⟨22, 73, .s5, .t3, .vitalAxialExposure,         9,  5, 4⟩
  , ⟨23, 74, .s5, .t3, .epistemicAxialExposure,     4,  0, 4⟩
  , ⟨24, 75, .s5, .t3, .pureEpistemicConcentration, 1,  1, 0⟩
  , ⟨25, 76, .s6, .t6, .transTriadicKeystone,       12, 6, 6⟩
  , ⟨26, 77, .s6, .t6, .governanceAxialExposure,    9,  0, 9⟩
  , ⟨27, 78, .s6, .t6, .vitalAxialExposure,         9,  6, 3⟩
  , ⟨28, 79, .s6, .t6, .epistemicAxialExposure,     4,  3, 1⟩
  , ⟨29, 80, .s6, .t6, .pureEpistemicConcentration, 1,  0, 1⟩
  , ⟨30, 81, .s7, .t7, .transTriadicKeystone,       12, 6, 6⟩
  , ⟨31, 82, .s7, .t7, .governanceAxialExposure,    9,  0, 9⟩
  , ⟨32, 83, .s7, .t7, .vitalAxialExposure,         9,  6, 3⟩
  , ⟨33, 84, .s7, .t7, .epistemicAxialExposure,     4,  3, 1⟩
  , ⟨34, 85, .s7, .t7, .pureEpistemicConcentration, 1,  0, 1⟩
  ]

abbrev Config := Stratum × Triple

def isEndogenousConfig (cfg : Config) : Bool :=
  tripleContains cfg.2 (stratumAnchor cfg.1)

def configRegime (cfg : Config) : ExposureRegime :=
  exposureOf (tripleSig cfg.2)

def projectConfig (cfg : Config) : QuotientId :=
  quotientOf cfg.1 (configRegime cfg)

end Stochology
