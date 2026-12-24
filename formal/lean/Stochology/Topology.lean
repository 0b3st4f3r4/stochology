import Stochology.TopologyTable

namespace Stochology

def fin3All : List (Fin 3) := [0, 1, 2]

def orderedDistinctPairsFin3 : List (Fin 3 × Fin 3) :=
  fin3All.flatMap fun a => fin3All.filterMap fun b => if a < b then some (a, b) else none

theorem allSites_spec : allSites.length = 7 ∧ allSites.Nodup := by decide

theorem orderedDistinctPairsFin3_spec : orderedDistinctPairsFin3.length = 3 := by decide

/-- Constitutive crossing identity `3 * (3 - 1) + 1 = 7` across 3 planes + integral closure. -/
theorem seven_guard_sites_structural :
    allAxes.length = 3 ∧
    allAxes.length * (allAxes.length - 1) + 1 = allSites.length ∧
    orderedDistinctPairsFin3.length * 2 + 1 = allSites.length := by decide

theorem site_axis_partition :
    (allSites.filter (fun s => s.axis == .epi)).length = 3 ∧
    (allSites.filter (fun s => s.axis == .vital)).length = 2 ∧
    (allSites.filter (fun s => s.axis == .gov)).length = 2 := by decide

private def siteTriplesAux : List Site → List Triple
  | [] => []
  | a :: rest =>
    let rec pairs : List Site → List Triple
      | [] => []
      | b :: rest2 => rest2.map (fun c => (a, b, c)) ++ pairs rest2
    pairs rest ++ siteTriplesAux rest

def siteTriples : List Triple :=
  siteTriplesAux allSites

/-- Full orthogonal product `M = S × C(T, 3)` (`7 × 35 = 245` configurations). -/
def allConfigs : List Config :=
  allStrata.flatMap fun s => siteTriples.map fun tr => (s, tr)

def regimeCounts (triples : List Triple) : Nat × Nat × Nat × Nat × Nat :=
  let regs := triples.map fun t => exposureOf (tripleSig t)
  ( (regs.filter (· == .transTriadicKeystone)).length
  , (regs.filter (· == .governanceAxialExposure)).length
  , (regs.filter (· == .vitalAxialExposure)).length
  , (regs.filter (· == .epistemicAxialExposure)).length
  , (regs.filter (· == .pureEpistemicConcentration)).length )

def choose : Nat → Nat → Nat
  | _, 0 => 1
  | 0, _ + 1 => 0
  | n + 1, k + 1 => choose n k + choose n (k + 1)

def vandermondeTriples (e v g : Nat) : Nat :=
  choose 3 e * choose 2 v * choose 2 g

def vandermondeClassCount : ExposureRegime → Nat
  | .transTriadicKeystone => vandermondeTriples 1 1 1
  | .governanceAxialExposure => vandermondeTriples 2 1 0 + vandermondeTriples 1 2 0
  | .vitalAxialExposure => vandermondeTriples 2 0 1 + vandermondeTriples 1 0 2
  | .epistemicAxialExposure => vandermondeTriples 0 2 1 + vandermondeTriples 0 1 2
  | .pureEpistemicConcentration => vandermondeTriples 3 0 0

private theorem siteTriples_len : siteTriples.length = 35 := by decide

theorem allConfigs_len : allConfigs.length = 245 := by
  simp only [allConfigs, allStrata, List.flatMap_cons, List.flatMap_nil, List.append_nil,
    List.length_append, List.length_map, siteTriples_len]

theorem vandermonde_35_structural :
    siteTriples.length = 35 ∧
    siteTriples.Nodup ∧
    allConfigs.length = 245 ∧
    vandermondeClassCount .transTriadicKeystone = 12 ∧
    vandermondeClassCount .governanceAxialExposure = 9 ∧
    vandermondeClassCount .vitalAxialExposure = 9 ∧
    vandermondeClassCount .epistemicAxialExposure = 4 ∧
    vandermondeClassCount .pureEpistemicConcentration = 1 ∧
    regimeCounts siteTriples = (12, 9, 9, 4, 1) ∧
    12 + 9 + 9 + 4 + 1 = siteTriples.length := by
  refine ⟨siteTriples_len, by decide, allConfigs_len, ?_⟩
  decide

