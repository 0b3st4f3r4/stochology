import Stochology.Basic
import Stochology.ConeGraph
import Stochology.Diagnose
import Stochology.MathParaconsistentCodd

namespace Stochology

/-- Curried three-axis Leontief minimum matching `min a (min b c)`. -/
def min3I (a b c : Int) : Int := min a (min b c)

theorem min3I_eq_min3 (a b c : Int) : min3I a b c = min3 a b c := by
  unfold min3I min3
  omega

/-- The 7 orders outside `Cone(L35)` in the 35-order `G1` DAG (`L14, L18..L22, L25`). -/
def externalOrders35 : List OrderId :=
  [layer 14, layer 18, layer 19, layer 20, layer 21, layer 22, layer 25]

/-- The 4 terminal sink orders outside `Cone(L35)`. -/
def externalSinks35 : List OrderId :=
  [layer 20, layer 21, layer 22, layer 25]

theorem cone35_partition_28_plus_7 :
    (cone (layer 35)).length = 28 ∧ externalOrders35.length = 7 ∧
    (cone (layer 35)).length + externalOrders35.length = 35 ∧
    allOrders.filter (fun o => !(cone (layer 35)).contains o) = externalOrders35 := by decide

theorem externalSinks_subset_externalOrders {s : OrderId} (hs : s ∈ externalSinks35) :
    s ∈ externalOrders35 := by
  simp only [externalSinks35, externalOrders35, List.mem_cons] at hs ⊢
  rcases hs with rfl | rfl | rfl | rfl | h
  · exact Or.inr (Or.inr (Or.inr (Or.inl rfl)))
  · exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inl rfl))))
  · exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl rfl)))))
  · exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl rfl))))))
  · simp at h

theorem externalOrders35_j73_1hop_to_cone35 :
    externalOrders35.all (fun s => (cone (layer 35)).any (fun c => j73AdjOrder s c)) = true := by decide

/-- Cumulative Leontief minimum across all 35 orders (`L01`–`L35`). -/
def cumMin35 (m : OrderId → Int) : Int :=
  allOrders.foldl (fun acc o => min acc (m o)) (m (layer 35))

theorem foldl_min_le_elem {m : OrderId → Int} {x : OrderId} :
    ∀ (xs : List OrderId) (acc : Int), x ∈ xs →
      xs.foldl (fun a j => min a (m j)) acc ≤ m x
  | [], _, h => by simp at h
  | y :: ys, acc, h => by
    simp only [List.mem_cons] at h
    rcases h with rfl | hys
    · exact Int.le_trans (foldl_min_le_init m ys (min acc (m x))) (Int.min_le_right _ _)
    · exact foldl_min_le_elem ys (min acc (m y)) hys

theorem foldl_min_nonneg {m : OrderId → Int} (hm : ∀ o, 0 ≤ m o) :
    ∀ (xs : List OrderId) (acc : Int), 0 ≤ acc →
      0 ≤ xs.foldl (fun a j => min a (m j)) acc
  | [], _, hacc => hacc
  | y :: ys, acc, hacc => by
    apply foldl_min_nonneg hm ys
    have hy : 0 ≤ m y := hm y
    change 0 ≤ (if acc ≤ m y then acc else m y)
    split <;> omega

private theorem foldl_min_ge_const (m : OrderId → Int) (c : Int) :
    ∀ (xs : List OrderId) (acc : Int),
      c ≤ acc → (∀ x ∈ xs, c ≤ m x) →
      c ≤ xs.foldl (fun a j => min a (m j)) acc
  | [], _, hacc, _ => hacc
  | y :: ys, acc, hacc, hxs => by
    apply foldl_min_ge_const m c ys
    · have hy : c ≤ m y := hxs y (by simp)
      change c ≤ (if acc ≤ m y then acc else m y)
      split <;> omega
    · intro z hz
      exact hxs z (by simp [hz])

theorem cumMin35_le_coneH35 (m : OrderId → Int) :
    cumMin35 m ≤ coneH m (layer 35) := by
  unfold coneH
  apply foldl_min_ge_const m (cumMin35 m) (cone (layer 35)) (m (layer 35))
  · exact foldl_min_le_init m allOrders (m (layer 35))
  · intro x _
    exact foldl_min_le_elem allOrders (m (layer 35)) (List.mem_finRange x)

