"""Read only archived retail traces. Emit aggregate results without transcript data.

Run python3 -IBS recount.py /path/to/tau2-bench at revision 9daa383. Standard
output contains the receipt. No imports or execution of benchmark code.
"""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json

import sys

if not __debug__:
    raise RuntimeError("Run without -O so the validation checks remain enabled.")
SOURCE = Path(sys.argv[1]) / "data/tau2/results/final"
ITEM = "modify_pending_order_items"
ADDRESS = "modify_pending_order_address"
MODIFIED = "pending (item modified)"
FIELDS = {"address1", "address2", "city", "state", "country", "zip"}


def inspect(sim):
    # Pair each result by id. Check that invocation order (batch, offset)
    # and observed return order agree for the two tools, including errors.
    waiting = {}
    last = (-1, -1)
    by_order, prior_address = {}, {}
    matches = []
    foreign = 0
    for batch, msg in enumerate(sim["messages"]):
        for pos, call in enumerate(msg.get("tool_calls") or []):
            assert call["id"] not in waiting
            waiting[call["id"]] = ((batch, pos), call)
        if msg["role"] != "tool":
            continue
        at, call = waiting.pop(msg["id"])
        if call["name"] not in (ITEM, ADDRESS):
            continue
        assert at > last
        last = at
        if msg["error"] is True:
            continue
        assert msg["error"] is False
        result = json.loads(msg["content"])
        oid, addr = result["order_id"], result["address"]
        args = call["arguments"]
        assert oid == args["order_id"] and set(addr) == FIELDS
        if call["name"] == ITEM:
            assert result["status"] == MODIFIED and oid not in by_order
            by_order[oid] = (at, addr)
            continue
        assert addr == {key: args[key] for key in FIELDS}
        # The result status independently checks the same-order join.
        assert (result["status"] == MODIFIED) == (oid in by_order)
        if oid in by_order:
            before, original = by_order[oid]
            matches.append((before[0] == at[0], addr == original,
                            prior_address.get(oid) == addr))
        elif by_order:
            foreign += 1
        prior_address[oid] = addr
    assert not waiting
    assert len(matches) <= 1  # verified property of these files
    reward = sim["reward_info"]["reward"]
    assert reward in (0, 1)
    one = int(reward)
    counts = Counter(traces=1, historic_reward_1=one)
    if foreign:
        counts["different_order_calls"] = foreign
        counts["different_order_traces"] = 1
        if not matches:
            counts["different_order_only_traces"] = 1
            counts["different_order_only_reward_1"] = one
    if matches:
        batch, unchanged, repeat = matches[0]
        for key in ["matched", "same_batch" if batch else "later_batch",
                    "equal_address" if unchanged else "changed_address"]:
            counts[key] = 1
            counts[key + "_reward_1"] = one
        if repeat:
            counts["repeat_of_earlier_address_write"] = 1
            counts["repeat_of_earlier_address_write_reward_1"] = one
    return counts


def main():
    paths = sorted(SOURCE.glob("*_retail_*_4trials.json"))
    assert len(paths) == 4
    total = Counter()
    task_counts = defaultdict(Counter)
    files = {}
    for path in paths:
        content = path.read_bytes()
        sims = json.loads(content)["simulations"]
        keys = {(s["task_id"], s["trial"]) for s in sims}
        assert len(sims) == len(keys) == 456
        subtotal = Counter()
        for sim in sims:
            counts = inspect(sim)
            subtotal.update(counts)
            task_counts[sim["task_id"]].update(counts)
        files[path.name] = {"sha256": hashlib.sha256(content).hexdigest(),
                            "counts": subtotal}
        total.update(subtotal)
    tasks = {k: task_counts[k] for k in sorted(task_counts, key=int)
             if task_counts[k]["matched"] or task_counts[k]["different_order_traces"]}
    print(json.dumps({
        "scope": "Archived responses only. No execution or rescoring.",
        "method": [
            "Use tool IDs to match calls to error=false responses. Verify order IDs and return order.",
            "Same batch means one assistant message with the item call listed before the address call.",
            "Check the join against the pending (item modified) status in the address response.",
            "Compare the full six-field address in both successful responses exactly. Check address payload against response.",
            "Different order means no earlier successful item modification on this order, but one on another order.",
            "There is at most one matched address call in each trace. Omitted counter fields are zero.",
            "Task denominators include all archived trials of that task."
        ],
        "totals": total, "by_task": tasks, "by_file": files,
    }, indent=2))


if __name__ == "__main__":
    main()