def overlap2Triple (a b : Triple) : Bool :=
  let (a1, a2, a3) := a
  let (b1, b2, b3) := b
  let h1 := a1 == b1 || a1 == b2 || a1 == b3
  let h2 := a2 == b1 || a2 == b2 || a2 == b3
  let h3 := a3 == b1 || a3 == b2 || a3 == b3
  (h1 && h2 && !h3) || (h1 && !h2 && h3) || (!h1 && h2 && h3)

def tripleLt (a b : Triple) : Bool :=
  a.1.rank < b.1.rank ||
  (a.1.rank == b.1.rank && (a.2.1.rank < b.2.1.rank ||
    (a.2.1.rank == b.2.1.rank && a.2.2.rank < b.2.2.rank)))

def j73DegSite (t : Triple) : Nat :=
  (siteTriples.filter (fun t' => overlap2Triple t t')).length

theorem j73_site_regular : ∀ t ∈ siteTriples, j73DegSite t = 12 := by decide

private theorem foldl_add_const {α : Type} (f : α → Nat) (c : Nat) :
    ∀ (xs : List α) (acc : Nat),
      (∀ x ∈ xs, f x = c) →
      xs.foldl (fun a x => a + f x) acc = acc + xs.length * c
  | [], acc, _ => by simp
  | x :: xs, acc, h => by
    have hx : f x = c := h x (by simp)
    have hxs : ∀ y ∈ xs, f y = c := fun y hy => h y (by simp [hy])
    simp only [List.foldl_cons, hx, foldl_add_const f c xs (acc + c) hxs, List.length_cons]
    rw [Nat.add_mul, Nat.one_mul]
    omega

private theorem j73DegSite_sum :
    (siteTriples.foldl (fun acc t => acc + j73DegSite t) 0) = 420 := by
  rw [foldl_add_const j73DegSite 12 siteTriples 0 j73_site_regular, siteTriples_len]

private theorem j73_site_regular_all :
    siteTriples.all (fun t => j73DegSite t == 12) = true :=
  List.all_eq_true.mpr (fun t ht => beq_iff_eq.mpr (j73_site_regular t ht))

theorem j73_site_invariants :
    siteTriples.length = 35 ∧
    siteTriples.all (fun t => j73DegSite t == 12) = true ∧
    (siteTriples.foldl (fun acc t => acc + j73DegSite t) 0) / 2 = 210 := by
  refine ⟨siteTriples_len, j73_site_regular_all, ?_⟩
  rw [j73DegSite_sum]

/-- Product-graph invariants for Quotient 1:
    `P_7 □ J(7,3)` (`7*210 + 6*35 = 1680` edges) and
    `K_7 □ J(7,3)` (`18`-regular, `245*18/2 = 2205` edges). -/
theorem product_245_invariants :
    allStrata.length * siteTriples.length = 245 ∧
    allStrata.length * 210 + (allStrata.length - 1) * siteTriples.length = 1680 ∧
    (allStrata.length - 1 + 12) = 18 ∧
    (245 * 18) / 2 = 2205 := by decide

def expectedStratum (idx : Nat) : Stratum :=
  match idx / 5 with
  | 0 => .s1 | 1 => .s2 | 2 => .s3 | 3 => .s4 | 4 => .s5 | 5 => .s6 | _ => .s7

def fiberForRow (_s : Stratum) (r : ExposureRegime) : List Triple :=
  siteTriples.filter (fun tr => exposureOf (tripleSig tr) == r)

theorem tableB1_row_and_signature_parity :
    tableB1.length = 35 ∧
    (tableB1.map (·.idx)) = (List.range 35) ∧
    tableB1.all (fun r =>
      r.idx < 35 &&
      r.chapter == 56 + r.idx &&
      r.stratum == expectedStratum r.idx &&
      (quotientOf r.stratum r.regime).val == r.idx &&
      r.anchor == stratumAnchor r.stratum &&
      r.fiberSize == vandermondeClassCount r.regime &&
      r.endoCount + r.exoCount == r.fiberSize &&
      (fiberForRow r.stratum r.regime).length == r.fiberSize &&
      ((fiberForRow r.stratum r.regime).filter (fun tr => tripleContains tr r.anchor)).length == r.endoCount
    ) = true := by decide

