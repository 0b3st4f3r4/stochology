namespace Stochology.Grammar


inductive TokKind
  | frame | insulate | openK | reopen | type3
  | count | lbrack | scalar | comma | rbrack | deff | vintages
  | act | lex | lparen | survival | minimaxRegret | rparen
  | brake | tts | ge | ttr
  | write | read | scope | halt
  deriving DecidableEq, Repr

inductive Tok
  | frame | insulate | openK | reopen | type3
  | count | lbrack | scalar (val : Int) | comma | rbrack | deff | vintages
  | act | lex | lparen | survival | minimaxRegret | rparen
  | brake | tts | ge | ttr
  | write | read | scope (name : String) | halt
  deriving DecidableEq, Repr

inductive Lookahead | eof | tok (k : TokKind) deriving DecidableEq, Repr

inductive NonTerm
  | sentence | framing | optMode | optType3
  | counting | interval | optDeff | optVintages
  | body | decision | optBrake | brake | ops | write | read | tail | step
  deriving DecidableEq, Repr

def first : NonTerm → List TokKind
  | .sentence | .step | .framing => [.frame]
  | .optMode => [.insulate, .openK, .reopen]
  | .optType3 => [.type3]
  | .counting => [.count]
  | .interval => [.lbrack]
  | .optDeff => [.deff]
  | .optVintages => [.vintages]
  | .body | .decision => [.act]
  | .optBrake | .brake => [.brake]
  | .ops => [.write, .read]
  | .write => [.write]
  | .read => [.read]
  | .tail => [.halt, .frame]

def follow : NonTerm → List Lookahead
  | .sentence | .body | .tail | .step => [.eof]
  | .framing => [.tok .count]
  | .optMode => [.tok .type3, .tok .count]
  | .optType3 => [.tok .count]
  | .counting => [.tok .act]
  | .interval => [.tok .deff, .tok .vintages, .tok .act]
  | .optDeff => [.tok .vintages, .tok .act]
  | .optVintages => [.tok .act]
  | .decision => [.tok .brake, .tok .write, .tok .read, .tok .halt, .tok .frame, .eof]
  | .optBrake | .brake | .write | .read => [.tok .write, .tok .read, .tok .halt, .tok .frame, .eof]
  | .ops => [.tok .halt, .tok .frame, .eof]

def disjointTok (a b : List TokKind) : Bool := a.all (fun x => !(b.contains x))
def disjointFirstFollow (n : NonTerm) : Bool :=
  (first n).all (fun x => !((follow n).contains (.tok x)))

def ll1Condition : Bool :=
  [.optMode, .optType3, .optDeff, .optVintages, .optBrake, .ops, .tail].all disjointFirstFollow &&
  disjointTok [.insulate] [.openK, .reopen] && disjointTok [.openK] [.reopen] &&
  disjointTok (first .write) (first .read) && disjointTok [.halt] (first .step)

theorem ll1_disjoint : ll1Condition = true := by decide

inductive FrameMode | insulate | openMode | reopen deriving DecidableEq, Repr

structure Interval where
  l : Int
  u : Int
  deriving DecidableEq, Repr

structure Framing where
  mode : Option FrameMode
  type3 : Bool
  deriving DecidableEq, Repr

structure Counting where
  interval : Interval
  deff : Bool
  vintages : Bool
  deriving DecidableEq, Repr

inductive IoOp | write (scope : String) | read (scope : String) deriving DecidableEq, Repr

inductive StepTail where
  | eof
  | halt
  | next (framing : Framing) (counting : Counting) (brake : Bool) (ops : List IoOp) (tail : StepTail)
  deriving DecidableEq, Repr

structure Body where
  brake : Bool
  ops : List IoOp
  tail : StepTail
  deriving DecidableEq, Repr

structure Step where
  framing : Framing
  counting : Counting
  body : Body
  deriving DecidableEq, Repr

abbrev Sentence := Step

def renderMode : Option FrameMode → List Tok
  | none => [] | some .insulate => [.insulate] | some .openMode => [.openK] | some .reopen => [.reopen]

def renderFraming (f : Framing) : List Tok :=
  [.frame] ++ renderMode f.mode ++ (if f.type3 then [.type3] else [])

def renderCounting (c : Counting) : List Tok :=
  [.count, .lbrack, .scalar c.interval.l, .comma, .scalar c.interval.u, .rbrack] ++
  (if c.deff then [.deff] else []) ++ (if c.vintages then [.vintages] else [])

