#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

orientation=90
root=/
dry_run=0
while (($#)); do
    case "$1" in
        --orientation) [[ $# -ge 2 ]] || { echo 'Missing orientation' >&2; exit 2; }; orientation="$2"; shift 2;;
        --root) [[ $# -ge 2 ]] || { echo 'Missing root' >&2; exit 2; }; root="${2%/}"; shift 2;;
        --dry-run) dry_run=1; shift;;
        *) echo "Usage: sudo ./install.sh [--orientation 0|90|180|270] [--dry-run] [--root /staging/root]" >&2; exit 2;;
    esac
done
case "$orientation" in 0|90|180|270) ;; *) echo 'Orientation must be 0, 90, 180 or 270' >&2; exit 2;; esac
[[ -n "$root" && -d "$root" ]] || { echo 'Invalid root directory' >&2; exit 2; }
if [[ "$root" == / && "$dry_run" == 0 && $EUID -ne 0 ]]; then
    echo 'Run with sudo when installing onto the current OS' >&2
    exit 1
fi

CONFIG="${root%/}/boot/firmware/config.txt"
OVERLAYS="${root%/}/boot/firmware/overlays"
FW="${root%/}/lib/firmware/m5stack,cm4stack-st7789.bin"
[[ -f "$CONFIG" && -d "$OVERLAYS" ]] || {
    echo "No Raspberry Pi boot configuration at $CONFIG (or overlays directory missing)" >&2
    exit 1
}

# Validate configuration and build both artifacts BEFORE changing boot files.
# Also permits safe re-running the installer to change the firmware orientation.
mkdir -p build
python3 tools/update_config.py "$CONFIG" --orientation "$orientation" > build/config.txt.new
./build.sh "$orientation"
if [[ "$dry_run" == 1 ]]; then
    echo "Dry run OK: would install orientation $orientation onto $root"
    echo 'Managed config block:'
    sed -n '/^# BEGIN cm4stack-drm managed$/,/^# END cm4stack-drm managed$/p' build/config.txt.new
    exit 0
fi

stamp="$(date +%Y%m%d-%H%M%S)-$$"
backup_if_changed() {
    local src="$1" dest="$2"
    if [[ -f "$dest" ]] && cmp -s "$src" "$dest"; then return; fi
    if [[ -e "$dest" ]]; then cp -a "$dest" "$dest.before-cm4stack-drm-$stamp"; fi
    install -m 0644 "$src" "$dest"
}
mkdir -p "$(dirname "$FW")"
backup_if_changed build/cm4stack-drm.dtbo "$OVERLAYS/cm4stack-drm.dtbo"
backup_if_changed build/m5stack,cm4stack-st7789.bin "$FW"

if ! cmp -s build/config.txt.new "$CONFIG"; then
    cp -a "$CONFIG" "$CONFIG.before-cm4stack-drm-$stamp"
    # Keep the new file on the same filesystem before atomically replacing config.
    tmp=$(mktemp "${CONFIG}.new.XXXXXX")
    trap 'rm -f "$tmp"' EXIT
    cat build/config.txt.new > "$tmp"
    chmod 0644 "$tmp"
    mv "$tmp" "$CONFIG"
    trap - EXIT
fi
printf 'Installed CM4Stack DRM, orientation %s. Backups use suffix %s\n' "$orientation" "$stamp"
echo 'Reboot; see README for modetest, touch/backlight validation and rollback.'
