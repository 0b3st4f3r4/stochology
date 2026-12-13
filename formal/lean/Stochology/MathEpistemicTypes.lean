import Stochology.StepTypes

namespace Stochology

def UNIT : Int := scale
def SIGMA_CAP : Int := maxAbs
def i128Min : Int := -170141183460469231731687303715884105728
def i128Max : Int := 170141183460469231731687303715884105727

def inI128 (x : Int) : Bool := i128Min ≤ x && x ≤ i128Max

theorem inI128_iff (x : Int) : inI128 x = true ↔ i128Min ≤ x ∧ x ≤ i128Max := by
  simp only [inI128, Bool.and_eq_true, decide_eq_true_eq]

def checkRange {ε : Type} (pred : Int → Bool) (err : ε) (v : Int) : Except ε Int :=
  if pred v then .ok v else .error err

theorem checkRange_eq_ok {ε : Type} {pred : Int → Bool} {err : ε} {v r : Int}
    (h : checkRange pred err v = .ok r) : r = v ∧ pred v = true := by
  unfold checkRange at h; split at h <;> simp_all

@[simp] theorem checkRange_of_true {ε : Type} {pred : Int → Bool} {err : ε} {v : Int}
    (h : pred v = true) : checkRange pred err v = .ok v := by
  simp [checkRange, h]

theorem except_bind_eq_ok {ε α β : Type} {x : Except ε α} {f : α → Except ε β} {b : β}
    (h : (x >>= f) = .ok b) : ∃ a, x = .ok a ∧ f a = .ok b := by
  cases x with
  | error e => simp [Bind.bind, Except.bind] at h
  | ok a => exact ⟨a, rfl, h⟩

inductive MathError
  | invalidDomain (msg : String)
  | overflow
  deriving DecidableEq, Repr

inductive OperatorError
  | overflow
  | belowUnit
  | outOfRange (msg : String)
  | empty (msg : String)
  | nonPositive (msg : String)
  deriving DecidableEq, Repr

def OperatorError.code : OperatorError → Int
  | .overflow => -1
  | .belowUnit => -2
  | .outOfRange _ => -3
  | .empty _ => -4
  | .nonPositive _ => -5

def narrow64 (v : Int) : Except MathError Int := checkRange inI64 .overflow v
def narrowOp (v : Int) : Except OperatorError Int := checkRange inI64 .overflow v
def checkedAdd64 (a b : Int) : Except MathError Int := narrow64 (a + b)
def checkedSub64 (a b : Int) : Except MathError Int := narrow64 (a - b)
def checkedAdd128 (a b : Int) : Except MathError Int := checkRange inI128 .overflow (a + b)
def checkedMul128 (a b : Int) : Except MathError Int := checkRange inI128 .overflow (a * b)
def checkedSubOp64 (a b : Int) : Except OperatorError Int := narrowOp (a - b)
def checkedAddOp128 (a b : Int) : Except OperatorError Int := checkRange inI128 .overflow (a + b)
def checkedSubOp128 (a b : Int) : Except OperatorError Int := checkRange inI128 .overflow (a - b)
def checkedMulOp128 (a b : Int) : Except OperatorError Int := checkRange inI128 .overflow (a * b)

theorem narrowOp_eq {x y : Int} (h : narrowOp x = .ok y) : y = x ∧ inI64 x = true := checkRange_eq_ok h
theorem checkedSubOp128_eq {a b y : Int} (h : checkedSubOp128 a b = .ok y) : y = a - b := (checkRange_eq_ok h).1
theorem checkedAddOp128_eq {a b y : Int} (h : checkedAddOp128 a b = .ok y) : y = a + b := (checkRange_eq_ok h).1
theorem checkedMulOp128_eq {a b y : Int} (h : checkedMulOp128 a b = .ok y) : y = a * b := (checkRange_eq_ok h).1
theorem narrow64_eq {x y : Int} (h : narrow64 x = .ok y) : y = x ∧ inI64 x = true := checkRange_eq_ok h
theorem checkedAdd128_eq {a b y : Int} (h : checkedAdd128 a b = .ok y) : y = a + b := (checkRange_eq_ok h).1
theorem checkedMul128_eq {a b y : Int} (h : checkedMul128 a b = .ok y) : y = a * b := (checkRange_eq_ok h).1

def divCeilPosDen (num den : Int) : Except MathError Int :=
  if den ≤ 0 then .error (.invalidDomain "divisor must be positive")
  else if 0 ≤ num then do
    let adj ← checkedAdd128 num (den - 1)
    .ok (Int.tdiv adj den)
  else
    .ok (Int.tdiv num den)

def integerRoot (value : Int) : Except MathError Int :=
  if value < 0 then .error (.invalidDomain "integer_root of negative value")
  else .ok (Int.ofNat (Nat.sqrt value.toNat))

