#!/usr/bin/env bash
# One command: compile VoltaOpeningCandle.cs, compare it with payout/strategies.py, test every guard. Needs python3 and mono-mcs (see run.sh).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; cs="$here/../VoltaOpeningCandle.cs"; out="$(mktemp -d)"; trap 'rm -rf "$out"' EXIT
"${PYTHON:-python3}" "$here/export_opening_candle.py" "$out"
sed -n '/^\/\/ >>> PURE/,/^\/\/ <<< PURE/p' "$cs" > "$out/pure.cs"; mcs -langversion:5 -target:library -out:"$out/pure.dll" "$out/pure.cs"
mcs -langversion:5 -nowarn:0649,0414,0169 -r:System.ComponentModel.DataAnnotations.dll -out:"$out/h.exe" "$cs" "$here/OpeningCandleStubs.cs" "$here/OpeningCandleHarness.cs"
mono "$out/h.exe" "$out"
