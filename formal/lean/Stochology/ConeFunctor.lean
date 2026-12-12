import Stochology.ConeGraph
import Stochology.Diagnose
import Stochology.MathParaconsistentCodd

namespace Stochology

def min3I (a b c : Int) : Int :=
  min a (min b c)

theorem min3I_eq_min3 (a b c : Int) : min3I a b c = min3 a b c := by
  unfold min3I min3
  omega

/-- 11 quotient nodes external to `Cone(S7R5)` (`S1R3, S2R4, S3R3, S3R4, S3R5, S4R4, S4R5, S5R4, S6R4, S7R2, S7R4`). -/
def externalOrders35 : List QuotientId :=
  [layer 3, layer 9, layer 13, layer 14, layer 15, layer 19, layer 20, layer 24, layer 29, layer 32, layer 34]

/-- 7 terminal sinks external to `Cone(S7R5)`. -/
def externalSinks35 : List QuotientId :=
  [layer 3, layer 13, layer 19, layer 20, layer 24, layer 32, layer 34]

theorem cone35_partition_24_plus_11 :
    (cone (layer 35)).length = 24 ∧ externalOrders35.length = 11 ∧
    (cone (layer 35)).length + externalOrders35.length = 35 ∧
    allOrders.filter (fun o => !(cone (layer 35)).contains o) = externalOrders35 := by decide

theorem externalSinks_subset_externalOrders {s : QuotientId} (hs : s ∈ externalSinks35) :
    s ∈ externalOrders35 :=
  (by decide : ∀ x ∈ externalSinks35, x ∈ externalOrders35) s hs

/-- Every external quotient node receives at least one incoming `G1` arrow from inside `Cone(S7R5)`. -/
theorem externalOrders35_parent_in_cone35 :
    externalOrders35.all (fun s => (g1Parents s).any (fun p => (cone (layer 35)).contains p)) = true := by decide

def cumMin35 (m : QuotientId → Int) : Int :=
  allOrders.foldl (fun acc j => min acc (m j)) (m (layer 35))

private theorem foldl_min_le_elem (xs : List QuotientId) (init : Int) {x : QuotientId} (hx : x ∈ xs)
    {m : QuotientId → Int} :
    xs.foldl (fun acc j => min acc (m j)) init ≤ m x := by
  induction xs generalizing init with
  | nil => simp at hx
  | cons y ys ih =>
    simp only [List.mem_cons] at hx
    rcases hx with rfl | hys
    · exact Int.le_trans (foldl_min_le_init m ys (min init (m x))) (by omega)
    · exact ih (min init (m y)) hys

private theorem foldl_min_nonneg {m : QuotientId → Int} (hm : ∀ o, 0 ≤ m o)
    (xs : List QuotientId) (init : Int) (hi : 0 ≤ init) :
    0 ≤ xs.foldl (fun acc j => min acc (m j)) init := by
  induction xs generalizing init with
  | nil => exact hi
  | cons y ys ih => exact ih (min init (m y)) (by have := hm y; omega)

private theorem foldl_min_ge_const (m : QuotientId → Int) (c : Int)
    (xs : List QuotientId) (init : Int)
    (hi : c ≤ init) (hxs : ∀ x ∈ xs, c ≤ m x) :
    c ≤ xs.foldl (fun acc j => min acc (m j)) init := by
  induction xs generalizing init with
  | nil => exact hi
  | cons y ys ih =>
    have hy : c ≤ m y := hxs y (by simp)
    exact ih (min init (m y)) (by omega) (fun z hz => hxs z (by simp [hz]))

theorem cumMin35_le_coneH35 (m : QuotientId → Int) :
    cumMin35 m ≤ coneH m (layer 35) := by
  unfold coneH
  apply foldl_min_ge_const m (cumMin35 m) (cone (layer 35)) (m (layer 35))
  · unfold cumMin35
    exact foldl_min_le_init m allOrders (m (layer 35))
  · intro x _
    unfold cumMin35
    exact foldl_min_le_elem allOrders (m (layer 35)) (List.mem_finRange x)

