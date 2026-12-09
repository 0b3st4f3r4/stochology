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

end Stochology.Grammar
