module

public import Mathlib.Analysis.Matrix.PosDef
public import Mathlib.Analysis.Matrix.Spectrum
public import Mathlib.Combinatorics.SimpleGraph.LapMatrix

@[expose] public section

namespace StochologyMathlib.Spectral

open Finset Matrix SimpleGraph

section AndersonMorley

variable {V : Type*} [Fintype V] [DecidableEq V]
  (G : SimpleGraph V) [DecidableRel G.Adj]

/-- Maximum sum of vertex degrees `d_i + d_j` across adjacent pairs `i ~ j`
(returning `0` when the graph has no edges). -/
noncomputable def maxAdjDegreeSum : ℝ :=
  let edges := (Finset.univ : Finset (V × V)).filter (fun p => G.Adj p.1 p.2)
  if h : edges.Nonempty then
    edges.sup' h (fun p => (G.degree p.1 + G.degree p.2 : ℝ))
  else 0

omit [DecidableEq V] in
theorem maxAdjDegreeSum_nonneg : 0 ≤ maxAdjDegreeSum G := by
  unfold maxAdjDegreeSum
  dsimp only
  split_ifs with h
  · obtain ⟨p, hp⟩ := h
    have hp_le := Finset.le_sup' (fun q : V × V => (G.degree q.1 + G.degree q.2 : ℝ)) hp
    have h0 : (0 : ℝ) ≤ (G.degree p.1 + G.degree p.2 : ℝ) := by positivity
    exact le_trans h0 hp_le
  · exact le_rfl

omit [DecidableEq V] in
theorem degree_add_le_maxAdjDegreeSum {u v : V} (huv : G.Adj u v) :
    (G.degree u + G.degree v : ℝ) ≤ maxAdjDegreeSum G := by
  unfold maxAdjDegreeSum
  dsimp only
  have hmem : (u, v) ∈ (Finset.univ : Finset (V × V)).filter (fun p => G.Adj p.1 p.2) := by
    simp [huv]
  have hne : ((Finset.univ : Finset (V × V)).filter (fun p => G.Adj p.1 p.2)).Nonempty :=
    ⟨(u, v), hmem⟩
  split_ifs
  exact Finset.le_sup' (fun p : V × V => (G.degree p.1 + G.degree p.2 : ℝ)) hmem

