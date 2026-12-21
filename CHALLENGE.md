# Would the tests notice a broken check?

These are extra experiments specified after seeing the 420-order results. The primary methods and counts stay unchanged. During review, Solara asked for one dependency removed at a time. Claude Code asked for the live predicate and unique key controls. Run all changes only on ephemeral, in-memory copies of the fictional exercise.

For each omitted field in the scoped version vector, rerun every order, with the same current-state predicate, replay lookup and unique key. Also bypass only the current predicate at commit, retain all versions and exercise the deadline. Report unsupported releases and examples. An omission with no changed result shows a gap in this test.

The initial grid contains no replacement of a job record with identical fields. Test this additional case separately. A same-value replacement advances the job generation under the stated rule. Old receipts should no longer apply.

For deduplication, keep state validation and the write transaction. Test the four combinations of explicit lookup and primary key (both, either alone, neither). Count invalid or duplicate writes, unavailable prior results and database constraint errors separately. A constraint failure is a safe refusal but fails the retry contract. An undetected missing constraint means other mechanisms still mask it here.

## Results

Run `python3 -BS ablate.py` to repeat the challenge. [Expected results](omissions.json)

| Omitted at commit | Unsupported releases in the 420 schedules | First affected event |
|---|---:|---|
| Approval version | 26 | Same-word renewal |
| Job version | 0 | None in the primary set |
| Team version | 8 | Replacement of team record |
| Policy version | 8 | Replacement of policy record |
| Current predicate | 10 | Exact expiry |

When the job revision changed visibly, the current predicate caught it even without the job version. The additional replacement test changes the job generation while keeping all visible fields fixed. The complete receipt held. The one without the job version released. This is one new case, outside the 420.

In the separate two-attempt control, removing just the primary key left one effect. Serialization plus the existing lookup still prevented a duplicate. Removing just the lookup produced a constraint error instead of recovering the earlier result. Removing both produced two effects. This distinguishes safely refusing a duplicate from helping a caller recover after losing a reply.

The scope of each omission matters. Removing one recorded version does not remove the corresponding live predicate. Removing the live predicate leaves a separate current team-access check for earlier results. All comparisons use the same SQLite transaction boundary.
