#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
orientation="${1:-90}"
case "$orientation" in 90|270) ;; *) echo 'Usage: ./build.sh [90|270]' >&2; exit 2;; esac
for name in python3 dtc; do
    command -v "$name" >/dev/null || { echo "Missing $name (install python3 device-tree-compiler)" >&2; exit 1; }
done
python3 tools/verify_notro.py
mkdir -p build
python3 tools/notro/mipi-dbi-cmd \
    build/m5stack,cm4stack-st7789.bin "firmware/landscape-${orientation}.txt"
# Read back using the actual upstream tool, not an independent serializer.
python3 tools/notro/mipi-dbi-cmd build/m5stack,cm4stack-st7789.bin >/dev/null
dtc -@ -I dts -O dtb -o build/cm4stack-drm.dtbo cm4stack-drm-overlay.dts
printf 'Built: %s (landscape %s), %s\n' \
    build/m5stack,cm4stack-st7789.bin "$orientation" build/cm4stack-drm.dtbo
