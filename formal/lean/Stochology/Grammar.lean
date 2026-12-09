import Stochology.GrammarParser

namespace Stochology.Grammar

private theorem tail_head? (t : StepTail) :
    (renderTail t).head? = none ∨ (renderTail t).head? = some .halt ∨ (renderTail t).head? = some .frame := by
  cases t with
  | eof => simp [renderTail]
  | halt => simp [renderTail]
  | next f c b ops t => cases f.mode <;> cases f.type3 <;> simp [renderTail, renderFraming, renderMode]

private theorem parseFraming_render (f : Framing) (rest : List Tok) (h : rest.head? = some .count) :
    parseFraming (renderFraming f ++ rest) = some (f, rest) := by
  cases rest with
  | nil => simp at h
  | cons t rs =>
    simp only [List.head?_cons, Option.some.injEq] at h; subst h
    cases f with
    | mk m t3 =>
      cases m with
      | none => cases t3 <;> simp [renderFraming, renderMode, parseFraming, parseMode, parseType3]
      | some fm => cases fm <;> cases t3 <;> simp [renderFraming, renderMode, parseFraming, parseMode, parseType3]

private theorem parseCounting_render (c : Counting) (rest : List Tok) (h : rest.head? = some .act) :
    parseCounting (renderCounting c ++ rest) = some (c, rest) := by
  cases rest with
  | nil => simp at h
  | cons t rs =>
    simp only [List.head?_cons, Option.some.injEq] at h; subst h
    cases c with
    | mk iv d v => cases d <;> cases v <;> simp [renderCounting, parseCounting, parseDeff, parseVintages]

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
      cases f.mode with
      | none => cases f.type3 <;> simp [renderTail, renderFraming, renderMode]
      | some fm => cases fm <;> cases f.type3 <;> simp [renderTail, renderFraming, renderMode]
    have hnh : ((renderTail (.next f c b ops t)).head? == some .halt) = false := by
      cases f.mode with
      | none => cases f.type3 <;> simp [renderTail, renderFraming, renderMode]
      | some fm => cases fm <;> cases f.type3 <;> simp [renderTail, renderFraming, renderMode]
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

private theorem render_parseType3 (ts : List Tok) :
    (if (parseType3 ts).1 then [.type3] else []) ++ (parseType3 ts).2 = ts := by
  fun_cases parseType3 ts <;> simp

private theorem render_parseDeff (ts : List Tok) :
    (if (parseDeff ts).1 then [.deff] else []) ++ (parseDeff ts).2 = ts := by
  fun_cases parseDeff ts <;> simp

private theorem render_parseVintages (ts : List Tok) :
    (if (parseVintages ts).1 then [.vintages] else []) ++ (parseVintages ts).2 = ts := by
  fun_cases parseVintages ts <;> simp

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
  cases hf : parseFraming ts with
  | none => simp [hf] at h
  | some p1 =>
    simp only [hf] at h
    cases hc : parseCounting p1.2 with
    | none => simp [hc] at h
    | some p2 =>
      simp only [hc] at h
      cases hb : parseBodyCore p2.2 with
      | none => simp [hb] at h
      | some p3 =>
        simp only [hb] at h
        cases ht : parseTail p3.2.2 with
        | none => simp [ht] at h
        | some t =>
          simp only [ht, Option.map_some, Option.some.injEq] at h; subst h
          simp [render, render_parseTail ht, render_parseBodyCore hb, render_parseCounting hc, render_parseFraming hf]

theorem parse_iff_render (ts : List Tok) (s : Sentence) : parse ts = some s ↔ render s = ts :=
  ⟨render_parse, fun h => h ▸ parse_render s⟩

theorem unique_derivation {s₁ s₂ : Sentence} (h : render s₁ = render s₂) : s₁ = s₂ := by
  have hp : parse (render s₁) = parse (render s₂) := congrArg parse h
  simp only [parse_render, Option.some.injEq] at hp
  exact hp

end Stochology.Grammar
