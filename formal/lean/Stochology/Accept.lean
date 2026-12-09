import Stochology.Basic

namespace Stochology

/-- Unsealed step transcript mirroring `stoch_core::accept::Sentence`. -/
structure Tx where
  attested : Bool := true
  contingency : Nat := 7
  l : Int := 200
  u : Int := 400
  nEff : Int := 1000
  defect : Int := 0
  c : Int := 120
  b : Int := 0
  r : Int := 0
  limit : Int := 1000
  elapsed : Int := 10
  epiR : Nat := 1
  vitalR : Nat := 1
  govR : Nat := 1
  mEpi : Option Int := some 500000
  mVital : Option Int := some 500000
  mGov : Option Int := some 500000
  prop : Option PropId := none
  site : Option Site := none
  stepIdx : Option Nat := none
  reopen : Bool := false
  tau : Int := 100000
  band : Int := 50000
  deriving DecidableEq, Repr

def weakestOn (tx : Tx) (s : Site) : Option Int :=
  match s.axis with | .epi => tx.mEpi | .vital => tx.mVital | .gov => tx.mGov

def sealCheck (tx : Tx) : Option Out :=
  if tx.l == -1 then some (.err (-6))
  else if ![tx.l, tx.u, tx.nEff, tx.defect, tx.c, tx.b, tx.r, tx.limit, tx.elapsed, tx.tau, tx.band].all inBounds
      || ![tx.mEpi, tx.mVital, tx.mGov].all inScale then some (.err (-5))
  else none

def prestageCheck (tx : Tx) : Option Out :=
  match tx.prop, tx.site with
  | some p, some s => if p.axis != s.axis then some (.err (-11)) else none
  | _, _ => none

def presentMargins (tx : Tx) : List Int := [tx.mEpi, tx.mVital, tx.mGov].filterMap id

def evalStage (unguarded : Bool) (tx : Tx) : Nat → Option Out
  | 1 =>
    if !tx.attested || tx.l > tx.u || tx.c ≤ 0 || tx.r < 0 || tx.band ≤ 0 then some (.ok (.unparsable .skeleton))
    else if tx.elapsed > tx.limit then some (.ok (.unparsable .budget))
    else if tx.reopen then some (.ok (.unparsable .reopen))
    else none
  | 2 => if tx.epiR == 0 || tx.vitalR == 0 || tx.govR == 0 then some (.ok (.unparsable .axial)) else none
  | 3 => if tx.mEpi.isNone || tx.mVital.isNone || tx.mGov.isNone then some (.ok (.unparsable .marginMissing)) else none
  | 4 =>
    let ps := presentMargins tx
    if !unguarded && ps.length < 3 then some (.ok (.unparsable .marginMissing))
    else match foldList ps with
      | none => none
      | some f => if f < tx.tau then
          match tx.prop, tx.site, tx.stepIdx with
          | some p, some s, some k =>
            if weakestOn tx s == some f then some (.ok (.collapse p s k)) else some (.ok (.unparsable .skeleton))
          | _, _, _ => some (.ok (.unparsable .skeleton))
        else none
  | 5 =>
    let ps := presentMargins tx
    if !unguarded && ps.length < 3 then some (.ok (.unparsable .marginMissing))
    else match foldList ps with
      | none => none
      | some f =>
        let cond := if unguarded then f < tx.tau + tx.band else (tx.tau ≤ f && f < tx.tau + tx.band)
        if cond then
          match tx.site with
          | some s => if weakestOn tx s == some f then some (.ok (.boundary s f)) else some (.ok (.unparsable .skeleton))
          | none => some (.ok (.unparsable .skeleton))
        else some (.ok .interior)
  | _ => none

def acceptOrder (ord : List Nat) (unguarded : Bool) (tx : Tx) : Out :=
  match sealCheck tx with
  | some e => e
  | none => match prestageCheck tx with
    | some e => e
    | none => (ord.findSome? (evalStage unguarded tx)).getD (.ok .interior)

/-- Single-step acceptance predicate `A_step` (Appendix B.1, `stoch_core::accept`). -/
def accept (tx : Tx) : Out := acceptOrder [1, 2, 3, 4, 5] false tx

theorem contingency_invariance (tx : Tx) (c1 c2 : Nat) :
    accept { tx with contingency := c1 } = accept { tx with contingency := c2 } := rfl

/-- Ten separating witness transcripts for every pair `(i, j)` with `1 ≤ i < j ≤ 5`. -/
def witnesses : List (Nat × Nat × Tx) :=
  [ (1, 2, { attested := false, epiR := 0 }),
    (1, 3, { attested := false, mEpi := none }),
    (1, 4, { reopen := true, mEpi := some 50000, prop := some .p1, site := some .t1, stepIdx := some 7 }),
    (1, 5, { reopen := true, mEpi := some 101000, site := some .t1 }),
    (2, 3, { epiR := 0, mEpi := none }),
    (2, 4, { epiR := 0, mEpi := some 50000, prop := some .p1, site := some .t1, stepIdx := some 7 }),
    (2, 5, { epiR := 0, mEpi := some 101000, site := some .t1 }),
    (3, 4, { mEpi := none, mVital := some 50000, prop := some .p2, site := some .t4, stepIdx := some 7 }),
    (3, 5, { mEpi := none, mVital := some 101000, site := some .t4 }),
    (4, 5, { mEpi := some 50000, prop := some .p1, site := some .t1, stepIdx := some 7 }) ]

def ins (x : Nat) : List Nat → List (List Nat)
  | [] => [[x]]
  | y :: ys => (x :: y :: ys) :: (ins x ys).map (y :: ·)

def perms : List Nat → List (List Nat)
  | [] => [[]]
  | x :: xs => (perms xs).flatMap (ins x)

def precedes (p : List Nat) (b a : Nat) : Bool :=
  match p with
  | [] => false
  | x :: xs => if x == b then a ∈ xs else if x == a then false else precedes xs b a

def separatesPerm (p : List Nat) : Bool :=
  if p == [1, 2, 3, 4, 5] then
    witnesses.all (fun w => accept w.2.2 == acceptOrder p true w.2.2)
  else
    witnesses.any (fun w => precedes p w.2.1 w.1 && accept w.2.2 != acceptOrder p true w.2.2)

/-- All 119 non-identity permutations of `[1, 2, 3, 4, 5]` are separated by `witnesses`. -/
theorem stage_non_commutation_119 :
    (perms [1, 2, 3, 4, 5]).length = 120 ∧
    (perms [1, 2, 3, 4, 5]).all separatesPerm = true := by
  refine ⟨rfl, ?_⟩
  simp only [perms, List.all_flatMap]
  decide

end Stochology
