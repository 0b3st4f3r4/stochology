import Stochology.StepTypes
import Stochology.BasinGuard

namespace Stochology

theorem i64Min_eq : i64Min = -(2 ^ 63) := rfl
theorem i64Max_eq : i64Max = 2 ^ 63 - 1 := rfl

theorem inBounds_iff (q : Int) : inBounds q = true ↔ -maxAbs ≤ q ∧ q ≤ maxAbs := by
  simp only [inBounds, Bool.and_eq_true, decide_eq_true_eq]
  omega

theorem seal_scalars_inBounds (b : Bounds) (c : Capacity) (p : Params)
    (h : (State.sealScalars b c p).all inBounds = true) :
    inBounds b.l = true ∧ inBounds b.u = true ∧ inBounds c.c = true := by
  simp only [State.sealScalars, List.all_cons, List.all_nil, Bool.and_true, Bool.and_eq_true] at h
  exact ⟨h.1, h.2.1, h.2.2.2.2.1⟩
theorem seal_check1_tape (tape : ControlTape) (b : Bounds) (c : Capacity) (g : Guards) (p : Params)
    (ht : tape ≠ .attested) : State.seal tape b c g p = .error .tapeUnsealed := by
  cases tape <;> simp_all [State.seal]
theorem seal_check2_extent (b : Bounds) (c : Capacity) (g : Guards) (p : Params)
    (hl : b.l = extentNotProvided) : State.seal .attested b c g p = .error .extentMissing := by
  simp [State.seal, hl]
theorem seal_check3_scalars (b : Bounds) (c : Capacity) (g : Guards) (p : Params)
    (hl : b.l ≠ extentNotProvided) (hs : (State.sealScalars b c p).all inBounds = false) :
    State.seal .attested b c g p = .error .scaleOverflow := by
  simp [State.seal, hl, hs]

theorem seal_check4_inverted (b : Bounds) (c : Capacity) (g : Guards) (p : Params)
    (hl : b.l ≠ extentNotProvided) (hs : (State.sealScalars b c p).all inBounds = true)
    (hinv : b.l > b.u) : State.seal .attested b c g p = .error .boundsInverted := by
  simp [State.seal, hl, hs, hinv]

theorem seal_check5_capacity (b : Bounds) (c : Capacity) (g : Guards) (p : Params)
    (hl : b.l ≠ extentNotProvided) (hs : (State.sealScalars b c p).all inBounds = true)
    (hlu : b.l ≤ b.u) (hc : c.c ≤ 0) : State.seal .attested b c g p = .error .capacityNonPositive := by
  simp [State.seal, hl, hs, show ¬(b.l > b.u) by omega, hc]

theorem seal_check6_reserve (b : Bounds) (c : Capacity) (g : Guards) (p : Params)
    (hl : b.l ≠ extentNotProvided) (hs : (State.sealScalars b c p).all inBounds = true)
    (hlu : b.l ≤ b.u) (hc : 0 < c.c) (hr : c.r < 0) :
    State.seal .attested b c g p = .error .reserveNegative := by
  simp [State.seal, hl, hs, show ¬(b.l > b.u) by omega, show ¬(c.c ≤ 0) by omega, hr]

theorem seal_check7_margins (b : Bounds) (c : Capacity) (g : Guards) (p : Params)
    (hl : b.l ≠ extentNotProvided) (hs : (State.sealScalars b c p).all inBounds = true)
    (hlu : b.l ≤ b.u) (hc : 0 < c.c) (hr : 0 ≤ c.r) (hm : State.marginsInScale g.instrument = false) :
    State.seal .attested b c g p = .error .scaleOverflow := by
  simp [State.seal, hl, hs, show ¬(b.l > b.u) by omega, show ¬(c.c ≤ 0) by omega,
    show ¬(c.r < 0) by omega, hm]

