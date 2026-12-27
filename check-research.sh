#!/bin/sh
# Local proof + finite comparisons + original checks. No network access required.
set -eu
cd "$(dirname "$0")"
LEAN=${LEAN:-lean}
export LEAN
"$LEAN" --version | grep -F 'version 4.24.0,'
python3 -B -c 'import sys; sys.exit("Use Python 3.11+ with assertions") if sys.version_info<(3,11) or not __debug__ else None'
python3 -IBS - <<'CHECK'
import hashlib,json
from pathlib import Path
if Path("SHA256SUMS.json").exists():
    pairs=json.loads(Path("SHA256SUMS.json").read_text())["files"].items()
else:
    pairs=[]
    for path in (Path("CHECKSUMS.sha256"),Path("PROOF.sha256")):
        if path.exists():
            for row in path.read_text().splitlines():
                checksum,name=row.split("  ",1)
                pairs.append((name,checksum))
for name,digest in pairs:
    if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:
        raise SystemExit("Unexpected content in "+name)
print("Checked",len(pairs),"file hashes")
CHECK
sh verify-lean.sh --replay
"$LEAN" -DwarningAsError=true proof/Receipt.lean
"$LEAN" -DwarningAsError=true proof/Delay.lean
python3 -BS proof/receipts.py
python3 -BS verify.py
printf "%s\n" "PASS · right-to-act research checks"
