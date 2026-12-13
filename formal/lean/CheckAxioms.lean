import Lean
import Stochology
import StochologyInvariants

open Lean

def allowedAxioms : List Name :=
  [``propext, ``Classical.choice, ``Quot.sound]

def isAuditedModule (env : Environment) (name : Name) : Bool :=
  match env.getModuleIdxFor? name with
  | some idx =>
    match env.allImportedModuleNames[idx.toNat]? with
    | some modName =>
      let r := modName.getRoot
      r == `Stochology || r == `StochologyInvariants
    | none => false
  | none => false

#eval (do
  let env ← getEnv
  let mut thmCount : Nat := 0
  let mut defCount : Nat := 0
  for (name, cinfo) in env.constants.toList do
    if isAuditedModule env name then
      match cinfo with
      | .axiomInfo _ =>
        throwError "Forbidden axiom declaration in audited module: {name}"
      | .opaqueInfo _ =>
        throwError "Forbidden opaque declaration in audited module: {name}"
      | .thmInfo _ =>
        thmCount := thmCount + 1
        let axioms ← collectAxioms name
        for ax in axioms do
          if !(allowedAxioms.contains ax) then
            throwError "Forbidden axiom {ax} used in theorem {name}"
      | .defnInfo _ =>
        defCount := defCount + 1
        let axioms ← collectAxioms name
        for ax in axioms do
          if !(allowedAxioms.contains ax) then
            throwError "Forbidden axiom {ax} used in def {name}"
      | _ => pure ()
  IO.println s!"Audited {thmCount} theorems and {defCount} defs: zero sorryAx, zero custom axioms."
  : MetaM Unit)