theorem seal_ok_iff (tape : ControlTape) (b : Bounds) (c : Capacity) (g : Guards) (p : Params)
    (s : State) : State.seal tape b c g p = .ok s ↔ tape = .attested ∧ s = ⟨b, c, g, p⟩ ∧ s.isSealedState := by
  by_cases ht : tape = .attested
  · subst ht; unfold State.seal State.isSealedState
    simp only [bne_self_eq_false, Bool.false_eq_true, ↓reduceIte, true_and, beq_iff_eq]
    by_cases h1 : b.l = extentNotProvided
    · simp only [h1, ↓reduceIte, reduceCtorEq, false_iff]; rintro ⟨rfl, hne, _⟩; exact hne h1
    · simp only [h1, ↓reduceIte]
      by_cases h2 : (State.sealScalars b c p).all inBounds = true
      · simp only [h2, Bool.not_true, Bool.false_eq_true, ↓reduceIte]
        by_cases h3 : b.l > b.u
        · simp only [h3, ↓reduceIte, reduceCtorEq, false_iff]; rintro ⟨rfl, _, _, hle, _⟩; dsimp at hle; omega
        · simp only [h3, ↓reduceIte]
          by_cases h4 : c.c ≤ 0
          · simp only [h4, ↓reduceIte, reduceCtorEq, false_iff]; rintro ⟨rfl, _, _, _, hc, _⟩; dsimp at hc; omega
          · simp only [h4, ↓reduceIte]
            by_cases h5 : c.r < 0
            · simp only [h5, ↓reduceIte, reduceCtorEq, false_iff]; rintro ⟨rfl, _, _, _, _, hr, _⟩; dsimp at hr; omega
            · simp only [h5, ↓reduceIte]
              by_cases h6 : State.marginsInScale g.instrument = true
              · simp only [h6, Bool.not_true, Bool.false_eq_true, ↓reduceIte, Except.ok.injEq]
                constructor
                · rintro rfl; refine ⟨rfl, h1, h2, by dsimp; omega, by dsimp; omega, by dsimp; omega, h6⟩
                · rintro ⟨rfl, _⟩; rfl
              · have h6f : State.marginsInScale g.instrument = false := by
                  cases hm : State.marginsInScale g.instrument <;> simp_all
                simp only [h6f, Bool.not_false, ↓reduceIte, reduceCtorEq, false_iff]
                rintro ⟨rfl, _, _, _, _, _, hm⟩; exact h6 hm
      · have h2f : (State.sealScalars b c p).all inBounds = false := by
          cases hb : (State.sealScalars b c p).all inBounds <;> simp_all
        simp only [h2f, Bool.not_false, ↓reduceIte, reduceCtorEq, false_iff]
        rintro ⟨rfl, _, hs, _⟩; exact h2 hs
  · cases tape
    · exact absurd rfl ht
    · simp [State.seal, ht]

theorem tdiv_nonneg_le {x d : Int} (hx : 0 ≤ x) (hd : 0 < d) :
    0 ≤ Int.tdiv x d ∧ Int.tdiv x d ≤ x := by
  rw [Int.tdiv_eq_ediv_of_nonneg hx]
  exact ⟨Int.ediv_nonneg hx (Int.le_of_lt hd), Int.ediv_le_self d hx⟩

theorem sub_inI64 {a b : Int} (ha : inBounds a = true) (hb : inBounds b = true) :
    inI64 (a - b) = true := by
  rw [inBounds_iff] at ha hb
  unfold inI64 i64Min i64Max; unfold maxAbs at ha hb
  simp only [Bool.and_eq_true, decide_eq_true_eq]; omega

theorem mul_scale_inI64 {a b : Int} (ha : inBounds a = true) (hb : inBounds b = true) :
    inI64 ((a - b) * scale) = true := by
  rw [inBounds_iff] at ha hb
  unfold inI64 i64Min i64Max; unfold maxAbs at ha hb; unfold scale
  simp only [Bool.and_eq_true, decide_eq_true_eq]; omega

