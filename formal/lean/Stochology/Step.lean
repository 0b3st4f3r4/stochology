import Stochology.StepSeal

namespace Stochology

theorem step_threshold_invariance (s : State) (t₁ t₂ : Thresholds) :
    step { s with params := { s.params with thresholds := t₁ } } =
      step { s with params := { s.params with thresholds := t₂ } } := rfl

private theorem compare_lt_iff (a b : Int) : compare a b = .lt ↔ a < b := by
  by_cases h1 : a < b <;> by_cases h2 : a = b <;> simp [compare, compareOfLessAndEq, h1, h2] <;> omega

private theorem compare_gt_iff (a b : Int) : compare a b = .gt ↔ a > b := by
  by_cases h1 : a < b <;> by_cases h2 : a = b <;> simp [compare, compareOfLessAndEq, h1, h2] <;> omega

private theorem compare_eq_iff (a b : Int) : compare a b = .eq ↔ a = b := by
  by_cases h1 : a < b <;> by_cases h2 : a = b <;> simp [compare, compareOfLessAndEq, h1, h2] <;> omega

private theorem clocks_ok_false {p : Params} (h : p.clocksMissing = false ∧ 0 ≤ p.tts ∧ 0 ≤ p.ttrEff) :
    (p.clocksMissing || p.tts < 0 || p.ttrEff < 0) = false := by
  simp [h.1, show ¬(p.tts < 0) by omega, show ¬(p.ttrEff < 0) by omega]

theorem step_sealed_error_only_underflow {s : State} (hs : s.isSealedState) {e : CoreError}
    (herr : step s = .error e) :
    e = .probeUnderflow ∧ s.bounds.l < s.capacity.c ∧ s.capacity.c < s.bounds.u ∧
      s.params.reversible = true ∧ (s.bounds.u - s.capacity.c) * scale < s.bounds.u - s.bounds.l := by
  rcases hs with ⟨_, hsc, hlu, _, _, _⟩
  rcases seal_scalars_inBounds _ _ _ hsc with ⟨hl, hu, hc⟩
  unfold step at herr
  by_cases h1 : (s.params.clocksMissing || s.params.tts < 0 || s.params.ttrEff < 0) = true
  · simp [h1] at herr; split at herr <;> contradiction
  · simp only [h1, Bool.false_eq_true, ↓reduceIte] at herr
    by_cases h2 : s.params.tts < s.params.ttrEff
    · simp [h2] at herr; split at herr <;> contradiction
    · simp only [h2, ↓reduceIte] at herr
      by_cases h3 : s.params.govCorrupt = true
      · simp [h3] at herr
      · simp only [h3, Bool.false_eq_true, ↓reduceIte] at herr
        cases hi : s.guards.instrument with
        | incomplete _ => simp [hi] at herr
        | sealed _ =>
          simp only [hi] at herr
          split at herr; · contradiction
          split at herr; · contradiction
          split at herr; · contradiction
          split at herr <;> try contradiction
          · split at herr
            · rename_i hlt hgt hrev
              rw [compare_lt_iff] at hlt; rw [compare_gt_iff] at hgt
              simp only [Except.map] at herr
              by_cases hroom : (s.bounds.u - s.capacity.c) * scale < s.bounds.u - s.bounds.l
              · rw [probeFraction_underflow s.bounds s.capacity.c hl hu hc hlt hgt hroom] at herr
                cases herr; exact ⟨rfl, hlt, hgt, hrev, hroom⟩
              · rw [probeFraction_straddle_eval hl hu hc hlt hgt] at herr
                have hpos : 0 ≤ (s.bounds.u - s.capacity.c) * scale := Int.mul_nonneg (by omega) (by decide)
                have hge : s.bounds.u - s.bounds.l ≤ (s.bounds.u - s.capacity.c) * scale := Int.not_lt.mp hroom
                have h1q : 1 ≤ Int.tdiv ((s.bounds.u - s.capacity.c) * scale) (s.bounds.u - s.bounds.l) := by
                  rw [Int.tdiv_eq_ediv_of_nonneg hpos]
                  exact (Int.le_ediv_iff_mul_le (show 0 < s.bounds.u - s.bounds.l by omega)).mpr (by omega)
                have hne : Int.tdiv ((s.bounds.u - s.capacity.c) * scale) (s.bounds.u - s.bounds.l) ≠ 0 := by omega
                simp [hne] at herr
            · split at herr <;> contradiction
          · rename_i heq hlt
            rw [compare_eq_iff] at heq; rw [compare_lt_iff] at hlt; omega

