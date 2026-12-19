#!/usr/bin/env python3
"""Generate web assets, WASM kernel, and architecture/provenance JSON for Stochology."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

_TOOLS_DIR = str(Path(__file__).resolve().parent)
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)

from _stoch_corpus import (
    CITE_YEAR_RE,
    compute_g1_and_j73_edges,
    extract_claim_source_key,
    parse_table_b1_orders,
    populate_part_v_parents,
)
from _stoch_corpus import (
    clean_md_inline as _clean_md_inline,
)
from _stoch_corpus import (
    extract_cite_keys as _extract_cite_keys,
)

ROOT = Path(__file__).resolve().parents[1]
BOOK_SRC = ROOT / "book-src"
THEME_DIR = ROOT / "theme"
MODULES_DIR = THEME_DIR / "modules"
APP_B = BOOK_SRC / "appendix-b-architecture-verification.md"
APP_C = BOOK_SRC / "appendix-c-sources.md"
APP_D = BOOK_SRC / "appendix-d-claim-ledger.md"
APP_G = BOOK_SRC / "appendix-g-glossary.md"
WASM_TARGET = ROOT / "target" / "wasm32-unknown-unknown" / "release" / "stoch_abi.wasm"
WASM_BUDGET = 16384
PLATE_IMG_OR_PICTURE_RE = re.compile(
    r'<picture\b[^>]*>.*?</picture>|<img\b(?=[^>]*\bsrc="((?:\.\./)?)plates/([^"/]+)\.jpg")[^>]*>',
    re.DOTALL | re.IGNORECASE,
)

DOI_RE = re.compile(r"<(https?://doi\.org/[^>]+)>|(https?://doi\.org/\S+)")
TERM_RE = re.compile(r"^- \*\*(.+?)\*\*\s*(.+)$")
TABLE_SEP_RE = re.compile(r"^\|\s*:?---")

COLLISION_SYMBOLS = {"R", "S", "ρ", "rho", "τ", "tau", "V", "K", "k", "α", "alpha", "ε", "eps"}

PART_VI_VII_PAIRS = [
    {"site": "T1", "window": "t < t_disp", "title": "Framing (P3->P2)", "laminar": 91, "superposed": 98, "laminarFile": "91-posture-before-bowstring-draws.html", "superFile": "98-fracturing-the-frame-before-the-seal.html", "note": "Ex-ante frame vs. premise rigging & unsealed reopening"},
    {"site": "T2", "window": "t0-", "title": "Severity (P2->P1)", "laminar": 92, "superposed": 99, "laminarFile": "92-aiming-against-counterfactual-winds.html", "superFile": "99-yesterdays-crosswind-in-the-string.html", "note": "Counterfactual error severity vs. crosswind drift"},
    {"site": "T3", "window": "t0", "title": "Archive (P1->P2)", "laminar": 93, "superposed": 100, "laminarFile": "93-what-the-wind-leaves-on-stone.html", "superFile": "100-collision-at-ten-bits-per-second.html", "note": "Stone-mark witness vs. 10 bits/s audit saturation"},
    {"site": "T4", "window": "(t0, t1)", "title": "Formalization (P2->P3)", "laminar": 94, "superposed": 101, "laminarFile": "94-curvature-of-the-flight-path.html", "superFile": "101-arrows-that-bend-the-strata.html", "note": "Scalar convexity gap vs. cross-strata distortion"},
    {"site": "T5", "window": "t0+", "title": "Temporal (P1->P3)", "laminar": 95, "superposed": 102, "laminarFile": "95-crosswind-clock-and-vessel.html", "superFile": "102-the-hijacked-kairos-and-exception.html", "note": "TTS vs. TTR recovery clock vs. hijacked kairos"},
    {"site": "T6", "window": "t1", "title": "Performative (P3->P1)", "laminar": 96, "superposed": 103, "laminarFile": "96-when-the-target-reads-the-archer.html", "superFile": "103-when-the-target-draws-its-bow.html", "note": "Goodhart gaming vs. mutual strategic targeting"},
    {"site": "T7", "window": "t > t1", "title": "Closure (Integral)", "laminar": 97, "superposed": 104, "laminarFile": "97-sealed-bow-and-uncommuted-verdict.html", "superFile": "104-unsealing-the-vault-after-impact.html", "note": "Non-commuted closure vs. unsealing the escrow vault"},
]

DOORS = [
    {"id": "d1", "title": "Room 1 · S1 Physical Substrates", "orders": ["S1R1", "S1R2", "S1R3", "S1R4", "S1R5"], "spiral": ["00-preface.html", "29-aim-and-the-three-planes.html", "47-irreversible-time-vital-margin.html", "stratum-i-opening.html", "56-s1-r1-physical-keystones.html", "59-s1-r4-physical-epistemic-exposure.html"]},
    {"id": "d2", "title": "Room 2 · S2 Formal Instruments", "orders": ["S2R1", "S2R2", "S2R3", "S2R4", "S2R5"], "spiral": ["00-preface.html", "29-aim-and-the-three-planes.html", "41-the-triad-and-the-minimum.html", "stratum-ii-opening.html", "61-s2-r1-formal-keystones.html", "62-s2-r2-formal-governance-exposure.html"]},
    {"id": "d3", "title": "Room 3 · S3 Living Systems", "orders": ["S3R1", "S3R2", "S3R3", "S3R4", "S3R5"], "spiral": ["00-preface.html", "25-evolution-variation-selection.html", "46-non-identical-asymmetry-heavy-tails.html", "stratum-iii-opening.html", "66-s3-r1-living-keystones.html", "69-s3-r4-living-epistemic-exposure.html"]},
    {"id": "d4", "title": "Room 4 · S4 Clinical & Formative", "orders": ["S4R1", "S4R2", "S4R3", "S4R4", "S4R5"], "spiral": ["00-preface.html", "36-decision-loss-threshold.html", "45-world-to-archive-big-data-paradox.html", "stratum-iv-opening.html", "71-s4-r1-clinical-keystones.html", "72-s4-r2-clinical-governance-exposure.html"]},
    {"id": "d5", "title": "Room 5 · S5 Archives & Media", "orders": ["S5R1", "S5R2", "S5R3", "S5R4", "S5R5"], "spiral": ["00-preface.html", "16-what-knowledge-is.html", "45-world-to-archive-big-data-paradox.html", "stratum-v-opening.html", "76-s5-r1-archival-keystones.html", "78-s5-r3-archival-vital-exposure.html"]},
    {"id": "d6", "title": "Room 6 · S6 Strategic & Economic", "orders": ["S6R1", "S6R2", "S6R3", "S6R4", "S6R5"], "spiral": ["00-preface.html", "40-institution-incentive-metric.html", "48-reactive-worlds-performativity-goodhart.html", "stratum-vi-opening.html", "81-s6-r1-strategic-keystones.html", "83-s6-r3-strategic-vital-exposure.html"]},
    {"id": "d7", "title": "Room 7 · S7 Law & Infrastructure", "orders": ["S7R1", "S7R2", "S7R3", "S7R4", "S7R5"], "spiral": ["00-preface.html", "41-the-triad-and-the-minimum.html", "49-moral-luck-apt-agency-institutions.html", "stratum-vii-opening.html", "86-s7-r1-legal-keystones.html", "89-s7-r4-legal-epistemic-exposure.html"]},
]

LEAN_CHAPTER_MAP = [
    {"thm": "contingency_invariance", "chapters": [29, 41, 56, 91, 97], "plane": "E/G", "note": "accept(tx) is bit-invariant under changes to Tx.contingency (skopos)."},
    {"thm": "non_compensatory_leontief", "chapters": [8, 29, 41, 50], "plane": "All", "note": "Any axis below tau forces min3(e, v, g) < tau without substitution."},
    {"thm": "stage_non_commutation_119", "chapters": [41, 50, 97], "plane": "Grammar", "note": "All 120 permutations of stages 1..5 yield a separating order defect (checked vs canonical order)."},
    {"thm": "product_245_and_bipartition", "chapters": [9, 56, 90, 101], "plane": "Architecture", "note": "tableB1 sums to 245 configurations (105 endo, 140 exo), 1680 P7□J(7,3) and 2205 K7□J(7,3) edges."},
    {"thm": "seven_guard_sites", "chapters": [29, 41, 50, 91], "plane": "All", "note": "3*(3-1)+1 = 7 constitutive mediation crossings T1..T7."},
    {"thm": "vandermonde_35_and_partition", "chapters": [9, 56, 101], "plane": "Architecture", "note": "12 + 9 + 9 + 4 + 1 = 35 and 5 * 7 = 35 across Part V."},
    {"thm": "johnson_j73_invariants", "chapters": [56, 90, 101], "plane": "Architecture", "note": "35 triples form a 12-regular Johnson graph J(7,3) with 210 couplings."},
    {"thm": "core_vectors_conformance", "chapters": [50, 61], "plane": "Grammar", "note": "All 21 normative accept conformance vectors match kernel execution."},
    {"thm": "pre_absorption_vital_ignores_absorbed", "chapters": [47, 50, 95, 102], "plane": "V", "note": "Retrospective diagnostic fold ignores absorbed steps in sVital."},
    {"thm": "missing_nonabsorbed_vital_poisons_fold", "chapters": [47, 95, 102], "plane": "V", "note": "Missing non-absorbed vital readings poison sVital cleanly to none."},
    {"thm": "absorbed_never_binds_vital", "chapters": [47, 102], "plane": "V", "note": "Diagnoses flagged absorbed never assign bindingAxis = .vital."},
    {"thm": "differential_sign_trichotomy", "chapters": [40, 49, 85, 103], "plane": "G", "note": "Replicator governance differential cleanly partitions negative / neutral / positive."},
]

FALSIFIERS_CATALOG = [
    {"id": "F1", "name": "Epistemic Transport (S_epi)", "summary": "Tests whether epistemic margins cut coverage shortfall across non-random missingness and clustering against audited out-of-sample targets."},
    {"id": "F2", "name": "Heavy Tails & Queues (S_vital)", "summary": "Tests whether vital margins prevent barrier absorption under heavy-tailed shocks and queue congestion once the unilateral shock-exposure gate passes."},
    {"id": "F3", "name": "Multitask Proxy Gaming (S_gov)", "summary": "Tests whether governance curbs proxy cannibalization of the substantive goal over matched-endowment control arms."},
    {"id": "F4", "name": "Non-Compensability (M_Leontief)", "summary": "Tests whether strict minimum guards outperform doubled physical slack substitution at matched endowment under mild shocks."},
    {"id": "F5", "name": "Cross-Perimeter Non-Externalization (Theta_basin)", "summary": "Tests whether the reception-basin fold catches cross-perimeter harm export invisible to local three-axis checks."},
]

REFUSALS_CATALOG = [
    {"id": "R1", "name": "No Metric Surveillance Over Reception", "summary": "Bans scorecards or forced identification demands that erase alterity or exhaust recipients' finite capacity."},
    {"id": "R2", "name": "No Scapegoating or Double Binds", "summary": "Bans sacrificial blame shifting, silenced double binds, and retaliation against dependent whistleblowers or unsafe-work refusals."},
    {"id": "R3", "name": "No Covert Cognitive Manipulation", "summary": "Separates transparent premise alignment from concealed framing rigs and cognitive precarization."},
    {"id": "CARE/FPIC", "name": "CARE Data Sovereignty & FPIC", "summary": "Bars compulsory extraction of Indigenous, traditional, or community knowledge under open-data mandates without Free, Prior, and Informed Consent."},
]

BRAKES_CATALOG = [
    {"id": "B1", "name": "Brake 1 · Skeptical Inflation vs. CORP Resolution", "summary": "Audits cross-validated within-stratum resolution and PRI-verified support bounds so analysts neither pad intervals trivially nor understate selection bias."},
    {"id": "B2", "name": "Brake 2 · Regressive Hoarding vs. Welfare Ceiling", "summary": "Provides an ex-post audit of regressive hoarding strictly above the physical survival-and-impairment floor without rationing survival buffers."},
    {"id": "B3", "name": "Brake 3 · Procedural Theater vs. Bounded Kairos Fast-Path", "summary": "Fences emergency fast-paths with independent clock monitors, two-track algedonic intake, non-self-extending sunsets, and escrowed clawbacks."},
    {"id": "B4", "name": "Brake 4 · Anti-Checklist Rule & Leontief Box", "summary": "Forbids turning D_diag = (M_Leontief, Theta_basin) into a live control target, KPI, compliance rubric, or mechanical answer key."},
]

COMPANION_ROOMS = [
    {
        "room": "S1",
        "doorId": "d1",
        "anchor": "T5*",
        "title": "S1 · Physical Substrates",
        "caseId": "s1-deepwater-challenger",
        "caseTitle": "Macondo Negative-Pressure Test & Challenger Flight Readiness Waivers",
        "indicatorTrap": "Treating unvalidated test rationalizations and serial Flight Readiness waivers as safety clearance while physical survival windows collapse below effective recovery time.",
        "defaultSites": ["T1", "T3", "T5"],
        "defaultFalsifiers": ["F2", "F4"],
        "scopeShelters": ["Brake 4"],
        "probeId": "kingman",
        "chapters": [
            {"label": "Ch. 47 · Irreversible Time & Vital Margin", "file": "47-irreversible-time-vital-margin.html"},
            {"label": "Ch. 56 · S1R1 Physical Keystones", "file": "56-s1-r1-physical-keystones.html"},
            {"label": "Ch. 59 · S1R4 Physical Epistemic Exposure", "file": "59-s1-r4-physical-epistemic-exposure.html"},
            {"label": "Ch. 104 · Unsealing the Vault After Impact", "file": "104-unsealing-the-vault-after-impact.html"},
        ],
        "prompts": {
            "p1": "On the World plane (P1), which physical barrier, thermal threshold, or queue saturation clock sits closest to an irreversible ruin horizon?",
            "p2": "On the Archive plane (P2), which anomalous pressure readings, near-miss precursors, or serial waivers were normalized away before commitment?",
            "p3": "On the Institution plane (P3), who held authority to trigger a non-retaliatory hold when engineering objections lacked formal veto power?",
            "collective": "Comparing frames across roles, where did management burden-of-proof reversal hide a shared T5* temporal collapse?",
        },
        "evidenceSpecs": [("Deepwater Horizon", "drilling:2011"), ("Vaughan (1996)", "vaughan:1996")],
    },
    {
        "room": "S2",
        "doorId": "d2",
        "anchor": "T1*",
        "title": "S2 · Formal Instruments",
        "caseId": "s2-hubble-horizon",
        "caseTitle": "Hubble Null Corrector Calibration & Post Office Horizon Computer Evidence",
        "indicatorTrap": "Treating internal certification sign-offs or automated system logs as infallible oracle truth without independent reference verification or paraconsistent fault containment.",
        "defaultSites": ["T1", "T3", "T7"],
        "defaultFalsifiers": ["F1", "F3"],
        "scopeShelters": ["Brake 4"],
        "probeId": "fde",
        "chapters": [
            {"label": "Ch. 41 · The Triad and the Minimum", "file": "41-the-triad-and-the-minimum.html"},
            {"label": "Ch. 61 · S2R1 Formal Keystones", "file": "61-s2-r1-formal-keystones.html"},
            {"label": "Ch. 62 · S2R2 Formal Governance Exposure", "file": "62-s2-r2-formal-governance-exposure.html"},
        ],
        "prompts": {
            "p1": "On the World plane (P1), what physical measurement standard or software fault was excluded from the primary calibration loop?",
            "p2": "On the Archive plane (P2), where did conflicting test outputs get suppressed into a single clean certification instead of quarantined as contradictory?",
            "p3": "On the Institution plane (P3), how did presumption of instrumental dependability shift the burden of proof onto frontline operators who reported faults?",
            "collective": "Where do independent observers disagree on whether the instrument error sat in T1 framing, T3 archival logging, or T7 closure custody?",
        },
        "evidenceSpecs": [("NASA (1990)", "nasa:1990"), ("Christie (2020)", "christie:2020")],
    },
    {
        "room": "S3",
        "doorId": "d3",
        "anchor": "T4*",
        "title": "S3 · Living Systems",
        "caseId": "s3-northern-cod",
        "caseTitle": "Northern Atlantic Cod CPUE Concentration & Biomass Collapse",
        "indicatorTrap": "Mistaking stable catch-per-unit-effort rates on shrinking fish aggregations for biological abundance until a nonlinear regime collapse hits.",
        "defaultSites": ["T3", "T4", "T5"],
        "defaultFalsifiers": ["F1", "F2"],
        "scopeShelters": ["Brake 4"],
        "probeId": "leontief",
        "chapters": [
            {"label": "Ch. 46 · Non-Identical, Convexity & Heavy Tails", "file": "46-non-identical-asymmetry-heavy-tails.html"},
            {"label": "Ch. 66 · S3R1 Living Keystones", "file": "66-s3-r1-living-keystones.html"},
            {"label": "Ch. 69 · S3R4 Living Epistemic Exposure", "file": "69-s3-r4-living-epistemic-exposure.html"},
        ],
        "prompts": {
            "p1": "On the World plane (P1), which nonlinear ecological concentration or heavy-tailed shock renders mean biomass projections fatally misleading?",
            "p2": "On the Archive plane (P2), why does targeted harvesting bias commercial catch logs against independent biological stock surveys?",
            "p3": "On the Institution plane (P3), what livelihood and community buffers failed to constrain quota setting before the moratorium?",
            "collective": "Across ecological and community stewards, which T4* curvature or T5 survival limit was crossed prior to formal policy recognition?",
        },
        "evidenceSpecs": [("Hutchings & Myers (1994)", "hutchings+myers:1994")],
    },
    {
        "room": "S4",
        "doorId": "d4",
        "anchor": "T2*",
        "title": "S4 · Clinical & Formative",
        "caseId": "s4-sepsis-cast",
        "caseTitle": "Epic Sepsis Model Alert Fatigue & CAST Surrogate-Endpoint Harm",
        "indicatorTrap": "Confusing surrogate-endpoint suppression or high-volume low-PPV algorithmic alerts with patient survival, exhausting clinical attention and imposing unconsented harm.",
        "defaultSites": ["T2", "T3", "T6"],
        "defaultFalsifiers": ["F1", "F3"],
        "scopeShelters": ["R1", "Brake 4"],
        "probeId": "sepsis",
        "chapters": [
            {"label": "Ch. 27 · What Judging Is, and What It Is Not", "file": "27-what-judging-is.html"},
            {"label": "Ch. 36 · Decision, Loss, Threshold", "file": "36-decision-loss-threshold.html"},
            {"label": "Ch. 71 · S4R1 Clinical Keystones", "file": "71-s4-r1-clinical-keystones.html"},
            {"label": "Ch. 72 · S4R2 Clinical Governance Exposure", "file": "72-s4-r2-clinical-governance-exposure.html"},
        ],
        "prompts": {
            "p1": "On the World plane (P1), where does optimizing a physiological surrogate or raw alert score diverge from real patient mortality and harm?",
            "p2": "On the Archive plane (P2), how do base-rate prevalence, false-alarm fatigue, and missing clinical context distort validation metrics?",
            "p3": "On the Institution plane (P3), does Refusal R1 protect clinicians and patients from metric surveillance that overrides bedside judgment?",
            "collective": "Comparing clinical and patient perspectives, which T2 severity asymmetry or T6 alert saturation needs an explicit non-automated stop?",
        },
        "evidenceSpecs": [("Wong et al. (2021)", "wong:2021"), ("CAST) Investigators (1989)", "investigators:1989")],
    },
    {
        "room": "S5",
        "doorId": "d5",
        "anchor": "T3*",
        "title": "S5 · Archives & Media",
        "caseId": "s5-trc-ofqual",
        "caseTitle": "Peruvian Conflict Multi-List Mortality & Ofqual Grading Revocation",
        "indicatorTrap": "Equating raw archive scale or standardized administrative adjustments with valid inference while selection correlation, missing lists, and unconsented scoring fracture legitimacy.",
        "defaultSites": ["T3", "T4", "T6"],
        "defaultFalsifiers": ["F1", "F3"],
        "scopeShelters": ["CARE/FPIC", "Brake 4"],
        "probeId": "meng",
        "chapters": [
            {"label": "Ch. 45 · From World to Archive: Big Data Paradox", "file": "45-world-to-archive-big-data-paradox.html"},
            {"label": "Ch. 76 · S5R1 Archival Keystones", "file": "76-s5-r1-archival-keystones.html"},
            {"label": "Ch. 78 · S5R3 Archival Vital Exposure", "file": "78-s5-r3-archival-vital-exposure.html"},
        ],
        "prompts": {
            "p1": "On the World plane (P1), who remains uncounted or unevenly affected when administrative records substitute for direct community testimony?",
            "p2": "On the Archive plane (P2), how sensitive are total casualty or grade-allocation estimates to unmeasured selection correlation and prior choice?",
            "p3": "On the Institution plane (P3), how do CARE/FPIC data-sovereignty boundaries prevent coercive archival enclosure and restore public contestability?",
            "collective": "Where do archival analysts and affected communities diverge on T3* silence and which knowledge must stay sheltered from forced extraction?",
        },
        "evidenceSpecs": [("Manrique-Vallier, Ball, & Sulmont (2019)", "manrique-vallier:2019"), ("Ofqual) (2020)", "ofqual:2020")],
    },
    {
        "room": "S6",
        "doorId": "d6",
        "anchor": "T6*",
        "title": "S6 · Strategic & Economic",
        "caseId": "s6-lalonde-repo105",
        "caseTitle": "LaLonde Observational Selection Bias & Lehman Repo 105 Ledger Shift",
        "indicatorTrap": "Treating non-experimental comparison pools or balanced quarter-end accounting sheets as proof of causal or financial solvency when strategic selection hides off-ledger exposure.",
        "defaultSites": ["T3", "T6", "T7"],
        "defaultFalsifiers": ["F1", "F3", "F4"],
        "scopeShelters": ["Brake 4"],
        "probeId": "meng",
        "chapters": [
            {"label": "Ch. 40 · Institution, Incentive, Metric", "file": "40-institution-incentive-metric.html"},
            {"label": "Ch. 48 · Reactive Worlds, Performativity & Goodhart", "file": "48-reactive-worlds-performativity-goodhart.html"},
            {"label": "Ch. 81 · S6R1 Strategic Keystones", "file": "81-s6-r1-strategic-keystones.html"},
            {"label": "Ch. 83 · S6R3 Strategic Vital Exposure", "file": "83-s6-r3-strategic-vital-exposure.html"},
        ],
        "prompts": {
            "p1": "On the World plane (P1), what real economic exposure or selection barrier separates treated participants and solvency buffers from comparison baselines?",
            "p2": "On the Archive plane (P2), how do observational comparison arms or quarter-end Repo reclassifications flip the sign of reported estimates?",
            "p3": "On the Institution plane (P3), which Goodhart gaming mechanisms and limited-liability asymmetries reward window-dressing over real margin custody?",
            "collective": "Across auditors and counterparties, which T6* performative loop concealed systemic fragility behind a balanced ledger?",
        },
        "evidenceSpecs": [("Dehejia & Wahba (1999)", "dehejia+wahba:1999"), ("Valukas (2010)", "valukas:2010")],
    },
    {
        "room": "S7",
        "doorId": "d7",
        "anchor": "T7*",
        "title": "S7 · Law & Infrastructure",
        "caseId": "s7-compas-tmi",
        "caseTitle": "COMPAS Disparate Error Rates & Three Mile Island Coupled Recovery Collapse",
        "indicatorTrap": "Demanding simultaneous parity impossible under unequal base rates or relying on command-indicator lights instead of physical state while regulatory custody fails.",
        "defaultSites": ["T2", "T5", "T7"],
        "defaultFalsifiers": ["F3", "F5"],
        "scopeShelters": ["CARE/FPIC", "Brake 4"],
        "probeId": "leontief",
        "chapters": [
            {"label": "Ch. 49 · Moral Luck, Apt Agency & Institutions", "file": "49-moral-luck-apt-agency-institutions.html"},
            {"label": "Ch. 86 · S7R1 Legal Keystones", "file": "86-s7-r1-legal-keystones.html"},
            {"label": "Ch. 89 · S7R4 Legal Epistemic Exposure", "file": "89-s7-r4-legal-epistemic-exposure.html"},
            {"label": "Ch. 102 · The Hijacked Kairos and Exception", "file": "102-the-hijacked-kairos-and-exception.html"},
        ],
        "prompts": {
            "p1": "On the World plane (P1), what physical valve state, alarm flood, or unequal group error burden falls directly on affected communities?",
            "p2": "On the Archive plane (P2), why does calibration parity fail to resolve Chouldechova's error-rate incompatibility or unshared precursor histories?",
            "p3": "On the Institution plane (P3), which T7* closure rules, CARE/FPIC limits, and cross-perimeter audits prevent regulatory capture and harm export?",
            "collective": "Comparing legal, operator, and community accounts, where did T7* closure silence valid dissent before impact?",
        },
        "evidenceSpecs": [("Larson, Mattu, Kirchner & Angwin (2016)", "larson:2016"), ("Chouldechova (2017)", "chouldechova:2017"), ("Kemeny et al. (1979)", "kemeny:1979")],
    },
]


def build_atlas_json() -> dict:
    """Parse Table B.1 and Part V chapters to produce dual-graph JSON."""
    orders_map = parse_table_b1_orders(APP_B)
    populate_part_v_parents(orders_map, BOOK_SRC)
    orders, g1_edges, j73_edges = compute_g1_and_j73_edges(orders_map)

    return {
        "orders": orders,
        "g1Edges": g1_edges,
        "j73Edges": j73_edges,
        "doors": DOORS,
        "timeline": PART_VI_VII_PAIRS,
    }


LEAN_MODULE_META: dict[str, tuple[str, list[int]]] = {
    "StochologyInvariants.lean": ("Core", [8, 29, 41, 47, 50, 51, 56, 90, 91, 97, 102, 103]),
    "Basic.lean": ("All", [8, 29, 41, 50]),
    "Accept.lean": ("E/G", [29, 41, 50, 56, 91, 97]),
    "Diagnose.lean": ("V", [47, 50, 95, 102]),
    "Grammar.lean": ("Grammar", [41, 50, 97]),
    "StepTypes.lean": ("Grammar", [41, 50]),
    "Step.lean": ("Grammar", [41, 50, 61, 97]),
    "BasinGuard.lean": ("V/G", [41, 50, 91, 97]),
    "StepGrids.lean": ("Grammar", [50, 61]),
    "VectorsSchema.lean": ("Grammar", [50, 61]),
    "VectorsStep.lean": ("Grammar", [50, 61]),
    "VectorsAcceptDiag.lean": ("Grammar", [50, 61]),
    "Vectors.lean": ("Grammar", [50, 61]),
    "TopologyTable.lean": ("Architecture", [51, 56, 90]),
    "Topology.lean": ("Architecture", [9, 51, 56, 90, 101]),
    "ConeGraphData.lean": ("Architecture", [51, 56, 90]),
    "ConeGraph.lean": ("Architecture", [56, 90, 101]),
    "ConeFunctor.lean": ("Architecture", [56, 90, 101]),
    "CrdtTypes.lean": ("G", [49, 50, 81, 90]),
    "CrdtQueue.lean": ("G", [49, 50, 81]),
    "CrdtRehab.lean": ("G", [49, 85, 90]),
    "CrdtWitness.lean": ("G", [49, 50, 100, 103]),
    "RatAlgebra.lean": ("All", [9, 10]),
    "AlgebraFilter1.lean": ("E", [10, 12, 31, 35, 36, 44, 45]),
    "AlgebraFilter2.lean": ("V", [21, 37, 46, 47]),
    "AlgebraFilter3.lean": ("G", [40, 48, 49, 50]),
    "MathEpistemicTypes.lean": ("E", [31, 44]),
    "MathEpistemicDeff.lean": ("E", [31, 45, 72]),
    "MathEpistemicMoulton.lean": ("E", [45, 72]),
    "MathEpistemic.lean": ("E", [31, 32, 44, 45]),
    "MathParaconsistentRoot.lean": ("E/G", [15, 33]),
    "MathParaconsistentCore.lean": ("E/G", [15, 33, 62]),
    "MathParaconsistentLpa.lean": ("E/G", [33, 44]),
    "MathParaconsistentGov.lean": ("G", [40, 49, 85, 103]),
    "MathParaconsistentBridge.lean": ("E/G", [33, 44, 62, 98]),
    "MathVitalDefs.lean": ("V", [32, 46, 47, 95]),
    "MathVital.lean": ("V", [46, 47, 95, 102]),
    "MeasurementScale.lean": ("All", [32, 50, 98]),
    "L01Disclosure.lean": ("V", [56, 95, 100]),
    "PartsVI_VII.lean": ("Parts VI–VII", [91, 97, 98, 100, 102, 103, 104]),
}

_GREEK_TEX = {
    "α": r"\alpha", "β": r"\beta", "γ": r"\gamma", "δ": r"\delta", "ε": r"\varepsilon",
    "ζ": r"\zeta", "η": r"\eta", "θ": r"\theta", "ι": r"\iota", "κ": r"\kappa",
    "λ": r"\lambda", "μ": r"\mu", "ν": r"\nu", "ξ": r"\xi", "π": r"\pi",
    "ρ": r"\rho", "σ": r"\sigma", "τ": r"\tau", "υ": r"\upsilon", "φ": r"\varphi",
    "χ": r"\chi", "ψ": r"\psi", "ω": r"\omega", "Γ": r"\Gamma", "Δ": r"\Delta",
    "Θ": r"\Theta", "Λ": r"\Lambda", "Π": r"\Pi", "Σ": r"\Sigma", "Φ": r"\Phi",
    "Ψ": r"\Psi", "Ω": r"\Omega",
}
_SUB_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_SUP_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
_UNI_SUB = "₀₁₂₃₄₅₆₇₈₉"
_UNI_SUP = "⁰¹²³⁴⁵⁶⁷⁸⁹⁻"
_LEAN_TYPES = {
    "Nat": r"\mathbb{N}", "Int": r"\mathbb{Z}", "Rat": r"\mathbb{Q}",
    "Real": r"\mathbb{R}", "Bool": r"\mathbb{B}", "Prop": r"\mathrm{Prop}",
}
_LEAN_KEYWORDS = {
    "let", "in", "if", "then", "else", "fun", "with", "match",
    "some", "none", "true", "false", "decide", "have", "show", "from",
}
_LEAN_DECL_RE = re.compile(
    r"(?m)^(?:@\[[^\]]*\]\s*)*(?:protected\s+)?(?:theorem|lemma)\s+([A-Za-z0-9_']+)"
)


def _scan_lean_sig_at(lean_src: str, start_idx: int) -> str:
    """Scan a Lean declaration signature from `start_idx` to its top-level `:=` or `|`."""
    i = start_idx
    n = len(lean_src)
    depth = 0
    pending_let = 0
    saw_colon = False
    while i < n:
        ch = lean_src[i]
        if ch == "-" and i + 1 < n and lean_src[i + 1] == "-":
            nl = lean_src.find("\n", i + 2)
            i = n if nl == -1 else nl + 1
            continue
        if ch == "/" and i + 1 < n and lean_src[i + 1] == "-":
            end = lean_src.find("-/", i + 2)
            i = n if end == -1 else end + 2
            continue
        if ch in "({[":
            depth += 1
        elif ch in ")}]":
            if depth > 0:
                depth -= 1
        elif depth == 0:
            if lean_src[i : i + 4] == "let " and (i == 0 or not (lean_src[i - 1].isalnum() or lean_src[i - 1] == "_")):
                pending_let += 1
                i += 4
                continue
            if ch == ":" and i + 1 < n and lean_src[i + 1] == "=":
                if pending_let > 0:
                    pending_let -= 1
                    i += 2
                    continue
                return re.sub(r"\s+", " ", lean_src[start_idx:i]).strip()
            if ch == ":":
                next_c = lean_src[i + 1] if i + 1 < n else ""
                prev_c = lean_src[i - 1] if i > 0 else ""
                if next_c not in ("=", ":") and prev_c != ":":
                    saw_colon = True
            elif saw_colon and ch == "|":
                next_c = lean_src[i + 1] if i + 1 < n else ""
                prev_c = lean_src[i - 1] if i > 0 else ""
                if next_c != "|" and prev_c != "|":
                    return re.sub(r"\s+", " ", lean_src[start_idx:i]).strip()
        i += 1
    return ""


def _extract_lean_sig(lean_src: str, thm_name: str) -> str:
    """Extract the full type signature of a Lean 4 theorem up to top-level `:=`."""
    m = re.search(rf"\b(?:theorem|lemma)\s+{re.escape(thm_name)}\b", lean_src)
    return _scan_lean_sig_at(lean_src, m.end()) if m else ""


def _lean_ident_to_tex(tok: str) -> str:
    """Format one Lean identifier/variable chunk as safe MathJax LaTeX."""
    if tok in _LEAN_TYPES:
        return _LEAN_TYPES[tok]
    if tok in _LEAN_KEYWORDS:
        return rf"\mathbf{{{tok}}}"
    prime = ""
    while tok.endswith("'"):
        prime += "'"
        tok = tok[:-1]
    if not tok:
        return prime
    if len(tok) == 1 and tok in _GREEK_TEX:
        return _GREEK_TEX[tok] + prime
    if tok[0] in _GREEK_TEX and tok[1:].isascii() and tok[1:].isdigit():
        return f"{_GREEK_TEX[tok[0]]}_{{{tok[1:]}}}{prime}"
    if len(tok) == 1 and tok.isalpha():
        return tok + prime
    if len(tok) >= 2 and tok[0].isalpha() and tok[1:].isascii() and tok[1:].isdigit():
        return f"{tok[0]}_{{{tok[1:]}}}{prime}"
    if tok.startswith("."):
        rest = tok[1:].replace("_", r"\_")
        return tok if (rest.isascii() and rest.isdigit()) else rf"\mathrm{{.{rest}}}{prime}"
    safe = tok.replace("_", r"\_")
    for g_ch, g_cmd in _GREEK_TEX.items():
        if g_ch in safe:
            safe = safe.replace(g_ch, g_cmd + " ")
    return rf"\mathrm{{{safe.strip()}}}{prime}"


def _lean_expr_to_tex(expr: str) -> str:
    """Convert a Lean 4 proposition or binder expression into valid MathJax LaTeX."""
    out: list[str] = []
    i = 0
    n = len(expr)
    multi_ops = [
        ("<->", r"\leftrightarrow "), ("->", r"\to "), ("=>", r"\mapsto "),
        ("<=", r"\le "), (">=", r"\ge "), ("!=", r"\neq "), ("&&", r"\land "),
        ("||", r"\lor "), ("++", r"\mathbin{+\!\!+}"), ("::", r"\mathbin{::}"),
        (":=", r"\mathrel{:=}"), ("⁻¹", "^{-1}"),
    ]
    uni_ops = {
        "∀": r"\forall ", "∃": r"\exists ", "∈": r"\in ", "∉": r"\notin ",
        "⊆": r"\subseteq ", "∧": r"\land ", "∨": r"\lor ", "¬": r"\neg ",
        "↔": r"\leftrightarrow ", "→": r"\to ", "⇒": r"\Rightarrow ",
        "≤": r"\le ", "≥": r"\ge ", "≠": r"\neq ", "×": r"\times ",
        "·": r"\cdot ", "⟨": r"\langle ", "⟩": r"\rangle ",
    }
    while i < n:
        ch = expr[i]
        if ch.isspace():
            # Preserve visible spacing between juxtaposed Lean function/argument tokens
            j_ws = i + 1
            while j_ws < n and expr[j_ws].isspace():
                j_ws += 1
            prev_c = expr[i - 1] if i > 0 else ""
            next_c = expr[j_ws] if j_ws < n else ""
            if (prev_c.isalnum() or prev_c in ")'\"₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹") and (next_c.isalnum() or next_c in "(_\""):
                out.append(r"\;")
            elif out and not out[-1].endswith(" "):
                out.append(" ")
            i = j_ws
            continue
        matched_multi = False
        for sym, repl in multi_ops:
            if expr.startswith(sym, i):
                out.append(repl)
                i += len(sym)
                matched_multi = True
                break
        if matched_multi:
            continue
        if ch in uni_ops:
            out.append(uni_ops[ch])
            i += 1
            continue
        if ch in "₀₁₂₃₄₅₆₇₈₉":
            j = i
            while j < n and expr[j] in "₀₁₂₃₄₅₆₇₈₉":
                j += 1
            out.append(f"_{{{expr[i:j].translate(_SUB_DIGITS)}}}")
            i = j
            continue
        if ch in "⁰¹²³⁴⁵⁶⁷⁸⁹":
            j = i
            while j < n and expr[j] in "⁰¹²³⁴⁵⁶⁷⁸⁹":
                j += 1
            out.append(f"^{{{expr[i:j].translate(_SUP_DIGITS)}}}")
            i = j
            continue
        if ch == "{":
            out.append(r"\{\,")
            i += 1
            continue
        if ch == "}":
            out.append(r"\,\}")
            i += 1
            continue
        if ch in "%#$&_":
            out.append("\\" + ch)
            i += 1
            continue
        if ch == "\\":
            out.append(r"\backslash ")
            i += 1
            continue
        if ch == "~":
            out.append(r"\sim ")
            i += 1
            continue
        if ch == "^":
            # Guard parenthesized exponents or identifiers following ^
            j = i + 1
            while j < n and expr[j].isspace():
                j += 1
            if j < n and expr[j].isascii() and expr[j].isdigit():
                k = j
                while k < n and expr[k].isascii() and expr[k].isdigit():
                    k += 1
                out.append(f"^{{{expr[j:k]}}}")
                i = k
                continue
            out.append(r"\hat{}")
            i += 1
            continue
        if ch == '"':
            j = i + 1
            while j < n and expr[j] != '"':
                if expr[j] == "\\" and j + 1 < n:
                    j += 2
                else:
                    j += 1
            lit = expr[i : min(n, j + 1)].replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")
            out.append(rf"\text{{{lit}}}")
            i = j + 1
            continue
        if ch == "." and i + 1 < n and expr[i + 1] not in _UNI_SUB and expr[i + 1] not in _UNI_SUP and (expr[i + 1].isalpha() or expr[i + 1].isdigit()):
            j = i + 1
            while j < n and expr[j] not in _UNI_SUB and expr[j] not in _UNI_SUP and (expr[j].isalnum() or expr[j] in "_'"):
                j += 1
            out.append(_lean_ident_to_tex(expr[i:j]))
            i = j
            continue
        if (ch.isalpha() or ch in _GREEK_TEX) and ch not in _UNI_SUB and ch not in _UNI_SUP:
            j = i + 1
            while j < n and expr[j] not in _UNI_SUB and expr[j] not in _UNI_SUP and (expr[j].isalnum() or expr[j] in "_'" or expr[j] in _GREEK_TEX):
                j += 1
            out.append(_lean_ident_to_tex(expr[i:j]))
            i = j
            continue
        if ch == ";":
            out.append(r";\;")
            i += 1
            continue
        out.append(ch)
        i += 1
    return re.sub(r"\s+", " ", "".join(out)).strip()


def _split_lean_binders(sig: str) -> tuple[str, str]:
    """Split Lean theorem signature at the first top-level lone `:`."""
    depth = 0
    i = 0
    n = len(sig)
    while i < n:
        ch = sig[i]
        if ch in "({[":
            depth += 1
        elif ch in ")}]":
            if depth > 0:
                depth -= 1
        elif depth == 0 and ch == ":":
            next_ch = sig[i + 1] if i + 1 < n else ""
            prev_ch = sig[i - 1] if i > 0 else ""
            if next_ch not in ("=", ":") and prev_ch != ":":
                return sig[:i].strip(), sig[i + 1 :].strip()
            if next_ch == ":":
                i += 2
                continue
        i += 1
    return "", sig.lstrip(":").strip()


def _format_lean_binders_tex(binders_raw: str) -> list[str]:
    """Extract readable context hypotheses and typed parameters from Lean binders."""
    parts: list[str] = []
    i = 0
    n = len(binders_raw)
    while i < n:
        if binders_raw[i] in "({[":
            open_ch = binders_raw[i]
            close_ch = { "(": ")", "{": "}", "[": "]" }[open_ch]
            depth = 1
            j = i + 1
            while j < n and depth > 0:
                if binders_raw[j] == open_ch:
                    depth += 1
                elif binders_raw[j] == close_ch:
                    depth -= 1
                j += 1
            inner = binders_raw[i + 1 : j - 1].strip()
            if inner:
                # Split on first depth-0 lone `:` inside this binder group
                lhs, rhs = _split_lean_binders(inner)
                if lhs:
                    if re.search(r"[<≤>≥=≠∧∨→↔∈∉]", rhs):
                        parts.append(_lean_expr_to_tex(rhs))
                    else:
                        vars_list = ", ".join(_lean_expr_to_tex(v) for v in lhs.split() if v != "_")
                        rhs_tex = _lean_expr_to_tex(rhs)
                        if vars_list:
                            rel = r"\in" if rhs in _LEAN_TYPES else ":"
                            parts.append(f"{vars_list} {rel} {rhs_tex}")
                        else:
                            parts.append(rhs_tex)
                else:
                    parts.append(_lean_expr_to_tex(inner))
            i = j
        else:
            i += 1
    return parts


def _lean_sig_to_tex(sig: str) -> str:
    """Convert a full Lean 4 theorem signature into a MathJax display formula."""
    if not sig:
        return ""
    binders_raw, prop_raw = _split_lean_binders(sig)
    prop_tex = _lean_expr_to_tex(prop_raw)
    if not binders_raw:
        return prop_tex
    ctx_parts = _format_lean_binders_tex(binders_raw)
    if not ctx_parts:
        return prop_tex
    return ",\\; ".join(ctx_parts) + r" \;\vdash\; " + prop_tex


def _parse_lean_doc_and_chapters(lines: list[str], decl_line_idx: int) -> tuple[str, str, list[int]]:
    """Collect nearest section heading, immediate `/-- ... -/` docstring, and cited chapters."""
    section = ""
    doc = ""
    # Scan upward past attributes/blank lines for doc comment
    j = decl_line_idx - 1
    while j >= 0 and (lines[j].strip() == "" or lines[j].strip().startswith("@[")):
        j -= 1
    if j >= 0 and "-/" in lines[j] and "/-- " in lines[j]:
        raw = lines[j].strip()
        m_doc = re.search(r"/--\s*(.*?)\s*-/", raw)
        if m_doc:
            doc = re.sub(r"\s+", " ", m_doc.group(1)).strip()
    elif j >= 0 and lines[j].strip().endswith("-/"):
        k = j
        while k >= 0 and "/--" not in lines[k] and "/-!" not in lines[k] and "/*" not in lines[k]:
            k -= 1
        if k >= 0 and lines[k].lstrip().startswith("/--"):
            block = " ".join(lines[k : j + 1])
            block = re.sub(r"^.*?/--|-/.*$", "", block).strip()
            doc = re.sub(r"\s+", " ", block).strip()

    for s_idx in range(decl_line_idx - 1, -1, -1):
        line_s = lines[s_idx].strip()
        if line_s.startswith("/-!"):
            block_lines = [line_s]
            k = s_idx
            while "-/" not in lines[k] and k + 1 < decl_line_idx:
                k += 1
                block_lines.append(lines[k].strip())
            sec_raw = re.sub(r"^/-!\s*#*|\s*-/$", "", " ".join(block_lines))
            section = re.sub(r"\s+", " ", sec_raw).strip()
            break

    ch_nums: list[int] = []
    for txt in (doc, section):
        for cm in re.finditer(r"(?:Ch(?:apter)?|Cap)\.?\s*(\d{1,3})\b", txt):
            cn = int(cm.group(1))
            if cn not in ch_nums and 0 <= cn <= 104:
                ch_nums.append(cn)
    return section, doc, ch_nums


def build_lean_proofs_json() -> dict:
    """Dynamically extract all public theorems/lemmas and MathJax formulas from `formal/lean/`."""
    lean_root = ROOT / "formal" / "lean"
    curated_by_thm = {item["thm"]: item for item in LEAN_CHAPTER_MAP}
    lean_files = [lean_root / "StochologyInvariants.lean"] + sorted((lean_root / "Stochology").glob("*.lean"))

    theorems: list[dict] = []
    modules_summary: list[dict] = []
    facade_count = 0

    for lf in lean_files:
        if lf.name == "CheckAxioms.lean" or not lf.is_file():
            continue
        src = lf.read_text(encoding="utf-8")
        lines = src.splitlines()
        rel_mod = lf.relative_to(ROOT).as_posix()
        mod_short = lf.stem
        default_plane, default_chs = LEAN_MODULE_META.get(lf.name, ("All", [41, 50]))
        is_facade = lf.name == "StochologyInvariants.lean"
        mod_count = 0

        for m in _LEAN_DECL_RE.finditer(src):
            thm = m.group(1)
            sig = _scan_lean_sig_at(src, m.end())
            if not sig:
                continue
            line_no = src.count("\n", 0, m.start()) + 1
            section, doc, cited_chs = _parse_lean_doc_and_chapters(lines, line_no - 1)
            curated = curated_by_thm.get(thm) if is_facade else None
            plane = curated["plane"] if curated else default_plane
            note = (curated["note"] if curated else doc) or section
            chapters = list(curated["chapters"]) if curated else (cited_chs or list(default_chs))
            theorems.append({
                "thm": thm,
                "mod": mod_short,
                "module": rel_mod,
                "line": line_no,
                "plane": plane,
                "chapters": chapters,
                "section": section,
                "note": note,
                "sig": sig,
                "tex": _lean_sig_to_tex(sig),
                "featured": is_facade,
            })
            mod_count += 1
            if is_facade:
                facade_count += 1

        if mod_count > 0:
            modules_summary.append({
                "mod": mod_short,
                "module": rel_mod,
                "plane": default_plane,
                "count": mod_count,
            })

    return {
        "stats": {
            "modules": len(modules_summary),
            "theorems": len(theorems),
            "facadeTheorems": facade_count,
        },
        "modules": modules_summary,
        "theorems": theorems,
    }


def _split_md_table_row(line: str) -> list[str]:
    """Split a Markdown table row on unescaped `|` outside backticks and `$` math spans."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith(r"\|"):
        s = s[:-1]
    cells: list[str] = []
    cur: list[str] = []
    in_code = False
    in_math = False
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "\\" and i + 1 < n:
            cur.append(ch)
            cur.append(s[i + 1])
            i += 2
            continue
        if ch == "`":
            in_code = not in_code
            cur.append(ch)
            i += 1
            continue
        if ch == "$" and not in_code:
            if i + 1 < n and s[i + 1] == "$":
                cur.append("$$")
                i += 2
            else:
                cur.append("$")
                i += 1
            in_math = not in_math
            continue
        if ch == "|" and not in_code and not in_math:
            cells.append("".join(cur).strip())
            cur = []
            i += 1
            continue
        cur.append(ch)
        i += 1
    cells.append("".join(cur).strip())
    return cells


