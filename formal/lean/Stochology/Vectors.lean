import Stochology.VectorsSchema
import Stochology.VectorsStep
import Stochology.VectorsAcceptDiag

namespace Stochology

/-- Complete 57-record normative fixture from `crates/stoch-core/vectors.kv`. -/
def allVectors : List VectorRow :=
  stepVectors ++ sealVectors ++ acceptVectors ++ diagnoseVectors

theorem allVectors_count : allVectors.length = 57 := by decide

theorem allVectors_fn_counts :
    (allVectors.filter (·.fn == 0)).length = 25 ∧
    (allVectors.filter (·.fn == 1)).length = 21 ∧
    (allVectors.filter (·.fn == 2)).length = 7 ∧
    (allVectors.filter (·.fn == 3)).length = 4 := by
  decide

theorem allVectors_ids_unique :
    (allVectors.map (·.id)).Nodup := by
  decide

/-- 100% conformance across all 57 vectors (`25 step + 21 accept + 7 diagnose + 4 seal`). -/
theorem allVectors_conformance_57 :
    allVectors.all checkRow = true := by
  decide

theorem allVectors_corpus_coverage :
    let okSteps := stepVectors.filter (·.expect_error == 0)
    let okAccept := acceptVectors.filter (·.expect_error == 0)
    [0, 1, 2, 3, 4, 5].map (fun tag => (okSteps.filter (·.expect_variant == tag)).length) =
      [2, 2, 2, 7, 7, 2] ∧
    [0, 1, 2, 3].map (fun tag => (okAccept.filter (·.expect_verdict == tag)).length) =
      [1, 4, 9, 6] ∧
    [1, 2, 3, 4, 5, 6, 7].map
      (fun s => (okAccept.filter (fun r => r.expect_verdict == 2 && r.site == s)).length) =
      [3, 1, 1, 1, 1, 1, 1] ∧
    [1, 2, 3, 4, 5, 6, 7].map
      (fun s => (okSteps.filter (fun r => r.expect_variant == 3 && r.missing_slot == s)).length) =
      [1, 1, 1, 1, 1, 1, 1] ∧
    [0, 1, 2, 3].map (fun ax => (diagnoseVectors.filter (·.expect_binding_axis == ax)).length) =
      [2, 3, 1, 1] ∧
    [-11, -9, -7, -6, -4, -3, -2].all (fun code => allVectors.any (·.expect_error == code)) = true := by
  decide

end Stochology
