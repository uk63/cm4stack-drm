import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from update_config import update  # noqa: E402


class BoardTests(unittest.TestCase):
    def test_vendor_gpio_bus_and_backlight_mapping(self):
        s = (ROOT / 'cm4stack-drm-overlay.dts').read_text()
        # Values from M5Stack CM4Stack source, not Cardputer Zero source.
        for expected in (
            'compatible = "m5stack,cm4stack-st7789", "panel-mipi-dbi-spi";',
            'brcm,pins = <22 24>;', 'brcm,pins = <23 25>;',
            'brcm,pins = <12>;', 'brcm,function = <4>;',
            'dc-gpios = <&gpio 23 0>;', 'reset-gpios = <&gpio 25 1>;',
            'compatible = "goodix,gt911";', 'reg = <0x5d>;',
            'interrupts = <22 2>;', 'irq-gpios = <&gpio 22 0>;',
            'reset-gpios = <&gpio 24 0>;',
            'pwms = <&pwm 0 2500000>;', 'power-supply = <&vdd_3v3_reg>;',
            'brightness-levels = <255 224 192 160 128 96 64 48',
            '40 32 24 16 12 8 6 0>;', 'default-brightness-level = <6>;',
            'hactive = <320>;', 'vactive = <240>;',
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, s)
        self.assertNotIn('sitronix,st7789v_m5stack', s)
        self.assertNotIn('cardputerzero', s.lower())
        self.assertNotIn('te-gpios', s)

    def test_config_install_is_repeatable(self):
        initial = '[all]\narm_64bit=1\n'
        once = update(initial)
        twice = update(once)
        self.assertEqual(once, twice)
        self.assertEqual(once.count('dtoverlay=cm4stack-drm'), 1)
        self.assertEqual(once.count('dtoverlay=i2c0,pins_44_45'), 1)
        self.assertEqual(once.count('arm_64bit=1'), 1)

    def test_config_correct_i2c0_not_duplicated(self):
        actual = update('[all]\ndtoverlay=i2c0,pins_44_45\n')
        self.assertEqual(actual.count('dtoverlay=i2c0,pins_44_45'), 1)

    def test_conflicting_overlays_refused(self):
        for line in ('dtoverlay=m5stack-cm4', 'dtoverlay=mipi-dbi-spi,spi0-0',
                     'dtoverlay=i2c0,pins_0_1', 'dtoverlay=cm4stack-drm'):
            with self.subTest(line=line), self.assertRaises(ValueError):
                update('[all]\n' + line + '\n')

    def test_broken_managed_section_refused(self):
        with self.assertRaises(ValueError):
            update('[all]\n# BEGIN cm4stack-drm managed\n')


if __name__ == '__main__':
    unittest.main()