def _parse_appendix_d_and_g(app_d_text: str, app_g_text: str) -> tuple[list[dict], list[dict], list[dict]]:
    """Parse Appendix D Claim Ledger and Appendix G glossary + symbols in any language."""
    ledger_rows: list[dict] = []
    seen_d_sep = False
    for line in app_d_text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        if TABLE_SEP_RE.match(s):
            seen_d_sep = True
            continue
        if not seen_d_sep:
            continue
        cells = _split_md_table_row(s)
        if len(cells) < 3:
            continue
        ledger_rows.append({
            "claim": _clean_md_inline(cells[0]),
            "source": _clean_md_inline(cells[1]),
            "report": _clean_md_inline(cells[2]),
        })

    glossary: list[dict] = []
    symbols: list[dict] = []
    in_g2 = False
    seen_g2_sep = False
    for line in app_g_text.splitlines():
        s = line.strip()
        if re.match(r"^##\s+G\.2\b", s):
            in_g2 = True
            continue
        if not in_g2:
            tm = TERM_RE.match(s)
            if tm:
                term_clean = _clean_md_inline(tm.group(1)).rstrip(".。:： ")
                if term_clean:
                    glossary.append({"term": term_clean, "def": _clean_md_inline(tm.group(2))})
        else:
            if not s.startswith("|"):
                continue
            if TABLE_SEP_RE.match(s):
                seen_g2_sep = True
                continue
            if not seen_g2_sep:
                continue
            cells = _split_md_table_row(s)
            if len(cells) >= 3:
                sym = re.sub(r"\\_", "_", cells[0]).strip()
                plain = _clean_md_inline(sym.replace("$", ""))
                collision = any(tok in COLLISION_SYMBOLS for tok in re.findall(r"[A-Za-zα-ωΑ-Ω]+", plain))
                symbols.append({
                    "sym": sym,
                    "plain": plain,
                    "name": _clean_md_inline(cells[1]),
                    "role": _clean_md_inline(cells[2]),
                    "collision": collision,
                })

    return ledger_rows, glossary, symbols