theorem checkedSub_of_inBounds {a b : Int} (ha : inBounds a = true) (hb : inBounds b = true) :
    checkedSub a b = some (a - b) := by simp [checkedSub, sub_inI64 ha hb]

theorem checkedMul_scale_of_inBounds {a b : Int} (ha : inBounds a = true) (hb : inBounds b = true) :
    checkedMul (a - b) scale = some ((a - b) * scale) := by simp [checkedMul, mul_scale_inI64 ha hb]

theorem checkedDiv_pos {x d : Int} (hx : 0 ≤ x) (hd : 0 < d) (hin : inI64 x = true) :
    checkedDiv x d = some (Int.tdiv x d) := by
  have hle := tdiv_nonneg_le hx hd
  unfold inI64 i64Min i64Max at hin
  simp only [Bool.and_eq_true, decide_eq_true_eq] at hin
  unfold checkedDiv inI64 i64Min i64Max
  simp [show (d == 0 || (x == -9223372036854775808 && d == -1)) = false by
    simp [beq_iff_eq]; omega]
  omega

theorem probeFraction_straddle_eval {b : Bounds} {c : Int}
    (hl : inBounds b.l = true) (hu : inBounds b.u = true) (hc : inBounds c = true)
    (hlc : b.l < c) (hcu : c < b.u) :
    probeFraction b c =
      let q := Int.tdiv ((b.u - c) * scale) (b.u - b.l)
      if q == 0 then .error .probeUnderflow else .ok q := by
  have hpos : 0 ≤ (b.u - c) * scale := Int.mul_nonneg (by omega) (by decide)
  have hdiv := checkedDiv_pos hpos (show 0 < b.u - b.l by omega) (mul_scale_inI64 hu hc)
  unfold probeFraction
  rw [checkedSub_of_inBounds hu hc, checkedSub_of_inBounds hu hl]
  simp [show ¬(b.u - b.l ≤ 0) by omega, show ¬(b.u - c ≤ 0) by omega,
    show ¬(b.u - c ≥ b.u - b.l) by omega, checkedMul_scale_of_inBounds hu hc, hdiv]

theorem probeFraction_no_overflow (b : Bounds) (c : Int)
    (hl : inBounds b.l = true) (hu : inBounds b.u = true) (hc : inBounds c = true) :
    probeFraction b c ≠ .error .scaleOverflow := by
  by_cases hinv : b.u ≤ b.l
  · simp [probeFraction, checkedSub_of_inBounds hu hc, checkedSub_of_inBounds hu hl,
      show b.u - b.l ≤ 0 by omega]
  · by_cases hout : c ≥ b.u ∨ c ≤ b.l
    · unfold probeFraction
      rw [checkedSub_of_inBounds hu hc, checkedSub_of_inBounds hu hl]
      rcases hout with h1 | h2
      · simp [show ¬(b.u - b.l ≤ 0) by omega, show b.u - c ≤ 0 by omega]
      · by_cases hnum : b.u - c ≤ 0
        · simp [show ¬(b.u - b.l ≤ 0) by omega, hnum]
        · simp [show ¬(b.u - b.l ≤ 0) by omega, hnum, show b.u - c ≥ b.u - b.l by omega]
    · rw [probeFraction_straddle_eval hl hu hc (by omega) (by omega)]
      dsimp only
      split <;> simp

theorem probeFraction_inverted (b : Bounds) (c : Int)
    (hl : inBounds b.l = true) (hu : inBounds b.u = true) (hc : inBounds c = true)
    (hinv : b.u ≤ b.l) : probeFraction b c = .error .boundsInverted := by
  simp [probeFraction, checkedSub_of_inBounds hu hc, checkedSub_of_inBounds hu hl,
    show b.u - b.l ≤ 0 by omega]