def renderOps : List IoOp → List Tok
  | [] => []
  | .write s :: r => .write :: .scope s :: renderOps r
  | .read s :: r => .read :: .scope s :: renderOps r

def renderBodyCore (brake : Bool) (ops : List IoOp) : List Tok :=
  [.act, .lex, .lparen, .survival, .comma, .minimaxRegret, .rparen] ++
  (if brake then [.brake, .tts, .ge, .ttr] else []) ++ renderOps ops

def renderTail : StepTail → List Tok
  | .eof => []
  | .halt => [.halt]
  | .next f c b ops t => renderFraming f ++ renderCounting c ++ renderBodyCore b ops ++ renderTail t

def render (s : Sentence) : List Tok :=
  renderFraming s.framing ++ renderCounting s.counting ++
  renderBodyCore s.body.brake s.body.ops ++ renderTail s.body.tail


def parseMode : List Tok → Option FrameMode × List Tok
  | .insulate :: r => (some .insulate, r) | .openK :: r => (some .openMode, r)
  | .reopen :: r => (some .reopen, r) | ts => (none, ts)

def parseFlag (tok : Tok) : List Tok → Bool × List Tok
  | t :: r => if t == tok then (true, r) else (false, t :: r)
  | [] => (false, [])

def parseType3 : List Tok → Bool × List Tok := parseFlag .type3

def parseFraming : List Tok → Option (Framing × List Tok)
  | .frame :: r1 =>
    let (m, r2) := parseMode r1
    let (t3, r3) := parseType3 r2
    some ({ mode := m, type3 := t3 }, r3)
  | _ => none

def parseDeff : List Tok → Bool × List Tok := parseFlag .deff

def parseVintages : List Tok → Bool × List Tok := parseFlag .vintages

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

theorem parseFlag_le (tok : Tok) (ts : List Tok) : (parseFlag tok ts).2.length ≤ ts.length := by
  cases ts with
  | nil => simp [parseFlag]
  | cons t r => by_cases h : t == tok <;> simp [parseFlag, h]

theorem parseType3_le (ts : List Tok) : (parseType3 ts).2.length ≤ ts.length :=
  parseFlag_le .type3 ts

theorem parseDeff_le (ts : List Tok) : (parseDeff ts).2.length ≤ ts.length :=
  parseFlag_le .deff ts

theorem parseVintages_le (ts : List Tok) : (parseVintages ts).2.length ≤ ts.length :=
  parseFlag_le .vintages ts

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


private theorem tail_head? (t : StepTail) :
    (renderTail t).head? = none ∨ (renderTail t).head? = some .halt ∨ (renderTail t).head? = some .frame := by
  cases t with
  | eof => simp [renderTail]
  | halt => simp [renderTail]
  | next _ _ _ _ _ => simp [renderTail, renderFraming]

private theorem parseFraming_render (f : Framing) (rest : List Tok) (h : rest.head? = some .count) :
    parseFraming (renderFraming f ++ rest) = some (f, rest) := by
  cases rest with
  | nil => simp at h
  | cons t rs =>
    simp only [List.head?_cons, Option.some.injEq] at h; subst h
    cases f with
    | mk m t3 =>
      cases m with
      | none => cases t3 <;> simp [renderFraming, renderMode, parseFraming, parseMode, parseType3, parseFlag]
      | some fm => cases fm <;> cases t3 <;> simp [renderFraming, renderMode, parseFraming, parseMode, parseType3, parseFlag]

private theorem parseCounting_render (c : Counting) (rest : List Tok) (h : rest.head? = some .act) :
    parseCounting (renderCounting c ++ rest) = some (c, rest) := by
  cases rest with
  | nil => simp at h
  | cons t rs =>
    simp only [List.head?_cons, Option.some.injEq] at h; subst h
    cases c with
    | mk iv d v => cases d <;> cases v <;> simp [renderCounting, parseCounting, parseDeff, parseVintages, parseFlag]

private theorem parseOps_render (ops : List IoOp) (rest : List Tok)
    (hw : rest.head? ≠ some .write) (hr : rest.head? ≠ some .read) :
    parseOps (renderOps ops ++ rest) = some (ops, rest) := by
  induction ops with
  | nil =>
    cases rest with
    | nil => simp [renderOps, parseOps]
    | cons t rs => cases t <;> simp_all [renderOps, parseOps]
  | cons op ops ih => cases op <;> simp [renderOps, parseOps, ih]