def build_provenance_i18n_overlays(en_prov: dict) -> dict[str, dict]:
    """Build localized Appendix D/G overlays for each archived translation edition."""
    ed_dir = ROOT / "translations" / "editions"
    if not ed_dir.is_dir():
        return {}
    en_ledger = en_prov.get("ledger", [])
    en_keys = [extract_claim_source_key(row.get("source", "")) for row in en_ledger]
    overlays: dict[str, dict] = {}
    for arc in sorted(ed_dir.glob("*.tar.xz")):
        lang = arc.name[:-7]
        if lang == "en":
            continue
        try:
            with tarfile.open(arc) as tf:
                f_d = tf.extractfile("appendix-d-claim-ledger.md")
                f_g = tf.extractfile("appendix-g-glossary.md")
                if f_d is None or f_g is None:
                    continue
                d_txt = f_d.read().decode("utf-8")
                g_txt = f_g.read().decode("utf-8")
        except (OSError, tarfile.TarError, UnicodeDecodeError):
            continue
        tr_ledger, tr_glossary, tr_symbols = _parse_appendix_d_and_g(d_txt, g_txt)
        same_len = len(tr_ledger) == len(en_keys)
        for idx, row in enumerate(tr_ledger):
            k = (en_keys[idx] if same_len else None) or extract_claim_source_key(row["source"])
            if k:
                row["k"] = k
        overlays[lang] = {
            "ledger": tr_ledger,
            "glossary": tr_glossary,
            "symbols": tr_symbols,
        }
    return overlays