private theorem stratum_endo_15 :
    allStrata.all (fun s =>
      (siteTriples.filter (fun tr => tripleContains tr (stratumAnchor s))).length == 15) = true := by
  decide

private theorem stratum_exo_20 :
    allStrata.all (fun s =>
      (siteTriples.filter (fun tr => !tripleContains tr (stratumAnchor s))).length == 20) = true := by
  decide

private theorem filter_map_length {α β : Type} (p : β → Bool) (f : α → β) :
    ∀ (xs : List α), (List.filter p (xs.map f)).length = (List.filter (fun x => p (f x)) xs).length
  | [] => rfl
  | x :: xs => by
    simp only [List.map_cons, List.filter_cons]
    cases p (f x) <;> simp [filter_map_length p f xs]

private theorem filter_map_config_endo (s : Stratum) :
    (List.filter isEndogenousConfig (siteTriples.map fun tr => (s, tr))).length =
      (siteTriples.filter (fun tr => tripleContains tr (stratumAnchor s))).length :=
  filter_map_length isEndogenousConfig (fun tr => (s, tr)) siteTriples

private theorem filter_map_config_exo (s : Stratum) :
    (List.filter (fun c => !isEndogenousConfig c) (siteTriples.map fun tr => (s, tr))).length =
      (siteTriples.filter (fun tr => !tripleContains tr (stratumAnchor s))).length :=
  filter_map_length (fun c => !isEndogenousConfig c) (fun tr => (s, tr)) siteTriples

theorem tableB1_exhausts_configs :
    (tableB1.foldl (fun acc r => acc + r.fiberSize) 0) = 245 ∧
    (tableB1.foldl (fun acc r => acc + r.endoCount) 0) = 105 ∧
    (tableB1.foldl (fun acc r => acc + r.exoCount) 0) = 140 ∧
    (allConfigs.filter isEndogenousConfig).length = 105 ∧
    (allConfigs.filter (fun c => !isEndogenousConfig c)).length = 140 ∧
    allStrata.all (fun s =>
      (siteTriples.filter (fun tr => tripleContains tr (stratumAnchor s))).length == 15 &&
      (siteTriples.filter (fun tr => !tripleContains tr (stratumAnchor s))).length == 20) = true := by
  refine ⟨by decide, by decide, by decide, ?_, ?_, ?_⟩
  · have h : (allConfigs.filter isEndogenousConfig).length =
        ((siteTriples.filter (fun tr => tripleContains tr (stratumAnchor .s1))).length +
         (siteTriples.filter (fun tr => tripleContains tr (stratumAnchor .s2))).length +
         (siteTriples.filter (fun tr => tripleContains tr (stratumAnchor .s3))).length +
         (siteTriples.filter (fun tr => tripleContains tr (stratumAnchor .s4))).length +
         (siteTriples.filter (fun tr => tripleContains tr (stratumAnchor .s5))).length +
         (siteTriples.filter (fun tr => tripleContains tr (stratumAnchor .s6))).length +
         (siteTriples.filter (fun tr => tripleContains tr (stratumAnchor .s7))).length) := by
      simp only [allConfigs, allStrata, List.flatMap_cons, List.flatMap_nil, List.append_nil,
        List.filter_append, List.length_append, filter_map_config_endo]
      omega
    rw [h]
    have hs : ∀ s ∈ allStrata,
        (siteTriples.filter (fun tr => tripleContains tr (stratumAnchor s))).length = 15 := by
      intro s hsMem
      have := List.all_eq_true.mp stratum_endo_15 s hsMem
      exact beq_iff_eq.mp this
    rw [hs .s1 (by decide), hs .s2 (by decide), hs .s3 (by decide), hs .s4 (by decide),
        hs .s5 (by decide), hs .s6 (by decide), hs .s7 (by decide)]
  · have h : (allConfigs.filter (fun c => !isEndogenousConfig c)).length =
        ((siteTriples.filter (fun tr => !tripleContains tr (stratumAnchor .s1))).length +
         (siteTriples.filter (fun tr => !tripleContains tr (stratumAnchor .s2))).length +
         (siteTriples.filter (fun tr => !tripleContains tr (stratumAnchor .s3))).length +
         (siteTriples.filter (fun tr => !tripleContains tr (stratumAnchor .s4))).length +
         (siteTriples.filter (fun tr => !tripleContains tr (stratumAnchor .s5))).length +
         (siteTriples.filter (fun tr => !tripleContains tr (stratumAnchor .s6))).length +
         (siteTriples.filter (fun tr => !tripleContains tr (stratumAnchor .s7))).length) := by
      simp only [allConfigs, allStrata, List.flatMap_cons, List.flatMap_nil, List.append_nil,
        List.filter_append, List.length_append, filter_map_config_exo]
      omega
    rw [h]
    have hs : ∀ s ∈ allStrata,
        (siteTriples.filter (fun tr => !tripleContains tr (stratumAnchor s))).length = 20 := by
      intro s hsMem
      have := List.all_eq_true.mp stratum_exo_20 s hsMem
      exact beq_iff_eq.mp this
    rw [hs .s1 (by decide), hs .s2 (by decide), hs .s3 (by decide), hs .s4 (by decide),
        hs .s5 (by decide), hs .s6 (by decide), hs .s7 (by decide)]
  · rw [List.all_eq_true]
    intro s hs
    simp only [Bool.and_eq_true]
    exact ⟨List.all_eq_true.mp stratum_endo_15 s hs, List.all_eq_true.mp stratum_exo_20 s hs⟩

