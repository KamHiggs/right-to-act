import Std

/-!
An event is a committed update. A history is a list in reverse order, so
`recent ++ prior` extends a snapshot by exactly the events in `recent`.
Commit positions are one-based, increasing in visibility order. Zero means
no update since the common baseline. One event can affect several sources.
-/
namespace Freshness

variable {E S : Type}

/-- Position of the last visible event satisfying p. -/
def latest (p : E → Bool) : List E → Nat
  | [] => 0
  | e :: es => if p e then es.length + 1 else latest p es

/-- Reduction of readings from the selected sources only. -/
def highest (read : S → Nat) : List S → Nat
  | [] => 0
  | s :: ss => max (read s) (highest read ss)

def hits (touch : E → S → Bool) (scope : List S) (e : E) : Bool :=
  scope.any (touch e)

def stamp (touch : E → S → Bool) (scope : List S) (h : List E) : Nat :=
  highest (fun s => latest (fun e => touch e s) h) scope

def positions (touch : E → S → Bool) (scope : List S) (h : List E) : List Nat :=
  scope.map fun s => latest (fun e => touch e s) h

/-- Independent per-source increments, from arbitrary initial readings. -/
def counters (touch : E → S → Bool) (scope : List S) (base : S → Nat)
    (h : List E) : List Nat :=
  scope.map fun s => base s + h.countP (fun e => touch e s)

/-- One increment per event that touches the operation. -/
def generation (touch : E → S → Bool) (scope : List S) (base : Nat)
    (h : List E) : Nat :=
  base + h.countP (hits touch scope)

theorem latest_le_length (p : E → Bool) (h : List E) : latest p h ≤ h.length := by
  induction h with
  | nil => exact Nat.le_refl _
  | cons e es ih =>
    simp only [latest, List.length_cons]
    split
    · exact Nat.le_refl _
    · exact Nat.le.step ih

theorem latest_or (p q : E → Bool) (h : List E) :
    latest (fun e => p e || q e) h = max (latest p h) (latest q h) := by
  induction h with
  | nil => rfl
  | cons e es ih =>
    have hp := latest_le_length p es
    have hq := latest_le_length q es
    cases ep : p e <;> cases eq : q e <;> simp [latest, ep, eq, ih] <;> omega

/-- Taking a maximum across sources finds the last relevant commit. -/
theorem stamp_eq_latest (touch : E → S → Bool) (scope : List S) (h : List E) :
    stamp touch scope h = latest (hits touch scope) h := by
  induction scope with
  | nil =>
    induction h with
    | nil => rfl
    | cons e es ih => exact ih
  | cons s ss ih =>
    change max (latest (fun e => touch e s) h) (stamp touch ss h) = _
    rw [ih, ← latest_or]
    rfl

/-- Appending more committed events cannot hide even a same-value write. -/
theorem latest_stable (p : E → Bool) (prior recent : List E) :
    latest p (recent ++ prior) = latest p prior ↔
      ∀ e ∈ recent, ¬p e = true := by
  induction recent with
  | nil => simp
  | cons e es ih =>
    cases ep : p e with
    | false => simpa [latest, ep] using ih
    | true =>
      have h := latest_le_length p prior
      simp [latest, ep]
      omega

theorem stamp_stable (touch : E → S → Bool) (scope : List S) (prior recent : List E) :
    stamp touch scope (recent ++ prior) = stamp touch scope prior ↔
      ∀ e ∈ recent, ¬hits touch scope e = true := by
  rw [stamp_eq_latest, stamp_eq_latest, latest_stable]

theorem no_hit_iff (touch : E → S → Bool) (scope : List S) (recent : List E) :
    (∀ e ∈ recent, ¬hits touch scope e = true) ↔
      ∀ s ∈ scope, ∀ e ∈ recent, ¬touch e s = true := by
  simp only [hits, List.any_eq_true, not_exists, not_and]
  exact ⟨fun h s hs e he => h e he s hs, fun h e he s hs => h s hs e he⟩

theorem stamp_iff_positions (touch : E → S → Bool) (scope : List S) (prior recent : List E) :
    stamp touch scope (recent ++ prior) = stamp touch scope prior ↔
      positions touch scope (recent ++ prior) = positions touch scope prior := by
  simp only [stamp_stable, no_hit_iff, positions, List.map_eq_map_iff, latest_stable]

theorem stamp_iff_counters (touch : E → S → Bool) (scope : List S)
    (base : S → Nat) (prior recent : List E) :
    stamp touch scope (recent ++ prior) = stamp touch scope prior ↔
      counters touch scope base (recent ++ prior) = counters touch scope base prior := by
  rw [stamp_stable, no_hit_iff]
  simp [counters, List.countP_eq_zero]

theorem stamp_iff_generation (touch : E → S → Bool) (scope : List S)
    (base : Nat) (prior recent : List E) :
    stamp touch scope (recent ++ prior) = stamp touch scope prior ↔
      generation touch scope base (recent ++ prior) = generation touch scope base prior := by
  simp [stamp_stable, generation, List.countP_eq_zero]

/-- Actual labels may skip numbers. Zero is reserved for no update. -/
def labeledStamp (label : Nat → Nat) (touch : E → S → Bool) (scope : List S)
    (h : List E) : Nat :=
  highest (fun s => label (latest (fun e => touch e s) h)) scope

theorem highest_relabel (label : Nat → Nat) (zero : label 0 = 0)
    (ordered : ∀ a b, a < b → label a < label b) (read : S → Nat) (scope : List S) :
    highest (fun s => label (read s)) scope = label (highest read scope) := by
  induction scope with
  | nil => exact zero.symm
  | cons s ss ih =>
    simp only [highest, ih]
    rcases Nat.lt_trichotomy (read s) (highest read ss) with h | h | h
    · rw [Nat.max_eq_right (Nat.le_of_lt (ordered _ _ h)), Nat.max_eq_right (Nat.le_of_lt h)]
    · rw [h, Nat.max_self, Nat.max_self]
    · rw [Nat.max_eq_left (Nat.le_of_lt (ordered _ _ h)), Nat.max_eq_left (Nat.le_of_lt h)]

theorem labeled_iff_positions (label : Nat → Nat) (zero : label 0 = 0)
    (ordered : ∀ a b, a < b → label a < label b)
    (touch : E → S → Bool) (scope : List S) (prior recent : List E) :
    labeledStamp label touch scope (recent ++ prior) = labeledStamp label touch scope prior ↔
      positions touch scope (recent ++ prior) = positions touch scope prior := by
  have injective (a b : Nat) : label a = label b ↔ a = b := by
    rcases Nat.lt_trichotomy a b with h | h | h
    · have := ordered _ _ h
      omega
    · rw [h]
      simp
    · have := ordered _ _ h
      omega
  rw [← stamp_iff_positions]
  unfold labeledStamp stamp
  rw [highest_relabel label zero ordered, highest_relabel label zero ordered, injective]

#print axioms highest_relabel
#print axioms labeled_iff_positions
#print axioms latest_le_length
#print axioms latest_or
#print axioms stamp_eq_latest
#print axioms latest_stable
#print axioms stamp_stable
#print axioms no_hit_iff
#print axioms stamp_iff_positions
#print axioms stamp_iff_counters
#print axioms stamp_iff_generation

end Freshness