def build_provenance_json() -> dict:
    """Compile Appendix C, D, G, CITATION.cff, and Lean theorem metadata."""
    sources: dict[str, dict] = {}
    for line in APP_C.read_text(encoding="utf-8").splitlines():
        if not line.lstrip().startswith("- **"):
            continue
        m = CITE_YEAR_RE.match(line.lstrip()[2:].strip())
        if not m:
            continue
        author_raw, year_raw, rest = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        doi_m = DOI_RE.search(rest)
        doi = (doi_m.group(1) or doi_m.group(2)) if doi_m else ""
        entry = {
            "author": author_raw,
            "year": year_raw,
            "entry": _clean_md_inline(f"{author_raw} ({year_raw}). {DOI_RE.sub('', rest).strip()}"),
            "doi": doi,
            "ledger": [],
        }
        for k in _extract_cite_keys(author_raw, year_raw):
            sources.setdefault(k, entry)

    ledger_rows, glossary, symbols = _parse_appendix_d_and_g(
        APP_D.read_text(encoding="utf-8"),
        APP_G.read_text(encoding="utf-8"),
    )
    for row in ledger_rows:
        key = extract_claim_source_key(row["source"])
        if key and key in sources:
            sources[key]["ledger"].append({"claim": row["claim"], "report": row["report"]})

    cff = {}
    cff_path = ROOT / "CITATION.cff"
    if cff_path.is_file():
        for raw in cff_path.read_text(encoding="utf-8").splitlines():
            for field in ("title", "url", "license", "repository"):
                if raw.startswith(f"{field}:"):
                    cff[field] = raw.split(":", 1)[1].strip().strip('"')

    lean_catalog = build_lean_proofs_json()
    lean_list = [row for row in lean_catalog["theorems"] if row.get("featured")]

    return {
        "cff": cff,
        "sources": sources,
        "ledger": ledger_rows,
        "glossary": glossary,
        "symbols": symbols,
        "lean": lean_list,
        "leanStats": lean_catalog["stats"],
    }


