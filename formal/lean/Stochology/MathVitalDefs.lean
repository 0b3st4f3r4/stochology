import Stochology.Basic

namespace Stochology.MathVital

def unit : Int := 1000000
def i64Min : Int := -9223372036854775808
def i64Max : Int := 9223372036854775807
def i128Min : Int := -(2 ^ 127)
def i128Max : Int := 2 ^ 127 - 1
def u32Max : Nat := 4294967295

def inI64 (x : Int) : Bool := i64Min ≤ x && x ≤ i64Max
def inI128 (x : Int) : Bool := i128Min ≤ x && x ≤ i128Max

inductive MathError
  | invalidDomain
  | overflow
  deriving DecidableEq, Repr

inductive OperatorError
  | overflow
  | belowUnit
  | outOfRange
  | empty
  | nonPositive
  deriving DecidableEq, Repr

def OperatorError.code : OperatorError → Int
  | .overflow => -1
  | .belowUnit => -2
  | .outOfRange => -3
  | .empty => -4
  | .nonPositive => -5

def narrow (v : Int) : Except MathError Int :=
  if inI64 v then .ok v else .error .overflow

def narrowOp (v : Int) : Except OperatorError Int :=
  if inI64 v then .ok v else .error .overflow

def checkedSub64 (a b : Int) : Except OperatorError Int :=
  narrowOp (a - b)

def checkedAdd128 (a b : Int) : Except MathError Int :=
  if inI128 (a + b) then .ok (a + b) else .error .overflow

def checkedMul128 (a b : Int) : Except MathError Int :=
  if inI128 (a * b) then .ok (a * b) else .error .overflow

def divCeilPosDen (num den : Int) : Except MathError Int :=
  if den ≤ 0 then .error .invalidDomain
  else if num ≥ 0 then
    if inI128 (num + den - 1) then .ok ((num + den - 1) / den) else .error .overflow
  else .ok (Int.tdiv num den)

def intRoot (x : Int) : Except MathError Int :=
  if x < 0 then .error .invalidDomain
  else .ok (Int.ofNat (Nat.sqrt x.toNat))

structure ReserveDynamics where
  inflow : Int
  outflow : Int
  tailScale : Int
  deriving DecidableEq, Repr

def ReserveDynamics.Valid (d : ReserveDynamics) : Prop :=
  0 ≤ d.inflow ∧ 0 ≤ d.outflow ∧ 0 ≤ d.tailScale ∧
  inI64 d.inflow = true ∧ inI64 d.outflow = true ∧ inI64 d.tailScale = true

def ReserveDynamics.new (inflow outflow tailScale : Int) :
    Except OperatorError ReserveDynamics :=
  if inflow < 0 || outflow < 0 || tailScale < 0 then .error .outOfRange
  else .ok ⟨inflow, outflow, tailScale⟩

def ReserveDynamics.net (d : ReserveDynamics) : Except OperatorError Int :=
  checkedSub64 d.inflow d.outflow

def volatilityDrag (tailScale : Int) : Except OperatorError Int :=
  if tailScale < 0 then .error .outOfRange
  else if inI128 (tailScale * tailScale) then
    narrowOp (Int.tdiv (tailScale * tailScale) (2 * unit))
  else .error .overflow

def timeGrowth (drift tailScale : Int) : Except OperatorError Int :=
  match volatilityDrag tailScale with
  | .error e => .error e
  | .ok vd => checkedSub64 drift vd

def ensembleGrowth (drift : Int) : Int := drift

def nonErgodicGap (drift tailScale : Int) : Except OperatorError Int :=
  match timeGrowth drift tailScale with
  | .error e => .error e
  | .ok tg => narrowOp (ensembleGrowth drift - tg)

def reserveAt (d : ReserveDynamics) (initial : Int) (periods : Nat) :
    Except OperatorError Int :=
  match d.net with
  | .error e => .error e
  | .ok netVal => narrowOp (initial + (periods : Int) * netVal)

def reserveAfterTail (d : ReserveDynamics) (reserve sigmas : Int) :
    Except OperatorError Int :=
  if sigmas < 0 then .error .outOfRange
  else if inI128 (sigmas * d.tailScale) then
    narrowOp (reserve - sigmas * d.tailScale)
  else .error .overflow

def ruinedByTail (d : ReserveDynamics) (reserve sigmas : Int) :
    Except OperatorError Bool :=
  match reserveAfterTail d reserve sigmas with
  | .error e => .error e
  | .ok r => .ok (r ≤ 0)

def recoveryTimeAux (d : ReserveDynamics) (initial target : Int) (low high : Nat) :
    Except OperatorError Nat :=
  if low < high then
    let middle := low + (high - low) / 2
    match reserveAt d initial middle with
    | .error e => .error e
    | .ok r =>
      if r ≥ target then recoveryTimeAux d initial target low middle
      else recoveryTimeAux d initial target (middle + 1) high
  else .ok low
termination_by high - low
decreasing_by
  · have : (high - low) / 2 < high - low :=
      Nat.div_lt_self (by omega) (by decide)
    omega
  · omega

def recoveryTime (d : ReserveDynamics) (initial target : Int) (horizon : Nat) :
    Except OperatorError (Option Nat) :=
  if initial ≥ target then .ok (some 0)
  else
    match d.net with
    | .error e => .error e
    | .ok netVal =>
      if netVal ≤ 0 then .ok none
      else
        match reserveAt d initial horizon with
        | .error e => .error e
        | .ok rh =>
          if rh < target then .ok none
          else
            match recoveryTimeAux d initial target 1 horizon with
            | .error e => .error e
            | .ok t => .ok (some t)

def survivalCondition (ttsSurvival ttrRecovery : Int) : Bool :=
  0 ≤ ttsSurvival && 0 ≤ ttrRecovery && ttrRecovery ≤ ttsSurvival

inductive SurvivalOutcome
  | recoversInTime
  | crossesAfterRuin
  | noCrossingWithinHorizon
  deriving DecidableEq, Repr

def SurvivalOutcome.tag : SurvivalOutcome → Nat
  | .recoversInTime => 0
  | .crossesAfterRuin => 1
  | .noCrossingWithinHorizon => 2

def survivalOutcome (ttsSurvival : Int) (ttrRecovery : Option Int) : SurvivalOutcome :=
  match ttrRecovery with
  | none => .noCrossingWithinHorizon
  | some ttr =>
    if survivalCondition ttsSurvival ttr then .recoversInTime else .crossesAfterRuin

end Stochology.MathVital
