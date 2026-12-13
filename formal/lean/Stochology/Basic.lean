namespace Stochology

inductive Axis | epi | vital | gov deriving DecidableEq, Repr
inductive Site | t1 | t2 | t3 | t4 | t5 | t6 | t7 deriving DecidableEq, Repr
inductive PropId | p1 | p2 | p3 deriving DecidableEq, Repr
inductive Reason | skeleton | axial | marginMissing | budget | reopen deriving DecidableEq, Repr
inductive Verdict
  | interior
  | boundary (s : Site) (m : Int)
  | collapse (p : PropId) (s : Site) (step : Nat)
  | unparsable (r : Reason)
  deriving DecidableEq, Repr
inductive Out | err (code : Int) | ok (v : Verdict) deriving DecidableEq, Repr

def Site.axis : Site → Axis
  | .t1 | .t2 | .t3 => .epi
  | .t4 | .t5 => .vital
  | .t6 | .t7 => .gov

def PropId.axis : PropId → Axis
  | .p1 => .epi | .p2 => .vital | .p3 => .gov

def maxAbs : Int := 1000000000
def scale : Int := 1000000
def min3 (a b c : Int) : Int := if a ≤ b then (if a ≤ c then a else c) else (if b ≤ c then b else c)

def inBounds (q : Int) : Bool := q ≤ maxAbs && q ≥ -maxAbs
def inScale : Option Int → Bool
  | none => true
  | some v => 0 ≤ v && v ≤ scale

def foldList : List Int → Option Int
  | [] => none
  | x :: xs => some (xs.foldl min x)

theorem non_compensatory_leontief_iff (e v g τ : Int) :
    min3 e v g < τ ↔ e < τ ∨ v < τ ∨ g < τ := by
  unfold min3
  omega

theorem leontief_non_compensatory_immunity (e v g τ δ₁ δ₂ : Int)
    (_h₁ : 0 ≤ δ₁) (_h₂ : 0 ≤ δ₂) :
    (e < τ → min3 e (v + δ₁) (g + δ₂) < τ) ∧
    (v < τ → min3 (e + δ₁) v (g + δ₂) < τ) ∧
    (g < τ → min3 (e + δ₁) (v + δ₂) g < τ) := by
  unfold min3
  omega

theorem min3_eq_min (a b c : Int) : min3 a b c = min a (min b c) := by
  unfold min3; omega

theorem int_min_map_mono (f : Int → Int) (hf : ∀ a b : Int, a ≤ b → f a ≤ f b) (a b : Int) :
    f (min a b) = min (f a) (f b) := by
  by_cases h : a ≤ b
  · have h1 := hf a b h
    change f (if a ≤ b then a else b) = if f a ≤ f b then f a else f b
    simp [h, h1]
  · have h1 := hf b a (by omega)
    change f (if a ≤ b then a else b) = if f a ≤ f b then f a else f b
    simp only [h, ↓reduceIte]; split <;> omega

theorem leontief_ordinal_invariance (f : Int → Int)
    (hf : ∀ a b : Int, a ≤ b → f a ≤ f b) (e v g : Int) :
    f (min3 e v g) = min3 (f e) (f v) (f g) := by
  simp only [min3_eq_min, int_min_map_mono f hf]

theorem foldl_min_le_init {α : Type} (m : α → Int) :
    ∀ (xs : List α) (init : Int),
      xs.foldl (fun acc j => min acc (m j)) init ≤ init
  | [], _ => Int.le_refl _
  | x :: xs, init =>
    have hstep : min init (m x) ≤ init := by omega
    Int.le_trans (foldl_min_le_init m xs (min init (m x))) hstep

theorem foldl_min_le_mem {α : Type} (m : α → Int) :
    ∀ (xs : List α) (init : Int) {x : α}, x ∈ xs →
      xs.foldl (fun acc j => min acc (m j)) init ≤ m x
  | [], _, _, hx => by simp at hx
  | y :: ys, init, x, hx => by
    simp only [List.mem_cons] at hx
    rcases hx with rfl | hys
    · exact Int.le_trans (foldl_min_le_init m ys (min init (m x))) (by omega)
    · exact foldl_min_le_mem m ys (min init (m y)) hys

theorem foldl_min_ge_of_all {α : Type} (m : α → Int) (bound : Int) :
    ∀ (xs : List α) (init : Int),
      bound ≤ init → (∀ x ∈ xs, bound ≤ m x) →
      bound ≤ xs.foldl (fun acc j => min acc (m j)) init
  | [], _, hi, _ => hi
  | y :: ys, init, hi, hall => by
    have hy : bound ≤ m y := hall y (by simp)
    exact foldl_min_ge_of_all m bound ys (min init (m y)) (by omega)
      (fun z hz => hall z (by simp [hz]))

theorem foldList_le_mem {xs : List Int} {m x : Int}
    (hfold : foldList xs = some m) (hx : x ∈ xs) : m ≤ x := by
  cases xs with
  | nil => simp at hx
  | cons hd tl =>
    simp only [foldList, Option.some.injEq] at hfold
    rw [← hfold]
    simp only [List.mem_cons] at hx
    rcases hx with rfl | htl
    · exact foldl_min_le_init id tl x
    · exact foldl_min_le_mem id tl hd htl

private theorem foldl_min_mem_or_init {xs : List Int} {init : Int} :
    xs.foldl min init = init ∨ xs.foldl min init ∈ xs := by
  induction xs generalizing init with
  | nil => exact Or.inl rfl
  | cons y ys ih =>
    simp only [List.foldl_cons]
    rcases ih (init := min init y) with h | h
    · rw [h]; by_cases hle : init ≤ y
      · left; omega
      · right; rw [show min init y = y by omega]; exact List.mem_cons_self
    · right; exact List.mem_cons_of_mem _ h

theorem foldList_mem {xs : List Int} {m : Int} (h : foldList xs = some m) : m ∈ xs := by
  cases xs with
  | nil => simp [foldList] at h
  | cons hd tl =>
    simp only [foldList, Option.some.injEq] at h
    rw [← h]
    rcases foldl_min_mem_or_init (xs := tl) (init := hd) with h0 | hmem
    · rw [h0]; exact List.mem_cons_self
    · exact List.mem_cons_of_mem _ hmem

theorem foldList_perm {xs ys : List Int} (h : xs.Perm ys) : foldList xs = foldList ys := by
  cases xs with
  | nil => rw [h.symm.eq_nil]
  | cons x xs =>
    cases hys : ys with
    | nil => have := h.length_eq; simp [hys] at this
    | cons y ys =>
      have hx : foldList (x :: xs) = some (xs.foldl min x) := rfl
      have hy : foldList (y :: ys) = some (ys.foldl min y) := rfl
      have hm1 := foldList_mem hx
      have hm2 := foldList_mem hy
      rw [← hys] at hm2
      have h12 : ys.foldl min y ≤ xs.foldl min x := foldList_le_mem hy (hys ▸ h.subset hm1)
      have h21 : xs.foldl min x ≤ ys.foldl min y := foldList_le_mem hx (h.symm.subset hm2)
      simp only [hx, hy, Option.some.injEq]; omega

end Stochology