def integerRootI64 (value : Int) : Except OperatorError Int :=
  if value < 0 then .error (.outOfRange "integer_root of a negative value")
  else match integerRoot value with
    | .ok r => narrowOp r
    | .error (.invalidDomain msg) => .error (.outOfRange msg)
    | .error .overflow => .error .overflow

def integerRootCeil (value : Int) : Except MathError Int := do
  let r ← integerRoot value
  let sq ← checkedMul128 r r
  if sq < value then checkedAdd128 r 1 else .ok r

theorem sq_le_of_le {a b : Int} (ha : 0 ≤ a) (hab : a ≤ b) : a * a ≤ b * b :=
  Int.le_trans (Int.mul_le_mul_of_nonneg_left hab ha)
    (Int.mul_le_mul_of_nonneg_right hab (Int.le_trans ha hab))

theorem le_of_sq_le {a b : Int} (_ha : 0 ≤ a) (hb : 0 ≤ b) (hsq : a * a ≤ b * b) : a ≤ b := by
  by_cases h : a ≤ b
  · exact h
  · have hlt : b + 1 ≤ a := by omega
    have h1 : b * b ≤ b * (b + 1) := Int.mul_le_mul_of_nonneg_left (by omega) hb
    have h2 : (b + 1) * (b + 1) ≤ a * a := sq_le_of_le (by omega) hlt
    have h3 : b * (b + 1) < (b + 1) * (b + 1) := by
      have : (b + 1) * (b + 1) = b * (b + 1) + (b + 1) := by rw [Int.add_mul, Int.one_mul]
      omega
    omega

theorem integerRoot_spec {x r : Int} (h : integerRoot x = .ok r) :
    0 ≤ r ∧ r * r ≤ x ∧ x < (r + 1) * (r + 1) := by
  unfold integerRoot at h
  split at h
  · contradiction
  · injection h with hr; subst hr
    have hx : 0 ≤ x := by omega
    have hle := Nat.sqrt_le x.toNat
    have hlt := Nat.lt_succ_sqrt x.toNat
    have hxn : Int.ofNat x.toNat = x := Int.toNat_of_nonneg hx
    have h1 : Int.ofNat (Nat.sqrt x.toNat) * Int.ofNat (Nat.sqrt x.toNat) ≤ Int.ofNat x.toNat := by
      change (Nat.sqrt x.toNat : Int) * (Nat.sqrt x.toNat : Int) ≤ (x.toNat : Int)
      rw [← Int.natCast_mul]; exact Int.ofNat_le.mpr hle
    have h2 : Int.ofNat x.toNat < (Int.ofNat (Nat.sqrt x.toNat) + 1) * (Int.ofNat (Nat.sqrt x.toNat) + 1) := by
      change (x.toNat : Int) < ((Nat.sqrt x.toNat : Int) + 1) * ((Nat.sqrt x.toNat : Int) + 1)
      have h2' : (x.toNat : Int) < ((Nat.sqrt x.toNat + 1 : Nat) : Int) * ((Nat.sqrt x.toNat + 1 : Nat) : Int) := by
        rw [← Int.natCast_mul]; exact Int.ofNat_lt.mpr hlt
      simpa [Int.natCast_add] using h2'
    rw [hxn] at h1 h2
    exact ⟨Int.natCast_nonneg _, h1, h2⟩

theorem integerRoot_unique {x r s : Int} (_hx : 0 ≤ x) (hr : 0 ≤ r)
    (hs1 : r * r ≤ x) (hs2 : x < (r + 1) * (r + 1)) (heq : integerRoot x = .ok s) : s = r := by
  obtain ⟨hs0, h1, h2⟩ := integerRoot_spec heq
  by_cases hne : s = r
  · exact hne
  · cases Int.lt_or_gt_of_ne hne with
    | inl hlt =>
      have hm := sq_le_of_le (by omega) (show s + 1 ≤ r by omega)
      omega
    | inr hgt =>
      have hm := sq_le_of_le (by omega) (show r + 1 ≤ s by omega)
      omega

theorem integerRootCeil_spec {x r : Int} (h : integerRootCeil x = .ok r) :
    0 ≤ r ∧ x ≤ r * r := by
  unfold integerRootCeil at h
  obtain ⟨r0, hroot, h⟩ := except_bind_eq_ok h
  obtain ⟨hr0, _, hlt⟩ := integerRoot_spec hroot
  obtain ⟨sq, hmul, h⟩ := except_bind_eq_ok h
  obtain rfl := checkedMul128_eq hmul
  by_cases hlt' : r0 * r0 < x
  · simp only [hlt', ↓reduceIte] at h
    obtain rfl := checkedAdd128_eq h
    exact ⟨by omega, by omega⟩
  · simp only [hlt', ↓reduceIte, Except.ok.injEq] at h
    subst h
    exact ⟨hr0, by omega⟩

end Stochology
