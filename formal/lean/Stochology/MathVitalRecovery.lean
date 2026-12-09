import Stochology.MathVitalOperators

namespace Stochology.MathVital

private theorem recoveryTimeAux_spec (d : ReserveDynamics) (initial target nv rh : Int)
    (horizon : Nat) (hnet : d.net = .ok nv) (hnv : 0 < nv) (hi : inI64 initial = true)
    (hrh : reserveAt d initial horizon = .ok rh)
    (low high : Nat) (hle : low ≤ high) (hh : high ≤ horizon)
    (hmin : ∀ s : Nat, s < low → initial + (s : Int) * nv < target)
    (hhi : target ≤ initial + (high : Int) * nv) :
    ∃ t, recoveryTimeAux d initial target low high = .ok t ∧
      low ≤ t ∧ t ≤ high ∧
      (∀ s : Nat, s < t → initial + (s : Int) * nv < target) ∧
      target ≤ initial + (t : Int) * nv := by
  by_cases hlt : low < high
  · let middle := low + (high - low) / 2
    have hmid_le : middle ≤ horizon := by omega
    obtain ⟨rm, hrm, hrm_eq, _, _⟩ :=
      reserveAt_interp_ok hnet (by omega) hi hrh hmid_le
    have hstep : recoveryTimeAux d initial target low high =
        if rm ≥ target then recoveryTimeAux d initial target low middle
        else recoveryTimeAux d initial target (middle + 1) high := by
      rw [recoveryTimeAux]
      simp [hlt, middle, hrm]
    by_cases hge : target ≤ rm
    · obtain ⟨t, ht, htl, hth, htm, htt⟩ :=
        recoveryTimeAux_spec d initial target nv rh horizon hnet hnv hi hrh
          low middle (by omega) hmid_le hmin (by omega)
      refine ⟨t, ?_, htl, by omega, htm, htt⟩
      rw [hstep]; simp [hge, ht]
    · have hmin2 : ∀ s : Nat, s < middle + 1 → initial + (s : Int) * nv < target := by
        intro s hs
        have hsm : (s : Int) ≤ (middle : Int) := Int.ofNat_le.mpr (by omega)
        have := Int.mul_le_mul_of_nonneg_right hsm (by omega : 0 ≤ nv)
        omega
      obtain ⟨t, ht, htl, hth, htm, htt⟩ :=
        recoveryTimeAux_spec d initial target nv rh horizon hnet hnv hi hrh
          (middle + 1) high (by omega) hh hmin2 hhi
      refine ⟨t, ?_, by omega, hth, htm, htt⟩
      rw [hstep]; simp [hge, ht]
  · have heq : low = high := by omega
    subst heq
    refine ⟨low, ?_, Nat.le_refl _, Nat.le_refl _, hmin, hhi⟩
    rw [recoveryTimeAux]
    simp [hlt]
termination_by high - low
decreasing_by
  · have : (high - low) / 2 < high - low := Nat.div_lt_self (by omega) (by decide)
    omega
  · omega

