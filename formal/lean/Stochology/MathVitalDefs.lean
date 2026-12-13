import Stochology.MathEpistemicTypes

namespace Stochology.MathVital


abbrev unit : Int := UNIT

structure ReserveDynamics where
  inflow : Int
  outflow : Int
  tailScale : Int
  deriving DecidableEq, Repr

def ReserveDynamics.Valid (d : ReserveDynamics) : Prop :=
  0 ≤ d.inflow ∧ 0 ≤ d.outflow ∧ 0 ≤ d.tailScale ∧
  inI64 d.inflow = true ∧ inI64 d.outflow = true ∧ inI64 d.tailScale = true

def ReserveDynamics.net (d : ReserveDynamics) : Except OperatorError Int :=
  checkedSubOp64 d.inflow d.outflow

def volatilityDrag (tailScale : Int) : Except OperatorError Int :=
  if tailScale < 0 then .error (.outOfRange "negative tailScale")
  else if inI128 (tailScale * tailScale) then
    narrowOp (Int.tdiv (tailScale * tailScale) (2 * unit))
  else .error .overflow

def timeGrowth (drift tailScale : Int) : Except OperatorError Int :=
  match volatilityDrag tailScale with
  | .error e => .error e
  | .ok vd => checkedSubOp64 drift vd

def ensembleGrowth (drift : Int) : Int := drift

def nonErgodicGap (drift tailScale : Int) : Except OperatorError Int :=
  match timeGrowth drift tailScale with
  | .error e => .error e
  | .ok tg => narrowOp (ensembleGrowth drift - tg)

def reserveAt (d : ReserveDynamics) (initial : Int) (periods : Nat) :
    Except OperatorError Int :=
  match d.net with
  | .error e => .error e
  | .ok netVal => narrowOp (initial + (periods : Int) * netVal)

def reserveAfterTail (d : ReserveDynamics) (reserve sigmas : Int) :
    Except OperatorError Int :=
  if sigmas < 0 then .error (.outOfRange "negative sigmas")
  else if inI128 (sigmas * d.tailScale) then
    narrowOp (reserve - sigmas * d.tailScale)
  else .error .overflow

def ruinedByTail (d : ReserveDynamics) (reserve sigmas : Int) :
    Except OperatorError Bool :=
  match reserveAfterTail d reserve sigmas with
  | .error e => .error e
  | .ok r => .ok (r ≤ 0)

def recoveryTimeAux (d : ReserveDynamics) (initial target : Int) (low high : Nat) :
    Except OperatorError Nat :=
  if low < high then
    let middle := low + (high - low) / 2
    match reserveAt d initial middle with
    | .error e => .error e
    | .ok r =>
      if r ≥ target then recoveryTimeAux d initial target low middle
      else recoveryTimeAux d initial target (middle + 1) high
  else .ok low
termination_by high - low
decreasing_by
  · have : (high - low) / 2 < high - low :=
      Nat.div_lt_self (by omega) (by decide)
    omega
  · omega

def recoveryTime (d : ReserveDynamics) (initial target : Int) (horizon : Nat) :
    Except OperatorError (Option Nat) :=
  if initial ≥ target then .ok (some 0)
  else
    match d.net with
    | .error e => .error e
    | .ok netVal =>
      if netVal ≤ 0 then .ok none
      else
        match reserveAt d initial horizon with
        | .error e => .error e
        | .ok rh =>
          if rh < target then .ok none
          else
            match recoveryTimeAux d initial target 1 horizon with
            | .error e => .error e
            | .ok t => .ok (some t)

def survivalCondition (ttsSurvival ttrRecovery : Int) : Bool :=
  0 ≤ ttsSurvival && 0 ≤ ttrRecovery && ttrRecovery ≤ ttsSurvival

inductive SurvivalOutcome
  | recoversInTime
  | crossesAfterRuin
  | noCrossingWithinHorizon
  deriving DecidableEq, Repr

def SurvivalOutcome.tag : SurvivalOutcome → Nat
  | .recoversInTime => 0
  | .crossesAfterRuin => 1
  | .noCrossingWithinHorizon => 2

