#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
orientation="${1:-90}"
case "$orientation" in
    0|180) layout=portrait;;
    90|270) layout=landscape;;
    *) echo 'Usage: ./build.sh [0|90|180|270]' >&2; exit 2;;
esac
for name in python3 dtc; do
    command -v "$name" >/dev/null || { echo "Missing $name (install python3 device-tree-compiler)" >&2; exit 1; }
done
python3 tools/verify_notro.py
mkdir -p build
python3 tools/notro/mipi-dbi-cmd \
    build/m5stack,cm4stack-st7789.bin "firmware/${layout}-${orientation}.txt"
# Read back using the actual upstream tool, not an independent serializer.
python3 tools/notro/mipi-dbi-cmd build/m5stack,cm4stack-st7789.bin >/dev/null
dtc -@ -I dts -O dtb -o build/cm4stack-drm.dtbo cm4stack-drm-overlay.dts
printf 'Built: %s (%s %s), %s\n' \
    build/m5stack,cm4stack-st7789.bin "$layout" "$orientation" build/cm4stack-drm.dtbo
echo 'The DTBO defaults to landscape; use install.sh with the same orientation to set boot geometry.'