def _resolve_room_evidence(prov_data: dict, evidence_specs: list[tuple[str, str]]) -> list[dict]:
    """Resolve room evidence items verbatim from Appendix D ledger and Appendix C sources."""
    ledger = prov_data.get("ledger", [])
    sources = prov_data.get("sources", {})
    items = []
    for ledger_match, source_key in evidence_specs:
        rows = [row for row in ledger if ledger_match in row.get("source", "")]
        if len(rows) != 1:
            raise RuntimeError(
                f"Expected unique Appendix D ledger match for {ledger_match!r}, got {len(rows)}"
            )
        src = sources.get(source_key)
        if src is None:
            raise RuntimeError(f"Missing Appendix C sourceKey {source_key!r} in provenance data")
        row = rows[0]
        items.append({
            "sourceKey": source_key,
            "source": row["source"],
            "claim": row["claim"],
            "report": row["report"],
            "entry": src["entry"],
            "doi": src["doi"],
        })
    return items


def _copy_room_value(val: object) -> object:
    if isinstance(val, list):
        return [dict(item) if isinstance(item, dict) else item for item in val]
    if isinstance(val, dict):
        return dict(val)
    return val


def build_companion_json(prov_data: dict) -> dict:
    """Build situated working rooms JSON for the offline Interactive Companion."""
    rooms = []
    for room in COMPANION_ROOMS:
        for ch in room["chapters"]:
            md_path = BOOK_SRC / Path(ch["file"]).with_suffix(".md").name
            if not md_path.is_file():
                raise RuntimeError(f"Missing chapter markdown for {room['room']}: {md_path}")
        entry = {k: _copy_room_value(v) for k, v in room.items() if k != "evidenceSpecs"}
        entry["evidence"] = _resolve_room_evidence(prov_data, room["evidenceSpecs"])
        rooms.append(entry)
    return {
        "version": 1,
        "brakeNote": "Reflexive Brake 4 & Dialogical Praxis: situated working rooms, never a mandatory syllabus, compliance rubric, or mechanical answer key. D_diag = (M_Leontief, Theta_basin) acts strictly ex post.",
        "falsifiers": [dict(f) for f in FALSIFIERS_CATALOG],
        "refusals": [dict(r) for r in REFUSALS_CATALOG],
        "brakes": [dict(b) for b in BRAKES_CATALOG],
        "rooms": rooms,
    }


