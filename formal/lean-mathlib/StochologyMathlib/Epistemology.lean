module

public import Mathlib.Analysis.SpecialFunctions.Log.Deriv
public import Mathlib.Analysis.SpecialFunctions.Pow.Real
public import StochologyMathlib.CalculusSurvival
public import StochologyMathlib.StochasticVille

/-!
# Formal Epistemology of Stochology (Fifth Proposal in Philosophy of Science)

Machine-checked proofs of Theorems 1–5 underpinning the *Stochological Epistemology of Situated,
Irreversible Inquiry*:
1. `KuhnOkashaEscape` — Non-compensatory OLC-Leontief escape from the Kuhn (1977) / Arrow /
   Okasha (2011) theory-choice dilemma, catastrophic compensation in weighted-sum and product rules,
   and non-masking of the ex-post co-diagnostic pair `(M_Leontief, Θ_basin)`.
2. `FleckActivePassive` — Ludwik Fleck's (1935/1979) active vs. passive connections,
   *Harmonie der Täuschungen* as simulator-discrepancy non-identifiability (Kennedy & O'Hagan 2001),
   finite-time absorbing-barrier refutation of radical relativism, and journal vs. handbook science.
3. `PreSealIntercollective` — Observational equivalence of pre-seal premise rigging (`PRI`) under
   closed esoteric custody, mathematical necessity of discriminating information outside closed
   custody, a sufficient zero-discount veridical external-observation witness instantiation
   (Fleck / Feyerabend / Fricker / Longino), and unbounded exponential reopening bonds against
   serial frame-laundering.
4. `NonCommutingValves` — Strict non-commutation of the four epistemological valves (Feyerabend,
   Fleck/Kuhn/da Costa, Lakatos, Popper/Mayo) plus vital-clock preemption (`TTS ≤ TTR`),
   Lakatosian uniform Ville-safe deflation vs. divergent post-hoc harmonic tweaks, and dual-clock
   absorbing ruin ahead of retrospective historical appraisal.
5. `DenkzwangVsAgnotology` — Formal diagnostic separation between organic *Denkzwang* (Fleck) and
   adversarial agnotology (delay-rent dominance `T_d > T_d*`, discount-rate sharpening,
   split-ledger cost-loss threshold separation, Frickerian testimonial-discount attenuation and
   hyperbolic latency blow-up).

Zero `sorry`, zero custom axioms, warning-free Lean 4.36.0 module.
-/

@[expose] public section

namespace StochologyMathlib.Epistemology

open Filter MeasureTheory ProbabilityTheory Real Topology

/-! ### Theorem 1: Non-Compensatory OLC-Leontief Escape from the Kuhn–Arrow–Okasha Dilemma -/

section KuhnOkashaEscape

/-- Non-compensatory three-axis Leontief bottleneck `min(e, min(v, g))`. -/
def leontiefMin (e v g : ℝ) : ℝ := min e (min v g)

/-- **OLC Equivariance (Sen 1970; d'Aspremont & Gevers 1977; Roberts 1980)**: any common strictly
monotone recoding commutes with `leontiefMin`. -/
theorem leontiefMin_olc_map {φ : ℝ → ℝ} (hφ : StrictMono φ) (e v g : ℝ) :
    leontiefMin (φ e) (φ v) (φ g) = φ (leontiefMin e v g) := by
  unfold leontiefMin
  rw [hφ.monotone.map_min, hφ.monotone.map_min]

/-- **OLC Ranking Invariance**: the ranking induced by `leontiefMin` is invariant under every
common strictly monotone transformation across the three axes. -/
theorem leontiefMin_olc_order_invariant {φ : ℝ → ℝ} (hφ : StrictMono φ)
    (e₁ v₁ g₁ e₂ v₂ g₂ : ℝ) :
    leontiefMin (φ e₁) (φ v₁) (φ g₁) ≤ leontiefMin (φ e₂) (φ v₂) (φ g₂) ↔
      leontiefMin e₁ v₁ g₁ ≤ leontiefMin e₂ v₂ g₂ := by
  rw [leontiefMin_olc_map hφ, leontiefMin_olc_map hφ]
  exact hφ.le_iff_le

/-- **Strict Pareto (on all three axes)** for `leontiefMin`. -/
theorem leontiefMin_strict_pareto {e₁ v₁ g₁ e₂ v₂ g₂ : ℝ}
    (he : e₁ < e₂) (hv : v₁ < v₂) (hg : g₁ < g₂) :
    leontiefMin e₁ v₁ g₁ < leontiefMin e₂ v₂ g₂ := by
  unfold leontiefMin
  exact lt_min (lt_of_le_of_lt (min_le_left _ _) he)
    (lt_min (lt_of_le_of_lt (le_trans (min_le_right _ _) (min_le_left _ _)) hv)
      (lt_of_le_of_lt (le_trans (min_le_right _ _) (min_le_right _ _)) hg))

/-- **Anonymity** of `leontiefMin` under coordinate swaps and cyclic permutations. -/
theorem leontiefMin_perm_invariant (e v g : ℝ) :
    leontiefMin v e g = leontiefMin e v g ∧
      leontiefMin e g v = leontiefMin e v g ∧
      leontiefMin v g e = leontiefMin e v g := by
  unfold leontiefMin
  refine ⟨by rw [← min_assoc, min_comm v e, min_assoc],
    by rw [min_comm g v], ?_⟩
  rw [min_comm g e, ← min_assoc, min_comm v e, min_assoc]

/-- **Zero-Barrier Sensitivity**: collapse of any single non-negative axis forces
`leontiefMin = 0`, regardless of ceiling surpluses on the other two axes. -/
theorem leontiefMin_zero_barrier {e v g : ℝ} (he : 0 ≤ e) (hv : 0 ≤ v) (hg : 0 ≤ g)
    (hzero : e = 0 ∨ v = 0 ∨ g = 0) :
    leontiefMin e v g = 0 := by
  unfold leontiefMin
  rcases hzero with rfl | rfl | rfl
  · exact min_eq_left (le_min hv hg)
  · simp [min_eq_left hg, min_eq_right he]
  · simp [min_eq_right hv, min_eq_right he]

/-- **Catastrophic Compensation in Weighted Sums**: every strictly positive convex weight vector
masks total failure `(1, 1, 0)` with a strictly positive score `1 - w₃ > 0`, and admits an
unbalanced state `(1, 1, w)` with `0 < w < m` strictly beating the balanced state `(m, m, m)`. -/
theorem weighted_sum_catastrophic_compensation {w₁ w₂ w₃ m : ℝ}
    (hw₁ : 0 < w₁) (hw₂ : 0 < w₂) (hw₃ : 0 < w₃) (hsum : w₁ + w₂ + w₃ = 1)
    (hm0 : 0 < m) (hm1 : m < 1) :
    (w₁ * 1 + w₂ * 1 + w₃ * 0 = 1 - w₃ ∧ 0 < 1 - w₃) ∧
      ∃ w : ℝ, 0 < w ∧ w < m ∧ m < w₁ * 1 + w₂ * 1 + w₃ * w := by
  have hmask : w₁ * 1 + w₂ * 1 + w₃ * 0 = 1 - w₃ := by linarith
  have hpos : 0 < 1 - w₃ := by linarith
  let thresh : ℝ := 1 - (1 - m) / w₃
  have hthresh_lt_m : thresh < m := by
    have hdiff : m - thresh = (1 - m) * (1 - w₃) / w₃ := by
      simp only [thresh]
      field_simp [hw₃.ne']
      ring
    have : 0 < m - thresh := by
      rw [hdiff]
      exact div_pos (mul_pos (sub_pos.mpr hm1) hpos) hw₃
    linarith
  let w : ℝ := max (m / 2) ((m + thresh) / 2)
  refine ⟨⟨hmask, hpos⟩, w, ?_, ?_, ?_⟩
  · exact lt_of_lt_of_le (by linarith : 0 < m / 2) (le_max_left _ _)
  · exact max_lt (by linarith) (by linarith)
  · have hw_gt_thresh : thresh < w :=
      lt_of_lt_of_le (by linarith : thresh < (m + thresh) / 2) (le_max_right _ _)
    have hmul' : 1 - w < (1 - m) / w₃ := by linarith [show thresh = 1 - (1 - m) / w₃ from rfl]
    have hmul : w₃ * (1 - w) < 1 - m := (lt_div_iff₀' hw₃).mp hmul'
    linarith

/-- **Catastrophic Compensation in Product / Geometric-Mean Rules**: for every `m ∈ (0, 1)`,
there exists `w ∈ (0, m)` with `1 * 1 * w > m^3`, letting surplus on two axes offset a weaker
third axis. -/
theorem product_catastrophic_compensation {m : ℝ} (hm0 : 0 < m) (hm1 : m < 1) :
    ∃ w : ℝ, 0 < w ∧ w < m ∧ m ^ 3 < 1 * 1 * w := by
  have hm3_lt : m ^ 3 < m := by
    have hsq : m ^ 2 < 1 := by nlinarith
    nlinarith
  refine ⟨(m ^ 3 + m) / 2, by positivity, by linarith, by linarith⟩

/-- Direct bridge to `CalculusSurvival.leontief_cube_lt_product_survival`: on `(0, 1)`, the
Leontief box survival `(1 - t)^3` lies strictly below the product-threshold survival volume
`V_prod(t^3) = 1 - productThresholdCDF (t^3)` (note: `productThresholdCDF(c) = P(XYZ ≤ c)` is the
failure CDF, so `1 - productThresholdCDF(c) = P(XYZ ≥ c)` is survival; asymptotic ratios are
`lim_{t→1⁻} V_prod(t) / (1 - t)^3 = 1/6` vs. `lim_{t→1⁻} V_prod(t^3) / (1 - t)^3 = 9/2`). -/
theorem leontief_cube_lt_product_threshold_survival {t : ℝ} (ht0 : 0 < t) (ht1 : t < 1) :
    (1 - t) ^ 3 < 1 - StochologyMathlib.Calculus.productThresholdCDF (t ^ 3) :=
  StochologyMathlib.Calculus.leontief_cube_lt_product_survival ht0 ht1

/-- **Strict Bottleneck-Dominance Refinement**: any aggregator `F` sandwiched by the diagonal of
its bottleneck and strictly monotone on the diagonal strictly ranks every state with smaller
`leontiefMin` below every state with larger `leontiefMin`. (Note: imposing `hupper` and `hlower`
jointly enforces bottleneck-indifference — excluding leximin tie-breaking on non-bottleneck
axes.) -/
theorem leontief_order_strict_refinement (F : ℝ → ℝ → ℝ → ℝ)
    (hdiag_mono : StrictMono (fun m => F m m m))
    (hupper : ∀ e v g, F e v g ≤ F (leontiefMin e v g) (leontiefMin e v g) (leontiefMin e v g))
    (hlower : ∀ e v g, F (leontiefMin e v g) (leontiefMin e v g) (leontiefMin e v g) ≤ F e v g)
    {e₁ v₁ g₁ e₂ v₂ g₂ : ℝ}
    (hlt : leontiefMin e₁ v₁ g₁ < leontiefMin e₂ v₂ g₂) :
    F e₁ v₁ g₁ < F e₂ v₂ g₂ := by
  calc F e₁ v₁ g₁
      ≤ F (leontiefMin e₁ v₁ g₁) (leontiefMin e₁ v₁ g₁) (leontiefMin e₁ v₁ g₁) := hupper _ _ _
    _ < F (leontiefMin e₂ v₂ g₂) (leontiefMin e₂ v₂ g₂) (leontiefMin e₂ v₂ g₂) := hdiag_mono hlt
    _ ≤ F e₂ v₂ g₂ := hlower _ _ _

/-- **Bottleneck-Indifferent Preorder Lemma**: an aggregator sandwiched by its bottleneck diagonal
(hence assuming `F(e, v, g) = F(m, m, m)` at `m = leontiefMin e v g`) with strictly monotone
diagonal induces the exact same preorder as `leontiefMin` (and equals `leontiefMin` pointwise when
idempotent on the diagonal). This characterizes maximin/bottleneck-indifferent rules, excluding
leximin tie-breaking, and applies across the three Triad planes rather than inside `S_epi`. -/
theorem leontief_order_unique_of_noncompensatory_tie (F : ℝ → ℝ → ℝ → ℝ)
    (hdiag_mono : StrictMono (fun m => F m m m))
    (hupper : ∀ e v g, F e v g ≤ F (leontiefMin e v g) (leontiefMin e v g) (leontiefMin e v g))
    (hlower : ∀ e v g, F (leontiefMin e v g) (leontiefMin e v g) (leontiefMin e v g) ≤ F e v g) :
    (∀ e₁ v₁ g₁ e₂ v₂ g₂, F e₁ v₁ g₁ ≤ F e₂ v₂ g₂ ↔
      leontiefMin e₁ v₁ g₁ ≤ leontiefMin e₂ v₂ g₂) ∧
    ((∀ m, F m m m = m) → ∀ e v g, F e v g = leontiefMin e v g) := by
  have heq : ∀ e v g, F e v g = F (leontiefMin e v g) (leontiefMin e v g) (leontiefMin e v g) :=
    fun e v g => le_antisymm (hupper e v g) (hlower e v g)
  refine ⟨fun e₁ v₁ g₁ e₂ v₂ g₂ => ?_, fun hid e v g => ?_⟩
  · rw [heq e₁ v₁ g₁, heq e₂ v₂ g₂]
    exact hdiag_mono.le_iff_le
  · rw [heq e v g, hid]

/-- **Co-Diagnostic Non-Masking**: in the componentwise order on `(M_Leontief, Θ_basin)`, a state
with ruptured reception perimeter `(M₁, 0)` never dominates any state `(M₂, Θ)` with `Θ > 0`,
whereas every strictly positive convex blend `α * M + (1 - α) * Θ` lets `(1, 0)` beat `(m, m)`
whenever `m < α`. -/
theorem codiagnostic_non_masking {α m M₁ M₂ Θ : ℝ} (hΘ : 0 < Θ)
    (_hα0 : 0 < α) (_hα1 : α < 1) (hm : m < α) :
    ¬ (M₂ ≤ M₁ ∧ Θ ≤ 0) ∧ α * m + (1 - α) * m < α * 1 + (1 - α) * 0 := by
  refine ⟨fun ⟨_, h⟩ => by linarith, by linarith⟩

end KuhnOkashaEscape

/-! ### Theorem 2: Fleck's Active vs. Passive Connections & Journal vs. Handbook Science -/

section FleckActivePassive

/-- **Fleckian Passive Resistance Floor (Irreducible Type III Regret)**: once a collective fixes
an active frame `[L₀, U₀]`, any omitted true state `ω★` separated from `[L₀, U₀]` by gap `g > 0`
imposes squared regret at least `g^2` for every in-frame action `a ∈ [L₀, U₀]` and every
non-negative estimation variance `V ≥ 0` (persisting even as `V → 0`). -/
theorem fleck_passive_resistance_floor {L₀ U₀ a ωstar g V : ℝ}
    (haL : L₀ ≤ a) (haU : a ≤ U₀) (hg : 0 < g) (hV : 0 ≤ V)
    (hgap : ωstar ≤ L₀ - g ∨ U₀ + g ≤ ωstar) :
    g ^ 2 ≤ V + (a - ωstar) ^ 2 := by
  rcases hgap with hleft | hright
  · have : g ≤ a - ωstar := by linarith
    nlinarith
  · have : g ≤ ωstar - a := by linarith
    nlinarith

/-- **Harmonie der Täuschungen (Simulator-Discrepancy Non-Identifiability)**: mirroring Kennedy &
O'Hagan (2001), for any parameter shift `θ₁ ↦ θ₂` within the active conceptual net, there exists
a compensating discrepancy `δ₂` leaving all in-frame observations identically unchanged while
missing physics remains unexposed. -/
theorem fleck_harmony_of_illusions_nonidentifiability {X Θ : Type*}
    (η : X → Θ → ℝ) (θ₁ θ₂ : Θ) (δ₁ : X → ℝ) :
    ∃ δ₂ : X → ℝ, ∀ x : X, η x θ₂ + δ₂ x = η x θ₁ + δ₁ x := by
  refine ⟨fun x => δ₁ x - (η x θ₂ - η x θ₁), fun x => by ring⟩

/-- **Absorbing-Barrier Refutation of Radical Relativism**: even under perfect intracollective
harmony inside the frame, persistent passive loss `≥ g^2 > 0` per step exhausts any finite vital
reserve `R₀ > 0` strictly below zero in finite time `T`. -/
theorem fleck_absorbing_barrier_refutes_relativism {R₀ g : ℝ} (_hR : 0 < R₀) (hg : 0 < g)
    (loss : ℕ → ℝ) (hloss : ∀ t, g ^ 2 ≤ loss t) :
    ∃ T : ℕ, R₀ - ∑ t ∈ Finset.range T, loss t < 0 := by
  let T : ℕ := Nat.floor (R₀ / g ^ 2) + 1
  refine ⟨T, ?_⟩
  have hsum_ge : (T : ℝ) * g ^ 2 ≤ ∑ t ∈ Finset.range T, loss t := by
    calc (T : ℝ) * g ^ 2
        = ∑ _t ∈ Finset.range T, g ^ 2 := by simp [Finset.sum_const, nsmul_eq_mul]
      _ ≤ ∑ t ∈ Finset.range T, loss t := Finset.sum_le_sum fun t _ => hloss t
  have hT_gt : R₀ / g ^ 2 < (T : ℝ) := by
    simpa [T, Nat.cast_add, Nat.cast_one] using Nat.lt_floor_add_one (R₀ / g ^ 2)
  have hg2 : 0 < g ^ 2 := by positivity
  have hR_lt : R₀ < (T : ℝ) * g ^ 2 := (div_lt_iff₀ hg2).mp hT_gt
  linarith

/-- Fleck's journal-science (`Zeitschriftenwissenschaft`) epistemic states mapped to Belnap–Dunn
four-valued logic (`FDE`): `neither` (gap), `true`, `false`, `both` (live anomaly glut). -/
inductive JournalState
  | neither
  | true
  | false
  | both
  deriving DecidableEq

/-- Archive-to-world actuation gate: requires classical consistency certificate `circ = true`
and a consistent state (`true` or `false`); live anomalies (`both`) cannot actuate `P₁`. -/
def actuationAllowed (s : JournalState) (circ : Bool) : Bool :=
  circ && (s == .true || s == .false)

/-- Premature handbook smoothing (`Handbuchwissenschaft` overwrite) collapsing `both` into
`true`. -/
def handbookOverwrite : JournalState → JournalState
  | .both => .true
  | s => s

/-- **Paraconsistent Journal Containment**: an uncertified live anomaly (`both`, `circ = false`)
and even a falsely certified `both` are blocked from actuating the physical world `P₁`. -/
theorem paraconsistent_journal_blocks_actuation :
    actuationAllowed .both false = false ∧ actuationAllowed .both true = false := by
  decide

/-- **Handbook Smoothing Erases Dissent**: `handbookOverwrite` is non-injective, destroying the
distinction between uncontested fact (`true`) and active anomaly (`both`). -/
theorem handbook_overwrite_erases_dissent :
    handbookOverwrite .both = handbookOverwrite .true ∧ JournalState.both ≠ JournalState.true := by
  decide

end FleckActivePassive

/-! ### Theorem 3: Pre-Seal Observational Equivalence & Necessity of Intercollective Circulation -/

section PreSealIntercollective

/-- Epistemic shortfall component of the Premise Rigging Index (`PRI`), guarded for `wTrue > 0`. -/
noncomputable def cEpi (wDisp wTrue : ℝ) : ℝ := if 0 < wTrue then 1 - wDisp / wTrue else 0

/-- Spillover shortfall component of the Premise Rigging Index (`PRI`). -/
noncomputable def cSpill (dDisp dTrue : ℝ) : ℝ := if 0 < dTrue then 1 - dDisp / dTrue else 0

/-- Premise Rigging Index (`PRI`) from Ch. 58 / Appendix A §A.3 item 20a. -/
noncomputable def pri (wDisp wTrue dDisp dTrue : ℝ) : ℝ :=
  max (cEpi wDisp wTrue) (cSpill dDisp dTrue)

/-- **Pre-Seal Observational Equivalence (`PRI`)**: for every disclosed dossier `(wDisp, dDisp)`
with `wDisp > 0, dDisp ≥ 0` and every rigging fraction `α_PRI ∈ [0, 1)`, under unbounded true
support there exists an underlying true pair `(wTrue, dTrue)` producing the exact same disclosed
dossier with `PRI = α_PRI`, while `(wDisp, dDisp)` itself has `PRI = 0`. -/
theorem preseal_observational_equivalence_pri {wDisp dDisp α : ℝ}
    (hw : 0 < wDisp) (hd : 0 ≤ dDisp) (hα0 : 0 ≤ α) (hα1 : α < 1) :
    pri wDisp wDisp dDisp dDisp = 0 ∧
      ∃ wTrue dTrue : ℝ, wDisp ≤ wTrue ∧ dDisp ≤ dTrue ∧ pri wDisp wTrue dDisp dTrue = α := by
  have hone : 0 < 1 - α := sub_pos.mpr hα1
  have hzero : pri wDisp wDisp dDisp dDisp = 0 := by
    unfold pri cEpi cSpill
    rw [ite_eq_left hw, div_self hw.ne', sub_self]
    by_cases hd0 : 0 < dDisp
    · rw [ite_eq_left hd0, div_self hd0.ne', sub_self, max_self]
    · rw [ite_eq_right hd0, max_self]
  refine ⟨hzero, wDisp / (1 - α), dDisp / (1 - α), ?_, ?_, ?_⟩
  · exact (le_div_iff₀ hone).mpr (by nlinarith)
  · exact (le_div_iff₀ hone).mpr (by nlinarith)
  · unfold pri cEpi cSpill
    have hwt : 0 < wDisp / (1 - α) := div_pos hw hone
    have hce : 1 - wDisp / (wDisp / (1 - α)) = α := by
      field_simp [hw.ne', hone.ne']
      ring
    rw [ite_eq_left hwt, hce]
    by_cases hd0 : 0 < dDisp
    · have hdt : 0 < dDisp / (1 - α) := div_pos hd0 hone
      rw [ite_eq_left hdt]
      have hcs : 1 - dDisp / (dDisp / (1 - α)) = α := by
        field_simp [hd0.ne', hone.ne']
        ring
      rw [hcs, max_self]
    · have hdeq : dDisp = 0 := le_antisymm (not_lt.mp hd0) hd
      subst hdeq
      simp [max_eq_left hα0]

/-- **Blindness of Closed Esoteric Custody (Channel-Factoring Theorem)**: for any two probability
laws `P₀` (honest, `PRI = 0` a.s. on dossier observables) and `P₁` (rigged, `PRI = α_PRI` a.s. on
dossier observables) over full dossiers `Dossier` pushed through a measurable disclosure/custody
map `custody : Dossier → Seal` whose induced seal marginals coincide
(`Measure.map custody P₁ = Measure.map custody P₀`), every measurable audit test `test : Seal → ℝ`
bounded in `[0, 1]` with Type I level `∫ s, test s ∂(Measure.map custody P₀) ≤ αTest` has
identical power `≤ αTest` on both the pushed seal law and the pulled-back dossier law. -/
theorem esoteric_audit_power_le_alpha {Dossier Seal : Type*}
    [MeasurableSpace Dossier] [MeasurableSpace Seal]
    {P₀ P₁ : Measure Dossier} [IsProbabilityMeasure P₀] [IsProbabilityMeasure P₁]
    (wDispObs dDispObs wTrueObs dTrueObs : Dossier → ℝ)
    (custody : Dossier → Seal) (hcust : Measurable custody)
    (hfactor : Measure.map custody P₁ = Measure.map custody P₀)
    (test : Seal → ℝ) (htest_meas : Measurable test)
    (htest_bound : ∀ s, 0 ≤ test s ∧ test s ≤ 1)
    {α αTest : ℝ}
    (hpri0 : ∀ᵐ d ∂P₀, pri (wDispObs d) (wTrueObs d) (dDispObs d) (dTrueObs d) = 0)
    (hpri1 : ∀ᵐ d ∂P₁, pri (wDispObs d) (wTrueObs d) (dDispObs d) (dTrueObs d) = α)
    (htypeI : ∫ s, test s ∂(Measure.map custody P₀) ≤ αTest) :
    (∀ᵐ d ∂P₀, pri (wDispObs d) (wTrueObs d) (dDispObs d) (dTrueObs d) = 0) ∧
    (∀ᵐ d ∂P₁, pri (wDispObs d) (wTrueObs d) (dDispObs d) (dTrueObs d) = α) ∧
    ∫ s, test s ∂(Measure.map custody P₁) ≤ αTest ∧
    ∫ d, test (custody d) ∂P₁ ≤ αTest ∧
    0 ≤ ∫ s, test s ∂(Measure.map custody P₁) ∧
    ∫ s, test s ∂(Measure.map custody P₁) ≤ 1 := by
  have : IsProbabilityMeasure (Measure.map custody P₁) :=
    ⟨by rw [Measure.map_apply hcust MeasurableSet.univ, Set.preimage_univ, measure_univ]⟩
  have hseal_le : ∫ s, test s ∂(Measure.map custody P₁) ≤ αTest := by
    rwa [hfactor]
  have hpull_eq : ∫ d, test (custody d) ∂P₁ = ∫ s, test s ∂(Measure.map custody P₁) :=
    (integral_map hcust.aemeasurable htest_meas.aestronglyMeasurable).symm
  have hnonneg : 0 ≤ ∫ s, test s ∂(Measure.map custody P₁) :=
    integral_nonneg fun s => (htest_bound s).1
  have hint_test : Integrable test (Measure.map custody P₁) := by
    refine Integrable.of_bound htest_meas.aestronglyMeasurable 1 (Eventually.of_forall fun s => ?_)
    rw [Real.norm_of_nonneg (htest_bound s).1]
    exact (htest_bound s).2
  have hle_one : ∫ s, test s ∂(Measure.map custody P₁) ≤ 1 := by
    calc ∫ s, test s ∂(Measure.map custody P₁)
        ≤ ∫ _s, (1 : ℝ) ∂(Measure.map custody P₁) :=
          integral_mono hint_test (integrable_const 1) fun s => (htest_bound s).2
      _ = 1 := by simp
  exact ⟨hpri0, hpri1, hseal_le, hpull_eq.trans_le hseal_le, hnonneg, hle_one⟩

/-- **Coupled Paired-Laws Witness for Pre-Seal Equivalence**: constructs two distinct dossier
probability laws `P₀ = δ_false` (`PRI = 0` a.s.) and `P₁ = δ_true` (`PRI = α` a.s.) over
`Dossier := Bool` with observables directly realizing `(wDisp, dDisp)` on both and
`(wTrue, dTrue)` on `true` from `preseal_observational_equivalence_pri`, exposing probability
normalization, disclosed-coordinate bindings, and admissibility of the true coordinates, such that
every measurable disclosure channel `sealOfDisp : ℝ × ℝ → Seal` produces identical pushed seal
marginals and bounds every measurable `[0, 1]`-valued custody-only test by its Type I level
`αTest`. -/
theorem preseal_paired_laws_witness {Seal : Type*} [MeasurableSpace Seal]
    (sealOfDisp : ℝ × ℝ → Seal) (hseal : Measurable sealOfDisp)
    {wDisp dDisp α : ℝ} (hw : 0 < wDisp) (hd : 0 ≤ dDisp) (hα0 : 0 ≤ α) (hα1 : α < 1) :
    ∃ (P₀ P₁ : @Measure Bool ⊤)
      (wDispObs dDispObs wTrueObs dTrueObs : Bool → ℝ)
      (custody : Bool → Seal),
      @IsProbabilityMeasure Bool ⊤ P₀ ∧
      @IsProbabilityMeasure Bool ⊤ P₁ ∧
      P₀ ≠ P₁ ∧
      (∀ d, wDispObs d = wDisp ∧ dDispObs d = dDisp) ∧
      (wTrueObs false = wDisp ∧ dTrueObs false = dDisp) ∧
      (wDisp ≤ wTrueObs true ∧ dDisp ≤ dTrueObs true) ∧
      (∀ d, custody d = sealOfDisp (wDispObs d, dDispObs d)) ∧
      @Measure.map Bool Seal ⊤ _ custody P₁ =
        @Measure.map Bool Seal ⊤ _ custody P₀ ∧
      (∀ᵐ d ∂P₀, pri (wDispObs d) (wTrueObs d) (dDispObs d) (dTrueObs d) = 0) ∧
      (∀ᵐ d ∂P₁, pri (wDispObs d) (wTrueObs d) (dDispObs d) (dTrueObs d) = α) ∧
      ∀ (test : Seal → ℝ), Measurable test → (∀ s, 0 ≤ test s ∧ test s ≤ 1) →
        ∀ αTest : ℝ,
          ∫ s, test s ∂(@Measure.map Bool Seal ⊤ _ custody P₀) ≤ αTest →
          ∫ d, test (custody d) ∂P₁ ≤ αTest := by
  let _ : MeasurableSpace Bool := ⊤
  obtain ⟨hpri_zero, wTrue, dTrue, hw_le, hd_le, hpri_alpha⟩ :=
    preseal_observational_equivalence_pri hw hd hα0 hα1
  let P₀ : Measure Bool := Measure.dirac false
  let P₁ : Measure Bool := Measure.dirac true
  let wDispObs : Bool → ℝ := fun _ => wDisp
  let dDispObs : Bool → ℝ := fun _ => dDisp
  let wTrueObs : Bool → ℝ := fun b => if b then wTrue else wDisp
  let dTrueObs : Bool → ℝ := fun b => if b then dTrue else dDisp
  let custody : Bool → Seal := fun b => sealOfDisp (wDispObs b, dDispObs b)
  have hcust_meas : Measurable custody :=
    hseal.comp (measurable_const.prodMk measurable_const)
  have hprob0 : IsProbabilityMeasure P₀ := inferInstanceAs (IsProbabilityMeasure (Measure.dirac false))
  have hprob1 : IsProbabilityMeasure P₁ := inferInstanceAs (IsProbabilityMeasure (Measure.dirac true))
  have hne : P₀ ≠ P₁ := by
    intro h
    have hev := congrArg (fun m : Measure Bool => m {false}) h
    simp [P₀, P₁] at hev
  have hmap : Measure.map custody P₁ = Measure.map custody P₀ := by
    refine Measure.ext fun s hs => ?_
    simp only [P₀, P₁, Measure.map_apply hcust_meas hs,
      Measure.dirac_apply' _ (hcust_meas hs)]
    rfl
  have hp0 : ∀ᵐ d ∂P₀, pri (wDispObs d) (wTrueObs d) (dDispObs d) (dTrueObs d) = 0 := by
    rw [ae_dirac_iff (by trivial : MeasurableSet ({x | pri (wDispObs x) (wTrueObs x) (dDispObs x) (dTrueObs x) = 0}))]
    simpa [wDispObs, dDispObs, wTrueObs, dTrueObs] using hpri_zero
  have hp1 : ∀ᵐ d ∂P₁, pri (wDispObs d) (wTrueObs d) (dDispObs d) (dTrueObs d) = α := by
    rw [ae_dirac_iff (by trivial : MeasurableSet ({x | pri (wDispObs x) (wTrueObs x) (dDispObs x) (dTrueObs x) = α}))]
    simpa [wDispObs, dDispObs, wTrueObs, dTrueObs] using hpri_alpha
  refine ⟨P₀, P₁, wDispObs, dDispObs, wTrueObs, dTrueObs, custody, hprob0, hprob1, hne,
    fun _ => ⟨rfl, rfl⟩, ⟨rfl, rfl⟩, ⟨hw_le, hd_le⟩, fun _ => rfl, hmap, hp0, hp1, ?_⟩
  intro test htest_meas htest_bound αTest htypeI
  exact (esoteric_audit_power_le_alpha wDispObs dDispObs wTrueObs dTrueObs custody hcust_meas
    hmap test htest_meas htest_bound hp0 hp1 htypeI).2.2.2.1

/-- **Out-of-Custody Witness Breaks Observational Equivalence (Sufficient Instantiation)**: a
veridical, non-fabricated external/exoteric witness directly observing both true uncertainty width
`wTrue` and true external harm `dTrue` with a non-forgeable zero status discount (`δ_status = 0`)
detects *either* epistemic omission (`wDisp < wTrue`) *or* spillover-only omission
(`dDisp < dTrue`) with power `1 > αTest` while keeping Type I error `0 ≤ αTest` at `PRI = 0`.
(Note: this establishes sufficiency of veridical zero-discount intercollective access as an
instantiation of the necessary requirement for discriminating information not factoring through the
closed custody map.) -/
theorem intercollective_witness_breaks_equivalence {wDisp wTrue dDisp dTrue δStatus αTest : ℝ}
    (hαt0 : 0 ≤ αTest) (hαt1 : αTest < 1)
    (hδ0 : δStatus = 0)
    (hrigged : wDisp < wTrue ∨ dDisp < dTrue) :
    let witnessTest : (ℝ × ℝ) × (ℝ × ℝ) → ℝ :=
      fun p => if δStatus = 0 ∧ (p.1.1 < p.2.1 ∨ p.1.2 < p.2.2) then 1 else 0
    witnessTest ((wDisp, dDisp), (wDisp, dDisp)) ≤ αTest ∧
      αTest < witnessTest ((wDisp, dDisp), (wTrue, dTrue)) := by
  dsimp only
  refine ⟨by simp [hαt0], ?_⟩
  simp [hδ0, hrigged, hαt1]

/-- Exponentially escalating reopening bond `τ_reopen(r) = 2^r * τ_min` keyed to consolidated
omission count `r`. -/
noncomputable def reopenBond (τMin : ℝ) (r : ℕ) : ℝ := (2 : ℝ) ^ r * τMin

theorem reopenBond_strictMono {τMin : ℝ} (hτ : 0 < τMin) : StrictMono (reopenBond τMin) := by
  intro a b hab
  unfold reopenBond
  have hpow : (2 : ℝ) ^ a < (2 : ℝ) ^ b := pow_lt_pow_right₀ (by norm_num : (1 : ℝ) < 2) hab
  exact mul_lt_mul_of_pos_right hpow hτ

/-- **Serial Frame-Laundering Termination**: for any positive base bond `τ_min > 0` and any finite
attachable wealth `W`, repeated omissions exhaust `W` in finitely many reopenings. -/
theorem reopenBond_unbounded {τMin W : ℝ} (hτ : 0 < τMin) :
    ∃ r : ℕ, W < reopenBond τMin r := by
  obtain ⟨r, hr⟩ := pow_unbounded_of_one_lt (W / τMin) (by norm_num : (1 : ℝ) < 2)
  refine ⟨r, ?_⟩
  unfold reopenBond
  exact (div_lt_iff₀ hτ).mp hr

end PreSealIntercollective

/-! ### Theorem 4: Non-Commutation of the Four Epistemological Valves & Dual-Clock Demarcation -/

section NonCommutingValves

/-- Ordered epistemological verdicts emitted by the four-valve discovery circuit plus vital
preemption. -/
inductive EpistemicVerdict
  | algedonicHalt
  | frameReopenQuarantine
  | paraconsistentQuarantine
  | degeneratingReject
  | corroborated
  | uncorroborated
  deriving DecidableEq

/-- Minimal typed inquiry state feeding the four epistemological valves and vital clock.
`tts` denotes the certified lower bound `ttsLower` on survival time (specializing to exact
`TTS_survival` when known); `clocksCertified = true` asserts that both `tts` and `ttr` are
independently certified finite positive reals (never undefined, unbounded, or lineage-supplied). -/
structure InquiryState where
  frameOpen : Bool
  archive : JournalState
  kPatches : ℕ
  kMax : ℕ
  eWealth : ℝ
  alphaTest : ℝ
  tts : ℝ
  ttr : ℝ
  clocksCertified : Bool

/-- Helper implementing the Lakatos-deflated Popper–Mayo severity decision (Valve 4), fail-closed
whenever `alphaTest ∉ (0, 1)` or `eWealth < 0`. -/
noncomputable def severeDecision (st : InquiryState) : EpistemicVerdict :=
  if 0 < st.alphaTest ∧ st.alphaTest < 1 ∧ 0 ≤ st.eWealth then
    if 1 / st.alphaTest ≤ st.eWealth / (st.kMax + 1 : ℝ) then .corroborated else .uncorroborated
  else .uncorroborated

/-- **Canonical Non-Commuting Discovery Circuit**:
1. Vital clock preemption (`B₁`: `!clocksCertified ∨ tts ≤ 0 ∨ ttr ≤ 0 ∨ tts ≤ ttr`),
2. Valve 1 (`V₁`): Feyerabend/Fleck frame opening (`!frameOpen`),
3. Valve 2 (`V₂`): Fleck/Kuhn/da Costa paraconsistent quarantine (`archive = .both ∨ archive = .neither`),
   with already-refuted claims (`archive = .false`) returned as `.uncorroborated`,
4. Valve 3 (`V₃`): Lakatosian ex-ante protective-belt budget (`kMax < kPatches`),
5. Valve 4 (`V₄`): Popper–Mayo severe test under uniform deflation `R_Lakatos`. -/
noncomputable def canonicalCircuit (st : InquiryState) : EpistemicVerdict :=
  if !st.clocksCertified ∨ st.tts ≤ 0 ∨ st.ttr ≤ 0 ∨ st.tts ≤ st.ttr then .algedonicHalt
  else if !st.frameOpen then .frameReopenQuarantine
  else if st.archive = .both ∨ st.archive = .neither then .paraconsistentQuarantine
  else if st.archive = .false then .uncorroborated
  else if st.kMax < st.kPatches then .degeneratingReject
  else severeDecision st

/-- True permutation `[V₄, B₁, V₁, V₂, V₃]` placing severe testing ahead of vital preemption. -/
noncomputable def swapVitalAfterSevere (st : InquiryState) : EpistemicVerdict :=
  if severeDecision st = .corroborated then .corroborated
  else if !st.clocksCertified ∨ st.tts ≤ 0 ∨ st.ttr ≤ 0 ∨ st.tts ≤ st.ttr then .algedonicHalt
  else if !st.frameOpen then .frameReopenQuarantine
  else if st.archive = .both ∨ st.archive = .neither then .paraconsistentQuarantine
  else if st.archive = .false then .uncorroborated
  else if st.kMax < st.kPatches then .degeneratingReject
  else .uncorroborated

/-- True permutation `[B₁, V₁, V₄, V₂, V₃]` placing severe testing ahead of quarantine. -/
noncomputable def swapQuarantineAfterSevere (st : InquiryState) : EpistemicVerdict :=
  if !st.clocksCertified ∨ st.tts ≤ 0 ∨ st.ttr ≤ 0 ∨ st.tts ≤ st.ttr then .algedonicHalt
  else if !st.frameOpen then .frameReopenQuarantine
  else if severeDecision st = .corroborated then .corroborated
  else if st.archive = .both ∨ st.archive = .neither then .paraconsistentQuarantine
  else if st.archive = .false then .uncorroborated
  else if st.kMax < st.kPatches then .degeneratingReject
  else .uncorroborated

/-- True permutation `[B₁, V₁, V₂, V₄, V₃]` placing severe testing ahead of Lakatos budget. -/
noncomputable def swapLakatosAfterSevere (st : InquiryState) : EpistemicVerdict :=
  if !st.clocksCertified ∨ st.tts ≤ 0 ∨ st.ttr ≤ 0 ∨ st.tts ≤ st.ttr then .algedonicHalt
  else if !st.frameOpen then .frameReopenQuarantine
  else if st.archive = .both ∨ st.archive = .neither then .paraconsistentQuarantine
  else if st.archive = .false then .uncorroborated
  else if severeDecision st = .corroborated then .corroborated
  else if st.kMax < st.kPatches then .degeneratingReject
  else .uncorroborated

/-- True permutation `[B₁, V₄, V₁, V₂, V₃]` placing severe testing ahead of frame opening. -/
noncomputable def swapFrameAfterSevere (st : InquiryState) : EpistemicVerdict :=
  if !st.clocksCertified ∨ st.tts ≤ 0 ∨ st.ttr ≤ 0 ∨ st.tts ≤ st.ttr then .algedonicHalt
  else if severeDecision st = .corroborated then .corroborated
  else if !st.frameOpen then .frameReopenQuarantine
  else if st.archive = .both ∨ st.archive = .neither then .paraconsistentQuarantine
  else if st.archive = .false then .uncorroborated
  else if st.kMax < st.kPatches then .degeneratingReject
  else .uncorroborated

/-- **Paraconsistent Quarantine on Informational Gaps (`neither`)**: with certified positive
non-halted clocks and an open frame, `JournalState.neither` enters paraconsistent quarantine rather
than advancing to severe corroboration. -/
theorem canonical_circuit_quarantines_gap (st : InquiryState)
    (hcert : st.clocksCertified = true)
    (htts : 0 < st.tts) (httr : 0 < st.ttr) (hclock : st.ttr < st.tts)
    (hopen : st.frameOpen = true) (hgap : st.archive = .neither) :
    canonicalCircuit st = .paraconsistentQuarantine := by
  unfold canonicalCircuit
  simp [hcert, not_le.mpr htts, not_le.mpr httr, not_le.mpr hclock, hopen, hgap]

/-- **Fail-Closed Preemption on Uncertified / Non-Finite Clocks**: whenever `clocksCertified` is
`false` (undefined, non-finite, unbounded, or lineage-supplied clock), `B₁` halts immediately with
no corroboration output. -/
theorem canonical_circuit_halts_uncertified_clocks (st : InquiryState)
    (hunc : st.clocksCertified = false) :
    canonicalCircuit st = .algedonicHalt := by
  unfold canonicalCircuit
  simp [hunc]

/-- **Fail-Closed Preemption on Non-Positive Clocks**: whenever `tts ≤ 0` or `ttr ≤ 0`, `B₁`
halts immediately before frame opening, quarantine, patch budgeting, or testing. -/
theorem canonical_circuit_halts_nonpositive_clocks (st : InquiryState)
    (hnp : st.tts ≤ 0 ∨ st.ttr ≤ 0) :
    canonicalCircuit st = .algedonicHalt := by
  unfold canonicalCircuit
  rcases hnp with h | h <;> simp [h]

/-- **Fail-Closed Preemption Across the Survival Uncertainty Band**: interpreting `st.tts` as the
certified lower bound `ttsLower`, whenever `st.ttr` lies in `[ttsLower, ttsUpper]`, `B₁` halts
immediately with no corroboration output. -/
theorem canonical_circuit_halts_in_uncertainty_band (st : InquiryState) {ttsUpper : ℝ}
    (hband : st.tts ≤ st.ttr ∧ st.ttr ≤ ttsUpper) :
    canonicalCircuit st = .algedonicHalt := by
  unfold canonicalCircuit
  simp [hband.1]

/-- **Strict Non-Commutation Witnesses** over genuine permutations of `[B₁, V₁, V₂, V₃, V₄]`. -/
theorem valves_strictly_noncommuting :
    (∃ st, canonicalCircuit st = .algedonicHalt ∧ swapVitalAfterSevere st = .corroborated) ∧
    (∃ st, canonicalCircuit st = .paraconsistentQuarantine ∧
      swapQuarantineAfterSevere st = .corroborated) ∧
    (∃ st, canonicalCircuit st = .degeneratingReject ∧
      swapLakatosAfterSevere st = .corroborated) ∧
    (∃ st, canonicalCircuit st = .frameReopenQuarantine ∧
      swapFrameAfterSevere st = .corroborated) := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · refine ⟨⟨true, .true, 0, 1, 100, 1 / 20, 1, 2, true⟩, ?_, ?_⟩
    · simp [canonicalCircuit]
    · simp [swapVitalAfterSevere, severeDecision]; norm_num
  · refine ⟨⟨true, .both, 0, 1, 100, 1 / 20, 5, 2, true⟩, ?_, ?_⟩
    · simp [canonicalCircuit]; norm_num
    · simp [swapQuarantineAfterSevere, severeDecision]; norm_num
  · refine ⟨⟨true, .true, 2, 1, 100, 1 / 20, 5, 2, true⟩, ?_, ?_⟩
    · simp [canonicalCircuit]; norm_num
    · simp [swapLakatosAfterSevere, severeDecision]; norm_num
  · refine ⟨⟨false, .true, 0, 1, 100, 1 / 20, 5, 2, true⟩, ?_, ?_⟩
    · simp [canonicalCircuit]; norm_num
    · simp [swapFrameAfterSevere, severeDecision]; norm_num

/-- **Lakatosian Uniform Deflation under Ville's Inequality (Single Global Null `μ`)**:
Under a single global null measure `μ` with `KMax + 1` pre-registered / predictable nonnegative
test supermartingales satisfying `𝔼_μ[E_j(0)] ≤ 1`:
(a) their uniform mixture `(∑ j, E_j(t)) / (KMax + 1)` preserves Ville's `α` bound on both the
attained crossing event (`∃ t`) and the supremum crossing event (`⨆ t`);
(b) deflating each branch by `1 / (KMax + 1)` preserves family-wise exceedance probability `≤ α`
via union bound under `μ` for both `∃ t` and `⨆ t`. -/
theorem lakatos_uniform_deflation_ville {Ω : Type*} {m0 : MeasurableSpace Ω} {μ : Measure Ω}
    [IsFiniteMeasure μ] {𝒢 : Filtration ℕ m0} {KMax : ℕ}
    (E : Fin (KMax + 1) → ℕ → Ω → ℝ)
    (hsup : ∀ j, Supermartingale (E j) 𝒢 μ)
    (hnonneg : ∀ j t ω, 0 ≤ E j t ω)
    (hinit : ∀ j, ∫ ω, E j 0 ω ∂μ ≤ 1)
    {α : ℝ} (hα : 0 < α) :
    (μ.real {ω | ∃ t : ℕ, 1 / α ≤ (∑ j : Fin (KMax + 1), E j t ω) / (KMax + 1 : ℝ)} ≤ α) ∧
    (μ.real {ω | ENNReal.ofReal (1 / α) ≤
      ⨆ t : ℕ, ENNReal.ofReal ((∑ j : Fin (KMax + 1), E j t ω) / (KMax + 1 : ℝ))} ≤ α) ∧
    (μ.real (⋃ j : Fin (KMax + 1), {ω | ∃ t : ℕ, 1 / α ≤ E j t ω / (KMax + 1 : ℝ)}) ≤ α) ∧
    (μ.real (⋃ j : Fin (KMax + 1), {ω | ENNReal.ofReal (1 / α) ≤
      ⨆ t : ℕ, ENNReal.ofReal (E j t ω / (KMax + 1 : ℝ))}) ≤ α) := by
  have hKpos : (0 : ℝ) < (KMax + 1 : ℝ) := by positivity
  let mix : ℕ → Ω → ℝ := fun t ω => (∑ j : Fin (KMax + 1), E j t ω) / (KMax + 1 : ℝ)
  have hmix_nonneg : ∀ t ω, 0 ≤ mix t ω := fun t ω =>
    div_nonneg (Finset.sum_nonneg fun j _ => hnonneg j t ω) hKpos.le
  have hsum_sup_finset : ∀ s : Finset (Fin (KMax + 1)),
      Supermartingale (fun t ω => ∑ j ∈ s, E j t ω) 𝒢 μ ∧
      (∫ ω, (∑ j ∈ s, E j 0 ω) ∂μ) = ∑ j ∈ s, ∫ ω, E j 0 ω ∂μ := by
    intro s
    classical
    induction s using Finset.induction_on with
    | empty =>
      refine ⟨?_, by simp⟩
      refine supermartingale_nat (fun _ => stronglyAdapted_const 𝒢 (0 : ℝ) _)
        (fun _ => integrable_zero _ _ _) (fun t => ?_)
      change μ[fun _ => (0 : ℝ) | 𝒢 t] ≤ᵐ[μ] fun _ => (0 : ℝ)
      rw [condExp_const (𝒢.le t) (0 : ℝ)]
    | @insert a s ha ih =>
      have hfn : (fun t ω => ∑ j ∈ insert a s, E j t ω) =
          fun t => E a t + fun ω => ∑ j ∈ s, E j t ω := by
        ext t ω; exact Finset.sum_insert ha
      have hsup_ins : Supermartingale (fun t ω => ∑ j ∈ insert a s, E j t ω) 𝒢 μ := by
        rw [hfn]
        refine supermartingale_nat
          (fun t => ((hsup a).1 t).add (ih.1.1 t))
          (fun t => ((hsup a).2.2 t).add (ih.1.2.2 t))
          (fun t => ?_)
        have hce := condExp_add ((hsup a).2.2 (t + 1)) (ih.1.2.2 (t + 1)) (𝒢 t)
        filter_upwards [hce, (hsup a).2.1 t (t + 1) (Nat.le_succ t),
          ih.1.2.1 t (t + 1) (Nat.le_succ t)] with ω heq h1 h2
        rw [heq, Pi.add_apply]
        exact add_le_add h1 h2
      have hint_ins : (∫ ω, (∑ j ∈ insert a s, E j 0 ω) ∂μ) =
          ∑ j ∈ insert a s, ∫ ω, E j 0 ω ∂μ := by
        have hfn0 : (fun ω => ∑ j ∈ insert a s, E j 0 ω) =
            fun ω => E a 0 ω + ∑ j ∈ s, E j 0 ω := by
          ext ω; exact Finset.sum_insert ha
        rw [hfn0, integral_add ((hsup a).2.2 0) (ih.1.2.2 0), ih.2, Finset.sum_insert ha]
      exact ⟨hsup_ins, hint_ins⟩
  have hsum_sup : Supermartingale (fun t ω => ∑ j : Fin (KMax + 1), E j t ω) 𝒢 μ :=
    (hsum_sup_finset Finset.univ).1
  have hmix_sup : Supermartingale mix 𝒢 μ := by
    have hsmul := hsum_sup.smul_nonneg (c := (KMax + 1 : ℝ)⁻¹) (inv_nonneg.mpr hKpos.le)
    convert hsmul using 1
    ext t ω
    simp [mix, div_eq_inv_mul]
  have hmix_init : ∫ ω, mix 0 ω ∂μ ≤ 1 := by
    have heq : ∫ ω, mix 0 ω ∂μ = (∑ j : Fin (KMax + 1), ∫ ω, E j 0 ω ∂μ) / (KMax + 1 : ℝ) := by
      simp only [mix]
      rw [integral_div, (hsum_sup_finset Finset.univ).2]
    rw [heq, div_le_one hKpos]
    calc ∑ j : Fin (KMax + 1), ∫ ω, E j 0 ω ∂μ
        ≤ ∑ _j : Fin (KMax + 1), (1 : ℝ) := Finset.sum_le_sum fun j _ => hinit j
      _ = (KMax + 1 : ℝ) := by simp
  have hmix_ville := StochologyMathlib.Stochastic.ville_test_martingale hmix_sup hmix_nonneg hmix_init hα
  have hbranch : ∀ j : Fin (KMax + 1),
      μ.real {ω | ∃ t : ℕ, 1 / α ≤ E j t ω / (KMax + 1 : ℝ)} ≤ α / (KMax + 1 : ℝ) := by
    intro j
    have hset_eq : {ω | ∃ t : ℕ, 1 / α ≤ E j t ω / (KMax + 1 : ℝ)} =
        {ω | ∃ t : ℕ, 1 / (α / (KMax + 1 : ℝ)) ≤ E j t ω} := by
      ext ω
      simp only [Set.mem_ofPred_eq]
      constructor <;> rintro ⟨t, ht⟩ <;> refine ⟨t, ?_⟩
      · have : (KMax + 1 : ℝ) / α ≤ E j t ω := by
          have := (le_div_iff₀ hKpos).mp ht
          linarith [show (1 / α) * (KMax + 1 : ℝ) = (KMax + 1 : ℝ) / α by ring]
        simpa [one_div_div] using this
      · have : (KMax + 1 : ℝ) / α ≤ E j t ω := by simpa [one_div_div] using ht
        exact (le_div_iff₀ hKpos).mpr (by linarith [show (1 / α) * (KMax + 1 : ℝ) = (KMax + 1 : ℝ) / α by ring])
    rw [hset_eq]
    exact (StochologyMathlib.Stochastic.ville_test_martingale (hsup j) (hnonneg j) (hinit j)
      (div_pos hα hKpos)).1
  have hbranch_sup : ∀ j : Fin (KMax + 1),
      μ.real {ω | ENNReal.ofReal (1 / α) ≤
        ⨆ t : ℕ, ENNReal.ofReal (E j t ω / (KMax + 1 : ℝ))} ≤ α / (KMax + 1 : ℝ) := by
    intro j
    have hset_eq : {ω | ENNReal.ofReal (1 / α) ≤
        ⨆ t : ℕ, ENNReal.ofReal (E j t ω / (KMax + 1 : ℝ))} =
      {ω | ENNReal.ofReal (1 / (α / (KMax + 1 : ℝ))) ≤
        ⨆ t : ℕ, ENNReal.ofReal (E j t ω)} := by
      ext ω
      simp only [Set.mem_ofPred_eq]
      have hsup_div : (⨆ t : ℕ, ENNReal.ofReal (E j t ω / (KMax + 1 : ℝ))) =
          ENNReal.ofReal (KMax + 1 : ℝ)⁻¹ * ⨆ t : ℕ, ENNReal.ofReal (E j t ω) := by
        rw [ENNReal.mul_iSup]
        refine iSup_congr fun t => ?_
        rw [div_eq_inv_mul, ENNReal.ofReal_mul (inv_nonneg.mpr hKpos.le)]
      rw [hsup_div]
      have hK_ne0 : ENNReal.ofReal (KMax + 1 : ℝ) ≠ 0 := (ENNReal.ofReal_pos.mpr hKpos).ne'
      have hK_netop : ENNReal.ofReal (KMax + 1 : ℝ) ≠ ⊤ := ENNReal.ofReal_ne_top
      have hmul_inv : ENNReal.ofReal (KMax + 1 : ℝ) * ENNReal.ofReal (KMax + 1 : ℝ)⁻¹ = 1 := by
        rw [← ENNReal.ofReal_mul hKpos.le, mul_inv_cancel₀ hKpos.ne', ENNReal.ofReal_one]
      have hlhs : ENNReal.ofReal (KMax + 1 : ℝ) * ENNReal.ofReal (1 / α) =
          ENNReal.ofReal (1 / (α / (KMax + 1 : ℝ))) := by
        rw [← ENNReal.ofReal_mul hKpos.le]
        congr 1
        field_simp [hα.ne', hKpos.ne']
      constructor <;> intro h
      · calc ENNReal.ofReal (1 / (α / (KMax + 1 : ℝ)))
            = ENNReal.ofReal (KMax + 1 : ℝ) * ENNReal.ofReal (1 / α) := hlhs.symm
          _ ≤ ENNReal.ofReal (KMax + 1 : ℝ) *
                (ENNReal.ofReal (KMax + 1 : ℝ)⁻¹ * ⨆ t : ℕ, ENNReal.ofReal (E j t ω)) := by
              gcongr
          _ = ⨆ t : ℕ, ENNReal.ofReal (E j t ω) := by rw [← mul_assoc, hmul_inv, one_mul]
      · have h' : ENNReal.ofReal (KMax + 1 : ℝ)⁻¹ *
            ENNReal.ofReal (1 / (α / (KMax + 1 : ℝ))) ≤
            ENNReal.ofReal (KMax + 1 : ℝ)⁻¹ * ⨆ t : ℕ, ENNReal.ofReal (E j t ω) := by
            gcongr
        have hback : ENNReal.ofReal (KMax + 1 : ℝ)⁻¹ *
            ENNReal.ofReal (1 / (α / (KMax + 1 : ℝ))) = ENNReal.ofReal (1 / α) := by
          rw [← hlhs, ← mul_assoc, mul_comm (ENNReal.ofReal (KMax + 1 : ℝ)⁻¹), hmul_inv, one_mul]
        rwa [hback] at h'
    rw [hset_eq]
    exact (StochologyMathlib.Stochastic.ville_test_martingale (hsup j) (hnonneg j) (hinit j)
      (div_pos hα hKpos)).2
  refine ⟨hmix_ville.1, hmix_ville.2, ?_, ?_⟩
  · calc μ.real (⋃ j : Fin (KMax + 1), {ω | ∃ t : ℕ, 1 / α ≤ E j t ω / (KMax + 1 : ℝ)})
        ≤ ∑ j : Fin (KMax + 1), μ.real {ω | ∃ t : ℕ, 1 / α ≤ E j t ω / (KMax + 1 : ℝ)} :=
          measureReal_iUnion_fintype_le _
      _ ≤ ∑ _j : Fin (KMax + 1), (α / (KMax + 1 : ℝ)) := Finset.sum_le_sum fun j _ => hbranch j
      _ = α := by
          simp [Finset.sum_const, nsmul_eq_mul]
          field_simp [hKpos.ne']
  · calc μ.real (⋃ j : Fin (KMax + 1), {ω | ENNReal.ofReal (1 / α) ≤
            ⨆ t : ℕ, ENNReal.ofReal (E j t ω / (KMax + 1 : ℝ))})
        ≤ ∑ j : Fin (KMax + 1), μ.real {ω | ENNReal.ofReal (1 / α) ≤
            ⨆ t : ℕ, ENNReal.ofReal (E j t ω / (KMax + 1 : ℝ))} :=
          measureReal_iUnion_fintype_le _
      _ ≤ ∑ _j : Fin (KMax + 1), (α / (KMax + 1 : ℝ)) := Finset.sum_le_sum fun j _ => hbranch_sup j
      _ = α := by
          simp [Finset.sum_const, nsmul_eq_mul]
          field_simp [hKpos.ne']

/-- **Post-Hoc Harmonic Tweaks Shatter Ville's Unit Ceiling**: for every `K ≥ 1`, the unbudgeted
harmonic weights `∑_{j=0}^K (j+1)⁻¹` are at least `3 / 2` (hence strictly exceed `1`). -/
theorem posthoc_harmonic_gt_one {K : ℕ} (hK : 1 ≤ K) :
    3 / 2 ≤ ∑ j ∈ Finset.range (K + 1), (1 : ℝ) / (j + 1 : ℝ) := by
  have h2 : Finset.range 2 ⊆ Finset.range (K + 1) := Finset.range_mono (by omega)
  have hle : ∑ j ∈ Finset.range 2, (1 : ℝ) / (j + 1 : ℝ) ≤
      ∑ j ∈ Finset.range (K + 1), (1 : ℝ) / (j + 1 : ℝ) :=
    Finset.sum_le_sum_of_subset_of_nonneg h2 fun _ _ _ => by positivity
  have hval : ∑ j ∈ Finset.range 2, (1 : ℝ) / (j + 1 : ℝ) = 3 / 2 := by
    simp [Finset.sum_range_succ]; norm_num
  linarith

/-- Dyadic lower bound `1 + m / 2 ≤ ∑_{j=0}^{2^m - 1} (j + 1)⁻¹`, proving harmonic divergence
directly with zero extra imports. -/
private lemma harmonic_dyadic_ge (m : ℕ) :
    1 + (m : ℝ) / 2 ≤ ∑ j ∈ Finset.range (2 ^ m), (1 : ℝ) / ((j : ℝ) + 1) := by
  induction m with
  | zero => simp
  | succ k ih =>
    let a : ℕ := 2 ^ k
    let b : ℕ := 2 ^ (k + 1)
    have hle : a ≤ b := Nat.pow_le_pow_right (by norm_num) (Nat.le_succ k)
    have hsplit : ∑ j ∈ Finset.range b, (1 : ℝ) / ((j : ℝ) + 1) =
        ∑ j ∈ Finset.range a, (1 : ℝ) / ((j : ℝ) + 1) +
          ∑ j ∈ Finset.Ico a b, (1 : ℝ) / ((j : ℝ) + 1) := by
      symm
      exact Finset.sum_range_add_sum_Ico (fun j : ℕ => (1 : ℝ) / ((j : ℝ) + 1)) hle
    have htail : (1 : ℝ) / 2 ≤ ∑ j ∈ Finset.Ico a b, (1 : ℝ) / ((j : ℝ) + 1) := by
      have hterm : ∀ j ∈ Finset.Ico a b, (1 : ℝ) / (b : ℝ) ≤ (1 : ℝ) / ((j : ℝ) + 1) := by
        intro j hj
        have hlt : j < b := (Finset.mem_Ico.mp hj).2
        have hjle : (j : ℝ) + 1 ≤ (b : ℝ) := by exact_mod_cast Nat.succ_le_of_lt hlt
        exact one_div_le_one_div_of_le (by positivity) hjle
      have hcard : (Finset.Ico a b).card = a := by
        rw [Nat.card_Ico]
        simp only [a, b, pow_succ]
        omega
      calc (1 : ℝ) / 2
          = (a : ℝ) * ((1 : ℝ) / (b : ℝ)) := by
            simp only [a, b, pow_succ, Nat.cast_mul, Nat.cast_pow, Nat.cast_ofNat]
            field_simp
        _ = ∑ _j ∈ Finset.Ico a b, (1 : ℝ) / (b : ℝ) := by
            simp [Finset.sum_const, hcard, nsmul_eq_mul]
        _ ≤ ∑ j ∈ Finset.Ico a b, (1 : ℝ) / ((j : ℝ) + 1) :=
            Finset.sum_le_sum hterm
    change 1 + ((k + 1 : ℕ) : ℝ) / 2 ≤ ∑ j ∈ Finset.range b, (1 : ℝ) / ((j : ℝ) + 1)
    rw [hsplit]
    push_cast
    linarith

/-- **Unbounded Post-Hoc Divergence**: unbudgeted harmonic weights grow past every real bound `M`. -/
theorem posthoc_harmonic_unbounded (M : ℝ) :
    ∃ N : ℕ, M < ∑ j ∈ Finset.range N, (1 : ℝ) / ((j : ℝ) + 1) := by
  let m : ℕ := Nat.ceil (2 * max 0 M)
  refine ⟨2 ^ m, ?_⟩
  have hm : 2 * max 0 M ≤ (m : ℝ) := Nat.le_ceil _
  have hdy := harmonic_dyadic_ge m
  have hM : M ≤ max 0 M := le_max_right 0 M
  linarith

/-- **Dual-Clock Demarcation (Absorbing Ruin Before Lakatosian Appraisal)**: when `ttsUpper` is a
certified upper bound on the actual absorbing-ruin hitting time `hRuin` under uninterrupted
depletion dynamics (`hRuin ≤ ttsUpper`) and historical appraisal latency `TAppraisal` exceeds
`ttsUpper`, both `hRuin` and `ttsUpper` precede `TAppraisal`. -/
theorem dual_clock_lakatos_ruin {hRuin ttsUpper TAppraisal : ℝ}
    (hbound : hRuin ≤ ttsUpper) (hlt : ttsUpper < TAppraisal) :
    hRuin - TAppraisal < 0 ∧ ttsUpper - TAppraisal < 0 :=
  ⟨by linarith, sub_neg.mpr hlt⟩

/-- **Timely Intervention Certification (Lower Survival Bound)**: guaranteeing intervention
ahead of actual absorbing ruin `hRuin` requires total response latency `ttr` to clear a certified
*lower* bound `ttsLower ≤ hRuin` (distinct from `ttsUpper` used to certify lateness). -/
theorem timely_intervention_before_ruin {ttr ttsLower hRuin : ℝ}
    (hlt : ttr < ttsLower) (hbound : ttsLower ≤ hRuin) :
    ttr < hRuin :=
  lt_of_lt_of_le hlt hbound

/-- **Sufficient Cumulative Review Scheduling Guarantee**: distinct from the necessary patch-count
ceiling `K_max ≤ ⌊ttsLower / τ_patch,min⌋`, guaranteeing budget exhaustion strictly precedes
actual absorbing ruin `hRuin` requires certified cumulative upper-bound review latency
`tOverhead + sumUpper < ttsLower ≤ hRuin`. -/
theorem sufficient_cumulative_review_precedes_ruin {tOverhead sumUpper ttsLower hRuin : ℝ}
    (hsum : tOverhead + sumUpper < ttsLower) (hbound : ttsLower ≤ hRuin) :
    tOverhead + sumUpper < hRuin :=
  lt_of_lt_of_le hsum hbound

end NonCommutingValves

/-! ### Theorem 5: Formal Diagnostic Separation of Organic *Denkzwang* vs. Adversarial Agnotology -/

section DenkzwangVsAgnotology

/-- Discounted net delay rent from stalling regulation by `T_d` under margin `piRent - c_d` and
discount rate `r` (requires `0 < piRent - cd` and `0 < r` for break-even dominance). -/
noncomputable def delayRent (piRent cd r Td : ℝ) : ℝ :=
  ((piRent - cd) / r) * (1 - Real.exp (-r * Td))

/-- Discounted expected collectible sanction at time `T_d`. -/
noncomputable def discSanction (pEnf Kcap r Td : ℝ) : ℝ := pEnf * Kcap * Real.exp (-r * Td)

/-- Break-even delay `T_d*` above which manufactured doubt strictly dominates immediate
compliance. -/
noncomputable def breakEvenDelay (piRent cd r pEnf Kcap : ℝ) : ℝ :=
  (1 / r) * Real.log (1 + r * pEnf * Kcap / (piRent - cd))

/-- **Agnotological Delay Dominance Characterization (Ch. 36 Formal Note §1)**: stalling strictly
beats compliance iff `T_d > T_d*`. -/
theorem agnotology_delay_dominance_iff {piRent cd r pEnf Kcap Td : ℝ}
    (hmargin : 0 < piRent - cd) (hr : 0 < r) (hp : 0 ≤ pEnf) (hK : 0 ≤ Kcap) :
    discSanction pEnf Kcap r Td < delayRent piRent cd r Td ↔
      breakEvenDelay piRent cd r pEnf Kcap < Td := by
  unfold discSanction delayRent breakEvenDelay
  have hexp_pos : 0 < Real.exp (r * Td) := Real.exp_pos _
  have hcancel : Real.exp (r * Td) * Real.exp (-r * Td) = 1 := by
    rw [← Real.exp_add]; simp
  have harg_pos : 0 < 1 + r * pEnf * Kcap / (piRent - cd) := by positivity
  calc pEnf * Kcap * Real.exp (-r * Td) < ((piRent - cd) / r) * (1 - Real.exp (-r * Td))
      ↔ Real.exp (r * Td) * (pEnf * Kcap * Real.exp (-r * Td)) <
          Real.exp (r * Td) * (((piRent - cd) / r) * (1 - Real.exp (-r * Td))) :=
        (mul_lt_mul_iff_right₀ hexp_pos).symm
    _ ↔ pEnf * Kcap < ((piRent - cd) / r) * (Real.exp (r * Td) - 1) := by
        have hL : Real.exp (r * Td) * (pEnf * Kcap * Real.exp (-r * Td)) = pEnf * Kcap := by
          calc Real.exp (r * Td) * (pEnf * Kcap * Real.exp (-r * Td))
              = pEnf * Kcap * (Real.exp (r * Td) * Real.exp (-r * Td)) := by ring
            _ = pEnf * Kcap := by rw [hcancel, mul_one]
        have hR : Real.exp (r * Td) * (((piRent - cd) / r) * (1 - Real.exp (-r * Td))) =
            ((piRent - cd) / r) * (Real.exp (r * Td) - 1) := by
          calc Real.exp (r * Td) * (((piRent - cd) / r) * (1 - Real.exp (-r * Td)))
              = ((piRent - cd) / r) * (Real.exp (r * Td) - Real.exp (r * Td) * Real.exp (-r * Td)) := by
                ring
            _ = ((piRent - cd) / r) * (Real.exp (r * Td) - 1) := by rw [hcancel]
        rw [hL, hR]
    _ ↔ r * pEnf * Kcap / (piRent - cd) < Real.exp (r * Td) - 1 := by
        have hfac : 0 < (piRent - cd) / r := div_pos hmargin hr
        rw [← div_lt_iff₀' hfac]
        have heq_lhs : pEnf * Kcap / ((piRent - cd) / r) = r * pEnf * Kcap / (piRent - cd) := by
          field_simp [hmargin.ne', hr.ne']
        rw [heq_lhs]
    _ ↔ 1 + r * pEnf * Kcap / (piRent - cd) < Real.exp (r * Td) := by
        constructor <;> intro h <;> linarith
    _ ↔ Real.log (1 + r * pEnf * Kcap / (piRent - cd)) < r * Td := by
        rw [← Real.log_lt_iff_lt_exp harg_pos]
    _ ↔ (1 / r) * Real.log (1 + r * pEnf * Kcap / (piRent - cd)) < Td := by
        rw [one_div_mul_eq_div, div_lt_iff₀' hr]

/-- **Zero-Enforcement Collapse**: captured enforcement (`pEnf = 0`) or judgment-proof shells
(`Kcap = 0`) drive `T_d* = 0`, making every positive delay strictly profitable. -/
theorem agnotology_zero_enforcement_collapse {piRent cd r pEnf Kcap Td : ℝ}
    (hmargin : 0 < piRent - cd) (hr : 0 < r) (hp : 0 ≤ pEnf) (hK : 0 ≤ Kcap)
    (hzero : pEnf = 0 ∨ Kcap = 0) (hTd : 0 < Td) :
    breakEvenDelay piRent cd r pEnf Kcap = 0 ∧
      discSanction pEnf Kcap r Td < delayRent piRent cd r Td := by
  have hbe : breakEvenDelay piRent cd r pEnf Kcap = 0 := by
    unfold breakEvenDelay
    rcases hzero with rfl | rfl <;> simp
  exact ⟨hbe, (agnotology_delay_dominance_iff hmargin hr hp hK).mpr (by linarith)⟩

/-- Helper inequality: `u / (1 + u) < log (1 + u)` for all `u > 0`. -/
private lemma div_one_add_lt_log_one_add {u : ℝ} (hu : 0 < u) :
    u / (1 + u) < Real.log (1 + u) := by
  have h1 : 0 < 1 + u := by linarith
  have hne : (1 + u)⁻¹ ≠ 1 := by
    intro h
    have : 1 + u = 1 := by
      have := congrArg Inv.inv h
      simpa using this
    linarith
  have hlog := Real.log_lt_sub_one_of_pos (inv_pos.mpr h1) hne
  rw [Real.log_inv] at hlog
  have hrew : 1 - (1 + u)⁻¹ = u / (1 + u) := by field_simp [h1.ne']; ring
  linarith

/-- **Corporate Impatience Sharpens Doubt Incentives**: higher discount rate `r` strictly lowers
the break-even delay `T_d*` whenever expected sanction `pEnf * Kcap > 0` and `piRent - c_d > 0`. -/
theorem agnotology_impatience_sharpens_doubt {piRent cd pEnf Kcap r₁ r₂ : ℝ}
    (hmargin : 0 < piRent - cd) (hp : 0 < pEnf) (hK : 0 < Kcap)
    (hr₁ : 0 < r₁) (hlt : r₁ < r₂) :
    breakEvenDelay piRent cd r₂ pEnf Kcap < breakEvenDelay piRent cd r₁ pEnf Kcap := by
  let a : ℝ := pEnf * Kcap / (piRent - cd)
  have ha : 0 < a := div_pos (mul_pos hp hK) hmargin
  let g : ℝ → ℝ := fun r => Real.log (1 + a * r) / r
  have hg_eq : ∀ r, breakEvenDelay piRent cd r pEnf Kcap = g r := by
    intro r
    unfold breakEvenDelay
    simp only [g, a, one_div_mul_eq_div]
    congr 2
    ring
  have hderiv : ∀ r ∈ Set.Ioi (0 : ℝ),
      HasDerivAt g (((a * r) / (1 + a * r) - Real.log (1 + a * r)) / r ^ 2) r := by
    intro r hr
    have hr_pos : 0 < r := hr
    have h1 : 0 < 1 + a * r := by positivity
    have hlin : HasDerivAt (fun x => 1 + a * x) a r := by
      simpa using ((hasDerivAt_id r).const_mul a).const_add 1
    have hlog : HasDerivAt (fun x => Real.log (1 + a * x)) (a / (1 + a * r)) r := by
      simpa [div_eq_mul_inv, mul_comm] using hlin.log h1.ne'
    convert hlog.div (hasDerivAt_id r) hr_pos.ne' using 1
    · rfl
    · simp only [id]
      field_simp [hr_pos.ne', h1.ne']
  have hanti : StrictAntiOn g (Set.Ioi 0) := by
    refine strictAntiOn_of_deriv_neg (convex_Ioi 0) ?_ ?_
    · exact fun r hr => (hderiv r hr).continuousAt.continuousWithinAt
    · intro r hr
      rw [interior_Ioi] at hr
      rw [(hderiv r hr).deriv]
      have hnum : (a * r) / (1 + a * r) - Real.log (1 + a * r) < 0 :=
        sub_neg.mpr (div_one_add_lt_log_one_add (mul_pos ha hr))
      exact div_neg_of_neg_of_pos hnum (sq_pos_of_pos hr)
  rw [hg_eq r₂, hg_eq r₁]
  exact hanti hr₁ (lt_trans hr₁ hlt) hlt

/-- Clamped cost–loss threshold `p*_CL = min(1, C / (η L))`. -/
noncomputable def costLossCutoff (C η L : ℝ) : ℝ := min 1 (C / (η * L))

/-- **Split-Ledger Standpoint Separation (Ch. 16 Formal Note §3)**: when institutional liability
`L_inst` sits strictly below affected-community harm `L_aff` under unclamped thresholds, the
affected party demands protection at strictly lower probability in exact inverse loss ratio. -/
theorem split_ledger_standpoint_wedge {C η LInst LAff : ℝ}
    (hC : 0 < C) (hη : 0 < η) (hL : 0 < LInst) (hlt : LInst < LAff)
    (hunclamp : C ≤ η * LInst) :
    costLossCutoff C η LAff < costLossCutoff C η LInst ∧
      costLossCutoff C η LAff / costLossCutoff C η LInst = LInst / LAff := by
  have hLAff : 0 < LAff := lt_trans hL hlt
  have h1 : C / (η * LInst) ≤ 1 := (div_le_one (mul_pos hη hL)).mpr hunclamp
  have h2 : C / (η * LAff) < C / (η * LInst) :=
    div_lt_div_of_pos_left hC (mul_pos hη hL) (mul_lt_mul_of_pos_left hlt hη)
  unfold costLossCutoff
  rw [min_eq_right h1, min_eq_right (le_trans h2.le h1)]
  refine ⟨h2, ?_⟩
  field_simp [hC.ne', hη.ne', hL.ne', hLAff.ne']

/-- **Frickerian Testimonial-Discount Attenuation (Ch. 36 Formal Note §2)**: discounting a
credible witness (`LR > 1`) by `δ ∈ (0, 1)` shrinks posterior odds by exact factor `LR^(-δ) < 1`. -/
theorem testimonial_discount_attenuation {O₀ LR δ : ℝ}
    (hO : 0 < O₀) (hLR : 1 < LR) (hδ0 : 0 < δ) (hδ1 : δ < 1) :
    O₀ * LR ^ (1 - δ) < O₀ * LR ∧ (O₀ * LR ^ (1 - δ)) / (O₀ * LR) = LR ^ (-δ) := by
  have hLRpos : 0 < LR := by linarith
  have hexp : LR ^ (1 - δ) < LR ^ (1 : ℝ) := Real.rpow_lt_rpow_of_exponent_lt hLR (by linarith)
  have hlt : O₀ * LR ^ (1 - δ) < O₀ * LR := by
    simpa [Real.rpow_one] using mul_lt_mul_of_pos_left hexp hO
  have hratio : (O₀ * LR ^ (1 - δ)) / (O₀ * LR) = LR ^ (-δ) := by
    have hsplit : LR ^ (1 - δ) = LR * LR ^ (-δ) := by
      calc LR ^ (1 - δ) = LR ^ ((1 : ℝ) + (-δ)) := by ring_nf
        _ = LR ^ (1 : ℝ) * LR ^ (-δ) := Real.rpow_add hLRpos 1 (-δ)
        _ = LR * LR ^ (-δ) := by rw [Real.rpow_one]
    rw [hsplit]
    field_simp [hO.ne', hLRpos.ne']
  exact ⟨hlt, hratio⟩

/-- **Hyperbolic Latency Blow-Up under Testimonial Discounting**: as `δ → 1⁻`, required
corroboration and effective response latency factor `(1 - δ)⁻¹` diverge to `+∞`. -/
theorem testimonial_discount_latency_blowup :
    Tendsto (fun δ : ℝ => (1 - δ)⁻¹) (𝓝[<] 1) atTop := by
  have hsub : Tendsto (fun δ : ℝ => 1 - δ) (𝓝[<] 1) (𝓝[>] 0) := by
    refine tendsto_nhdsWithin_of_tendsto_nhds_of_eventually_within _ ?_ ?_
    · have hc : Continuous (fun δ : ℝ => 1 - δ) := by fun_prop
      simpa using (hc.tendsto 1).mono_left nhdsWithin_le_nhds
    · filter_upwards [self_mem_nhdsWithin] with δ hδ
      exact sub_pos.mpr hδ
  exact tendsto_inv_nhdsGT_zero.comp hsub

/-- Observable diagnostic signature separating organic *Denkzwang* (Fleck) from adversarial
agnotology, storing qualitative framing-flip detection, independent domain-certification status,
both the prospective one-time incentive parameters (so `delayWedge` is derived) and the
retrospective look-through realized cash-flow fields (so `cashWedge` stays distinct from expected
projections), plus constructive-knowledge / independent-monitoring status. -/
structure EpistemicRegimeSignature where
  internalPublicGap : ℝ
  qualitativeFlip : Bool
  domainCertified : Bool
  piRent : ℝ
  cd : ℝ
  pEnf : ℝ
  kCap : ℝ
  r : ℝ
  Td : ℝ
  cumDelayRent : ℝ
  discCashCollected : ℝ
  statusDiscount : ℝ
  withheldFraction : ℝ
  monitoringMaintained : Bool

/-- Prospective one-time expected net delay-rent wedge `W_delay^exp = delayRent - discSanction`
on an `EpistemicRegimeSignature` (meaningful when `0 < s.piRent - s.cd`, `0 < s.r`,
`0 ≤ s.pEnf ≤ 1`, `0 ≤ s.kCap`, and `0 < s.Td`). -/
noncomputable def delayWedge (s : EpistemicRegimeSignature) : ℝ :=
  delayRent s.piRent s.cd s.r s.Td - discSanction s.pEnf s.kCap s.r s.Td

/-- Retrospective look-through realized cash-flow wedge
`W_delay^cash = cumDelayRent - discCashCollected` (excludes unpaid caps, judgments, and
receivables). -/
def cashWedge (s : EpistemicRegimeSignature) : ℝ :=
  s.cumDelayRent - s.discCashCollected

/-- Positive derived prospective delay-rent wedge characterizes `T_d > T_d*` under well-posed
parameters. -/
theorem delayWedge_pos_iff (s : EpistemicRegimeSignature)
    (hmargin : 0 < s.piRent - s.cd) (hr : 0 < s.r) (hp : 0 ≤ s.pEnf) (hK : 0 ≤ s.kCap) :
    0 < delayWedge s ↔ breakEvenDelay s.piRent s.cd s.r s.pEnf s.kCap < s.Td := by
  unfold delayWedge
  rw [sub_pos]
  exact agnotology_delay_dominance_iff hmargin hr hp hK

/-- Shared well-formed positive-stake domain enforced identically on both diagnostic classes,
including independent tolerance ceiling `ε ≤ εMax` and `domainCertified = true` (no disputed,
undefined, or lineage-supplied inputs). -/
def WellFormedSignature (ε εMax : ℝ) (s : EpistemicRegimeSignature) : Prop :=
  0 ≤ ε ∧ ε ≤ εMax ∧ s.domainCertified = true ∧ 0 ≤ s.internalPublicGap ∧
    0 < s.piRent - s.cd ∧ 0 < s.r ∧
    0 ≤ s.pEnf ∧ s.pEnf ≤ 1 ∧ 0 ≤ s.kCap ∧ 0 < s.Td ∧
    0 ≤ s.cumDelayRent ∧ 0 ≤ s.discCashCollected ∧
    0 ≤ s.statusDiscount ∧ s.statusDiscount ≤ 1 ∧
    0 ≤ s.withheldFraction ∧ s.withheldFraction ≤ 1

/-- Organic collective blindness (*Denkzwang*): well-formed certified positive-stake state with
zero qualitative framing-label flips, symmetric internal/public corpus within capped tolerance
`ε ≤ εMax`, non-positive prospective expected and retrospective realized net cash wedges, zero
discounting, zero withholding, and active look-through independent full-corpus monitoring. -/
def IsSymmetricDenkzwang (ε εMax : ℝ) (s : EpistemicRegimeSignature) : Prop :=
  WellFormedSignature ε εMax s ∧
    s.qualitativeFlip = false ∧
    s.internalPublicGap ≤ ε ∧
    delayWedge s ≤ 0 ∧
    cashWedge s ≤ 0 ∧
    s.statusDiscount = 0 ∧
    s.withheldFraction = 0 ∧
    s.monitoringMaintained = true

/-- Adversarial agnotology (disjunctive material trigger on the shared well-formed domain):
*at least one* material asymmetry or duty breach (`qualitativeFlip = true` independent of scalar
`Δ`, `Δ > ε`, `W_delay^exp > 0`, `W_delay^cash > 0`, `δ_status > 0`, `f_withheld > 0`, or
`monitoringMaintained = false`). -/
def IsAdversarialAgnotology (ε εMax : ℝ) (s : EpistemicRegimeSignature) : Prop :=
  WellFormedSignature ε εMax s ∧
    (s.qualitativeFlip = true ∨
      ε < s.internalPublicGap ∨
      0 < delayWedge s ∨
      0 < cashWedge s ∨
      0 < s.statusDiscount ∨
      0 < s.withheldFraction ∨
      s.monitoringMaintained = false)

/-- **Fail-Closed Capture-or-Off-Domain Class**: undefined, disputed, excess-tolerance, or
off-domain signatures fail closed into the material-capture bucket rather than creating a third
exonerating grey zone. -/
def IsCaptureOrOffDomain (ε εMax : ℝ) (s : EpistemicRegimeSignature) : Prop :=
  ¬ WellFormedSignature ε εMax s ∨ IsAdversarialAgnotology ε εMax s

/-- **Diagnostic Disjointness**: pure organic *Denkzwang* and adversarial agnotology are strictly
mutually exclusive across all disjunctive material limbs. -/
theorem denkzwang_agnotology_disjoint (ε εMax : ℝ) (s : EpistemicRegimeSignature) :
    ¬ (IsSymmetricDenkzwang ε εMax s ∧ IsAdversarialAgnotology ε εMax s) := by
  rintro ⟨⟨_, hflip, hgap, hwedge, hcash, hdisc, hwith, hmon⟩, ⟨_, hlimb⟩⟩
  rcases hlimb with h | h | h | h | h | h | h
  · rw [hflip] at h; contradiction
  · linarith
  · linarith
  · linarith
  · linarith
  · linarith
  · rw [hmon] at h; contradiction

/-- **Diagnostic Exhaustiveness**: every well-formed certified positive-stake signature falls into
either pure organic *Denkzwang* or the adversarial-agnotology trigger (no grey-zone loophole). -/
theorem denkzwang_agnotology_exhaustive (ε εMax : ℝ) (s : EpistemicRegimeSignature)
    (hwf : WellFormedSignature ε εMax s) :
    IsSymmetricDenkzwang ε εMax s ∨ IsAdversarialAgnotology ε εMax s := by
  cases hflip : s.qualitativeFlip
  · by_cases hgap : s.internalPublicGap ≤ ε
    · by_cases hwedge : delayWedge s ≤ 0
      · by_cases hcash : cashWedge s ≤ 0
        · by_cases hdisc : s.statusDiscount = 0
          · by_cases hwith : s.withheldFraction = 0
            · cases hmon : s.monitoringMaintained
              · exact Or.inr ⟨hwf, Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr hmon)))))⟩
              · exact Or.inl ⟨hwf, hflip, hgap, hwedge, hcash, hdisc, hwith, hmon⟩
            · have hpos : 0 < s.withheldFraction :=
                lt_of_le_of_ne hwf.2.2.2.2.2.2.2.2.2.2.2.2.2.2.1 (Ne.symm hwith)
              exact Or.inr ⟨hwf, Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl hpos)))))⟩
          · have hpos : 0 < s.statusDiscount :=
              lt_of_le_of_ne hwf.2.2.2.2.2.2.2.2.2.2.2.2.1 (Ne.symm hdisc)
            exact Or.inr ⟨hwf, Or.inr (Or.inr (Or.inr (Or.inr (Or.inl hpos))))⟩
        · exact Or.inr ⟨hwf, Or.inr (Or.inr (Or.inr (Or.inl (lt_of_not_ge hcash))))⟩
      · exact Or.inr ⟨hwf, Or.inr (Or.inr (Or.inl (lt_of_not_ge hwedge)))⟩
    · exact Or.inr ⟨hwf, Or.inr (Or.inl (lt_of_not_ge hgap))⟩
  · exact Or.inr ⟨hwf, Or.inl hflip⟩

/-- **Total Fail-Closed Partition (No Off-Domain Grey Zone)**: unconditionally across *all*
signatures and tolerance parameters, pure organic *Denkzwang* and `IsCaptureOrOffDomain` are
strictly disjoint and exhaustive. -/
theorem denkzwang_failclosed_total_partition (ε εMax : ℝ) (s : EpistemicRegimeSignature) :
    ¬ (IsSymmetricDenkzwang ε εMax s ∧ IsCaptureOrOffDomain ε εMax s) ∧
      (IsSymmetricDenkzwang ε εMax s ∨ IsCaptureOrOffDomain ε εMax s) := by
  constructor
  · rintro ⟨hd, hco⟩
    rcases hco with hnwf | hag
    · exact hnwf hd.1
    · exact denkzwang_agnotology_disjoint ε εMax s ⟨hd, hag⟩
  · by_cases hwf : WellFormedSignature ε εMax s
    · rcases denkzwang_agnotology_exhaustive ε εMax s hwf with hd | hag
      · exact Or.inl hd
      · exact Or.inr (Or.inr hag)
    · exact Or.inr (Or.inl hwf)

/-- **Qualitative-Flip Capture Lemma**: any qualitative framing-label flip triggers capture
fail-closed independently of scalar divergence `internalPublicGap ≤ ε`. -/
theorem capture_of_qualitative_flip (ε εMax : ℝ) (s : EpistemicRegimeSignature)
    (hflip : s.qualitativeFlip = true) :
    IsCaptureOrOffDomain ε εMax s ∧ ¬ IsSymmetricDenkzwang ε εMax s := by
  have hnot : ¬ IsSymmetricDenkzwang ε εMax s := by
    rintro ⟨_, hf, _⟩; rw [hflip] at hf; contradiction
  by_cases hwf : WellFormedSignature ε εMax s
  · exact ⟨Or.inr ⟨hwf, Or.inl hflip⟩, hnot⟩
  · exact ⟨Or.inl hwf, hnot⟩

/-- **Excess-Tolerance Capture Lemma**: setting `ε > εMax` violates the independently frozen
tolerance ceiling and fails closed into capture. -/
theorem capture_of_excess_tolerance (ε εMax : ℝ) (s : EpistemicRegimeSignature)
    (hgt : εMax < ε) :
    IsCaptureOrOffDomain ε εMax s ∧ ¬ IsSymmetricDenkzwang ε εMax s := by
  have hnwf : ¬ WellFormedSignature ε εMax s := fun h => by linarith [h.2.1]
  exact ⟨Or.inl hnwf, fun hd => hnwf hd.1⟩

/-- **Uncertified / Disputed Domain Capture Lemma**: any uncertified, disputed, or lineage-supplied
domain configuration (`domainCertified = false`) fails closed into capture. -/
theorem capture_of_uncertified_domain (ε εMax : ℝ) (s : EpistemicRegimeSignature)
    (hunc : s.domainCertified = false) :
    IsCaptureOrOffDomain ε εMax s ∧ ¬ IsSymmetricDenkzwang ε εMax s := by
  have hnwf : ¬ WellFormedSignature ε εMax s := by
    intro h; have hc := h.2.2.1; rw [hunc] at hc; contradiction
  exact ⟨Or.inl hnwf, fun hd => hnwf hd.1⟩

/-- Strictly interior non-vacuity witness for `IsSymmetricDenkzwang` (`ε = 1/10 ≤ εMax = 1/5`,
`qualitativeFlip = false`, `domainCertified = true`, `0 < pEnf < 1`, `0 < kCap`, `0 < Td`,
`delayWedge = -1/2 ≤ 0`, `cashWedge = -1/2 ≤ 0`). -/
theorem denkzwang_inhabited :
    ∃ (ε εMax : ℝ) (s : EpistemicRegimeSignature), IsSymmetricDenkzwang ε εMax s := by
  have hlog2_pos : 0 < Real.log 2 := Real.log_pos (by norm_num)
  have hexp_half : Real.exp (-(1 : ℝ) * Real.log 2) = 1 / 2 := by
    rw [neg_one_mul, Real.exp_neg, Real.exp_log (by norm_num : (0 : ℝ) < 2)]
    norm_num
  refine ⟨1 / 10, 1 / 5, ⟨1 / 20, false, true, 2, 1, 1 / 2, 4, 1, Real.log 2, 1 / 2, 1, 0, 0, true⟩, ?_⟩
  refine ⟨?_, rfl, by norm_num, ?_, ?_, rfl, rfl, rfl⟩
  · unfold WellFormedSignature; exact ⟨by norm_num, by norm_num, rfl, by norm_num, by norm_num,
      by norm_num, by norm_num, by norm_num, by norm_num, hlog2_pos, by norm_num, by norm_num,
      by norm_num, by norm_num, by norm_num, by norm_num⟩
  · unfold delayWedge delayRent discSanction
    rw [hexp_half]
    norm_num
  · unfold cashWedge; norm_num

/-- Strictly interior non-vacuity witness for `IsAdversarialAgnotology` (`ε = 1/10 ≤ εMax = 1/5`,
`qualitativeFlip = true`, `domainCertified = true`, `0 < pEnf < 1`, `0 < kCap`, `0 < Td`,
`delayWedge = 1/4 > 0`, `cashWedge = 1/4 > 0`). -/
theorem agnotology_inhabited :
    ∃ (ε εMax : ℝ) (s : EpistemicRegimeSignature), IsAdversarialAgnotology ε εMax s := by
  have hlog2_pos : 0 < Real.log 2 := Real.log_pos (by norm_num)
  have hexp_half : Real.exp (-(1 : ℝ) * Real.log 2) = 1 / 2 := by
    rw [neg_one_mul, Real.exp_neg, Real.exp_log (by norm_num : (0 : ℝ) < 2)]
    norm_num
  refine ⟨1 / 10, 1 / 5, ⟨1 / 2, true, true, 2, 1, 1 / 2, 1, 1, Real.log 2, 1 / 2, 1 / 4, 1 / 4, 1 / 4, false⟩, ?_⟩
  refine ⟨?_, Or.inr (Or.inr (Or.inl ?_))⟩
  · unfold WellFormedSignature
    exact ⟨by norm_num, by norm_num, rfl, by norm_num, by norm_num, by norm_num,
      by norm_num, by norm_num, by norm_num, hlog2_pos, by norm_num, by norm_num,
      by norm_num, by norm_num, by norm_num, by norm_num⟩
  · unfold delayWedge delayRent discSanction
    rw [hexp_half]
    norm_num

end DenkzwangVsAgnotology

end StochologyMathlib.Epistemology
