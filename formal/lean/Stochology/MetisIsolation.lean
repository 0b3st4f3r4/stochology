import Stochology.RatAlgebra

namespace Stochology

/-!
# Mētis Isolation, Damped Circular Echo, Archive Defect, and Temporal Vault Finality

Formalizes (within zero-Mathlib `Rat` algebra):
- Book III, Ch. 22 Formal Note §1 (`book-src/22-deception-counter-deception-and-the-poisoned-archive.md`):
  steady-state *mētis*-isolation Cases A (`r_echo = 0`) and B (`0 < r_echo < γ`, strict-advantage
  characterization `η < η_max_echo` and threshold tightening `η_max_echo < η_max`) only.
  Explicitly omitted: continuous-time ODE integration, Case B `η ≥ η_max_echo` (equality/blowback),
  Case C (`r_echo ≥ γ` linear/exponential divergence), and uncoupled constant inflow `q_leak`.
- Book III, Ch. 22 Formal Note §2 item 3: single-opening temporal vault state classification
  (`VaultOutcome`, `evalVaultOpening`) for post-increment query counts (`openCount ≥ 1`).
  Explicitly omitted: §2 properties 1–2 (hash binding, FROST equivocation, episode deduplication)
  and property 4 (pre-seal blindness `PRI`).
- Book IV, Ch. 26 Formal Note §5 (`book-src/26-asymmetric-strategy-how-the-weaker-prevails.md`):
  epistemic blowback threshold `η_max = λ_S / λ_W` and strict firewall optimality at `x = 0`.
- Book III, Ch. 18 Formal Note (`book-src/18-the-world-and-the-archive-selection-and-silence.md`,
  Meng 2018) & Appendix A.1.4 item 9 (`book-src/appendix-a-mathematics.md`): algebraic
  positivity/vanishing of the squared data-defect term `archiveDefectSq` over `Rat`.

Strict `Book → Proofs` direction, zero Mathlib, zero `sorry`, zero custom axioms.
The blowback threshold `η_max = λ_S / λ_W` is strictly diagnostic; the normative
firewall enforces `η = 0` on internal archival custody.
-/

/-- Parameters for the linear *mētis*-isolation cost-exchange model. -/
structure MetisParams where
  cS0 : Rat
  cW0 : Rat
  lamS : Rat
  lamW : Rat
  d : Rat
  eta : Rat
  hcS0Pos : 0 < cS0
  hcW0Pos : 0 < cW0
  hlamSPos : 0 < lamS
  hlamWPos : 0 < lamW
  hdPos : 0 < d
  hetaNonneg : 0 ≤ eta
  hetaLeOne : eta ≤ 1

/-- Diagnostic blowback threshold `η_max = λ_S / λ_W`. -/
def MetisParams.etaMax (p : MetisParams) : Rat :=
  p.lamS / p.lamW

/-- Adversary burn rate under outward deception intensity `p.d`. -/
def MetisParams.cS (p : MetisParams) : Rat :=
  p.cS0 * (1 + p.lamS * p.d)

/-- Actor `W`'s burn rate under internal archival contamination `x`. -/
def MetisParams.cW (p : MetisParams) (x : Rat) : Rat :=
  p.cW0 * (1 + p.lamW * x)

/-- Baseline cost-exchange ratio `c_{S,0} / c_{W,0}` without deception. -/
def MetisParams.baseRatio (p : MetisParams) : Rat :=
  p.cS0 / p.cW0

/-- Cost-exchange ratio `c_S(d) / c_W(x)` at internal contamination level `x`. -/
def MetisParams.ratioAt (p : MetisParams) (x : Rat) : Rat :=
  p.cS / p.cW x

private theorem metis_cS_pos (p : MetisParams) : 0 < p.cS := by
  unfold MetisParams.cS
  have h1 : 0 < p.lamS * p.d := Rat.mul_pos p.hlamSPos p.hdPos
  exact Rat.mul_pos p.hcS0Pos (by grind)