private theorem parseBodyCore_render (b : Bool) (ops : List IoOp) (rest : List Tok)
    (ht : rest.head? = none ∨ rest.head? = some .halt ∨ rest.head? = some .frame) :
    parseBodyCore (renderBodyCore b ops ++ rest) = some (b, ops, rest) := by
  have hw : rest.head? ≠ some .write := by rcases ht with h | h | h <;> simp [h]
  have hr : rest.head? ≠ some .read := by rcases ht with h | h | h <;> simp [h]
  have hops := parseOps_render ops rest hw hr
  have hnb : (renderOps ops ++ rest).head? ≠ some .brake := by
    cases ops with
    | nil => rcases ht with h | h | h <;> (cases rest <;> simp_all [renderOps])
    | cons op _ => cases op <;> simp [renderOps]
  cases b with
  | true => simp [renderBodyCore, parseBodyCore, parseBrake, hops]
  | false =>
    have hpb : parseBrake (renderOps ops ++ rest) = some (false, renderOps ops ++ rest) := by
      cases hxs : renderOps ops ++ rest with
      | nil => simp [parseBrake]
      | cons t rs =>
        have : t ≠ .brake := by intro h; subst h; simp [hxs] at hnb
        cases t <;> simp_all [parseBrake]
    simp [renderBodyCore, parseBodyCore, hpb, hops]

theorem parseTail_render (t : StepTail) : parseTail (renderTail t) = some t := by
  induction t with
  | eof => simp [renderTail, parseTail]
  | halt => simp [renderTail, parseTail]
  | next f c b ops t ih =>
    have hfr : parseFraming (renderTail (.next f c b ops t)) =
        some (f, renderCounting c ++ renderBodyCore b ops ++ renderTail t) := by
      simpa [renderTail, List.append_assoc] using parseFraming_render f _ (by simp [renderCounting])
    have hct : parseCounting (renderCounting c ++ renderBodyCore b ops ++ renderTail t) =
        some (c, renderBodyCore b ops ++ renderTail t) := by
      simpa [List.append_assoc] using parseCounting_render c _ (by simp [renderBodyCore])
    have hbc : parseBodyCore (renderBodyCore b ops ++ renderTail t) = some (b, ops, renderTail t) :=
      parseBodyCore_render b ops (renderTail t) (tail_head? t)
    have hne : (renderTail (.next f c b ops t)).isEmpty = false := by
      simp [renderTail, renderFraming]
    have hnh : ((renderTail (.next f c b ops t)).head? == some .halt) = false := by
      simp [renderTail, renderFraming]
    rw [parseTail]
    simp only [hne, Bool.false_eq_true, ↓reduceIte, hnh]
    split <;> simp_all
    split <;> simp_all
    split <;> simp_all

theorem parse_render (s : Sentence) : parse (render s) = some s := by
  have hfr : parseFraming (render s) = some (s.framing, renderCounting s.counting ++
      (renderBodyCore s.body.brake s.body.ops ++ renderTail s.body.tail)) := by
    simpa [render, List.append_assoc] using parseFraming_render s.framing _ (by simp [renderCounting])
  have hct : parseCounting (renderCounting s.counting ++
      (renderBodyCore s.body.brake s.body.ops ++ renderTail s.body.tail)) =
      some (s.counting, renderBodyCore s.body.brake s.body.ops ++ renderTail s.body.tail) := by
    simpa [List.append_assoc] using parseCounting_render s.counting _ (by simp [renderBodyCore])
  have hbc : parseBodyCore (renderBodyCore s.body.brake s.body.ops ++ renderTail s.body.tail) =
      some (s.body.brake, s.body.ops, renderTail s.body.tail) :=
    parseBodyCore_render s.body.brake s.body.ops (renderTail s.body.tail) (tail_head? s.body.tail)
  simp [parse, hfr, hct, hbc, parseTail_render]

private theorem render_parseMode (ts : List Tok) :
    renderMode (parseMode ts).1 ++ (parseMode ts).2 = ts := by
  fun_cases parseMode ts <;> simp [renderMode]

private theorem render_parseFlag (tok : Tok) (ts : List Tok) :
    (if (parseFlag tok ts).1 then [tok] else []) ++ (parseFlag tok ts).2 = ts := by
  cases ts with
  | nil => simp [parseFlag]
  | cons t r =>
    by_cases h : t == tok
    · have ht : t = tok := eq_of_beq h; subst ht; simp [parseFlag]
    · simp [parseFlag, h]

private theorem render_parseType3 (ts : List Tok) :
    (if (parseType3 ts).1 then [.type3] else []) ++ (parseType3 ts).2 = ts :=
  render_parseFlag .type3 ts

