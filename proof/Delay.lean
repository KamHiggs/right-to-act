import Std

/-! Fixed order, one authority. Versions advance by one. The checker sees
the full current revision and a code computed only from the approved revision.
The lag bound is a premise supplied by the environment, not a test on the code. -/
namespace Lag

def Correct {α : Type} (d : Nat) (encode : Nat → α) (check : Nat → α → Prop) : Prop :=
  ∀ cur issued, issued ≤ cur → cur ≤ issued + d →
    (check cur (encode issued) ↔ cur = issued)

/-- A valid scheme must distinguish any two revisions within d steps. -/
theorem separate {α : Type} {d : Nat} {e : Nat → α} {test : Nat → α → Prop}
    (ok : Correct d e test) {i j : Nat} (ij : i ≤ j) (lag : j ≤ i + d)
    (eq : e i = e j) : i = j := by
  have h := (ok j j (by omega) (by omega)).mpr rfl
  rw [← eq] at h
  exact ((ok j i ij lag).mp h).symm

/-- Lower bound as an explicit injection from every block of d+1 revisions. -/
theorem necessary {α : Type} {d : Nat} {e : Nat → α} {test : Nat → α → Prop}
    (ok : Correct d e test) (start : Nat) (i j : Fin (d+1))
    (eq : e (start + i.val) = e (start + j.val)) : i = j := by
  apply Fin.ext
  rcases Nat.le_total i.val j.val with h|h
  · have k := separate ok (by omega) (by omega) eq
    omega
  · have k := separate ok (by omega) (by omega) eq.symm
    omega

def code (d rev : Nat) : Fin (d+1) := ⟨rev % (d+1), Nat.mod_lt _ (by omega)⟩

/-- Matching upper bound for all d, including zero. -/
theorem sufficient (d : Nat) : Correct d (code d) (fun cur tag => code d cur = tag) := by
  intro cur issued before bound
  constructor
  · intro equal
    have r : cur % (d+1) = issued % (d+1) := congrArg Fin.val equal
    have h := Nat.sub_mod_eq_zero_of_mod_eq r
    rw [Nat.mod_eq_of_lt (show cur - issued < d + 1 by omega)] at h
    omega
  · intro h
    rw [h]

/-- If one extra revision may elapse, the construction accepts a stale receipt. -/
theorem collision (d issued : Nat) :
    code d (issued + (d+1)) = code d issued ∧ issued + (d+1) ≠ issued := by
  constructor
  · exact Fin.ext (Nat.add_mod_right _ _)
  · omega

#print axioms separate
#print axioms necessary
#print axioms sufficient
#print axioms collision
end Lag