private theorem metis_cW_pos (p : MetisParams) {x : Rat} (hx : 0 ≤ x) : 0 < p.cW x := by
  unfold MetisParams.cW
  have h1 : 0 ≤ p.lamW * x := Rat.mul_nonneg (Rat.le_of_lt p.hlamWPos) hx
  exact Rat.mul_pos p.hcW0Pos (by grind)

private theorem metis_etaMax_pos (p : MetisParams) : 0 < p.etaMax :=
  rat_div_pos p.hlamSPos p.hlamWPos

private theorem metis_ratio_sub_baseRatio (p : MetisParams) {x : Rat} (hx : 0 ≤ x) :
    p.ratioAt x - p.baseRatio =
      (p.cS0 * p.cW0 * (p.lamS * p.d - p.lamW * x)) / (p.cW x * p.cW0) := by
  have hcWpos : 0 < p.cW x := metis_cW_pos p hx
  unfold MetisParams.ratioAt MetisParams.baseRatio
  rw [rat_div_sub_div (by grind) (Rat.ne_of_gt p.hcW0Pos)]
  unfold MetisParams.cS MetisParams.cW
  congr 1
  grind

private theorem metis_advantage_iff_lin (p : MetisParams) {x : Rat} (hx : 0 ≤ x) :
    p.baseRatio < p.ratioAt x ↔ p.lamW * x < p.lamS * p.d := by
  have hden : 0 < p.cW x * p.cW0 := Rat.mul_pos (metis_cW_pos p hx) p.hcW0Pos
  have hbase : 0 < p.cS0 * p.cW0 := Rat.mul_pos p.hcS0Pos p.hcW0Pos
  have hsub := metis_ratio_sub_baseRatio p hx
  constructor
  · intro hlt
    have hpos : 0 < (p.cS0 * p.cW0 * (p.lamS * p.d - p.lamW * x)) / (p.cW x * p.cW0) := by
      rw [← hsub]; grind
    have hnum : 0 < p.cS0 * p.cW0 * (p.lamS * p.d - p.lamW * x) := by
      have hm := Rat.mul_pos hpos hden
      rwa [rat_div_mul_cancel (by grind)] at hm
    have hdiff : 0 < p.lamS * p.d - p.lamW * x := rat_pos_of_mul_pos hbase hnum
    grind
  · intro hlt
    have hnum : 0 < p.cS0 * p.cW0 * (p.lamS * p.d - p.lamW * x) :=
      Rat.mul_pos hbase (by grind)
    have hpos : 0 < p.ratioAt x - p.baseRatio := by
      rw [hsub]; exact rat_div_pos hnum hden
    grind

private theorem metis_blowback_iff_lin (p : MetisParams) {x : Rat} (hx : 0 ≤ x) :
    p.ratioAt x < p.baseRatio ↔ p.lamS * p.d < p.lamW * x := by
  have hden : 0 < p.cW x * p.cW0 := Rat.mul_pos (metis_cW_pos p hx) p.hcW0Pos
  have hbase : 0 < p.cS0 * p.cW0 := Rat.mul_pos p.hcS0Pos p.hcW0Pos
  have hsub := metis_ratio_sub_baseRatio p hx
  constructor
  · intro hlt
    have hpos : 0 < p.baseRatio - p.ratioAt x := by grind
    have heq : p.baseRatio - p.ratioAt x =
        (p.cS0 * p.cW0 * (p.lamW * x - p.lamS * p.d)) / (p.cW x * p.cW0) := by
      have hneg : -(p.ratioAt x - p.baseRatio) = p.baseRatio - p.ratioAt x := by grind
      rw [← hneg, hsub]
      rw [Rat.div_def, Rat.div_def]
      grind
    rw [heq] at hpos
    have hnum : 0 < p.cS0 * p.cW0 * (p.lamW * x - p.lamS * p.d) := by
      have hm := Rat.mul_pos hpos hden
      rwa [rat_div_mul_cancel (by grind)] at hm
    have hdiff : 0 < p.lamW * x - p.lamS * p.d := rat_pos_of_mul_pos hbase hnum
    grind
  · intro hlt
    have hnum : 0 < p.cS0 * p.cW0 * (p.lamW * x - p.lamS * p.d) :=
      Rat.mul_pos hbase (by grind)
    have hpos : 0 < p.baseRatio - p.ratioAt x := by
      have heq : p.baseRatio - p.ratioAt x =
          (p.cS0 * p.cW0 * (p.lamW * x - p.lamS * p.d)) / (p.cW x * p.cW0) := by
        have hneg : -(p.ratioAt x - p.baseRatio) = p.baseRatio - p.ratioAt x := by grind
        rw [← hneg, hsub]
        rw [Rat.div_def, Rat.div_def]
        grind
      rw [heq]; exact rat_div_pos hnum hden
    grind