theorem recoveryTime_sound {d : ReserveDynamics} {initial target nv : Int}
    {horizon t : Nat} (hnet : d.net = .ok nv) (hi : inI64 initial = true)
    (hrec : recoveryTime d initial target horizon = .ok (some t)) :
    t ≤ horizon ∧ ∃ r, reserveAt d initial t = .ok r ∧ target ≤ r := by
  unfold recoveryTime at hrec
  by_cases hit : target ≤ initial
  · simp only [hit, ↓reduceIte, Except.ok.injEq, Option.some.injEq] at hrec
    subst hrec
    exact ⟨Nat.zero_le _, initial, reserveAt_zero hnet hi, hit⟩
  · simp only [hit, ↓reduceIte, hnet] at hrec
    split at hrec
    · cases hrec
    · cases hrh : reserveAt d initial horizon with
      | error e => simp [hrh] at hrec
      | ok rh =>
        simp only [hrh] at hrec
        split at hrec
        · cases hrec
        · have hpos : 0 < nv := by omega
          have hrh_eq : rh = initial + (horizon : Int) * nv := by
            have h1 := hrh; unfold reserveAt at h1
            simp only [hnet] at h1
            exact (narrowOp_eq_ok h1).1
          have hh1 : 1 ≤ horizon := by
            by_cases hz : horizon = 0
            · subst hz; simp at hrh_eq; omega
            · omega
          have hmin0 : ∀ s : Nat, s < 1 → initial + (s : Int) * nv < target := by
            intro s hs
            have : s = 0 := by omega
            subst this; simpa using hit
          obtain ⟨t', ht', _, ht'h, _, ht'r⟩ :=
            recoveryTimeAux_spec d initial target nv rh horizon hnet hpos hi hrh
              1 horizon hh1 (Nat.le_refl _) hmin0 (by omega)
          simp only [ht', Except.ok.injEq, Option.some.injEq] at hrec
          subst hrec
          obtain ⟨r, hr, hr_eq, _, _⟩ :=
            reserveAt_interp_ok hnet (by omega) hi hrh ht'h
          exact ⟨ht'h, r, hr, by omega⟩

theorem recoveryTime_minimal {d : ReserveDynamics} {initial target : Int}
    {horizon t : Nat} (hi : inI64 initial = true)
    (hrec : recoveryTime d initial target horizon = .ok (some t)) :
    ∀ s, s < t → ∃ rs, reserveAt d initial s = .ok rs ∧ rs < target := by
  unfold recoveryTime at hrec
  by_cases hit : target ≤ initial
  · simp only [hit, ↓reduceIte, Except.ok.injEq, Option.some.injEq] at hrec
    subst hrec; intro s hs; omega
  · simp only [hit, ↓reduceIte] at hrec
    cases hnet : d.net with
    | error e => simp [hnet] at hrec
    | ok nv =>
      simp only [hnet] at hrec
      split at hrec
      · cases hrec
      · cases hrh : reserveAt d initial horizon with
        | error e => simp [hrh] at hrec
        | ok rh =>
          simp only [hrh] at hrec
          split at hrec
          · cases hrec
          · have hpos : 0 < nv := by omega
            have hrh_eq : rh = initial + (horizon : Int) * nv := by
              have h1 := hrh; unfold reserveAt at h1
              simp only [hnet] at h1
              exact (narrowOp_eq_ok h1).1
            have hh1 : 1 ≤ horizon := by
              by_cases hz : horizon = 0
              · subst hz; simp at hrh_eq; omega
              · omega
            have hmin0 : ∀ s : Nat, s < 1 → initial + (s : Int) * nv < target := by
              intro s hs
              have : s = 0 := by omega
              subst this; simpa using hit
            obtain ⟨t', ht', _, ht'h, hmin, _⟩ :=
              recoveryTimeAux_spec d initial target nv rh horizon hnet hpos hi hrh
                1 horizon hh1 (Nat.le_refl _) hmin0 (by omega)
            simp only [ht', Except.ok.injEq, Option.some.injEq] at hrec
            subst hrec
            intro s hs
            obtain ⟨rs, hrs, hrs_eq, _, _⟩ :=
              reserveAt_interp_ok hnet (by omega) hi hrh (by omega : s ≤ horizon)
            exact ⟨rs, hrs, by rw [hrs_eq]; exact hmin s hs⟩

theorem recoveryTime_none_spec {d : ReserveDynamics} {initial target : Int}
    {horizon : Nat} (hrec : recoveryTime d initial target horizon = .ok none) :
    ∀ t, t ≤ horizon → ∀ r, reserveAt d initial t = .ok r → r < target := by
  unfold recoveryTime at hrec
  by_cases hit : target ≤ initial
  · simp [hit] at hrec
  · simp only [hit, ↓reduceIte] at hrec
    cases hnet : d.net with
    | error e => simp [hnet] at hrec
    | ok nv =>
      simp only [hnet] at hrec
      split at hrec
      · intro t _ r hr
        unfold reserveAt at hr
        simp only [hnet] at hr
        obtain ⟨rfl, _⟩ := narrowOp_eq_ok hr
        have hmul : (t : Int) * nv ≤ 0 :=
          Int.mul_nonpos_of_nonneg_of_nonpos (Int.natCast_nonneg t) (by omega)
        omega
      · cases hrh : reserveAt d initial horizon with
        | error e => simp [hrh] at hrec
        | ok rh =>
          simp only [hrh] at hrec
          split at hrec
          · intro t ht r hr
            have hle := reserveAt_monotone hnet (by omega) ht hr hrh
            omega
          · cases haux : recoveryTimeAux d initial target 1 horizon with
            | error e => simp [haux] at hrec
            | ok _ => simp [haux] at hrec

theorem recoveryTime_total {d : ReserveDynamics} {initial target nv : Int}
    {horizon : Nat} (hnet : d.net = .ok nv) (hi : inI64 initial = true)
    (hhor : 0 < nv → ∃ rh, reserveAt d initial horizon = .ok rh) :
    ∃ res, recoveryTime d initial target horizon = .ok res := by
  unfold recoveryTime
  by_cases hit : target ≤ initial
  · exact ⟨some 0, by simp [hit]⟩
  · simp only [hit, ↓reduceIte, hnet]
    by_cases hle0 : nv ≤ 0
    · exact ⟨none, by simp [hle0]⟩
    · have hpos : 0 < nv := by omega
      obtain ⟨rh, hrh⟩ := hhor hpos
      simp only [hle0, ↓reduceIte, hrh]
      by_cases hlt : rh < target
      · exact ⟨none, by simp [hlt]⟩
      · have hrh_eq : rh = initial + (horizon : Int) * nv := by
          have h1 := hrh; unfold reserveAt at h1
          simp only [hnet] at h1; exact (narrowOp_eq_ok h1).1
        have hh1 : 1 ≤ horizon := by
          by_cases hz : horizon = 0
          · subst hz; simp at hrh_eq; omega
          · omega
        have hmin0 : ∀ s : Nat, s < 1 → initial + (s : Int) * nv < target := by
          intro s hs; have : s = 0 := by omega
          subst this; simpa using hit
        obtain ⟨t, ht, _⟩ :=
          recoveryTimeAux_spec d initial target nv rh horizon hnet hpos hi hrh
            1 horizon hh1 (Nat.le_refl _) hmin0 (by omega)
        exact ⟨some t, by simp [hlt, ht]⟩

end Stochology.MathVital
