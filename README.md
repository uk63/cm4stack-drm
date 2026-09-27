# CM4Stack generic DRM display integration (Trixie 64-bit)

**Status: implementation candidate; static firmware tests only, not tested on the physical board.**
Uses upstream `panel-mipi-dbi-spi`, `goodix`, and `pwm-backlight`, no custom kernel modules. Board-specific DTBO supplies hardware information only.

## Wiring extracted from M5Stack original DTS

- SPI0 CS0: ST7789 240x320 native; DC GPIO23; active-low RESET GPIO25; optional TE GPIO9 omitted because `panel-mipi-dbi` does not use it.
- I2C0 GPIO44/45: GT911 0x5d; IRQ GPIO22 (falling); RESET GPIO24.
- PWM0: GPIO12 ALT0; period 2,500,000 ns; M5Stack vendor lookup table preserved, including inverted index order.
- Landscape mode is 320x240 with `MADCTL=0xA0`, reproducing vendor FBTFT rotate=90. Try `0x60` alternative if orientation is opposite.

## Prerequisites

On a fresh Raspberry Pi OS Lite 64-bit Trixie CM4Stack, configure wired network + SSH **before** working on the display. Do not replace the OS's full config.txt, change vc4-kms-v3d, or install M5Stack's legacy FBTFT module. Capture a backup and ensure alternative SSH access.

```sh
sudo apt update
sudo apt install -y device-tree-compiler python3 libdrm-tests evtest i2c-tools
sudo ./install.sh
sudo reboot
```

Installer refuses configuration containing active `dtoverlay=m5stack-cm4` or `dtoverlay=mipi-dbi-spi`, and does not remove those lines for you. It appends an `[all]` managed block, backs up the original config, DTBO and firmware if they exist, and leaves the existing OS KMS settings intact. It does **not** configure RTC, fan, audio, or PCIe. Review pre-existing GPIO12/PWM or I2C0 overlays to avoid conflicts.

## After reboot

```sh
uname -r
sudo dmesg | grep -Ei 'panel-mipi-dbi|mipi-dbi|goodix|gt911|pwm-backlight|firmware|spi0'
modetest -M panel-mipi-dbi -c
modetest -M panel-mipi-dbi -p
# Read connector ID from -c, then display a test pattern:
sudo modetest -M panel-mipi-dbi -s CONNECTOR_ID:320x240
# Touch raw events (select Goodix device):
sudo evtest
ls /sys/class/backlight
```

Note: boot console on an HDMI/VC4 DRM card and the SPI DRM display are separate; an inactive SPI DRM connector will not light merely from successful probe. Use `modetest` or a KMS application. Headless PiPedal UI should open the correct DRM card/connector by name rather than assuming `/dev/dri/card0`.

### Orientation

If the test pattern is upside down, rebuild only the firmware with the 270-degree variant:

```sh
python3 tools/build_firmware.py firmware/landscape-270.txt build/m5stack,cm4stack-st7789.bin
sudo install -m 0644 build/m5stack,cm4stack-st7789.bin /lib/firmware/m5stack,cm4stack-st7789.bin
sudo reboot
```

If touch coordinates do not match landscape orientation, verify raw X/Y in evtest, then add `touchscreen-swapped-x-y;`, `touchscreen-inverted-x;` or `touchscreen-inverted-y;` to the `touchscreen@5d` node as appropriate. Do not guess these properties from display orientation alone.

### Brightness

The vendor's descending PWM brightness lookup is preserved intentionally to avoid changing duty-cycle behavior before board testing; sysfs brightness index 0 maps to the greatest duty, and 15 to zero duty. Check *physical* polarity/brightness before replacing the table with ascending values (or inverted PWM polarity). PWM0 on GPIO12 may conflict with analog headphone PWM; USB UAC is separate.

### SPI rate

Start at 40 MHz. To benchmark 80 MHz after a stable display, change `speed=40000000` to `speed=80000000` in the installer-managed config block; reboot. The generic driver sends pixel data at selected SPI speed, initialization commands at a lower speed. Do not infer that 60 FPS will be achievable.

### Rollback

Revert the backup `config.txt.before-cm4stack-drm-TIMESTAMP` (preserving any subsequent intentional config changes), or remove only the managed lines and reboot. Leaving the unused DTBO and firmware installed does not enable the display.

## References

- M5Stack original overlay: https://github.com/m5stack/m5stack-linux-dtoverlays/blob/main/modules/m5stack-cm4/m5stack-cm4-overlay.dts
- Raspberry Pi generic overlay: https://github.com/raspberrypi/linux/blob/rpi-6.18.y/arch/arm/boot/dts/overlays/mipi-dbi-spi-overlay.dts
- Generic DRM source: https://github.com/raspberrypi/linux/blob/rpi-6.18.y/drivers/gpu/drm/tiny/panel-mipi-dbi.c
- Firmware tool/guide: https://github.com/notro/panel-mipi-dbi
