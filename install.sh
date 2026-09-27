#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ $EUID -ne 0 ]]; then
  echo "Run using sudo ./install.sh" >&2
  exit 1
fi
for command_name in dtc python3 install grep; do
  command -v "$command_name" >/dev/null || {
    echo "Missing: $command_name (install device-tree-compiler and python3)" >&2
    exit 1
  }
done
CONFIG=/boot/firmware/config.txt
OVERLAYS=/boot/firmware/overlays
FW=/lib/firmware/m5stack,cm4stack-st7789.bin
[[ -f "$CONFIG" ]] || { echo "Missing $CONFIG; Raspberry Pi OS expected" >&2; exit 1; }
[[ -d "$OVERLAYS" ]] || { echo "Missing $OVERLAYS" >&2; exit 1; }
if grep -Eq '^[[:space:]]*dtoverlay=(m5stack-cm4|mipi-dbi-spi)(,|[[:space:]]|$)' "$CONFIG"; then
  echo 'Existing display overlay detected: remove conflicting dtoverlay=m5stack-cm4 / mipi-dbi-spi first.' >&2
  exit 1
fi
if grep -q '^# BEGIN cm4stack-drm managed$' "$CONFIG"; then
  echo 'cm4stack-drm is already configured; refusing to append twice.' >&2
  exit 1
fi
mkdir -p build
python3 tools/build_firmware.py firmware/landscape-90.txt build/m5stack,cm4stack-st7789.bin
dtc -@ -I dts -O dtb -o build/cm4stack-drm.dtbo cm4stack-drm-overlay.dts
stamp=$(date +%Y%m%d-%H%M%S)
cp -a "$CONFIG" "$CONFIG.before-cm4stack-drm-$stamp"
for dest in "$OVERLAYS/cm4stack-drm.dtbo" "$FW"; do
  if [[ -e "$dest" ]]; then cp -a "$dest" "$dest.before-cm4stack-drm-$stamp"; fi
done
install -m 0644 build/cm4stack-drm.dtbo "$OVERLAYS/cm4stack-drm.dtbo"
install -m 0644 build/m5stack,cm4stack-st7789.bin "$FW"
cat >> "$CONFIG" <<'CONFIG_BLOCK'

# BEGIN cm4stack-drm managed
[all]
# GT911 is on I2C0 GPIO44/45; display is SPI0 CS0.
dtoverlay=i2c0,pins_44_45
dtoverlay=cm4stack-drm,speed=40000000
# END cm4stack-drm managed
CONFIG_BLOCK
printf 'Installed. config backup: %s.before-cm4stack-drm-%s\n' "$CONFIG" "$stamp"
echo 'Reboot, then inspect: dmesg | grep -Ei "mipi-dbi|goodix|firmware|backlight|spi0"'
echo 'If the display is dark, first check modetest -M panel-mipi-dbi -c (see README).'
