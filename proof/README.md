# Can one number detect a withdrawn approval?

Ivy reads “Release approved” for J7. The lead withdraws that approval, then puts the same words back. Ren presents Ivy’s receipt. **The old receipt fails even though every visible approval field has returned to its previous value.** Reading the renewed approval lets Ren proceed immediately if the job is still eligible.

This supplement to [The right to act](../README.md) checks the freshness part of that decision in Lean. Kamden Higgs of Higgs AI directed the underlying experiment. Codex wrote the formal model and the comparison with the original fixture.

[Restored orders and receipt labels](RESTORED.md) is a separate result for a single authority with a known delay limit. The complete research command also checks this companion.

## What the number means

For each source, record the position of its most recent update in a single visible commit order. Save the largest position among the sources the job depends on. Compare it again at use.

A new relevant update has a position larger than every position seen at the earlier read. If only unrelated sources change, none of the saved job’s source positions change. This yields a precise equivalence for two snapshots of the same history.

| The comparisons below agree on freshness | Lean result |
|---|---|
| The maximum stays equal exactly when no relevant update intervenes | `stamp_stable` |
| Comparing that maximum agrees with comparing every relevant position | `stamp_iff_positions` |
| The same result holds with gaps in the commit numbers | `labeled_iff_positions` |
| Comparing every local counter, or one correctly maintained per-job generation, gives the same answer | `stamp_iff_counters`, `stamp_iff_generation` |

[Freshness.lean](Freshness.lean) proves these results for any finite list of dependencies and any finite histories. The list is fixed across the two reads. A source can appear more than once. A single commit may update multiple sources. The proof stores newest events first, so `recent ++ prior` is the later snapshot. The numerical version values can differ between methods. Only the equality decisions coincide.

The model assumes two consistent prefixes of one history, complete reporting of affected sources including same-value replacements, and strictly increasing commit labels in visibility order. Zero denotes no change since a common baseline. Natural numbers cannot wrap. Restoring an older authority, missing part of an update, or changing which sources matter invalidates this argument.

## Where the rule can fail

[Boundaries.lean](Boundaries.lean) checks these examples by reduction.

- **Local counters.** A team replacement in [authority.py](../authority.py) moves the version vector from `[9,4,2,5]` to `[9,4,3,5]`. Both maxima are 9. Reusing that maximum admits a stale ticket. The published method compares all four counters.
- **Reserved numbers.** A delayed approval tagged 12 becomes visible after a job tagged 16. The approval was previously 7. The maximum stays 16.
- **Changed dependencies.** Dropping the team from the second comparison hides a roster replacement. A change *to* the team record is a tracked update when the team stays in scope.
- **Attribution.** A renewal and a roster update in different histories can produce the same maximum. The number alone cannot identify which source changed.

[Approval.lean](Approval.lean) models the [J7 contract](../CONTRACT.md). The first write requires a valid read, current eligibility and unchanged evidence. `withdrawal_blocks` covers any intervening withdrawal. `same_words_new_permission` covers restoration and a successful fresh read. At hour 14 every version can still match and `expiry_blocks` rules out the write. An unrelated update preserves eligibility.

The model assumes a trusted actor, a fixed action, a fixed deadline, matching issuance and binding checks, and no earlier effect. It leaves transaction isolation, retries, duplicate prevention, clock integrity and real-world delivery to the surrounding system. It proves no performance advantage. Computing the maximum may still require reading every relevant source.

## Reproduce from the repository root

Use Lean 4.24.0 with its bundled Std library. The script recompiles in a temporary directory and prints the axiom dependencies of all 24 named results. Only Lean’s standard `propext`, `Classical.choice` and `Quot.sound` occur.

```sh
./verify-lean.sh
./verify-lean.sh --replay
python3 -BS verify.py
```

The second and third commands require Python 3.11+ with SQLite. Set `LEAN` or `PYTHON` to the corresponding executable path to override the shell script’s defaults. The final command runs the original checks separately.

[Replay.lean](Replay.lean) emits model decisions for every valid sequence of zero, one or two changes and every possible read boundary. The fixture rejects the clock reversal from expiry to an earlier tick, so the comparison excludes that sequence. Lean leaves such a clock expired. [replay.py](replay.py) checks the set of cases independently, replays each with Ivy reading and Ren attempting the first write, and checks eligibility, counters, operation generation, replies, effect rows and journal entries. It also compares the scalar with a chronological scan of the fixture’s event map.

Each of the two SQLite methods, scoped and conventional, agreed with Lean on **454 cases, including 65 writes and 389 holds**. These are overlapping scripted examples. The SQLite code has no scalar mode. The comparison links the model to the fixture on these inputs and leaves general Python and database correctness unproved.
