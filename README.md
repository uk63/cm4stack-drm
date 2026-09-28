# CM4Stack generic DRM (Raspberry Pi OS Trixie, 64-bit)

**Status:** static implementation candidate. The LCD/touch/backlight are **not yet verified on a physical CM4Stack**. Preserve SSH access while testing. This project uses Linux's stock `panel-mipi-dbi-spi`, `goodix`, and `pwm-backlight`; it builds **no kernel modules**.

## Canonical sources

- **Hardware truth:** [M5Stack CM4Stack DTS](https://github.com/m5stack/m5stack-linux-dtoverlays/blob/main/modules/m5stack-cm4/m5stack-cm4-overlay.dts), Git blob `5f96ab3d5d3c1ab4195f66453774503b8012b920`.
- **Firmware generator:** [notro/panel-mipi-dbi / mipi-dbi-cmd](https://github.com/notro/panel-mipi-dbi/blob/main/mipi-dbi-cmd), Git blob `9f15a5003ca425b1d1564a01b6ea38909b658935`, CC0-1.0. An exact upstream copy is bundled under `tools/notro/` for offline builds and its blob SHA is checked before building. The old `tools/build_firmware.py` was **removed**. Pre-generated reference outputs made by notro are in `firmware/generated/`, but installation rebuilds the firmware from the text source.
- **Kernel driver:** Raspberry Pi's stock `panel-mipi-dbi` + `mipi-dbi-spi` model. The Cardputer Zero-specific drivers, DTS and initialization `.bin` are **not** installed. See `vendor/UPSTREAM.md`.

## Source-derived hardware mapping

| Component | M5Stack CM4Stack DTS | New implementation |
|---|---|---|
| LCD | ST7789V2, SPI0 CS0, native 240x320, max 80 MHz | Generic DRM SPI panel, start 40 MHz |
| D/C and RESET | GPIO23 / GPIO25 active low | Same wiring; generic DRM reset uses active-high GPIO semantics (see DTS) |
| LCD TE | GPIO9 | Deliberately omitted: generic driver does not provide this TE synchronization |
| Touch | GT911, I2C0 at 0x5d, GPIO22 IRQ, GPIO24 RESET | Stock Goodix driver, same wiring |
| Backlight | PWM0 on GPIO12 ALT0, period 2,500,000 ns | Stock pwm-backlight, inverted PWM and ascending brightness table, default index 6; no dedicated supply |
| LCD init | Vendor `init` property (commands/delays) + separate `gamma` | Same commands, converted to `mipi-dbi-cmd` text, gamma becomes E0/E1 commands; MADCTL selects orientation |

**Geometry:** Source native dimensions are 240x320. The default firmware's MADCTL `0xA0` provides a *logical* 320x240 landscape mode. `width-mm = 41`, `height-mm = 31` are *estimates* based on the nominal 2.0-inch 4:3 screen, not measured M5Stack active-area dimensions. Adjust if actual dimensions are known. No Cardputer Zero RAM offsets are used. The board-specific first `compatible` chooses the firmware filename, and the standard second string selects the generic driver; this local board ID is not an upstream-registered panel binding, so passing `dtc` is **not** a claim of `dtbs_check` schema conformance.

## Build (Raspberry Pi OS Lite 64-bit, SSH preconfigured)

```sh
sudo apt update
sudo apt install -y python3 device-tree-compiler libdrm-tests evtest i2c-tools
./build.sh 90                  # accepts 0, 90, 180, 270; default 90
python3 -m unittest discover -s tests -v
sudo ./install.sh --dry-run
sudo ./install.sh --orientation 90
sudo reboot
```

`build.sh` verifies the notro source hash, uses **that exact tool** for `.bin` creation and readback, and builds the board DTBO using `dtc`. Nothing requires a network fetch at build time. `install.sh` backs up files it changes, refuses conflicting legacy overlays, and safely replaces its own managed config block on repeated runs. `--root /path/to/test-root` is for staging/tests. `--dry-run` performs build and preflight but does not install boot files.

Installed paths:

```text
/boot/firmware/overlays/cm4stack-drm.dtbo
/lib/firmware/m5stack,cm4stack-st7789.bin
/boot/firmware/config.txt    (one managed block, no wholesale overwrite)
```

Boot config added by the installer (if the bus overlay isn't already present):

```ini
# BEGIN cm4stack-drm managed
[all]
dtoverlay=i2c0,pins_44_45
dtoverlay=cm4stack-drm,speed=40000000,hactive=320,vactive=240,width_mm=41,height_mm=31
# END cm4stack-drm managed
```

**Do not** also activate `dtoverlay=m5stack-cm4`, `dtoverlay=mipi-dbi-spi` or the Cardputer Zero overlay. Check any pre-existing GPIO12/PWM, SPI0/CS0 or I2C0 use manually. The RTC, fan, PCIe and internal amplifier are deliberately outside this display overlay. Do not overwrite OS default VC4 KMS settings.

## Portrait and landscape

The installer selects the firmware and updates the DRM mode and estimated physical
dimensions together. Omitting `--orientation` keeps the existing default of 90°.

| Orientation | Firmware source | MADCTL | DRM mode | Width × height (mm) |
|---|---|---|---|---|
| 0 | `firmware/portrait-0.txt` | `0x00` | 240×320 | 31×41 |
| 90 (default) | `firmware/landscape-90.txt` | `0xA0` | 320×240 | 41×31 |
| 180 | `firmware/portrait-180.txt` | `0xC0` | 240×320 | 31×41 |
| 270 | `firmware/landscape-270.txt` | `0x60` | 320×240 | 41×31 |

For portrait, including when switching an existing installation:

```sh
sudo ./install.sh --orientation 0 --dry-run
sudo ./install.sh --orientation 0
sudo reboot
```

Use `180` for the opposite portrait direction, or `90` / `270` for landscape.
The portrait managed overlay line is:

```ini
dtoverlay=cm4stack-drm,speed=40000000,hactive=240,vactive=320,width_mm=31,height_mm=41
```

`build.sh` always produces the same parameterized DTBO, whose defaults remain
320×240 and 41×31 mm. When installing manually, set all four geometry parameters
as above **and** install the matching firmware under the fixed filename
`/lib/firmware/m5stack,cm4stack-st7789.bin`. The driver reads the mode from
`panel-timing` and chooses the firmware using the first `compatible` string
([Linux driver source](https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/tiny/panel-mipi-dbi.c)).
Changing only the firmware or only the geometry does not switch orientation correctly.
Use configuration changes followed by a reboot; this installer does not implement
runtime rotation. UI applications must also support the selected DRM mode.

Touch transformations are not changed by the installer. On a GT911 reporting
`ABS_X=0..239` and `ABS_Y=0..319`, 0° portrait has matching axis dimensions, but
axis direction and alignment still need a four-corner touch test. For other
orientations, verify and configure rotation in the application or input stack.
Avoid applying the same transformation twice.

## Verify on hardware

```sh
uname -r
sudo dmesg | grep -Ei 'panel-mipi-dbi|mipi-dbi|goodix|gt911|pwm-backlight|firmware|spi0'
ls -l /dev/dri /sys/class/backlight
modetest -M panel-mipi-dbi -c
modetest -M panel-mipi-dbi -p
# Find actual connector ID (do not assume card0/card1):
sudo modetest -M panel-mipi-dbi -s CONNECTOR_ID:320x240
# For orientation 0 or 180, use CONNECTOR_ID:240x320 instead.
sudo evtest
# Check the touch axes and backlight values on the actual board.
```

The panel does not necessarily light on successful DRM probe alone; the DRM connector has to be activated by a KMS client. All four display orientations and red/blue order require a real screen test. Touchscreen coordinate transformations are intentionally not guessed. Check `/sys/class/backlight` carefully: the overlay uses an ascending brightness table with inverted PWM; verify physical brightness and reliable OFF behavior at brightness 0.

The only firmware command that differs between orientations is MADCTL; the DCS/power/gamma/delay sequence remains the M5Stack CM4Stack baseline. Initial `speed=40000000`; increase toward the vendor 80 MHz only after stability testing.

## Recovery and rollback

Use SSH to inspect logs first. Backups are next to changed files, named `.before-cm4stack-drm-<timestamp>-<pid>`. Restore the config backup or remove the managed block from `/boot/firmware/config.txt`; reboot. Restore previous binaries if reverting to a different driver. Do not blindly replace the entire current `config.txt` if other settings changed after installation.

`modetest` is an initial diagnostic tool, not a persistent splash service. No splash daemon, TE patch, driver reset sysfs extension, or custom PWM module is installed in this phase.