private theorem metis_lin_eta_diff (p : MetisParams) :
    p.lamS * p.d - p.lamW * (p.eta * p.d) = (p.lamW * p.d) * (p.etaMax - p.eta) := by
  unfold MetisParams.etaMax
  have hcancel : p.lamW * (p.lamS / p.lamW) = p.lamS :=
    rat_mul_div_cancel p.lamS p.lamW (Rat.ne_of_gt p.hlamWPos)
  grind

/-- Case A (`x* = η d`): outward *mētis* strictly improves cost exchange iff `η < η_max`. -/
theorem metis_advantage_iff_eta_lt_threshold (p : MetisParams) :
    p.baseRatio < p.ratioAt (p.eta * p.d) ↔ p.eta < p.etaMax := by
  have hx : 0 ≤ p.eta * p.d := Rat.mul_nonneg p.hetaNonneg (Rat.le_of_lt p.hdPos)
  rw [metis_advantage_iff_lin p hx]
  have hwd : 0 < p.lamW * p.d := Rat.mul_pos p.hlamWPos p.hdPos
  have hid := metis_lin_eta_diff p
  constructor
  · intro hlt
    have hdiff : 0 < (p.lamW * p.d) * (p.etaMax - p.eta) := by rw [← hid]; grind
    have := rat_pos_of_mul_pos hwd hdiff
    grind
  · intro hlt
    have hdiff : 0 < (p.lamW * p.d) * (p.etaMax - p.eta) := Rat.mul_pos hwd (by grind)
    grind

/-- Case A (`x* = η d`): outward *mētis* strictly worsens cost exchange iff `η_max < η`. -/
theorem metis_blowback_iff_eta_gt_threshold (p : MetisParams) :
    p.ratioAt (p.eta * p.d) < p.baseRatio ↔ p.etaMax < p.eta := by
  have hx : 0 ≤ p.eta * p.d := Rat.mul_nonneg p.hetaNonneg (Rat.le_of_lt p.hdPos)
  rw [metis_blowback_iff_lin p hx]
  have hwd : 0 < p.lamW * p.d := Rat.mul_pos p.hlamWPos p.hdPos
  have hid := metis_lin_eta_diff p
  constructor
  · intro hlt
    have hdiff : 0 < (p.lamW * p.d) * (p.eta - p.etaMax) := by
      have : (p.lamW * p.d) * (p.eta - p.etaMax) = -(p.lamS * p.d - p.lamW * (p.eta * p.d)) := by
        rw [hid]; grind
      rw [this]; grind
    have := rat_pos_of_mul_pos hwd hdiff
    grind
  · intro hlt
    have hdiff : 0 < (p.lamW * p.d) * (p.eta - p.etaMax) := Rat.mul_pos hwd (by grind)
    have : (p.lamW * p.d) * (p.eta - p.etaMax) = -(p.lamS * p.d - p.lamW * (p.eta * p.d)) := by
      rw [hid]; grind
    grind

