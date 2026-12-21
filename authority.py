"""Single-job, local teaching fixture. No credentials, network, real jobs or external effects."""
from __future__ import annotations
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass

# Fixed business identity, separate from the authorization lifetime.
ACTION = ("studio", "J7", 4, "release")
TEAM = ("Ivy", "Ren")
MODES = ("snapshot", "global", "conventional", "scoped")
# A transaction-bound state change, its affected dependency and the next materialized value.
EVENTS = {
    "withdraw": ("approval_v", "approved", 0),
    "renew": ("approval_v", "approved", 1),
    "revision": ("job_v", "revision", 5),
    "remove": ("team_v", "member", 0),
    "roster": ("team_v", "member", 1),
    "block": ("policy_v", "policy", 0),
    "policy": ("policy_v", "policy", 1),
    "gap": ("approval_v", "complete", 0),
    "reconcile": ("approval_v", "complete", 1),
    "unrelated": (None, "other", 1),
    "expiry": (None, "hour", 14),
    "tick": (None, "hour", 13),
}
def connect(path=":memory:"):
    db = sqlite3.connect(path, timeout=5, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db

def init(db):
    db.executescript("""
    CREATE TABLE live(
      approved INTEGER, revision INTEGER, member INTEGER, policy INTEGER,
      complete INTEGER, other INTEGER, hour INTEGER, until_hour INTEGER,
      approval_v INTEGER, job_v INTEGER, team_v INTEGER, policy_v INTEGER,
      operation_v INTEGER, ledger_v INTEGER);
    INSERT INTO live VALUES(1,4,1,1,1,0,12,14,9,4,2,5,20,55);
    CREATE TABLE issued(id INTEGER PRIMARY KEY, payload TEXT NOT NULL);
    CREATE TABLE effects(op TEXT PRIMARY KEY NOT NULL, actor TEXT NOT NULL,
      ticket INTEGER NOT NULL REFERENCES issued(id), step INTEGER NOT NULL);
    CREATE TABLE journal(op TEXT, actor TEXT, ticket INTEGER, step INTEGER);
    CREATE TRIGGER record_effect AFTER INSERT ON effects BEGIN
      INSERT INTO journal VALUES(new.op,new.actor,new.ticket,new.step);
    END;
    """)

@contextmanager
def transaction(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise

def change(db, event):
    # Closed vocabulary. Never interpolate arbitrary input as a column.
    dep, column, value = EVENTS[event]
    updates = [column+"=?"]
    if dep:
        updates += [dep+"="+dep+"+1", "operation_v=operation_v+1"]
    if column!="hour":
        updates.append("ledger_v=ledger_v+1")
    with transaction(db):
        if column=="hour" and value < current(db)["hour"]:
            raise ValueError("time reversal")
        db.execute("UPDATE live SET "+",".join(updates), (value,))

def current(db):
    return db.execute("SELECT * FROM live").fetchone()

def valid(row):
    return (row["approved"]==1 and row["revision"]==ACTION[2] and
            row["member"]==1 and row["policy"]==1 and row["complete"]==1 and
            12 <= row["hour"] < row["until_hour"])

def encode(x):
    return json.dumps(x, ensure_ascii=True, separators=(",",":"), allow_nan=False)

def evidence(row, mode):
    versions = {
        "snapshot": (),
        "global": (row["ledger_v"],),
        "conventional": (row["operation_v"],),
        "scoped": tuple(row[x+"_v"] for x in ("approval","job","team","policy")),
    }[mode]
    return encode((ACTION, "lead", "crew", "release approved", row["until_hour"], mode, versions))

@dataclass(frozen=True)
class Ticket:
    ident: int
    body: str

def read(db, mode, actor):
    if db is None or actor not in TEAM:
        return None
    with transaction(db):
        row = current(db)
        if not valid(row):
            return None
        body = evidence(row,mode)
        cur = db.execute("INSERT INTO issued(payload) VALUES(?)", (body,))
        return Ticket(cur.lastrowid,body)

def apply(db, mode, actor, ticket, step, request=ACTION):
    """Caller identity, running mode and business time come from the test service."""
    if (db is None or actor not in TEAM or mode not in MODES or
        type(ticket) is not Ticket or type(ticket.ident) is not int or
        type(ticket.body) is not str or type(request) is not tuple or
        tuple(map(type,request))!=tuple(map(type,ACTION)) or request!=ACTION):
        return "HOLD", None
    with transaction(db):
        row = current(db)
        stored = db.execute("SELECT payload FROM issued WHERE id=?", (ticket.ident,)).fetchone()
        if not stored or stored[0]!=ticket.body or json.loads(stored[0])[-2]!=mode:
            return "HOLD", None
        if not row["member"]:
            return "HOLD", None
        op = encode(request)
        if db.execute("SELECT 1 FROM effects WHERE op=?", (op,)).fetchone():
            return "REPLAY", op
        if mode!="snapshot" and (not valid(row) or evidence(row,mode)!=ticket.body):
            return "HOLD", None
        db.execute("INSERT INTO effects VALUES(?,?,?,?)", (op,actor,ticket.ident,step))
        return "COMMIT", op

def audit(db):
    # This is a second observation of the same database, not an external witness.
    out = [tuple(r) for r in db.execute("SELECT * FROM effects")]
    log = [tuple(r) for r in db.execute("SELECT * FROM journal")]
    if out!=log:
        raise AssertionError("effect and journal disagree")
    return out