def survivalOutcome (ttsSurvival : Int) (ttrRecovery : Option Int) : SurvivalOutcome :=
  match ttrRecovery with
  | none => .noCrossingWithinHorizon
  | some ttr =>
    if survivalCondition ttsSurvival ttr then .recoversInTime else .crossesAfterRuin


theorem volatilityDrag_nonneg {ts vd : Int} (h : volatilityDrag ts = .ok vd) :
    0 ≤ vd := by
  unfold volatilityDrag at h
  split at h
  · contradiction
  · split at h
    · obtain ⟨rfl, _⟩ := narrowOp_eq h
      have hsq : 0 ≤ ts * ts := Int.mul_nonneg (by omega) (by omega)
      exact Int.tdiv_nonneg hsq (by decide)
    · contradiction

theorem volatilityDrag_zero : volatilityDrag 0 = .ok 0 := rfl

theorem volatilityDrag_monotone {a b va vb : Int} (ha : 0 ≤ a) (hab : a ≤ b)
    (hva : volatilityDrag a = .ok va) (hvb : volatilityDrag b = .ok vb) :
    va ≤ vb := by
  unfold volatilityDrag at hva hvb
  have hna : ¬(a < 0) := by omega
  have hnb : ¬(b < 0) := by omega
  simp only [hna, hnb, ↓reduceIte] at hva hvb
  split at hva <;> try contradiction
  split at hvb <;> try contradiction
  obtain ⟨rfl, _⟩ := narrowOp_eq hva
  obtain ⟨rfl, _⟩ := narrowOp_eq hvb
  have hsq : a * a ≤ b * b :=
    Int.le_trans (Int.mul_le_mul_of_nonneg_left hab ha)
      (Int.mul_le_mul_of_nonneg_right hab (by omega))
  have ha2 : 0 ≤ a * a := Int.mul_nonneg ha ha
  have hb2 : 0 ≤ b * b := Int.mul_nonneg (by omega) (by omega)
  rw [Int.tdiv_eq_ediv_of_nonneg ha2, Int.tdiv_eq_ediv_of_nonneg hb2]
  exact Int.ediv_le_ediv (by decide) hsq

