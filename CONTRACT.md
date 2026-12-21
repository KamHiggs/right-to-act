# When is a handoff still good?

## Test contract

A fictional control room can mark job J7, revision 4, released once. A release is exactly one row in a local SQLite database. No order is sent. The action key includes a fixed tenant, the exact job, revision and effect. It stays fixed across retries, workers and renewed approval. This single-job fixture models the current state of a trusted authority. An authorized operator has already recorded an explicit decision, independently of any model or note. All four methods start with the same evidence. Only the freshness test changes.

The caller supplies a request and a receipt. The service checks the actor from a trusted simulated session, validates exact request binding and matches the receipt against its own issuance record. A receipt can move between two eligible workers on the same team. It cannot create permission. A missing, altered, offline or ineligible request cannot write. An eligible retry for an already completed immutable action can read its original outcome. That response records a fact about the past, never permission to act again.

| Method | Test before the first write |
|---|---|
| Snapshot | Trust the pass captured when the receipt was issued. Intentionally unsafe control. |
| Global | Check the current predicate and invalidate after any ledger change. |
| Conventional | Recheck the full predicate and compare the relevant per-operation generation. |
| Scoped | Recheck the same predicate and compare approval, job, policy and membership versions. |

All use one serialized authority, a stable operation ID and a uniqueness constraint. The shared store provides exclusion. Compare conventional and scoped on equal terms. We maintain every counter in the same fixture. We report the serialized decision data size and logic. We cannot infer a performance win or total system cost from this design.

## What would fail

An independent schedule oracle states whether a receipt issued at a given step is still eligible at the first commit. Test every ordering with reads a,b before respective commits A,B and one change x. Also test a withdrawal x followed by reissue y, including reads in the gap. A renewed approval may use identical words, but an old receipt must never authorize a first effect. Audit the effect table and its transaction log, including who committed and when, separately from the response text. Count unsupported first writes, duplicate effects, missed valid schedules and incorrect commit steps. One such error kills a passing claim.

Single changes are withdrawal, expiry at the boundary, new revision, removal of team access, policy closure, a gap in the authority feed, an unrelated update, time moving while still valid, approval renewal with identical words, and policy or roster replacement with identical final values. Test malformed receipts, altered bindings, disabled principals, cross-team attempts, missing proof, unavailable service and unresolved sequence gaps. Require the positive control with a different eligible worker. The clock is supplied by the authority. There is no client timestamp override.

For each serious method, use a temporary file and two worker threads on separate connections. Withdraw and reinstate before use. Both old copies must fail. Race fresh copies for 32 trials per method. Ignore the winner's result as a client would after losing its connection, reopen and replay both. Require exactly one logged release and one stable effect identifier per database. Close control is a process reopen through a new connection. This does not simulate power loss or a network partition. The weaker snapshot method remains for contrast, never for deployment.

The trusted controller applies updates in order. A known gap blocks actions until reconciliation. Missing changes that the authority itself cannot see, forged identities, broken version counters, rollback of the entire database, remote side effects and crash recovery beyond a local commit are outside this model.
