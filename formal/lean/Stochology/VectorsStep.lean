import Stochology.VectorsSchema

namespace Stochology

/-- Verbatim `step` (`fn=0`) records `s01`–`s28` from `crates/stoch-core/vectors.kv`. -/
def stepVectors : List VectorRow :=
  [ { id := "s01", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, gov_corrupt := 0, vital_floor := 0,
      gov_floor := 0, expect_variant := 0, expect_error := 0 },
    { id := "s02", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 300, r := 0, reversible := 1, expect_variant := 1,
      expect_fraction := 500000, expect_error := 0 },
    { id := "s03", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 0, u := 3000000, c := 1000000, r := 0, reversible := 1, expect_variant := 1,
      expect_fraction := 666666, expect_error := 0 },
    { id := "s04", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, vital_floor := 1,
      expect_variant := 2, expect_constraint := 0, expect_error := 0 },
    { id := "s05", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, gov_floor := 1,
      expect_variant := 2, expect_constraint := 1, expect_error := 0 },
    { id := "s06", fn := 0, tape := 1, instrument := 1, missing_slot := 1, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, expect_variant := 3, expect_error := 0 },
    { id := "s07", fn := 0, tape := 1, instrument := 1, missing_slot := 2, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, expect_variant := 3, expect_error := 0 },
    { id := "s08", fn := 0, tape := 1, instrument := 1, missing_slot := 3, tts := 5, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, expect_variant := 4,
      expect_cause := 0, expect_error := 0 },
    { id := "s09", fn := 0, tape := 1, instrument := 1, missing_slot := 4, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, expect_variant := 3, expect_error := 0 },
    { id := "s10", fn := 0, tape := 1, instrument := 1, missing_slot := 5, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, expect_variant := 3, expect_error := 0 },
    { id := "s11", fn := 0, tape := 1, instrument := 1, missing_slot := 6, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, expect_variant := 3, expect_error := 0 },
    { id := "s12", fn := 0, tape := 1, instrument := 1, missing_slot := 7, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, expect_variant := 3, expect_error := 0 },
    { id := "s13", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 5, ttr := 10,
      l := 300, u := 500, c := 120, r := 0, reversible := 1, expect_variant := 4,
      expect_cause := 0, expect_error := 0 },
    { id := "s14", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, gov_corrupt := 1,
      expect_variant := 4, expect_cause := 1, expect_error := 0 },
    { id := "s15", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, gov_corrupt := 1, vital_floor := 1,
      expect_variant := 4, expect_cause := 1, expect_error := 0 },
    { id := "s16", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 300, r := 0, reversible := 0, expect_variant := 4,
      expect_cause := 2, expect_error := 0 },
    { id := "s17", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 50, u := 100, c := 200, r := 0, reversible := 1, expect_variant := 5, expect_error := 0 },
    { id := "s18", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 200, r := 0, reversible := 1, expect_variant := 0, expect_error := 0 },
    { id := "s19", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 400, r := 0, reversible := 1, expect_variant := 5, expect_error := 0 },
    { id := "s20", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 400, u := 200, c := 100, r := 0, reversible := 1, expect_error := -2 },
    { id := "s21", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 0, r := 0, reversible := 1, expect_error := -3 },
    { id := "s22", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 0, u := 1000000000, c := 999999999, r := 0, reversible := 1, expect_error := -9 },
    { id := "s23", fn := 0, tape := 1, instrument := 1, missing_slot := 3, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, expect_variant := 3, expect_error := 0 },
    { id := "s24", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 5, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, gov_corrupt := 1,
      expect_variant := 4, expect_cause := 3, expect_error := 0 },
    { id := "s25", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 300, r := 0, reversible := 0, lethal_omission := 1,
      expect_variant := 4, expect_cause := 4, expect_error := 0 },
    { id := "s26", fn := 0, tape := 1, instrument := 0, missing_slot := 7, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, basin_unverified := 1,
      expect_variant := 3, expect_error := 0 },
    { id := "s27", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 50, u := 100, c := 200, r := 0, reversible := 1, lethal_omission := 1,
      expect_variant := 4, expect_cause := 4, expect_error := 0 },
    { id := "s28", fn := 0, tape := 1, instrument := 0, missing_slot := 0, tts := 10, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1,
      expect_variant := 4, expect_cause := 0, expect_error := 0 } ]

/-- Verbatim `seal` (`fn=3`) records `f01`–`f04` from `crates/stoch-core/vectors.kv`. -/
def sealVectors : List VectorRow :=
  [ { id := "f01", fn := 3, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, expect_error := 0 },
    { id := "f02", fn := 3, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := -1000000, reversible := 1, expect_error := -4 },
    { id := "f03", fn := 3, tape := 1, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      u := 400, c := 120, r := 0, reversible := 1, expect_error := -6 },
    { id := "f04", fn := 3, tape := 0, instrument := 0, missing_slot := 0, tts := 11, ttr := 10,
      l := 200, u := 400, c := 120, r := 0, reversible := 1, expect_error := -7 } ]

theorem step_vectors_count : stepVectors.length = 28 := by decide

theorem seal_vectors_count : sealVectors.length = 4 := by decide

theorem step_conformance_28 :
    stepVectors.all (fun row => row.fn == 0 && checkRow row) = true := by decide

theorem seal_conformance_4 :
    sealVectors.all (fun row => row.fn == 3 && checkRow row) = true := by decide

end Stochology
