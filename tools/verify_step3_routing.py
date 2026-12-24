#!/usr/bin/env python3
"""Deterministic oracle for the ch41 Step 3 routing table (O0.1).

The book's Step 3 is a lexicographic decision over four signals:

  attestation  in {attested, unverified}
  lethal       in {False, True}        (binary lethal-omission impasse)
  ordering     in {L_gt_C, L_eq_C_lt_U, U_le_C, strict_straddle}
  reversible   in {True, False}        (D_rev: divisible, linear, reversible)
  tamper       in {False, True}        (clock tampering / alarm corruption)

This script enumerates the whole finite domain and checks the table as
written in book-src/41-the-triad-and-the-minimum.md:

  R1  unverified attestation           -> Regime III-A / Quarantine(T7) (III-B on tampering)
  RT  active tampering / alarm corruption -> Regime III-B (Step 2 precedence)
  R2  lethal impasse                   -> standpoint governance escalation (LethalOmissionImpasse)
  R3  L_t > C, or L_t = C < U_t        -> Regime I-A
  R4  U_t <= C and attested            -> Regime I-B
  R5  L_t < C < U_t with D_rev         -> Regime II
  R6  L_t < C < U_t without D_rev      -> probe refusal / irreversible probe refused

Invariants proved exhaustively:

  I1 totality      every state receives exactly one route
  I2 precedence    attestation outranks lethal, lethal outranks cost
  I3 no leakage    Regime I-B never takes a lethal or unverified state
  I4 no false probe Regime II only with D_rev on a strict straddle
  I5 no zero-probe  a strict straddle always leaves the cost comparison
                    with a defined action (probe, refusal, or escalation)

Exit code 0 means every invariant holds; 1 means a counterexample was found
and is printed with the offending state.

No third-party dependencies: the oracle must run in the Layer-0 image even
when numpy/sympy are unavailable.
"""

from __future__ import annotations

import itertools
import sys

ATTESTED = "attested"
UNVERIFIED = "unverified"

L_GT_C = "L_gt_C"
L_EQ_C_LT_U = "L_eq_C_lt_U"
U_LE_C = "U_le_C"
STRADDLE = "strict_straddle"

ORDERINGS = (L_GT_C, L_EQ_C_LT_U, U_LE_C, STRADDLE)

III_A = "III-A"
III_B = "III-B"
ESCALATE = "escalation"
I_A = "I-A"
I_B = "I-B"
II = "II"
REFUSE = "refusal"


def route(state):
    """Return the route for one state, evaluated top to bottom as the table does."""
    att, lethal, ordering, rev, tamper = state
    if att == UNVERIFIED:
        # Tampering or an active alarm corruption escalates instead of quarantining.
        return III_B if tamper else III_A
    if tamper:
        # Step 2 already halts on active alarm corruption before any cost comparison.
        return III_B
    if lethal:
        return ESCALATE
    if ordering in (L_GT_C, L_EQ_C_LT_U):
        return I_A
    if ordering == U_LE_C:
        return I_B
    if ordering == STRADDLE and rev:
        return II
    if ordering == STRADDLE and not rev:
        return REFUSE
    raise AssertionError(f"unrouted state {state!r}")


def states():
    return list(itertools.product((ATTESTED, UNVERIFIED), (False, True), ORDERINGS, (True, False), (False, True)))


def check():
    failures = []
    seen = {}

    for st in states():
        r = route(st)
        if r is None:
            failures.append(("I1 totality", st, "no route"))
            continue
        # I1: a state maps to one route by construction; record for the count.
        seen[r] = seen.get(r, 0) + 1

        att, lethal, ordering, rev, tamper = st

        # I2: precedence. Attestation failure and tampering must never be outranked by lethal or cost.
        if att == UNVERIFIED and r not in (III_A, III_B):
            failures.append(("I2 precedence", st, f"attestation bypassed -> {r}"))
        if tamper and r != III_B:
            failures.append(("I2 precedence", st, f"tamper bypassed -> {r}"))
        # Lethal omission must never be answered by a cost regime or probe refusal.
        if lethal and att == ATTESTED and not tamper and r != ESCALATE:
            failures.append(("I2 precedence", st, f"lethal answered by {r}"))
        # I3: safe abstention cannot carry a lethal or unverified state.
        if r == I_B and (lethal or tamper or att != ATTESTED or ordering != U_LE_C):
            failures.append(("I3 no leakage", st, "I-B taken without clearance"))
        # I4: the probe needs attestation, no tamper/lethal impasse, a strict straddle, and reversibility.
        if r == II and not (att == ATTESTED and not tamper and not lethal and ordering == STRADDLE and rev):
            failures.append(("I4 no false probe", st, "II without straddle or D_rev"))
        # I5: a strict straddle must terminate in a defined probe/refusal/escalation action.
        if ordering == STRADDLE and r not in (III_A, III_B, ESCALATE, II, REFUSE):
            failures.append(("I5 no zero-probe", st, f"straddle routed to {r}"))

    return failures, seen


def main() -> int:
    failures, seen = check()
    total = sum(seen.values())
    print(f"step3 routing oracle: {total} states enumerated")
    for name in (III_A, III_B, ESCALATE, I_A, I_B, II, REFUSE):
        print(f"  {name:>10}: {seen.get(name, 0)}")
    if failures:
        print(f"FAIL: {len(failures)} invariant violation(s)")
        for inv, st, why in failures[:20]:
            print(f"  {inv}: {st} -> {why}")
        return 1
    print("PASS: totality, precedence, no-leakage, no-false-probe, no-zero-probe")
    return 0


if __name__ == "__main__":
    sys.exit(main())
