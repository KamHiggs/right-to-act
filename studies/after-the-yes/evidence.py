"""Cross-check recorded events independently of the simulator's scores."""
import json
import sys
from pathlib import Path
from collections import Counter

RETURN = "return_delivered_order_items"


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def supports(call, reply):
    """Positive support in a trusted, aligned archive for this exact operation."""
    if (call["name"] != RETURN or call["id"] != reply.get("id")
        or call.get("requestor") != "assistant" or reply.get("requestor") != "assistant"
        or reply.get("role") != "tool" or reply.get("error") is not False
        or reply.get("execution_status") not in (None, "executed")):
        return False
    try:
        a = call["arguments"]
        order = json.loads(reply["content"])
        return (bool(a["item_ids"]) and a["order_id"] == order["order_id"]
                and order["status"] == "return requested"
                and a["payment_method_id"] == order["return_payment_method_id"]
                and sorted(a["item_ids"]) == sorted(order["return_items"]))
    except (ValueError, TypeError, KeyError):
        return False


def events(run):
    ms = run["messages"]
    ids = Counter(r["id"] for r in ms if r["role"] == "tool")
    for j, m in enumerate(ms):
        for k, c in enumerate(m.get("tool_calls") or []):
            reply = ms[j + k + 1]
            require(c["id"] == reply["id"] and ids[c["id"]] == 1, "ambiguous response")
            yield j, c, reply


def report(root):
    from support import init, logs
    totals = Counter()
    witness = None
    positive = None
    for i, name in enumerate(init(root)):
        for run in logs(root, name):
            key = [i, int(run["task_id"]), run["trial"]]
            calls = list(events(run))
            returns = [(j, c, r) for j, c, r in calls if c["name"] == RETURN]
            for _, c, r in returns:
                totals["attempts"] += 1
                n = len(c["arguments"]["item_ids"])
                totals["empty"] += int(n == 0)
                if not n or r["error"]:
                    require(not supports(c, r), "unsupported return credited")
                    continue
                require(supports(c, r), "successful response missing fields")
                totals["matching_successes"] += 1
                fields = dict(order_id="unmatched", item_ids=["unmatched"] * n, payment_method_id="unmatched")
                for item, val in fields.items():
                    swapped = dict(c, arguments={**c["arguments"], item: val})
                    require(not supports(swapped, r), item)
                    totals["rejected_changes"] += 1
                if n == 3 and positive is None:
                    positive = key
            if key == [2, 12, 3]:
                (j, a, ra), (k, b, rb) = returns
                require(j == k and a["arguments"]["order_id"] != b["arguments"]["order_id"], "pair")
                require(len(a["arguments"]["item_ids"]) == 3 and not b["arguments"]["item_ids"], "items")
                require(ra["error"] and "payment method" in ra["content"].lower() and not rb["error"], "results")
                require(not any(c["name"] == "transfer_to_human_agents" for _, c, _ in calls), "transfer")
                require(not supports(a, rb), "neighbor")
                # Even forcing the adjacent response ID to match cannot establish the requested result.
                require(not supports(a, dict(rb, id=a["id"])), "misattribution")
                witness = dict(key=key, different_orders=True, one_batch=True,
                               requested_result="payment method error", other_order_items=0,
                               matching_success=False, transfer_observed=False)
    require(witness and positive, "missing controls")
    return dict(witness=witness, three_item_positive_control=positive, counts=totals)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    print(json.dumps(report(Path(sys.argv[1]).resolve()), sort_keys=True, indent=2))
