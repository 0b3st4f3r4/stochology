import Stochology.VectorsStep
import Stochology.VectorsAcceptDiag

namespace Stochology

/-- Complete 60-record normative fixture from `crates/stoch-core/vectors.kv`. -/
def allVectors : List VectorRow :=
  stepVectors ++ sealVectors ++ acceptVectors ++ diagnoseVectors

theorem allVectors_count : allVectors.length = 60 := by decide

theorem allVectors_fn_counts :
    (allVectors.filter (·.fn == 0)).length = 28 ∧
    (allVectors.filter (·.fn == 1)).length = 21 ∧
    (allVectors.filter (·.fn == 2)).length = 7 ∧
    (allVectors.filter (·.fn == 3)).length = 4 := by
  decide

private def strAdjLt : List String → Bool
  | [] => true
  | [_] => true
  | x :: y :: rest => decide (x < y) && strAdjLt (y :: rest)

private theorem strAdjLt_head :
    ∀ {x : String} {xs : List String}, strAdjLt (x :: xs) = true → ∀ y ∈ xs, x < y
  | _, [], _, _, hy => by cases hy
  | x, z :: rest, h, y, hy => by
    simp only [strAdjLt, Bool.and_eq_true, decide_eq_true_eq] at h
    rcases List.mem_cons.mp hy with rfl | hy'
    · exact h.1
    · exact Std.lt_trans h.1 (strAdjLt_head h.2 y hy')

private theorem nodup_of_strAdjLt :
    ∀ {xs : List String}, strAdjLt xs = true → xs.Nodup
  | [], _ => List.nodup_nil
  | x :: xs, h => by
    have hmem : x ∉ xs := fun hx => Std.lt_irrefl (strAdjLt_head h x hx)
    have htail : strAdjLt xs = true := match xs, h with
      | [], _ => rfl
      | _ :: _, h => ((Bool.and_eq_true _ _).mp h).2
    exact List.nodup_cons.mpr ⟨hmem, nodup_of_strAdjLt htail⟩

theorem allVectors_ids_unique :
    (allVectors.map (·.id)).Nodup := by
  let reordered := acceptVectors ++ diagnoseVectors ++ sealVectors ++ stepVectors
  have hnodup : (reordered.map (·.id)).Nodup := nodup_of_strAdjLt (by decide)
  have hperm : List.Perm allVectors reordered := by
    have h1 : List.Perm ((stepVectors ++ sealVectors) ++ (acceptVectors ++ diagnoseVectors))
        ((acceptVectors ++ diagnoseVectors) ++ (stepVectors ++ sealVectors)) := List.perm_append_comm
    simpa [allVectors, reordered, List.append_assoc] using
      h1.trans (List.Perm.append_left _ List.perm_append_comm)
  exact (List.Perm.nodup_iff (hperm.map (·.id))).mpr hnodup

/-- 100% conformance across all 60 vectors (`28 step + 21 accept + 7 diagnose + 4 seal`). -/
theorem allVectors_conformance_60 :
    allVectors.all checkRow = true := by
  have hOf : ∀ {xs : List VectorRow} {k : Int},
      xs.all (fun row => row.fn == k && checkRow row) = true → xs.all checkRow = true := by
    intro xs k h
    rw [List.all_eq_true] at h ⊢
    intro r hr
    have hr' := h r hr
    simp only [Bool.and_eq_true] at hr'
    exact hr'.2
  simp only [allVectors, List.all_append, Bool.and_eq_true]
  exact ⟨⟨⟨hOf step_conformance_28, hOf seal_conformance_4⟩,
    hOf accept_conformance_21⟩, hOf diagnose_conformance_7⟩

theorem allVectors_corpus_coverage :
    let okSteps := stepVectors.filter (·.expect_error == 0)
    let okAccept := acceptVectors.filter (·.expect_error == 0)
    [0, 1, 2, 3, 4, 5].map (fun tag => (okSteps.filter (·.expect_variant == tag)).length) =
      [2, 2, 2, 8, 9, 2] ∧
    [0, 1, 2, 3].map (fun tag => (okAccept.filter (·.expect_verdict == tag)).length) =
      [1, 4, 9, 6] ∧
    [1, 2, 3, 4, 5, 6, 7].map
      (fun s => (okAccept.filter (fun r => r.expect_verdict == 2 && r.site == s)).length) =
      [3, 1, 1, 1, 1, 1, 1] ∧
    [1, 2, 3, 4, 5, 6, 7].map
      (fun s => (okSteps.filter (fun r => r.expect_variant == 3 && r.missing_slot == s)).length) =
      [1, 1, 1, 1, 1, 1, 2] ∧
    [0, 1, 2, 3].map (fun ax => (diagnoseVectors.filter (·.expect_binding_axis == ax)).length) =
      [3, 2, 1, 1] ∧
    [-11, -9, -7, -6, -4, -3, -2].all (fun code => allVectors.any (·.expect_error == code)) = true := by
  decide

end Stochology
