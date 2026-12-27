"""Standalone fictional policy. Python 3.11+, standard library, no external actions."""
from dataclasses import dataclass, replace
from itertools import product
from sqlite3 import connect
from contextlib import closing

@dataclass(frozen=True)
class Export:
    # The input contract is one order, one authorized signer, no revocation.
    # Sequence numbers encode price revisions, independent of arrival order.
    changes: tuple[tuple[int, int], ...]
    through: int
    signed: int | None
    display_minute: str = "10:00"
    approved_price: int = 4800

    def project(self):
        return self.changes[-1][1], self.approved_price, self.display_minute

def natural(n):
    return type(n) is int and 0 < n < 2**63

def replay(row):
    """Require all price revisions through a separately attested cutoff."""
    if not natural(row.through) or not natural(row.signed) or not natural(row.approved_price):
        return "UNKNOWN"
    if len(row.changes) != row.through or row.signed > row.through:
        return "UNKNOWN"
    previous = None
    for expected, (version, amount) in enumerate(row.changes,1):
        if not natural(version) or version != expected or not natural(amount) or amount == previous:
            return "UNKNOWN"
        if version == row.signed and amount != row.approved_price:
            return "UNKNOWN"
        previous = amount
    return "ELIGIBLE" if row.through == row.signed else "STALE"

def sql(db,row):
    """A conventional control on normalized, complete histories."""
    db.execute("DELETE FROM changes")
    db.executemany("INSERT INTO changes VALUES(?,?)",row.changes)
    return db.execute("""SELECT CASE WHEN EXISTS
        (SELECT 1 FROM changes WHERE revision=? AND price=?
         AND revision=(SELECT MAX(revision) FROM changes))
         THEN 'ELIGIBLE' ELSE 'STALE' END""",(row.signed,row.approved_price)).fetchone()[0]

def check():
    if not __debug__:
        raise SystemExit("enable assertions")
    old=Export(((1,4800),(2,5600),(3,4800)),3,1)
    fresh=replace(old,signed=3)
    assert old.project() == fresh.project() and replay(old) != replay(fresh)
    assert replay(old) == "STALE" and replay(fresh) == "ELIGIBLE"
    for bad in (replace(old,signed=None), replace(old,through=4),
                replace(old,changes=(old.changes[0],old.changes[2])),
                replace(old,changes=((1,4800),(3,5600),(4,4800))),
                replace(old,changes=((1,4800),(2,5600),(2,4800))),
                replace(fresh,signed=2),replace(old,signed=True),
                replace(old,changes=old.changes[::-1]),replace(old,signed=4)):
        assert replay(bad)=="UNKNOWN"
    cases=bad_accepts=0
    with closing(connect(':memory:')) as db:
        db.execute("CREATE TABLE changes(revision INTEGER PRIMARY KEY,price INTEGER)")
        for size in range(1,7):
            for prices in product((4800,5200,5600),repeat=size):
                if any(a==b for a,b in zip(prices,prices[1:])):
                    continue
                for issued,amount in enumerate(prices,1):
                    row=Export(tuple(enumerate(prices,1)),size,issued,approved_price=amount)
                    expected="ELIGIBLE" if size==issued else "STALE"
                    assert replay(row)==sql(db,row)==expected
                    bad_accepts += int(prices[-1]==amount and issued!=size)
                    cases+=1
    assert (cases,bad_accepts)==(963,216)
    print(f"{cases} complete receipts matched SQL. The amount-only rule falsely accepted {bad_accepts}.")
    print("Nine incomplete or inconsistent inputs stayed UNKNOWN.")
    for d in range(32):
        for issued in range(64):
            for lag in range(d+2):
                equal = issued%(d+1)==(issued+lag)%(d+1)
                assert equal == (lag==0 or lag==d+1)
    print("32 lag limits, each with 64 starts. Every first out-of-bound step collides.")

if __name__=='__main__':
    check()