theorem step_sealed_total {s : State} (hs : s.isSealedState)
    (hroom : s.bounds.l < s.capacity.c → s.capacity.c < s.bounds.u →
      s.params.reversible = true → s.bounds.u - s.bounds.l ≤ (s.bounds.u - s.capacity.c) * scale) :
    ∃ r, step s = .ok r := by
  cases h : step s with
  | ok r => exact ⟨r, rfl⟩
  | error e =>
    exfalso
    have ⟨_, hlt, hgt, hrev, _⟩ := step_sealed_error_only_underflow hs h
    have := hroom hlt hgt hrev; omega

theorem step_tier1_clocks_quarantine (s : State)
    (hclk : s.params.clocksMissing = true ∨ s.params.tts < 0 ∨ s.params.ttrEff < 0)
    (hcor : s.params.govCorrupt = false) : step s = .ok (.quarantine .t5) := by
  have hb : (s.params.clocksMissing || s.params.tts < 0 || s.params.ttrEff < 0) = true := by rcases hclk with h | h | h <;> simp [h]
  simp [step, hb, hcor]
theorem step_tier1_clocks_corrupt (s : State)
    (hclk : s.params.clocksMissing = true ∨ s.params.tts < 0 ∨ s.params.ttrEff < 0)
    (hcor : s.params.govCorrupt = true) : step s = .ok (.algedonicHalt .governanceChannel) := by
  have hb : (s.params.clocksMissing || s.params.tts < 0 || s.params.ttrEff < 0) = true := by rcases hclk with h | h | h <;> simp [h]
  simp [step, hb, hcor]
theorem step_tier2_survival_preempts_incomplete (s : State)
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hlat : s.params.tts < s.params.ttrEff) (hcor : s.params.govCorrupt = false) :
    step s = .ok (.algedonicHalt .survivalLatency) := by
  simp [step, clocks_ok_false hclk, hlat, hcor]
theorem step_tier2_survival_and_governance (s : State)
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hlat : s.params.tts < s.params.ttrEff) (hcor : s.params.govCorrupt = true) :
    step s = .ok (.algedonicHalt .survivalAndGovernance) := by
  simp [step, clocks_ok_false hclk, hlat, hcor]

theorem step_tier3_gov_corrupt (s : State)
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff ≤ s.params.tts) (hcor : s.params.govCorrupt = true) :
    step s = .ok (.algedonicHalt .governanceChannel) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts < s.params.ttrEff) by omega, hcor]

theorem step_tier4_incomplete (s : State) {slot : Site}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff ≤ s.params.tts) (hcor : s.params.govCorrupt = false)
    (hinc : s.guards.instrument = .incomplete slot) :
    step s = .ok (.quarantine slot) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts < s.params.ttrEff) by omega, hcor, hinc]

theorem step_tier5_reopen (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff ≤ s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = true) :
    step s = .ok (.quarantine .t1) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts < s.params.ttrEff) by omega, hcor, hsea, hre]

theorem step_tier6_vital_floor (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff ≤ s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = true) :
    step s = .ok (.inwardAction .vitalFloor) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts < s.params.ttrEff) by omega, hcor, hsea, hre, hv]

theorem step_tier6_gov_floor (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff ≤ s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = true) :
    step s = .ok (.inwardAction .governanceFloor) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts < s.params.ttrEff) by omega, hcor, hsea, hre, hv, hg]

theorem step_tier7_buffered (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff ≤ s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hbuf : s.bounds.l > s.capacity.c ∨ (s.bounds.l = s.capacity.c ∧ s.bounds.u > s.capacity.c)) :
    step s = .ok .bufferedAction := by
  simp only [step, clocks_ok_false hclk, Bool.false_eq_true, ↓reduceIte,
    show ¬(s.params.tts < s.params.ttrEff) by omega, hcor, hsea, hre, hv, hg]
  rcases hbuf with hgt | ⟨heq, hgt⟩
  · rw [(compare_gt_iff _ _).mpr hgt]
  · rw [(compare_eq_iff _ _).mpr heq, (compare_gt_iff _ _).mpr hgt]