theorem probeFraction_unlicensed (b : Bounds) (c : Int)
    (hl : inBounds b.l = true) (hu : inBounds b.u = true) (hc : inBounds c = true)
    (hlu : b.l < b.u) (hout : c ≥ b.u ∨ c ≤ b.l) :
    probeFraction b c = .error .boundaryUnlicensed := by
  unfold probeFraction
  rw [checkedSub_of_inBounds hu hc, checkedSub_of_inBounds hu hl]
  rcases hout with h1 | h2
  · simp [show ¬(b.u - b.l ≤ 0) by omega, show b.u - c ≤ 0 by omega]
  · by_cases hnum : b.u - c ≤ 0
    · simp [show ¬(b.u - b.l ≤ 0) by omega, hnum]
    · simp [show ¬(b.u - b.l ≤ 0) by omega, hnum, show b.u - c ≥ b.u - b.l by omega]

theorem probeFraction_underflow (b : Bounds) (c : Int)
    (hl : inBounds b.l = true) (hu : inBounds b.u = true) (hc : inBounds c = true)
    (hlc : b.l < c) (hcu : c < b.u) (hlt : (b.u - c) * scale < b.u - b.l) :
    probeFraction b c = .error .probeUnderflow := by
  rw [probeFraction_straddle_eval hl hu hc hlc hcu]
  have hpos : 0 ≤ (b.u - c) * scale := Int.mul_nonneg (by omega) (by decide)
  have hz : Int.tdiv ((b.u - c) * scale) (b.u - b.l) = 0 := by
    rw [Int.tdiv_eq_ediv_of_nonneg hpos]; exact Int.ediv_eq_zero_of_lt hpos hlt
  simp [hz]

private theorem checkedSub_some {a b r : Int} (h : checkedSub a b = some r) : r = a - b := by
  unfold checkedSub at h; dsimp only at h; split at h <;> simp_all

private theorem checkedMul_some {a b r : Int} (h : checkedMul a b = some r) : r = a * b := by
  unfold checkedMul at h; dsimp only at h; split at h <;> simp_all

private theorem checkedDiv_some {a b r : Int} (h : checkedDiv a b = some r) : r = Int.tdiv a b := by
  unfold checkedDiv at h; split at h
  · contradiction
  · dsimp only at h; split at h <;> simp_all

theorem probeFraction_ok_range {b : Bounds} {c q : Int} (hok : probeFraction b c = .ok q) :
    b.l < c ∧ c < b.u ∧ 1 ≤ q ∧ q ≤ scale - 1 := by
  unfold probeFraction at hok
  rcases h1 : checkedSub b.u c with _ | num <;> simp only [h1] at hok; · contradiction
  rcases h2 : checkedSub b.u b.l with _ | den <;> simp only [h2] at hok; · contradiction
  split at hok; · contradiction
  split at hok; · contradiction
  split at hok; · contradiction
  rcases h3 : checkedMul num scale with _ | scaled <;> simp only [h3] at hok; · contradiction
  rcases h4 : checkedDiv scaled den with _ | q' <;> simp only [h4] at hok; · contradiction
  split at hok; · contradiction
  cases hok
  have h1' := checkedSub_some h1; have h2' := checkedSub_some h2
  have h3' := checkedMul_some h3; have h4' := checkedDiv_some h4
  subst h4' h3' h2' h1'
  have hpos : 0 ≤ (b.u - c) * scale := Int.mul_nonneg (by omega) (by decide)
  have hq := tdiv_nonneg_le hpos (show 0 < b.u - b.l by omega)
  have hlt : (b.u - c) * scale ≤ (b.u - b.l - 1) * scale :=
    Int.mul_le_mul_of_nonneg_right (by omega) (by decide)
  have hdiv_lt : Int.tdiv ((b.u - c) * scale) (b.u - b.l) < scale := by
    rw [Int.tdiv_eq_ediv_of_nonneg hpos]
    exact Int.ediv_lt_of_lt_mul (by omega) (by
      rw [Int.mul_comm scale]; have : (b.u - b.l - 1) * scale < (b.u - b.l) * scale := by simp [scale]; omega
      omega)
  have hq0 : Int.tdiv ((b.u - c) * scale) (b.u - b.l) ≠ 0 := by simp_all
  omega