def _copy_if_dir(src: Path, dst: Path, ignore=None) -> None:
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True, ignore=ignore)


def _compact_css(text: str) -> str:
    """Compact CSS by stripping comments and safe whitespace outside strings, url(), and calc()."""
    out: list[str] = []
    i = 0
    n = len(text)
    in_quote = ""
    calc_depth = 0
    in_unquoted_url = False

    while i < n:
        ch = text[i]
        if in_quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == in_quote:
                in_quote = ""
            i += 1
            continue

        if in_unquoted_url:
            out.append(ch)
            if ch == ")":
                in_unquoted_url = False
            i += 1
            continue

        if ch in ("'", '"'):
            in_quote = ch
            out.append(ch)
            i += 1
            continue

        if ch == "/" and text[i : i + 2] == "/*":
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
            if (
                out
                and not out[-1].isspace()
                and i < n
                and not text[i].isspace()
                and out[-1] not in "{};,("
                and text[i] not in "{};,)"
            ):
                out.append(" ")
            continue

        if ch in "uU" and text[i : i + 4].lower() == "url(" and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] in "-_")):
            j = i + 4
            while j < n and text[j].isspace():
                j += 1
            out.append(text[i : i + 4])
            i += 4
            if j < n and text[j] not in ("'", '"'):
                in_unquoted_url = True
            continue

        if calc_depth > 0:
            if ch == "(":
                calc_depth += 1
            elif ch == ")":
                calc_depth -= 1
            if ch.isspace():
                if out and not out[-1].isspace() and out[-1] != "(":
                    out.append(" ")
            else:
                if ch == ")" and out and out[-1] == " ":
                    out.pop()
                out.append(ch)
            i += 1
            continue

        if ch in "cC" and text[i : i + 5].lower() == "calc(" and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] in "-_")):
            out.append(text[i : i + 5])
            calc_depth = 1
            i += 5
            continue

        if ch.isspace():
            if out and not out[-1].isspace() and out[-1] not in "{};,":
                out.append(" ")
            i += 1
            continue

        if ch in "{};,":
            while out and out[-1] == " ":
                out.pop()
            out.append(ch)
            i += 1
            continue

        out.append(ch)
        i += 1

    return "".join(out).strip()