theorem cumMin35_external_order_collapse (epi vital gov : QuotientId → Int)
    (hNonneg : ∀ o, 0 ≤ epi o ∧ 0 ≤ vital o ∧ 0 ≤ gov o)
    (hExt : ∃ s ∈ externalOrders35, epi s = 0 ∨ vital s = 0 ∨ gov s = 0) :
    let m := fun o => min3I (epi o) (vital o) (gov o)
    cumMin35 m ≤ coneH m (layer 35) ∧ cumMin35 m = 0 := by
  intro m
  rcases hExt with ⟨s, _, hs⟩
  have hm0 : ∀ o, 0 ≤ m o := fun o => by
    obtain ⟨he, hv, hg⟩ := hNonneg o
    change 0 ≤ min3I (epi o) (vital o) (gov o)
    unfold min3I; omega
  have hms : m s = 0 := by
    obtain ⟨he, hv, hg⟩ := hNonneg s
    change min3I (epi s) (vital s) (gov s) = 0
    unfold min3I
    rcases hs with h | h | h <;> omega
  refine ⟨cumMin35_le_coneH35 m, ?_⟩
  have hle : cumMin35 m ≤ m s := foldl_min_le_elem allOrders (m (layer 35)) (List.mem_finRange s)
  have hge : 0 ≤ cumMin35 m := foldl_min_nonneg hm0 allOrders (m (layer 35)) (hm0 (layer 35))
  omega

theorem cumMin35_le_coneH35_and_external_sink_collapse (epi vital gov : QuotientId → Int)
    (hNonneg : ∀ o, 0 ≤ epi o ∧ 0 ≤ vital o ∧ 0 ≤ gov o)
    (hExtSink : ∃ s ∈ externalSinks35, epi s = 0 ∨ vital s = 0 ∨ gov s = 0) :
    let m := fun o => min3I (epi o) (vital o) (gov o)
    cumMin35 m ≤ coneH m (layer 35) ∧ cumMin35 m = 0 := by
  rcases hExtSink with ⟨s, hs, hcol⟩
  exact cumMin35_external_order_collapse epi vital gov hNonneg ⟨s, externalSinks_subset_externalOrders hs, hcol⟩

private theorem foldl_min_map_mono (f : Int → Int)
    (hf : ∀ a b : Int, a ≤ b → f a ≤ f b) (m : QuotientId → Int) :
    ∀ (xs : List QuotientId) (acc : Int),
      f (xs.foldl (fun a j => min a (m j)) acc) =
        xs.foldl (fun a j => min a (f (m j))) (f acc)
  | [], _ => rfl
  | y :: ys, acc => by
    have hmin : f (min acc (m y)) = min (f acc) (f (m y)) := by
      by_cases h : acc ≤ m y
      · have h1 := hf acc (m y) h
        have hEq : min acc (m y) = acc := by change (if acc ≤ m y then acc else m y) = acc; simp [h]
        have hEq2 : min (f acc) (f (m y)) = f acc := by
          change (if f acc ≤ f (m y) then f acc else f (m y)) = f acc; simp [h1]
        rw [hEq, hEq2]
      · have hle : m y ≤ acc := by omega
        have h1 := hf (m y) acc hle
        have hEq : min acc (m y) = m y := by change (if acc ≤ m y then acc else m y) = m y; simp [h]
        have hEq2 : min (f acc) (f (m y)) = f (m y) := by
          change (if f acc ≤ f (m y) then f acc else f (m y)) = f (m y)
          split <;> omega
        rw [hEq, hEq2]
    simpa [List.foldl_cons, hmin] using foldl_min_map_mono f hf m ys (min acc (m y))

/-- Functorial naturality of `coneH` under any monotone order-preserving map. -/
theorem coneH_ordinal_homomorphism (f : Int → Int)
    (hf : ∀ a b : Int, a ≤ b → f a ≤ f b) (m : QuotientId → Int) (i : QuotientId) :
    f (coneH m i) = coneH (fun j => f (m j)) i := by
  unfold coneH
  exact foldl_min_map_mono f hf m (cone i) (m i)

