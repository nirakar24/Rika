#!/bin/sh
# Deploy Rika to the Pico as precompiled .mpy (fast boot: compiling ~100 KB of .py at power-on starves USB,
# and Windows then reports "USB device not recognised").
#   sh tools/deploy.sh [COM11]
# Needs: pip install "mpy-cross>=1.27,<1.28" mpremote. Pause the agent first (it holds the port).
set -e
PORT=${1:-COM11}
cd "$(dirname "$0")/../firmware"
OUT=../tools/out/mpy
rm -rf "$OUT" && mkdir -p "$OUT"
for f in *.py; do
  [ "$f" = main.py ] && continue
  python -m mpy_cross -o "$OUT/${f%.py}.mpy" "$f"
done
python -m mpy_cross -o "$OUT/rika.mpy" main.py      # the app itself...
echo "import rika" > "$OUT/main.py"                 # ...started by a one-line main.py
# MicroPython imports x.py before x.mpy: remove stale sources from the board
python -m mpremote connect "$PORT" exec "
import os
for f in os.listdir():
    if f.endswith('.py') and f not in ('boot.py',):
        os.remove(f)
"
python -m mpremote connect "$PORT" cp "$OUT"/*.mpy :
python -m mpremote connect "$PORT" cp *.bin *.txt :
python -m mpremote connect "$PORT" cp "$OUT/main.py" :
echo "deployed to $PORT; reset the board to start Rika"
