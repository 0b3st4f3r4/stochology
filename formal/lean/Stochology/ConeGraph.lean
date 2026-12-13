import Stochology.ConeGraphData

namespace Stochology

/-- Literal ancestor cone table matching `coneTable`, proved equal once by `coneTable_eq_lit`. -/
def coneTableLit : List (List QuotientId) :=
  [ [layer 1]
  , [layer 1, layer 2]
  , [layer 1, layer 3]
  , [layer 1, layer 4]
  , [layer 1, layer 5]
  , [layer 1, layer 4, layer 6]
  , [layer 1, layer 2, layer 4, layer 6, layer 7]
  , [layer 1, layer 4, layer 6, layer 8]
  , [layer 1, layer 4, layer 6, layer 9]
  , [layer 1, layer 4, layer 5, layer 6, layer 10]
  , [layer 1, layer 4, layer 6, layer 11]
  , [layer 1, layer 2, layer 4, layer 6, layer 7, layer 11, layer 12]
  , [layer 1, layer 4, layer 6, layer 8, layer 11, layer 13]
  , [layer 1, layer 4, layer 6, layer 11, layer 14]
  , [layer 1, layer 4, layer 5, layer 6, layer 10, layer 11, layer 15]
  , [layer 1, layer 4, layer 6, layer 11, layer 16]
  , [layer 1, layer 4, layer 6, layer 11, layer 16, layer 17]
  , [layer 1, layer 4, layer 5, layer 6, layer 10, layer 11, layer 16, layer 17, layer 18]
  , [layer 1, layer 4, layer 6, layer 11, layer 16, layer 17, layer 19]
  , [layer 1, layer 4, layer 5, layer 6, layer 10, layer 11, layer 15, layer 16, layer 20]
  , [layer 1, layer 2, layer 4, layer 6, layer 7, layer 11, layer 12, layer 21]
  , [layer 1, layer 2, layer 4, layer 5, layer 6, layer 7, layer 10, layer 11, layer 12, layer 21, layer 22]
  , [layer 1, layer 2, layer 4, layer 5, layer 6, layer 7, layer 10, layer 11, layer 12, layer 16, layer 17, layer 18, layer 21, layer 22, layer 23]
  , [layer 1, layer 2, layer 4, layer 6, layer 7, layer 9, layer 11, layer 12, layer 16, layer 21, layer 24]
  , [layer 1, layer 2, layer 4, layer 5, layer 6, layer 7, layer 10, layer 11, layer 12, layer 21, layer 22, layer 25]
  , [layer 1, layer 2, layer 4, layer 6, layer 7, layer 11, layer 12, layer 21, layer 26]
  , [layer 1, layer 2, layer 4, layer 5, layer 6, layer 7, layer 10, layer 11, layer 12, layer 21, layer 26, layer 27]
  , [layer 1, layer 2, layer 4, layer 5, layer 6, layer 7, layer 8, layer 10, layer 11, layer 12, layer 21, layer 26, layer 27, layer 28]
  , [layer 1, layer 2, layer 4, layer 6, layer 7, layer 9, layer 11, layer 12, layer 21, layer 26, layer 29]
  , [layer 1, layer 2, layer 4, layer 5, layer 6, layer 7, layer 10, layer 11, layer 12, layer 21, layer 22, layer 25, layer 26, layer 30]
  , [layer 1, layer 2, layer 4, layer 6, layer 7, layer 11, layer 12, layer 16, layer 17, layer 21, layer 26, layer 31]
  , [layer 1, layer 2, layer 4, layer 6, layer 7, layer 11, layer 12, layer 14, layer 16, layer 17, layer 21, layer 26, layer 31, layer 32]
  , [layer 1, layer 2, layer 4, layer 5, layer 6, layer 7, layer 8, layer 10, layer 11, layer 12, layer 16, layer 17, layer 18, layer 21, layer 22, layer 23, layer 26, layer 27, layer 28, layer 31, layer 33]
  , [layer 1, layer 2, layer 4, layer 6, layer 7, layer 8, layer 9, layer 11, layer 12, layer 16, layer 17, layer 21, layer 26, layer 29, layer 31, layer 34]
  , [layer 1, layer 2, layer 4, layer 5, layer 6, layer 7, layer 8, layer 10, layer 11, layer 12, layer 16, layer 17, layer 18, layer 21, layer 22, layer 23, layer 25, layer 26, layer 27, layer 28, layer 30, layer 31, layer 33, layer 35]
  ]

theorem coneTable_eq_lit : coneTable = coneTableLit := by decide

theorem cone_eq_lit (q : QuotientId) : cone q = coneTableLit[q.val]?.getD [q] := by
  simp only [cone, coneTable_eq_lit]

