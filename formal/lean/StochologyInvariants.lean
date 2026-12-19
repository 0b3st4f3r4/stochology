import Stochology

namespace StochologyInvariants

open Stochology

export Stochology (
  Axis Site PropId Reason Verdict Out
  maxAbs scale min3 inBounds inScale foldList
  non_compensatory_leontief_iff leontief_non_compensatory_immunity leontief_ordinal_invariance
  Tx weakestOn sealCheck prestageCheck presentMargins evalStage acceptOrder accept
  witnesses ins perms precedes separatesPerm
  StepReading Diagnosis foldScores bindingAxis firstAbsorbed? terminalReserveOf diagnose
  Stratum ExposureRegime QuotientId OrderId MetaQuotientId metaIdx MetaRow tableB0
  StratumTriple stratumTripleToList stratumTripleContains stratumTripleSpan metaTripleSig metaRegime
  layer allAxes allSites allStrata allOrders allRegimes
  tripleToList tripleSig exposureOf TableRow stratumAnchors tableB1
  allConfigs isEndogenousConfig configRegime projectConfig
  orderedDistinctPairsFin3 siteTriples metaTriples overlap2Triple j73DegSite j73DegStratum
  seven_guard_sites_structural site_axis_partition vandermonde_35_structural product_245_invariants
  j73_site_invariants j73_site_regular tableB1_row_and_signature_parity tableB1_exhausts_configs
  tableB1_anchors_parity tableB1_j73_invariants
  meta_vandermonde_35_structural j73_stratum_regular stratum_participation_15_20 span_palindrome_35
  total_part_v_280_no_eighth_site gMetaEdges gMeta_acyclic_rooted_s0r1
  g1Edges g1Parents g1Children coneTable cone coneH
  g1_edges_count g1_no_cycles g1_topology_invariants g1Sinks
  zero_axis_upstream_inheritance coneH_monotone_cone coneH_leontief_collapse
  VectorRow stepVectors sealVectors acceptVectors diagnoseVectors allVectors checkRow
  step_conformance_28 seal_conformance_4 accept_conformance_21 diagnose_conformance_7
  allVectors_count allVectors_fn_counts allVectors_conformance_60 allVectors_corpus_coverage
  GovError DifferentialSign ValidDifferentialDomain differentialSign signedDifferential
  differentialSign_ok_iff differentialSign_rejects_out_of_domain differentialSign_trichotomy
)

theorem contingency_invariance (tx : Tx) (c1 c2 : Nat) :
    accept { tx with contingency := c1 } = accept { tx with contingency := c2 } :=
  Stochology.contingency_invariance tx c1 c2

theorem non_compensatory_leontief (e v g τ : Int) :
    e < τ ∨ v < τ ∨ g < τ → min3 e v g < τ :=
  (non_compensatory_leontief_iff e v g τ).mpr

theorem seven_guard_sites : 3 * (3 - 1) + 1 = 7 :=
  Stochology.seven_guard_sites

theorem vandermonde_35_and_partition : (12 + 9 + 9 + 4 + 1 = 35) ∧ (5 * 7 = 35) :=
  ⟨Stochology.vandermonde_35_and_partition.1, Stochology.vandermonde_35_and_partition.2.1⟩

theorem product_245_and_bipartition :
    (tableB1.foldl (fun acc r => acc + r.fiberSize) 0) = 245 ∧
    (tableB1.foldl (fun acc r => acc + r.endoCount) 0) = 105 ∧
    (tableB1.foldl (fun acc r => acc + r.exoCount) 0) = 140 ∧
    (allStrata.length * 210 + (allStrata.length - 1) * siteTriples.length = 1680) ∧
    ((245 * 18) / 2 = 2205) :=
  ⟨tableB1_exhausts_configs.1, tableB1_exhausts_configs.2.1, tableB1_exhausts_configs.2.2.1,
    product_245_invariants.2.1, product_245_invariants.2.2.2⟩

theorem stage_non_commutation_119 :
    (perms [1, 2, 3, 4, 5]).length = 120 ∧
    (perms [1, 2, 3, 4, 5]).all separatesPerm = true :=
  Stochology.stage_non_commutation_119

theorem johnson_j73_invariants :
    siteTriples.length = 35 ∧
    (∀ x ∈ siteTriples, j73DegSite x = 12) ∧
    (siteTriples.foldl (fun acc x => acc + j73DegSite x) 0) / 2 = 210 :=
  ⟨Stochology.johnson_j73_invariants.1, Stochology.johnson_j73_invariants.2.1,
    Stochology.johnson_j73_invariants.2.2.1⟩

theorem core_vectors_conformance :
    acceptVectors.length = 21 ∧
    acceptVectors.all (fun row => row.fn == 1 && checkRow row) = true :=
  ⟨accept_vectors_count, accept_conformance_21⟩

theorem pre_absorption_vital_ignores_absorbed (pfx sfx : List StepReading)
    (absStep : StepReading) (hAbs : absStep.absorbed = true) :
    (diagnose (pfx ++ absStep :: sfx)).sVital = (diagnose (pfx ++ sfx)).sVital :=
  Stochology.pre_absorption_vital_ignores_absorbed pfx sfx absStep hAbs

theorem missing_nonabsorbed_vital_poisons_fold (pfx sfx : List StepReading)
    (missStep : StepReading) (hNotAbs : missStep.absorbed = false) (hNone : missStep.sVital = none) :
    (diagnose (pfx ++ missStep :: sfx)).sVital = none :=
  Stochology.missing_nonabsorbed_vital_poisons_fold pfx sfx missStep hNotAbs hNone

theorem absorbed_never_binds_vital (steps : List StepReading)
    (hAbs : (diagnose steps).absorbed = true) :
    (diagnose steps).bindingAxis ≠ some .vital :=
  Stochology.absorbed_never_binds_vital steps hAbs

theorem differential_sign_trichotomy (gov pivot : Int)
    (hdom : ValidDifferentialDomain gov pivot) :
    (gov < pivot → differentialSign gov pivot = .ok .negative) ∧
    (gov = pivot → differentialSign gov pivot = .ok .neutral) ∧
    (gov > pivot → differentialSign gov pivot = .ok .positive) :=
  have ⟨hp, hn, hz⟩ := differentialSign_trichotomy gov pivot hdom
  ⟨hn, hz, hp⟩

end StochologyInvariants