theorem Params.satisfiesDRev_iff (p : Params) :
    p.satisfiesDRev = true ↔
      p.reversible = true ∧ p.divisible = true ∧ p.linear = true ∧
      p.externallyVerifiedReversible = true := by
  simp only [Params.satisfiesDRev, Bool.and_eq_true, and_assoc]

theorem step_threshold_invariance (s : State) (t₁ t₂ : Thresholds) :
    step { s with params := { s.params with thresholds := t₁ } } =
      step { s with params := { s.params with thresholds := t₂ } } := rfl

theorem step_initiative_invariance (s : State) (p₁ p₂ : InitiativePosture) :
    step { s with params := { s.params with initiative := p₁ } } =
      step { s with params := { s.params with initiative := p₂ } } := rfl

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
      s.params.satisfiesDRev = true ∧ (s.bounds.u - s.capacity.c) * scale < s.bounds.u - s.bounds.l := by
  rcases hs with ⟨_, hsc, hlu, _, _, _⟩
  rcases seal_scalars_inBounds _ _ _ hsc with ⟨hl, hu, hc⟩
  unfold step at herr
  by_cases h1 : (s.params.clocksMissing || s.params.tts < 0 || s.params.ttrEff < 0) = true
  · simp [h1] at herr; split at herr <;> contradiction
  · simp only [h1, Bool.false_eq_true, ↓reduceIte] at herr
    by_cases h2 : s.params.tts ≤ s.params.ttrEff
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
          split at herr; · contradiction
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
            · contradiction
          · rename_i heq hlt
            rw [compare_eq_iff] at heq; rw [compare_lt_iff] at hlt; omega

theorem step_sealed_total {s : State} (hs : s.isSealedState)
    (hroom : s.bounds.l < s.capacity.c → s.capacity.c < s.bounds.u →
      s.params.satisfiesDRev = true → s.bounds.u - s.bounds.l ≤ (s.bounds.u - s.capacity.c) * scale) :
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
    (hlat : s.params.tts ≤ s.params.ttrEff) (hcor : s.params.govCorrupt = false) :
    step s = .ok (.algedonicHalt .survivalLatency) := by
  simp [step, clocks_ok_false hclk, hlat, hcor]
theorem step_tier2_survival_and_governance (s : State)
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hlat : s.params.tts ≤ s.params.ttrEff) (hcor : s.params.govCorrupt = true) :
    step s = .ok (.algedonicHalt .survivalAndGovernance) := by
  simp [step, clocks_ok_false hclk, hlat, hcor]

theorem step_tier3_gov_corrupt (s : State)
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = true) :
    step s = .ok (.algedonicHalt .governanceChannel) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts ≤ s.params.ttrEff) by omega, hcor]

theorem step_tier4_incomplete (s : State) {slot : Site}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = false)
    (hinc : s.guards.instrument = .incomplete slot) :
    step s = .ok (.quarantine slot) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts ≤ s.params.ttrEff) by omega, hcor, hinc]

theorem step_tier5_reopen (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = true) :
    step s = .ok (.quarantine .t1) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts ≤ s.params.ttrEff) by omega, hcor, hsea, hre]

theorem step_tier6_vital_floor (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = true) :
    step s = .ok (.inwardAction .vitalFloor) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts ≤ s.params.ttrEff) by omega, hcor, hsea, hre, hv]

theorem step_tier6_gov_floor (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = true) :
    step s = .ok (.inwardAction .governanceFloor) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts ≤ s.params.ttrEff) by omega, hcor, hsea, hre, hv, hg]

