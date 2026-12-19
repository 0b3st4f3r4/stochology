import Stochology.Topology

namespace Stochology

/-- 4 directed edges of the dual Stratum 0 star DAG `G_meta` rooted uniquely at `S0R1`. -/
def gMetaEdges : List (MetaQuotientId × MetaQuotientId) :=
  [ (metaIdx 0, metaIdx 1)
  , (metaIdx 0, metaIdx 2)
  , (metaIdx 0, metaIdx 3)
  , (metaIdx 0, metaIdx 4)
  ]

theorem gMeta_acyclic_rooted_s0r1 :
    gMetaEdges.length = 4 ∧
    gMetaEdges.all (fun e => e.1.val < e.2.val && e.1 == metaIdx 0) = true := by decide

/-- 83 directed edges `(parent, child)` of the 35-quotient Part V DAG `G1`
    (`0..34` mapped monotonically to `S1R1..S7R5` / Chapters `56..90`),
    parsed directly from each chapter's `> Quotient` blockquote. -/
def g1Edges : List (QuotientId × QuotientId) :=
  [ (layer 1, layer 2), (layer 1, layer 3), (layer 1, layer 4), (layer 1, layer 5)
  , (layer 1, layer 6), (layer 1, layer 11), (layer 1, layer 16)
  , (layer 2, layer 7), (layer 2, layer 32)
  , (layer 4, layer 6), (layer 4, layer 9), (layer 4, layer 14), (layer 4, layer 19)
  , (layer 4, layer 26), (layer 4, layer 29), (layer 4, layer 34)
  , (layer 5, layer 10)
  , (layer 6, layer 7), (layer 6, layer 8), (layer 6, layer 9), (layer 6, layer 10)
  , (layer 6, layer 11), (layer 6, layer 16), (layer 6, layer 21), (layer 6, layer 26)
  , (layer 7, layer 12), (layer 7, layer 27)
  , (layer 8, layer 13), (layer 8, layer 28), (layer 8, layer 34)
  , (layer 9, layer 24), (layer 9, layer 29)
  , (layer 10, layer 15), (layer 10, layer 18), (layer 10, layer 20), (layer 10, layer 22)
  , (layer 10, layer 25), (layer 10, layer 27), (layer 10, layer 30)
  , (layer 11, layer 12), (layer 11, layer 13), (layer 11, layer 14), (layer 11, layer 15)
  , (layer 11, layer 16), (layer 11, layer 17)
  , (layer 12, layer 21), (layer 12, layer 22), (layer 12, layer 31)
  , (layer 14, layer 32)
  , (layer 15, layer 20)
  , (layer 16, layer 17), (layer 16, layer 18), (layer 16, layer 19), (layer 16, layer 20)
  , (layer 16, layer 24)
  , (layer 17, layer 18), (layer 17, layer 19), (layer 17, layer 31)
  , (layer 18, layer 23)
  , (layer 21, layer 22), (layer 21, layer 23), (layer 21, layer 24), (layer 21, layer 25)
  , (layer 21, layer 26), (layer 21, layer 31)
  , (layer 22, layer 23), (layer 22, layer 25)
  , (layer 23, layer 33)
  , (layer 25, layer 30)
  , (layer 26, layer 27), (layer 26, layer 28), (layer 26, layer 29), (layer 26, layer 30)
  , (layer 26, layer 31)
  , (layer 27, layer 28)
  , (layer 28, layer 33)
  , (layer 29, layer 34)
  , (layer 30, layer 35)
  , (layer 31, layer 32), (layer 31, layer 33), (layer 31, layer 34), (layer 31, layer 35)
  , (layer 33, layer 35)
  ]

def g1Parents (q : QuotientId) : List QuotientId :=
  g1Edges.filterMap fun e => if e.2 == q then some e.1 else none

def g1Children (q : QuotientId) : List QuotientId :=
  g1Edges.filterMap fun e => if e.1 == q then some e.2 else none

/-- Bottom-up transitive ancestor cone table `Cone(Q_i)` computed from `g1Edges`. -/
def coneTable : List (List QuotientId) :=
  allOrders.foldl (fun acc q =>
    let ps := g1Parents q
    let anc := allOrders.filter fun cand =>
      cand == q || ps.any fun p => (acc[p.val]?.getD []).contains cand
    acc ++ [anc]) []

def cone (q : QuotientId) : List QuotientId :=
  coneTable[q.val]?.getD [q]

def quotientRegime (q : QuotientId) : ExposureRegime :=
  (tableB1[q.val]?.map (·.regime)).getD .transTriadicKeystone

def quotientFiber (q : QuotientId) : List Triple :=
  match tableB1[q.val]? with
  | some r => fiberForRow r.stratum r.regime
  | none => []

/-- Whether axis `a` has zero local guards across every triple in quotient `q`'s fiber (`R2/R3/R4/R5`). -/
def regimeZeroAxis (a : Axis) (r : ExposureRegime) : Bool :=
  match r, a with
  | .governanceAxialExposure, .gov => true
  | .vitalAxialExposure, .vital => true
  | .epistemicAxialExposure, .epi => true
  | .pureEpistemicConcentration, .vital => true
  | .pureEpistemicConcentration, .gov => true
  | _, _ => false

/-- At least one local guard on axis `a` exists inside quotient `q`'s fiber. -/
def quotientHasAxis (a : Axis) (q : QuotientId) : Bool :=
  !regimeZeroAxis a (quotientRegime q)

def isG1Comparable (u v : QuotientId) : Bool :=
  (cone v).contains u || (cone u).contains v

/-- Cone homomorphism `H(Q_i) = min_{Q_j in Cone(Q_i)} m(Q_j)`. -/
def coneH (m : QuotientId → Int) (i : QuotientId) : Int :=
  (cone i).foldl (fun acc j => min acc (m j)) (m i)

end Stochology