theorem step_tier7_straddle_probe (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff ≤ s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hlc : s.bounds.l < s.capacity.c) (hcu : s.capacity.c < s.bounds.u)
    (hrev : s.params.reversible = true) :
    step s = (probeFraction s.bounds s.capacity.c).map .reversibleFractionalProbe := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts < s.params.ttrEff) by omega,
    hcor, hsea, hre, hv, hg, (compare_lt_iff _ _).mpr hlc, (compare_gt_iff _ _).mpr hcu, hrev]

theorem step_tier7_straddle_lethal_omission (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff ≤ s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hlc : s.bounds.l < s.capacity.c) (hcu : s.capacity.c < s.bounds.u)
    (hrev : s.params.reversible = false) (hlo : s.params.lethalOmission = true) :
    step s = .ok (.algedonicHalt .lethalOmissionImpasse) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts < s.params.ttrEff) by omega,
    hcor, hsea, hre, hv, hg, (compare_lt_iff _ _).mpr hlc, (compare_gt_iff _ _).mpr hcu, hrev, hlo]

theorem step_tier7_straddle_probe_refused (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff ≤ s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hlc : s.bounds.l < s.capacity.c) (hcu : s.capacity.c < s.bounds.u)
    (hrev : s.params.reversible = false) (hlo : s.params.lethalOmission = false) :
    step s = .ok (.algedonicHalt .irreversibleProbeRefused) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts < s.params.ttrEff) by omega,
    hcor, hsea, hre, hv, hg, (compare_lt_iff _ _).mpr hlc, (compare_gt_iff _ _).mpr hcu, hrev, hlo]

theorem step_tier7_no_action (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff ≤ s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hlu : s.bounds.l ≤ s.bounds.u) (huc : s.bounds.u ≤ s.capacity.c) :
    step s = .ok .noAction := by
  simp only [step, clocks_ok_false hclk, Bool.false_eq_true, ↓reduceIte,
    show ¬(s.params.tts < s.params.ttrEff) by omega, hcor, hsea, hre, hv, hg]
  rcases Int.lt_trichotomy s.bounds.l s.capacity.c with hl | hl | hl
  · rw [(compare_lt_iff _ _).mpr hl]
    rcases Int.lt_trichotomy s.bounds.u s.capacity.c with hu | hu | hu
    · rw [(compare_lt_iff _ _).mpr hu]
    · rw [(compare_eq_iff _ _).mpr hu]
    · omega
  · rw [(compare_eq_iff _ _).mpr hl, (compare_eq_iff _ _).mpr (by omega)]
  · omega

theorem probeFraction_sealed_no_overflow {s : State} (hs : s.isSealedState) :
    probeFraction s.bounds s.capacity.c ≠ .error .scaleOverflow := by
  rcases seal_scalars_inBounds _ _ _ hs.2.1 with ⟨hl, hu, hc⟩
  exact probeFraction_no_overflow s.bounds s.capacity.c hl hu hc

theorem probeFraction_straddle_range {b : Bounds} {c : Int}
    (hl : inBounds b.l = true) (hu : inBounds b.u = true) (hc : inBounds c = true)
    (hlc : b.l < c) (hcu : c < b.u) (hroom : b.u - b.l ≤ (b.u - c) * scale) :
    ∃ q, probeFraction b c = .ok q ∧ 1 ≤ q ∧ q ≤ scale - 1 := by
  rw [probeFraction_straddle_eval hl hu hc hlc hcu]
  have hpos : 0 ≤ (b.u - c) * scale := Int.mul_nonneg (by omega) (by decide)
  have h1q : 1 ≤ Int.tdiv ((b.u - c) * scale) (b.u - b.l) := by
    rw [Int.tdiv_eq_ediv_of_nonneg hpos]
    exact (Int.le_ediv_iff_mul_le (show 0 < b.u - b.l by omega)).mpr (by omega)
  have hne : Int.tdiv ((b.u - c) * scale) (b.u - b.l) ≠ 0 := by omega
  have hok : probeFraction b c = .ok (Int.tdiv ((b.u - c) * scale) (b.u - b.l)) := by
    rw [probeFraction_straddle_eval hl hu hc hlc hcu]; simp [hne]
  exact ⟨_, by simp [hne], (probeFraction_ok_range hok).2.2⟩

end Stochology
