import Std

/-!
One order, one policy and one authenticated signer. The authority can see
the current revision. A received approval can refer to any earlier revision
or the current one. No other history or side channel is available.
-/
namespace Receipt

/-- The checker has to work for every possible current revision and
every receipt issued at or before it. Later receipts are outside scope. -/
def Exact {α : Type} (encode : Nat → α) (check : Nat → α → Prop) : Prop :=
  ∀ cur issued, issued ≤ cur → (check cur (encode issued) ↔ cur = issued)

/-- For unbounded delay, the export must keep every pair of issued
revisions distinguishable. The later of them witnesses a collision. -/
theorem distinct {α : Type} {encode : Nat → α} {check : Nat → α → Prop}
    (ok : Exact encode check) {i j : Nat} (eq : encode i = encode j) : i = j := by
  rcases Nat.le_total i j with hij | hji
  · have h := (ok j j (Nat.le_refl _)).mpr rfl
    rw [← eq] at h
    exact ((ok j i hij).mp h).symm
  · have h := (ok i i (Nat.le_refl _)).mpr rfl
    rw [eq] at h
    exact (ok i j hji).mp h

/-- Conversely, with a shared injective representation, comparing the
current code to the receipt works in this model. -/
theorem exact_iff {α : Type} (encode : Nat → α) :
    (∃ check, Exact encode check) ↔
      (∀ i j, encode i = encode j → i = j) := by
  constructor
  · rintro ⟨check,h⟩ i j e
    exact distinct h e
  · intro inj
    refine ⟨fun cur code => encode cur = code, ?_⟩
    intro cur issued _
    exact ⟨inj cur issued, fun e => congrArg encode e⟩

/-- Returning to the same amount within one displayed minute loses
which revision was approved. This is a particular projection. -/
def shown (rev : Nat) : Nat × Nat := (if rev = 2 then 5600 else 4800, 600)
theorem same_export : shown 1 = shown 3 := by decide
theorem amount_minute_insufficient : ¬ ∃ check, Exact shown check := by
  intro h
  have neq : (1 : Nat) ≠ 3 := by decide
  exact neq ((exact_iff shown).mp h 1 3 same_export)

/-- Bounded delay changes the answer. If the receipt can be at most
one revision old, the parity bit alone separates the two choices. -/
theorem adjacent (cur issued : Nat) (h : issued ≤ cur) (h' : cur ≤ issued + 1) :
    cur % 2 = issued % 2 ↔ cur = issued := by omega

theorem reused_after_two : (3 : Nat) % 2 = 1 % 2 ∧ (3 : Nat) ≠ 1 := by decide

#print axioms distinct
#print axioms exact_iff
#print axioms same_export
#print axioms amount_minute_insufficient
#print axioms adjacent
#print axioms reused_after_two
end Receipt
