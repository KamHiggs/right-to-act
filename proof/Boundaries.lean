import Approval

/-! Finite witnesses checked by kernel reduction. -/
namespace J7
open Freshness

/-- Keeping the largest of the *existing* local versions accepts a stale roster. -/
def wrongKey (h : History) : Nat := (scopedKey h).foldr max 0

theorem local_maximum_misses_roster :
    scopedKey [] = [9, 4, 2, 5] ∧ scopedKey [.roster] = [9, 4, 3, 5] ∧
    allows wrongKey [] [.roster] = true ∧ allows scalar [] [.roster] = false := by
  decide

/-- A delayed approval write is tagged 12 before a job tagged 16 goes visible.
It later replaces approval 7. Both reads cover both sources. -/
def tags (approvalTag : Nat) (s : Source) : Nat :=
  match s with
  | .approval => approvalTag
  | .job => 16
  | _ => 0

theorem reservation_order_misses_late_write :
    tags 7 .approval < tags 12 .approval ∧
    scope.map (tags 7) ≠ scope.map (tags 12) ∧
    highest (tags 7) scope = highest (tags 12) scope := by
  decide

/-- Dropping team from the second comparison masks a team replacement. -/
theorem changing_scope_masks_replacement :
    scalar [.policy] = stamp touch [.approval, .job, .policy] [.roster, .policy] ∧
    scalar [.policy] ≠ scalar [.roster, .policy] := by
  decide

/-- The scalar does not identify the source, even in comparable-length logs. -/
theorem scalar_loses_attribution :
    scalar [.renew] = scalar [.roster] ∧
    positions touch scope [.renew] ≠ positions touch scope [.roster] := by
  decide

/-- The old permission expires without a version update. A read in a withdrawal
gap cannot authorize a later write. A new read after the renewal works. -/
theorem j7_boundaries :
    allows scalar [] [.tick] = true ∧
    allows scalar [] [.expiry] = false ∧
    allows scalar [] [.renew, .withdraw] = false ∧
    allows scalar [.withdraw] [.renew] = false ∧
    allows scalar [.renew, .withdraw] [] = true ∧
    allows scalar [] [.reconcile, .gap] = false ∧
    allows scalar [] [.unrelated] = true := by
  decide

/-- One commit may touch several sources. Repeated entries do not multiply it. -/
def both (e : Event) (s : Source) : Bool :=
  e == .renew && (s == .approval || s == .team)

theorem degenerate_and_shared :
    stamp touch [] [.withdraw] = 0 ∧
    positions touch [] [.withdraw] = [] ∧
    scalar [] = 0 ∧
    labeledStamp (fun i => 11 * i) touch scope [.renew, .tick] = 22 ∧
    positions both [.approval, .approval, .team] [.renew, .unrelated] = [2, 2, 2] ∧
    stamp both [.approval, .approval, .team] [.renew, .unrelated] = 2 ∧
    generation both [.approval, .approval, .team] 0 [.renew, .unrelated] = 1 := by
  decide

#print axioms local_maximum_misses_roster
#print axioms reservation_order_misses_late_write
#print axioms changing_scope_masks_replacement
#print axioms scalar_loses_attribution
#print axioms j7_boundaries
#print axioms degenerate_and_shared

end J7
