#!/bin/sh
# Compile each module from source. Optional differential check needs Python 3.11+.
set -eu
cd "$(dirname "$0")"
case "$#:${1:-}" in
    0:|1:--replay) ;;
    *) echo "usage: ./verify-lean.sh [--replay]" >&2; exit 2 ;;
esac
lean=${LEAN:-lean}
build=$(mktemp -d "$PWD/.lean-check.XXXXXXXX")
trap 'rm -rf "$build"' EXIT
trap 'exit 1' HUP INT TERM
export LEAN_PATH="$build"
"$lean" --version
for module in Freshness Approval Boundaries; do
    "$lean" -DwarningAsError=true -R proof -o "$build/$module.olean" "proof/$module.lean"
done
"$lean" -DwarningAsError=true -R proof proof/Replay.lean
if [ "$#" -eq 1 ]; then
    "${PYTHON:-python3}" -BS proof/replay.py "$lean"
fi