/-- **Anderson–Morley (1985) Eigenvalue Bound**: Every real eigenvalue `lam` of the graph
Laplacian `L_G` satisfies `|lam| ≤ max_{i ~ j} (d_i + d_j)`. -/
theorem anderson_morley_abs_eigenvalue {lam : ℝ} {x : V → ℝ}
    (hx : x ≠ 0) (heig : G.lapMatrix ℝ *ᵥ x = lam • x) :
    |lam| ≤ maxAdjDegreeSum G := by
  let edges := (Finset.univ : Finset (V × V)).filter (fun p => G.Adj p.1 p.2)
  by_cases hconst : ∀ p ∈ edges, x p.1 - x p.2 = 0
  · have hzero : G.lapMatrix ℝ *ᵥ x = 0 := by
      rw [G.lapMatrix_mulVec_eq_zero_iff_forall_adj]
      intro i j hij
      have hij_mem : (i, j) ∈ edges := by simp [edges, hij]
      exact sub_eq_zero.mp (hconst (i, j) hij_mem)
    rw [hzero] at heig
    have hlam : lam = 0 := (smul_eq_zero.mp heig.symm).resolve_right hx
    rw [hlam, abs_zero]
    exact maxAdjDegreeSum_nonneg G
  · push Not at hconst
    obtain ⟨p0, hp0_mem, hp0_ne⟩ := hconst
    have hne : edges.Nonempty := ⟨p0, hp0_mem⟩
    obtain ⟨⟨u, v⟩, huv_mem, huv_max⟩ :=
      Finset.exists_max_image edges (fun p => |x p.1 - x p.2|) hne
    have hpos : 0 < |x u - x v| :=
      lt_of_lt_of_le (abs_pos.mpr hp0_ne) (huv_max p0 hp0_mem)
    have huv_adj : G.Adj u v := (Finset.mem_filter.mp huv_mem).2
    have hmul : |lam| * |x u - x v| = |(G.lapMatrix ℝ *ᵥ x) u - (G.lapMatrix ℝ *ᵥ x) v| := by
      rw [heig, Pi.smul_apply, Pi.smul_apply, smul_eq_mul, smul_eq_mul, ← mul_sub, abs_mul]
    have hbound_u : ∑ w ∈ G.neighborFinset u, |x u - x w| ≤ (G.degree u : ℝ) * |x u - x v| := by
      calc ∑ w ∈ G.neighborFinset u, |x u - x w|
          ≤ ∑ _w ∈ G.neighborFinset u, |x u - x v| := by
            refine Finset.sum_le_sum fun w hw => ?_
            have huw : (u, w) ∈ edges := by
              simp [edges, (G.mem_neighborFinset u w).mp hw]
            exact huv_max (u, w) huw
        _ = (G.degree u : ℝ) * |x u - x v| := by
            simp [SimpleGraph.card_neighborFinset_eq_degree]
    have hbound_v : ∑ w ∈ G.neighborFinset v, |x v - x w| ≤ (G.degree v : ℝ) * |x u - x v| := by
      calc ∑ w ∈ G.neighborFinset v, |x v - x w|
          ≤ ∑ _w ∈ G.neighborFinset v, |x u - x v| := by
            refine Finset.sum_le_sum fun w hw => ?_
            have hvw : (v, w) ∈ edges := by
              simp [edges, (G.mem_neighborFinset v w).mp hw]
            exact huv_max (v, w) hvw
        _ = (G.degree v : ℝ) * |x u - x v| := by
            simp [SimpleGraph.card_neighborFinset_eq_degree]
    have hdiff_bound :
        |(G.lapMatrix ℝ *ᵥ x) u - (G.lapMatrix ℝ *ᵥ x) v| ≤
          (G.degree u + G.degree v : ℝ) * |x u - x v| := by
      rw [G.lapMatrix_mulVec_apply', G.lapMatrix_mulVec_apply']
      calc |∑ w ∈ G.neighborFinset u, (x u - x w) - ∑ w ∈ G.neighborFinset v, (x v - x w)|
          ≤ |∑ w ∈ G.neighborFinset u, (x u - x w)| +
              |∑ w ∈ G.neighborFinset v, (x v - x w)| := abs_sub _ _
        _ ≤ ∑ w ∈ G.neighborFinset u, |x u - x w| +
              ∑ w ∈ G.neighborFinset v, |x v - x w| :=
            add_le_add (Finset.abs_sum_le_sum_abs _ _) (Finset.abs_sum_le_sum_abs _ _)
        _ ≤ (G.degree u : ℝ) * |x u - x v| + (G.degree v : ℝ) * |x u - x v| :=
            add_le_add hbound_u hbound_v
        _ = (G.degree u + G.degree v : ℝ) * |x u - x v| := by ring
    have hle_deg : |lam| ≤ (G.degree u + G.degree v : ℝ) :=
      le_of_mul_le_mul_right (hmul ▸ hdiff_bound) hpos
    exact le_trans hle_deg (degree_add_le_maxAdjDegreeSum G huv_adj)

/-- Every eigenvalue of `G.lapMatrix ℝ` in Mathlib's spectral decomposition is bounded above
by `max_{i ~ j} (d_i + d_j)`. -/
theorem anderson_morley_eigenvalues_le (i : V) :
    (G.isHermitian_lapMatrix ℝ).eigenvalues i ≤ maxAdjDegreeSum G := by
  let hL := G.isHermitian_lapMatrix ℝ
  have hx : (⇑(hL.eigenvectorBasis i) : V → ℝ) ≠ 0 :=
    (WithLp.ofLp_eq_zero 2).ne.2 (hL.eigenvectorBasis.orthonormal.ne_zero i)
  have hle := anderson_morley_abs_eigenvalue G hx (hL.mulVec_eigenvectorBasis i)
  exact le_trans (le_abs_self _) hle