/-- Case A (`x* = η d`): at `η = η_max`, self-deception cancels outward advantage exactly. -/
theorem metis_cancels_at_threshold (p : MetisParams) (h : p.eta = p.etaMax) :
    p.ratioAt (p.eta * p.d) = p.baseRatio := by
  have hx : 0 ≤ p.eta * p.d := Rat.mul_nonneg p.hetaNonneg (Rat.le_of_lt p.hdPos)
  have hsub := metis_ratio_sub_baseRatio p hx
  have hlin : p.lamS * p.d - p.lamW * (p.eta * p.d) = 0 := by
    rw [metis_lin_eta_diff, h]; grind
  rw [hlin] at hsub
  have hz : p.ratioAt (p.eta * p.d) - p.baseRatio = 0 := by
    rw [hsub, Rat.div_def]; grind
  grind

private theorem metis_ratioAt_zero_sub (p : MetisParams) {x : Rat} (hx : 0 ≤ x) :
    p.ratioAt 0 - p.ratioAt x = (p.cS * p.cW0 * p.lamW * x) / (p.cW0 * p.cW x) := by
  have hcWpos : 0 < p.cW x := metis_cW_pos p hx
  unfold MetisParams.ratioAt
  have h0 : p.cW 0 = p.cW0 := by unfold MetisParams.cW; grind
  rw [h0, rat_div_sub_div (Rat.ne_of_gt p.hcW0Pos) (by grind)]
  unfold MetisParams.cW
  congr 1
  grind

/-- Zero internal contamination (`η = 0`, `x = 0`) weakly maximizes cost-exchange gain over `x ≥ 0`. -/
theorem strict_firewall_eta_zero_maximizes_gain (p : MetisParams) (x : Rat) (hx : 0 ≤ x) :
    p.ratioAt x ≤ p.ratioAt 0 := by
  have hnum : 0 ≤ p.cS * p.cW0 * p.lamW * x :=
    Rat.mul_nonneg
      (Rat.mul_nonneg
        (Rat.mul_nonneg (Rat.le_of_lt (metis_cS_pos p)) (Rat.le_of_lt p.hcW0Pos))
        (Rat.le_of_lt p.hlamWPos))
      hx
  have hden : 0 ≤ p.cW0 * p.cW x :=
    Rat.mul_nonneg (Rat.le_of_lt p.hcW0Pos) (Rat.le_of_lt (metis_cW_pos p hx))
  apply rat_le_of_sub_nonneg
  rw [metis_ratioAt_zero_sub p hx]
  exact rat_div_nonneg hnum hden

/-- Zero internal contamination (`x = 0`) strictly dominates every positive contamination `x > 0`. -/
theorem strict_firewall_eta_zero_strict_max (p : MetisParams) (x : Rat) (hx : 0 < x) :
    p.ratioAt x < p.ratioAt 0 := by
  have hnum : 0 < p.cS * p.cW0 * p.lamW * x :=
    Rat.mul_pos (Rat.mul_pos (Rat.mul_pos (metis_cS_pos p) p.hcW0Pos) p.hlamWPos) hx
  have hden : 0 < p.cW0 * p.cW x := Rat.mul_pos p.hcW0Pos (metis_cW_pos p (by grind))
  have hpos : 0 < p.ratioAt 0 - p.ratioAt x := by
    rw [metis_ratioAt_zero_sub p (by grind)]
    exact rat_div_pos hnum hden
  grind

/-- Under a strict firewall (`x = 0`), outward *mētis* strictly improves on baseline. -/
theorem strict_firewall_beats_baseline (p : MetisParams) :
    p.baseRatio < p.ratioAt 0 := by
  rw [metis_advantage_iff_lin p (by grind)]
  have hsd : 0 < p.lamS * p.d := Rat.mul_pos p.hlamSPos p.hdPos
  grind

/-- Case B steady-state contamination under damped circular echo `0 < r_echo < γ`. -/
def MetisParams.xStarEcho (p : MetisParams) (gamma rEcho : Rat) : Rat :=
  (gamma / (gamma - rEcho)) * (p.eta * p.d)

/-- Case B tightened blowback threshold under damped circular echo `0 < r_echo < γ`. -/
def MetisParams.etaMaxEcho (p : MetisParams) (gamma rEcho : Rat) : Rat :=
  p.etaMax * (1 - rEcho / gamma)