def _compact_theme_css(theme_out: Path) -> None:
    if not theme_out.is_dir():
        return
    for css_path in sorted(theme_out.iterdir()):
        if css_path.is_file() and (css_path.name == "book.css" or (css_path.name.startswith("book-") and css_path.suffix == ".css")):
            compacted = _compact_css(css_path.read_text(encoding="utf-8"))
            css_path.write_text(compacted, encoding="utf-8")


def _optimize_plates(out: Path) -> None:
    plates_dir = out / "plates"
    if not plates_dir.is_dir():
        return
    try:
        from PIL import Image
    except ImportError:
        return

    jpgs = sorted(plates_dir.glob("*.jpg"))
    if not jpgs:
        return

    def _encode_plate(jpg: Path) -> tuple[str, int, int]:
        with Image.open(jpg) as img:
            orig_w, orig_h = img.size
            img.save(plates_dir / f"{jpg.stem}.webp", format="WEBP", quality=82, method=6)
            if orig_w > 480:
                resized_h = max(1, round(orig_h * 480 / orig_w))
                resized = img.resize((480, resized_h), Image.Resampling.LANCZOS)
                resized.save(plates_dir / f"{jpg.stem}-480.webp", format="WEBP", quality=82, method=6)
            return jpg.stem, orig_w, orig_h

    dims: dict[str, tuple[int, int]] = {}
    max_workers = min(len(jpgs), os.cpu_count() or 4)
    if max_workers > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            for stem, orig_w, orig_h in pool.map(_encode_plate, jpgs):
                dims[stem] = (orig_w, orig_h)
    else:
        stem, orig_w, orig_h = _encode_plate(jpgs[0])
        dims[stem] = (orig_w, orig_h)

    if not dims:
        return

    def _rewrite_plate_tag(match: re.Match[str], html_dir: Path) -> str:
        raw = match.group(0)
        if raw.lstrip()[:8].lower() == "<picture":
            return raw
        prefix, stem = match.group(1), match.group(2)
        if stem not in dims:
            return raw
        if not (html_dir / f"{prefix}plates" / f"{stem}.webp").is_file():
            return raw
        orig_w, orig_h = dims[stem]
        img_tag = raw
        extra_attrs: list[str] = []
        if not re.search(r"\bwidth\s*=", img_tag, re.IGNORECASE):
            extra_attrs.append(f'width="{orig_w}"')
        if not re.search(r"\bheight\s*=", img_tag, re.IGNORECASE):
            extra_attrs.append(f'height="{orig_h}"')
        if extra_attrs:
            attr_str = " " + " ".join(extra_attrs)
            if img_tag.endswith("/>"):
                img_tag = img_tag[:-2] + attr_str + "/>"
            else:
                img_tag = img_tag[:-1] + attr_str + ">"
        srcset_parts = []
        if orig_w > 480:
            srcset_parts.append(f"{prefix}plates/{stem}-480.webp 480w")
        srcset_parts.append(f"{prefix}plates/{stem}.webp {orig_w}w")
        srcset = ", ".join(srcset_parts)
        return (
            f'<picture><source type="image/webp" srcset="{srcset}" '
            f'sizes="(max-width: 720px) 300px, 342px">{img_tag}</picture>'
        )

    for html_path in sorted(out.rglob("*.html")):
        if html_path.name == "_print_edition.html":
            continue
        src_text = html_path.read_text(encoding="utf-8")
        if "plates/" not in src_text:
            continue
        html_dir = html_path.parent
        rewritten = PLATE_IMG_OR_PICTURE_RE.sub(
            lambda m, d=html_dir: _rewrite_plate_tag(m, d),
            src_text,
        )
        if rewritten != src_text:
            html_path.write_text(rewritten, encoding="utf-8")


