#!/usr/bin/env python3
r"""Deterministic semantic symbol-collision & LaTeX hygiene detector (Layer 0).

Complements .github/checks/structure.py without duplicating its 5-symbol
orthographic check_notation() gate. Focuses on:
  1. Thirteen semantic symbol-collision families (e/E, R, S, rho, tau, delta, K/k, V, W/M, alpha, H, Lambda, kappa)
     when multiple distinct senses coexist inside the same manuscript chapter.
  2. e-value (Ramdas test wealth) vs E-value (VanderWeele-Ding sensitivity) casing.
  3. Non-canonical LaTeX typography (_\text{...} subscript drift or \operatorname
     on canonical operator/subscript tokens) outside SVG figures and code fences.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from _common import add_report_args, emit_cli_report, resolve_files, strip_non_prose

# Macro drifts beyond structure.py's 5-symbol check (focused on subscripts/operators)
BLOCKING_LATEX_DRIFT = [
    (r"(?:_|\\_)\{?\\text\{(?:epi|vital|gov|Leontief|DEFF|TTS|TTR|CRPS|CORP|PRI|CVaR|EVPI|SEV|PPV)\}",
     "Use \\mathrm{...} instead of \\text{...} in canonical math subscripts"),
    (r"\\operatorname\{(?:DEFF|TTS|TTR|CRPS|CORP|PRI|CVaR|EVPI|SEV)\}",
     "Use \\mathrm{...} instead of \\operatorname{...} for canonical operators"),
]
_COMPILED_LATEX_DRIFT = [(re.compile(pat), msg) for pat, msg in BLOCKING_LATEX_DRIFT]
_E_VALUE_RE = re.compile(r"(?<![A-Za-z`])E-value(?![s\w])")

# Semantic collision families: sense_label -> regex inside stripped text/math
COLLISION_FAMILIES: dict[str, dict[str, str]] = {
    "e/E": {
        "Euler exp(x)": r"\be\^\{|\be\^[-+a-zA-Z0-9]",
        "e-value / e-process": r"\*e\*-value|\*e\*-process|\*e\*-BH|e\\?_\{?[it]\}?|E\\?_\{?t\}?|E\\?_\{?\\mathrm\{trip\}\}?",
        "VanderWeele E-value": r"\$E\$-value|\bE-value\b",
        "Evidence clue (E)": r"\bclue\s+\$?E\$?|\bP\(E\s*\\mid|\bW\(E;",
    },
    "R": {
        "Vital reserve (R_t / R_res)": r"R\\?_\{?(?:t|res|\\mathrm\{res\})\}?",
        "Selection indicator (rho_{R,Y} / R=1)": r"\\rho\\?_\{R,Y\}|\bR\s*=\s*1\b",
        "Epidemiological (R_0 / R_t)": r"\bR\\?_0\b|reproduction\s+number",
        "Refusals (R_1-R_3)": r"\$?R\\?_1\$?\s*[–-]\s*\$?R\\?_3\$?|Ethical\s+Refusal",
        "Lakatos deflation (R_Lakatos)": r"R\\?_\{?\\mathrm\{Lakatos\}\}?",
    },
    "S": {
        "Triad axis (S_epi/vital/gov)": r"S\\?_\{?\\mathrm\{(?:epi|vital|gov)\}\}?",
        "Stratum (S1-S7)": r"`?S[1-7]`?",
        "Entropy (S)": r"\bentropy\b[^.\n]{0,40}\$S\$",
        "Susceptible / Stock (S_k)": r"S\\?_k|\bSusceptible\b",
    },
    "rho": {
        "Data-defect (rho_{R,Y})": r"\\rho\\?_\{?R,Y\}?",
        "Queue utilization (rho=lambda/mu)": r"\\rho/(?:1\s*-\s*\\rho)|heavy-traffic|utilization[^.\n]{0,30}\\rho",
        "Intra-cluster (rho_I / rho_cl)": r"\\rho\\?_\{?(?:I|cl|\\mathrm\{cl\})\}?",
        "Cognitive load (rho_cog)": r"\\rho\\?_\{?\\mathrm\{cog\}\}?",
    },
    "tau": {
        "Acceptance thresholds (tau_acc)": r"\\tau\\?_\{?\\mathrm\{acc\}\}?|\\boldsymbol\{\\tau\}",
        "Latencies (tau_detect/delib/fast/cog)": r"\\tau\\?_\{?\\mathrm\{(?:detect|delib|actuate|fast|bureaucratic|cog)\}\}?",
        "Lorenz horizon (tau_L)": r"\\tau\\?_L\b",
        "Delay ceiling (tau^NL-Q)": r"\\bar\{\\tau\}",
        "Basin tolerance (tau_tol)": r"\\tau\\?_\{?\\mathrm\{tol\}\}?",
    },
    "delta": {
        "Status discount (delta_status)": r"\\delta\\?_\{?\\mathrm\{status\}\}?",
        "Frontier band (delta_band)": r"\\delta\\?_\{?\\mathrm\{band\}\}?",
        "Minimum effect (delta_min)": r"\\delta\\?_\{?\\min\}?",
        "DP slack (eps, delta)": r"\\varepsilon,\s*\\delta",
    },
    "K/k": {
        "Contractual cap (X ^ K)": r"X\s*\\wedge\s*K|\(X\s*-\s*K\)",
        "Hill tail cutoff (k)": r"Hill\s+cutoff[^.\n]{0,20}k|Hill\s+estimator",
        "Hypothesis budget (K_max)": r"K\\?_\{?\\max\}?",
        "Carrying capacity / Keynes K": r"K\\sqrt\{1\s*-\s*4H|\bK\s*/\s*\(K\s*\+\s*I",
    },
    "V": {
        "Keynes evidential weight V": r"V\(n\\?_\{?\\mathrm\{eff\}\}?\)|K/\(K\s*\+\s*I\\?_0\)",
        "Kramers barrier (Delta V)": r"\\Delta\s*V",
        "Lebesgue volume (V_min)": r"V\\?_\{?\\min\}?",
        "Vital count in (E,V,G)": r"\(E,\s*V,\s*G\)",
    },
    "W/M": {
        "Calendar horizon (W)": r"(?<![A-Za-z\\])W\s*>\s*0|S\(W[;,]",
        "Wealth / Brownian trajectory (W_t)": r"(?<![A-Za-z\\])(?:d)?W\\?_t(?![A-Za-z])",
        "Queue wait / Equity / Allostatic wear (W_q / W_eq / W_allostatic)": r"W\\?_\{?(?:q|eq|\\mathrm\{allostatic\})",
        "Turing-Good deciban weight (W)": r"W\([^)\n]{1,24}\)",
        "Multiplier / Absorption / Depth / SDF (M)": r"M\\?_\{?\\mathrm\{(?:Leontief|Common)\}\}?|M\(B,\s*\\mathrm\{TTS\}|\bmarket\s+depth\s+\$?M\$?|stochastic\s+discount\s+factor[^.\n]{0,20}\$M\$|\bthroughput\s+multiplier[^.\n]{0,20}\$M\$",
    },
    "alpha": {
        "Pareto tail exponent (alpha)": r"Pareto[^.\n]{0,40}\\alpha|\b(?:tail|L[ée]vy)[^.\n]{0,30}\\alpha|\\alpha\\?_\{?\\mathrm\{Hill\}\}?",
        "Test / Type I / hoop / window / epoch level (alpha_test / alpha_win)": r"\\alpha\\?_\{?\\mathrm\{(?:test|hoop|win)\}(?:,\s*\\ell)?\}?|(?:level|marginal)[- ]\$\\alpha\$|[zt]\\?_\{?[^}\n]*1\s*-\s*\\alpha(?![A-Za-z_\\])|1\s*-\s*\\alpha(?![A-Za-z_\\])|n\\?_\{?\\mathrm\{req\}\}?\\?\(\\alpha(?![A-Za-z_\\])",
        "Recognition / PRI (alpha_recog / alpha_PRI)": r"\\alpha\\?_\{?\\mathrm\{(?:recog|PRI)\}\}?",
        "Affine / tolerance / info-gap slope (alpha_a / bar-alpha_aff / alpha_tol / alpha_IG)": r"\\alpha\\?_a|\\bar\{\\alpha\}\\?_\{?\\mathrm\{aff\}\}?|\\alpha\\?_\{?\\mathrm\{(?:tol|IG)\}\}?",
    },
    "H": {
        "Hamiltonian (H(q, p))": r"H\([^)\n]*\\mathbf\{q\}|H\(q,\s*p\)|\\partial\s*H\s*/\s*\\partial|Hamiltonian[^.\n]{0,40}\$H\b",
        "Shannon entropy (H(X) / H_max)": r"H\\?_\{?\\max\}?|H\((?:X|Y|\\mathcal\{[A-Z]\})(?:\s*\\mid|\s*,|\))|Shannon\s+entropy[^.\n]{0,40}\$H\b",
        "Constant-quota harvest (H / D(H))": r"D\(H\)|4H/\(rK\)|4H\}\{rK\}|rK/4|harvest[^.\n]{0,30}\$H\$",
        "Hurst exponent (H)": r"Hurst[^.\n]{0,40}\$H\b|n\^\{?H\}?|2H\s*-\s*1|c\\?_H\b",
        "Statistical hypothesis (H_0 / H_1 / H_k)": r"\bH\\?_\{?[01k]\}?\b|\bH\\?_\{0,k\}|[Hh]ypothesis\s+\$?H\$?|\\mathbb\{P\}\([^)\n]*H(?![a-zA-Z])",
        "Cone homomorphism / horizon (mathcal{H}(Q_i) / H_mix)": r"\\mathcal\{H\}\(|H\\?_\{?\\mathrm\{mix\}\}?|aspect\s+depth\s+\$?H\$?",
    },
    "Lambda": {
        "Eigenvalue matrix (Q Lambda Q^T)": r"Q\s*\\Lambda\s*Q|\\Lambda\\?_\{?(?:diag|\\mathrm\{diag\})\}?|eigenvalue[^.\n]{0,40}\\Lambda",
        "Cross-axis deficit coupling (Lambda_ab)": r"\\Lambda\\?_\{?ab\}?",
        "Likelihood ratio / odds sensitivity / growth rate (Lambda_t / Lambda)": r"\\Lambda\\?_\{?(?:t|1\s*-\s*q)\}?|likelihood\s+ratio[^.\n]{0,30}\\Lambda|odds[- ]ratio\s+sensitivity[^.\n]{0,20}\\Lambda|growth\s+rate[^.\n]{0,20}\\Lambda|\\Lambda\s*/\s*\(\\Lambda\s*\+\s*1\)",
        "Cosmological / cutoff scale (Lambda)": r"(?:cosmological\s+constant|cutoff\s+scale|UV\s+cutoff)[^.\n]{0,30}\\Lambda|\\Lambda[^.\n]{0,30}(?:cosmological|cutoff)",
    },
    "kappa": {
        "Condition number (kappa_2 / kappa(A))": r"\\kappa\\?_\{?2\}?\(|\\kappa\([AX]\)|condition\s+number[^.\n]{0,30}\\kappa",
        "Performative RRM / selection modulus (kappa_RRM / kappa_sel)": r"\\kappa\\?_\{?(?:\\mathrm\{(?:RRM|sel)\}|RRM|sel)\}?",
        "Menger vertex connectivity (kappa_v(G))": r"\\kappa\\?_\{?v\}?\(",
        "Precautionary cost / bit weights (kappa_prec / kappa_a)": r"\\kappa\\?_\{?(?:\\mathrm\{(?:prec|epi|vital|gov)\}|prec|a)\}?",
        "Headroom / impact / spillover sensitivity (kappa)": r"\\kappa\s*>\s*1\b|\\kappa\\mkern3mu\s*A\(B\)|\\kappa\s*B\\?_\{?A,t\}?|sensitivity\s+\$?\\kappa\s*>\s*0",
        "Curvature (kappa)": r"curvature[^.\n]{0,30}\\kappa|\\kappa[^.\n]{0,30}curvature",
    },
}

_COMPILED_COLLISIONS: dict[str, list[tuple[str, re.Pattern[str]]]] = {
    family: [(sense_name, re.compile(pat)) for sense_name, pat in senses.items()]
    for family, senses in COLLISION_FAMILIES.items()
}

# Sound necessary substring pre-filters: pat.search(cleaned) can match only if
# at least one literal in the tuple is present in `cleaned`.
_SENSE_LITERALS: dict[tuple[str, str], tuple[str, ...]] = {
    ("e/E", "Euler exp(x)"): ("e^",),
    ("e/E", "e-value / e-process"): ("*e*-", "e_", "e\\_", "E_", "E\\_"),
    ("e/E", "VanderWeele E-value"): ("E$-value", "E-value"),
    ("e/E", "Evidence clue (E)"): ("clue", "P(E", "W(E;"),
    ("R", "Vital reserve (R_t / R_res)"): ("R_", "R\\_"),
    ("R", "Selection indicator (rho_{R,Y} / R=1)"): ("\\rho", "="),
    ("R", "Epidemiological (R_0 / R_t)"): ("R_0", "R\\_0", "reproduction"),
    ("R", "Refusals (R_1-R_3)"): ("R_1", "R\\_1", "Ethical"),
    ("R", "Lakatos deflation (R_Lakatos)"): ("Lakatos",),
    ("S", "Triad axis (S_epi/vital/gov)"): ("S_", "S\\_"),
    ("S", "Stratum (S1-S7)"): ("S1", "S2", "S3", "S4", "S5", "S6", "S7"),
    ("S", "Entropy (S)"): ("$S$",),
    ("S", "Susceptible / Stock (S_k)"): ("S_k", "S\\_k", "Susceptible"),
    ("rho", "Data-defect (rho_{R,Y})"): ("\\rho",),
    ("rho", "Queue utilization (rho=lambda/mu)"): ("\\rho", "heavy-traffic", "utilization"),
    ("rho", "Intra-cluster (rho_I / rho_cl)"): ("\\rho",),
    ("rho", "Cognitive load (rho_cog)"): ("\\rho",),
    ("tau", "Acceptance thresholds (tau_acc)"): ("\\tau",),
    ("tau", "Latencies (tau_detect/delib/fast/cog)"): ("\\tau",),
    ("tau", "Lorenz horizon (tau_L)"): ("\\tau",),
    ("tau", "Delay ceiling (tau^NL-Q)"): ("\\tau",),
    ("tau", "Basin tolerance (tau_tol)"): ("\\tau",),
    ("delta", "Status discount (delta_status)"): ("\\delta",),
    ("delta", "Frontier band (delta_band)"): ("\\delta",),
    ("delta", "Minimum effect (delta_min)"): ("\\delta",),
    ("delta", "DP slack (eps, delta)"): ("\\delta",),
    ("K/k", "Contractual cap (X ^ K)"): ("\\wedge", "(X"),
    ("K/k", "Hill tail cutoff (k)"): ("Hill",),
    ("K/k", "Hypothesis budget (K_max)"): ("\\max",),
    ("K/k", "Carrying capacity / Keynes K"): ("\\sqrt{1", "(K"),
    ("V", "Keynes evidential weight V"): ("V(n", "K/(K"),
    ("V", "Kramers barrier (Delta V)"): ("\\Delta",),
    ("V", "Lebesgue volume (V_min)"): ("\\min",),
    ("V", "Vital count in (E,V,G)"): ("(E,",),
    ("W/M", "Calendar horizon (W)"): ("S(W", ">"),
    ("W/M", "Wealth / Brownian trajectory (W_t)"): ("W_t", "W\\_t"),
    ("W/M", "Queue wait / Equity / Allostatic wear (W_q / W_eq / W_allostatic)"): ("W_", "W\\_"),
    ("W/M", "Turing-Good deciban weight (W)"): ("W(",),
    ("W/M", "Multiplier / Absorption / Depth / SDF (M)"): (
        "\\mathrm{Leontief}",
        "\\mathrm{Common}",
        "M(B,",
        "market",
        "stochastic",
        "throughput",
    ),
    ("alpha", "Pareto tail exponent (alpha)"): ("\\alpha",),
    ("alpha", "Test / Type I / hoop / window / epoch level (alpha_test / alpha_win)"): ("\\alpha",),
    ("alpha", "Recognition / PRI (alpha_recog / alpha_PRI)"): ("\\alpha",),
    ("alpha", "Affine / tolerance / info-gap slope (alpha_a / bar-alpha_aff / alpha_tol / alpha_IG)"): ("\\alpha",),
    ("H", "Hamiltonian (H(q, p))"): ("H(", "\\partial", "Hamiltonian"),
    ("H", "Shannon entropy (H(X) / H_max)"): ("H_", "H\\_", "H(X", "H(Y", "H(\\mathcal{", "Shannon"),
    ("H", "Constant-quota harvest (H / D(H))"): ("D(H)", "4H", "rK/4", "harvest"),
    ("H", "Hurst exponent (H)"): ("Hurst", "n^", "2H", "c_H", "c\\_H"),
    ("H", "Statistical hypothesis (H_0 / H_1 / H_k)"): ("H_0", "H\\_0", "H_1", "H\\_1", "H_k", "H\\_k", "H_{0", "H\\_{0", "hypothesis", "Hypothesis", "\\mathbb{P}("),
    ("H", "Cone homomorphism / horizon (mathcal{H}(Q_i) / H_mix)"): ("\\mathcal{H}(", "H_", "H\\_", "aspect depth"),
    ("Lambda", "Eigenvalue matrix (Q Lambda Q^T)"): ("\\Lambda",),
    ("Lambda", "Cross-axis deficit coupling (Lambda_ab)"): ("\\Lambda",),
    ("Lambda", "Likelihood ratio / odds sensitivity / growth rate (Lambda_t / Lambda)"): ("\\Lambda",),
    ("Lambda", "Cosmological / cutoff scale (Lambda)"): ("\\Lambda",),
    ("kappa", "Condition number (kappa_2 / kappa(A))"): ("\\kappa",),
    ("kappa", "Performative RRM / selection modulus (kappa_RRM / kappa_sel)"): ("\\kappa",),
    ("kappa", "Menger vertex connectivity (kappa_v(G))"): ("\\kappa",),
    ("kappa", "Precautionary cost / bit weights (kappa_prec / kappa_a)"): ("\\kappa",),
    ("kappa", "Headroom / impact / spillover sensitivity (kappa)"): ("\\kappa",),
    ("kappa", "Curvature (kappa)"): ("\\kappa",),
}


def scan_file(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    cleaned = strip_non_prose(raw)
    blocking: list[dict] = []
    collisions: list[dict] = []
    e_drift_lines: list[int] = []
    has_e_process = "e-process" in cleaned or "*e*-value" in cleaned
    has_drift_tok = "\\text{" in cleaned or "\\operatorname{" in cleaned
    has_eval_tok = has_e_process and "E-value" in cleaned

    if has_drift_tok or has_eval_tok:
        for line_no, line in enumerate(cleaned.splitlines(), 1):
            if has_drift_tok:
                for pat, msg in _COMPILED_LATEX_DRIFT:
                    for m in pat.finditer(line):
                        blocking.append({
                            "file": path.name,
                            "line": line_no,
                            "token": m.group(0),
                            "reason": msg,
                        })
            if (
                has_eval_tok
                and _E_VALUE_RE.search(line)
                and "VanderWeele" not in line
                and "confound" not in line.lower()
            ):
                e_drift_lines.append(line_no)

    # Check multi-sense collision families in the same file
    for family, senses in _COMPILED_COLLISIONS.items():
        present = [
            sense_name
            for sense_name, pat in senses
            if any(lit in cleaned for lit in _SENSE_LITERALS[(family, sense_name)])
            and pat.search(cleaned)
        ]
        if len(present) >= 2:
            collisions.append({
                "family": family,
                "senses": present,
            })

    return {
        "file": path.name,
        "blocking": blocking,
        "collisions": collisions,
        "e_casing_advisory_lines": e_drift_lines,
    }


def analyze(file_arg: str | None = None) -> dict:
    paths = [p for p in resolve_files(file_arg) if p.name != "SUMMARY.md"]
    results = [scan_file(p) for p in paths]
    total_blocking = sum(len(r["blocking"]) for r in results)
    hotspot_files = [r for r in results if r["collisions"] or r["e_casing_advisory_lines"]]
    family_counts: dict[str, int] = defaultdict(int)
    for r in results:
        for c in r["collisions"]:
            family_counts[c["family"]] += 1

    return {
        "summary": {
            "files_scanned": len(results),
            "blocking_count": total_blocking,
            "collision_hotspot_files": len(hotspot_files),
            "collision_family_counts": dict(sorted(family_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        },
        "blocking": [b for r in results for b in r["blocking"]],
        "hotspots": hotspot_files,
    }


def _compact_hotspot_cell(r: dict, prefix_len: int, max_row_len: int = 300) -> str:
    """Build a bounded-width collision summary satisfying the 10 bits/s ceiling."""
    parts: list[str] = []
    for c in r["collisions"]:
        short_senses = [s.split(" (", 1)[0].strip() for s in c["senses"]]
        shown = " vs ".join(short_senses[:2])
        if len(short_senses) > 2:
            shown += f" +{len(short_senses) - 2}"
        parts.append(f"**`{c['family']}`** ({shown})")
    if r["e_casing_advisory_lines"]:
        parts.append(f"**`E-value`** (L{','.join(str(x) for x in r['e_casing_advisory_lines'][:3])})")

    budget = max_row_len - prefix_len
    selected: list[str] = []
    for idx, part in enumerate(parts):
        rem = len(parts) - idx - 1
        suffix = f"; +{rem} more" if rem > 0 else ""
        candidate = "; ".join([*selected, part])
        if selected and len(candidate) + len(suffix) > budget:
            selected.append(f"+{len(parts) - idx} more")
            break
        if not selected and len(candidate) > budget:
            selected.append(part[: max(12, budget - 1)] + "…")
            break
        selected.append(part)
    return "; ".join(selected)


def format_markdown(report: dict, max_rows: int = 35) -> str:
    s = report["summary"]
    status = "PASS" if s["blocking_count"] == 0 else "FAIL"
    lines = ["# Semantic Notation & Symbol-Collision Audit", ""]
    lines.append(
        f"- **Status:** `{status}` · Scanned `{s['files_scanned']}` files · "
        f"`{s['blocking_count']}` blocking macro drifts · `{s['collision_hotspot_files']}` collision-hotspot files"
    )
    if s["collision_family_counts"]:
        lines.append(
            "- **Multi-Sense Family Counts (Advisory):** "
            + ", ".join(f"`{k}`={v}" for k, v in s["collision_family_counts"].items())
        )

    if report["blocking"]:
        lines.extend([
            "",
            "## Blocking LaTeX Typography Drifts",
            "",
            "| File | Line | Token | Repair Direction |",
            "| :--- | :---: | :--- | :--- |",
        ])
        for b in report["blocking"][:50]:
            lines.append(f"| `{b['file']}` | {b['line']} | `{b['token']}` | {b['reason']} |")

    if report["hotspots"]:
        lines.extend([
            "",
            "## Top Semantic Collision Hotspots (Advisory — Require Local Disambiguation)",
            "",
            "| File | Co-Occurring Symbol Families & Senses |",
            "| :--- | :--- |",
        ])
        ranked = sorted(report["hotspots"], key=lambda r: (-len(r["collisions"]), r["file"]))
        for r in ranked[:max_rows]:
            prefix = f"| `{r['file']}` | "
            summary = _compact_hotspot_cell(r, len(prefix) + 2)
            lines.append(f"{prefix}{summary} |")
        if len(ranked) > max_rows:
            lines.append(f"\n*Truncated {len(ranked) - max_rows} lower-density hotspot files to preserve cognitive budget.*")

    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Stochology semantic symbol collisions and LaTeX macro hygiene.")
    parser.add_argument("--file", help="Target chapter number or filename (e.g. 50 or 50-methodological-families-reflexivity.md)")
    add_report_args(parser)
    args = parser.parse_args()

    return emit_cli_report(analyze(args.file), format_markdown, args.out, as_json=args.json)


if __name__ == "__main__":
    raise SystemExit(main())