theorem tableB1_anchors_parity :
    stratumAnchors.length = 7 ∧
    (stratumAnchors.map (·.1)).Nodup ∧
    (stratumAnchors.map (·.2)).Nodup ∧
    stratumAnchors.all (fun a => a.2 == stratumAnchor a.1) = true ∧
    tableB1.all (fun r => stratumAnchors.contains (r.stratum, r.anchor)) = true := by decide

theorem tableB1_j73_invariants :
    allConfigs.length = 245 ∧
    siteTriples.length = 35 ∧
    siteTriples.all (fun t => j73DegSite t == 12) = true ∧
    (siteTriples.foldl (fun acc t => acc + j73DegSite t) 0) / 2 = 210 ∧
    (allStrata.length * ((siteTriples.foldl (fun acc t => acc + j73DegSite t) 0) / 2) +
      (allStrata.length - 1) * siteTriples.length) = 1680 ∧
    (allConfigs.length * (12 + (allStrata.length - 1))) / 2 = 2205 := by
  refine ⟨allConfigs_len, siteTriples_len, j73_site_regular_all, ?_, ?_, ?_⟩
  · rw [j73DegSite_sum]
  · rw [j73DegSite_sum, siteTriples_len]; decide
  · rw [allConfigs_len]; decide

theorem seven_guard_sites : 3 * (3 - 1) + 1 = 7 := by decide

theorem vandermonde_35_and_partition :
    12 + 9 + 9 + 4 + 1 = 35 ∧ 5 * 7 = 35 ∧ 7 * 35 = 245 := by decide

theorem johnson_j73_invariants :
    siteTriples.length = 35 ∧
    (∀ t ∈ siteTriples, j73DegSite t = 12) ∧
    (siteTriples.foldl (fun acc t => acc + j73DegSite t) 0) / 2 = 210 ∧
    7 * 210 + 6 * 35 = 1680 ∧
    245 * 18 / 2 = 2205 := by
  exact ⟨j73_site_invariants.1, j73_site_regular, j73_site_invariants.2.2, by decide, by decide⟩

/-! ### Dual Stratum 0 (`S0R1`–`S0R5`, `C(S, 3) = 35`, zero eighth guard site) -/

