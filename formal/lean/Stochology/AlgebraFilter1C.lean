import Stochology.Basic
import Stochology.RatAlgebra

namespace Stochology.AlgebraFilter1

/-! ## A.1 #7: Peterson (1976) Fréchet–Hoeffding & Censoring Bounds -/

theorem frechet_hoeffding_bounds {pA pB pAB : Rat}
    (h11 : 0 ≤ pAB) (h10 : 0 ≤ pA - pAB) (h01 : 0 ≤ pB - pAB) (h00 : 0 ≤ 1 - pA - pB + pAB) :
    max 0 (pA + pB - 1) ≤ pAB ∧ pAB ≤ min pA pB := by
  constructor
  · simp only [max]; split <;> grind
  · simp only [min]; split <;> grind

theorem frechet_hoeffding_nonempty {pA pB : Rat}
    (hA0 : 0 ≤ pA) (hA1 : pA ≤ 1) (hB0 : 0 ≤ pB) (hB1 : pB ≤ 1) :
    0 ≤ max 0 (pA + pB - 1) ∧ max 0 (pA + pB - 1) ≤ min pA pB := by
  constructor
  · simp only [max]; split <;> grind
  · simp only [max, min]; split <;> split <;> grind

def censL (n d c : Rat) : Rat := 1 - (d + c) / n
def censU (n d : Rat) : Rat := 1 - d / n

theorem cens_bounds {n d c : Rat} (hn : 0 < n) (hd : 0 ≤ d) (hc : 0 ≤ c) (hdc : d + c ≤ n) :
    0 ≤ censL n d c ∧ censL n d c ≤ censU n d ∧ censU n d ≤ 1 := by
  unfold censL censU
  have hi := Rat.mul_inv_cancel n (by grind)
  have h1 : 1 - (d + c) / n = (n - d - c) / n := by rw [Rat.div_def, Rat.div_def]; grind
  have h2 : (1 - d / n) - (1 - (d + c) / n) = c / n := by
    rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
  have h3 : 0 ≤ d / n := rat_div_nonneg hd (by grind)
  refine ⟨?_, ?_, ?_⟩
  · rw [h1]; exact rat_div_nonneg (by grind) (by grind)
  · apply rat_le_of_sub_nonneg; rw [h2]; exact rat_div_nonneg hc (by grind)
  · grind

theorem cens_width {n d c : Rat} (hn : n ≠ 0) :
    censU n d - censL n d c = c / n := by
  unfold censU censL
  have hi := Rat.mul_inv_cancel n hn
  rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind

theorem cens_containment {n d c s : Rat} (hn : 0 < n) (hlo : d ≤ s) (hhi : s ≤ d + c) :
    censL n d c ≤ 1 - s / n ∧ 1 - s / n ≤ censU n d := by
  unfold censL censU
  have hi := Rat.mul_inv_cancel n (by grind)
  have h1 : (1 - s / n) - (1 - (d + c) / n) = (d + c - s) / n := by
    rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
  have h2 : (1 - d / n) - (1 - s / n) = (s - d) / n := by
    rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
  constructor
  · apply rat_le_of_sub_nonneg; rw [h1]; exact rat_div_nonneg (by grind) (by grind)
  · apply rat_le_of_sub_nonneg; rw [h2]; exact rat_div_nonneg (by grind) (by grind)

/-! ## A.1 #8: Keynes (1921) Evidential Weight V(n) = n / (n + k) -/

def keynesWeight (n k : Rat) : Rat := n / (n + k)

theorem keynesWeight_bounds {n k : Rat} (hn : 0 ≤ n) (hk : 0 < k) :
    0 ≤ keynesWeight n k ∧ keynesWeight n k < 1 := by
  unfold keynesWeight
  have hden : 0 < n + k := by grind
  have hi := Rat.mul_inv_cancel (n + k) (by grind)
  have hlo : 0 ≤ n / (n + k) := rat_div_nonneg hn (by grind)
  have hdiff : 1 - n / (n + k) = k / (n + k) := by rw [Rat.div_def, Rat.div_def]; grind
  have hhi : 0 < 1 - n / (n + k) := by rw [hdiff]; exact rat_div_pos hk hden
  exact ⟨hlo, by grind⟩