theorem cone_layer1 : cone (layer 1) = [layer 1] := by
  rw [cone_eq_lit]; rfl

theorem cone_layer35 :
    cone (layer 35) =
      [layer 1, layer 2, layer 4, layer 5, layer 6, layer 7, layer 8, layer 10, layer 11, layer 12,
        layer 16, layer 17, layer 18, layer 21, layer 22, layer 23, layer 25, layer 26, layer 27,
        layer 28, layer 30, layer 31, layer 33, layer 35] := by
  rw [cone_eq_lit]; rfl

theorem g1_edges_count : g1Edges.length = 83 ∧ g1Edges.Nodup := by
  decide

theorem g1_acyclic_order : ∀ e ∈ g1Edges, e.1 < e.2 := by decide

/-- Positive-length directed path relation on `g1Edges`. -/
inductive G1Path : QuotientId → QuotientId → Prop where
  | single {u v : QuotientId} : (u, v) ∈ g1Edges → G1Path u v
  | step {u v w : QuotientId} : (u, v) ∈ g1Edges → G1Path v w → G1Path u w

theorem g1_path_lt {u v : QuotientId} (h : G1Path u v) : u < v := by
  induction h with
  | single he => exact g1_acyclic_order _ he
  | step he _ ih => exact Fin.lt_trans (g1_acyclic_order _ he) ih

theorem g1_no_cycles (u : QuotientId) : ¬ G1Path u u :=
  fun h => Nat.lt_irrefl u.val (g1_path_lt h)

/-- Reflexive transitive reachability in `G1`. -/
inductive G1Reach : QuotientId → QuotientId → Prop where
  | refl (u : QuotientId) : G1Reach u u
  | step {u v w : QuotientId} : G1Reach u v → (v, w) ∈ g1Edges → G1Reach u w

def g1Sinks : List QuotientId :=
  allOrders.filter (fun q => (g1Children q).isEmpty)

theorem g1_topology_invariants :
    g1Edges.length = 83 ∧
    (allOrders.filter (fun q => (g1Parents q).isEmpty)) = [layer 1] ∧
    g1Sinks = [layer 3, layer 13, layer 19, layer 20, layer 24, layer 32, layer 34, layer 35] ∧
    g1Sinks.length = 8 ∧
    (cone (layer 1)).length = 1 ∧
    (cone (layer 31)).length = 12 ∧
    (cone (layer 35)).length = 24 := by
  simp only [cone_eq_lit]
  decide

theorem mem_cone_self (i : QuotientId) : i ∈ cone i := by
  have h : allOrders.all (fun o => (cone o).contains o) = true := by
    simp only [cone_eq_lit]; decide
  have hi : i ∈ allOrders := List.mem_finRange i
  have := List.all_eq_true.mp h i hi
  exact List.contains_iff_mem.mp this

theorem cone_edge_closed {u v x : QuotientId} (he : (u, v) ∈ g1Edges) (hx : x ∈ cone u) :
    x ∈ cone v := by
  have h : g1Edges.all (fun e => (cone e.1).all (fun z => (cone e.2).contains z)) = true := by
    simp only [cone_eq_lit]; decide
  have he' := List.all_eq_true.mp h (u, v) he
  have hx' := List.all_eq_true.mp he' x hx
  exact List.contains_iff_mem.mp hx'

private theorem g1Reach_mem_cone {j i : QuotientId} (h : G1Reach j i) : j ∈ cone i := by
  induction h with
  | refl => exact mem_cone_self _
  | step _ he ih => exact cone_edge_closed he ih

private theorem mem_cone_g1Reach : ∀ {n : Nat} {i j : QuotientId},
    i.val ≤ n → j ∈ cone i → G1Reach j i
  | 0, i, j, hi, hj => by
    have hi0 : i = layer 1 := Fin.ext (Nat.eq_zero_of_le_zero hi)
    subst hi0
    have hj0 : j ∈ [layer 1] := by
      change j ∈ cone (layer 1) at hj
      simpa [cone_layer1] using hj
    have hEq : j = layer 1 := by simpa using hj0
    subst hEq
    exact G1Reach.refl _
  | n + 1, i, j, hi, hj => by
    by_cases hEq : j = i
    · subst hEq; exact G1Reach.refl _
    · have hex : ∃ p ∈ g1Parents i, j ∈ cone p := by
        have hall : allOrders.all (fun o =>
            (cone o).all (fun z => z == o || (g1Parents o).any (fun p => (cone p).contains z))) = true := by
          simp only [cone_eq_lit]; decide
        have hiOrd := List.all_eq_true.mp hall i (List.mem_finRange i)
        have hjOrd := List.all_eq_true.mp hiOrd j hj
        have hne : (j == i) = false := beq_false_of_ne hEq
        simp only [hne, Bool.false_or, List.any_eq_true] at hjOrd
        rcases hjOrd with ⟨p, hp, hzp⟩
        exact ⟨p, hp, List.contains_iff_mem.mp hzp⟩
      rcases hex with ⟨p, hp, hzp⟩
      have hEdge : (p, i) ∈ g1Edges := by
        have hall : ∀ o ∈ allOrders, ∀ q ∈ g1Parents o, (q, o) ∈ g1Edges := by decide
        exact hall i (List.mem_finRange i) p hp
      have hlt : p.val < i.val := g1_acyclic_order _ hEdge
      exact G1Reach.step (mem_cone_g1Reach (n := n) (by omega) hzp) hEdge

