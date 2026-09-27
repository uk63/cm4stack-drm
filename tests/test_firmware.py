import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from build_firmware import compile_commands  # noqa: E402

class FirmwareTests(unittest.TestCase):
    def test_landscape_variants(self):
        a = compile_commands((ROOT / 'firmware/landscape-90.txt').read_text())
        b = compile_commands((ROOT / 'firmware/landscape-270.txt').read_text())
        self.assertTrue(a.startswith(b'MIPI DBI' + bytes(7) + b'\x01'))
        self.assertIn(bytes([0x36, 1, 0xA0]), a)
        self.assertIn(bytes([0x36, 1, 0x60]), b)
        self.assertIn(bytes([0x00, 1, 50]), a)
        self.assertIn(bytes([0x00, 1, 200]), a)
        for data in (a, b):
            self.assertIn(bytes([0xE0, 14]), data)
            self.assertIn(bytes([0xE1, 14]), data)
            self.assertIn(bytes([0x11, 0]), data)
            self.assertIn(bytes([0x29, 0]), data)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            compile_commands('command 0x100')
        with self.assertRaises(ValueError):
            compile_commands('delay 300')
        with self.assertRaises(ValueError):
            compile_commands('unknown 1')

if __name__ == '__main__':
    unittest.main()
