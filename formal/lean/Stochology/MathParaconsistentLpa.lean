import Stochology.Basic

namespace Stochology

/-- Paraconsistent annotated evidence (`LPA2v`, `paraconsistent.rs`) in fixed-point millionths (`scale = 1_000_000`). -/
structure AnnotatedEvidence where
  mu : Int
  lambda : Int
  mu_nonneg : 0 ≤ mu
  mu_le_scale : mu ≤ scale
  lambda_nonneg : 0 ≤ lambda
  lambda_le_scale : lambda ≤ scale
  deriving DecidableEq, Repr

namespace AnnotatedEvidence

/-- Validated constructor matching `AnnotatedEvidence::new(mu, lambda)` on `[0, scale]^2`. -/
def mk? (mu lambda : Int) : Option AnnotatedEvidence :=
  if h : 0 ≤ mu ∧ mu ≤ scale ∧ 0 ≤ lambda ∧ lambda ≤ scale then
    some ⟨mu, lambda, h.1, h.2.1, h.2.2.1, h.2.2.2⟩
  else
    none

theorem mk?_some_iff (mu lambda : Int) :
    (∃ e, mk? mu lambda = some e) ↔ (0 ≤ mu ∧ mu ≤ scale ∧ 0 ≤ lambda ∧ lambda ≤ scale) := by
  unfold mk?
  split
  · rename_i h
    exact ⟨fun _ => h, fun _ => ⟨_, rfl⟩⟩
  · rename_i h
    exact ⟨fun ⟨_, hc⟩ => by contradiction, fun hv => absurd hv h⟩

theorem mk?_none_iff (mu lambda : Int) :
    mk? mu lambda = none ↔ (mu < 0 ∨ mu > scale ∨ lambda < 0 ∨ lambda > scale) := by
  unfold mk?
  split
  · rename_i h; constructor <;> intro hc <;> first | contradiction | omega
  · rename_i h; constructor <;> intro hc <;> first | rfl | omega

/-- Certainty coordinate `G_c = mu - lambda`. -/
def certaintyDegree (e : AnnotatedEvidence) : Int := e.mu - e.lambda

/-- Contradiction coordinate `G_ct = mu + lambda - scale`. -/
def contradictionDegree (e : AnnotatedEvidence) : Int := e.mu + e.lambda - scale

/-- Returns `true` iff contradiction exceeds zero (`mu + lambda > scale`). -/
def isOverdetermined (e : AnnotatedEvidence) : Bool := decide (e.contradictionDegree > 0)

/-- Returns `true` iff total evidence stays below saturation (`mu + lambda < scale`). -/
def isUnderdetermined (e : AnnotatedEvidence) : Bool := decide (e.contradictionDegree < 0)

theorem certaintyDegree_bounds (e : AnnotatedEvidence) :
    -scale ≤ e.certaintyDegree ∧ e.certaintyDegree ≤ scale := by
  have h1 := e.mu_nonneg; have h2 := e.mu_le_scale
  have h3 := e.lambda_nonneg; have h4 := e.lambda_le_scale
  unfold certaintyDegree scale at *
  omega

theorem contradictionDegree_bounds (e : AnnotatedEvidence) :
    -scale ≤ e.contradictionDegree ∧ e.contradictionDegree ≤ scale := by
  have h1 := e.mu_nonneg; have h2 := e.mu_le_scale
  have h3 := e.lambda_nonneg; have h4 := e.lambda_le_scale
  unfold contradictionDegree scale at *
  omega

/-- Exact `LPA2v` diamond invariant: `|G_c| + |G_ct| <= scale`. -/
theorem diamond_bound (e : AnnotatedEvidence) :
    e.certaintyDegree.natAbs + e.contradictionDegree.natAbs ≤ scale.toNat := by
  have h1 := e.mu_nonneg; have h2 := e.mu_le_scale
  have h3 := e.lambda_nonneg; have h4 := e.lambda_le_scale
  unfold certaintyDegree contradictionDegree scale at *
  omega

theorem isOverdetermined_iff (e : AnnotatedEvidence) :
    e.isOverdetermined = true ↔ e.mu + e.lambda > scale := by
  unfold isOverdetermined contradictionDegree
  simp [decide_eq_true_eq]

theorem isUnderdetermined_iff (e : AnnotatedEvidence) :
    e.isUnderdetermined = true ↔ e.mu + e.lambda < scale := by
  unfold isUnderdetermined contradictionDegree
  simp [decide_eq_true_eq]
  omega

theorem determinacy_trichotomy (e : AnnotatedEvidence) :
    (e.isOverdetermined = true ∧ e.isUnderdetermined = false) ∨
    (e.isUnderdetermined = true ∧ e.isOverdetermined = false) ∨
    (e.contradictionDegree = 0 ∧ e.isOverdetermined = false ∧ e.isUnderdetermined = false) := by
  unfold isOverdetermined isUnderdetermined contradictionDegree
  by_cases h1 : e.mu + e.lambda - scale > 0
  · left; simp only [decide_eq_true_eq, decide_eq_false_iff_not]; omega
  · by_cases h2 : e.mu + e.lambda - scale < 0
    · right; left; simp only [decide_eq_true_eq, decide_eq_false_iff_not]; omega
    · right; right; simp only [decide_eq_false_iff_not]; omega

theorem reconstruct_coordinates (e : AnnotatedEvidence) :
    2 * e.mu = scale + e.certaintyDegree + e.contradictionDegree ∧
    2 * e.lambda = scale - e.certaintyDegree + e.contradictionDegree := by
  unfold certaintyDegree contradictionDegree
  omega

theorem coordinates_injective (e₁ e₂ : AnnotatedEvidence)
    (hc : e₁.certaintyDegree = e₂.certaintyDegree)
    (hct : e₁.contradictionDegree = e₂.contradictionDegree) : e₁ = e₂ := by
  have hr₁ := e₁.reconstruct_coordinates
  have hr₂ := e₂.reconstruct_coordinates
  have hmu : e₁.mu = e₂.mu := by omega
  have hlam : e₁.lambda = e₂.lambda := by omega
  cases e₁; cases e₂; simp only [mk.injEq]; exact ⟨hmu, hlam⟩

end AnnotatedEvidence

end Stochology