theorem cone_trans {k j i : QuotientId} (hj : j ∈ cone i) (hk : k ∈ cone j) :
    k ∈ cone i :=
  g1Reach_mem_cone (by
    have h1 := mem_cone_g1Reach (n := 34) (Nat.le_of_lt_succ i.isLt) hj
    have h2 := mem_cone_g1Reach (n := 34) (Nat.le_of_lt_succ j.isLt) hk
    clear hj hk
    induction h1 with
    | refl => exact h2
    | step _ he ih => exact G1Reach.step ih he)

theorem g1Reach_iff_mem_cone (j i : QuotientId) : G1Reach j i ↔ j ∈ cone i :=
  ⟨g1Reach_mem_cone, fun hj => mem_cone_g1Reach (Nat.le_of_lt_succ i.isLt) hj⟩

theorem zero_axis_upstream_inheritance (q : QuotientId) (a : Axis)
    (ha : a ∈ allAxes) (hzero : quotientHasAxis a q = false) :
    ∃ anc ∈ cone q, anc ≠ q ∧ quotientHasAxis a anc = true := by
  have hall : (allOrders.all fun x => allAxes.all fun ax =>
      quotientHasAxis ax x || (cone x).any (fun anc => anc != x && quotientHasAxis ax anc)) = true := by
    simp only [cone_eq_lit]; decide
  have h1 := List.all_eq_true.mp hall q (List.mem_finRange q)
  have h2 := List.all_eq_true.mp h1 a ha
  simp only [hzero, Bool.false_or, List.any_eq_true] at h2
  rcases h2 with ⟨anc, hmem, hand⟩
  simp only [Bool.and_eq_true, bne_iff_ne] at hand
  exact ⟨anc, hmem, hand.1, hand.2⟩

theorem coneH_le (m : QuotientId → Int) {i j : QuotientId} (hj : j ∈ cone i) :
    coneH m i ≤ m j :=
  foldl_min_le_mem m (cone i) (m i) hj

theorem coneH_monotone_cone (m : QuotientId → Int) {i j : QuotientId}
    (hji : j ∈ cone i) : coneH m i ≤ coneH m j := by
  unfold coneH
  apply foldl_min_ge_of_all m (coneH m i) (cone j)
  · exact coneH_le m hji
  · intro x hx
    exact coneH_le m (cone_trans hji hx)

theorem coneH_zero_of_basal_zero (m : QuotientId → Int)
    (hNonneg : ∀ k, 0 ≤ m k) (hRoot : m (layer 1) = 0) (i : QuotientId) :
    coneH m i = 0 := by
  have h0Mem : layer 1 ∈ cone i := by
    have h : allOrders.all (fun o => (cone o).contains (layer 1)) = true := by
      simp only [cone_eq_lit]; decide
    exact List.contains_iff_mem.mp (List.all_eq_true.mp h i (List.mem_finRange i))
  have hle : coneH m i ≤ 0 := hRoot ▸ coneH_le m h0Mem
  have hge : 0 ≤ coneH m i := foldl_min_ge_of_all m 0 (cone i) (m i) (hNonneg i) (fun k _ => hNonneg k)
  omega

theorem coneH_leontief_collapse (epi vital gov : QuotientId → Int) (i : QuotientId)
    (hCol : ∃ j ∈ cone i, epi j < 0 ∨ vital j < 0 ∨ gov j < 0) :
    let m := fun o => min3 (epi o) (vital o) (gov o)
    coneH m i < 0 := by
  rcases hCol with ⟨j, hj, hbad⟩
  have hlt : min3 (epi j) (vital j) (gov j) < 0 :=
    (non_compensatory_leontief_iff (epi j) (vital j) (gov j) 0).mpr hbad
  have hle := coneH_le (fun o => min3 (epi o) (vital o) (gov o)) hj
  omega

end Stochology