theorem step_tier7_basin_unverified (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hbu : s.params.basinUnverified = true) :
    step s = .ok (.quarantine .t7) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts ≤ s.params.ttrEff) by omega, hcor, hsea, hre, hv, hg, hbu]

theorem step_tier7_metis_firewall_breached (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hbu : s.params.basinUnverified = false) (hmf : s.params.metisFirewallIntact = false) :
    step s = .ok (.quarantine .t3) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts ≤ s.params.ttrEff) by omega, hcor, hsea, hre, hv, hg, hbu, hmf]

theorem step_tier7_commitment_unbonded (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hbu : s.params.basinUnverified = false) (hmf : s.params.metisFirewallIntact = true)
    (hcb : s.params.commitmentBonded = false) :
    step s = .ok (.quarantine .t7) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts ≤ s.params.ttrEff) by omega, hcor, hsea, hre, hv, hg, hbu, hmf, hcb]

theorem step_tier7_lethal_omission (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hbu : s.params.basinUnverified = false) (hmf : s.params.metisFirewallIntact = true)
    (hcb : s.params.commitmentBonded = true) (hlo : s.params.lethalOmission = true) :
    step s = .ok (.algedonicHalt .lethalOmissionImpasse) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts ≤ s.params.ttrEff) by omega, hcor, hsea, hre, hv, hg, hbu, hmf, hcb, hlo]

theorem step_tier7_buffered (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hbu : s.params.basinUnverified = false) (hmf : s.params.metisFirewallIntact = true)
    (hcb : s.params.commitmentBonded = true) (hlo : s.params.lethalOmission = false)
    (hbuf : s.bounds.l > s.capacity.c ∨ (s.bounds.l = s.capacity.c ∧ s.bounds.u > s.capacity.c)) :
    step s = .ok .bufferedAction := by
  simp only [step, clocks_ok_false hclk, Bool.false_eq_true, ↓reduceIte,
    show ¬(s.params.tts ≤ s.params.ttrEff) by omega, hcor, hsea, hre, hv, hg, hbu, hmf, hcb,
    Bool.not_true, hlo]
  rcases hbuf with hgt | ⟨heq, hgt⟩
  · rw [(compare_gt_iff _ _).mpr hgt]
  · rw [(compare_eq_iff _ _).mpr heq, (compare_gt_iff _ _).mpr hgt]

theorem step_tier7_straddle_probe (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hbu : s.params.basinUnverified = false) (hmf : s.params.metisFirewallIntact = true)
    (hcb : s.params.commitmentBonded = true) (hlo : s.params.lethalOmission = false)
    (hlc : s.bounds.l < s.capacity.c) (hcu : s.capacity.c < s.bounds.u)
    (hrev : s.params.satisfiesDRev = true) :
    step s = (probeFraction s.bounds s.capacity.c).map .reversibleFractionalProbe := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts ≤ s.params.ttrEff) by omega,
    hcor, hsea, hre, hv, hg, hbu, hmf, hcb, hlo, (compare_lt_iff _ _).mpr hlc,
    (compare_gt_iff _ _).mpr hcu, hrev]

theorem step_tier7_straddle_probe_refused (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hbu : s.params.basinUnverified = false) (hmf : s.params.metisFirewallIntact = true)
    (hcb : s.params.commitmentBonded = true) (hlo : s.params.lethalOmission = false)
    (hlc : s.bounds.l < s.capacity.c) (hcu : s.capacity.c < s.bounds.u)
    (hrev : s.params.satisfiesDRev = false) :
    step s = .ok (.algedonicHalt .irreversibleProbeRefused) := by
  simp [step, clocks_ok_false hclk, show ¬(s.params.tts ≤ s.params.ttrEff) by omega,
    hcor, hsea, hre, hv, hg, hbu, hmf, hcb, hlo, (compare_lt_iff _ _).mpr hlc,
    (compare_gt_iff _ _).mpr hcu, hrev]

