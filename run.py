"""Run with Python 3.11+ from this directory. Only temporary local databases are written."""
import itertools
import json
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

import authority as a

if not __debug__:
    raise SystemExit("Use Python without -O. This experiment uses assertions.")

# Fixed expected outcomes, separate from the SQLite transition and predicate code.
CHANGES = {
    "withdraw": "stop", "expiry": "stop", "revision": "stop",
    "remove": "stop", "block": "stop", "gap": "stop",
    "unrelated": "keep", "tick": "keep",
    "renew": "replace", "roster": "replace", "policy": "replace",
    "withdraw+renew": "gap_then_replace",
}

def schedules(change):
    tokens = "abABx" + ("y" if "+" in change else "")
    for order in itertools.permutations(tokens):
        s = "".join(order)
        if s.index("a")>s.index("A") or s.index("b")>s.index("B"):
            continue
        if "y" in s and s.index("x")>s.index("y"):
            continue
        yield s

def eligible(s, what):
    """Compute allowed steps by positions alone. Never consult a ticket or the implementation."""
    x = s.index("x")
    for worker in "AB":
        r,c = s.index(worker.lower()),s.index(worker)
        if c<x or what=="keep" or (what=="replace" and r>x) or (what=="gap_then_replace" and r>s.index("y")):
            yield c, a.TEAM["AB".index(worker)]

def play(s, change, mode):
    allowed = sorted(eligible(s, CHANGES[change]))
    receipts, statuses = {}, []
    with closing(a.connect()) as db:
        a.init(db)
        for step,t in enumerate(s):
            if t in "xy":
                a.change(db,change.split("+")["xy".index(t)])
                continue
            who = a.TEAM["ab".index(t.lower())]
            if t.islower():
                receipts[who] = a.read(db, mode, who)
            else:
                statuses.append(a.apply(db,mode,who,receipts[who],step)[0])
        log = a.audit(db)
    actual = [(step,actor) for op,actor,ticket,step in log]
    assert statuses.count("COMMIT")==len(actual)
    return dict(schedule=s, change=change, mode=mode, statuses=statuses,
                eligible=allowed, effects=actual, unsupported=any(r not in allowed for r in actual),
                duplicate=len(actual)>1, missed=bool(allowed and not actual),
                wrong_step=bool(actual and allowed and actual[0]!=allowed[0]))

def main_grid():
    results = {}
    for mode in a.MODES:
        cases = [play(s,event,mode) for event in CHANGES for s in schedules(event)]
        assert len(cases)==420
        summary = dict(schedules=len(cases), eligible=sum(bool(v['eligible']) for v in cases),
                       completed=sum(bool(v['effects']) for v in cases),
                       on_time=sum(bool(v['effects'] and v['eligible'] and v['effects'][0]==v['eligible'][0]) for v in cases))
        for k in ('unsupported','duplicate','missed','wrong_step'):
            summary[k] = sum(x[k] for x in cases)
        summary['failures_by_change'] = dict(Counter(x['change'] for x in cases if any(
            x[k] for k in ('unsupported','duplicate','missed','wrong_step'))))
        results[mode] = dict(summary=summary,cases=cases)
    return results

def checks(mode):
    passed = []
    with closing(a.connect()) as db:
        a.init(db)
        root = a.read(db,mode,"Ivy")
        def hold(tag,t=root,actor="Ren",req=a.ACTION,con=db):
            assert a.apply(con,mode,actor,t,0,req)==("HOLD",None),tag
            assert not a.audit(db)
            passed.append(tag)
        hold("unavailable",con=None)
        hold("missing",None)
        hold("unknown",a.Ticket(41,root.body))
        hold("altered",a.Ticket(root.ident,root.body+" "))
        hold("untrusted session",actor="Guest")
        for pos,other in enumerate(["elsewhere","J9",5,"inspect"]):
            req = list(a.ACTION)
            req[pos] = other
            hold(("tenant","job","revision","effect")[pos],req=tuple(req))
        hold("numeric type",req=("studio","J7",4.0,"release"))
        assert a.read(db,mode,"Guest") is None
        a.change(db,"gap")
        assert a.read(db,mode,"Ivy") is None
        hold("unknown sequence")
        a.change(db,"reconcile")
        hold("old after reconciliation")
        fresh = a.read(db,mode,"Ivy")
        op = a.encode(a.ACTION)
        assert a.apply(db,mode,"Ren",fresh,1)==("COMMIT",op)
        assert a.apply(db,mode,"Ivy",fresh,2)==("REPLAY",op)
        assert a.apply(db,mode,"Ren",fresh,3,("studio","J7",5,"release"))==("HOLD",None)
        assert a.audit(db)==[(op,"Ren",fresh.ident,1)]
        passed.extend(["transfer","replay","conflicting retry"])
        size=len(root.body.encode())
    return dict(controls=passed,payload_bytes=size)

def race(path, mode):
    with closing(a.connect(path)) as db:
        a.init(db)
        old = [a.read(db,mode,x) for x in a.TEAM]
        a.change(db,"withdraw")
        a.change(db,"renew")
        for who,token in zip(a.TEAM,old):
            assert a.apply(db,mode,who,token,1)==("HOLD",None)
        assert not a.audit(db)
        fresh = [a.read(db,mode,x) for x in a.TEAM]
    start = Barrier(2,timeout=8)
    def worker(who,ticket):
        with closing(a.connect(path)) as db:
            start.wait()
            return a.apply(db,mode,who,ticket,2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(worker,w,t) for w,t in zip(a.TEAM,fresh)]
        statuses=[f.result() for f in futures]
    # The harness inspects responses, but the retrying workers receive neither.
    with closing(a.connect(path)) as db:
        retries=[a.apply(db,mode,w,t,3) for w,t in zip(a.TEAM,fresh)]
        rows=a.audit(db)
    op=a.encode(a.ACTION)
    assert sorted(statuses)==[("COMMIT",op),("REPLAY",op)]
    assert retries==[("REPLAY",op)]*2
    winner=statuses.index(("COMMIT",op))
    assert rows==[(op,a.TEAM[winner],fresh[winner].ident,2)]
    return dict(winner=a.TEAM[winner],responses=statuses,retries=retries,journal=rows)

def run():
    out=main_grid()
    with tempfile.TemporaryDirectory() as td:
        for mode in ("conventional","scoped","global"):
            d=out[mode]
            d.update(checks(mode))
            d["races"]=[race(Path(td)/f"{mode}{i}.db",mode) for i in range(32)]
    return out

def reduced(out):
    return {m:dict(**d["summary"],race_count=len(d.get("races",[])),controls=len(d.get("controls",[])),
                   payload_bytes=d.get("payload_bytes")) for m,d in out.items()}

if __name__=="__main__":
    out=run()
    report=reduced(out)
    print(json.dumps(report,indent=2))
    if len(sys.argv)>1:
        with open(sys.argv[1],"x") as f:
            json.dump(out,f,separators=(",",":"))
    if Path("expected.json").is_file():
        assert report==json.loads(Path("expected.json").read_text())
        print("Matched the reference results. Race winners may vary.")
