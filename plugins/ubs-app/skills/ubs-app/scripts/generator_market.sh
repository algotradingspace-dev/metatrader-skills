#!/bin/bash
# A library template on any market with ranges the app measures for that market, start to verdict, no hands:
#   generator_market.sh <SYMBOL> <TF> "<template>" <style: scalper|intraday|swing> [work dir]
# 1. payload.py build --auto: the app's volatility probe, then ranges rescaled to this market (no distance below
#    3 x ATR(M1) or 4 x spread)   2. payload.py batch: whole history on REAL TICKS + the unseen period
# 3. pipeline.py: optimise in-sample on OHLC, select, stress, read the unseen years, restore the PC, write the result.
# Env: UBS_FROM (2020.01.01), UBS_CUT (2024.11.30). Safe to run unattended. The PC's MT5 terminal must be free.
set -euo pipefail
SYM=${1:?symbol}; TF=${2:?timeframe}; TPL=${3:?template}; STYLE=${4:-intraday}; W=${5:-$PWD}; D="$(cd "$(dirname "$0")" && pwd)"
FROM=${UBS_FROM:-2020.01.01}; CUT=${UBS_CUT:-2024.11.30}
slug=$(echo "$TPL" | tr 'A-Z ' 'a-z-' | tr -cd 'a-z0-9-'); tag="ubs-$(echo "$SYM" | tr A-Z a-z)-$(echo "$TF" | tr A-Z a-z)-$slug-$STYLE"
cd "$W"
if [ ! -s "$tag.payload.json" ]; then
  HOSTJ="$D/../host.json"
  python3 -I -c "import json,subprocess,sys; h=json.load(open(sys.argv[1])); subprocess.run(h['close'],timeout=300) if h.get('close') else None" "$HOSTJ" || true
  python3 -I "$D/payload.py" build --symbol "$SYM" --tf "$TF" --template "$TPL" --from "$FROM" --to "$CUT" --auto --style "$STYLE" \
     --name "$SYM $TF $TPL $STYLE IS ${FROM:0:4}-${CUT:0:4} OHLC" --out "$tag.payload.json" | tee "$tag.payload.log"
  python3 -I "$D/payload.py" batch --cut "$CUT" --history-from "$FROM" --out "$tag.batch-config.json"
fi
exec python3 -I -u "$D/pipeline.py" "$tag" --payload "$tag.payload.json" --batch-config "$tag.batch-config.json" --dir "$W"