theorem keynesWeight_zero (k : Rat) : keynesWeight 0 k = 0 := by
  unfold keynesWeight; rw [Rat.div_def]; grind

theorem keynesWeight_complement {n k : Rat} (hne : n + k ≠ 0) :
    1 - keynesWeight n k = k / (n + k) := by
  unfold keynesWeight
  have hi := Rat.mul_inv_cancel (n + k) hne
  rw [Rat.div_def, Rat.div_def]; grind

theorem keynesWeight_mono_n {n1 n2 k : Rat} (hn1 : 0 ≤ n1) (hle : n1 ≤ n2) (hk : 0 < k) :
    keynesWeight n1 k ≤ keynesWeight n2 k := by
  unfold keynesWeight
  have hd1 : 0 < n1 + k := by grind
  have hd2 : 0 < n2 + k := by grind
  have hdiff : n2 / (n2 + k) - n1 / (n1 + k) = k * (n2 - n1) / ((n1 + k) * (n2 + k)) := by
    have hi1 := Rat.mul_inv_cancel (n1 + k) (by grind)
    have hi2 := Rat.mul_inv_cancel (n2 + k) (by grind)
    have hi12 := Rat.mul_inv_cancel ((n1 + k) * (n2 + k)) (by have := Rat.mul_pos hd1 hd2; grind)
    rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
  apply rat_le_of_sub_nonneg; rw [hdiff]
  exact rat_div_nonneg (Rat.mul_nonneg (by grind) (by grind)) (Rat.mul_nonneg (by grind) (by grind))

theorem keynesWeight_anti_k {n k1 k2 : Rat} (hn : 0 ≤ n) (hk1 : 0 < k1) (hle : k1 ≤ k2) :
    keynesWeight n k2 ≤ keynesWeight n k1 := by
  unfold keynesWeight
  have hd1 : 0 < n + k1 := by grind
  have hd2 : 0 < n + k2 := by grind
  have hdiff : n / (n + k1) - n / (n + k2) = n * (k2 - k1) / ((n + k1) * (n + k2)) := by
    have hi1 := Rat.mul_inv_cancel (n + k1) (by grind)
    have hi2 := Rat.mul_inv_cancel (n + k2) (by grind)
    have hi12 := Rat.mul_inv_cancel ((n + k1) * (n + k2)) (by have := Rat.mul_pos hd1 hd2; grind)
    rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
  apply rat_le_of_sub_nonneg; rw [hdiff]
  exact rat_div_nonneg (Rat.mul_nonneg hn (by grind)) (Rat.mul_nonneg (by grind) (by grind))

/-! ## A.1 #10: Kish–Moulton Additive vs. Product Identity -/

def deffAdd (d1 d2 : Rat) : Rat := d1 + d2 - 1
def deffProd (d1 d2 : Rat) : Rat := d1 * d2
def deffCluster (mTilde rhoI : Rat) : Rat := 1 + (mTilde - 1) * rhoI
def kishDeffList (ws : List Rat) : Rat := (ws.length : Rat) * rSqSum ws / (rSum ws) ^ 2
def mTildeList (ms : List Rat) : Rat := rSqSum ms / rSum ms

theorem deffProd_sub_deffAdd (d1 d2 : Rat) :
    deffProd d1 d2 - deffAdd d1 d2 = (d1 - 1) * (d2 - 1) := by
  unfold deffProd deffAdd; grind

theorem deffAdd_le_deffProd {d1 d2 : Rat} (h1 : 1 ≤ d1) (h2 : 1 ≤ d2) :
    deffAdd d1 d2 ≤ deffProd d1 d2 := by
  apply rat_le_of_sub_nonneg; rw [deffProd_sub_deffAdd]
  exact Rat.mul_nonneg (by grind) (by grind)

