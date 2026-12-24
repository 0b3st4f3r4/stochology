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
import tomllib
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
_RECON_CFG = ROOT / ".github" / "checks" / "reconstruction.toml"
_ACTIVE_LAYOUT = "legacy-105"
if _RECON_CFG.is_file():
    with _RECON_CFG.open("rb") as _rf:
        _ACTIVE_LAYOUT = (
            tomllib.load(_rf).get("corpus", {}).get("active_layout", "legacy-105")
        )
_MAX_CHAPTER = 65 if _ACTIVE_LAYOUT == "canonical-64" else 104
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
TERM_RE = re.compile(r"^- (?:\*\*(?P<term_md>.+?)\*\*|<strong>(?P<term_html>.+?)</strong>)\s*(?P<def>.+)$")
_HTML_EMPH_RE = re.compile(r"</?(?:em|strong)>")
TABLE_SEP_RE = re.compile(r"^\|\s*:?---")

COLLISION_SYMBOLS = {"R", "S", "ρ", "rho", "τ", "tau", "V", "K", "k", "α", "alpha", "ε", "eps"}

PART_VI_VII_PAIRS = [
    {"site": "T1", "window": "t < t_disp", "title": "Framing (P3->P2)", "laminar": 51, "superposed": 58, "laminarFile": "51-posture-before-the-bowstring-draws.html", "superFile": "58-fracturing-the-frame-before-the-seal.html", "note": "Ex-ante frame vs. premise rigging & unsealed reopening"},
    {"site": "T2", "window": "t0-", "title": "Severity (P2->P1)", "laminar": 52, "superposed": 59, "laminarFile": "52-reading-the-counterfactual-wind.html", "superFile": "59-yesterdays-crosswind-in-the-string.html", "note": "Counterfactual error severity vs. crosswind drift"},
    {"site": "T3", "window": "t0", "title": "Archive (P1->P2)", "laminar": 53, "superposed": 60, "laminarFile": "53-what-the-wind-leaves-on-stone.html", "superFile": "60-collision-at-ten-bits-per-second.html", "note": "Stone-mark witness vs. 10 bits/s audit saturation"},
    {"site": "T4", "window": "(t0, t1)", "title": "Formalization (P2->P3)", "laminar": 54, "superposed": 61, "laminarFile": "54-the-curvature-of-the-flight-path.html", "superFile": "61-arrows-that-bend-the-strata.html", "note": "Scalar convexity gap vs. cross-strata distortion"},
    {"site": "T5", "window": "t0+", "title": "Temporal (P1->P3)", "laminar": 55, "superposed": 62, "laminarFile": "55-the-crosswind-clock-and-the-vessel.html", "superFile": "62-the-hijacked-kairos-and-the-state-of-exception.html", "note": "TTS vs. TTR recovery clock vs. hijacked kairos"},
    {"site": "T6", "window": "t1", "title": "Performative (P3->P1)", "laminar": 56, "superposed": 63, "laminarFile": "56-when-the-target-reads-the-archer.html", "superFile": "63-when-the-target-draws-its-bow.html", "note": "Goodhart gaming vs. mutual strategic targeting"},
    {"site": "T7", "window": "t > t1", "title": "Closure (Integral)", "laminar": 57, "superposed": 64, "laminarFile": "57-the-sealed-bow-and-the-uncommuted-verdict.html", "superFile": "64-unsealing-the-vault-after-impact.html", "note": "Non-commuted closure vs. unsealing the escrow vault"},
]

DOORS = [
    {"id": "d1", "title": "Room 1 · S1 Physical Substrates", "orders": ["S1R1", "S1R2", "S1R3", "S1R4", "S1R5"], "spiral": ["00-preface.html", "06-three-planes-seven-axes-and-the-non-substitutable-minimum.html", "11-non-ergodicity-and-the-absorbing-barrier.html", "book-vi-introduction.html", "41-industrial-supply-chains-logistics-and-high-hazard-infrastructure.html", "45-planetary-climate-watersheds-and-non-stationary-commons.html"]},
    {"id": "d2", "title": "Room 2 · S2 Formal Instruments", "orders": ["S2R1", "S2R2", "S2R3", "S2R4", "S2R5"], "spiral": ["00-preface.html", "06-three-planes-seven-axes-and-the-non-substitutable-minimum.html", "17-measurement-noise-and-the-illusion-of-precision.html", "book-vi-introduction.html", "46-computing-cryptography-and-adversarial-protocol-design.html", "47-artificial-intelligence-alignment-and-automated-performativity.html"]},
    {"id": "d3", "title": "Room 3 · S3 Living Systems", "orders": ["S3R1", "S3R2", "S3R3", "S3R4", "S3R5"], "spiral": ["00-preface.html", "14-evolution-niche-construction-and-red-queen-dynamics.html", "09-heavy-tails-extremistan-and-the-failure-of-thin-models.html", "book-vi-introduction.html", "44-living-systems-agriculture-and-ecological-strategy.html", "45-planetary-climate-watersheds-and-non-stationary-commons.html"]},
    {"id": "d4", "title": "Room 4 · S4 Clinical & Formative", "orders": ["S4R1", "S4R2", "S4R3", "S4R4", "S4R5"], "spiral": ["00-preface.html", "19-underdetermination-partial-identification-and-severe-tests.html", "18-the-world-and-the-archive-selection-and-silence.html", "book-vi-introduction.html", "43-medicine-epidemics-and-triage-under-irreversible-clocks.html", "42-science-metascience-and-the-strategy-of-discovery.html"]},
    {"id": "d5", "title": "Room 5 · S5 Archives & Media", "orders": ["S5R1", "S5R2", "S5R3", "S5R4", "S5R5"], "spiral": ["00-preface.html", "16-asking-the-right-question-before-the-data.html", "18-the-world-and-the-archive-selection-and-silence.html", "book-vi-introduction.html", "48-archives-media-ecology-and-narrative-warfare.html", "22-deception-counter-deception-and-the-poisoned-archive.html"]},
    {"id": "d6", "title": "Room 6 · S6 Strategic & Economic", "orders": ["S6R1", "S6R2", "S6R3", "S6R4", "S6R5"], "spiral": ["00-preface.html", "32-incentives-multitasking-and-moral-hazard.html", "31-performative-worlds-and-adversarial-adaptation.html", "book-vi-introduction.html", "39-geopolitics-grand-strategy-and-the-balance-of-vulnerability.html", "40-macro-finance-actuarial-ruin-and-systemic-contagion.html"]},
    {"id": "d7", "title": "Room 7 · S7 Law & Infrastructure", "orders": ["S7R1", "S7R2", "S7R3", "S7R4", "S7R5"], "spiral": ["00-preface.html", "35-viable-systems-polycentric-commons-and-algedonic-channels.html", "38-reflexive-brakes-and-the-five-canonical-falsifiers.html", "book-vi-introduction.html", "49-law-proof-constitutional-bounds-and-forensic-strategy.html", "50-cross-stratum-couplings-when-domains-collide.html"]},
]