def _write_compact_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def hydrate_book(out_dir: Path, *, build_wasm: bool = False, optimize_plates: bool = True) -> dict[str, int]:
    """Hydrate a rendered mdBook directory with shell assets, modules, JSON indexes, and WASM."""
    out = out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    # 1. Stable shell assets + vendored MathJax + PWA shell at root
    if (ROOT / "mathjax.js").is_file():
        shutil.copy2(ROOT / "mathjax.js", out / "mathjax.js")
    if (THEME_DIR / "tokens.css").is_file() or (THEME_DIR / "book.css").is_file():
        (out / "theme").mkdir(parents=True, exist_ok=True)
    if (THEME_DIR / "tokens.css").is_file():
        shutil.copy2(THEME_DIR / "tokens.css", out / "theme" / "tokens.css")
    if (THEME_DIR / "book.css").is_file():
        shutil.copy2(THEME_DIR / "book.css", out / "theme" / "book.css")
    if (THEME_DIR / "favicon.svg").is_file():
        shutil.copy2(THEME_DIR / "favicon.svg", out / "favicon.svg")
    _copy_if_dir(THEME_DIR / "mathjax", out / "mathjax")
    _copy_if_dir(THEME_DIR / "pwa", out, ignore=shutil.ignore_patterns("EGM.md"))
    stale_egm = out / "EGM.md"
    if stale_egm.is_symlink() or stale_egm.is_file():
        stale_egm.unlink()

    # 2. Lazy-loaded interactive JS modules
    modules_out = out / "assets" / "modules"
    modules_out.mkdir(parents=True, exist_ok=True)
    if MODULES_DIR.is_dir():
        for js in sorted(MODULES_DIR.glob("*.js")):
            shutil.copy2(js, modules_out / js.name)

    # 3. Deterministic JSON indexes
    data_out = out / "assets" / "data"
    data_out.mkdir(parents=True, exist_ok=True)
    _write_compact_json(data_out / "atlas.json", build_atlas_json())
    prov_data = build_provenance_json()
    _write_compact_json(data_out / "provenance.json", prov_data)
    for ov_lang, ov_payload in build_provenance_i18n_overlays(prov_data).items():
        _write_compact_json(data_out / f"provenance.{ov_lang}.json", ov_payload)
    _write_compact_json(data_out / "lean-proofs.json", build_lean_proofs_json())
    _write_compact_json(data_out / "companion.json", build_companion_json(prov_data))

    # 4. Normative WASM binary (shipped-shape stripped symbols, <= 16 KiB)
    if build_wasm or not WASM_TARGET.is_file() or WASM_TARGET.stat().st_size > WASM_BUDGET:
        env = os.environ.copy()
        env["CARGO_PROFILE_RELEASE_STRIP"] = "symbols"
        subprocess.run(
            ["cargo", "build", "--release", "--offline", "--locked", "-p", "stoch-abi", "--target", "wasm32-unknown-unknown"],
            cwd=ROOT,
            env=env,
            check=True,
        )
    if not WASM_TARGET.is_file():
        raise FileNotFoundError(f"Missing WASM binary: {WASM_TARGET}")
    wasm_size = WASM_TARGET.stat().st_size
    if wasm_size > WASM_BUDGET:
        raise RuntimeError(f"stoch_abi.wasm size {wasm_size} exceeds {WASM_BUDGET} bytes")
    shutil.copy2(WASM_TARGET, out / "assets" / "stoch_abi.wasm")

    # 4b. Safe CSS compaction + responsive WebP plates (before offline-manifest scan)
    _compact_theme_css(out / "theme")
    if optimize_plates:
        _optimize_plates(out)

    # 5. Offline PWA asset manifest so "Save book offline" caches MathJax, plates, figures, fonts, modules, WASM
    assets: list[str] = []
    for sub in ("figures", "plates", "fonts", "assets/modules", "assets/data", "icons"):
        p = out / sub
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file():
                    assets.append(f.relative_to(out).as_posix())
    if (out / "spectrum.js").is_file():
        assets.append("spectrum.js")
    if (out / "assets" / "stoch_abi.wasm").is_file():
        assets.append("assets/stoch_abi.wasm")
    mj_main = out / "mathjax" / "tex-chtml.js"
    if mj_main.is_file():
        assets.append("mathjax/tex-chtml.js")
    mj_ext_dir = out / "mathjax" / "input" / "tex" / "extensions"
    for ext_name in ("unicode.js", "boldsymbol.js"):
        if (mj_ext_dir / ext_name).is_file():
            assets.append(f"mathjax/input/tex/extensions/{ext_name}")
    mj_fonts = out / "mathjax" / "output" / "chtml" / "fonts" / "woff-v2"
    if mj_fonts.is_dir():
        for wf in sorted(mj_fonts.glob("*.woff*")):
            assets.append(wf.relative_to(out).as_posix())
    _write_compact_json(out / "assets" / "offline-manifest.json", {"assets": assets})
    return {"wasm_size": wasm_size, "offline_assets": len(assets)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out_dir", nargs="?", default="book", help="Built HTML directory (default: book)")
    parser.add_argument("--build-wasm", action="store_true", help="Compile stoch-abi to wasm32 before copying")
    parser.add_argument(
        "--no-optimize-plates",
        action="store_true",
        help="Skip converting plates/*.jpg to WebP and rewriting <picture> tags",
    )
    args = parser.parse_args(argv)

    out = (ROOT / args.out_dir).resolve()
    stats = hydrate_book(
        out,
        build_wasm=args.build_wasm,
        optimize_plates=not args.no_optimize_plates,
    )
    print(
        f"build_web_assets: ok ({out.name}, wasm={stats['wasm_size']}B, "
        f"offline_assets={stats['offline_assets']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
