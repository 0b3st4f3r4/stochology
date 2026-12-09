import Stochology.StepTypes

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

end Stochology