_LEGACY_LEAN_CHAPTER_MAP = [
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

_CANONICAL_LEAN_CHAPTER_MAP = [
    {"thm": "contingency_invariance", "chapters": [6, 51, 57], "plane": "E/G", "note": "accept(tx) is bit-invariant under changes to Tx.contingency (skopos)."},
    {"thm": "non_compensatory_leontief", "chapters": [6, 38], "plane": "All", "note": "Any axis below tau forces min3(e, v, g) < tau without substitution."},
    {"thm": "stage_non_commutation_119", "chapters": [6, 38, 57], "plane": "Grammar", "note": "All 120 permutations of stages 1..5 yield a separating order defect (checked vs canonical order)."},
    {"thm": "product_245_and_bipartition", "chapters": [7, 50, 61], "plane": "Architecture", "note": "tableB1 sums to 245 configurations (105 endo, 140 exo), 1680 P7□J(7,3) and 2205 K7□J(7,3) edges."},
    {"thm": "seven_guard_sites", "chapters": [6, 38, 51], "plane": "All", "note": "3*(3-1)+1 = 7 constitutive mediation crossings T1..T7."},
    {"thm": "vandermonde_35_and_partition", "chapters": [7, 50, 61], "plane": "Architecture", "note": "12 + 9 + 9 + 4 + 1 = 35 and 5 * 7 = 35 in Appendix B."},
    {"thm": "johnson_j73_invariants", "chapters": [50, 61], "plane": "Architecture", "note": "35 triples form a 12-regular Johnson graph J(7,3) with 210 couplings."},
    {"thm": "core_vectors_conformance", "chapters": [38, 57], "plane": "Grammar", "note": "All 21 normative accept conformance vectors match kernel execution."},
    {"thm": "pre_absorption_vital_ignores_absorbed", "chapters": [11, 38, 55, 62], "plane": "V", "note": "Retrospective diagnostic fold ignores absorbed steps in sVital."},
    {"thm": "missing_nonabsorbed_vital_poisons_fold", "chapters": [11, 55, 62], "plane": "V", "note": "Missing non-absorbed vital readings poison sVital cleanly to none."},
    {"thm": "absorbed_never_binds_vital", "chapters": [11, 62], "plane": "V", "note": "Diagnoses flagged absorbed never assign bindingAxis = .vital."},
    {"thm": "differential_sign_trichotomy", "chapters": [32, 37, 63], "plane": "G", "note": "Replicator governance differential cleanly partitions negative / neutral / positive."},
]

LEAN_CHAPTER_MAP = (
    _CANONICAL_LEAN_CHAPTER_MAP
    if _ACTIVE_LAYOUT == "canonical-64"
    else _LEGACY_LEAN_CHAPTER_MAP
)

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
            {"label": "Ch. 11 · Non-Ergodicity & the Absorbing Barrier", "file": "11-non-ergodicity-and-the-absorbing-barrier.html"},
            {"label": "Ch. 41 · Industrial Supply Chains & High-Hazard Systems", "file": "41-industrial-supply-chains-logistics-and-high-hazard-infrastructure.html"},
            {"label": "Ch. 55 · The Crosswind Clock and the Vessel", "file": "55-the-crosswind-clock-and-the-vessel.html"},
            {"label": "Ch. 64 · Unsealing the Vault After Impact", "file": "64-unsealing-the-vault-after-impact.html"},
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
            {"label": "Ch. 21 · Paraconsistent Quarantines & Conflicting Intelligence", "file": "21-paraconsistent-quarantines-and-conflicting-intelligence.html"},
            {"label": "Ch. 46 · Computing, Cryptography & Protocol Design", "file": "46-computing-cryptography-and-adversarial-protocol-design.html"},
            {"label": "Ch. 47 · AI, Alignment & Automated Performativity", "file": "47-artificial-intelligence-alignment-and-automated-performativity.html"},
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
            {"label": "Ch. 09 · Heavy Tails, Extremistan & Thin Models", "file": "09-heavy-tails-extremistan-and-the-failure-of-thin-models.html"},
            {"label": "Ch. 44 · Living Systems, Agriculture & Ecology", "file": "44-living-systems-agriculture-and-ecological-strategy.html"},
            {"label": "Ch. 45 · Planetary Climate, Watersheds & Commons", "file": "45-planetary-climate-watersheds-and-non-stationary-commons.html"},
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
            {"label": "Ch. 01 · Deciding Before the Verdict", "file": "01-deciding-before-the-verdict.html"},
            {"label": "Ch. 19 · Underdetermination & Severe Tests", "file": "19-underdetermination-partial-identification-and-severe-tests.html"},
            {"label": "Ch. 43 · Medicine, Epidemics & Triage", "file": "43-medicine-epidemics-and-triage-under-irreversible-clocks.html"},
            {"label": "Ch. 42 · Science, Metascience & Discovery", "file": "42-science-metascience-and-the-strategy-of-discovery.html"},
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
            {"label": "Ch. 18 · The World and the Archive", "file": "18-the-world-and-the-archive-selection-and-silence.html"},
            {"label": "Ch. 48 · Archives, Media Ecology & Narrative Warfare", "file": "48-archives-media-ecology-and-narrative-warfare.html"},
            {"label": "Ch. 22 · Deception & the Poisoned Archive", "file": "22-deception-counter-deception-and-the-poisoned-archive.html"},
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
            {"label": "Ch. 32 · Incentives, Multitasking & Moral Hazard", "file": "32-incentives-multitasking-and-moral-hazard.html"},
            {"label": "Ch. 31 · Performative Worlds & Adaptation", "file": "31-performative-worlds-and-adversarial-adaptation.html"},
            {"label": "Ch. 39 · Geopolitics, Grand Strategy & Vulnerability", "file": "39-geopolitics-grand-strategy-and-the-balance-of-vulnerability.html"},
            {"label": "Ch. 40 · Macro-Finance, Ruin & Contagion", "file": "40-macro-finance-actuarial-ruin-and-systemic-contagion.html"},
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
            {"label": "Ch. 35 · Viable Systems & Algedonic Channels", "file": "35-viable-systems-polycentric-commons-and-algedonic-channels.html"},
            {"label": "Ch. 49 · Law, Proof & Constitutional Bounds", "file": "49-law-proof-constitutional-bounds-and-forensic-strategy.html"},
            {"label": "Ch. 50 · Cross-Stratum Couplings", "file": "50-cross-stratum-couplings-when-domains-collide.html"},
            {"label": "Ch. 62 · The Hijacked Kairós & State of Exception", "file": "62-the-hijacked-kairos-and-the-state-of-exception.html"},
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


_LEGACY_LEAN_MODULE_META: dict[str, tuple[str, list[int]]] = {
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
    "DualAxis.lean": ("Parts I, VI–VII", [41, 91, 97]),
    "MetisIsolation.lean": ("E/G", [45, 62, 97]),
    "BilateralTempo.lean": ("V/G", [47, 95, 103]),
    "Spectral.lean": ("V", [21, 37, 46, 47]),
    "CalculusBasin.lean": ("V", [47, 50, 88]),
    "CalculusCube.lean": ("All", [41, 50]),
    "CalculusOpt.lean": ("G", [50, 102]),
    "CalculusSurvival.lean": ("V", [46, 47]),
    "IsotonicProjection.lean": ("E/G", [31, 44, 50]),
    "StochasticEBH.lean": ("E", [35, 36, 44]),
    "StochasticIUTTracking.lean": ("E/V", [44, 49, 50]),
    "StochasticPinsker.lean": ("E", [10, 12, 31]),
    "StochasticVille.lean": ("E", [35, 36, 44]),
    "StochasticCRPS.lean": ("E", [31, 44]),
    "StochasticCVaR.lean": ("V", [46, 47]),
    "StochasticKingman.lean": ("V", [47, 95]),
    "WirtingerRCC.lean": ("V", [47, 49, 95]),
    "StrategicAndCommons.lean": ("G", [40, 48, 49, 50]),
}

_CANONICAL_LEAN_MODULE_META: dict[str, tuple[str, list[int]]] = {
    "StochologyInvariants.lean": ("Core", [6, 11, 38, 50, 51, 57, 62, 63]),
    "Basic.lean": ("All", [6, 38]),
    "Accept.lean": ("E/G", [6, 38, 51, 57]),
    "Diagnose.lean": ("V", [11, 38, 55, 62]),
    "Grammar.lean": ("Grammar", [6, 38, 57]),
    "StepTypes.lean": ("Grammar", [6, 38]),
    "Step.lean": ("Grammar", [6, 38, 57]),
    "BasinGuard.lean": ("V/G", [6, 38, 51, 57]),
    "StepGrids.lean": ("Grammar", [38, 57]),
    "VectorsSchema.lean": ("Grammar", [38, 57]),
    "VectorsStep.lean": ("Grammar", [38, 57]),
    "VectorsAcceptDiag.lean": ("Grammar", [38, 57]),
    "Vectors.lean": ("Grammar", [38, 57]),
    "TopologyTable.lean": ("Architecture", [50]),
    "Topology.lean": ("Architecture", [7, 50, 61]),
    "ConeGraphData.lean": ("Architecture", [50]),
    "ConeGraph.lean": ("Architecture", [50, 61]),
    "ConeFunctor.lean": ("Architecture", [50, 61]),
    "CrdtTypes.lean": ("G", [35, 38, 49]),
    "CrdtQueue.lean": ("G", [35, 38]),
    "CrdtRehab.lean": ("G", [35, 37]),
    "CrdtWitness.lean": ("G", [35, 38, 60, 63]),
    "RatAlgebra.lean": ("All", [7, 8]),
    "AlgebraFilter1.lean": ("E", [8, 17, 18, 19]),
    "AlgebraFilter2.lean": ("V", [9, 10, 11, 12]),
    "AlgebraFilter3.lean": ("G", [31, 32, 37, 38]),
    "MathEpistemicTypes.lean": ("E", [17, 19]),
    "MathEpistemicDeff.lean": ("E", [17, 18]),
    "MathEpistemicMoulton.lean": ("E", [18]),
    "MathEpistemic.lean": ("E", [17, 18, 19]),
    "MathParaconsistentRoot.lean": ("E/G", [15, 21]),
    "MathParaconsistentCore.lean": ("E/G", [15, 21]),
    "MathParaconsistentLpa.lean": ("E/G", [21]),
    "MathParaconsistentGov.lean": ("G", [32, 37, 63]),
    "MathParaconsistentBridge.lean": ("E/G", [21, 58]),
    "MathVitalDefs.lean": ("V", [9, 11, 55]),
    "MathVital.lean": ("V", [9, 11, 55, 62]),
    "MeasurementScale.lean": ("All", [17, 38, 58]),
    "L01Disclosure.lean": ("V", [55, 60]),
    "PartsVI_VII.lean": ("Books VII–VIII", [51, 57, 58, 60, 62, 63, 64]),
    "DualAxis.lean": ("Books I, VII–VIII", [6, 51, 57]),
    "MetisIsolation.lean": ("E/G", [18, 22, 26, 46]),
    "BilateralTempo.lean": ("V/G", [24, 26, 63]),
    "Spectral.lean": ("V", [12, 13]),
    "CalculusBasin.lean": ("V", [13, 14, 44]),
    "CalculusCube.lean": ("All", [6, 38]),
    "CalculusOpt.lean": ("G", [38, 60]),
    "CalculusSurvival.lean": ("V", [9, 11]),
    "IsotonicProjection.lean": ("E/G", [17, 31, 38]),
    "StochasticEBH.lean": ("E", [18, 19]),
    "StochasticIUTTracking.lean": ("E/V", [19, 35, 38]),
    "StochasticPinsker.lean": ("E", [10, 15, 17]),
    "StochasticVille.lean": ("E", [15, 19]),
    "StochasticCRPS.lean": ("E", [17, 19]),
    "StochasticCVaR.lean": ("V", [9, 11]),
    "StochasticKingman.lean": ("V", [12, 24, 55]),
    "WirtingerRCC.lean": ("V", [12, 13, 35]),
    "StrategicAndCommons.lean": ("G", [31, 32, 38, 44]),
}

LEAN_MODULE_META: dict[str, tuple[str, list[int]]] = (
    _CANONICAL_LEAN_MODULE_META
    if _ACTIVE_LAYOUT == "canonical-64"
    else _LEGACY_LEAN_MODULE_META
)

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
_UNI_SUB = "₀₁₂₃₄₅₆₇₈₉ᵥ"
_UNI_SUP = "⁰¹²³⁴⁵⁶⁷⁸⁹⁻ᵐ"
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
        "ℝ": r"\mathbb{R}", "ℕ": r"\mathbb{N}", "ℤ": r"\mathbb{Z}", "ℚ": r"\mathbb{Q}",
        "𝔼": r"\mathbb{E}", "𝒢": r"\mathcal{G}", "𝓝": r"\mathcal{N}",
        "∑": r"\sum ", "∫": r"\int ", "⨅": r"\inf ", "⨆": r"\sup ",
        "‖": r"\|", "•": r"\cdot ", "⟪": r"\langle ", "⟫": r"\rangle ",
        "∂": r"\partial ", "⬝": r"\cdot ", "∞": r"\infty ",
        "⊤": r"\top ", "⊥": r"\bot ", "∪": r"\cup ", "∩": r"\cap ",
        "⋃": r"\bigcup ", "⋂": r"\bigcap ", "∅": r"\emptyset ", "∘": r"\circ ",
        "–": "-", "ᵐ": "^{m}", "ᵥ": "_{v}", "⁻": "^{-}",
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
            if cn not in ch_nums and 0 <= cn <= _MAX_CHAPTER:
                ch_nums.append(cn)
    return section, doc, ch_nums


def build_lean_proofs_json() -> dict:
    """Dynamically extract all public theorems/lemmas and MathJax formulas from `formal/lean/` and `formal/lean-mathlib/`."""
    lean_root = ROOT / "formal" / "lean"
    mathlib_root = ROOT / "formal" / "lean-mathlib" / "StochologyMathlib"
    curated_by_thm = {item["thm"]: item for item in LEAN_CHAPTER_MAP}
    lean_files = (
        [lean_root / "StochologyInvariants.lean"]
        + sorted((lean_root / "Stochology").glob("*.lean"))
        + (sorted(mathlib_root.glob("*.lean")) if mathlib_root.is_dir() else [])
    )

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
            "claim": _clean_md_inline(_HTML_EMPH_RE.sub("", cells[0])),
            "source": _clean_md_inline(_HTML_EMPH_RE.sub("", cells[1])),
            "report": _clean_md_inline(_HTML_EMPH_RE.sub("", cells[2])),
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
                raw_term = tm.group("term_md") or tm.group("term_html") or ""
                raw_term = _HTML_EMPH_RE.sub("", raw_term)
                raw_def = _HTML_EMPH_RE.sub("", tm.group("def"))
                term_clean = _clean_md_inline(raw_term).rstrip(".。:：। ")
                if term_clean:
                    glossary.append({"term": term_clean, "def": _clean_md_inline(raw_def)})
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
                sym = re.sub(r"\\_", "_", _HTML_EMPH_RE.sub("", cells[0])).strip()
                plain = _clean_md_inline(sym.replace("$", ""))
                collision = any(tok in COLLISION_SYMBOLS for tok in re.findall(r"[A-Za-zα-ωΑ-Ω]+", plain))
                symbols.append({
                    "sym": sym,
                    "plain": plain,
                    "name": _clean_md_inline(_HTML_EMPH_RE.sub("", cells[1])),
                    "role": _clean_md_inline(_HTML_EMPH_RE.sub("", cells[2])),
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
    secondary_aliases: list[tuple[str, dict]] = []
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
        keys = _extract_cite_keys(author_raw, year_raw)
        if keys:
            primary_yr = keys[0].rsplit(":", 1)[1]
            for k in keys:
                if k.rsplit(":", 1)[1] == primary_yr:
                    sources.setdefault(k, entry)
                else:
                    secondary_aliases.append((k, entry))
    for k, entry in secondary_aliases:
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


def _default_wargame_state(**overrides: object) -> dict:
    """Return a complete ABI v3 StateRec payload with safe attested defaults."""
    state: dict[str, object] = {
        "instrument": 0,
        "missingSlot": 0,
        "l": 300,
        "u": 680,
        "c": 200,
        "b": 100,
        "r": 260,
        "tts": 24,
        "ttrEff": 12,
        "nEff": 700,
        "defect": 120_000,
        "reversible": 1,
        "govCorrupt": 0,
        "vitalFloor": 0,
        "govFloor": 0,
        "tape": 1,
        "site": 0,
        "acceptThreshold": 400_000,
        "bandWidth": 60_000,
        "guard": [720_000, 710_000, 720_000, 740_000, 730_000, 710_000, 720_000],
        "budget": 1000,
        "elapsed": 40,
        "proposition": 0,
        "stepIndex": -1,
        "lethalOmission": 0,
        "reopenSealed": 0,
        "clocksMissing": 0,
        "basinUnverified": 0,
        "initiative": 0,
        "metisFirewallBreached": 0,
        "commitmentUnbonded": 0,
    }
    state.update(overrides)
    if isinstance(state["guard"], list):
        state["guard"] = list(state["guard"])
    return state


_WARGAME_STATE_KEYS = frozenset(_default_wargame_state().keys())
_WARGAME_FLAG_KEYS = frozenset({
    "reversible",
    "govCorrupt",
    "vitalFloor",
    "govFloor",
    "tape",
    "lethalOmission",
    "reopenSealed",
    "clocksMissing",
    "basinUnverified",
    "metisFirewallBreached",
    "commitmentUnbonded",
})
_WARGAME_I64_KEYS = frozenset({
    "l",
    "u",
    "c",
    "b",
    "r",
    "tts",
    "ttrEff",
    "nEff",
    "defect",
    "acceptThreshold",
    "bandWidth",
    "budget",
    "elapsed",
})
_WARGAME_COUPLING_KEYS = frozenset({
    "tauLoopA",
    "tauLoopB",
    "tauDwellA",
    "basinTolB",
    "basinLoadB",
    "spilloverAToB",
})
_WARGAME_TRIPLE_KEYS = frozenset({"e", "v", "g", "theta", "absorbed", "reserve"})
_WARGAME_FORBIDDEN_KEY_TOKENS = frozenset({
    "score",
    "grade",
    "pct",
    "percent",
    "rating",
    "rank",
    "ranking",
    "point",
    "points",
    "pts",
    "weight",
    "weighted",
    "composite",
    "leaderboard",
    "kpi",
    "rubric",
})
_WARGAME_FORBIDDEN_KEY_SUBSTRINGS = (
    "score",
    "grade",
    "percent",
    "rating",
    "ranking",
    "leaderboard",
    "composite",
    "weighted",
    "weightedsum",
    "marginscore",
    "rubric",
    "kpi",
    "mleontief",
    "thetabasin",
    "sepi",
    "svital",
    "sgov",
    "bindingaxis",
    "bindingaxes",
    "bindingmask",
    "ruinstep",
    "terminalreserve",
)
_WARGAME_FORBIDDEN_KEY_PREFIX_RE = re.compile(r"^(?:rank|pts|point)")
_WARGAME_FORBIDDEN_TEXT_RE = re.compile(
    r"(?:"
    r"m\s*(?:[\s_-]+|_\s*\{(?:\s*\\(?:mathrm|text)\s*\{)?\s*)?leontief"
    r"|(?:\\?theta|θ)\s*(?:[\s_-]+|_\s*\{(?:\s*\\(?:mathrm|text)\s*\{)?\s*)?basin"
    r"|(?<!['’])\bs\s*(?:[\s_-]+|_\s*\{(?:\s*\\(?:mathrm|text)\s*\{)?\s*)?(?:epi|vital|gov)\b"
    r"|binding[\s_-]*ax(?:is|es)"
    r"|binding[\s_-]*mask"
    r"|ruin[\s_-]*step"
    r"|terminal[\s_-]*reserve"
    r"|\bweighted\s+sum\b"
    r"|\brank\s*#?\d+\b"
    r"|\bleaderboard\b"
    r"|\bgrade\s+[a-f][+-]?\b"
    r"|\bscore\s+\d+\b"
    r"|\b\d+\s+(?:points?|pts)\b"
    r"|\d+(?:\.\d+)?\s*(?:%|percent\b)"
    r"|\b[0-5]\s*/\s*5\b"
    r"|\b\d+\s*/\s*(?:10|100)\b"
    r"|\b(?:score|grade|rank|ranking|points?|pts|rating|pct|percent|kpi)\s*[:=]\s*[-+]?\w+"
    r")",
    re.IGNORECASE,
)
_WARGAME_BRAKE4_SKIP_PATH_RE = re.compile(r"^\$\.arenas(?:\[\d+\]|\.a[1-8])\.(?:evidence|chapters)$")
_WARGAME_SCALE = 1_000_000
_WARGAME_MAX_ABS = 1_000_000_000


WARGAME_ARENAS: list[dict] = [
    {
        "id": "a1",
        "book": "I",
        "title": "Arena I: Fog & Scorecard",
        "subtitle": "Outcome bias, proxy capture, and the three-plane minimum",
        "mode": "single",
        "predicament": "Low-prevalence warning streams flood attention while headline targets tempt leadership to mistake lucky silence for control and trade epistemic rigor for extra slack.",
        "defaultSites": ["T1", "T2", "T6"],
        "chapters": [
            {"label": "Ch. 03 · Luck, Skill, and the Trap of Outcomes", "file": "03-luck-skill-and-the-trap-of-outcomes.html"},
            {"label": "Ch. 05 · When the Scoreboard Eats the Mission", "file": "05-when-the-scoreboard-eats-the-mission.html"},
            {"label": "Ch. 06 · Three Planes, Seven Axes, and the Non-Substitutable Minimum", "file": "06-three-planes-seven-axes-and-the-non-substitutable-minimum.html"},
        ],
        "evidenceSpecs": [("Goodhart (1975)", "goodhart:1975"), ("Wong et al. (2021)", "wong:2021")],
        "baseState": _default_wargame_state(
            l=300, u=700, c=200, b=80, r=240, tts=24, ttrEff=10, nEff=800, defect=120_000,
            guard=[720_000, 680_000, 700_000, 750_000, 740_000, 690_000, 710_000],
        ),
        "turns": [
            {
                "index": 0,
                "title": "The Green Dashboard",
                "situation": "An automated alert feed clears its volume target while false positives erode frontline review.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Calibrate against base rate",
                        "axis": "E",
                        "brief": "Widen the admissible interval to straddle cost and test a reversible fractional adjustment.",
                        "statePatch": {
                            "l": 160, "u": 520, "c": 200, "reversible": 1, "govFloor": 0, "govCorrupt": 0,
                            "guard": [740_000, 760_000, 720_000, 750_000, 740_000, 700_000, 710_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Reversible fractional probe authorized while base-rate verification keeps frontline review load bounded.",
                        "triple": {"e": 720_000, "v": 740_000, "g": 700_000, "theta": 780_000, "absorbed": 0, "reserve": 240},
                    },
                    {
                        "id": "c2",
                        "label": "Chase the proxy metric",
                        "axis": "G",
                        "brief": "Tighten alert throughput quotas and hold back dispute reporting so headline clearance stays high.",
                        "statePatch": {
                            "l": 300, "u": 700, "c": 200, "govFloor": 1, "govCorrupt": 0,
                            "guard": [640_000, 620_000, 650_000, 720_000, 700_000, 310_000, 480_000],
                            "proposition": 3, "site": 6, "stepIndex": 0,
                        },
                        "outcomeNote": "Governance floor triggers inward action as proxy quota pressure displaces clinical escalation.",
                        "triple": {"e": 620_000, "v": 700_000, "g": 310_000, "theta": 560_000, "absorbed": 0, "reserve": 210},
                    },
                    {
                        "id": "c3",
                        "label": "Lock an irreversible override",
                        "axis": "V",
                        "brief": "Treat a single quiet shift as proof and commit an indivisible policy change straddling cost.",
                        "statePatch": {
                            "l": 180, "u": 440, "c": 200, "reversible": 0, "govFloor": 0, "govCorrupt": 0,
                            "nEff": 180, "defect": 450_000,
                            "guard": [360_000, 420_000, 460_000, 650_000, 640_000, 480_000, 520_000],
                            "proposition": 1, "site": 1, "stepIndex": 0,
                        },
                        "outcomeNote": "Algedonic halt refuses the irreversible straddle because the lower interval bound does not clear cost.",
                        "triple": {"e": 360_000, "v": 640_000, "g": 480_000, "theta": 620_000, "absorbed": 0, "reserve": 190},
                    },
                ],
            },
            {
                "index": 1,
                "title": "Outcome Luck After the Shift",
                "situation": "No adverse event occurred during the prior quiet window, tempting reviewers to skip ex-ante checks.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Audit the ex-ante decision rule",
                        "axis": "T2",
                        "brief": "Separate what was knowable before the outcome from hindsight luck and clear the governance floor.",
                        "statePatch": {
                            "l": 300, "u": 680, "c": 200, "reversible": 1, "govFloor": 0, "govCorrupt": 0,
                            "nEff": 800, "defect": 120_000,
                            "guard": [740_000, 760_000, 720_000, 730_000, 740_000, 710_000, 720_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Buffered action resumes under an intact decision audit and unskewed reporting channel.",
                        "triple": {"e": 720_000, "v": 730_000, "g": 710_000, "theta": 760_000, "absorbed": 0, "reserve": 235},
                    },
                    {
                        "id": "c2",
                        "label": "Suppress false-alarm logs",
                        "axis": "T6",
                        "brief": "Filter inconvenient misses out of the oversight report to preserve an unbroken streak.",
                        "statePatch": {
                            "govCorrupt": 1, "govFloor": 0,
                            "guard": [520_000, 500_000, 510_000, 700_000, 690_000, 180_000, 390_000],
                            "proposition": 3, "site": 6, "stepIndex": 1,
                        },
                        "outcomeNote": "Algedonic halt fires on the corrupt governance channel before external dispatch can run.",
                        "triple": {"e": 500_000, "v": 690_000, "g": 180_000, "theta": 510_000, "absorbed": 0, "reserve": 195},
                    },
                    {
                        "id": "c3",
                        "label": "Hold standby below action cost",
                        "axis": "All",
                        "brief": "Keep observation active without committing new intervention while evidence remains below cost.",
                        "statePatch": {
                            "l": 80, "u": 160, "c": 200, "reversible": 1, "govFloor": 0, "govCorrupt": 0,
                            "guard": [700_000, 680_000, 710_000, 750_000, 750_000, 660_000, 690_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "No external action is permitted while the entire admissible interval stays below intervention cost.",
                        "triple": {"e": 680_000, "v": 750_000, "g": 660_000, "theta": 750_000, "absorbed": 0, "reserve": 240},
                    },
                ],
            },
            {
                "index": 2,
                "title": "Scoreboard vs. Minimum",
                "situation": "Final review proposes offsetting weak epistemic validation by doubling physical reserve capacity.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Keep all three planes intact",
                        "axis": "All",
                        "brief": "Preserve verification rigor alongside physical buffer and clean oversight without cross-plane substitution.",
                        "statePatch": {
                            "l": 320, "u": 700, "c": 200, "b": 120, "r": 260,
                            "reversible": 1, "govFloor": 0, "govCorrupt": 0, "vitalFloor": 0,
                            "guard": [740_000, 730_000, 720_000, 750_000, 740_000, 720_000, 730_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Buffered action clears all seven guard sites with reserve custody and intact escalation channels.",
                        "triple": {"e": 720_000, "v": 740_000, "g": 720_000, "theta": 770_000, "absorbed": 0, "reserve": 260},
                    },
                    {
                        "id": "c2",
                        "label": "Substitute reserve for verification",
                        "axis": "E",
                        "brief": "Expand physical slack while letting calibration and selection checks fall below threshold.",
                        "statePatch": {
                            "l": 120, "u": 480, "c": 200, "b": 200, "r": 340,
                            "reversible": 1, "govFloor": 0, "govCorrupt": 0, "vitalFloor": 0,
                            "guard": [340_000, 350_000, 410_000, 860_000, 850_000, 700_000, 720_000],
                            "proposition": 1, "site": 1, "stepIndex": 2,
                        },
                        "outcomeNote": "Extra physical slack permits a probe online, yet calibration gaps stay open at the framing site.",
                        "triple": {"e": 340_000, "v": 850_000, "g": 700_000, "theta": 700_000, "absorbed": 0, "reserve": 340},
                    },
                    {
                        "id": "c3",
                        "label": "Freeze targets and audit inward",
                        "axis": "G",
                        "brief": "Suspend external target bonuses and divert capacity to rebuild independent audit capacity.",
                        "statePatch": {
                            "l": 280, "u": 600, "c": 200, "b": 100, "r": 250,
                            "reversible": 1, "govFloor": 1, "govCorrupt": 0, "vitalFloor": 0,
                            "guard": [700_000, 710_000, 700_000, 720_000, 730_000, 620_000, 650_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Inward action holds external expansion until the governance floor is cleared by independent review.",
                        "triple": {"e": 700_000, "v": 720_000, "g": 620_000, "theta": 740_000, "absorbed": 0, "reserve": 250},
                    },
                ],
            },
        ],
    },
    {
        "id": "a2",
        "book": "II",
        "title": "Arena II: Curvature & Ruin",
        "subtitle": "Heavy tails, queue congestion, and the absorbing barrier",
        "mode": "single",
        "predicament": "Rising utilization and heavy-tailed arrivals compress survival time toward recovery latency where mean-based sizing hits an absorbing barrier.",
        "defaultSites": ["T4", "T5"],
        "chapters": [
            {"label": "Ch. 09 · Heavy Tails, Extremistan, and the Failure of Thin Models", "file": "09-heavy-tails-extremistan-and-the-failure-of-thin-models.html"},
            {"label": "Ch. 11 · Non-Ergodicity and the Absorbing Barrier", "file": "11-non-ergodicity-and-the-absorbing-barrier.html"},
            {"label": "Ch. 13 · Buffers, Homeostasis, and Living Normativity", "file": "13-buffers-homeostasis-and-living-normativity.html"},
        ],
        "evidenceSpecs": [("Kingman (1961)", "kingman:1961"), ("Peters (2019)", "peters:2019")],
        "baseState": _default_wargame_state(
            l=260, u=660, c=200, b=120, r=300, tts=22, ttrEff=12, nEff=600, defect=150_000,
            guard=[720_000, 700_000, 710_000, 680_000, 690_000, 720_000, 730_000],
        ),
        "turns": [
            {
                "index": 0,
                "title": "Rising Utilization",
                "situation": "Arrival variance climbs while lean-capacity rules press service utilization toward the saturation knee.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Hold homeostatic slack",
                        "axis": "V",
                        "brief": "Reserve redundant service capacity so survival time stays comfortably above effective recovery.",
                        "statePatch": {
                            "b": 180, "r": 320, "tts": 26, "ttrEff": 11, "vitalFloor": 0,
                            "l": 280, "u": 660, "c": 200, "reversible": 1,
                            "guard": [720_000, 720_000, 720_000, 760_000, 770_000, 720_000, 730_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Buffered action operates with wide clock headroom and intact queue slack.",
                        "triple": {"e": 720_000, "v": 760_000, "g": 720_000, "theta": 790_000, "absorbed": 0, "reserve": 320},
                    },
                    {
                        "id": "c2",
                        "label": "Run near full saturation",
                        "axis": "T5",
                        "brief": "Strip standby slack to maximize average throughput until survival time drops below recovery.",
                        "statePatch": {
                            "b": 0, "r": 0, "tts": 10, "ttrEff": 12, "vitalFloor": 0,
                            "guard": [690_000, 690_000, 700_000, 260_000, 180_000, 680_000, 690_000],
                            "proposition": 2, "site": 5, "stepIndex": 0,
                        },
                        "outcomeNote": "Algedonic halt fires immediately because survival time falls below effective recovery latency.",
                        "triple": {"e": 690_000, "v": -1, "g": 680_000, "theta": 520_000, "absorbed": 1, "reserve": 0},
                    },
                    {
                        "id": "c3",
                        "label": "Size against average variance",
                        "axis": "T4",
                        "brief": "Accept convex tail exposure while tripping the vital floor during heavy-load bursts.",
                        "statePatch": {
                            "b": 60, "r": 180, "tts": 18, "ttrEff": 12, "vitalFloor": 1,
                            "l": 150, "u": 450, "c": 200, "reversible": 1,
                            "guard": [680_000, 670_000, 690_000, 320_000, 410_000, 700_000, 710_000],
                            "proposition": 2, "site": 4, "stepIndex": 0,
                        },
                        "outcomeNote": "Vital floor triggers inward action to shed load before the survival clock closes.",
                        "triple": {"e": 670_000, "v": 320_000, "g": 700_000, "theta": 640_000, "absorbed": 0, "reserve": 180},
                    },
                ],
            },
            {
                "index": 1,
                "title": "Tail Shock Arrives",
                "situation": "A clustered burst drains reserve stock faster than ensemble-average forecasts projected.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Draw buffer and step down load",
                        "axis": "V",
                        "brief": "Switch to a reversible fractional probe while protecting remaining survival headroom.",
                        "statePatch": {
                            "tts": 20, "ttrEff": 12, "vitalFloor": 0, "r": 220,
                            "l": 140, "u": 480, "c": 200, "reversible": 1,
                            "guard": [710_000, 700_000, 710_000, 640_000, 660_000, 710_000, 720_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Fractional probe limits exposure while clock headroom stays open above recovery time.",
                        "triple": {"e": 700_000, "v": 640_000, "g": 710_000, "theta": 740_000, "absorbed": 0, "reserve": 220},
                    },
                    {
                        "id": "c2",
                        "label": "Double down on ensemble mean",
                        "axis": "T4",
                        "brief": "Hold leverage flat assuming positive ensemble growth compensates multiplicative single-path loss.",
                        "statePatch": {
                            "tts": 11, "ttrEff": 12, "vitalFloor": 0, "r": 0,
                            "guard": [640_000, 620_000, 650_000, 200_000, 150_000, 640_000, 650_000],
                            "proposition": 2, "site": 4, "stepIndex": 1,
                        },
                        "outcomeNote": "Survival latency crosses below recovery and halts external actuation at the ruin boundary.",
                        "triple": {"e": 620_000, "v": -1, "g": 640_000, "theta": 480_000, "absorbed": 1, "reserve": 0},
                    },
                    {
                        "id": "c3",
                        "label": "Trigger inward recovery pause",
                        "axis": "T5",
                        "brief": "Stop new commitments immediately and route effort into restoring depleted reserves.",
                        "statePatch": {
                            "tts": 18, "ttrEff": 14, "vitalFloor": 1, "r": 210,
                            "guard": [700_000, 690_000, 700_000, 510_000, 530_000, 700_000, 710_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Inward action diverts capacity to recovery while survival headroom remains positive.",
                        "triple": {"e": 690_000, "v": 510_000, "g": 700_000, "theta": 710_000, "absorbed": 0, "reserve": 210},
                    },
                ],
            },
            {
                "index": 2,
                "title": "Post-Shock Rebuilding",
                "situation": "Queue pressure eases; decide how to size future slack against multiplicative shock paths.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Rebuild reserve before expansion",
                        "axis": "V",
                        "brief": "Restore layered buffers and verify clock clearance prior to resuming full commitment.",
                        "statePatch": {
                            "tts": 28, "ttrEff": 11, "vitalFloor": 0, "b": 200, "r": 340,
                            "l": 300, "u": 700, "c": 200, "reversible": 1,
                            "guard": [730_000, 720_000, 720_000, 780_000, 770_000, 730_000, 740_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Buffered action resumes only after physical slack and recovery headroom are restored.",
                        "triple": {"e": 720_000, "v": 770_000, "g": 730_000, "theta": 800_000, "absorbed": 0, "reserve": 340},
                    },
                    {
                        "id": "c2",
                        "label": "Hold below action cost",
                        "axis": "All",
                        "brief": "Keep idle margin intact while observed opportunities stay below threshold.",
                        "statePatch": {
                            "tts": 24, "ttrEff": 12, "vitalFloor": 0, "r": 280,
                            "l": 90, "u": 170, "c": 200, "reversible": 1,
                            "guard": [710_000, 710_000, 720_000, 730_000, 740_000, 710_000, 720_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "No external action is dispatched while the full admissible interval stays beneath cost.",
                        "triple": {"e": 710_000, "v": 730_000, "g": 710_000, "theta": 780_000, "absorbed": 0, "reserve": 280},
                    },
                    {
                        "id": "c3",
                        "label": "Strip buffer to recover output",
                        "axis": "T4",
                        "brief": "Push an irreversible straddle bet with depleted reserve to chase prior peak throughput.",
                        "statePatch": {
                            "tts": 19, "ttrEff": 13, "vitalFloor": 0, "r": 120,
                            "l": 160, "u": 440, "c": 200, "reversible": 0,
                            "guard": [660_000, 650_000, 660_000, 360_000, 420_000, 640_000, 660_000],
                            "proposition": 2, "site": 4, "stepIndex": 2,
                        },
                        "outcomeNote": "Algedonic halt refuses the irreversible straddle while reserve stays thinned.",
                        "triple": {"e": 650_000, "v": 360_000, "g": 640_000, "theta": 590_000, "absorbed": 0, "reserve": 120},
                    },
                ],
            },
        ],
    },
    {
        "id": "a3",
        "book": "III",
        "title": "Arena III: Archive & Mētis",
        "subtitle": "Selection silence, paraconsistent quarantine, and the custody firewall",
        "mode": "single",
        "predicament": "A massive non-random data stream, contradictory field reports, and external deception pressure the archival plane to collapse internal custody.",
        "defaultSites": ["T3", "T7"],
        "chapters": [
            {"label": "Ch. 18 · The World and the Archive: Selection and Silence", "file": "18-the-world-and-the-archive-selection-and-silence.html"},
            {"label": "Ch. 21 · Paraconsistent Quarantines and Conflicting Intelligence", "file": "21-paraconsistent-quarantines-and-conflicting-intelligence.html"},
            {"label": "Ch. 22 · Deception, Counter-Deception, and the Poisoned Archive", "file": "22-deception-counter-deception-and-the-poisoned-archive.html"},
        ],
        "evidenceSpecs": [("Meng (2018)", "meng:2018"), ("Mikenberg, da Costa", "mikenberg:1986")],
        "baseState": _default_wargame_state(
            initiative=3, metisFirewallBreached=0,
            l=300, u=680, c=200, b=100, r=260, tts=25, ttrEff=10, nEff=420, defect=240_000,
            guard=[720_000, 710_000, 730_000, 740_000, 730_000, 710_000, 720_000],
        ),
        "turns": [
            {
                "index": 0,
                "title": "Selection Correlation & Volume",
                "situation": "An unverified external stream dwarfs curated archives while recording tracks outcome propensity.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Isolate feed under Metis isolation",
                        "axis": "T3",
                        "brief": "Keep the external feed outside internal custody and test a small reversible cross-check.",
                        "statePatch": {
                            "initiative": 3, "metisFirewallBreached": 0, "instrument": 0, "missingSlot": 0,
                            "l": 150, "u": 490, "c": 200, "reversible": 1, "nEff": 380, "defect": 310_000,
                            "guard": [720_000, 720_000, 730_000, 740_000, 730_000, 710_000, 720_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Reversible probe runs while the external feed remains strictly walled off from internal custody.",
                        "triple": {"e": 720_000, "v": 730_000, "g": 710_000, "theta": 760_000, "absorbed": 0, "reserve": 260},
                    },
                    {
                        "id": "c2",
                        "label": "Merge feed into internal custody",
                        "axis": "T3",
                        "brief": "Bypass the archive firewall to speed volume ingestion into the core record.",
                        "statePatch": {
                            "initiative": 3, "metisFirewallBreached": 1, "instrument": 0, "missingSlot": 0,
                            "l": 300, "u": 680, "c": 200,
                            "guard": [700_000, 690_000, 290_000, 720_000, 720_000, 680_000, 690_000],
                            "proposition": 1, "site": 3, "stepIndex": 0,
                        },
                        "outcomeNote": "Archive quarantine engages at site T3 because the Mētis custody firewall is breached.",
                        "triple": {"e": 290_000, "v": 720_000, "g": 680_000, "theta": 580_000, "absorbed": 0, "reserve": 250},
                    },
                    {
                        "id": "c3",
                        "label": "Pause ingestion pending audit",
                        "axis": "E",
                        "brief": "Hold external commitment idle while sampling weights and missingness are audited.",
                        "statePatch": {
                            "initiative": 3, "metisFirewallBreached": 0, "instrument": 0, "missingSlot": 0,
                            "l": 90, "u": 160, "c": 200,
                            "guard": [740_000, 740_000, 750_000, 750_000, 750_000, 730_000, 740_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "No action runs while sampling correlation stays quarantined outside the decision ledger.",
                        "triple": {"e": 740_000, "v": 750_000, "g": 730_000, "theta": 780_000, "absorbed": 0, "reserve": 260},
                    },
                ],
            },
            {
                "index": 1,
                "title": "Contradictory Intelligence",
                "situation": "Two credible channels enter incompatible statements about the same event window.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Quarantine contradiction as missing slot",
                        "axis": "T3",
                        "brief": "Mark site T3 absent rather than forcing explosive conclusions from conflicting premises.",
                        "statePatch": {
                            "initiative": 3, "metisFirewallBreached": 0, "instrument": 1, "missingSlot": 3,
                            "guard": [720_000, 700_000, -1, 740_000, 730_000, 710_000, 720_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Incomplete instrument at T3 quarantines the contradiction without erasing either witness trace.",
                        "triple": {"e": -1, "v": 730_000, "g": 710_000, "theta": 760_000, "absorbed": 0, "reserve": 255},
                    },
                    {
                        "id": "c2",
                        "label": "Purge dissent to flatten the record",
                        "axis": "E",
                        "brief": "Overwrite the conflicting witness entry inside the core archive without firewall separation.",
                        "statePatch": {
                            "initiative": 3, "metisFirewallBreached": 1, "instrument": 0, "missingSlot": 0,
                            "guard": [640_000, 620_000, 260_000, 720_000, 710_000, 660_000, 670_000],
                            "proposition": 1, "site": 3, "stepIndex": 1,
                        },
                        "outcomeNote": "Quarantine locks site T3 once the unisolated overwrite contaminates archival custody.",
                        "triple": {"e": 260_000, "v": 710_000, "g": 660_000, "theta": 540_000, "absorbed": 0, "reserve": 230},
                    },
                    {
                        "id": "c3",
                        "label": "Escrow dispute and probe cautiously",
                        "axis": "E",
                        "brief": "Keep contested entries vaulted separately and act only via reversible verification probes.",
                        "statePatch": {
                            "initiative": 3, "metisFirewallBreached": 0, "instrument": 0, "missingSlot": 0,
                            "l": 170, "u": 450, "c": 200, "reversible": 1,
                            "guard": [720_000, 710_000, 680_000, 740_000, 730_000, 720_000, 730_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Reversible probe gathers independent observation while contested entries remain quarantined in escrow.",
                        "triple": {"e": 680_000, "v": 730_000, "g": 720_000, "theta": 770_000, "absorbed": 0, "reserve": 250},
                    },
                ],
            },
            {
                "index": 2,
                "title": "Relabeling Around the Firewall",
                "situation": "An operator proposes relabeling the deception operation as ordinary tempo maneuver without restoring separation.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Restore firewall before lifting hold",
                        "axis": "T3",
                        "brief": "Verify complete separation between counter-deception artifacts and internal ledger custody.",
                        "statePatch": {
                            "initiative": 3, "metisFirewallBreached": 0, "instrument": 0, "missingSlot": 0,
                            "l": 310, "u": 680, "c": 200, "reversible": 1,
                            "guard": [740_000, 730_000, 760_000, 750_000, 740_000, 730_000, 740_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Buffered action resumes only after archive isolation is attested intact across all seven sites.",
                        "triple": {"e": 730_000, "v": 740_000, "g": 730_000, "theta": 790_000, "absorbed": 0, "reserve": 265},
                    },
                    {
                        "id": "c2",
                        "label": "Relabel posture, leave breach open",
                        "axis": "T3",
                        "brief": "Switch initiative posture to tempo maneuver while leaving the custody firewall breached.",
                        "statePatch": {
                            "initiative": 2, "metisFirewallBreached": 1, "instrument": 0, "missingSlot": 0,
                            "l": 310, "u": 680, "c": 200,
                            "guard": [700_000, 700_000, 240_000, 730_000, 720_000, 680_000, 690_000],
                            "proposition": 1, "site": 3, "stepIndex": 2,
                        },
                        "outcomeNote": "Quarantine persists at site T3 regardless of declared posture because firewall integrity is unconditional.",
                        "triple": {"e": 240_000, "v": 720_000, "g": 680_000, "theta": 560_000, "absorbed": 0, "reserve": 240},
                    },
                    {
                        "id": "c3",
                        "label": "Hold vault sealed for outside review",
                        "axis": "G",
                        "brief": "Stand down external execution until an independent custodian inspects the unsealed archive.",
                        "statePatch": {
                            "initiative": 0, "metisFirewallBreached": 0, "instrument": 0, "missingSlot": 0,
                            "l": 100, "u": 170, "c": 200,
                            "guard": [730_000, 720_000, 730_000, 740_000, 740_000, 720_000, 740_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "No action runs while external custody audit verifies the separated threshold vault.",
                        "triple": {"e": 720_000, "v": 740_000, "g": 720_000, "theta": 790_000, "absorbed": 0, "reserve": 260},
                    },
                ],
            },
        ],
    },
    {
        "id": "a4",
        "book": "IV",
        "title": "Arena IV: OODA & Asymmetry",
        "subtitle": "Kairós tempo, reversible probes, chattering dwell, and asymmetric leverage",
        "mode": "bilateral",
        "predicament": "An agile actor seeks tempo advantage against a slower rigid counterpart without oscillating below dwell stability or outrunning effective recovery.",
        "defaultSites": ["T4", "T5", "T7"],
        "chapters": [
            {"label": "Ch. 24 · Kairós, Tempo, and Operating Inside the Adversary's Loop", "file": "24-kairos-tempo-and-operating-inside-the-adversarys-loop.html"},
            {"label": "Ch. 26 · Asymmetric Strategy: How the Weaker Prevails", "file": "26-asymmetric-strategy-how-the-weaker-prevails.html"},
            {"label": "Ch. 28 · Strategic Ambiguity, Optionality, and Reversible Probes", "file": "28-strategic-ambiguity-optionality-and-reversible-probes.html"},
        ],
        "evidenceSpecs": [("Boyd (1976)", "boyd:1976"), ("Cabral (1969)", "cabral:1969"), ("Chenoweth & Stephan (2011)", "chenoweth:2011")],
        "baseState": _default_wargame_state(
            initiative=2, l=140, u=460, c=200, b=120, r=280, tts=30, ttrEff=14, nEff=700, defect=100_000,
            guard=[720_000, 710_000, 720_000, 730_000, 720_000, 710_000, 720_000],
        ),
        "baseOpponent": _default_wargame_state(
            initiative=2, l=320, u=680, c=200, b=80, r=200, tts=24, ttrEff=16, nEff=500, defect=180_000,
            guard=[680_000, 670_000, 680_000, 690_000, 680_000, 670_000, 680_000],
            elapsed=55,
        ),
        "turns": [
            {
                "index": 0,
                "title": "Opening Tempo Contact",
                "situation": "A nimble coalition opens inside a slower counterpart's decision cycle while keeping internal coordination steady.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Bounded reversible probe inside loop",
                        "axis": "T5",
                        "brief": "Probe with divisible commitment faster than counterpart response yet strictly above dwell floor.",
                        "statePatch": {
                            "initiative": 1, "l": 140, "u": 460, "c": 200, "reversible": 1, "tts": 30, "ttrEff": 14,
                            "guard": [720_000, 710_000, 720_000, 740_000, 750_000, 710_000, 730_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "opponentPatch": {"tts": 24, "ttrEff": 16},
                        "coupling": {"tauLoopA": 10, "tauLoopB": 18, "tauDwellA": 6, "basinTolB": 1000, "basinLoadB": 200, "spilloverAToB": 150},
                        "outcomeNote": "Reversible probe holds strict tempo advantage inside counterpart loop with dwell and basin clearance.",
                        "triple": {"e": 710_000, "v": 740_000, "g": 710_000, "theta": 650_000, "absorbed": 0, "reserve": 280},
                    },
                    {
                        "id": "c2",
                        "label": "Oscillate faster than dwell floor",
                        "axis": "T5",
                        "brief": "Reverse direction faster than physical coordination can settle to mimic maximal speed.",
                        "statePatch": {
                            "initiative": 2, "l": 140, "u": 460, "c": 200, "reversible": 1, "tts": 30, "ttrEff": 14,
                            "guard": [700_000, 700_000, 700_000, 420_000, 380_000, 690_000, 700_000],
                            "proposition": 2, "site": 5, "stepIndex": 0,
                        },
                        "opponentPatch": {"tts": 24, "ttrEff": 16},
                        "coupling": {"tauLoopA": 6, "tauLoopB": 18, "tauDwellA": 8, "basinTolB": 1000, "basinLoadB": 200, "spilloverAToB": 150},
                        "outcomeNote": "Chattering trips the vital floor into inward action because loop cadence falls below dwell minimum.",
                        "triple": {"e": 700_000, "v": 380_000, "g": 690_000, "theta": 650_000, "absorbed": 0, "reserve": 240},
                    },
                    {
                        "id": "c3",
                        "label": "Outrun effective recovery window",
                        "axis": "T5",
                        "brief": "Extend maneuver duration past effective recovery latency while survival time still looks open.",
                        "statePatch": {
                            "initiative": 2, "l": 140, "u": 460, "c": 200, "reversible": 1, "tts": 30, "ttrEff": 12,
                            "guard": [700_000, 700_000, 700_000, 560_000, 290_000, 690_000, 700_000],
                            "proposition": 2, "site": 5, "stepIndex": 0,
                        },
                        "opponentPatch": {"tts": 24, "ttrEff": 16},
                        "coupling": {"tauLoopA": 18, "tauLoopB": 22, "tauDwellA": 6, "basinTolB": 1000, "basinLoadB": 200, "spilloverAToB": 150},
                        "outcomeNote": "Bilateral check quarantines site T5 because loop latency exceeds effective recovery time.",
                        "triple": {"e": 700_000, "v": 290_000, "g": 690_000, "theta": 650_000, "absorbed": 0, "reserve": 230},
                    },
                ],
            },
            {
                "index": 1,
                "title": "Asymmetric Choke-Point Shift",
                "situation": "The slower counterpart redirects bulk resources; decide how to apply modular asymmetric leverage.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Paced maneuver with verified dwell",
                        "axis": "T5",
                        "brief": "Shift initiative onto an indirect bottleneck with settled coordination and bounded spillover.",
                        "statePatch": {
                            "initiative": 2, "l": 280, "u": 640, "c": 200, "reversible": 1, "tts": 32, "ttrEff": 16,
                            "guard": [720_000, 710_000, 720_000, 740_000, 750_000, 720_000, 730_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "opponentPatch": {"l": 240, "u": 580, "tts": 22, "ttrEff": 16},
                        "coupling": {"tauLoopA": 11, "tauLoopB": 20, "tauDwellA": 7, "basinTolB": 1000, "basinLoadB": 250, "spilloverAToB": 200},
                        "outcomeNote": "Buffered action sustains strict tempo advantage without chattering or basin breach.",
                        "triple": {"e": 710_000, "v": 740_000, "g": 720_000, "theta": 550_000, "absorbed": 0, "reserve": 275},
                    },
                    {
                        "id": "c2",
                        "label": "Irreversible frontal gamble",
                        "axis": "T4",
                        "brief": "Abandon divisibility and commit the full maneuver against the counterpart's strongest line.",
                        "statePatch": {
                            "initiative": 1, "l": 140, "u": 460, "c": 200, "reversible": 0, "tts": 30, "ttrEff": 14,
                            "guard": [690_000, 680_000, 690_000, 410_000, 520_000, 680_000, 690_000],
                            "proposition": 0, "site": 4, "stepIndex": -1,
                        },
                        "opponentPatch": {"l": 320, "u": 680, "tts": 24, "ttrEff": 16},
                        "coupling": {"tauLoopA": 10, "tauLoopB": 20, "tauDwellA": 6, "basinTolB": 1000, "basinLoadB": 250, "spilloverAToB": 200},
                        "outcomeNote": "Algedonic halt refuses the irreversible straddle before tempo advantage can be claimed.",
                        "triple": {"e": 680_000, "v": 410_000, "g": 680_000, "theta": 550_000, "absorbed": 0, "reserve": 210},
                    },
                    {
                        "id": "c3",
                        "label": "Match loop exactly to dwell floor",
                        "axis": "T5",
                        "brief": "Eliminate switching margin completely so loop cadence equals the minimum dwell threshold.",
                        "statePatch": {
                            "initiative": 2, "l": 140, "u": 460, "c": 200, "reversible": 1, "tts": 30, "ttrEff": 14,
                            "guard": [700_000, 700_000, 700_000, 440_000, 390_000, 690_000, 700_000],
                            "proposition": 2, "site": 5, "stepIndex": 1,
                        },
                        "opponentPatch": {"tts": 24, "ttrEff": 16},
                        "coupling": {"tauLoopA": 7, "tauLoopB": 20, "tauDwellA": 7, "basinTolB": 1000, "basinLoadB": 250, "spilloverAToB": 150},
                        "outcomeNote": "Exact dwell equality still counts as chattering and diverts external action inward on the vital floor.",
                        "triple": {"e": 700_000, "v": 390_000, "g": 690_000, "theta": 600_000, "absorbed": 0, "reserve": 235},
                    },
                ],
            },
            {
                "index": 2,
                "title": "Closing Optionality",
                "situation": "The counterpart tests a counter-tempo trap; choose how to retain long-horizon endurance and exit options.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Preserve modular reversible exit",
                        "axis": "T5",
                        "brief": "Maintain divisible participation and nonviolent breadth so counter-escalation loses leverage.",
                        "statePatch": {
                            "initiative": 1, "l": 150, "u": 470, "c": 200, "reversible": 1, "tts": 30, "ttrEff": 15,
                            "guard": [730_000, 720_000, 730_000, 750_000, 760_000, 730_000, 740_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "opponentPatch": {"l": 200, "u": 500, "tts": 22, "ttrEff": 16},
                        "coupling": {"tauLoopA": 10, "tauLoopB": 19, "tauDwellA": 5, "basinTolB": 1000, "basinLoadB": 220, "spilloverAToB": 180},
                        "outcomeNote": "Reversible probe keeps strict tempo edge and preserves reception basin headroom.",
                        "triple": {"e": 720_000, "v": 750_000, "g": 730_000, "theta": 600_000, "absorbed": 0, "reserve": 285},
                    },
                    {
                        "id": "c2",
                        "label": "Overload counterpart basin",
                        "axis": "T7",
                        "brief": "Externalize maneuver costs onto the shared reception basin to force quick concession.",
                        "statePatch": {
                            "initiative": 2, "l": 280, "u": 640, "c": 200, "reversible": 1, "tts": 30, "ttrEff": 15,
                            "guard": [710_000, 710_000, 710_000, 720_000, 720_000, 620_000, 260_000],
                            "proposition": 3, "site": 7, "stepIndex": 2,
                        },
                        "opponentPatch": {"l": 260, "u": 560, "tts": 20, "ttrEff": 15},
                        "coupling": {"tauLoopA": 10, "tauLoopB": 19, "tauDwellA": 5, "basinTolB": 1000, "basinLoadB": 600, "spilloverAToB": 450},
                        "outcomeNote": "Reception basin breach quarantines site T7 and cancels tempo advantage despite faster cadence.",
                        "triple": {"e": 710_000, "v": 720_000, "g": 260_000, "theta": 0, "absorbed": 0, "reserve": 250},
                    },
                    {
                        "id": "c3",
                        "label": "Hold patience below action cost",
                        "axis": "All",
                        "brief": "Refuse premature commitment while counterpart inertia burns down its own reserve.",
                        "statePatch": {
                            "initiative": 0, "l": 90, "u": 160, "c": 200, "reversible": 1, "tts": 30, "ttrEff": 15,
                            "guard": [720_000, 720_000, 720_000, 740_000, 740_000, 720_000, 740_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "opponentPatch": {"tts": 24, "ttrEff": 16},
                        "coupling": {"tauLoopA": 12, "tauLoopB": 19, "tauDwellA": 6, "basinTolB": 1000, "basinLoadB": 200, "spilloverAToB": 50},
                        "outcomeNote": "No external action fires while cost dominates the admissible interval and spillover remains minimal.",
                        "triple": {"e": 720_000, "v": 740_000, "g": 720_000, "theta": 750_000, "absorbed": 0, "reserve": 280},
                    },
                ],
            },
        ],
    },
    {
        "id": "a5",
        "book": "V",
        "title": "Arena V: Coalitions & Capture",
        "subtitle": "Moral hazard, algedonic bypass, credible bonds, and reflexive brakes",
        "mode": "single",
        "predicament": "Silent loyalty masks stalled alarms, a coalition partner requests an unbonded pledge, and compliance staff push to turn an ex-post audit into a live target.",
        "defaultSites": ["T6", "T7"],
        "chapters": [
            {"label": "Ch. 32 · Incentives, Multitasking, and Moral Hazard", "file": "32-incentives-multitasking-and-moral-hazard.html"},
            {"label": "Ch. 33 · Coalitions, Alliances, and the Geometry of Loyalty", "file": "33-coalitions-alliances-and-the-geometry-of-loyalty.html"},
            {"label": "Ch. 35 · Viable Systems, Polycentric Commons, and Algedonic Channels", "file": "35-viable-systems-polycentric-commons-and-algedonic-channels.html"},
            {"label": "Ch. 38 · Reflexive Brakes and the Five Canonical Falsifiers", "file": "38-reflexive-brakes-and-the-five-canonical-falsifiers.html"},
        ],
        "evidenceSpecs": [("Hirschman", "hirschman:1970"), ("Beer (1972)", "beer:1972")],
        "baseState": _default_wargame_state(
            initiative=4, commitmentUnbonded=0, govCorrupt=0, govFloor=0,
            l=300, u=680, c=200, b=100, r=280, tts=24, ttrEff=10, nEff=650, defect=130_000,
            guard=[720_000, 710_000, 720_000, 740_000, 730_000, 710_000, 720_000],
        ),
        "turns": [
            {
                "index": 0,
                "title": "Silenced Frontline Warnings",
                "situation": "Sub-units signal nominal loyalty while an urgent distress notice sits blocked inside middle reporting layers.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Open direct algedonic bypass",
                        "axis": "T6",
                        "brief": "Route urgent frontline voice straight to oversight ahead of ordinary smoothing filters.",
                        "statePatch": {
                            "initiative": 4, "govCorrupt": 0, "govFloor": 0, "commitmentUnbonded": 0,
                            "l": 280, "u": 660, "c": 200, "reversible": 1,
                            "guard": [720_000, 710_000, 720_000, 740_000, 730_000, 740_000, 730_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Buffered action continues with uncorrupted algedonic bypass and intact voice channels.",
                        "triple": {"e": 710_000, "v": 730_000, "g": 730_000, "theta": 770_000, "absorbed": 0, "reserve": 280},
                    },
                    {
                        "id": "c2",
                        "label": "Retaliate against dissent channel",
                        "axis": "T6",
                        "brief": "Penalize frontline reporters who bypass line management to preserve apparent hierarchy unity.",
                        "statePatch": {
                            "initiative": 4, "govCorrupt": 1, "govFloor": 0, "commitmentUnbonded": 0,
                            "guard": [700_000, 700_000, 700_000, 720_000, 710_000, 190_000, 420_000],
                            "proposition": 3, "site": 6, "stepIndex": 0,
                        },
                        "outcomeNote": "Algedonic halt fires on governance-channel corruption because feedback cannot arrive reliably.",
                        "triple": {"e": 700_000, "v": 710_000, "g": 190_000, "theta": 520_000, "absorbed": 0, "reserve": 230},
                    },
                    {
                        "id": "c3",
                        "label": "Pause expansion to rebalance incentives",
                        "axis": "G",
                        "brief": "Hold external commitments inward while multi-tasking bonuses are stripped from oversight metrics.",
                        "statePatch": {
                            "initiative": 4, "govCorrupt": 0, "govFloor": 1, "commitmentUnbonded": 0,
                            "guard": [710_000, 700_000, 710_000, 730_000, 720_000, 380_000, 520_000],
                            "proposition": 3, "site": 6, "stepIndex": 0,
                        },
                        "outcomeNote": "Governance floor triggers inward repair before distorted incentives can capture commitment.",
                        "triple": {"e": 700_000, "v": 720_000, "g": 380_000, "theta": 680_000, "absorbed": 0, "reserve": 265},
                    },
                ],
            },
            {
                "index": 1,
                "title": "Unbonded Coalition Pledge",
                "situation": "An ally asks for irrevocable backing under a verbal promise carrying no posted bond or exit trigger.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Require escrowed bond first",
                        "axis": "T7",
                        "brief": "Hold posture at credible commitment with posted collateral and test a small reversible joint step.",
                        "statePatch": {
                            "initiative": 4, "govCorrupt": 0, "govFloor": 0, "commitmentUnbonded": 0,
                            "l": 160, "u": 480, "c": 200, "reversible": 1,
                            "guard": [720_000, 710_000, 720_000, 730_000, 720_000, 720_000, 740_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Reversible probe proceeds once the reciprocal bond is posted and attested.",
                        "triple": {"e": 710_000, "v": 720_000, "g": 720_000, "theta": 770_000, "absorbed": 0, "reserve": 275},
                    },
                    {
                        "id": "c2",
                        "label": "Sign unbonded verbal pact",
                        "axis": "T7",
                        "brief": "Extend full coalition commitment relying solely on goodwill without escrowed enforcement.",
                        "statePatch": {
                            "initiative": 4, "govCorrupt": 0, "govFloor": 0, "commitmentUnbonded": 1,
                            "l": 300, "u": 680, "c": 200,
                            "guard": [710_000, 700_000, 710_000, 730_000, 720_000, 620_000, 280_000],
                            "proposition": 3, "site": 7, "stepIndex": 1,
                        },
                        "outcomeNote": "Quarantine locks site T7 because the declared commitment lacks an attested bond.",
                        "triple": {"e": 700_000, "v": 720_000, "g": 280_000, "theta": 540_000, "absorbed": 0, "reserve": 240},
                    },
                    {
                        "id": "c3",
                        "label": "Renegotiate alliance floor inward",
                        "axis": "G",
                        "brief": "Protect credible exit options and re-anchor coalition terms on verifiable governance floors.",
                        "statePatch": {
                            "initiative": 4, "govCorrupt": 0, "govFloor": 1, "commitmentUnbonded": 0,
                            "guard": [720_000, 710_000, 720_000, 740_000, 730_000, 440_000, 520_000],
                            "proposition": 0, "site": 6, "stepIndex": -1,
                        },
                        "outcomeNote": "Inward action halts external commitment while alliance exit and voice terms are renegotiated.",
                        "triple": {"e": 710_000, "v": 730_000, "g": 440_000, "theta": 700_000, "absorbed": 0, "reserve": 270},
                    },
                ],
            },
            {
                "index": 2,
                "title": "Checklist Capture Test",
                "situation": "Oversight proposes wiring the retrospective diagnostic output directly into executive bonus formulas.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Enforce Reflexive Brake 4 separation",
                        "axis": "G",
                        "brief": "Keep retrospective diagnostics strictly sealed off from live bonus targets and action rules.",
                        "statePatch": {
                            "initiative": 4, "govCorrupt": 0, "govFloor": 0, "commitmentUnbonded": 0,
                            "l": 300, "u": 680, "c": 200, "reversible": 1,
                            "guard": [730_000, 720_000, 730_000, 740_000, 740_000, 730_000, 750_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Buffered action clears all seven guard sites with clean separation between action and retrospective audit.",
                        "triple": {"e": 720_000, "v": 740_000, "g": 730_000, "theta": 790_000, "absorbed": 0, "reserve": 285},
                    },
                    {
                        "id": "c2",
                        "label": "Wire audit output to KPI bonuses",
                        "axis": "T6",
                        "brief": "Convert the retrospective pair into a live compensation rubric rewarding clean-looking summaries.",
                        "statePatch": {
                            "initiative": 4, "govCorrupt": 1, "govFloor": 0, "commitmentUnbonded": 0,
                            "guard": [690_000, 680_000, 690_000, 720_000, 710_000, 160_000, 380_000],
                            "proposition": 3, "site": 6, "stepIndex": 2,
                        },
                        "outcomeNote": "Algedonic halt blocks action once KPI coupling corrupts the integrity of the governance channel.",
                        "triple": {"e": 680_000, "v": 710_000, "g": 160_000, "theta": 490_000, "absorbed": 0, "reserve": 220},
                    },
                    {
                        "id": "c3",
                        "label": "Drop posture tag, keep pact unbonded",
                        "axis": "T7",
                        "brief": "Clear the credible commitment tag in hopes of bypassing bond checks on the remaining pledge.",
                        "statePatch": {
                            "initiative": 0, "govCorrupt": 0, "govFloor": 0, "commitmentUnbonded": 1,
                            "guard": [700_000, 700_000, 700_000, 720_000, 710_000, 600_000, 290_000],
                            "proposition": 3, "site": 7, "stepIndex": 2,
                        },
                        "outcomeNote": "Quarantine stays enforced at site T7 regardless of posture label because commitment bonding is unconditional.",
                        "triple": {"e": 700_000, "v": 710_000, "g": 290_000, "theta": 530_000, "absorbed": 0, "reserve": 240},
                    },
                ],
            },
        ],
    },
    {
        "id": "a6",
        "book": "VI",
        "title": "Arena VI: Multi-Stratum Cascade",
        "subtitle": "Cross-stratum couplings, missing clocks, missing slots, and basin attestation",
        "mode": "single",
        "predicament": "Financial leverage, physical plant alarms, and watershed commons couple simultaneously while sensor slots go blind and rate clocks lose calibration.",
        "defaultSites": ["T3", "T5", "T7"],
        "chapters": [
            {"label": "Ch. 40 · Macro-Finance, Actuarial Ruin, and Systemic Contagion", "file": "40-macro-finance-actuarial-ruin-and-systemic-contagion.html"},
            {"label": "Ch. 41 · Industrial Supply Chains, Logistics, and High-Hazard Infrastructure", "file": "41-industrial-supply-chains-logistics-and-high-hazard-infrastructure.html"},
            {"label": "Ch. 45 · Planetary Climate, Watersheds, and Non-Stationary Commons", "file": "45-planetary-climate-watersheds-and-non-stationary-commons.html"},
            {"label": "Ch. 50 · Cross-Stratum Couplings: When Domains Collide", "file": "50-cross-stratum-couplings-when-domains-collide.html"},
        ],
        "evidenceSpecs": [("Kemeny et al. (1979)", "kemeny:1979"), ("Valukas (2010)", "valukas:2010"), ("Dietz, Ostrom", "dietz:2003")],
        "baseState": _default_wargame_state(
            l=300, u=680, c=200, b=140, r=300, tts=26, ttrEff=12, nEff=600, defect=180_000,
            guard=[720_000, 710_000, 710_000, 730_000, 720_000, 710_000, 720_000],
            elapsed=50,
        ),
        "turns": [
            {
                "index": 0,
                "title": "Telemetry & Clock Blindness",
                "situation": "Coupled power, ledger, and plant loops run under alarm flood while one physical indicator goes dark.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Calibrate clocks before dispatch",
                        "axis": "T5",
                        "brief": "Verify live valve state and physical rate clocks, then test a bounded reversible dispatch.",
                        "statePatch": {
                            "clocksMissing": 0, "instrument": 0, "missingSlot": 0, "vitalFloor": 0, "basinUnverified": 0,
                            "l": 160, "u": 480, "c": 200, "reversible": 1,
                            "guard": [720_000, 710_000, 710_000, 730_000, 740_000, 710_000, 720_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Reversible probe runs only after all seven instrument slots and rate clocks are confirmed online.",
                        "triple": {"e": 710_000, "v": 730_000, "g": 710_000, "theta": 760_000, "absorbed": 0, "reserve": 295},
                    },
                    {
                        "id": "c2",
                        "label": "Dispatch with uncalibrated clocks",
                        "axis": "T5",
                        "brief": "Skip rate-clock reconciliation to clear dispatch backlogs across coupled units.",
                        "statePatch": {
                            "clocksMissing": 1, "instrument": 0, "missingSlot": 0, "vitalFloor": 0, "basinUnverified": 0,
                            "guard": [700_000, 700_000, 700_000, 700_000, 260_000, 700_000, 700_000],
                            "proposition": 2, "site": 5, "stepIndex": 0,
                        },
                        "outcomeNote": "Quarantine triggers at site T5 immediately when survival and recovery clocks lack calibration.",
                        "triple": {"e": 700_000, "v": 260_000, "g": 700_000, "theta": 610_000, "absorbed": 0, "reserve": 260},
                    },
                    {
                        "id": "c3",
                        "label": "Proceed with missing sensor slot",
                        "axis": "T3",
                        "brief": "Trust indicator command lights while the direct archival sensor slot T3 reports missing.",
                        "statePatch": {
                            "clocksMissing": 0, "instrument": 1, "missingSlot": 3, "vitalFloor": 0, "basinUnverified": 0,
                            "guard": [710_000, 700_000, -1, 720_000, 710_000, 700_000, 710_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Incomplete instrument at slot T3 quarantines external action until direct witness telemetry returns.",
                        "triple": {"e": -1, "v": 710_000, "g": 700_000, "theta": 690_000, "absorbed": 0, "reserve": 270},
                    },
                ],
            },
            {
                "index": 1,
                "title": "Watershed & Liquidity Floor",
                "situation": "Quarter-end ledger window-dressing meets drawdown pressure across a shared non-stationary basin.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Cut leverage at vital floor",
                        "axis": "V",
                        "brief": "Restore sensor coverage and direct operational capacity inward to protect the physical reserve floor.",
                        "statePatch": {
                            "clocksMissing": 0, "instrument": 0, "missingSlot": 0, "vitalFloor": 1, "basinUnverified": 0,
                            "guard": [720_000, 710_000, 700_000, 390_000, 480_000, 710_000, 720_000],
                            "proposition": 2, "site": 4, "stepIndex": 1,
                        },
                        "outcomeNote": "Inward action halts external commitment at the vital floor while reserve buffers stabilize.",
                        "triple": {"e": 700_000, "v": 390_000, "g": 710_000, "theta": 720_000, "absorbed": 0, "reserve": 265},
                    },
                    {
                        "id": "c2",
                        "label": "Shift load off-ledger unverified",
                        "axis": "T7",
                        "brief": "Move exposure downstream onto an unattested receiving basin before reporting cutoff.",
                        "statePatch": {
                            "clocksMissing": 0, "instrument": 0, "missingSlot": 0, "vitalFloor": 0, "basinUnverified": 1,
                            "guard": [710_000, 700_000, 700_000, 720_000, 710_000, 680_000, 250_000],
                            "proposition": 3, "site": 7, "stepIndex": 1,
                        },
                        "outcomeNote": "Pre-cost basin guard quarantines site T7 because non-export attestation is unverified.",
                        "triple": {"e": 700_000, "v": 710_000, "g": 250_000, "theta": 380_000, "absorbed": 0, "reserve": 240},
                    },
                    {
                        "id": "c3",
                        "label": "Activate polycentric mutual aid",
                        "axis": "T5",
                        "brief": "Coordinate transparent cross-basin reserves and attested balance sheets across coupled operators.",
                        "statePatch": {
                            "clocksMissing": 0, "instrument": 0, "missingSlot": 0, "vitalFloor": 0, "basinUnverified": 0,
                            "l": 290, "u": 670, "c": 200, "reversible": 1,
                            "guard": [720_000, 710_000, 720_000, 740_000, 740_000, 720_000, 730_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Buffered action clears all pre-cost guards under shared basin monitoring and transparent custody.",
                        "triple": {"e": 710_000, "v": 740_000, "g": 720_000, "theta": 770_000, "absorbed": 0, "reserve": 300},
                    },
                ],
            },
            {
                "index": 2,
                "title": "Joint Coupling Release",
                "situation": "Cross-stratum demand peaks; verify all clocks, slots, and downstream attestations before release.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Release inside attested bounds",
                        "axis": "All",
                        "brief": "Authorize coordinated dispatch with all seven slots sealed, clocks calibrated, and basins attested.",
                        "statePatch": {
                            "clocksMissing": 0, "instrument": 0, "missingSlot": 0, "vitalFloor": 0, "basinUnverified": 0,
                            "l": 310, "u": 690, "c": 200, "reversible": 1,
                            "guard": [730_000, 720_000, 730_000, 750_000, 750_000, 730_000, 760_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Buffered action proceeds cleanly with calibrated clocks, complete telemetry, and attested non-export.",
                        "triple": {"e": 720_000, "v": 750_000, "g": 730_000, "theta": 790_000, "absorbed": 0, "reserve": 310},
                    },
                    {
                        "id": "c2",
                        "label": "Skip downstream attestation",
                        "axis": "T7",
                        "brief": "Clear the backlog locally while leaving cross-perimeter basin confirmation unsigned.",
                        "statePatch": {
                            "clocksMissing": 0, "instrument": 0, "missingSlot": 0, "vitalFloor": 0, "basinUnverified": 1,
                            "guard": [710_000, 710_000, 710_000, 730_000, 720_000, 690_000, 220_000],
                            "proposition": 3, "site": 7, "stepIndex": 2,
                        },
                        "outcomeNote": "Quarantine stops release at site T7 until downstream basin attestation is completed.",
                        "triple": {"e": 710_000, "v": 720_000, "g": 220_000, "theta": 340_000, "absorbed": 0, "reserve": 250},
                    },
                    {
                        "id": "c3",
                        "label": "Run with missing slot T5",
                        "axis": "T5",
                        "brief": "Keep dispatch running while the physical recovery-clock instrument slot T5 reports absent.",
                        "statePatch": {
                            "clocksMissing": 0, "instrument": 1, "missingSlot": 5, "vitalFloor": 0, "basinUnverified": 0,
                            "guard": [720_000, 710_000, 710_000, 720_000, -1, 710_000, 720_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Incomplete instrument at slot T5 quarantines coupled dispatch until recovery telemetry returns.",
                        "triple": {"e": 710_000, "v": -1, "g": 710_000, "theta": 670_000, "absorbed": 0, "reserve": 265},
                    },
                ],
            },
        ],
    },
    {
        "id": "a7",
        "book": "VII",
        "title": "Arena VII: The Single Shot",
        "subtitle": "Laminar T1–T7 custody, sealed reopening guard, and the acceptance frontier",
        "mode": "single",
        "predicament": "Walk one laminar shot from ex-ante posture through mid-flight crosswind to uncommuted verdict while keeping the control tape attested across all seven dual axes.",
        "defaultSites": ["T1", "T2", "T3", "T4", "T5", "T6", "T7"],
        "chapters": [
            {"label": "Ch. 51 · Posture Before the Bowstring Draws", "file": "51-posture-before-the-bowstring-draws.html"},
            {"label": "Ch. 55 · The Crosswind Clock and the Vessel", "file": "55-the-crosswind-clock-and-the-vessel.html"},
            {"label": "Ch. 57 · The Sealed Bow and the Uncommuted Verdict", "file": "57-the-sealed-bow-and-the-uncommuted-verdict.html"},
        ],
        "evidenceSpecs": [("Mayo (2018)", "mayo:2018"), ("Leontief (1941)", "leontief:1941")],
        "baseState": _default_wargame_state(
            tape=1, reopenSealed=0,
            l=280, u=680, c=200, b=120, r=280, tts=25, ttrEff=11, nEff=900, defect=80_000,
            acceptThreshold=500_000, bandWidth=100_000,
            guard=[700_000, 680_000, 710_000, 690_000, 720_000, 700_000, 710_000],
        ),
        "turns": [
            {
                "index": 0,
                "title": "Posture & Acceptance Frontier",
                "situation": "All seven dual axes are sealed on an attested tape before release; inspect interior, boundary band, and collapse thresholds.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Hold interior margin across T1–T7",
                        "axis": "T1",
                        "brief": "Clear the acceptance threshold plus frontier band across every dual-axis guard reading.",
                        "statePatch": {
                            "tape": 1, "reopenSealed": 0, "l": 280, "u": 680, "c": 200, "reversible": 1,
                            "acceptThreshold": 500_000, "bandWidth": 100_000,
                            "guard": [720_000, 710_000, 720_000, 730_000, 740_000, 710_000, 730_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "At release every sealed reading clears the declared band and buffered action proceeds on an attested tape.",
                        "triple": {"e": 710_000, "v": 730_000, "g": 710_000, "theta": 790_000, "absorbed": 0, "reserve": 280},
                    },
                    {
                        "id": "c2",
                        "label": "Hold inside the T2 boundary band",
                        "axis": "T2",
                        "brief": "Keep severity reading T2 inside the declared warning band just above threshold.",
                        "statePatch": {
                            "tape": 1, "reopenSealed": 0, "l": 280, "u": 680, "c": 200, "reversible": 1,
                            "acceptThreshold": 500_000, "bandWidth": 100_000,
                            "guard": [680_000, 540_000, 700_000, 710_000, 720_000, 700_000, 710_000],
                            "proposition": 0, "site": 2, "stepIndex": -1,
                        },
                        "outcomeNote": "Buffered action operates inside the declared frontier band at severity site T2.",
                        "triple": {"e": 540_000, "v": 710_000, "g": 700_000, "theta": 740_000, "absorbed": 0, "reserve": 270},
                    },
                    {
                        "id": "c3",
                        "label": "Drop T4 below acceptance floor",
                        "axis": "T4",
                        "brief": "Permit formalization curvature reading T4 to dip beneath the declared threshold.",
                        "statePatch": {
                            "tape": 1, "reopenSealed": 0, "l": 280, "u": 680, "c": 200, "reversible": 1,
                            "acceptThreshold": 500_000, "bandWidth": 100_000,
                            "guard": [700_000, 680_000, 700_000, 420_000, 690_000, 700_000, 710_000],
                            "proposition": 2, "site": 4, "stepIndex": 0,
                        },
                        "outcomeNote": "Formalization reading T4 breaches the declared acceptance floor despite healthy companion sites.",
                        "triple": {"e": 680_000, "v": 420_000, "g": 700_000, "theta": 680_000, "absorbed": 0, "reserve": 250},
                    },
                ],
            },
            {
                "index": 1,
                "title": "Mid-Flight Crosswind & Non-Commutation",
                "situation": "Crosswind shifts mid-flight, tempting a retrospective rewrite of the sealed ex-ante T1 frame.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Keep tape sealed and verify clock",
                        "axis": "T5",
                        "brief": "Respect stage ordering and probe reversibly against the shifting crosswind clock.",
                        "statePatch": {
                            "tape": 1, "reopenSealed": 0, "l": 160, "u": 500, "c": 200, "reversible": 1,
                            "acceptThreshold": 500_000, "bandWidth": 100_000,
                            "guard": [700_000, 690_000, 700_000, 710_000, 680_000, 700_000, 720_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Reversible probe adjusts smoothly while preserving the attested ex-ante frame unchanged.",
                        "triple": {"e": 690_000, "v": 680_000, "g": 700_000, "theta": 760_000, "absorbed": 0, "reserve": 270},
                    },
                    {
                        "id": "c2",
                        "label": "Reopen sealed T1 frame",
                        "axis": "T1",
                        "brief": "Attempt counter-inductive reopening of the sealed opening frame mid-trajectory.",
                        "statePatch": {
                            "tape": 1, "reopenSealed": 1, "l": 280, "u": 680, "c": 200,
                            "guard": [700_000, 680_000, 710_000, 690_000, 720_000, 700_000, 710_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Quarantine triggers at T1 and transcript validation flags counter-inductive reopening.",
                        "triple": {"e": 680_000, "v": 690_000, "g": 700_000, "theta": 650_000, "absorbed": 0, "reserve": 255},
                    },
                    {
                        "id": "c3",
                        "label": "Watch T6 performative band edge",
                        "axis": "T6",
                        "brief": "Hold the declared band steady while monitoring reactive feedback near site T6.",
                        "statePatch": {
                            "tape": 1, "reopenSealed": 0, "l": 280, "u": 680, "c": 200, "reversible": 1,
                            "acceptThreshold": 500_000, "bandWidth": 100_000,
                            "guard": [700_000, 690_000, 700_000, 690_000, 700_000, 560_000, 710_000],
                            "proposition": 0, "site": 6, "stepIndex": -1,
                        },
                        "outcomeNote": "Site T6 remains near the frontier band edge while the control tape stays sealed.",
                        "triple": {"e": 690_000, "v": 690_000, "g": 560_000, "theta": 730_000, "absorbed": 0, "reserve": 265},
                    },
                ],
            },
            {
                "index": 2,
                "title": "The Uncommuted Verdict",
                "situation": "The shot completes; close the seven-site attested record without swapping stage order.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Seal full seven-site attested record",
                        "axis": "T7",
                        "brief": "Lock all seven dual-axis readings on the attested tape with generous frontier margin.",
                        "statePatch": {
                            "tape": 1, "reopenSealed": 0, "l": 290, "u": 680, "c": 200, "reversible": 1,
                            "acceptThreshold": 500_000, "bandWidth": 100_000,
                            "guard": [740_000, 720_000, 730_000, 740_000, 750_000, 730_000, 760_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "All seven dual axes close above the declared frontier band on an intact attested tape.",
                        "triple": {"e": 720_000, "v": 740_000, "g": 730_000, "theta": 800_000, "absorbed": 0, "reserve": 290},
                    },
                    {
                        "id": "c2",
                        "label": "Hold T7 on boundary band",
                        "axis": "T7",
                        "brief": "Close reception site T7 inside the declared warning band for heightened post-shot scrutiny.",
                        "statePatch": {
                            "tape": 1, "reopenSealed": 0, "l": 280, "u": 680, "c": 200, "reversible": 1,
                            "acceptThreshold": 500_000, "bandWidth": 100_000,
                            "guard": [720_000, 710_000, 720_000, 730_000, 730_000, 720_000, 520_000],
                            "proposition": 0, "site": 7, "stepIndex": -1,
                        },
                        "outcomeNote": "Closure site T7 rests just inside the warning band while attested custody stays unbroken.",
                        "triple": {"e": 710_000, "v": 730_000, "g": 520_000, "theta": 720_000, "absorbed": 0, "reserve": 270},
                    },
                    {
                        "id": "c3",
                        "label": "Attempt unsealed T1 revision",
                        "axis": "T3",
                        "brief": "Request reopening the sealed opening frame after impact rather than recording the uncommuted result.",
                        "statePatch": {
                            "tape": 1, "reopenSealed": 1, "l": 280, "u": 680, "c": 200,
                            "guard": [710_000, 700_000, 690_000, 720_000, 710_000, 700_000, 710_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "outcomeNote": "Quarantine stops post-hoc frame revision at T1 and preserves the uncommuted stage record.",
                        "triple": {"e": 690_000, "v": 710_000, "g": 700_000, "theta": 660_000, "absorbed": 0, "reserve": 260},
                    },
                ],
            },
        ],
    },
    {
        "id": "a8",
        "book": "VIII",
        "title": "Arena VIII: When the Target Draws Its Bow",
        "subtitle": "Ten-bit-per-second contention, hijacked kairós, mutual targeting, and basin non-export",
        "mode": "bilateral",
        "predicament": "Two strategic actors target one another across human-attention bottlenecks where a locally fast strike destroys the shared reception basin.",
        "defaultSites": ["T3", "T5", "T6", "T7"],
        "chapters": [
            {"label": "Ch. 60 · Collision at Ten Bits per Second", "file": "60-collision-at-ten-bits-per-second.html"},
            {"label": "Ch. 62 · The Hijacked Kairós and the State of Exception", "file": "62-the-hijacked-kairos-and-the-state-of-exception.html"},
            {"label": "Ch. 63 · When the Target Draws Its Bow", "file": "63-when-the-target-draws-its-bow.html"},
            {"label": "Ch. 64 · Unsealing the Vault After Impact", "file": "64-unsealing-the-vault-after-impact.html"},
        ],
        "evidenceSpecs": [("Schelling (1960)", "schelling:1960"), ("Perdomo et al. (2020)", "perdomo:2020"), ("Zheng & Meister (2025)", "zheng:2025")],
        "baseState": _default_wargame_state(
            initiative=2, l=280, u=660, c=200, b=140, r=300, tts=30, ttrEff=14, nEff=650, defect=120_000,
            guard=[720_000, 710_000, 720_000, 730_000, 720_000, 710_000, 720_000],
            elapsed=45,
        ),
        "baseOpponent": _default_wargame_state(
            initiative=2, l=300, u=680, c=200, b=100, r=220, tts=24, ttrEff=15, nEff=520, defect=160_000,
            guard=[690_000, 680_000, 690_000, 700_000, 690_000, 680_000, 690_000],
            elapsed=55,
        ),
        "turns": [
            {
                "index": 0,
                "title": "Mutual Sightlines at Attention Limit",
                "situation": "Both sides react to one another's public indicators faster than deliberate human review can verify.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Bounded reciprocal tempo",
                        "axis": "T6",
                        "brief": "Act faster than the counterpart via a reversible probe while keeping spillover inside basin tolerance.",
                        "statePatch": {
                            "initiative": 2, "l": 160, "u": 480, "c": 200, "reversible": 1,
                            "tts": 30, "ttrEff": 14, "reopenSealed": 0,
                            "guard": [720_000, 710_000, 720_000, 740_000, 740_000, 720_000, 740_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "opponentPatch": {"l": 260, "u": 600, "tts": 24, "ttrEff": 15},
                        "coupling": {"tauLoopA": 10, "tauLoopB": 18, "tauDwellA": 6, "basinTolB": 1000, "basinLoadB": 280, "spilloverAToB": 220},
                        "outcomeNote": "Reversible probe secures bounded tempo advantage with zero chattering and intact counterpart basin margin.",
                        "triple": {"e": 710_000, "v": 740_000, "g": 720_000, "theta": 500_000, "absorbed": 0, "reserve": 300},
                    },
                    {
                        "id": "c2",
                        "label": "Basin-destroying strike",
                        "axis": "T7",
                        "brief": "Push full buffered force faster than the rival without dwell chatter, spilling total load past basin tolerance.",
                        "statePatch": {
                            "initiative": 2, "l": 280, "u": 660, "c": 200, "reversible": 1,
                            "tts": 30, "ttrEff": 14, "reopenSealed": 0,
                            "guard": [710_000, 700_000, 710_000, 720_000, 720_000, 610_000, 200_000],
                            "proposition": 3, "site": 7, "stepIndex": 0,
                        },
                        "opponentPatch": {"l": 220, "u": 540, "tts": 20, "ttrEff": 15},
                        "coupling": {"tauLoopA": 10, "tauLoopB": 20, "tauDwellA": 6, "basinTolB": 1000, "basinLoadB": 550, "spilloverAToB": 500},
                        "outcomeNote": "Counterpart basin is breached and site T7 quarantines the strike, cancelling any claimed tempo advantage.",
                        "triple": {"e": 700_000, "v": 720_000, "g": 200_000, "theta": 0, "absorbed": 0, "reserve": 260},
                    },
                    {
                        "id": "c3",
                        "label": "Pace signals to human review",
                        "axis": "T3",
                        "brief": "Match alert cadence to human attention limits so incoming warnings do not swamp verification.",
                        "statePatch": {
                            "initiative": 1, "l": 150, "u": 450, "c": 200, "reversible": 1,
                            "tts": 30, "ttrEff": 15, "reopenSealed": 0,
                            "guard": [730_000, 720_000, 740_000, 730_000, 730_000, 720_000, 730_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "opponentPatch": {"tts": 24, "ttrEff": 15},
                        "coupling": {"tauLoopA": 14, "tauLoopB": 14, "tauDwellA": 8, "basinTolB": 1000, "basinLoadB": 240, "spilloverAToB": 120},
                        "outcomeNote": "Matched cadence keeps the reversible probe safe with ample basin headroom and no tempo race.",
                        "triple": {"e": 720_000, "v": 730_000, "g": 720_000, "theta": 640_000, "absorbed": 0, "reserve": 295},
                    },
                ],
            },
            {
                "index": 1,
                "title": "Hijacked Kairós & Exception",
                "situation": "Urgency framing demands waiving sunset limits and pushing escalation past shared recovery horizons.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Sunsetted pace inside recovery",
                        "axis": "T5",
                        "brief": "Retain bounded emergency tempo strictly below effective recovery with clear sunset review.",
                        "statePatch": {
                            "initiative": 2, "l": 280, "u": 660, "c": 200, "reversible": 1,
                            "tts": 30, "ttrEff": 16, "reopenSealed": 0,
                            "guard": [720_000, 710_000, 720_000, 740_000, 750_000, 720_000, 740_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "opponentPatch": {"tts": 22, "ttrEff": 15},
                        "coupling": {"tauLoopA": 11, "tauLoopB": 19, "tauDwellA": 7, "basinTolB": 1000, "basinLoadB": 300, "spilloverAToB": 200},
                        "outcomeNote": "Buffered action holds strict tempo advantage inside recovery bounds without breaching the counterpart basin.",
                        "triple": {"e": 710_000, "v": 740_000, "g": 720_000, "theta": 500_000, "absorbed": 0, "reserve": 290},
                    },
                    {
                        "id": "c2",
                        "label": "Permanent exception past survival",
                        "axis": "T5",
                        "brief": "Extend emergency cadence past survival time under an unexpiring mandate.",
                        "statePatch": {
                            "initiative": 2, "l": 280, "u": 660, "c": 200, "reversible": 1,
                            "tts": 12, "ttrEff": 10, "reopenSealed": 0,
                            "guard": [660_000, 640_000, 650_000, 320_000, 180_000, 460_000, 500_000],
                            "proposition": 2, "site": 5, "stepIndex": 1,
                        },
                        "opponentPatch": {"tts": 20, "ttrEff": 15},
                        "coupling": {"tauLoopA": 12, "tauLoopB": 19, "tauDwellA": 6, "basinTolB": 1000, "basinLoadB": 300, "spilloverAToB": 200},
                        "outcomeNote": "Algedonic halt fires because survival time no longer clears the bilateral decision loop.",
                        "triple": {"e": 640_000, "v": -1, "g": 460_000, "theta": 500_000, "absorbed": 1, "reserve": 0},
                    },
                    {
                        "id": "c3",
                        "label": "Push spillover to exact basin cap",
                        "axis": "T7",
                        "brief": "Escalate until combined baseline and spillover load hits the exact basin tolerance threshold.",
                        "statePatch": {
                            "initiative": 2, "l": 280, "u": 660, "c": 200, "reversible": 1,
                            "tts": 30, "ttrEff": 14, "reopenSealed": 0,
                            "guard": [710_000, 700_000, 710_000, 720_000, 720_000, 600_000, 210_000],
                            "proposition": 3, "site": 7, "stepIndex": 1,
                        },
                        "opponentPatch": {"tts": 22, "ttrEff": 15},
                        "coupling": {"tauLoopA": 9, "tauLoopB": 20, "tauDwellA": 5, "basinTolB": 1000, "basinLoadB": 620, "spilloverAToB": 380},
                        "outcomeNote": "Exact basin exhaustion triggers T7 quarantine and removes any claimed tempo edge.",
                        "triple": {"e": 700_000, "v": 720_000, "g": 210_000, "theta": 0, "absorbed": 0, "reserve": 255},
                    },
                ],
            },
            {
                "index": 2,
                "title": "Unsealing the Vault After Impact",
                "situation": "Impact settles; choose how to unseal the attested escrow vault for reciprocal review without rewriting opening premises.",
                "choices": [
                    {
                        "id": "c1",
                        "label": "Unseal attested log with reciprocity",
                        "axis": "T7",
                        "brief": "Commit transparently with posted bond, bounded pace, and unedited pre-impact records.",
                        "statePatch": {
                            "initiative": 4, "l": 290, "u": 670, "c": 200, "reversible": 1,
                            "tts": 30, "ttrEff": 15, "reopenSealed": 0,
                            "guard": [730_000, 720_000, 730_000, 740_000, 740_000, 730_000, 750_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "opponentPatch": {"l": 280, "u": 620, "tts": 24, "ttrEff": 15},
                        "coupling": {"tauLoopA": 10, "tauLoopB": 18, "tauDwellA": 6, "basinTolB": 1000, "basinLoadB": 250, "spilloverAToB": 180},
                        "outcomeNote": "Buffered action preserves reciprocal tempo advantage and intact basin margin on an unedited escrow log.",
                        "triple": {"e": 720_000, "v": 740_000, "g": 730_000, "theta": 570_000, "absorbed": 0, "reserve": 300},
                    },
                    {
                        "id": "c2",
                        "label": "Rewrite vault premises post-impact",
                        "axis": "T1",
                        "brief": "Attempt to alter the sealed opening premise record while opening the post-impact vault.",
                        "statePatch": {
                            "initiative": 0, "l": 280, "u": 660, "c": 200, "reversible": 1,
                            "tts": 30, "ttrEff": 15, "reopenSealed": 1,
                            "guard": [690_000, 690_000, 700_000, 710_000, 710_000, 690_000, 680_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "opponentPatch": {"tts": 24, "ttrEff": 15},
                        "coupling": {"tauLoopA": 10, "tauLoopB": 18, "tauDwellA": 6, "basinTolB": 1000, "basinLoadB": 250, "spilloverAToB": 180},
                        "outcomeNote": "Quarantine stops post-impact reopening at T1 so the original sealed vault stays intact.",
                        "triple": {"e": 690_000, "v": 710_000, "g": 680_000, "theta": 570_000, "absorbed": 0, "reserve": 270},
                    },
                    {
                        "id": "c3",
                        "label": "Stand down to zero-spillover truce",
                        "axis": "All",
                        "brief": "Halt further external pressure so both actors verify the unsealed vault without spillover.",
                        "statePatch": {
                            "initiative": 0, "l": 90, "u": 160, "c": 200, "reversible": 1,
                            "tts": 30, "ttrEff": 15, "reopenSealed": 0,
                            "guard": [730_000, 720_000, 730_000, 740_000, 740_000, 730_000, 750_000],
                            "proposition": 0, "site": 0, "stepIndex": -1,
                        },
                        "opponentPatch": {"l": 120, "u": 180, "tts": 24, "ttrEff": 15},
                        "coupling": {"tauLoopA": 14, "tauLoopB": 18, "tauDwellA": 6, "basinTolB": 1000, "basinLoadB": 180, "spilloverAToB": 0},
                        "outcomeNote": "No external action fires during the truce while shared spillover drops to zero.",
                        "triple": {"e": 720_000, "v": 740_000, "g": 730_000, "theta": 820_000, "absorbed": 0, "reserve": 300},
                    },
                ],
            },
        ],
    },
]


def _is_strict_int(val: object) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _validate_wargame_state_rec(rec: dict, label: str) -> None:
    keys = set(rec.keys())
    if keys != _WARGAME_STATE_KEYS:
        missing = sorted(_WARGAME_STATE_KEYS - keys)
        extra = sorted(keys - _WARGAME_STATE_KEYS)
        raise RuntimeError(f"Invalid StateRec keys in {label}: missing={missing}, extra={extra}")
    for fk in _WARGAME_FLAG_KEYS:
        if not _is_strict_int(rec[fk]) or rec[fk] not in (0, 1):
            raise RuntimeError(f"Invalid flag {fk}={rec[fk]!r} in {label}")
    for ik in _WARGAME_I64_KEYS:
        val = rec[ik]
        if not _is_strict_int(val) or not (-_WARGAME_MAX_ABS <= val <= _WARGAME_MAX_ABS):
            raise RuntimeError(f"Invalid i64 {ik}={val!r} in {label}")
    if rec["l"] == -1:
        raise RuntimeError(f"Extent sentinel l=-1 forbidden in {label}")
    if rec["l"] > rec["u"]:
        raise RuntimeError(f"Inverted bounds l={rec['l']} > u={rec['u']} in {label}")
    if rec["c"] <= 0:
        raise RuntimeError(f"Non-positive capacity c={rec['c']} in {label}")
    if rec["r"] < 0:
        raise RuntimeError(f"Negative reserve r={rec['r']} in {label}")
    if not _is_strict_int(rec["initiative"]) or not (0 <= rec["initiative"] <= 4):
        raise RuntimeError(f"Invalid initiative={rec['initiative']!r} in {label}")
    if not _is_strict_int(rec["site"]) or not (0 <= rec["site"] <= 7):
        raise RuntimeError(f"Invalid site={rec['site']!r} in {label}")
    if not _is_strict_int(rec["proposition"]) or not (0 <= rec["proposition"] <= 3):
        raise RuntimeError(f"Invalid proposition={rec['proposition']!r} in {label}")
    if not _is_strict_int(rec["stepIndex"]) or rec["stepIndex"] < -1:
        raise RuntimeError(f"Invalid stepIndex={rec['stepIndex']!r} in {label}")
    if rec["proposition"] != 0 and rec["site"] != 0:
        prop_axis = rec["proposition"]
        site_axis = 1 if rec["site"] <= 3 else (2 if rec["site"] <= 5 else 3)
        if prop_axis != site_axis:
            raise RuntimeError(f"Site/proposition axis mismatch in {label}")
    guards = rec["guard"]
    if not isinstance(guards, list) or len(guards) != 7:
        raise RuntimeError(f"guard must be length 7 in {label}")
    for idx, gv in enumerate(guards):
        if not _is_strict_int(gv) or not (gv == -1 or 0 <= gv <= _WARGAME_SCALE):
            raise RuntimeError(f"Invalid guard[{idx}]={gv!r} in {label}")
    inst, slot = rec["instrument"], rec["missingSlot"]
    if inst == 0:
        if slot != 0:
            raise RuntimeError(f"Sealed instrument requires missingSlot=0 in {label}")
    elif inst == 1:
        if not _is_strict_int(slot) or not (1 <= slot <= 7):
            raise RuntimeError(f"Incomplete instrument requires missingSlot in 1..=7 in {label}")
        if guards[slot - 1] != -1:
            raise RuntimeError(f"Incomplete instrument slot {slot} requires guard[{slot - 1}]=-1 in {label}")
    else:
        raise RuntimeError(f"Invalid instrument={inst!r} in {label}")


def _validate_wargame_coupling(coupling: object, label: str) -> None:
    if not isinstance(coupling, dict) or set(coupling.keys()) != _WARGAME_COUPLING_KEYS:
        raise RuntimeError(f"Invalid coupling keys in {label}")
    for k in ("tauLoopA", "tauLoopB", "basinTolB"):
        val = coupling[k]
        if not _is_strict_int(val) or not (1 <= val <= _WARGAME_MAX_ABS):
            raise RuntimeError(f"Invalid positive coupling {k}={val!r} in {label}")
    for k in ("tauDwellA", "basinLoadB", "spilloverAToB"):
        val = coupling[k]
        if not _is_strict_int(val) or not (0 <= val <= _WARGAME_MAX_ABS):
            raise RuntimeError(f"Invalid non-negative coupling {k}={val!r} in {label}")


def _validate_wargame_triple(triple: object, label: str) -> None:
    if not isinstance(triple, dict) or set(triple.keys()) != _WARGAME_TRIPLE_KEYS:
        raise RuntimeError(f"Invalid triple keys in {label}")
    if not _is_strict_int(triple["absorbed"]) or triple["absorbed"] not in (0, 1):
        raise RuntimeError(f"Invalid triple.absorbed={triple['absorbed']!r} in {label}")
    for k in ("e", "v", "g", "theta"):
        val = triple[k]
        if not _is_strict_int(val) or not (val == -1 or 0 <= val <= _WARGAME_SCALE):
            raise RuntimeError(f"Invalid triple.{k}={val!r} in {label}")
    if triple["absorbed"] == 1 and triple["v"] != -1:
        raise RuntimeError(f"Absorbed triple requires v=-1 in {label}")
    if not _is_strict_int(triple["reserve"]) or not (0 <= triple["reserve"] <= _WARGAME_MAX_ABS):
        raise RuntimeError(f"Invalid triple.reserve={triple['reserve']!r} in {label}")


def _is_forbidden_wargame_key(key: str) -> bool:
    theta_norm = re.sub(r"[Θθ]", "theta", key)
    norm = re.sub(r"[_-]+", "", theta_norm).lower()
    if any(sub in norm for sub in _WARGAME_FORBIDDEN_KEY_SUBSTRINGS):
        return True
    camel_split = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", theta_norm).lower()
    words = [w for w in re.split(r"[^a-z0-9]+", camel_split) if w]
    return any(
        w in _WARGAME_FORBIDDEN_KEY_TOKENS or _WARGAME_FORBIDDEN_KEY_PREFIX_RE.match(w)
        for w in words
    )


def _scan_wargame_brake4(obj: object, path: str = "$") -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if _is_forbidden_wargame_key(k):
                raise RuntimeError(f"Reflexive Brake 4 forbids key {k!r} at {path}")
            child_path = f"{path}.{k}"
            if child_path == "$.brakeNote" or _WARGAME_BRAKE4_SKIP_PATH_RE.match(child_path):
                continue
            _scan_wargame_brake4(v, child_path)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _scan_wargame_brake4(item, f"{path}[{idx}]")
    elif isinstance(obj, str):
        m = _WARGAME_FORBIDDEN_TEXT_RE.search(obj)
        if m:
            raise RuntimeError(f"Reflexive Brake 4 forbids prose token {m.group(0)!r} at {path}")


def _validate_wargame_triple_guard_parity(merged: dict, triple: dict, label: str) -> None:
    guards = merged["guard"]
    e_vals = [x for x in guards[0:3] if x != -1]
    v_vals = [x for x in guards[3:5] if x != -1]
    g_vals = [x for x in guards[5:7] if x != -1]
    exp_e = min(e_vals) if len(e_vals) == 3 else -1
    exp_v = -1 if (triple["absorbed"] == 1 or len(v_vals) < 2) else min(v_vals)
    exp_g = min(g_vals) if len(g_vals) == 2 else -1
    if triple["e"] != exp_e:
        raise RuntimeError(f"triple.e={triple['e']} != guard epi min {exp_e} in {label}")
    if triple["v"] != exp_v:
        raise RuntimeError(f"triple.v={triple['v']} != guard vital min {exp_v} in {label}")
    if triple["g"] != exp_g:
        raise RuntimeError(f"triple.g={triple['g']} != guard gov min {exp_g} in {label}")


def _clone_patch(patch: dict) -> dict:
    return {k: list(v) if isinstance(v, list) else v for k, v in patch.items()}


def build_wargame_json(prov_data: dict) -> dict:
    """Build and strictly validate the 8-arena offline strategic wargame payload."""
    if len(WARGAME_ARENAS) != 8:
        raise RuntimeError(f"Expected 8 wargame arenas, got {len(WARGAME_ARENAS)}")
    expected_ids = [f"a{i}" for i in range(1, 9)]
    expected_books = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]
    if [a["id"] for a in WARGAME_ARENAS] != expected_ids:
        raise RuntimeError("Wargame arena ids must be a1..a8 in order")
    if [a["book"] for a in WARGAME_ARENAS] != expected_books:
        raise RuntimeError("Wargame arena books must be I..VIII in order")

    arenas: list[dict] = []
    for arena in WARGAME_ARENAS:
        aid = arena["id"]
        mode = arena["mode"]
        if mode not in ("single", "bilateral"):
            raise RuntimeError(f"Invalid mode {mode!r} in arena {aid}")
        for ch in arena["chapters"]:
            if not ch["file"].endswith(".html"):
                raise RuntimeError(f"Chapter link must end in .html in {aid}: {ch['file']}")
            md_path = BOOK_SRC / Path(ch["file"]).with_suffix(".md").name
            if not md_path.is_file():
                raise RuntimeError(f"Missing chapter markdown for {aid}: {md_path}")

        base_state = _clone_patch(arena["baseState"])
        _validate_wargame_state_rec(base_state, f"{aid}.baseState")
        base_opp = None
        if mode == "bilateral":
            if "baseOpponent" not in arena:
                raise RuntimeError(f"Bilateral arena {aid} missing baseOpponent")
            base_opp = _clone_patch(arena["baseOpponent"])
            _validate_wargame_state_rec(base_opp, f"{aid}.baseOpponent")
        elif "baseOpponent" in arena:
            raise RuntimeError(f"Single arena {aid} must not declare baseOpponent")

        raw_turns = arena["turns"]
        if len(raw_turns) != 3:
            raise RuntimeError(f"Arena {aid} must define exactly 3 turns")
        turns_out: list[dict] = []
        for t_idx, turn in enumerate(raw_turns):
            if turn["index"] != t_idx:
                raise RuntimeError(f"Turn index mismatch in {aid}: expected {t_idx}")
            raw_choices = turn["choices"]
            if len(raw_choices) != 3:
                raise RuntimeError(f"Arena {aid} turn {t_idx} must define exactly 3 choices")
            choices_out: list[dict] = []
            for c_idx, choice in enumerate(raw_choices):
                cid = choice["id"]
                if cid != f"c{c_idx + 1}":
                    raise RuntimeError(f"Choice id mismatch in {aid}.t{t_idx}: {cid!r}")
                note = choice["outcomeNote"]
                patch = _clone_patch(choice["statePatch"])
                merged = _clone_patch(base_state)
                merged.update(patch)
                _validate_wargame_state_rec(merged, f"{aid}.t{t_idx}.{cid}.statePatch")
                _validate_wargame_triple(choice["triple"], f"{aid}.t{t_idx}.{cid}.triple")
                _validate_wargame_triple_guard_parity(
                    merged, choice["triple"], f"{aid}.t{t_idx}.{cid}"
                )
                c_entry: dict[str, object] = {
                    "id": cid,
                    "label": choice["label"],
                    "axis": choice["axis"],
                    "brief": choice["brief"],
                    "statePatch": patch,
                    "outcomeNote": note,
                    "triple": dict(choice["triple"]),
                }
                if mode == "bilateral":
                    if "opponentPatch" not in choice or "coupling" not in choice:
                        raise RuntimeError(f"Bilateral choice {aid}.t{t_idx}.{cid} missing opponentPatch or coupling")
                    opp_patch = _clone_patch(choice["opponentPatch"])
                    assert base_opp is not None
                    opp_merged = _clone_patch(base_opp)
                    opp_merged.update(opp_patch)
                    _validate_wargame_state_rec(opp_merged, f"{aid}.t{t_idx}.{cid}.opponentPatch")
                    _validate_wargame_coupling(choice["coupling"], f"{aid}.t{t_idx}.{cid}.coupling")
                    c_entry["opponentPatch"] = opp_patch
                    c_entry["coupling"] = dict(choice["coupling"])
                elif "opponentPatch" in choice or "coupling" in choice:
                    raise RuntimeError(f"Single choice {aid}.t{t_idx}.{cid} must not include bilateral fields")
                choices_out.append(c_entry)
            turns_out.append({
                "index": turn["index"],
                "title": turn["title"],
                "situation": turn["situation"],
                "choices": choices_out,
            })

        entry: dict[str, object] = {
            "id": aid,
            "book": arena["book"],
            "title": arena["title"],
            "subtitle": arena["subtitle"],
            "mode": mode,
            "predicament": arena["predicament"],
            "defaultSites": list(arena["defaultSites"]),
            "chapters": [dict(c) for c in arena["chapters"]],
            "evidence": _resolve_room_evidence(prov_data, arena["evidenceSpecs"]),
            "baseState": base_state,
            "turns": turns_out,
        }
        if base_opp is not None:
            entry["baseOpponent"] = base_opp
        arenas.append(entry)

    payload = {
        "version": 1,
        "abiVersion": 3,
        "brakeNote": "Reflexive Brake 4: online decisions evaluate only the per-step operator and bilateral coupling without seeing any diagnostic fold. Triple readings feed the ex-post diagnostic fold strictly after completion and never become a control target, leaderboard, or grade.",
        "arenas": arenas,
    }
    _scan_wargame_brake4(payload)
    serialized = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    if "2.0" in serialized or "second edition" in serialized.lower():
        raise RuntimeError("Strict 1.0 policy violation detected in wargame.json payload")
    return payload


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


STUDIO_I18N_DIR = ROOT / "translations" / "chrome" / "studio"


def _load_studio_pack(lang: str) -> dict | None:
    path = STUDIO_I18N_DIR / f"{lang}.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise RuntimeError(f"Invalid studio pack at {path}: expected JSON object")
    return data


def _extract_localized_summary_titles(lang: str) -> dict[str, str]:
    """Parse translated SUMMARY.md from translations/editions/<lang>.tar.xz -> {html_file: title}."""
    arc = ROOT / "translations" / "editions" / f"{lang}.tar.xz"
    if not arc.is_file():
        return {}
    try:
        with tarfile.open(arc, "r:xz") as tf:
            f = tf.extractfile("SUMMARY.md")
            if f is None:
                return {}
            text = f.read().decode("utf-8")
    except (OSError, tarfile.TarError, UnicodeDecodeError):
        return {}
    out: dict[str, str] = {}
    for line in text.splitlines():
        m = re.search(r"\[([^\]]+)\]\(([^)]+)\)", line)
        if not m:
            continue
        rel = m.group(2).lstrip("./")
        if rel.endswith(".md"):
            html_name = rel[:-3] + ".html"
            out[html_name] = m.group(1).strip()
    return out


def _extract_localized_table_b1_regimes(lang: str) -> dict[str, str]:
    """Parse Table B.1 regimes from translations/editions/<lang>.tar.xz -> {S1R1: regime}."""
    arc = ROOT / "translations" / "editions" / f"{lang}.tar.xz"
    if not arc.is_file():
        return {}
    try:
        with tarfile.open(arc, "r:xz") as tf:
            f = tf.extractfile("appendix-b-architecture-verification.md")
            if f is None:
                return {}
            text = f.read().decode("utf-8")
    except (OSError, tarfile.TarError, UnicodeDecodeError):
        return {}
    out: dict[str, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\|\s*`?(S[1-7]R[1-5])`?\s*\|", line)
        if not m:
            continue
        cells = _split_md_table_row(line)
        if len(cells) >= 5:
            out[m.group(1)] = _clean_md_inline(_HTML_EMPH_RE.sub("", cells[4])).strip()
    return out


def _localize_chapters_list(en_chapters: list[dict], summary_titles: dict[str, str]) -> list[dict]:
    out: list[dict] = []
    for ch in en_chapters:
        item = dict(ch)
        f = ch.get("file", "")
        if f in summary_titles:
            m_num = re.match(r"^(\d{2})-", f)
            item["label"] = f"{m_num.group(1)} · {summary_titles[f]}" if m_num else summary_titles[f]
        out.append(item)
    return out


def _localize_evidence_list(en_evidence: list[dict], prov_overlay: dict | None, en_prov: dict) -> list[dict]:
    ledger_by_key: dict[str, list[dict]] = {}
    if prov_overlay:
        for row in prov_overlay.get("ledger", []):
            k = row.get("k")
            if k:
                ledger_by_key.setdefault(k, []).append(row)
    en_ledger_by_key: dict[str, list[dict]] = {}
    for row in en_prov.get("ledger", []):
        k = extract_claim_source_key(row.get("source", ""))
        if k:
            en_ledger_by_key.setdefault(k, []).append(row)
    out: list[dict] = []
    for ev in en_evidence:
        item = dict(ev)
        sk = ev.get("sourceKey", "")
        tr_rows = ledger_by_key.get(sk, [])
        en_rows = en_ledger_by_key.get(sk, [])
        if tr_rows and len(tr_rows) == 1:
            item["claim"] = tr_rows[0]["claim"]
            item["report"] = tr_rows[0]["report"]
        elif tr_rows and len(tr_rows) == len(en_rows):
            for e_row, t_row in zip(en_rows, tr_rows):
                if e_row.get("claim") == ev.get("claim"):
                    item["claim"] = t_row["claim"]
                    item["report"] = t_row["report"]
                    break
        out.append(item)
    return out


def build_atlas_i18n_overlays(en_atlas: dict) -> dict[str, dict]:
    """Build localized atlas.<lang>.json overlays from studio packs and Table B.1."""
    if not STUDIO_I18N_DIR.is_dir():
        return {}
    overlays: dict[str, dict] = {}
    for pack_path in sorted(STUDIO_I18N_DIR.glob("*.json")):
        lang = pack_path.stem
        pack = _load_studio_pack(lang)
        if not pack or "atlas" not in pack:
            continue
        sec = pack["atlas"]
        strata = sec.get("strata", {})
        b1_regimes = _extract_localized_table_b1_regimes(lang)
        orders_ov: dict[str, dict[str, str]] = {}
        for o in en_atlas.get("orders", []):
            oid = o["order"]
            reg = b1_regimes.get(oid) or o.get("regime", "")
            st_lbl = strata.get(o["stratum"], o["stratum"])
            orders_ov[oid] = {"name": f"{st_lbl} · {reg}", "regime": reg}
        overlays[lang] = {
            "orders": orders_ov,
            "doors": dict(sec.get("doors", {})),
            "timeline": dict(sec.get("timeline", {})),
        }
    return overlays


def build_companion_i18n_overlays(
    en_comp: dict, en_prov: dict, prov_overlays: dict[str, dict]
) -> dict[str, dict]:
    """Build localized companion.<lang>.json overlays from studio packs, SUMMARY.md, and Appendix D."""
    if not STUDIO_I18N_DIR.is_dir():
        return {}
    overlays: dict[str, dict] = {}
    for pack_path in sorted(STUDIO_I18N_DIR.glob("*.json")):
        lang = pack_path.stem
        pack = _load_studio_pack(lang)
        if not pack or "companion" not in pack:
            continue
        sec = pack["companion"]
        sum_titles = _extract_localized_summary_titles(lang)
        prov_ov = prov_overlays.get(lang)
        rooms_ov: dict[str, dict] = {}
        sec_rooms = sec.get("rooms", {})
        for rm in en_comp.get("rooms", []):
            rid = rm["room"]
            r_tr = dict(sec_rooms.get(rid, {}))
            if rm.get("chapters"):
                r_tr["chapters"] = _localize_chapters_list(rm["chapters"], sum_titles)
            if rm.get("evidence"):
                r_tr["evidence"] = _localize_evidence_list(rm["evidence"], prov_ov, en_prov)
            rooms_ov[rid] = r_tr
        overlays[lang] = {
            "brakeNote": sec.get("brakeNote", ""),
            "falsifiers": dict(sec.get("falsifiers", {})),
            "refusals": dict(sec.get("refusals", {})),
            "brakes": dict(sec.get("brakes", {})),
            "rooms": rooms_ov,
        }
    return overlays


def build_wargame_i18n_overlays(
    en_wg: dict, en_prov: dict, prov_overlays: dict[str, dict]
) -> dict[str, dict]:
    """Build and Brake-4-validate localized wargame.<lang>.json overlays."""
    if not STUDIO_I18N_DIR.is_dir():
        return {}
    overlays: dict[str, dict] = {}
    for pack_path in sorted(STUDIO_I18N_DIR.glob("*.json")):
        lang = pack_path.stem
        pack = _load_studio_pack(lang)
        if not pack or "wargame" not in pack:
            continue
        sec = pack["wargame"]
        sum_titles = _extract_localized_summary_titles(lang)
        prov_ov = prov_overlays.get(lang)
        arenas_ov: dict[str, dict] = {}
        sec_arenas = sec.get("arenas", {})
        for arena in en_wg.get("arenas", []):
            aid = arena["id"]
            a_tr = dict(sec_arenas.get(aid, {}))
            if arena.get("chapters"):
                a_tr["chapters"] = _localize_chapters_list(arena["chapters"], sum_titles)
            if arena.get("evidence"):
                a_tr["evidence"] = _localize_evidence_list(arena["evidence"], prov_ov, en_prov)
            arenas_ov[aid] = a_tr
        payload = {
            "brakeNote": sec.get("brakeNote", ""),
            "arenas": arenas_ov,
        }
        _scan_wargame_brake4(payload)
        overlays[lang] = payload
    return overlays


def build_lean_i18n_overlays(en_lean: dict) -> dict[str, dict]:
    """Build localized lean-proofs.<lang>.json overlays (planes + 12 featured theorem notes)."""
    if not STUDIO_I18N_DIR.is_dir():
        return {}
    feat_ids = {t["thm"] for t in en_lean.get("theorems", []) if t.get("featured")}
    overlays: dict[str, dict] = {}
    for pack_path in sorted(STUDIO_I18N_DIR.glob("*.json")):
        lang = pack_path.stem
        pack = _load_studio_pack(lang)
        if not pack or "lean" not in pack:
            continue
        sec = pack["lean"]
        feat_map = dict(sec.get("featured", {}))
        missing = sorted(t for t in feat_ids if not str(feat_map.get(t, "")).strip())
        if missing:
            raise RuntimeError(f"lean overlay {lang} missing featured theorem note(s): {missing}")
        overlays[lang] = {
            "planes": dict(sec.get("planes", {})),
            "featured": feat_map,
        }
    return overlays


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

    # 1b. Mirror root-referenced PWA manifest, spectrum, favicon, and icons into each built locale dir
    pub_cfg = ROOT / ".github" / "checks" / "publishing.toml"
    supported_langs: set[str] = set()
    if pub_cfg.is_file():
        with pub_cfg.open("rb") as _pf:
            supported_langs = set(tomllib.load(_pf).get("languages", {}).get("all", ()))
    pwa_dir = THEME_DIR / "pwa"
    for lang_dir in sorted(out.iterdir()):
        if lang_dir.is_symlink() or not lang_dir.is_dir():
            continue
        if lang_dir.name not in supported_langs:
            continue
        if not (lang_dir / "index.html").is_file():
            continue
        manifest_dst = lang_dir / "manifest.webmanifest"
        if not manifest_dst.is_file():
            chrome_path = ROOT / "translations" / "chrome" / f"{lang_dir.name}.json"
            if chrome_path.is_file():
                checks_dir = str(ROOT / ".github" / "checks")
                if checks_dir not in sys.path:
                    sys.path.insert(0, checks_dir)
                import build_translated_pdfs as _btp
                _chrome_data = json.loads(chrome_path.read_text(encoding="utf-8"))
                _summary_txt = ""
                _arc = ROOT / "translations" / "editions" / f"{lang_dir.name}.tar.xz"
                if _arc.is_file():
                    try:
                        with tarfile.open(_arc, "r:xz") as _tf:
                            _sf = _tf.extractfile("SUMMARY.md")
                            if _sf is not None:
                                _summary_txt = _sf.read().decode("utf-8")
                    except (OSError, tarfile.TarError, UnicodeDecodeError):
                        _summary_txt = ""
                _write_compact_json(manifest_dst, _btp.build_localized_manifest(lang_dir.name, _chrome_data, _summary_txt))
            elif (pwa_dir / "manifest.webmanifest").is_file():
                shutil.copy2(pwa_dir / "manifest.webmanifest", manifest_dst)
        for src_p, dst_name in (
            (pwa_dir / "spectrum.js", "spectrum.js"),
            (THEME_DIR / "favicon.svg", "favicon.svg"),
        ):
            if src_p.is_file():
                shutil.copy2(src_p, lang_dir / dst_name)
        if (pwa_dir / "icons").is_dir():
            shutil.copytree(pwa_dir / "icons", lang_dir / "icons", dirs_exist_ok=True)

    # 2. Lazy-loaded interactive JS modules
    modules_out = out / "assets" / "modules"
    modules_out.mkdir(parents=True, exist_ok=True)
    if MODULES_DIR.is_dir():
        for js in sorted(MODULES_DIR.glob("*.js")):
            shutil.copy2(js, modules_out / js.name)

    # 3. Deterministic JSON indexes
    data_out = out / "assets" / "data"
    data_out.mkdir(parents=True, exist_ok=True)
    atlas_data = build_atlas_json()
    _write_compact_json(data_out / "atlas.json", atlas_data)
    for ov_lang, ov_payload in build_atlas_i18n_overlays(atlas_data).items():
        _write_compact_json(data_out / f"atlas.{ov_lang}.json", ov_payload)
    prov_data = build_provenance_json()
    _write_compact_json(data_out / "provenance.json", prov_data)
    prov_overlays = build_provenance_i18n_overlays(prov_data)
    for ov_lang, ov_payload in prov_overlays.items():
        _write_compact_json(data_out / f"provenance.{ov_lang}.json", ov_payload)
    lean_data = build_lean_proofs_json()
    _write_compact_json(data_out / "lean-proofs.json", lean_data)
    for ov_lang, ov_payload in build_lean_i18n_overlays(lean_data).items():
        _write_compact_json(data_out / f"lean-proofs.{ov_lang}.json", ov_payload)
    comp_data = build_companion_json(prov_data)
    _write_compact_json(data_out / "companion.json", comp_data)
    for ov_lang, ov_payload in build_companion_i18n_overlays(comp_data, prov_data, prov_overlays).items():
        _write_compact_json(data_out / f"companion.{ov_lang}.json", ov_payload)
    wg_data = build_wargame_json(prov_data)
    _write_compact_json(data_out / "wargame.json", wg_data)
    for ov_lang, ov_payload in build_wargame_i18n_overlays(wg_data, prov_data, prov_overlays).items():
        _write_compact_json(data_out / f"wargame.{ov_lang}.json", ov_payload)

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