/-- Every element of the real spectrum of `G.lapMatrix ℝ` lies in `[0, max_{i ~ j} (d_i + d_j)]`. -/
theorem anderson_morley_spectrum_bounds {μ : ℝ}
    (hμ : μ ∈ spectrum ℝ (G.lapMatrix ℝ)) :
    0 ≤ μ ∧ μ ≤ maxAdjDegreeSum G := by
  let hL := G.isHermitian_lapMatrix ℝ
  rw [hL.spectrum_real_eq_range_eigenvalues] at hμ
  obtain ⟨i, rfl⟩ := hμ
  exact ⟨Matrix.PosSemidef.eigenvalues_nonneg (G.posSemidef_lapMatrix ℝ) i,
    anderson_morley_eigenvalues_le G i⟩

/-- **Anderson–Morley Rayleigh Quotient Bound**: For all `x : V → ℝ`,
`xᵀ L_G x ≤ (max_{i ~ j} (d_i + d_j)) * xᵀ x`. -/
theorem anderson_morley_rayleigh (x : V → ℝ) :
    x ⬝ᵥ (G.lapMatrix ℝ *ᵥ x) ≤ maxAdjDegreeSum G * (x ⬝ᵥ x) := by
  let hL := G.isHermitian_lapMatrix ℝ
  let U : Matrix V V ℝ := (hL.eigenvectorUnitary : Matrix V V ℝ)
  let y : V → ℝ := Uᵀ *ᵥ x
  have hspec : G.lapMatrix ℝ = U * diagonal hL.eigenvalues * Uᵀ := by
    simpa [U, Unitary.conjStarAlgAut_apply, Matrix.star_eq_conjTranspose,
      Matrix.conjTranspose_eq_transpose_of_trivial] using hL.spectral_theorem
  have hunit : U * Uᵀ = 1 := by
    have hu := Unitary.coe_mul_star_self hL.eigenvectorUnitary
    simpa [U, Matrix.star_eq_conjTranspose, Matrix.conjTranspose_eq_transpose_of_trivial] using hu
  have hquad : x ⬝ᵥ (G.lapMatrix ℝ *ᵥ x) = ∑ i : V, hL.eigenvalues i * (y i * y i) := by
    conv_lhs => rw [hspec]
    rw [Matrix.mul_assoc, ← Matrix.mulVec_mulVec, ← Matrix.mulVec_mulVec]
    have hdot : x ⬝ᵥ (U *ᵥ (diagonal hL.eigenvalues *ᵥ y)) =
        y ⬝ᵥ (diagonal hL.eigenvalues *ᵥ y) := by
      rw [Matrix.dotProduct_mulVec, ← Matrix.mulVec_transpose]
    rw [hdot]
    simp [dotProduct, Matrix.mulVec_diagonal, mul_left_comm]
  have hy_norm : y ⬝ᵥ y = x ⬝ᵥ x := by
    calc y ⬝ᵥ y = (Uᵀ *ᵥ x) ⬝ᵥ (Uᵀ *ᵥ x) := rfl
      _ = (x ᵥ* U) ⬝ᵥ (Uᵀ *ᵥ x) := by rw [← Matrix.mulVec_transpose]
      _ = x ⬝ᵥ (U *ᵥ (Uᵀ *ᵥ x)) := (Matrix.dotProduct_mulVec x U (Uᵀ *ᵥ x)).symm
      _ = x ⬝ᵥ ((U * Uᵀ) *ᵥ x) := by rw [Matrix.mulVec_mulVec]
      _ = x ⬝ᵥ x := by rw [hunit, Matrix.one_mulVec]
  calc x ⬝ᵥ (G.lapMatrix ℝ *ᵥ x)
      = ∑ i : V, hL.eigenvalues i * (y i * y i) := hquad
    _ ≤ ∑ i : V, maxAdjDegreeSum G * (y i * y i) := by
        refine Finset.sum_le_sum fun i _ => ?_
        exact mul_le_mul_of_nonneg_right (anderson_morley_eigenvalues_le G i) (mul_self_nonneg (y i))
    _ = maxAdjDegreeSum G * (y ⬝ᵥ y) := by
        rw [← Finset.mul_sum]; rfl
    _ = maxAdjDegreeSum G * (x ⬝ᵥ x) := by rw [hy_norm]

end AndersonMorley

end StochologyMathlib.Spectral
