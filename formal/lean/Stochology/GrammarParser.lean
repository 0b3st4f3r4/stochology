import Stochology.GrammarDefs

namespace Stochology.Grammar

def parseMode : List Tok → Option FrameMode × List Tok
  | .insulate :: r => (some .insulate, r) | .openK :: r => (some .openMode, r)
  | .reopen :: r => (some .reopen, r) | ts => (none, ts)

def parseType3 : List Tok → Bool × List Tok
  | .type3 :: r => (true, r) | ts => (false, ts)

def parseFraming : List Tok → Option (Framing × List Tok)
  | .frame :: r1 =>
    let (m, r2) := parseMode r1
    let (t3, r3) := parseType3 r2
    some ({ mode := m, type3 := t3 }, r3)
  | _ => none

def parseDeff : List Tok → Bool × List Tok
  | .deff :: r => (true, r) | ts => (false, ts)

def parseVintages : List Tok → Bool × List Tok
  | .vintages :: r => (true, r) | ts => (false, ts)

def parseCounting : List Tok → Option (Counting × List Tok)
  | .count :: .lbrack :: .scalar l :: .comma :: .scalar u :: .rbrack :: r1 =>
    let (d, r2) := parseDeff r1
    let (v, r3) := parseVintages r2
    some ({ interval := { l := l, u := u }, deff := d, vintages := v }, r3)
  | _ => none

def parseBrake : List Tok → Option (Bool × List Tok)
  | .brake :: .tts :: .ge :: .ttr :: r => some (true, r)
  | .brake :: _ => none
  | ts => some (false, ts)

def parseOps : List Tok → Option (List IoOp × List Tok)
  | .write :: .scope s :: r =>
    match parseOps r with | some (ops, r') => some (.write s :: ops, r') | none => none
  | .write :: _ => none
  | .read :: .scope s :: r =>
    match parseOps r with | some (ops, r') => some (.read s :: ops, r') | none => none
  | .read :: _ => none
  | ts => some ([], ts)

def parseBodyCore : List Tok → Option (Bool × List IoOp × List Tok)
  | .act :: .lex :: .lparen :: .survival :: .comma :: .minimaxRegret :: .rparen :: r1 =>
    match parseBrake r1 with
    | none => none
    | some (b, r2) => match parseOps r2 with | none => none | some (ops, r3) => some (b, ops, r3)
  | _ => none

theorem parseMode_le (ts : List Tok) : (parseMode ts).2.length ≤ ts.length := by
  cases ts with | nil => simp [parseMode] | cons t r => cases t <;> simp [parseMode]

theorem parseType3_le (ts : List Tok) : (parseType3 ts).2.length ≤ ts.length := by
  cases ts with | nil => simp [parseType3] | cons t r => cases t <;> simp [parseType3]

theorem parseDeff_le (ts : List Tok) : (parseDeff ts).2.length ≤ ts.length := by
  cases ts with | nil => simp [parseDeff] | cons t r => cases t <;> simp [parseDeff]

theorem parseVintages_le (ts : List Tok) : (parseVintages ts).2.length ≤ ts.length := by
  cases ts with | nil => simp [parseVintages] | cons t r => cases t <;> simp [parseVintages]

theorem parseFraming_lt {ts : List Tok} {f : Framing} {r : List Tok}
    (h : parseFraming ts = some (f, r)) : r.length < ts.length := by
  fun_cases parseFraming ts <;> simp_all [parseFraming]
  rename_i r1 m r2 x1 t3 r3 x2
  have h1 := parseType3_le r2
  have h2 := parseMode_le r1
  simp_all; omega

theorem parseCounting_lt {ts : List Tok} {c : Counting} {r : List Tok}
    (h : parseCounting ts = some (c, r)) : r.length < ts.length := by
  fun_cases parseCounting ts <;> simp_all [parseCounting]
  rename_i l u r1 d r2 x1 v r3 x2
  have h1 := parseVintages_le r2
  have h2 := parseDeff_le r1
  simp_all; omega

theorem parseBrake_le {ts : List Tok} {b : Bool} {r : List Tok}
    (h : parseBrake ts = some (b, r)) : r.length ≤ ts.length := by
  fun_cases parseBrake ts <;> simp_all [parseBrake] <;> omega

theorem parseOps_le : ∀ {ts : List Tok} {ops : List IoOp} {r : List Tok},
    parseOps ts = some (ops, r) → r.length ≤ ts.length := by
  intro ts
  fun_induction parseOps ts <;> intro _ _ h <;> simp_all <;> omega

theorem parseBodyCore_lt {ts : List Tok} {b : Bool} {ops : List IoOp} {r : List Tok}
    (h : parseBodyCore ts = some (b, ops, r)) : r.length < ts.length := by
  fun_cases parseBodyCore ts <;> simp_all [parseBodyCore]
  rcases h with ⟨_, _, rfl⟩
  have h1 := parseOps_le ‹_›
  have h2 := parseBrake_le ‹_›
  omega

def parseTail (ts : List Tok) : Option StepTail :=
  if ts.isEmpty then some .eof
  else if ts.head? == some .halt then (if ts.tail.isEmpty then some .halt else none)
  else
    match hf : parseFraming ts with
    | none => none
    | some (f, r1) =>
      match hc : parseCounting r1 with
      | none => none
      | some (c, r2) =>
        match hb : parseBodyCore r2 with
        | none => none
        | some (b, ops, r3) =>
          have _ : r3.length < ts.length :=
            Nat.lt_trans (parseBodyCore_lt hb) (Nat.lt_trans (parseCounting_lt hc) (parseFraming_lt hf))
          (parseTail r3).map (StepTail.next f c b ops)
termination_by ts.length

def parse (ts : List Tok) : Option Sentence :=
  match parseFraming ts with
  | none => none
  | some (f, r1) =>
    match parseCounting r1 with
    | none => none
    | some (c, r2) =>
      match parseBodyCore r2 with
      | none => none
      | some (b, ops, r3) =>
        (parseTail r3).map fun t => { framing := f, counting := c, body := { brake := b, ops := ops, tail := t } }

end Stochology.Grammar
