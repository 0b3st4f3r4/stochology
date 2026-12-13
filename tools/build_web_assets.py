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
TERM_RE = re.compile(r"^- \*\*([^*.]+?)(?:\.)?\*\*\s*(.+)$")

COLLISION_SYMBOLS = {"R", "S", "ρ", "rho", "τ", "tau", "V", "K", "k", "α", "alpha", "ε", "eps"}

PART_VI_VII_PAIRS = [
    {"site": "T1", "window": "t < t_disp", "title": "Framing (P3->P2)", "laminar": 86, "superposed": 93, "laminarFile": "86-posture-before-bowstring-draws.html", "superFile": "93-fracturing-the-frame-before-the-seal.html", "note": "Ex-ante frame vs. premise rigging & unsealed reopening"},
    {"site": "T2", "window": "t0-", "title": "Severity (P2->P1)", "laminar": 87, "superposed": 94, "laminarFile": "87-aiming-against-counterfactual-winds.html", "superFile": "94-yesterdays-crosswind-in-the-string.html", "note": "Counterfactual error severity vs. crosswind drift"},
    {"site": "T3", "window": "t0", "title": "Archive (P1->P2)", "laminar": 88, "superposed": 95, "laminarFile": "88-what-the-wind-leaves-on-stone.html", "superFile": "95-collision-at-ten-bits-per-second.html", "note": "Stone-mark witness vs. 10 bits/s audit saturation"},
    {"site": "T4", "window": "(t0, t1)", "title": "Formalization (P2->P3)", "laminar": 89, "superposed": 96, "laminarFile": "89-curvature-of-the-flight-path.html", "superFile": "96-arrows-that-bend-the-strata.html", "note": "Scalar convexity gap vs. cross-strata distortion"},
    {"site": "T5", "window": "t0+", "title": "Temporal (P1->P3)", "laminar": 90, "superposed": 97, "laminarFile": "90-crosswind-clock-and-vessel.html", "superFile": "97-the-hijacked-kairos-and-exception.html", "note": "TTS vs. TTR recovery clock vs. hijacked kairos"},
    {"site": "T6", "window": "t1", "title": "Performative (P3->P1)", "laminar": 91, "superposed": 98, "laminarFile": "91-when-the-target-reads-the-archer.html", "superFile": "98-when-the-target-draws-its-bow.html", "note": "Goodhart gaming vs. mutual strategic targeting"},
    {"site": "T7", "window": "t > t1", "title": "Closure (Integral)", "laminar": 92, "superposed": 99, "laminarFile": "92-sealed-bow-and-uncommuted-verdict.html", "superFile": "99-unsealing-the-vault-after-impact.html", "note": "Non-commuted closure vs. unsealing the escrow vault"},
]

DOORS = [
    {"id": "d1", "title": "Room 1 · S1 Physical Substrates", "orders": ["S1R1", "S1R2", "S1R3", "S1R4", "S1R5"], "spiral": ["00-preface.html", "29-aim-and-the-three-planes.html", "47-irreversible-time-vital-margin.html", "stratum-i-opening.html", "51-s1-r1-physical-keystones.html", "54-s1-r4-physical-epistemic-exposure.html"]},
    {"id": "d2", "title": "Room 2 · S2 Formal Instruments", "orders": ["S2R1", "S2R2", "S2R3", "S2R4", "S2R5"], "spiral": ["00-preface.html", "29-aim-and-the-three-planes.html", "41-the-triad-and-the-minimum.html", "stratum-ii-opening.html", "56-s2-r1-formal-keystones.html", "57-s2-r2-formal-governance-exposure.html"]},
    {"id": "d3", "title": "Room 3 · S3 Living Systems", "orders": ["S3R1", "S3R2", "S3R3", "S3R4", "S3R5"], "spiral": ["00-preface.html", "25-evolution-variation-selection.html", "46-non-identical-asymmetry-heavy-tails.html", "stratum-iii-opening.html", "61-s3-r1-living-keystones.html", "64-s3-r4-living-epistemic-exposure.html"]},
    {"id": "d4", "title": "Room 4 · S4 Clinical & Formative", "orders": ["S4R1", "S4R2", "S4R3", "S4R4", "S4R5"], "spiral": ["00-preface.html", "36-decision-loss-threshold.html", "45-world-to-archive-big-data-paradox.html", "stratum-iv-opening.html", "66-s4-r1-clinical-keystones.html", "67-s4-r2-clinical-governance-exposure.html"]},
    {"id": "d5", "title": "Room 5 · S5 Archives & Media", "orders": ["S5R1", "S5R2", "S5R3", "S5R4", "S5R5"], "spiral": ["00-preface.html", "16-what-knowledge-is.html", "45-world-to-archive-big-data-paradox.html", "stratum-v-opening.html", "71-s5-r1-archival-keystones.html", "73-s5-r3-archival-vital-exposure.html"]},
    {"id": "d6", "title": "Room 6 · S6 Strategic & Economic", "orders": ["S6R1", "S6R2", "S6R3", "S6R4", "S6R5"], "spiral": ["00-preface.html", "40-institution-incentive-metric.html", "48-reactive-worlds-performativity-goodhart.html", "stratum-vi-opening.html", "76-s6-r1-strategic-keystones.html", "78-s6-r3-strategic-vital-exposure.html"]},
    {"id": "d7", "title": "Room 7 · S7 Law & Infrastructure", "orders": ["S7R1", "S7R2", "S7R3", "S7R4", "S7R5"], "spiral": ["00-preface.html", "41-the-triad-and-the-minimum.html", "49-moral-luck-apt-agency-institutions.html", "stratum-vii-opening.html", "81-s7-r1-legal-keystones.html", "84-s7-r4-legal-epistemic-exposure.html"]},
]

