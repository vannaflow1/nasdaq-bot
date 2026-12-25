#!/usr/bin/env bash
# One command: compile VoltaBandBreakout.cs against the stand-ins, compare it with Volta's Python simulation, test the guards.
# Needs python3 (numpy, pandas) and Mono's C# compiler:
#   apt-get install mono-mcs mono-runtime libmono-system-componentmodel-dataannotations4.0-cil
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; cs="$here/../VoltaBandBreakout.cs"
out="$(mktemp -d)"; trap 'rm -rf "$out"' EXIT
"${PYTHON:-python3}" "$here/export_python.py" "$out"
sed -n '/^\/\/ >>> PURE/,/^\/\/ <<< PURE/p' "$cs" > "$out/pure.cs"
mcs -langversion:5 -target:library -out:"$out/pure.dll" "$out/pure.cs"
echo "decision class compiles on its own (no NinjaTrader)"
mcs -langversion:5 -warn:4 -r:System.ComponentModel.DataAnnotations.dll -out:"$out/harness.exe" "$cs" "$here/NinjaTraderStubs.cs" "$here/Harness.cs"
mono "$out/harness.exe" "$out"
