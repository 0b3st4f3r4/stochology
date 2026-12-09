import Stochology.MathVitalDefs

namespace Stochology.MathVital

theorem inI64_iff (x : Int) : inI64 x = true ↔ i64Min ≤ x ∧ x ≤ i64Max := by
  simp only [inI64, Bool.and_eq_true, decide_eq_true_eq]

theorem narrowOp_eq_ok {v r : Int} (h : narrowOp v = .ok r) :
    r = v ∧ inI64 v = true := by
  unfold narrowOp at h
  split at h
  · cases h; exact ⟨rfl, ‹_›⟩
  · contradiction

theorem volatilityDrag_nonneg {ts vd : Int} (h : volatilityDrag ts = .ok vd) :
    0 ≤ vd := by
  unfold volatilityDrag at h
  split at h
  · contradiction
  · split at h
    · obtain ⟨rfl, _⟩ := narrowOp_eq_ok h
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
  obtain ⟨rfl, _⟩ := narrowOp_eq_ok hva
  obtain ⟨rfl, _⟩ := narrowOp_eq_ok hvb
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
    unfold checkedSub64 at htg
    obtain ⟨rfl, _⟩ := narrowOp_eq_ok htg
    have hvd_ok : inI64 vd = true := by
      unfold volatilityDrag at hvd
      split at hvd
      · contradiction
      · split at hvd
        · have ⟨h1, h2⟩ := narrowOp_eq_ok hvd; rw [h1]; exact h2
        · contradiction
    rw [htg']
    have hsub : ensembleGrowth drift - (drift - vd) = vd := by simp [ensembleGrowth]; omega
    simp only [narrowOp, hsub, hvd_ok, ↓reduceIte]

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
  exact ⟨d.inflow - d.outflow, by simp [ReserveDynamics.net, checkedSub64, narrowOp, hsub], rfl⟩

theorem reserveAt_zero {d : ReserveDynamics} {initial nv : Int}
    (hnet : d.net = .ok nv) (hi : inI64 initial = true) :
    reserveAt d initial 0 = .ok initial := by
  simp [reserveAt, hnet, narrowOp, hi]

theorem reserveAt_interp_ok {d : ReserveDynamics} {initial nv rh : Int} {horizon t : Nat}
    (hnet : d.net = .ok nv) (hnv : 0 ≤ nv) (hi : inI64 initial = true)
    (hrh : reserveAt d initial horizon = .ok rh) (ht : t ≤ horizon) :
    ∃ r, reserveAt d initial t = .ok r ∧ r = initial + (t : Int) * nv ∧
      initial ≤ r ∧ r ≤ rh := by
  unfold reserveAt at hrh
  simp only [hnet] at hrh
  obtain ⟨rfl, hrh_in⟩ := narrowOp_eq_ok hrh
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
  obtain ⟨rfl, _⟩ := narrowOp_eq_ok h1
  obtain ⟨rfl, _⟩ := narrowOp_eq_ok h2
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
  obtain ⟨rfl, _⟩ := narrowOp_eq_ok h1
  obtain ⟨rfl, _⟩ := narrowOp_eq_ok h2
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

end Stochology.MathVital