/-- Functorial contravariance of `coneH` along `G1Reach` arrows. -/
theorem coneH_g1Reach_contravariant (m : QuotientId → Int) {j i : QuotientId} (h : G1Reach j i) :
    coneH m i ≤ coneH m j :=
  coneH_monotone_cone m ((g1Reach_iff_mem_cone j i).mp h)

/-- Scale-aware per-quotient observation record for `ConeDiag`. -/
structure OrderMeasure where
  scale : ScaleKind
  epi : Option Int
  vital : Option Int
  gov : Option Int
  thetaBasin : Option Int
  absorbed : Bool
  deriving DecidableEq, Repr

/-- Per-quotient triadic collapse minimum respecting absorption (`vital` excluded when absorbed). -/
def OrderMeasure.triadFold (o : OrderMeasure) : Option Int :=
  if o.absorbed then foldScores [o.epi, o.gov] else foldScores [o.epi, o.vital, o.gov]

/-- Functorial cone diagnostic pair `(M_Leontief_cone, Theta_basin_cone)` over `Cone(Q_i)`. -/
def ConeDiag (obs : QuotientId → OrderMeasure) (i : QuotientId) : Option Int × Option Int :=
  let c := cone i
  (foldScores (c.map (fun j => (obs j).triadFold)),
   foldScores (c.map (fun j => (obs j).thetaBasin)))

private theorem foldScores_eq_some_of_all {xs : List (Option Int)}
    (hne : xs ≠ []) (hall : ∀ x ∈ xs, x.isSome = true) :
    ∃ v, foldScores xs = some v := by
  induction xs with
  | nil => contradiction
  | cons x rest ih =>
    cases x with
    | none => simp at hall
    | some a =>
      cases rest with
      | nil => exact ⟨a, rfl⟩
      | cons y ys =>
        obtain ⟨v, hv⟩ := ih (by simp) (fun z hz => hall z (by simp [hz]))
        exact ⟨min a v, by simp [foldScores, hv]⟩

private theorem foldScores_le_mem {xs : List (Option Int)} {v a : Int}
    (hfold : foldScores xs = some v) (hmem : some a ∈ xs) : v ≤ a := by
  induction xs generalizing v with
  | nil => simp at hmem
  | cons x rest ih =>
    cases x with
    | none => simp [foldScores] at hfold
    | some b =>
      cases rest with
      | nil =>
        simp only [foldScores, Option.some.injEq] at hfold
        rcases List.mem_cons.mp hmem with h1 | hrest
        · injection h1 with h1'; omega
        · simp at hrest
      | cons y ys =>
        simp only [foldScores] at hfold
        cases hr : foldScores (y :: ys) with
        | none => simp [hr] at hfold
        | some w =>
          simp only [hr, Option.map_some, Option.some.injEq] at hfold
          rcases List.mem_cons.mp hmem with h1 | hrest
          · injection h1 with h1'; omega
          · have hw := ih hr hrest
            omega

private theorem foldScores_subset_le {xs ys : List (Option Int)} {vi vj : Int}
    (hsub : ∀ x ∈ ys, x ∈ xs)
    (hxi : foldScores xs = some vi) (hyj : foldScores ys = some vj) :
    vi ≤ vj := by
  induction ys generalizing vj with
  | nil => simp [foldScores] at hyj
  | cons y rest ih =>
    cases y with
    | none => simp [foldScores] at hyj
    | some b =>
      cases rest with
      | nil =>
        simp only [foldScores, Option.some.injEq] at hyj
        subst hyj
        exact foldScores_le_mem hxi (hsub (some b) (by simp))
      | cons z zs =>
        simp only [foldScores] at hyj
        cases hr : foldScores (z :: zs) with
        | none => simp [hr] at hyj
        | some w =>
          simp only [hr, Option.map_some, Option.some.injEq] at hyj
          have h1 : vi ≤ b := foldScores_le_mem hxi (hsub (some b) (by simp))
          have h2 : vi ≤ w := ih (fun u hu => hsub u (by simp [hu])) hr
          omega

