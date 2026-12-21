"""Fault injection on in-memory teaching fixtures only. Does not edit the benchmark."""
import json
import sqlite3
from contextlib import contextmanager, closing
from pathlib import Path
from unittest.mock import patch
import authority as a
import run

@contextmanager
def omit(which):
    original_evidence, original_apply = a.evidence, a.apply
    def body(row,mode):
        data=json.loads(original_evidence(row,mode))
        data[-1].pop(("approval","job","team","policy").index(which))
        return a.encode(data)
    def bypass_predicate(*args,**kwargs):
        # Omit this check only when committing. Ticket issuance is unchanged.
        with patch.object(a,"valid",lambda row:True):
            return original_apply(*args,**kwargs)
    if which=='predicate':
        with patch.object(a,"apply",bypass_predicate):
            yield
    else:
        with patch.object(a,"evidence",body):
            yield

def probe_grid(which):
    with omit(which):
        failures=[]
        for k,v in run.CHANGES.items():
            for s in run.schedules(k):
                trial=run.play(s,k,"scoped")
                if trial['unsupported']:failures.append(k+'/'+s)
                assert not trial['duplicate'] and not trial['missed']
        return dict(unsupported=len(failures),first=failures[0] if failures else None)

def same_job():
    with closing(a.connect()) as db:
        a.init(db)
        receipt=a.read(db,"scoped","Ivy")
        # A new job record replaces its predecessor with the same visible fields.
        db.execute("UPDATE live SET job_v=job_v+1, operation_v=operation_v+1, ledger_v=ledger_v+1")
        return a.apply(db,"scoped","Ren",receipt,0)[0]

class Fixture:
    """Vary the two duplication checks while keeping serialization and authorization."""
    def __init__(self,db,lookup,unique):
        self.db,self.lookup,self.unique=db,lookup,unique
    def executescript(self,script):
        token='CREATE TABLE effects(op TEXT PRIMARY KEY NOT NULL'
        assert script.count(token)==1
        if not self.unique:script=script.replace(token,'CREATE TABLE effects(op TEXT NOT NULL')
        return self.db.executescript(script)
    def execute(self,sql,*args):
        if not self.lookup and sql.startswith('SELECT 1 FROM effects WHERE op='):
            return self.db.execute('SELECT 1 WHERE 0')
        return self.db.execute(sql,*args)
    @property
    def in_transaction(self):return self.db.in_transaction

def duplicates(lookup,unique):
    with closing(a.connect()) as real:
        f=Fixture(real,lookup,unique)
        a.init(f)
        receipts=[a.read(f,"scoped",w) for w in a.TEAM]
        answers=[]
        for i,w in enumerate(a.TEAM):
            try:
                answers.append(a.apply(f,"scoped",w,receipts[i],i)[0])
            except sqlite3.IntegrityError:
                answers.append("CONSTRAINT")
        return dict(replies=answers,effects=len(a.audit(f)))

def sweep():
    out={k:probe_grid(k) for k in ("approval","job","team","policy","predicate")}
    with omit("job"):changed=same_job()
    return dict(grid=out,extra_job=dict(control=same_job(),without_job=changed),
                repeats={f"lookup_{x}_key_{y}":duplicates(x,y) for x in (1,0) for y in (1,0)})

if __name__=="__main__":
    data=sweep()
    print(json.dumps(data,indent=2))
    if Path("omissions.json").exists():
        assert data==json.loads(Path("omissions.json").read_text())
        print("Matched the extra challenges.")