/-- Damped circular echo strictly tightens the blowback threshold below `η_max`. -/
theorem metis_echo_tightens_threshold (p : MetisParams) (gamma rEcho : Rat)
    (hR : 0 < rEcho) (hLt : rEcho < gamma) :
    p.etaMaxEcho gamma rEcho < p.etaMax := by
  have hgamma : 0 < gamma := by grind
  have hfrac : 0 < rEcho / gamma := rat_div_pos hR hgamma
  have hdiff : p.etaMax - p.etaMaxEcho gamma rEcho = p.etaMax * (rEcho / gamma) := by
    unfold MetisParams.etaMaxEcho; grind
  have hpos : 0 < p.etaMax - p.etaMaxEcho gamma rEcho := by
    rw [hdiff]; exact Rat.mul_pos (metis_etaMax_pos p) hfrac
  grind

/-- Case B: under damped circular echo `0 < r_echo < γ`, advantage holds iff `η < η_max_echo`. -/
theorem metis_echo_advantage_iff (p : MetisParams) (gamma rEcho : Rat)
    (hR : 0 < rEcho) (hLt : rEcho < gamma) :
    p.baseRatio < p.ratioAt (p.xStarEcho gamma rEcho) ↔ p.eta < p.etaMaxEcho gamma rEcho := by
  have hgamma : 0 < gamma := by grind
  have hge : 0 < gamma - rEcho := by grind
  have hamp : 0 < gamma / (gamma - rEcho) := rat_div_pos hgamma hge
  have hx : 0 ≤ p.xStarEcho gamma rEcho := by
    unfold MetisParams.xStarEcho
    exact Rat.mul_nonneg (Rat.le_of_lt hamp) (Rat.mul_nonneg p.hetaNonneg (Rat.le_of_lt p.hdPos))
  rw [metis_advantage_iff_lin p hx]
  have hcoeff : 0 < p.lamW * p.d * (gamma / (gamma - rEcho)) :=
    Rat.mul_pos (Rat.mul_pos p.hlamWPos p.hdPos) hamp
  have hid : p.lamS * p.d - p.lamW * p.xStarEcho gamma rEcho =
      (p.lamW * p.d * (gamma / (gamma - rEcho))) * (p.etaMaxEcho gamma rEcho - p.eta) := by
    unfold MetisParams.xStarEcho MetisParams.etaMaxEcho MetisParams.etaMax
    have hinv1 := Rat.mul_inv_cancel gamma (Rat.ne_of_gt hgamma)
    have hinv2 := Rat.mul_inv_cancel (gamma - rEcho) (Rat.ne_of_gt hge)
    have hinv3 := Rat.mul_inv_cancel p.lamW (Rat.ne_of_gt p.hlamWPos)
    rw [Rat.div_def, Rat.div_def, Rat.div_def]
    grind
  constructor
  · intro hlt
    have hpos : 0 < (p.lamW * p.d * (gamma / (gamma - rEcho))) *
        (p.etaMaxEcho gamma rEcho - p.eta) := by
      rw [← hid]; grind
    have := rat_pos_of_mul_pos hcoeff hpos
    grind
  · intro hlt
    have hpos : 0 < (p.lamW * p.d * (gamma / (gamma - rEcho))) *
        (p.etaMaxEcho gamma rEcho - p.eta) := Rat.mul_pos hcoeff (by grind)
    grind

/-- Squared Meng (2018) archive data-defect term `ρ_{R,Y}^2 · ((N - n) / n) · σ_Y^2`
(Ch. 18 Formal Note & Appendix A.1.4 item 9; algebraic `Rat` form of the realized squared error
`(Ȳ_n - Ȳ_N)^2`). The chapter specialization additionally restricts to integer population/sample
counts `n ∈ {1, ..., N - 1}` (`N ≥ 2`), `σ_Y > 0`, and correlation bound `|ρ_{R,Y}| ≤ 1`
(at census `f = 1` or `σ_Y = 0`, `ρ_{R,Y}` is `0/0`-undefined while realized error vanishes). -/
def archiveDefectSq (rhoRY sigmaY n N : Rat) : Rat :=
  (rhoRY * rhoRY) * ((N - n) / n) * (sigmaY * sigmaY)

