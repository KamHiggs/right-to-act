"""Recount without dependencies or compare a new run to the saved files."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def require(ok, detail):
    if not ok:
        raise SystemExit("HOLD — " + str(detail))


def read(name):
    return json.loads((ROOT / name).read_bytes())


def rerun(label, script, expected, *args, standard=True):
    cmd = [sys.executable, "-IBS" if standard else "-IB", str(ROOT / script)]
    actual = subprocess.check_output([*cmd, *map(str, args)], cwd=ROOT)
    target = (ROOT / expected).read_bytes()
    if expected.endswith(".json"):
        require(json.loads(actual) == json.loads(target), expected)
    else:
        require(actual.replace(b"\r\n", b"\n") == target.replace(b"\r\n", b"\n"), expected)
    print("PASS", label)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, help="clean pinned Sierra checkout")
    p.add_argument("--run", choices=("example", "all"), help="requires synced benchmark environment")
    p.add_argument("--workers", type=int, choices=[1, 2, 4, 8], default=4)
    opts = p.parse_args()
    if opts.run and not opts.source:
        p.error("--run requires --source")
    manifest = (ROOT / "SHA256SUMS").read_text().splitlines()
    for line in manifest:
        digest, filename = line.split("  ")
        require(Path(filename).name == filename, "manifest name")
        require(hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == digest, filename)
    print("PASS", len(manifest), "local file digests")
    rerun("1,824 matched keys and score components", "scorecard.py", "summary.json")
    rerun("30 changes by record", "scorecard.py", "changes.csv", "results.json", "--csv")
    r = read("results.json")
    case = read("example.json")["cases"][0]
    keys = ("file", "task", "trial")
    require([case[k] for k in keys] == [2, 12, 3], "example identity")
    row = next(x for x in r["cases"] if all(x[k] == case[k] for k in keys))
    require(all(case[k] == v for k, v in row.items()), "example agreement")
    for name in ("baseline", "pending", "nonempty", "both"):
        blocked = name in ("nonempty", "both")
        calls = case[name + "_writes"]
        require([(c["n_items"], c["accepted"]) for c in calls] ==
                [(3, False), (0, not blocked)], "requested operation")
        require(case[name] == [int(blocked), 1, int(blocked)], "example score")
    require(r["totals"] == dict(baseline=1324, pending=1295, nonempty=1325, both=1296), "totals")
    require(r["transitions"]["both"] == {"00":499,"01":1,"10":29,"11":1295}, "directions")
    require(not any(r[k] for k in ("interactions", "communication_changes", "baseline_mismatches")), "scope")
    print("PASS task 12 and paired transitions")
    if not opts.source:
        print("Saved data only. To recheck raw events or regrade, see Reproduce.md.")
        return
    source = opts.source.resolve()
    rerun("order-lock events", "recount.py", "recount.json", source)
    rerun("return evidence and adverse controls", "evidence.py", "evidence.json", source)
    if opts.run:
        rerun("strict single-case reproduction", "replay.py", "example.json", source, "--example", standard=False)
    if opts.run == "all":
        rerun("all four strict replays", "replay.py", "results.json",
              source, "--workers", opts.workers, standard=False)
    if not opts.run:
        print("Recorded events only. Simulator replay skipped.")


if __name__ == "__main__":
    main()
