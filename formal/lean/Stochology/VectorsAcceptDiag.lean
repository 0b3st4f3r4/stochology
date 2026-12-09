import Stochology.VectorsSchema

namespace Stochology

/-- Verbatim `accept` (`fn=1`) records `a01`–`a21` from `crates/stoch-core/vectors.kv`. -/
def acceptVectors : List VectorRow :=
  [ { id := "a01", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 0, m_epi := 500000, m_vital := 500000, m_gov := 500000,
      expect_verdict := 0, expect_reason := 0, expect_error := 0 },
    { id := "a02", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 4, m_epi := 101000, m_vital := 101000, m_gov := 101000,
      expect_verdict := 1, expect_reason := 0, expect_error := 0 },
    { id := "a03", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 1, proposition := 1, step_index := 7, m_epi := 50000, m_vital := 50000, m_gov := 50000,
      expect_verdict := 2, expect_reason := 0, expect_error := 0 },
    { id := "a04", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 2, proposition := 1, step_index := 7, m_epi := 50000, m_vital := 50000, m_gov := 50000,
      expect_verdict := 2, expect_reason := 0, expect_error := 0 },
    { id := "a05", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 3, proposition := 1, step_index := 7, m_epi := 50000, m_vital := 50000, m_gov := 50000,
      expect_verdict := 2, expect_reason := 0, expect_error := 0 },
    { id := "a06", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 4, proposition := 2, step_index := 7, m_epi := 50000, m_vital := 50000, m_gov := 50000,
      expect_verdict := 2, expect_reason := 0, expect_error := 0 },
    { id := "a07", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 5, proposition := 2, step_index := 7, m_epi := 50000, m_vital := 50000, m_gov := 50000,
      expect_verdict := 2, expect_reason := 0, expect_error := 0 },
    { id := "a08", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 6, proposition := 3, step_index := 7, m_epi := 50000, m_vital := 50000, m_gov := 50000,
      expect_verdict := 2, expect_reason := 0, expect_error := 0 },
    { id := "a09", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 7, proposition := 3, step_index := 7, m_epi := 50000, m_vital := 50000, m_gov := 50000,
      expect_verdict := 2, expect_reason := 0, expect_error := 0 },
    { id := "a10", fn := 1, l := 200, u := 400, c := 120, epi := 0, vital := 1, gov := 1,
      site := 0, m_epi := 500000, m_vital := 500000, m_gov := 500000,
      expect_verdict := 3, expect_reason := 2, expect_error := 0 },
    { id := "a11", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 0, expect_verdict := 3, expect_reason := 3, expect_error := 0 },
    { id := "a12", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 4, proposition := 1, step_index := 3, m_epi := 50000, m_vital := 50000, m_gov := 50000,
      expect_error := -11 },
    { id := "a13", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 4, m_epi := 101000, m_vital := 900000, m_gov := 900000,
      expect_verdict := 3, expect_reason := 1, expect_error := 0 },
    { id := "a14", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 4, m_epi := 900000, m_vital := 101000, m_gov := 900000,
      expect_verdict := 1, expect_error := 0 },
    { id := "a15", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 1, m_epi := 101000, m_vital := 900000, m_gov := 900000,
      expect_verdict := 1, expect_error := 0 },
    { id := "a16", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 1, m_epi := 900000, m_vital := 101000, m_gov := 900000,
      expect_verdict := 3, expect_reason := 1, expect_error := 0 },
    { id := "a17", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 4, m_epi := 101000, m_vital := 101000, m_gov := 101000,
      expect_verdict := 1, expect_error := 0 },
    { id := "a18", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 1, proposition := 1, step_index := 7, m_epi := 50000, m_vital := 900000, m_gov := 900000,
      expect_verdict := 2, expect_error := 0 },
    { id := "a19", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 4, proposition := 2, step_index := 7, m_epi := 50000, m_vital := 900000, m_gov := 900000,
      expect_verdict := 3, expect_reason := 1, expect_error := 0 },
    { id := "a20", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 1, proposition := 1, step_index := 7, m_epi := 50000, m_vital := 50000, m_gov := 900000,
      expect_verdict := 2, expect_error := 0 },
    { id := "a21", fn := 1, l := 200, u := 400, c := 120, epi := 1, vital := 1, gov := 1,
      site := 0, m_epi := 500000, m_vital := 500000, m_gov := 500000, reopen_sealed := 1,
      expect_verdict := 3, expect_reason := 5, expect_error := 0 } ]

/-- Verbatim `diagnose` (`fn=2`) records `d01`–`d07` from `crates/stoch-core/vectors.kv`. -/
def diagnoseVectors : List VectorRow :=
  [ { id := "d01", fn := 2, epi := 500000, vital := 600000, gov := 700000, absorbed := 0,
      expect_binding_axis := 1, expect_error := 0 },
    { id := "d02", fn := 2, epi := 700000, vital := 400000, gov := 600000, absorbed := 0,
      expect_binding_axis := 2, expect_error := 0 },
    { id := "d03", fn := 2, epi := 600000, vital := 700000, gov := 300000, absorbed := 0,
      expect_binding_axis := 3, expect_error := 0 },
    { id := "d04", fn := 2, epi := 500000, gov := 600000, absorbed := 0,
      expect_binding_axis := 0, expect_error := 0 },
    { id := "d05", fn := 2, epi := 400000, gov := 600000, absorbed := 1,
      expect_binding_axis := 1, expect_error := 0 },
    { id := "d06", fn := 2, absorbed := 0,
      expect_binding_axis := 0, expect_error := 0 },
    { id := "d07", fn := 2, epi := 800000, vital := 900000, gov := 950000, absorbed := 0,
      basin := 50000, expect_binding_axis := 1, expect_error := 0 } ]

theorem accept_vectors_count : acceptVectors.length = 21 := by decide

theorem diagnose_vectors_count : diagnoseVectors.length = 7 := by decide

theorem accept_conformance_21 :
    acceptVectors.all (fun row => row.fn == 1 && checkRow row) = true := by decide

theorem diagnose_conformance_7 :
    diagnoseVectors.all (fun row => row.fn == 2 && checkRow row) = true := by decide

end Stochology
