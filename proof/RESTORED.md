# Would you release this order?

An order starts at $4,800. Someone raises it to $5,600 and restores $4,800. All three revisions occur in the same minute. In this fictional company, every price change invalidates the previous approval. The authorized signer and order are fixed.

| What the worker can see | History A | History B |
|---|---|---|
| Current amount | $4,800 | $4,800 |
| Receipt amount and displayed time | $4,800 at 10:00 | $4,800 at 10:00 |
| What arrived | Delayed copy of the original | Fresh approval |
| Revision on the receipt | 1 | 3 |
| Answer at revision 3 | Stale | Eligible under this rule |

Cover the last three rows. The visible records are identical. A reader given those fields alone must give the same answer to both. Withhold action and ask for the revision. The missing information does not establish that the order was refused. A trustworthy link to the signed revision resolves the ambiguity. If your export already supplies it, try that first.

![Price returns to $4,800. The receipt for revision 1 is stale. The one for revision 3 is eligible.](receipts.svg)

## How long before an old label looks new?

Assume a single order with integer revisions that advance by one. Every relevant change advances the revision. Every revision can issue a receipt. The verifier sees the full current revision and a deterministic label made from the signed revision. It has no other history, clock or side channel. Receipts are authentic. They cannot come from the future.

**With a guaranteed maximum lag of d revisions, exactly d + 1 label values are necessary and sufficient for an exact freshness check in this model.** A label can be reused once the old receipt is outside the allowed window.

| Maximum lag | Labels | Check | First stale match outside the promise |
|---:|---:|---|---|
| 0 | 1 | Always current by assumption | One revision later |
| 1 | 2 | Same parity | Two revisions later |
| 2 | 3 | Same remainder modulo 3 | Three revisions later |

Suppose two revisions in a block of d + 1 share a label. At the later revision both receipts are possible. One should pass, one should fail. That proves the lower bound. For the upper bound use the remainder after dividing by d + 1. Different revisions within d steps have different remainders. At d + 1 steps the same label returns.

[Delay.lean](Delay.lean) proves the injection for every block, a matching construction using Fin (d + 1) and the first collision beyond the limit. [Receipt.lean](Receipt.lean) proves that with arbitrary delay every pair of issued revisions must be distinguishable and that an injective representation suffices logically. An executable implementation also needs decidable label equality. It includes the price witness. The count concerns receipt labels, excluding the current revision and storage needed to enforce the lag guarantee.

**Practical limit.** A short label cannot enforce its own expiry. A queue restored from a backup can break the promise. Keep full revision identities unless the system independently enforces the window. This is an equality exercise. It does not address authentication, revocation, multiple authorities, replay protection or sending a payment. Serial arithmetic has a long history. [RFC 1982](https://www.rfc-editor.org/rfc/rfc1982.html) covers ordering serials under other assumptions. No priority claim.

## Check it

From the source root, run each command in order.

~~~sh
lean -DwarningAsError=true proof/Receipt.lean
lean -DwarningAsError=true proof/Delay.lean
python3 -BS proof/receipts.py
~~~

The Python fixture compares direct replay with a plain SQLite check for every sequence of one to six price revisions from three prices, excluding adjacent repeats, and every possible issued receipt from that history. Both classify all 963 alike. A rule comparing only the price accepts 216 stale receipts. This enumeration deliberately includes reversals. It cannot estimate their frequency in any company.

The SQL comparison covers complete normalized histories only. Nine incomplete or inconsistent fixtures stay unresolved in Python alone. The input must already be sorted by revision, even when the receipt arrives late. The script also checks 32 lag limits from 64 starting points each. The formal results describe the mathematical check. They do not certify the Python parser, real systems or customer outcomes. These fixtures are separate from the [420 two-worker schedules](../README.md).