/-- Cone functor monotonicity: along any `G1Reach j i` path, complete readings yield `ConeDiag obs i ≤ ConeDiag obs j`. -/
theorem coneFunctor_mono {obs : QuotientId → OrderMeasure} {j i : QuotientId}
    (h : G1Reach j i)
    (hOk : ∀ k ∈ cone i, (obs k).epi.isSome ∧ (obs k).gov.isSome ∧
      ((obs k).absorbed = false → (obs k).vital.isSome) ∧ (obs k).thetaBasin.isSome) :
    ∃ mi mj ti tj,
      ConeDiag obs i = (some mi, some ti) ∧
      ConeDiag obs j = (some mj, some tj) ∧
      mi ≤ mj ∧ ti ≤ tj := by
  have hjMem : j ∈ cone i := (g1Reach_iff_mem_cone j i).mp h
  have hSub : ∀ k ∈ cone j, k ∈ cone i := fun k hk => cone_trans hjMem hk
  have hTriad : ∀ k ∈ cone i, (obs k).triadFold.isSome = true := by
    intro k hk
    obtain ⟨he, hg, hv, _⟩ := hOk k hk
    rcases heq : (obs k).epi with _ | ev <;> simp [heq] at he
    rcases hgq : (obs k).gov with _ | gv <;> simp [hgq] at hg
    unfold OrderMeasure.triadFold
    cases hab : (obs k).absorbed
    · have hv' := hv hab
      rcases hvq : (obs k).vital with _ | vv
      · simp [hvq] at hv'
      · simp only [Bool.false_eq_true, ↓reduceIte, heq, hgq, foldScores, Option.map_some, Option.isSome_some]
    · simp only [↓reduceIte, heq, hgq, foldScores, Option.map_some, Option.isSome_some]
  have hiNe : cone i ≠ [] := fun he => by have := mem_cone_self i; rw [he] at this; simp at this
  have hjNe : cone j ≠ [] := fun he => by have := mem_cone_self j; rw [he] at this; simp at this
  have hMapNe : ∀ {c : List QuotientId} {f : QuotientId → Option Int}, c ≠ [] → c.map f ≠ [] := by
    intro c f hne hm; cases c with | nil => exact hne rfl | cons _ _ => simp at hm
  obtain ⟨mi, hmi⟩ := foldScores_eq_some_of_all (hMapNe hiNe)
    (fun x hx => by rcases List.mem_map.mp hx with ⟨k, hk, rfl⟩; exact hTriad k hk)
  obtain ⟨mj, hmj⟩ := foldScores_eq_some_of_all (hMapNe hjNe)
    (fun x hx => by rcases List.mem_map.mp hx with ⟨k, hk, rfl⟩; exact hTriad k (hSub k hk))
  obtain ⟨ti, hti⟩ := foldScores_eq_some_of_all (hMapNe hiNe)
    (fun x hx => by rcases List.mem_map.mp hx with ⟨k, hk, rfl⟩; exact (hOk k hk).2.2.2)
  obtain ⟨tj, htj⟩ := foldScores_eq_some_of_all (hMapNe hjNe)
    (fun x hx => by rcases List.mem_map.mp hx with ⟨k, hk, rfl⟩; exact (hOk k (hSub k hk)).2.2.2)
  refine ⟨mi, mj, ti, tj, ?_, ?_, ?_, ?_⟩
  · simp [ConeDiag, hmi, hti]
  · simp [ConeDiag, hmj, htj]
  · exact foldScores_subset_le (fun x hx => by rcases List.mem_map.mp hx with ⟨k, hk, rfl⟩; exact List.mem_map.mpr ⟨k, hSub k hk, rfl⟩) hmi hmj
  · exact foldScores_subset_le (fun x hx => by rcases List.mem_map.mp hx with ⟨k, hk, rfl⟩; exact List.mem_map.mpr ⟨k, hSub k hk, rfl⟩) hti htj

end Stochology
