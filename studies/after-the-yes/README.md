# After the Yes

**Can a simulator get more accurate and still give an assistant full credit for an unfinished job?**

[Kamden Higgs](https://orcid.org/0009-0008-4644-6274) · Higgs AI · A reproducible study of Sierra’s τ²-bench retail simulator

![A retail simulation gave full credit even though the requested return failed.](After-the-Yes.png)

**Try it in under a minute.** Download [GreenDoor.html](GreenDoor.html), open it in your browser and select **Reject empty requests**. Watch order A as the score changes. The page includes its own data and runs offline. The switches show computed results. To run the evaluator yourself, use the [reproduction instructions](Reproduce.md).

## Two orders, one promise

A simulated shopper asked to return three items. The assistant told them the return had started. The tool had rejected the request because the refund method did not match. A second call in the same turn selected **zero items on a different order**. The simulator accepted that request and changed the other order.

We added a rule that rejects empty selections. Now the second order stays untouched. The same conversation earns **1/1 instead of 0/1**. The requested return still failed.

Why the pass? The archived reference also tries a return that fails, then calls for a human handoff. Neither changes the database. The recorded assistant made no handoff. On this task the two scoring components check the final database and a list of required phrases that happens to be empty. Both now pass. **The unanswered question is whether the evidence supports the promise made to the shopper.**

[Compare the two calls](example.json) · [Check the order match](evidence.json) · [Find the original](Reproduce.md#locate-the-case)

## How much does a rule change move the score?

[bnayahu reported the order-lock issue](https://github.com/sierra-research/tau2-bench/issues/708). After an item edit, a check for the word “pending” also accepts “pending (item modified)”. We measured the effect of requiring the exact status for address and payment changes. Separately we required a nonempty selection for item changes, exchanges and returns.

We kept all **1,824** saved conversations fixed. Each row below uses Sierra’s pinned evaluator and the task definitions embedded in the four archives. Every baseline database, communication and total score matched the saved value.

| Simulator rule | Full passes | Pass → fail | Fail → pass | Same total |
|---|---:|---:|---:|---:|
| Original | 1,324 | 0 | 0 | 1,824 |
| Exact pending status only | 1,295 | 29 | 0 | 1,795 |
| Nonempty selection only | 1,325 | 0 | 1 | 1,823 |
| Both | 1,296 | 29 | 1 | 1,794 |

**The net drop of 28 hides 30 changed total scores.** The two rules affected disjoint sets of total scores. There was no additional interaction on these 1,824 totals. The single gain above comes from the empty-selection rule alone. It is a separate issue from the order lock.

* **Why 29?** The archived responses contain 43 successful address calls after an item edit on the same order. Of the 30 such histories with full credit, 29 changed the address. One repeated its existing address and kept the pass. A record can contain a blocked call without losing credit.
* **Why count both directions?** Reviewing only new failures would miss the newly credited return. Reviewing only improvements would miss all 29 newly rejected histories.
* **What would we test on a release?** For each promised action, match the actual request, order, items, payment method and outcome. Record failed and unknown results separately. Require a separate receipt for a human handoff if that is part of the service contract.

[All changed totals](changes.csv) · [Per-file summary](summary.json) · [Full component scores](results.json) · [Order-lock count](recount.json) · [Review plan](Plan.md)

## Scope and credit

These are historical simulations with fixed language, arguments and call order. A live assistant might recover, ask a question or make a different mistake. The score measures agreement with this rubric. It does not establish live agent reliability, real customer harm, model rank or financial savings. One unusual request is a regression case, with no basis for a prevalence estimate in a business.

Sierra Research supplies the [benchmark, simulator, tasks and saved runs](https://github.com/sierra-research/tau2-bench/tree/9daa383b5fe51615248e320759c86a9e100ba5fa) under the accompanying [upstream notice](Sierra-LICENSE.txt). See the [retail policy](https://github.com/sierra-research/tau2-bench/blob/9daa383b5fe51615248e320759c86a9e100ba5fa/data/tau2/domains/retail/policy.md#L110), [prior order-lock report](https://github.com/sierra-research/tau2-bench/issues/708) and [earlier discussion of missing actions](https://github.com/sierra-research/tau2-bench/issues/384).

**Higgs AI’s contribution** is the matched four-way replay, the isolation of the newly credited case and the checks readers can rerun. Kamden Higgs directed the research and owns release decisions. AI systems contributed substantially to implementation, review, testing, analysis and writing. No upstream endorsement or independent human audit is implied.