private def stratumTriplesAux : List Stratum → List StratumTriple
  | [] => []
  | a :: rest =>
    let rec pairs : List Stratum → List StratumTriple
      | [] => []
      | b :: rest2 => rest2.map (fun c => (a, b, c)) ++ pairs rest2
    pairs rest ++ stratumTriplesAux rest

def metaTriples : List StratumTriple :=
  stratumTriplesAux allStrata

def overlap2StratumTriple (a b : StratumTriple) : Bool :=
  let (a1, a2, a3) := a
  let (b1, b2, b3) := b
  let h1 := a1 == b1 || a1 == b2 || a1 == b3
  let h2 := a2 == b1 || a2 == b2 || a2 == b3
  let h3 := a3 == b1 || a3 == b2 || a3 == b3
  (h1 && h2 && !h3) || (h1 && !h2 && h3) || (!h1 && h2 && h3)

def j73DegStratum (t : StratumTriple) : Nat :=
  (metaTriples.filter (fun t' => overlap2StratumTriple t t')).length

def metaRegimeCounts : Nat × Nat × Nat × Nat × Nat :=
  let regs := metaTriples.map metaRegime
  ( (regs.filter (· == .transTriadicKeystone)).length
  , (regs.filter (· == .governanceAxialExposure)).length
  , (regs.filter (· == .vitalAxialExposure)).length
  , (regs.filter (· == .epistemicAxialExposure)).length
  , (regs.filter (· == .pureEpistemicConcentration)).length )

theorem meta_vandermonde_35_structural :
    metaTriples.length = 35 ∧
    metaTriples.Nodup ∧
    metaRegimeCounts = (12, 9, 9, 4, 1) ∧
    tableB0.length = 5 ∧
    (tableB0.foldl (fun acc r => acc + r.fiberSize) 0) = 35 ∧
    tableB0.all (fun r => r.chapter == 51 + r.idx) = true ∧
    tableB0.all (fun r =>
      r.e2eCount == (metaTriples.filter (fun t => metaRegime t == r.regime && stratumTripleSpan t == 6)).length &&
      r.contigCount == (metaTriples.filter (fun t => metaRegime t == r.regime && stratumTripleSpan t == 2)).length) = true := by
  decide

theorem j73_stratum_regular :
    (∀ t ∈ metaTriples, j73DegStratum t = 12) ∧
    (metaTriples.foldl (fun acc t => acc + j73DegStratum t) 0) / 2 = 210 := by
  have hreg : ∀ t ∈ metaTriples, j73DegStratum t = 12 := by decide
  refine ⟨hreg, ?_⟩
  rw [foldl_add_const j73DegStratum 12 metaTriples 0 hreg]
  have hlen : metaTriples.length = 35 := by decide
  rw [hlen]

theorem stratum_participation_15_20 :
    allStrata.all (fun s =>
      (metaTriples.filter (fun tr => stratumTripleContains tr s)).length == 15 &&
      (metaTriples.filter (fun tr => !stratumTripleContains tr s)).length == 20) = true := by
  decide

theorem span_palindrome_35 :
    (metaTriples.filter (fun t => stratumTripleSpan t == 2)).length = 5 ∧
    (metaTriples.filter (fun t => stratumTripleSpan t == 3)).length = 8 ∧
    (metaTriples.filter (fun t => stratumTripleSpan t == 4)).length = 9 ∧
    (metaTriples.filter (fun t => stratumTripleSpan t == 5)).length = 8 ∧
    (metaTriples.filter (fun t => stratumTripleSpan t == 6)).length = 5 ∧
    (∀ t ∈ metaTriples, metaRegime t = .transTriadicKeystone → stratumTripleSpan t ≥ 3) ∧
    (∀ t ∈ metaTriples, metaRegime t = .epistemicAxialExposure → stratumTripleSpan t ≥ 4) := by
  decide

theorem total_part_v_280_no_eighth_site :
    metaTriples.length + allConfigs.length = 280 ∧ allSites.length = 7 := by
  have hm : metaTriples.length = 35 := by decide
  rw [hm, allConfigs_len]
  decide

end Stochology
