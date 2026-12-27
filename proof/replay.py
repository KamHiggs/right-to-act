"""Differential check of the Lean first-write rule against the unmodified fixture."""
from contextlib import closing
from itertools import product
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import authority as fixture

if sys.version_info < (3, 11) or not __debug__:
    raise SystemExit("Use Python 3.11+ with assertions enabled")


def latest(trace):
    # A scan of chronological commits using the public event mapping.
    return max((i for i, name in enumerate(trace, 1) if fixture.EVENTS[name][0]),
               default=0)


def check(lean):
    expected = {(trace, cut)
                for n in range(3)
                for trace in product(fixture.EVENTS, repeat=n)
                if trace != ("expiry", "tick")
                for cut in range(n + 1)}
    run = subprocess.run([lean, "-DwarningAsError=true", "--run", "proof/Replay.lean"],
                         cwd=ROOT, text=True, capture_output=True)
    if run.returncode or run.stderr:
        raise SystemExit(run.stderr + run.stdout or "Lean replay failed")

    seen = set()
    accepted = 0
    for line in run.stdout.splitlines():
        names, *fields = line.split("\t")
        cut, issued, live, old, new, vector, generation, allow = map(json.loads, fields)
        trace = tuple(names.split(",")) if names else ()
        case = (trace, cut)
        assert case in expected and case not in seen, case
        seen.add(case)
        accepted += allow
        assert (old, new) == (latest(trace[:cut]), latest(trace)), case
        for mode in ("scoped", "conventional"):
            with closing(fixture.connect()) as db:
                fixture.init(db)
                for event in trace[:cut]:
                    fixture.change(db, event)
                ticket = fixture.read(db, mode, "Ivy")
                assert (ticket is not None) == issued, (mode, case)
                for event in trace[cut:]:
                    fixture.change(db, event)
                row = fixture.current(db)
                assert fixture.valid(row) == live, (mode, case)
                assert [row[k + "_v"] for k in ("approval", "job", "team", "policy")] == vector, case
                assert row["operation_v"] == generation, case
                step = len(trace) + 1
                status, op = fixture.apply(db, mode, "Ren", ticket, step)
                wanted = ("COMMIT", fixture.encode(fixture.ACTION)) if allow else ("HOLD", None)
                assert (status, op) == wanted, (mode, case, status, wanted)
                effects = [(op, "Ren", ticket.ident, step)] if allow else []
                assert fixture.audit(db) == effects, (mode, case)
    assert seen == expected, expected - seen
    print(f"{len(seen)} read boundaries per mode, {accepted} first writes, "
          f"{len(seen)-accepted} holds. Both SQLite modes agree with Lean.")


if __name__ == "__main__":
    check(sys.argv[1])