private theorem render_parseDeff (ts : List Tok) :
    (if (parseDeff ts).1 then [.deff] else []) ++ (parseDeff ts).2 = ts :=
  render_parseFlag .deff ts

private theorem render_parseVintages (ts : List Tok) :
    (if (parseVintages ts).1 then [.vintages] else []) ++ (parseVintages ts).2 = ts :=
  render_parseFlag .vintages ts

private theorem render_parseFraming {ts r : List Tok} {f : Framing}
    (h : parseFraming ts = some (f, r)) : renderFraming f ++ r = ts := by
  fun_cases parseFraming ts <;> simp_all [parseFraming]
  rename_i r1 m r2 x1 t3 r3 x2
  rcases h with ⟨rfl, rfl⟩
  have h1 := render_parseType3 r2
  have h2 := render_parseMode r1
  simp_all [renderFraming]

private theorem render_parseCounting {ts r : List Tok} {c : Counting}
    (h : parseCounting ts = some (c, r)) : renderCounting c ++ r = ts := by
  fun_cases parseCounting ts <;> simp_all [parseCounting]
  rename_i l u r1 d r2 x1 v r3 x2
  rcases h with ⟨rfl, rfl⟩
  have h1 := render_parseVintages r2
  have h2 := render_parseDeff r1
  simp_all [renderCounting]

private theorem render_parseBrake {ts r : List Tok} {b : Bool}
    (h : parseBrake ts = some (b, r)) : (if b then [.brake, .tts, .ge, .ttr] else []) ++ r = ts := by
  fun_cases parseBrake ts <;> simp_all [parseBrake] <;> rcases h with ⟨rfl, rfl⟩ <;> simp

private theorem render_parseOps : ∀ {ts r : List Tok} {ops : List IoOp},
    parseOps ts = some (ops, r) → renderOps ops ++ r = ts := by
  intro ts
  fun_induction parseOps ts <;> intro _ _ h <;> simp_all [renderOps]
  all_goals (rcases h with ⟨rfl, rfl⟩; simp [renderOps, ‹_›])

private theorem render_parseBodyCore {ts r : List Tok} {b : Bool} {ops : List IoOp}
    (h : parseBodyCore ts = some (b, ops, r)) : renderBodyCore b ops ++ r = ts := by
  fun_cases parseBodyCore ts <;> simp_all [parseBodyCore]
  rcases h with ⟨rfl, rfl, rfl⟩
  have h1 := render_parseBrake ‹_›
  have h2 := render_parseOps ‹_›
  simp [renderBodyCore, h2, h1]

theorem render_parseTail : ∀ {ts : List Tok} {t : StepTail},
    parseTail ts = some t → renderTail t = ts := by
  intro ts
  fun_induction parseTail ts with
  | case1 => intro _ h; cases h; simp_all [List.isEmpty_iff, renderTail]
  | case2 =>
    intro _ h; cases h; rename_i xs _ _ _
    cases xs <;> simp_all [List.isEmpty_iff, renderTail]
  | case3 => intro _ h; simp_all
  | case4 => intro _ h; contradiction
  | case5 => intro _ h; contradiction
  | case6 => intro _ h; contradiction
  | case7 ts _ _ f r1 hf c r2 hc b ops r3 hb _ ih =>
    intro t h
    cases ht : parseTail r3 with
    | none => simp [ht] at h
    | some t' =>
      simp only [ht, Option.map_some, Option.some.injEq] at h; subst h
      have h1 := render_parseFraming hf
      have h2 := render_parseCounting hc
      have h3 := render_parseBodyCore hb
      have h4 := ih ht
      simp [renderTail, h4, h3, h2, h1]

theorem render_parse {ts : List Tok} {s : Sentence} (h : parse ts = some s) : render s = ts := by
  simp only [parse] at h
  split at h <;> try contradiction
  split at h <;> try contradiction
  split at h <;> try contradiction
  simp only [Option.map_eq_some_iff] at h
  rcases h with ⟨t, ht, rfl⟩
  simp [render, render_parseTail ht, render_parseBodyCore ‹_›,
    render_parseCounting ‹_›, render_parseFraming ‹_›]

theorem parse_iff_render (ts : List Tok) (s : Sentence) : parse ts = some s ↔ render s = ts :=
  ⟨render_parse, fun h => h ▸ parse_render s⟩

theorem unique_derivation {s₁ s₂ : Sentence} (h : render s₁ = render s₂) : s₁ = s₂ := by
  have hp : parse (render s₁) = parse (render s₂) := congrArg parse h
  simp only [parse_render, Option.some.injEq] at hp
  exact hp

end Stochology.Grammar
