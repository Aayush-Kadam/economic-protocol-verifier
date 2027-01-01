import Std

namespace EPVRestricted

inductive Agent where
  | first | second
  deriving DecidableEq, Repr
inductive Payment where
  | secondPrice | firstPrice | subsidy | zero
  deriving DecidableEq, Repr
structure Outcome where
  q0 : Int
  q1 : Int
  p0 : Int
  p1 : Int
  deriving Repr

-- Independent direct semantics: work on original ordered report pair.
def price (rule : Payment) (winner loser : Int) : Int :=
  match rule with
  | .secondPrice => loser
  | .firstPrice => winner
  | .subsidy => -1
  | .zero => 0

def outcome (rule : Payment) (a b : Int) : Outcome :=
  if a >= b then ⟨1,0,price rule a b,0⟩
  else ⟨0,1,0,price rule b a⟩

def utility (i : Agent) (theta : Int) (o : Outcome) : Int :=
  match i with
  | .first => theta * o.q0 - o.p0
  | .second => theta * o.q1 - o.p1

def refUtility (i : Agent) (rule : Payment) (theta bid other : Int) : Int :=
  match i with
  | .first => utility i theta (outcome rule bid other)
  | .second => utility i theta (outcome rule other bid)

-- Target expression language: signed integers, variables, subtraction, and
-- strict/non-strict branches. No trusted arithmetic cast or float.
inductive Expr where
  | lit : Int → Expr
  | theta : Expr
  | bid : Expr
  | other : Expr
  | sub : Expr → Expr → Expr
  | iteGE : Expr → Expr → Expr → Expr → Expr
  | iteGT : Expr → Expr → Expr → Expr → Expr
  deriving Repr

def eval (theta bid other : Int) : Expr → Int
  | .lit v => v
  | .theta => theta
  | .bid => bid
  | .other => other
  | .sub a b => eval theta bid other a - eval theta bid other b
  | .iteGE a b yes no =>
    if eval theta bid other a >= eval theta bid other b then eval theta bid other yes else eval theta bid other no
  | .iteGT a b yes no =>
    if eval theta bid other a > eval theta bid other b then eval theta bid other yes else eval theta bid other no

-- Compiler works solely with own report, other report and true type;
-- tie convention requires a different relational operator for each agent.
def compilePrice : Payment → Expr
  | .secondPrice => .other
  | .firstPrice => .bid
  | .subsidy => .lit (-1)
  | .zero => .lit 0

def compileUtility (i : Agent) (rule : Payment) : Expr :=
  let win := Expr.sub .theta (compilePrice rule)
  match i with
  | .first => .iteGE .bid .other win (.lit 0)
  | .second => .iteGT .bid .other win (.lit 0)

theorem eval_compilePrice (rule : Payment) (theta bid other : Int) :
    eval theta bid other (compilePrice rule) = price rule bid other := by
  cases rule <;> rfl

theorem utility_translation (i : Agent) (rule : Payment) (theta bid other : Int) :
    eval theta bid other (compileUtility i rule) = refUtility i rule theta bid other := by
  cases i with
  | first =>
    by_cases h : bid >= other
    · simp [compileUtility, eval, refUtility, outcome, utility, h, eval_compilePrice]
    · simp [compileUtility, eval, refUtility, outcome, utility, h, eval_compilePrice]
  | second =>
    by_cases h : bid > other
    · have h' : ¬ other >= bid := by omega
      simp [compileUtility, eval, refUtility, outcome, utility, h, h', eval_compilePrice]
    · have h' : other >= bid := by omega
      simp [compileUtility, eval, refUtility, outcome, utility, h, h', eval_compilePrice]

-- Ground witness comparison, explicitly comparing the same TRUE type.
def compiledViolation (i : Agent) (rule : Payment) (theta other deviation : Int) : Bool :=
  decide (eval theta deviation other (compileUtility i rule) >
          eval theta theta other (compileUtility i rule))

def semanticImprovement (i : Agent) (rule : Payment) (theta other deviation : Int) : Prop :=
  refUtility i rule theta deviation other > refUtility i rule theta theta other

theorem witness_translation (i : Agent) (rule : Payment) (theta other deviation : Int) :
    compiledViolation i rule theta other deviation = true ↔
      semanticImprovement i rule theta other deviation := by
  simp [compiledViolation, semanticImprovement, utility_translation]

-- Quantified finite property equivalence, for arbitrary lists including negatives.
def semanticDSIC (agents : List Agent) (types reports : List Int) (rule : Payment) : Prop :=
  ∀ i, i ∈ agents → ∀ theta, theta ∈ types → ∀ other, other ∈ reports →
    ∀ deviation, deviation ∈ reports → ¬ semanticImprovement i rule theta other deviation

def compiledDSIC (agents : List Agent) (types reports : List Int) (rule : Payment) : Prop :=
  ∀ i, i ∈ agents → ∀ theta, theta ∈ types → ∀ other, other ∈ reports →
    ∀ deviation, deviation ∈ reports → compiledViolation i rule theta other deviation = false

theorem finite_property_translation (agents : List Agent) (types reports : List Int) (rule : Payment) :
    compiledDSIC agents types reports rule ↔ semanticDSIC agents types reports rule := by
  constructor
  · intro hc i hi t ht o ho d hd hs
    have hf := hc i hi t ht o ho d hd
    have ht' := (witness_translation i rule t o d).2 hs
    rw [hf] at ht'
    contradiction
  · intro hs i hi t ht o ho d hd
    cases hb : compiledViolation i rule t o d with
    | false => rfl
    | true =>
      have h := (witness_translation i rule t o d).1 hb
      exact False.elim (hs i hi t ht o ho d hd h)

#print axioms utility_translation
#print axioms witness_translation
#print axioms finite_property_translation

def agentCode : Agent → Nat
  | .first => 0
  | .second => 1

def ruleCode : Payment → String
  | .secondPrice => "second_highest"
  | .firstPrice => "own_report"
  | .subsidy => "winner_subsidy_one"
  | .zero => "zero"

def main : IO Unit := do
  let agents : List Agent := [.first,.second]
  let rules : List Payment := [.secondPrice,.firstPrice,.subsidy,.zero]
  let domains : List (List Int) := [[0],[-1,0,1],[0,1,2,3],[-3,-2,-1,0,1,2,3]]
  for values in domains do
    for rule in rules do
      for i in agents do
        for theta in values do
          for other in values do
            for deviation in values do
              let a := eval theta deviation other (compileUtility i rule)
              let b := eval theta theta other (compileUtility i rule)
              IO.println s!"{values.length},{ruleCode rule},{agentCode i},{theta},{other},{deviation},{a},{b},{compiledViolation i rule theta other deviation}"

end EPVRestricted

def main : IO Unit := EPVRestricted.main
