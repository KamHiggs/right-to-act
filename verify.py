"""Read-only replay. Python 3.11+, no downloads or accounts."""
import json
import hashlib
import sys
from pathlib import Path
import run
import ablate
import make_lab

def verify():
    if sys.version_info<(3,11) or not __debug__:
        raise SystemExit("Use Python 3.11+ with assertions enabled")
    for line in Path("CHECKSUMS.sha256").read_text().splitlines():
        h,file=line.split("  ",1)
        p=Path(file)
        assert p.name==file and p.is_file() and not p.is_symlink()
        assert hashlib.sha256(p.read_bytes()).hexdigest()==h,file
    print("File hashes match.")
    results=run.run()
    assert run.reduced(results)==json.loads(Path("expected.json").read_text())
    for method in ("conventional","scoped"):
        assert all(row["effects"]==row["eligible"][:1] for row in results[method]["cases"])
    print("420 sequences per method and 96 two-worker races reproduced.")
    assert ablate.sweep()==json.loads(Path("omissions.json").read_text())
    print("Five omission sweeps and separate controls reproduced.")
    assert make_lab.render()==Path("lab.html").read_text()
    print("The offline lab matches the new simulation.")

if __name__=="__main__":
    verify()