theorem nonErgodicGap_eq_volatilityDrag {drift ts tg : Int}
    (htg : timeGrowth drift ts = .ok tg) :
    nonErgodicGap drift ts = volatilityDrag ts := by
  have htg' := htg
  unfold timeGrowth at htg
  unfold nonErgodicGap
  cases hvd : volatilityDrag ts with
  | error e => simp [hvd] at htg
  | ok vd =>
    simp only [hvd] at htg
    unfold checkedSubOp64 at htg
    obtain ⟨rfl, _⟩ := narrowOp_eq htg
    have hvd_ok : inI64 vd = true := by
      unfold volatilityDrag at hvd
      split at hvd
      · contradiction
      · split at hvd
        · have ⟨h1, h2⟩ := narrowOp_eq hvd; rw [h1]; exact h2
        · contradiction
    rw [htg']
    have hsub : ensembleGrowth drift - (drift - vd) = vd := by simp [ensembleGrowth]; omega
    simp only [narrowOp, checkRange, hsub, hvd_ok, ↓reduceIte]

theorem nonErgodicGap_nonneg {drift ts g : Int}
    (hg : nonErgodicGap drift ts = .ok g) : 0 ≤ g := by
  unfold nonErgodicGap at hg
  cases htg : timeGrowth drift ts with
  | error e => simp [htg] at hg
  | ok tg =>
    have heq := nonErgodicGap_eq_volatilityDrag htg
    have h1 : volatilityDrag ts = .ok g := by
      rw [← heq]; unfold nonErgodicGap; simpa [htg] using hg
    exact volatilityDrag_nonneg h1

theorem net_ok_of_valid {d : ReserveDynamics} (hv : d.Valid) :
    ∃ nv, d.net = .ok nv ∧ nv = d.inflow - d.outflow := by
  rcases hv with ⟨hi0, ho0, _, hii, hoi, _⟩
  rw [inI64_iff] at hii hoi
  have hsub : inI64 (d.inflow - d.outflow) = true := by
    rw [inI64_iff]; simp only [i64Min, i64Max] at hii hoi ⊢; omega
  exact ⟨d.inflow - d.outflow, by simp [ReserveDynamics.net, checkedSubOp64, narrowOp, checkRange, hsub], rfl⟩

theorem reserveAt_zero {d : ReserveDynamics} {initial nv : Int}
    (hnet : d.net = .ok nv) (hi : inI64 initial = true) :
    reserveAt d initial 0 = .ok initial := by
  simp [reserveAt, hnet, narrowOp, checkRange, hi]

theorem reserveAt_interp_ok {d : ReserveDynamics} {initial nv rh : Int} {horizon t : Nat}
    (hnet : d.net = .ok nv) (hnv : 0 ≤ nv) (hi : inI64 initial = true)
    (hrh : reserveAt d initial horizon = .ok rh) (ht : t ≤ horizon) :
    ∃ r, reserveAt d initial t = .ok r ∧ r = initial + (t : Int) * nv ∧
      initial ≤ r ∧ r ≤ rh := by
  unfold reserveAt at hrh
  simp only [hnet] at hrh
  obtain ⟨rfl, hrh_in⟩ := narrowOp_eq hrh
  rw [inI64_iff] at hi hrh_in
  have ht_le : (t : Int) ≤ (horizon : Int) := Int.ofNat_le.mpr ht
  have ht0 : 0 ≤ (t : Int) * nv := Int.mul_nonneg (Int.natCast_nonneg t) hnv
  have hth : (t : Int) * nv ≤ (horizon : Int) * nv := Int.mul_le_mul_of_nonneg_right ht_le hnv
  have hin : inI64 (initial + (t : Int) * nv) = true := by
    rw [inI64_iff]; omega
  refine ⟨initial + (t : Int) * nv, ?_, rfl, by omega, by omega⟩
  simp [reserveAt, hnet, narrowOp, hin]

theorem reserveAt_monotone {d : ReserveDynamics} {initial nv r1 r2 : Int} {t1 t2 : Nat}
    (hnet : d.net = .ok nv) (hnv : 0 ≤ nv) (hle : t1 ≤ t2)
    (h1 : reserveAt d initial t1 = .ok r1) (h2 : reserveAt d initial t2 = .ok r2) :
    r1 ≤ r2 := by
  unfold reserveAt at h1 h2
  simp only [hnet] at h1 h2
  obtain ⟨rfl, _⟩ := narrowOp_eq h1
  obtain ⟨rfl, _⟩ := narrowOp_eq h2
  have ht : (t1 : Int) ≤ (t2 : Int) := Int.ofNat_le.mpr hle
  have := Int.mul_le_mul_of_nonneg_right ht hnv
  omega

theorem reserveAfterTail_antitone {d : ReserveDynamics} {res s1 s2 r1 r2 : Int}
    (hts : 0 ≤ d.tailScale) (hs1 : 0 ≤ s1) (hle : s1 ≤ s2)
    (h1 : reserveAfterTail d res s1 = .ok r1)
    (h2 : reserveAfterTail d res s2 = .ok r2) : r2 ≤ r1 := by
  unfold reserveAfterTail at h1 h2
  have hn1 : ¬(s1 < 0) := by omega
  have hn2 : ¬(s2 < 0) := by omega
  simp only [hn1, hn2, ↓reduceIte] at h1 h2
  split at h1 <;> try contradiction
  split at h2 <;> try contradiction
  obtain ⟨rfl, _⟩ := narrowOp_eq h1
  obtain ⟨rfl, _⟩ := narrowOp_eq h2
  have hm := Int.mul_le_mul_of_nonneg_right hle hts
  omega

theorem ruinedByTail_monotone {d : ReserveDynamics} {res s1 s2 r2 : Int}
    (hts : 0 ≤ d.tailScale) (hs1 : 0 ≤ s1) (hle : s1 ≤ s2)
    (h1 : ruinedByTail d res s1 = .ok true)
    (h2 : reserveAfterTail d res s2 = .ok r2) :
    ruinedByTail d res s2 = .ok true := by
  unfold ruinedByTail at h1 ⊢
  cases hr1 : reserveAfterTail d res s1 with
  | error e => simp [hr1] at h1
  | ok r1 =>
    simp only [hr1, Except.ok.injEq, decide_eq_true_eq] at h1
    have hle_r := reserveAfterTail_antitone hts hs1 hle hr1 h2
    simp only [h2, Except.ok.injEq, decide_eq_true_eq]
    omega

theorem survivalCondition_iff (tts ttr : Int) :
    survivalCondition tts ttr = true ↔ 0 ≤ tts ∧ 0 ≤ ttr ∧ ttr ≤ tts := by
  simp only [survivalCondition, Bool.and_eq_true, decide_eq_true_eq, and_assoc]

theorem survivalOutcome_trichotomy (tts : Int) (ttr : Option Int) :
    (survivalOutcome tts ttr = .noCrossingWithinHorizon ∧ ttr = none) ∨
    (survivalOutcome tts ttr = .recoversInTime ∧ ∃ v, ttr = some v ∧ 0 ≤ tts ∧ 0 ≤ v ∧ v ≤ tts) ∨
    (survivalOutcome tts ttr = .crossesAfterRuin ∧ ∃ v, ttr = some v ∧ (tts < 0 ∨ v < 0 ∨ tts < v)) := by
  cases ttr with
  | none => left; exact ⟨rfl, rfl⟩
  | some v =>
    by_cases h : survivalCondition tts v = true
    · right; left
      have hv := (survivalCondition_iff tts v).mp h
      exact ⟨by simp [survivalOutcome, h], v, rfl, hv⟩
    · right; right
      have hnv : ¬(0 ≤ tts ∧ 0 ≤ v ∧ v ≤ tts) := fun hc => h ((survivalCondition_iff tts v).mpr hc)
      refine ⟨by simp [survivalOutcome, h], v, rfl, by omega⟩

theorem survivalOutcome_tag_inj {a b : SurvivalOutcome} (h : a.tag = b.tag) : a = b := by
  cases a <;> cases b <;> simp [SurvivalOutcome.tag] at h <;> rfl

theorem survivalCondition_monotone_tts {tts1 tts2 ttr : Int}
    (hle : tts1 ≤ tts2) (h : survivalCondition tts1 ttr = true) :
    survivalCondition tts2 ttr = true := by
  rw [survivalCondition_iff] at h ⊢; omega

theorem survivalCondition_antitone_ttr {tts ttr1 ttr2 : Int}
    (h0 : 0 ≤ ttr2) (hle : ttr2 ≤ ttr1) (h : survivalCondition tts ttr1 = true) :
    survivalCondition tts ttr2 = true := by
  rw [survivalCondition_iff] at h ⊢; omega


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

private theorem recoveryTime_aux_bounds {d : ReserveDynamics} {initial target nv rh : Int}
    {horizon : Nat} (hnet : d.net = .ok nv) (hnv : 0 < nv) (hi : inI64 initial = true)
    (hit : ¬ (target ≤ initial)) (hrh : reserveAt d initial horizon = .ok rh) (htg : ¬ (rh < target)) :
    ∃ t', recoveryTimeAux d initial target 1 horizon = .ok t' ∧
      t' ≤ horizon ∧
      (∀ s : Nat, s < t' → initial + (s : Int) * nv < target) ∧
      target ≤ initial + (t' : Int) * nv := by
  have hrh_eq : rh = initial + (horizon : Int) * nv := by
    have h1 := hrh; unfold reserveAt at h1
    simp only [hnet] at h1
    exact (narrowOp_eq h1).1
  have hh1 : 1 ≤ horizon := by
    by_cases hz : horizon = 0
    · subst hz; simp at hrh_eq; omega
    · omega
  have hmin0 : ∀ s : Nat, s < 1 → initial + (s : Int) * nv < target := by
    intro s hs
    have : s = 0 := by omega
    subst this; simpa using hit
  obtain ⟨t', ht', _, ht'h, hmin, hhi⟩ :=
    recoveryTimeAux_spec d initial target nv rh horizon hnet hnv hi hrh
      1 horizon hh1 (Nat.le_refl _) hmin0 (by omega)
  exact ⟨t', ht', ht'h, hmin, hhi⟩

private theorem recoveryTime_some_spec {d : ReserveDynamics} {initial target nv : Int}
    {horizon t : Nat} (hnet : d.net = .ok nv) (hi : inI64 initial = true)
    (hrec : recoveryTime d initial target horizon = .ok (some t)) :
    t ≤ horizon ∧
    (∀ s : Nat, s < t → ∃ rs, reserveAt d initial s = .ok rs ∧ rs < target) ∧
    (∃ r, reserveAt d initial t = .ok r ∧ target ≤ r) := by
  unfold recoveryTime at hrec
  by_cases hit : target ≤ initial
  · simp only [hit, ↓reduceIte, Except.ok.injEq, Option.some.injEq] at hrec
    subst hrec
    exact ⟨Nat.zero_le _, fun s hs => by omega, initial, reserveAt_zero hnet hi, hit⟩
  · simp only [hit, ↓reduceIte, hnet] at hrec
    split at hrec
    · cases hrec
    · cases hrh : reserveAt d initial horizon with
      | error e => simp [hrh] at hrec
      | ok rh =>
        simp only [hrh] at hrec
        split at hrec
        · cases hrec
        · obtain ⟨t', ht', ht'h, hmin, _⟩ :=
            recoveryTime_aux_bounds hnet (by omega) hi hit hrh (by assumption)
          simp only [ht', Except.ok.injEq, Option.some.injEq] at hrec
          subst hrec
          obtain ⟨r, hr, _, _, _⟩ := reserveAt_interp_ok hnet (by omega) hi hrh ht'h
          refine ⟨ht'h, ?_, r, hr, by omega⟩
          intro s hs
          obtain ⟨rs, hrs, hrs_eq, _, _⟩ :=
            reserveAt_interp_ok hnet (by omega) hi hrh (by omega : s ≤ horizon)
          exact ⟨rs, hrs, by rw [hrs_eq]; exact hmin s hs⟩

theorem recoveryTime_sound {d : ReserveDynamics} {initial target nv : Int}
    {horizon t : Nat} (hnet : d.net = .ok nv) (hi : inI64 initial = true)
    (hrec : recoveryTime d initial target horizon = .ok (some t)) :
    t ≤ horizon ∧ ∃ r, reserveAt d initial t = .ok r ∧ target ≤ r :=
  let ⟨ht, _, hr⟩ := recoveryTime_some_spec hnet hi hrec
  ⟨ht, hr⟩

theorem recoveryTime_minimal {d : ReserveDynamics} {initial target : Int}
    {horizon t : Nat} (hi : inI64 initial = true)
    (hrec : recoveryTime d initial target horizon = .ok (some t)) :
    ∀ s, s < t → ∃ rs, reserveAt d initial s = .ok rs ∧ rs < target := by
  by_cases hit : target ≤ initial
  · unfold recoveryTime at hrec
    simp only [hit, ↓reduceIte, Except.ok.injEq, Option.some.injEq] at hrec
    subst hrec; intro s hs; omega
  · have hrec' := hrec
    unfold recoveryTime at hrec'
    simp only [hit, ↓reduceIte] at hrec'
    cases hnet : d.net with
    | error e => simp [hnet] at hrec'
    | ok nv => exact (recoveryTime_some_spec hnet hi hrec).2.1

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
        obtain ⟨rfl, _⟩ := narrowOp_eq hr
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
      · obtain ⟨t, ht, _⟩ := recoveryTime_aux_bounds hnet hpos hi hit hrh hlt
        exact ⟨some t, by simp [hlt, ht]⟩

end Stochology.MathVital