theorem deffProd_lt_deffAdd_neg_icc {mTilde rhoI cv2W : Rat}
    (hm : 1 < mTilde) (hrho : rhoI < 0) (hcv : 0 < cv2W) :
    deffProd (deffCluster mTilde rhoI) (1 + cv2W) <
      deffAdd (deffCluster mTilde rhoI) (1 + cv2W) := by
  have hgap : deffAdd (deffCluster mTilde rhoI) (1 + cv2W) -
      deffProd (deffCluster mTilde rhoI) (1 + cv2W) =
      (mTilde - 1) * (-rhoI) * cv2W := by
    unfold deffAdd deffProd deffCluster; grind
  have hpos : 0 < (mTilde - 1) * (-rhoI) * cv2W :=
    Rat.mul_pos (Rat.mul_pos (by grind) (by grind)) hcv
  grind

private theorem rSum_pos_of_pos {xs : List Rat} (hne : xs ≠ []) (hpos : ∀ x ∈ xs, 0 < x) :
    0 < rSum xs := by
  cases xs with
  | nil => contradiction
  | cons x rest =>
    simp only [rSum]
    have hx : 0 < x := hpos x (by simp)
    have hrest : 0 ≤ rSum rest := rSum_nonneg fun y hy => by
      have := hpos y (List.mem_cons_of_mem x hy); grind
    grind

theorem kishDeffList_ge_one {ws : List Rat} (hne : ws ≠ []) (hpos : ∀ w ∈ ws, 0 < w) :
    1 ≤ kishDeffList ws := by
  unfold kishDeffList
  have hs_pos : 0 < rSum ws := rSum_pos_of_pos hne hpos
  have hden_pos : 0 < (rSum ws) ^ 2 := by
    have : (rSum ws) ^ 2 = rSum ws * rSum ws := by grind
    rw [this]; exact Rat.mul_pos hs_pos hs_pos
  have hcs := rSum_sq_le_len_mul_rSqSum ws
  have hdiff : (ws.length : Rat) * rSqSum ws / (rSum ws) ^ 2 - 1 =
      ((ws.length : Rat) * rSqSum ws - (rSum ws) ^ 2) / (rSum ws) ^ 2 := by
    have hi := Rat.mul_inv_cancel ((rSum ws) ^ 2) (by grind)
    rw [Rat.div_def, Rat.div_def]; grind
  apply rat_le_of_sub_nonneg; rw [hdiff]
  exact rat_div_nonneg (by grind) (by grind)

theorem mBar_le_mTildeList {ms : List Rat} (hne : ms ≠ []) (hpos : ∀ m ∈ ms, 0 < m) :
    rSum ms / (ms.length : Rat) ≤ mTildeList ms := by
  unfold mTildeList
  have hlen_pos : 0 < (ms.length : Rat) := by
    cases ms with
    | nil => contradiction
    | cons _ rest =>
      simp only [List.length_cons]
      have hnn : (0 : Rat) ≤ (rest.length : Rat) := by
        induction rest with
        | nil => decide
        | cons _ tail ih =>
          simp only [List.length_cons]
          have hc : ((tail.length + 1 : Nat) : Rat) = (tail.length : Rat) + 1 := by grind
          rw [hc]; grind
      have hc : ((rest.length + 1 : Nat) : Rat) = (rest.length : Rat) + 1 := by grind
      rw [hc]; grind
  have hs_pos : 0 < rSum ms := rSum_pos_of_pos hne hpos
  have hden_pos : 0 < (ms.length : Rat) * rSum ms := Rat.mul_pos hlen_pos hs_pos
  have hcs := rSum_sq_le_len_mul_rSqSum ms
  have hdiff : rSqSum ms / rSum ms - rSum ms / (ms.length : Rat) =
      ((ms.length : Rat) * rSqSum ms - (rSum ms) ^ 2) / ((ms.length : Rat) * rSum ms) := by
    have hi1 := Rat.mul_inv_cancel (rSum ms) (by grind)
    have hi2 := Rat.mul_inv_cancel (ms.length : Rat) (by grind)
    have hi12 := Rat.mul_inv_cancel ((ms.length : Rat) * rSum ms) (by grind)
    rw [Rat.div_def, Rat.div_def, Rat.div_def]; grind
  apply rat_le_of_sub_nonneg; rw [hdiff]
  exact rat_div_nonneg (by grind) (by grind)

end Stochology.AlgebraFilter1