private theorem rat_sq_pos_of_ne_zero {x : Rat} (hx : x ≠ 0) : 0 < x * x := by
  rcases @Rat.le_total 0 x with h | h
  · exact Rat.mul_pos (by grind) (by grind)
  · have hsq : x * x = (-x) * (-x) := by grind
    rw [hsq]; exact Rat.mul_pos (by grind) (by grind)

/-- Any nonzero missingness correlation `ρ_{R,Y} ≠ 0` strictly degrades archive error variance. -/
theorem nonzero_rhoRY_strictly_degrades_archive {rhoRY sigmaY n N : Rat}
    (hrho : rhoRY ≠ 0) (hsigma : 0 < sigmaY) (hn : 0 < n) (hN : n < N) :
    0 < archiveDefectSq rhoRY sigmaY n N := by
  unfold archiveDefectSq
  have h1 : 0 < rhoRY * rhoRY := rat_sq_pos_of_ne_zero hrho
  have h2 : 0 < (N - n) / n := rat_div_pos (by grind) hn
  have h3 : 0 < sigmaY * sigmaY := Rat.mul_pos hsigma hsigma
  exact Rat.mul_pos (Rat.mul_pos h1 h2) h3

/-- Under zero missingness correlation (`ρ_{R,Y} = 0`), the squared data-defect term vanishes. -/
theorem zero_rhoRY_zero_defect (sigmaY n N : Rat) :
    archiveDefectSq 0 sigmaY n N = 0 := by
  unfold archiveDefectSq; grind

/-- Terminal classification of a single-opening cryptographic temporal vault (Ch. 22 Formal Note §2). -/
inductive VaultOutcome where
  | adroitApt
  | adroitUnlucky
  | postCommitmentDeviation
  deriving DecidableEq

/-- Evaluate a temporal vault opening query from the **post-increment** opening query count
`openCount` (`openCount ≥ 1`), seal integrity, signature validity, and realized outcome.
Note: `openCount = 0` denotes the pre-opening sealed state in Ch. 22 Formal Note §2 item 3
(prior to atomic increment to `1` on the first authorized unsealing query) and is outside
the post-increment query domain; passing `0` returns `.postCommitmentDeviation` defensively. -/
def evalVaultOpening (openCount : Nat) (sealIntact sigValid targetMet : Bool) : VaultOutcome :=
  if openCount == 1 && sealIntact && sigValid then
    if targetMet then .adroitApt else .adroitUnlucky
  else
    .postCommitmentDeviation

/-- Any repeated opening attempt (`openCount ≥ 2`) unconditionally maps to post-commitment deviation. -/
theorem vault_repeated_opening_always_deviates {openCount : Nat}
    {sealIntact sigValid targetMet : Bool} (h : 2 ≤ openCount) :
    evalVaultOpening openCount sealIntact sigValid targetMet = .postCommitmentDeviation := by
  unfold evalVaultOpening
  have hne : (openCount == 1) = false := by
    cases hbeq : (openCount == 1)
    · rfl
    · have : openCount = 1 := beq_iff_eq.mp hbeq
      omega
  simp [hne]

/-- Any broken seal or invalid signature unconditionally maps to post-commitment deviation. -/
theorem vault_tampered_always_deviates {openCount : Nat}
    {sealIntact sigValid targetMet : Bool} (h : sealIntact = false ∨ sigValid = false) :
    evalVaultOpening openCount sealIntact sigValid targetMet = .postCommitmentDeviation := by
  unfold evalVaultOpening
  rcases h with h1 | h2
  · simp [h1]
  · simp [h2]

/-- An intact, valid first opening separates *télos* from *skopós* by realized target outcome. -/
theorem vault_intact_first_opening_separates_telos_from_skopos :
    evalVaultOpening 1 true true true = .adroitApt ∧
    evalVaultOpening 1 true true false = .adroitUnlucky :=
  ⟨rfl, rfl⟩

end Stochology
