#!/usr/bin/env python3
"""Independent formal-invariant oracle for Stochology Appendix B.1 and B.2.

Re-implements the discrete B.1 transcript seal, pre-stage coherence gate, and
five ordered acceptance stages cleanly from the specification (using only the
Python standard library), cross-checks all fn=1 records (`a01`..`a21`) in
`crates/stoch-core/vectors.kv`, proves contingency invariance and strict
119-permutation stage non-commutation, and verifies Table B.1 / J(7,3) topology.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from itertools import permutations
from pathlib import Path

import tomllib

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import check_graphs as cg
from _common import ROOT
from _common import require as _require

VECTORS_PATH = ROOT / "crates" / "stoch-core" / "vectors.kv"
LEAN_DIR = ROOT / "formal" / "lean" / "Stochology"
VECTORS_SCHEMA_PATH = LEAN_DIR / "VectorsSchema.lean"
VECTORS_STEP_PATH = LEAN_DIR / "VectorsStep.lean"
VECTORS_ACCEPT_DIAG_PATH = LEAN_DIR / "VectorsAcceptDiag.lean"
VECTORS_BARREL_PATH = LEAN_DIR / "Vectors.lean"
TOPOLOGY_TABLE_PATH = LEAN_DIR / "TopologyTable.lean"
CONE_GRAPH_DATA_PATH = LEAN_DIR / "ConeGraphData.lean"
LEAN_BARREL_PATH = ROOT / "formal" / "lean" / "Stochology.lean"
PHASE4_LEAN_MODULES = ("DualAxis", "MetisIsolation", "BilateralTempo")

SCALE = 1_000_000
MAX_ABS = 1_000_000_000
EXTENT_NOT_PROVIDED = -1

ERR_SCALE_OVERFLOW = -5
ERR_EXTENT_MISSING = -6
ERR_SITE_PROP_MISMATCH = -11

SITE_AXIS = {
    1: "Epistemic",
    2: "Epistemic",
    3: "Epistemic",
    4: "Vital",
    5: "Vital",
    6: "Governance",
    7: "Governance",
}
PROP_AXIS = {1: "Epistemic", 2: "Vital", 3: "Governance"}

VERDICT_INTERIOR = 0
VERDICT_BOUNDARY = 1
VERDICT_COLLAPSE = 2
VERDICT_UNPARSABLE = 3

REASON_SKELETON = 1
REASON_AXIAL_COVERAGE = 2
REASON_MARGIN_MISSING = 3
REASON_BUDGET_EXCEEDED = 4
REASON_COUNTER_INDUCTIVE_REOPEN = 5

with open(ROOT / "crates" / "stoch-vectors" / "fixture.toml", "rb") as _fixture_f:
    _FIXTURE_DEFAULTS = tomllib.load(_fixture_f)["defaults"]

FIXTURE_BUDGET_LIMIT = int(_FIXTURE_DEFAULTS["budget_limit"])
FIXTURE_BUDGET_ELAPSED = int(_FIXTURE_DEFAULTS["budget_elapsed"])
FIXTURE_ACCEPT_THRESHOLD = int(_FIXTURE_DEFAULTS["accept_threshold"])
FIXTURE_BAND_WIDTH = int(_FIXTURE_DEFAULTS["band_width"])
FIXTURE_N_EFF = int(_FIXTURE_DEFAULTS["n_eff"])
FIXTURE_DEFECT = int(_FIXTURE_DEFAULTS["defect"])
FIXTURE_CONTINGENCY = int(_FIXTURE_DEFAULTS["contingency"])


@dataclass(frozen=True)
class TranscriptInput:
    """Plain value representation of a sealed B.1 sentence."""

    attested: bool
    contingency: int
    l: int
    u: int
    n_eff: int
    defect: int
    c: int
    b: int
    r: int
    budget_limit: int
    budget_elapsed: int
    epi_readings: int
    vital_readings: int
    gov_readings: int
    m_epi: int | None
    m_vital: int | None
    m_gov: int | None
    proposition: int | None
    site: int | None
    step_index: int | None
    reopen_sealed: bool
    accept_threshold: int
    band_width: int


@dataclass(frozen=True)
class Outcome:
    """Normalized accept verdict or structural refusal error."""

    error: int = 0
    verdict: int | None = None
    reason: int = 0
    site: int | None = None
    proposition: int | None = None
    step_index: int | None = None
    margin: int | None = None


def seal_check(tx: TranscriptInput) -> Outcome | None:
    """Enforce Transcript::seal sentinel and wire bounds before staging."""
    if tx.l == EXTENT_NOT_PROVIDED:
        return Outcome(error=ERR_EXTENT_MISSING)
    scalars = (
        tx.l,
        tx.u,
        tx.n_eff,
        tx.defect,
        tx.c,
        tx.b,
        tx.r,
        tx.budget_limit,
        tx.budget_elapsed,
        tx.accept_threshold,
        tx.band_width,
    )
    if any(q > MAX_ABS or q < -MAX_ABS for q in scalars):
        return Outcome(error=ERR_SCALE_OVERFLOW)
    for margin in (tx.m_epi, tx.m_vital, tx.m_gov):
        if margin is not None and not (0 <= margin <= SCALE):
            return Outcome(error=ERR_SCALE_OVERFLOW)
    return None


def prestage_axis_check(tx: TranscriptInput) -> Outcome | None:
    """Enforce site-proposition plane coherence prior to stages 1..5."""
    if tx.proposition is not None and tx.site is not None and PROP_AXIS[tx.proposition] != SITE_AXIS[tx.site]:
        return Outcome(error=ERR_SITE_PROP_MISMATCH)
    return None


def weakest_on_site(tx: TranscriptInput, site: int) -> int | None:
    """Return weakest margin of the axis holding `site`."""
    axis = SITE_AXIS[site]
    if axis == "Epistemic":
        return tx.m_epi
    if axis == "Vital":
        return tx.m_vital
    return tx.m_gov


def eval_stage(tx: TranscriptInput, stage: int, unguarded: bool = False) -> Outcome | None:
    """Evaluate one stage of Appendix B.1; return terminal Outcome or None to pass."""
    if stage == 1:
        if (
            not tx.attested
            or tx.l > tx.u
            or tx.c <= 0
            or tx.r < 0
            or tx.band_width <= 0
        ):
            return Outcome(verdict=VERDICT_UNPARSABLE, reason=REASON_SKELETON)
        if tx.budget_elapsed > tx.budget_limit:
            return Outcome(verdict=VERDICT_UNPARSABLE, reason=REASON_BUDGET_EXCEEDED)
        if tx.reopen_sealed:
            return Outcome(
                verdict=VERDICT_UNPARSABLE,
                reason=REASON_COUNTER_INDUCTIVE_REOPEN,
            )
        return None

    if stage == 2:
        if tx.epi_readings == 0 or tx.vital_readings == 0 or tx.gov_readings == 0:
            return Outcome(verdict=VERDICT_UNPARSABLE, reason=REASON_AXIAL_COVERAGE)
        return None

    if stage == 3:
        if tx.m_epi is None or tx.m_vital is None or tx.m_gov is None:
            return Outcome(verdict=VERDICT_UNPARSABLE, reason=REASON_MARGIN_MISSING)
        return None

    present = [m for m in (tx.m_epi, tx.m_vital, tx.m_gov) if m is not None]
    if not unguarded and len(present) < 3:
        return Outcome(verdict=VERDICT_UNPARSABLE, reason=REASON_MARGIN_MISSING)
    if not present:
        return None
    fold = min(present)

    if stage == 4:
        if fold < tx.accept_threshold:
            if (
                tx.proposition is not None
                and tx.site is not None
                and tx.step_index is not None
                and weakest_on_site(tx, tx.site) == fold
            ):
                return Outcome(
                    verdict=VERDICT_COLLAPSE,
                    proposition=tx.proposition,
                    site=tx.site,
                    step_index=tx.step_index,
                )
            return Outcome(verdict=VERDICT_UNPARSABLE, reason=REASON_SKELETON)
        return None

    if stage == 5:
        upper = tx.accept_threshold + tx.band_width
        condition = (
            fold < upper
            if unguarded
            else (tx.accept_threshold <= fold < upper)
        )
        if condition:
            if tx.site is not None and weakest_on_site(tx, tx.site) == fold:
                return Outcome(verdict=VERDICT_BOUNDARY, site=tx.site, margin=fold)
            return Outcome(verdict=VERDICT_UNPARSABLE, reason=REASON_SKELETON)
        return Outcome(verdict=VERDICT_INTERIOR)

    raise ValueError(f"unknown stage {stage}")


def accept_oracle(
    tx: TranscriptInput,
    order: tuple[int, ...] = (1, 2, 3, 4, 5),
    unguarded: bool = False,
) -> Outcome:
    """Execute seal, pre-stage coherence check, and staged acceptance in `order`."""
    if (err := seal_check(tx)) is not None:
        return err
    if (err := prestage_axis_check(tx)) is not None:
        return err
    for stage in order:
        if (out := eval_stage(tx, stage, unguarded=unguarded)) is not None:
            return out
    return Outcome(verdict=VERDICT_INTERIOR)


def parse_vectors() -> list[dict[str, int | str]]:
    """Parse `crates/stoch-core/vectors.kv` fn=1 rows into typed dictionaries."""
    return [rec for rec in parse_all_vectors_kv() if rec.get("fn") == 1]


def row_to_transcript(rec: dict[str, int | str], contingency: int = FIXTURE_CONTINGENCY) -> TranscriptInput:
    """Decode one `fn=1` fixture row identically to `fixture.rs::run_accept`."""
    def opt_score(key: str) -> int | None:
        val = int(rec.get(key, -1))
        return None if val < 0 else val

    prop_raw = int(rec.get("proposition", 0))
    site_raw = int(rec.get("site", 0))
    step_raw = int(rec.get("step_index", -1))
    return TranscriptInput(
        attested=int(rec.get("tape", -1)) != 0,
        contingency=contingency,
        l=int(rec["l"]),
        u=int(rec["u"]),
        n_eff=FIXTURE_N_EFF,
        defect=FIXTURE_DEFECT,
        c=int(rec["c"]),
        b=0,
        r=max(0, int(rec.get("r", 0))),
        budget_limit=FIXTURE_BUDGET_LIMIT,
        budget_elapsed=FIXTURE_BUDGET_ELAPSED,
        epi_readings=max(0, int(rec.get("epi", 0))),
        vital_readings=max(0, int(rec.get("vital", 0))),
        gov_readings=max(0, int(rec.get("gov", 0))),
        m_epi=opt_score("m_epi"),
        m_vital=opt_score("m_vital"),
        m_gov=opt_score("m_gov"),
        proposition=prop_raw if 1 <= prop_raw <= 3 else None,
        site=site_raw if 1 <= site_raw <= 7 else None,
        step_index=None if step_raw < 0 else step_raw,
        reopen_sealed=int(rec.get("reopen_sealed", 0)) == 1,
        accept_threshold=FIXTURE_ACCEPT_THRESHOLD,
        band_width=FIXTURE_BAND_WIDTH,
    )


def verify_vectors_and_contingency() -> int:
    """Check 100% conformance on `a01`..`a21` and contingency invariance."""
    rows = parse_vectors()
    _require(len(rows) == 21, f"expected 21 fn=1 vectors, got {len(rows)}")
    for rec in rows:
        expected_err = int(rec["expect_error"])
        tx_base = row_to_transcript(rec, contingency=FIXTURE_CONTINGENCY)
        out = accept_oracle(tx_base)
        _require(out.error == expected_err, f"{rec['id']}: error {out.error} != {expected_err}")
        if expected_err == 0:
            exp_verdict = int(rec["expect_verdict"])
            exp_reason = int(rec.get("expect_reason", 0))
            _require(out.verdict == exp_verdict, f"{rec['id']}: verdict {out.verdict} != {exp_verdict}")
            _require(out.reason == exp_reason, f"{rec['id']}: reason {out.reason} != {exp_reason}")
        for alt_cont in (0, 1, 7, 42, (1 << 63) - 1):
            _require(
                accept_oracle(row_to_transcript(rec, contingency=alt_cont)) == out,
                f"{rec['id']}: contingency invariance broken for contingency={alt_cont}",
            )
    return len(rows)


def build_base_tx(**overrides: object) -> TranscriptInput:
    """Construct an admissible Interior baseline transcript with targeted overrides."""
    defaults: dict[str, object] = {
        "attested": True,
        "contingency": 7,
        "l": 200,
        "u": 400,
        "n_eff": 1000,
        "defect": 0,
        "c": 120,
        "b": 0,
        "r": 0,
        "budget_limit": 1000,
        "budget_elapsed": 10,
        "epi_readings": 1,
        "vital_readings": 1,
        "gov_readings": 1,
        "m_epi": 500_000,
        "m_vital": 500_000,
        "m_gov": 500_000,
        "proposition": 1,
        "site": 1,
        "step_index": 7,
        "reopen_sealed": False,
        "accept_threshold": 100_000,
        "band_width": 50_000,
    }
    defaults.update(overrides)
    return TranscriptInput(**defaults)  # type: ignore[arg-type]


def verify_non_commutation() -> int:
    """Exhaustively verify all 119 non-identity permutations diverge cleanly."""
    witnesses = [
        build_base_tx(attested=False, epi_readings=0, proposition=None, site=None),  # (1,2)
        build_base_tx(attested=False, m_epi=None, proposition=None, site=None),      # (1,3)
        build_base_tx(reopen_sealed=True, m_epi=50_000),                             # (1,4)
        build_base_tx(reopen_sealed=True, m_epi=101_000),                            # (1,5)
        build_base_tx(epi_readings=0, m_epi=None, proposition=None, site=None),      # (2,3)
        build_base_tx(epi_readings=0, m_epi=50_000),                                 # (2,4)
        build_base_tx(epi_readings=0, m_epi=101_000),                                # (2,5)
        build_base_tx(m_epi=None, m_vital=50_000, proposition=2, site=4),            # (3,4)
        build_base_tx(m_epi=None, m_vital=101_000, proposition=None, site=4),        # (3,5)
        build_base_tx(m_epi=50_000),                                                 # (4,5)
    ]
    canonical_outcomes = [accept_oracle(w, (1, 2, 3, 4, 5), unguarded=False) for w in witnesses]
    separating = 0
    for perm in permutations((1, 2, 3, 4, 5)):
        perm_outcomes = [accept_oracle(w, perm, unguarded=True) for w in witnesses]
        if perm == (1, 2, 3, 4, 5):
            _require(perm_outcomes == canonical_outcomes, "canonical guarded/unguarded mismatch")
        else:
            _require(perm_outcomes != canonical_outcomes, f"permutation {perm} failed to separate")
            separating += 1
    _require(separating == 119, f"expected 119 separating permutations, got {separating}")
    collapse_w = witnesses[9]  # (4, 5): m_epi = 50_000 < accept_threshold = 100_000
    _require(
        accept_oracle(collapse_w, (1, 2, 3, 4, 5), unguarded=False).verdict == VERDICT_COLLAPSE,
        "canonical (4,5) witness did not return Collapse",
    )
    _require(
        accept_oracle(collapse_w, (1, 2, 3, 5, 4), unguarded=False).verdict == VERDICT_INTERIOR,
        "guarded (1,2,3,5,4) witness did not return Interior",
    )
    _require(
        accept_oracle(collapse_w, (1, 2, 3, 5, 4), unguarded=True).verdict == VERDICT_BOUNDARY,
        "unguarded (1,2,3,5,4) witness did not return Boundary",
    )
    return separating


LEAN_REGIME_MAP = {
    "transTriadicKeystone": "Trans-Triadic Keystone",
    "governanceAxialExposure": "Governance Axial Exposure",
    "vitalAxialExposure": "Vital Axial Exposure",
    "epistemicAxialExposure": "Epistemic Axial Exposure",
    "pureEpistemicConcentration": "Pure Epistemic Concentration",
}


def _extract_lean_list_literal(text: str, def_name: str) -> str:
    """Extract the top-level `[ ... ]` literal assigned to `def <def_name>`."""
    m = re.search(rf"\bdef\s+{re.escape(def_name)}\s*:[^:=]*:=\s*\[", text)
    _require(m is not None, f"could not locate `def {def_name}` list literal")
    start = m.end() - 1
    depth = 0
    in_str = False
    escape = False
    for idx in range(start, len(text)):
        ch = text[idx]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return text[start + 1 : idx]
    raise AssertionError(f"unterminated list literal for `def {def_name}`")


def _parse_vector_row_schema() -> dict[str, int]:
    """Parse `VectorRow` integer field defaults from `VectorsSchema.lean`."""
    text = VECTORS_SCHEMA_PATH.read_text(encoding="utf-8")
    m = re.search(r"structure\s+VectorRow\s+where(.*?)\bderiving\b", text, re.DOTALL)
    _require(m is not None, "could not find `structure VectorRow` in VectorsSchema.lean")
    defaults: dict[str, int] = {}
    has_id = False
    for line in m.group(1).splitlines():
        s = line.strip()
        if not s:
            continue
        if re.fullmatch(r"id\s*:\s*String", s):
            has_id = True
            continue
        fm = re.fullmatch(r"([a-z_][a-z0-9_]*)\s*:\s*Int\s*:=\s*(-?\d+)", s)
        _require(fm is not None, f"unexpected VectorRow field line: {s!r}")
        defaults[fm.group(1)] = int(fm.group(2))
    _require(has_id and len(defaults) == 36, f"expected id + 36 Int fields, got {len(defaults)}")
    return defaults


def _parse_lean_vector_records(
    text: str,
    def_name: str,
    defaults: dict[str, int],
) -> list[dict[str, int | str]]:
    """Parse Lean `VectorRow` struct literals from `def <def_name>`."""
    body = _extract_lean_list_literal(text, def_name)
    records: list[dict[str, int | str]] = []
    pos = 0
    while pos < len(body):
        start = body.find("{", pos)
        if start == -1:
            break
        end = body.find("}", start + 1)
        _require(end != -1, f"unterminated struct literal in {def_name}")
        chunk = body[start + 1 : end]
        rec: dict[str, int | str] = dict(defaults)
        seen_keys: set[str] = set()
        for item in chunk.split(","):
            kv = item.strip()
            if not kv:
                continue
            km = re.fullmatch(r'([a-z_][a-z0-9_]*)\s*:=\s*(?:"([^"]*)"|(-?\d+))', kv)
            _require(km is not None, f"unparsable field assignment {kv!r} in {def_name}")
            key = km.group(1)
            _require(key not in seen_keys, f"duplicate key {key!r} in {def_name}")
            seen_keys.add(key)
            if km.group(2) is not None:
                _require(key == "id", f"string literal assigned to non-id field {key!r}")
                rec[key] = km.group(2)
            else:
                _require(key in defaults, f"unknown VectorRow field {key!r} in {def_name}")
                rec[key] = int(km.group(3))
        _require("id" in seen_keys, f"missing `id` in record of {def_name}")
        records.append(rec)
        pos = end + 1
    return records


def parse_all_vectors_kv() -> list[dict[str, int | str]]:
    """Parse all 60 records from `crates/stoch-core/vectors.kv`."""
    rows: list[dict[str, int | str]] = []
    for raw in VECTORS_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        rec: dict[str, int | str] = {}
        for token in line.split():
            k, v = token.split("=", 1)
            _require(k not in rec, f"duplicate key {k!r} in vectors.kv line {line!r}")
            rec[k] = v if k == "id" else int(v)
        _require("id" in rec and "fn" in rec, f"missing id/fn in vectors.kv line {line!r}")
        rows.append(rec)
    return rows


def verify_vectors_kv_lean_parity() -> int:
    """Verify 60/60 row-by-row parity between `vectors.kv` and `Vectors*.lean`."""
    defaults = _parse_vector_row_schema()
    kv_rows = parse_all_vectors_kv()
    _require(len(kv_rows) == 60, f"expected 60 rows in vectors.kv, got {len(kv_rows)}")

    step_text = VECTORS_STEP_PATH.read_text(encoding="utf-8")
    ad_text = VECTORS_ACCEPT_DIAG_PATH.read_text(encoding="utf-8")
    barrel_text = VECTORS_BARREL_PATH.read_text(encoding="utf-8")

    _require(
        re.search(
            r"def\s+allVectors\s*:\s*List\s+VectorRow\s*:=\s*"
            r"stepVectors\s*\+\+\s*sealVectors\s*\+\+\s*acceptVectors\s*\+\+\s*diagnoseVectors\b",
            barrel_text,
        )
        is not None,
        "Vectors.lean allVectors definition mismatch",
    )

    lean_step = _parse_lean_vector_records(step_text, "stepVectors", defaults)
    lean_seal = _parse_lean_vector_records(step_text, "sealVectors", defaults)
    lean_accept = _parse_lean_vector_records(ad_text, "acceptVectors", defaults)
    lean_diag = _parse_lean_vector_records(ad_text, "diagnoseVectors", defaults)
    _require((len(lean_step), len(lean_seal), len(lean_accept), len(lean_diag)) == (28, 4, 21, 7), "Lean vector group counts mismatch")

    lean_rows = lean_step + lean_seal + lean_accept + lean_diag
    _require(len(lean_rows) == 60, f"expected 60 Lean vector rows, got {len(lean_rows)}")
    lean_by_id = {str(r["id"]): r for r in lean_rows}
    _require(len(lean_by_id) == 60, "duplicate IDs in Vectors*.lean")

    kv_by_id = {str(r["id"]): r for r in kv_rows}
    _require(len(kv_by_id) == 60, "duplicate IDs in vectors.kv")
    expected_ids = (
        {f"s{i:02d}" for i in range(1, 29)}
        | {f"a{i:02d}" for i in range(1, 22)}
        | {f"d{i:02d}" for i in range(1, 8)}
        | {f"f{i:02d}" for i in range(1, 5)}
    )
    _require(set(kv_by_id) == expected_ids, f"unexpected vectors.kv IDs: {set(kv_by_id) ^ expected_ids}")
    _require(set(lean_by_id) == expected_ids, f"unexpected Lean IDs: {set(lean_by_id) ^ expected_ids}")

    all_keys = ["id", *defaults.keys()]
    for vid in sorted(expected_ids):
        kv_rec = kv_by_id[vid]
        lean_rec = lean_by_id[vid]
        for key in all_keys:
            kv_val = kv_rec.get(key, defaults[key]) if key != "id" else kv_rec["id"]
            lean_val = lean_rec[key]
            _require(kv_val == lean_val, f"vector {vid} field {key!r}: vectors.kv={kv_val!r} != Lean={lean_val!r}")
        extra_kv = set(kv_rec) - set(all_keys)
        _require(not extra_kv, f"vector {vid} has unknown keys in vectors.kv: {sorted(extra_kv)}")

    return len(lean_rows)


def _idx_to_qid(idx: int) -> str:
    return f"S{idx // 5 + 1}R{idx % 5 + 1}"


def _parse_lean_meta_table() -> tuple[dict[str, dict], list[tuple[str, str]]]:
    """Parse 5-row dual Stratum 0 `tableB0` and 4 directed `gMetaEdges` from Lean."""
    text = TOPOLOGY_TABLE_PATH.read_text(encoding="utf-8")
    body = _extract_lean_list_literal(text, "tableB0")
    row_re = re.compile(
        r"⟨\s*(\d+)\s*,\s*(\d+)\s*,\s*\.([A-Za-z0-9_]+)\s*,\s*"
        r"(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*⟩"
    )
    rows: dict[str, dict] = {}
    for m in row_re.finditer(body):
        idx = int(m.group(1))
        qid = f"S0R{idx + 1}"
        reg_key = m.group(3)
        _require(reg_key in LEAN_REGIME_MAP, f"{qid}: unknown regime {reg_key!r}")
        rows[qid] = {
            "chapter": int(m.group(2)),
            "regime": LEAN_REGIME_MAP[reg_key],
            "fiber": int(m.group(4)),
            "e2e": int(m.group(5)),
            "contig": int(m.group(6)),
        }
    _require(len(rows) == 5, f"expected 5 rows in Lean tableB0, got {len(rows)}")

    cg_text = CONE_GRAPH_DATA_PATH.read_text(encoding="utf-8")
    gm_body = _extract_lean_list_literal(cg_text, "gMetaEdges")
    gm_edges = [
        (f"S0R{int(m.group(1)) + 1}", f"S0R{int(m.group(2)) + 1}")
        for m in re.finditer(r"\(\s*metaIdx\s+(\d+)\s*,\s*metaIdx\s+(\d+)\s*\)", gm_body)
    ]
    _require(len(gm_edges) == 4, f"expected 4 gMetaEdges in ConeGraphData.lean, got {len(gm_edges)}")
    return rows, gm_edges


def _parse_lean_topology_table() -> tuple[dict[str, str], dict[str, dict]]:
    """Parse `stratumAnchors` and 35-row Quotient 1 `tableB1` from `TopologyTable.lean`."""
    text = TOPOLOGY_TABLE_PATH.read_text(encoding="utf-8")

    anchors_body = _extract_lean_list_literal(text, "stratumAnchors")
    anchors: dict[str, str] = {}
    for m in re.finditer(r"\(\s*\.s([1-7])\s*,\s*\.t([1-7])\s*\)", anchors_body):
        anchors[f"S{m.group(1)}"] = f"T{m.group(2)}"
    _require(len(anchors) == 7, f"expected 7 stratumAnchors in TopologyTable.lean, got {len(anchors)}")

    table_body = _extract_lean_list_literal(text, "tableB1")
    row_re = re.compile(
        r"⟨\s*(\d+)\s*,\s*(\d+)\s*,\s*\.s([1-7])\s*,\s*\.t([1-7])\s*,\s*"
        r"\.([A-Za-z0-9_]+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*⟩"
    )
    rows: dict[str, dict] = {}
    for m in row_re.finditer(table_body):
        idx = int(m.group(1))
        qid = _idx_to_qid(idx)
        regime_key = m.group(5)
        _require(regime_key in LEAN_REGIME_MAP, f"{qid}: unknown regime {regime_key!r}")
        _require(qid not in rows, f"duplicate quotient {qid} in TopologyTable.lean")
        rows[qid] = {
            "quotient": qid,
            "chapter": int(m.group(2)),
            "stratum": f"S{m.group(3)}",
            "anchor": f"T{m.group(4)}",
            "regime": LEAN_REGIME_MAP[regime_key],
            "fiber": int(m.group(6)),
            "endo": int(m.group(7)),
            "exo": int(m.group(8)),
        }
    _require(len(rows) == 35, f"expected 35 rows in TopologyTable.lean, got {len(rows)}")
    return anchors, rows


def _parse_lean_g1_edges() -> list[tuple[str, str]]:
    """Parse all 83 directed `G1` edges from `ConeGraphData.lean`."""
    text = CONE_GRAPH_DATA_PATH.read_text(encoding="utf-8")
    body = _extract_lean_list_literal(text, "g1Edges")
    edges = [
        (_idx_to_qid(int(m.group(1)) - 1), _idx_to_qid(int(m.group(2)) - 1))
        for m in re.finditer(r"\(\s*layer\s+(\d+)\s*,\s*layer\s+(\d+)\s*\)", body)
    ]
    _require(len(edges) == 83, f"expected 83 G1 edges in ConeGraphData.lean, got {len(edges)}")
    _require(len(set(edges)) == 83, "duplicate G1 edges in ConeGraphData.lean")
    return edges


def verify_topology_and_g1_lean_parity() -> tuple[int, int, dict]:
    """Verify Appendix B / `check_graphs.py` and Lean `TopologyTable` / `ConeGraphData` parity.

    Under `canonical-64`, chapters carry zero quotient blockquotes and Appendix B.2 lists
    aggregate cardinalities rather than enumerating all 83 directed `G1` edges, so `G1`
    edge parity compares `ConeGraphData.lean::g1Edges` against the frozen archival `G1`
    edge oracle `tools._stoch_corpus._CANONICAL_G1_PARENTS`.
    """
    _require(3 * (3 - 1) + 1 == 7, "3*(3-1)+1 == 7 failed")
    graph_report = cg.validate_graphs()
    _require(
        graph_report["summary"]["blocking_count"] == 0,
        f"check_graphs.py reported blocking defects: {graph_report['blocking']}",
    )

    qs_md = graph_report["quotients"]
    lean_anchors, lean_b1 = _parse_lean_topology_table()
    lean_b0, lean_gmeta = _parse_lean_meta_table()
    _require(
        sorted(lean_gmeta) == [("S0R1", "S0R2"), ("S0R1", "S0R3"), ("S0R1", "S0R4"), ("S0R1", "S0R5")],
        f"unexpected gMetaEdges in Lean: {lean_gmeta}",
    )
    _require(len(lean_b0) == 5 and sum(r["fiber"] for r in lean_b0.values()) == 35, "Lean tableB0 sum != 35")
    for qid, expected_ch, expected_e2e, expected_ctg in (
        ("S0R1", 51, 3, 0),
        ("S0R2", 52, 0, 3),
        ("S0R3", 53, 0, 2),
        ("S0R4", 54, 2, 0),
        ("S0R5", 55, 0, 0),
    ):
        lr = lean_b0[qid]
        _require(
            (lr["chapter"], lr["e2e"], lr["contig"]) == (expected_ch, expected_e2e, expected_ctg),
            f"{qid} Lean tableB0 mismatch: {lr}",
        )
    _require(
        lean_anchors == cg.STRATUM_ANCHORS,
        f"stratumAnchors mismatch: Lean={lean_anchors} != check_graphs={cg.STRATUM_ANCHORS}",
    )

    _require(set(qs_md) == set(lean_b1) == {f"S{s}R{r}" for s in range(1, 8) for r in range(1, 6)}, "Table B.1 vs Lean quotient IDs mismatch")
    for qid in sorted(lean_b1):
        md_row = qs_md[qid]
        lean_row = lean_b1[qid]
        for field in ("quotient", "chapter", "stratum", "anchor", "regime", "fiber", "endo", "exo"):
            _require(
                lean_row[field] == md_row[field],
                f"{qid} {field} mismatch: Lean={lean_row[field]!r} != Appendix B={md_row[field]!r}",
            )

    is_canonical = graph_report["summary"].get("layout") == "canonical-64"
    if is_canonical:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        # Frozen archival G1 edge oracle: canonical-64 chapters carry no quotient blockquotes
        # and Appendix B.2 reports aggregate cardinalities rather than all 83 directed edges.
        from tools._stoch_corpus import _CANONICAL_G1_PARENTS

        md_edges = sorted(
            (parent, qid)
            for qid, parents in _CANONICAL_G1_PARENTS.items()
            for parent in parents
        )
        edge_src = "archival G1 oracle"
    else:
        md_edges = sorted(
            (parent, qid)
            for qid, ch in qs_md.items()
            for parent in ch["parents"]
        )
        edge_src = "chapter G1"
    lean_edges = sorted(_parse_lean_g1_edges())
    _require(len(md_edges) == 83, f"expected 83 {edge_src} edges, got {len(md_edges)}")
    _require(
        lean_edges == md_edges,
        f"G1 edge mismatch: only_in_lean={set(lean_edges) - set(md_edges)}, "
        f"only_in_{edge_src.replace(' ', '_')}={set(md_edges) - set(lean_edges)}",
    )
    regime_counts: dict[str, int] = {}
    for row in qs_md.values():
        regime_counts[row["regime"]] = regime_counts.get(row["regime"], 0) + 1
    return len(lean_b1), len(lean_edges), {**graph_report["summary"], "regimes": regime_counts}


def verify_phase4_lean_modules_present() -> int:
    """Verify Phase 4 Lean modules exist and are imported in `Stochology.lean`."""
    _require(LEAN_BARREL_PATH.is_file(), f"missing Lean barrel file: {LEAN_BARREL_PATH}")
    barrel_lines = {
        line.strip()
        for line in LEAN_BARREL_PATH.read_text(encoding="utf-8").splitlines()
    }
    for mod in PHASE4_LEAN_MODULES:
        mod_path = LEAN_DIR / f"{mod}.lean"
        _require(mod_path.is_file(), f"missing Phase 4 Lean module: {mod_path}")
        import_stmt = f"import Stochology.{mod}"
        _require(
            import_stmt in barrel_lines,
            f"missing {import_stmt!r} in {LEAN_BARREL_PATH}",
        )
    return len(PHASE4_LEAN_MODULES)


def main() -> int:
    """Run all formal-invariant checks and print concise verification output."""
    n_vec = verify_vectors_and_contingency()
    n_all_vec = verify_vectors_kv_lean_parity()
    n_sep = verify_non_commutation()
    n_lean_b1, n_g1_edges, gsum = verify_topology_and_g1_lean_parity()
    print(f"vectors_conformance: PASS ({n_vec}/21 fn=1 rows + 5x contingency invariance)")
    print(f"vectors_kv_lean_parity: PASS ({n_all_vec}/60 rows verbatim parity)")
    print(f"stage_non_commutation: PASS ({n_sep}/119 non-identity stage permutations separated)")
    print(
        f"table_b1_j73_parity: PASS ({gsum['quotients']} quotients, {gsum['configurations']} configs "
        f"[{gsum['endogenous']}/{gsum['exogenous']}], {gsum['j73_edges']} J(7,3) edges, "
        f"{gsum['p7_j73_edges']} P7□J(7,3), {gsum['k7_j73_edges']} K7□J(7,3), "
        f"regimes={sorted(gsum['regimes'].values(), reverse=True)})"
    )
    print(f"topology_g1_lean_parity: PASS (5/5 Table B.0a, 4/4 G_meta, {n_lean_b1}/35 Table B.1 rows, {n_g1_edges}/83 G1 edges)")
    n_p4 = verify_phase4_lean_modules_present()
    print(f"phase4_lean_modules: PASS ({n_p4}/3 present and imported in Stochology.lean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
