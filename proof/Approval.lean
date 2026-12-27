import Freshness

/-!
J7, revision 4. We isolate the first-write decision after all other bindings,
actor, issuance and identity checks have passed. See ../CONTRACT.md.
-/
namespace J7
open Freshness

inductive Source where
  | approval | job | team | policy
  deriving DecidableEq

inductive Event where
  | withdraw | renew | revision | remove | roster | block | policy
  | gap | reconcile | unrelated | expiry | tick
  deriving DecidableEq

abbrev History := List Event

def scope : List Source := [.approval, .job, .team, .policy]

def touch (e : Event) (s : Source) : Bool :=
  match e with
  | .withdraw | .renew | .gap | .reconcile => s == .approval
  | .revision => s == .job
  | .remove | .roster => s == .team
  | .block | .policy => s == .policy
  | .unrelated | .tick | .expiry => false

def base : Source → Nat
  | .approval => 9
  | .job => 4
  | .team => 2
  | .policy => 5

def scalar := stamp touch scope
def scopedKey := counters touch scope base
def conventional := generation touch scope 20

structure Row where
  approved : Bool := true
  revision : Nat := 4
  member : Bool := true
  policy : Bool := true
  complete : Bool := true
  hour : Nat := 12
  deriving DecidableEq

def step (r : Row) : Event → Row
  | .withdraw => { r with approved := false }
  | .renew => { r with approved := true }
  | .revision => { r with revision := 5 }
  | .remove => { r with member := false }
  | .roster => { r with member := true }
  | .block => { r with policy := false }
  | .policy => { r with policy := true }
  | .gap => { r with complete := false }
  | .reconcile => { r with complete := true }
  | .unrelated => r
  | .expiry => { r with hour := 14 }
  -- The fixture rejects a tick after expiry. Totalize here by staying expired.
  | .tick => { r with hour := max r.hour 13 }

def state : History → Row
  | [] => {}
  | e :: es => step (state es) e

def valid (r : Row) : Bool :=
  r.approved && r.revision == 4 && r.member && r.policy && r.complete &&
    decide (12 ≤ r.hour) && decide (r.hour < 14)

/-- One eligible read followed by a first attempt using that same receipt. -/
def allows {K : Type} [DecidableEq K] (key : History → K) (prior recent : History) : Bool :=
  valid (state prior) && valid (state (recent ++ prior)) &&
    decide (key (recent ++ prior) = key prior)

theorem scalar_matches_scoped (prior recent : History) :
    allows scalar prior recent = allows scopedKey prior recent := by
  simp only [allows, scalar, scopedKey, stamp_iff_counters touch scope base]

theorem scalar_matches_conventional (prior recent : History) :
    allows scalar prior recent = allows conventional prior recent := by
  simp only [allows, scalar, conventional, stamp_iff_generation touch scope 20]

theorem first_write_rule (prior recent : History) :
    allows scalar prior recent = true ↔
      (valid (state prior) = true ∧ valid (state (recent ++ prior)) = true) ∧
      ∀ e ∈ recent, ¬hits touch scope e = true := by
  simp only [allows, scalar, Bool.and_eq_true_iff, decide_eq_true_eq, stamp_stable]

/-- Any withdrawal between read and use blocks the old ticket, even after more events. -/
theorem withdrawal_blocks (prior recent : History) (w : Event.withdraw ∈ recent) :
    allows scalar prior recent = false := by
  apply Bool.eq_false_iff.mpr
  intro h
  exact ((first_write_rule prior recent).mp h).2 .withdraw w rfl

/-- Exact restoration of the displayed approval row. Only a new read succeeds. -/
theorem same_words_new_permission (prior : History) (ok : valid (state prior) = true) :
    let after := Event.renew :: Event.withdraw :: prior
    state after = state prior ∧
    allows scalar prior [.renew, .withdraw] = false ∧
    allows scalar after [] = true := by
  have approved : (state prior).approved = true := by
    cases h : (state prior).approved <;> simp_all [valid]
  have restored : state (.renew :: .withdraw :: prior) = state prior := by
    simp only [state, step]
    rw [← approved]
  refine ⟨restored, withdrawal_blocks _ _ (by decide), ?_⟩
  simp [allows, restored, ok]

/-- No visible change of any relevant counter. The strict deadline still holds. -/
theorem expiry_blocks (prior : History) :
    scalar (.expiry :: prior) = scalar prior ∧
    allows scalar prior [.expiry] = false := by
  constructor
  · exact (stamp_stable touch scope prior [.expiry]).mpr (by simp [hits, touch])
  · simp [allows, valid, state, step]

theorem unrelated_allowed (prior : History) (ok : valid (state prior) = true) :
    allows scalar prior [.unrelated] = true := by
  rw [first_write_rule]
  simp [state, step, ok, hits, touch]

#print axioms scalar_matches_scoped
#print axioms scalar_matches_conventional
#print axioms first_write_rule
#print axioms withdrawal_blocks
#print axioms same_words_new_permission
#print axioms expiry_blocks
#print axioms unrelated_allowed

end J7