theorem step_tier7_no_action (s : State) {r : SevenReadings}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts) (hcor : s.params.govCorrupt = false)
    (hsea : s.guards.instrument = .sealed r) (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false) (hg : s.params.govFloorBreached = false)
    (hbu : s.params.basinUnverified = false) (hmf : s.params.metisFirewallIntact = true)
    (hcb : s.params.commitmentBonded = true) (hlo : s.params.lethalOmission = false)
    (hlu : s.bounds.l ≤ s.bounds.u) (huc : s.bounds.u ≤ s.capacity.c) :
    step s = .ok .noAction := by
  simp only [step, clocks_ok_false hclk, Bool.false_eq_true, ↓reduceIte,
    show ¬(s.params.tts ≤ s.params.ttrEff) by omega, hcor, hsea, hre, hv, hg, hbu, hmf, hcb,
    Bool.not_true, hlo]
  rcases Int.lt_trichotomy s.bounds.l s.capacity.c with hl | hl | hl
  · rw [(compare_lt_iff _ _).mpr hl]
    rcases Int.lt_trichotomy s.bounds.u s.capacity.c with hu | hu | hu
    · rw [(compare_lt_iff _ _).mpr hu]
    · rw [(compare_eq_iff _ _).mpr hu]
    · omega
  · rw [(compare_eq_iff _ _).mpr hl, (compare_eq_iff _ _).mpr (by omega)]
  · omega

def State.toBasinCostOrder (s : State) : CostOrder :=
  if s.bounds.l > s.capacity.c then .lowerAbove
  else if s.bounds.l == s.capacity.c && s.bounds.u > s.capacity.c then .lowerEqUpperAbove
  else if s.bounds.u ≤ s.capacity.c then .upperAtOrBelow
  else .strictStraddle

def State.toPreOutcomeState (s : State) : PreOutcomeState :=
  { attestation := if s.params.basinUnverified then .unverified else .attested
    lethalOmission := s.params.lethalOmission
    tampered := s.params.govCorrupt
    order := s.toBasinCostOrder
    reversible := s.params.satisfiesDRev }

def Regime.toBasinRoute? : Regime → Option Route
  | .quarantine .t7 => some .quarantine
  | .algedonicHalt .governanceChannel => some .algedonicHalt
  | .algedonicHalt .lethalOmissionImpasse => some .escalation
  | .bufferedAction => some .regimeIA
  | .noAction => some .regimeIB
  | .reversibleFractionalProbe _ => some .regimeII
  | .algedonicHalt .irreversibleProbeRefused => some .refusal
  | _ => none

