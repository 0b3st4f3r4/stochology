import Lean.Util.CollectAxioms
import Lean.CoreM
import Stochology
import StochologyInvariants

open Lean

def allowedAxioms : List Name :=
  [``propext, ``Classical.choice, ``Quot.sound]

#eval (do
  let env ← getEnv
  let mut thmCount : Nat := 0
  let mut defCount : Nat := 0
  for idx in [:env.allImportedModuleNames.size] do
    let r := env.allImportedModuleNames[idx]!.getRoot
    if r == `Stochology || r == `StochologyInvariants then
      if h : idx < env.header.moduleData.size then
        for name in env.header.moduleData[idx].constNames do
          if env.getModuleIdxFor? name == some idx then
            if let some cinfo := env.constants.find? name then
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
  : CoreM Unit)