theorem cumMin35_external_order_collapse (epi vital gov : OrderId → Int)
    (hNonneg : ∀ o, 0 ≤ epi o ∧ 0 ≤ vital o ∧ 0 ≤ gov o)
    (hExt : ∃ s ∈ externalOrders35, epi s = 0 ∨ vital s = 0 ∨ gov s = 0) :
    let m := fun o => min3I (epi o) (vital o) (gov o)
    cumMin35 m ≤ coneH m (layer 35) ∧ cumMin35 m = 0 := by
  intro m
  have hm0 : ∀ o, 0 ≤ m o := by
    intro o; obtain ⟨he, hv, hg⟩ := hNonneg o
    dsimp [m, min3I]; omega
  refine ⟨cumMin35_le_coneH35 m, ?_⟩
  rcases hExt with ⟨s, _, hs⟩
  have hms : m s = 0 := by
    obtain ⟨he, hv, hg⟩ := hNonneg s
    dsimp [m, min3I]
    rcases hs with h | h | h <;> omega
  have hle : cumMin35 m ≤ m s := foldl_min_le_elem allOrders (m (layer 35)) (List.mem_finRange s)
  have hge : 0 ≤ cumMin35 m := foldl_min_nonneg hm0 allOrders (m (layer 35)) (hm0 (layer 35))
  omega

theorem cumMin35_le_coneH35_and_external_sink_collapse (epi vital gov : OrderId → Int)
    (hNonneg : ∀ o, 0 ≤ epi o ∧ 0 ≤ vital o ∧ 0 ≤ gov o)
    (hExtSink : ∃ s ∈ [layer 20, layer 21, layer 22, layer 25],
      epi s = 0 ∨ vital s = 0 ∨ gov s = 0) :
    let m := fun o => min3I (epi o) (vital o) (gov o)
    cumMin35 m ≤ coneH m (layer 35) ∧ cumMin35 m = 0 := by
  rcases hExtSink with ⟨s, hs, hcol⟩
  exact cumMin35_external_order_collapse epi vital gov hNonneg ⟨s, externalSinks_subset_externalOrders hs, hcol⟩

private theorem foldl_min_map_mono (f : Int → Int)
    (hf : ∀ a b : Int, a ≤ b → f a ≤ f b) (m : OrderId → Int) :
    ∀ (xs : List OrderId) (acc : Int),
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
    (hf : ∀ a b : Int, a ≤ b → f a ≤ f b) (m : OrderId → Int) (i : OrderId) :
    f (coneH m i) = coneH (fun j => f (m j)) i := by
  unfold coneH
  exact foldl_min_map_mono f hf m (cone i) (m i)

/-- Functorial contravariance of `coneH` along `G1Reach` arrows. -/
theorem coneH_g1Reach_contravariant (m : OrderId → Int) {j i : OrderId} (h : G1Reach j i) :
    coneH m i ≤ coneH m j :=
  coneH_monotone_cone m ((g1Reach_iff_mem_cone j i).mp h)

/-- Scale-aware per-order observation record for `ConeDiag`. -/
structure OrderMeasure where
  scale : ScaleKind
  epi : Option Int
  vital : Option Int
  gov : Option Int
  thetaBasin : Option Int
  absorbed : Bool
  deriving DecidableEq, Repr

/-- Per-order triadic collapse minimum respecting absorption (`vital` excluded when absorbed). -/
def OrderMeasure.triadFold (o : OrderMeasure) : Option Int :=
  if o.absorbed then foldScores [o.epi, o.gov] else foldScores [o.epi, o.vital, o.gov]

/-- Functorial cone diagnostic pair `(M_Leontief_cone, Theta_basin_cone)` over `Cone(i)`. -/
def ConeDiag (obs : OrderId → OrderMeasure) (i : OrderId) : Option Int × Option Int :=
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
theorem coneFunctor_mono {obs : OrderId → OrderMeasure} {j i : OrderId}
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
  have hMapNe : ∀ {c : List OrderId} {f : OrderId → Option Int}, c ≠ [] → c.map f ≠ [] := by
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