theorem step_refines_basinGuard_route (s : State) {r : SevenReadings} {reg : Regime}
    (hclk : s.params.clocksMissing = false ∧ 0 ≤ s.params.tts ∧ 0 ≤ s.params.ttrEff)
    (hsur : s.params.ttrEff < s.params.tts)
    (hsea : s.guards.instrument = .sealed r)
    (hre : s.params.reopenSealed = false)
    (hv : s.params.vitalFloorBreached = false)
    (hg : s.params.govFloorBreached = false)
    (hmf : s.params.metisFirewallIntact = true)
    (hcb : s.params.commitmentBonded = true)
    (hlu : s.bounds.l ≤ s.bounds.u)
    (hstep : step s = .ok reg) :
    reg.toBasinRoute? = some (route s.toPreOutcomeState) := by
  by_cases hcor : s.params.govCorrupt = true
  · have hs := step_tier3_gov_corrupt s hclk hsur hcor
    rw [hs] at hstep; cases hstep
    unfold State.toPreOutcomeState route
    cases s.params.basinUnverified <;> simp [hcor, Regime.toBasinRoute?]
  · have hcorF : s.params.govCorrupt = false := Bool.eq_false_iff.mpr hcor
    by_cases hbu : s.params.basinUnverified = true
    · have hs := step_tier7_basin_unverified s hclk hsur hcorF hsea hre hv hg hbu
      rw [hs] at hstep; cases hstep
      simp [State.toPreOutcomeState, route, hbu, hcorF, Regime.toBasinRoute?]
    · have hbuF : s.params.basinUnverified = false := Bool.eq_false_iff.mpr hbu
      by_cases hlo : s.params.lethalOmission = true
      · have hs := step_tier7_lethal_omission s hclk hsur hcorF hsea hre hv hg hbuF hmf hcb hlo
        rw [hs] at hstep; cases hstep
        simp [State.toPreOutcomeState, route, hbuF, hcorF, hlo, Regime.toBasinRoute?]
      · have hloF : s.params.lethalOmission = false := Bool.eq_false_iff.mpr hlo
        by_cases hgt : s.bounds.l > s.capacity.c
        · have hs := step_tier7_buffered s hclk hsur hcorF hsea hre hv hg hbuF hmf hcb hloF (Or.inl hgt)
          rw [hs] at hstep; cases hstep
          simp [State.toPreOutcomeState, State.toBasinCostOrder, route, hbuF, hcorF, hloF, hgt, Regime.toBasinRoute?]
        · by_cases heq : s.bounds.l = s.capacity.c ∧ s.bounds.u > s.capacity.c
          · have hs := step_tier7_buffered s hclk hsur hcorF hsea hre hv hg hbuF hmf hcb hloF (Or.inr heq)
            rw [hs] at hstep; cases hstep
            simp [State.toPreOutcomeState, State.toBasinCostOrder, route, hbuF, hcorF, hloF, heq.1, heq.2, Regime.toBasinRoute?]
          · by_cases huc : s.bounds.u ≤ s.capacity.c
            · have hs := step_tier7_no_action s hclk hsur hcorF hsea hre hv hg hbuF hmf hcb hloF hlu huc
              rw [hs] at hstep; cases hstep
              have hland : (s.bounds.l == s.capacity.c && decide (s.bounds.u > s.capacity.c)) = false := by
                simp [show ¬(s.bounds.u > s.capacity.c) by omega]
              simp [State.toPreOutcomeState, State.toBasinCostOrder, route, hbuF, hcorF, hloF, hgt, hland, huc, Regime.toBasinRoute?]
            · have hlc : s.bounds.l < s.capacity.c := by omega
              have hcu : s.capacity.c < s.bounds.u := by omega
              have hord : s.toBasinCostOrder = .strictStraddle := by
                have hland : (s.bounds.l == s.capacity.c && decide (s.bounds.u > s.capacity.c)) = false := by
                  simp [show ¬(s.bounds.l = s.capacity.c) by omega]
                simp [State.toBasinCostOrder, hgt, hland, huc]
              by_cases hrev : s.params.satisfiesDRev = true
              · have hs := step_tier7_straddle_probe s hclk hsur hcorF hsea hre hv hg hbuF hmf hcb hloF hlc hcu hrev
                rw [hs] at hstep
                cases hp : probeFraction s.bounds s.capacity.c with
                | error e => simp [Except.map, hp] at hstep
                | ok q =>
                  simp [Except.map, hp] at hstep; cases hstep
                  simp [State.toPreOutcomeState, hord, route, hbuF, hcorF, hloF, hrev, Regime.toBasinRoute?]
              · have hrevF : s.params.satisfiesDRev = false := Bool.eq_false_iff.mpr hrev
                have hs := step_tier7_straddle_probe_refused s hclk hsur hcorF hsea hre hv hg hbuF hmf hcb hloF hlc hcu hrevF
                rw [hs] at hstep; cases hstep
                simp [State.toPreOutcomeState, hord, route, hbuF, hcorF, hloF, hrevF, Regime.toBasinRoute?]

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
