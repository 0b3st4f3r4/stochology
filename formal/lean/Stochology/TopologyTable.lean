import Stochology.Basic

namespace Stochology

inductive Stratum where
  | s1 | s2 | s3 | s4 | s5 | s6 | s7
  deriving DecidableEq

inductive ExposureRegime where
  | transTriadicKeystone
  | governanceAxialExposure
  | vitalAxialExposure
  | epistemicAxialExposure
  | pureEpistemicConcentration
  deriving DecidableEq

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

/-- Dual Stratum 0 meta-quotient identifier `S0R1..S0R5` (`Fin 5`, ordered `0..4`). -/
abbrev MetaQuotientId := Fin 5

/-- Construct `MetaQuotientId` from `0..4` (`S0R1 = 0`, `S0R5 = 4`). -/
def metaIdx (n : Nat) : MetaQuotientId :=
  ⟨n % 5, Nat.mod_lt _ (by decide)⟩

/-- Row of Table B.0a for Stratum 0 (`5` dual meta-quotient chapters `51`–`55`). -/
structure MetaRow where
  idx : Nat
  chapter : Nat
  regime : ExposureRegime
  fiberSize : Nat
  e2eCount : Nat
  contigCount : Nat
  deriving DecidableEq

/-- Canonical 5-row Table B.0a mapping `S0R1..S0R5 -> Chapter (51..55)` with zero eighth guard site. -/
def tableB0 : List MetaRow :=
  [ ⟨0, 51, .transTriadicKeystone,       12, 3, 0⟩
  , ⟨1, 52, .governanceAxialExposure,     9, 0, 3⟩
  , ⟨2, 53, .vitalAxialExposure,          9, 0, 2⟩
  , ⟨3, 54, .epistemicAxialExposure,      4, 2, 0⟩
  , ⟨4, 55, .pureEpistemicConcentration,  1, 0, 0⟩
  ]

abbrev StratumTriple := Stratum × Stratum × Stratum

def stratumTripleToList (tr : StratumTriple) : List Stratum := [tr.1, tr.2.1, tr.2.2]

def stratumTripleContains (tr : StratumTriple) (s : Stratum) : Bool :=
  tr.1 == s || tr.2.1 == s || tr.2.2 == s

/-- Vertical emergence span `w_span({Sx, Sy, Sz}) = z - x` in `2..=6`. -/
def stratumTripleSpan (tr : StratumTriple) : Nat :=
  tr.2.2.idx - tr.1.idx

/-- Row of Table B.1 for Quotient 1 (`35` stratum–regime quotient chapters `56`–`90`). -/
structure TableRow where
  idx : Nat
  chapter : Nat
  stratum : Stratum
  anchor : Site
  regime : ExposureRegime
  fiberSize : Nat
  endoCount : Nat
  exoCount : Nat
  deriving DecidableEq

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

/-- Canonical 35-row Table B.1 mapping `(S_i, R_j) -> Chapter (56..90)` with fiber counts. -/
def tableB1 : List TableRow :=
  [ ⟨0,  56, .s1, .t5, .transTriadicKeystone,       12, 6, 6⟩
  , ⟨1,  57, .s1, .t5, .governanceAxialExposure,    9,  6, 3⟩
  , ⟨2,  58, .s1, .t5, .vitalAxialExposure,         9,  0, 9⟩
  , ⟨3,  59, .s1, .t5, .epistemicAxialExposure,     4,  3, 1⟩
  , ⟨4,  60, .s1, .t5, .pureEpistemicConcentration, 1,  0, 1⟩
  , ⟨5,  61, .s2, .t1, .transTriadicKeystone,       12, 4, 8⟩
  , ⟨6,  62, .s2, .t1, .governanceAxialExposure,    9,  5, 4⟩
  , ⟨7,  63, .s2, .t1, .vitalAxialExposure,         9,  5, 4⟩
  , ⟨8,  64, .s2, .t1, .epistemicAxialExposure,     4,  0, 4⟩
  , ⟨9,  65, .s2, .t1, .pureEpistemicConcentration, 1,  1, 0⟩
  , ⟨10, 66, .s3, .t4, .transTriadicKeystone,       12, 6, 6⟩
  , ⟨11, 67, .s3, .t4, .governanceAxialExposure,    9,  6, 3⟩
  , ⟨12, 68, .s3, .t4, .vitalAxialExposure,         9,  0, 9⟩
  , ⟨13, 69, .s3, .t4, .epistemicAxialExposure,     4,  3, 1⟩
  , ⟨14, 70, .s3, .t4, .pureEpistemicConcentration, 1,  0, 1⟩
  , ⟨15, 71, .s4, .t2, .transTriadicKeystone,       12, 4, 8⟩
  , ⟨16, 72, .s4, .t2, .governanceAxialExposure,    9,  5, 4⟩
  , ⟨17, 73, .s4, .t2, .vitalAxialExposure,         9,  5, 4⟩
  , ⟨18, 74, .s4, .t2, .epistemicAxialExposure,     4,  0, 4⟩
  , ⟨19, 75, .s4, .t2, .pureEpistemicConcentration, 1,  1, 0⟩
  , ⟨20, 76, .s5, .t3, .transTriadicKeystone,       12, 4, 8⟩
  , ⟨21, 77, .s5, .t3, .governanceAxialExposure,    9,  5, 4⟩
  , ⟨22, 78, .s5, .t3, .vitalAxialExposure,         9,  5, 4⟩
  , ⟨23, 79, .s5, .t3, .epistemicAxialExposure,     4,  0, 4⟩
  , ⟨24, 80, .s5, .t3, .pureEpistemicConcentration, 1,  1, 0⟩
  , ⟨25, 81, .s6, .t6, .transTriadicKeystone,       12, 6, 6⟩
  , ⟨26, 82, .s6, .t6, .governanceAxialExposure,    9,  0, 9⟩
  , ⟨27, 83, .s6, .t6, .vitalAxialExposure,         9,  6, 3⟩
  , ⟨28, 84, .s6, .t6, .epistemicAxialExposure,     4,  3, 1⟩
  , ⟨29, 85, .s6, .t6, .pureEpistemicConcentration, 1,  0, 1⟩
  , ⟨30, 86, .s7, .t7, .transTriadicKeystone,       12, 6, 6⟩
  , ⟨31, 87, .s7, .t7, .governanceAxialExposure,    9,  0, 9⟩
  , ⟨32, 88, .s7, .t7, .vitalAxialExposure,         9,  6, 3⟩
  , ⟨33, 89, .s7, .t7, .epistemicAxialExposure,     4,  3, 1⟩
  , ⟨34, 90, .s7, .t7, .pureEpistemicConcentration, 1,  0, 1⟩
  ]

abbrev Config := Stratum × Triple

def isEndogenousConfig (cfg : Config) : Bool :=
  tripleContains cfg.2 (stratumAnchor cfg.1)

def configRegime (cfg : Config) : ExposureRegime :=
  exposureOf (tripleSig cfg.2)

def projectConfig (cfg : Config) : QuotientId :=
  quotientOf cfg.1 (configRegime cfg)

def metaTripleSig (tr : StratumTriple) : Nat × Nat × Nat :=
  tripleSig (stratumAnchor tr.1, stratumAnchor tr.2.1, stratumAnchor tr.2.2)

def metaRegime (tr : StratumTriple) : ExposureRegime :=
  exposureOf (metaTripleSig tr)

end Stochology