LEAN_CHAPTER_MAP = [
    {"thm": "contingency_invariance", "chapters": [29, 41, 51, 86, 92], "plane": "E/G", "note": "accept(tx) is bit-invariant under changes to Tx.contingency (skopos)."},
    {"thm": "non_compensatory_leontief", "chapters": [8, 29, 41, 50], "plane": "All", "note": "Any axis below tau forces min3(e, v, g) < tau without substitution."},
    {"thm": "stage_non_commutation_119", "chapters": [41, 50, 92], "plane": "Grammar", "note": "All 120 permutations of stages 1..5 yield a separating order defect (checked vs canonical order)."},
    {"thm": "seven_guard_sites", "chapters": [29, 41, 50, 86], "plane": "All", "note": "3*(3-1)+1 = 7 constitutive mediation crossings T1..T7."},
    {"thm": "vandermonde_35_and_partition", "chapters": [9, 51, 96], "plane": "Architecture", "note": "12 + 9 + 9 + 4 + 1 = 35 and 5 * 7 = 35 across Part V."},
    {"thm": "johnson_j73_invariants", "chapters": [51, 85, 96], "plane": "Architecture", "note": "35 triples form a 12-regular Johnson graph J(7,3) with 210 couplings."},
    {"thm": "core_vectors_conformance", "chapters": [50, 56], "plane": "Grammar", "note": "All 21 normative accept conformance vectors match kernel execution."},
    {"thm": "pre_absorption_vital_ignores_absorbed", "chapters": [47, 50, 90, 97], "plane": "V", "note": "Retrospective diagnostic fold ignores absorbed steps in sVital."},
    {"thm": "missing_nonabsorbed_vital_poisons_fold", "chapters": [47, 90, 97], "plane": "V", "note": "Missing non-absorbed vital readings poison sVital cleanly to none."},
    {"thm": "absorbed_never_binds_vital", "chapters": [47, 97], "plane": "V", "note": "Diagnoses flagged absorbed never assign bindingAxis = .vital."},
    {"thm": "differential_sign_trichotomy", "chapters": [40, 49, 80, 98], "plane": "G", "note": "Replicator governance differential cleanly partitions negative / neutral / positive."},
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
            {"label": "Ch. 51 · S1R1 Physical Keystones", "file": "51-s1-r1-physical-keystones.html"},
            {"label": "Ch. 54 · S1R4 Physical Epistemic Exposure", "file": "54-s1-r4-physical-epistemic-exposure.html"},
            {"label": "Ch. 99 · Unsealing the Vault After Impact", "file": "99-unsealing-the-vault-after-impact.html"},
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
            {"label": "Ch. 56 · S2R1 Formal Keystones", "file": "56-s2-r1-formal-keystones.html"},
            {"label": "Ch. 57 · S2R2 Formal Governance Exposure", "file": "57-s2-r2-formal-governance-exposure.html"},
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
            {"label": "Ch. 61 · S3R1 Living Keystones", "file": "61-s3-r1-living-keystones.html"},
            {"label": "Ch. 64 · S3R4 Living Epistemic Exposure", "file": "64-s3-r4-living-epistemic-exposure.html"},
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
            {"label": "Ch. 66 · S4R1 Clinical Keystones", "file": "66-s4-r1-clinical-keystones.html"},
            {"label": "Ch. 67 · S4R2 Clinical Governance Exposure", "file": "67-s4-r2-clinical-governance-exposure.html"},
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
            {"label": "Ch. 71 · S5R1 Archival Keystones", "file": "71-s5-r1-archival-keystones.html"},
            {"label": "Ch. 73 · S5R3 Archival Vital Exposure", "file": "73-s5-r3-archival-vital-exposure.html"},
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
            {"label": "Ch. 76 · S6R1 Strategic Keystones", "file": "76-s6-r1-strategic-keystones.html"},
            {"label": "Ch. 78 · S6R3 Strategic Vital Exposure", "file": "78-s6-r3-strategic-vital-exposure.html"},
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
            {"label": "Ch. 81 · S7R1 Legal Keystones", "file": "81-s7-r1-legal-keystones.html"},
            {"label": "Ch. 84 · S7R4 Legal Epistemic Exposure", "file": "84-s7-r4-legal-epistemic-exposure.html"},
            {"label": "Ch. 97 · The Hijacked Kairos and Exception", "file": "97-the-hijacked-kairos-and-exception.html"},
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

    ledger_rows = []
    for line in APP_D.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s.startswith("|") or s.startswith(("| Claim", "| :---")):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 3:
            continue
        row = {"claim": _clean_md_inline(cells[0]), "source": _clean_md_inline(cells[1]), "report": _clean_md_inline(cells[2])}
        ledger_rows.append(row)
        key = extract_claim_source_key(row["source"])
        if key and key in sources:
            sources[key]["ledger"].append({"claim": row["claim"], "report": row["report"]})

    glossary = []
    in_g2 = False
    symbols = []
    for line in APP_G.read_text(encoding="utf-8").splitlines():
        if line.startswith("## G.2"):
            in_g2 = True
            continue
        if not in_g2:
            tm = TERM_RE.match(line.strip())
            if tm:
                glossary.append({"term": _clean_md_inline(tm.group(1)), "def": _clean_md_inline(tm.group(2))})
        else:
            s = line.strip()
            if s.startswith("|") and not s.startswith("| Symbol") and not s.startswith("| :---"):
                cells = [c.strip() for c in s.strip("|").split("|")]
                if len(cells) >= 3:
                    sym = cells[0]
                    plain = _clean_md_inline(sym.replace("$", ""))
                    collision = any(tok in COLLISION_SYMBOLS for tok in re.findall(r"[A-Za-zα-ωΑ-Ω]+", plain))
                    symbols.append({"sym": sym, "plain": plain, "name": _clean_md_inline(cells[1]), "role": _clean_md_inline(cells[2]), "collision": collision})

    cff = {}
    cff_path = ROOT / "CITATION.cff"
    if cff_path.is_file():
        for raw in cff_path.read_text(encoding="utf-8").splitlines():
            for field in ("title", "url", "license", "repository"):
                if raw.startswith(f"{field}:"):
                    cff[field] = raw.split(":", 1)[1].strip().strip('"')

    lean_src = (ROOT / "formal" / "lean" / "StochologyInvariants.lean").read_text(encoding="utf-8")
    lean_list = []
    for item in LEAN_CHAPTER_MAP:
        sig_m = re.search(rf"theorem\s+{re.escape(item['thm'])}\s*([\s\S]*?)\s*:=", lean_src)
        sig = re.sub(r"\s+", " ", sig_m.group(1)).strip() if sig_m else ""
        lean_list.append({**item, "sig": sig, "module": "formal/lean/StochologyInvariants.lean"})

    return {
        "cff": cff,
        "sources": sources,
        "ledger": ledger_rows,
        "glossary": glossary,
        "symbols": symbols,
        "lean": lean_list,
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


def _copy_if_dir(src: Path, dst: Path) -> None:
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)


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

    def _rewrite_plate_tag(match: re.Match[str]) -> str:
        raw = match.group(0)
        if raw.lstrip()[:8].lower() == "<picture":
            return raw
        prefix, stem = match.group(1), match.group(2)
        if stem not in dims:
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
        rewritten = PLATE_IMG_OR_PICTURE_RE.sub(_rewrite_plate_tag, src_text)
        if rewritten != src_text:
            html_path.write_text(rewritten, encoding="utf-8")


def _write_compact_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out_dir", nargs="?", default="book", help="Built HTML directory (default: book)")
    parser.add_argument("--build-wasm", action="store_true", help="Compile stoch-abi to wasm32 before copying")
    args = parser.parse_args()

    out = (ROOT / args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    # 1. Stable shell assets + vendored MathJax + PWA shell at root
    if (ROOT / "mathjax.js").is_file():
        shutil.copy2(ROOT / "mathjax.js", out / "mathjax.js")
    if (THEME_DIR / "book.css").is_file():
        (out / "theme").mkdir(parents=True, exist_ok=True)
        shutil.copy2(THEME_DIR / "book.css", out / "theme" / "book.css")
    if (THEME_DIR / "favicon.svg").is_file():
        shutil.copy2(THEME_DIR / "favicon.svg", out / "favicon.svg")
    _copy_if_dir(THEME_DIR / "mathjax", out / "mathjax")
    _copy_if_dir(THEME_DIR / "pwa", out)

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
    _write_compact_json(data_out / "companion.json", build_companion_json(prov_data))

    # 4. Normative WASM binary (shipped-shape stripped symbols, <= 16 KiB)
    if args.build_wasm or not WASM_TARGET.is_file() or WASM_TARGET.stat().st_size > WASM_BUDGET:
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
    mj_fonts = out / "mathjax" / "output" / "chtml" / "fonts" / "woff-v2"
    if mj_fonts.is_dir():
        for wf in sorted(mj_fonts.glob("*.woff*")):
            assets.append(wf.relative_to(out).as_posix())
    _write_compact_json(out / "assets" / "offline-manifest.json", {"assets": assets})
    print(f"build_web_assets: ok ({out.name}, wasm={wasm_size}B, offline_assets={len(assets)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
