"""Verify notro tool outputs commands matching M5Stack CM4Stack DTS."""
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / 'tools/notro/mipi-dbi-cmd'
UPSTREAM_BLOB = '9f15a5003ca425b1d1564a01b6ea38909b658935'

# Baseline: M5Stack modules/m5stack-cm4/m5stack-cm4-overlay.dts
# All 0x10000NN commands and 0x20000NN delays are preserved in order.
VENDOR_INIT = [
    (0x3A, [0x05]),
    (0xB2, [0x05, 0x05, 0x00, 0x33, 0x33]),
    (0xB7, [0x75]),
    (0xBB, [0x22]),
    (0xC0, [0x2C]),
    (0xC2, [0x01, 0xFF]),
    (0xC3, [0x13]),
    (0xC4, [0x20]),
    (0xC6, [0x0F]),
    (0xD0, [0xA4, 0xA1]),
]
VENDOR_GAMMA = [
    (0xE0, [0xD0, 0x05, 0x0A, 0x09, 0x08, 0x05, 0x2E, 0x44, 0x45, 0x0F, 0x17, 0x16, 0x2B, 0x33]),
    (0xE1, [0xD0, 0x05, 0x0A, 0x09, 0x08, 0x05, 0x2E, 0x43, 0x45, 0x0F, 0x16, 0x16, 0x2B, 0x33]),
]


def run_tool(orientation):
    with tempfile.TemporaryDirectory() as d:
        output = Path(d) / 'panel.bin'
        layout = 'portrait' if orientation in (0, 180) else 'landscape'
        source = ROOT / f'firmware/{layout}-{orientation}.txt'
        subprocess.run([sys.executable, str(TOOL), str(output), str(source)], check=True, capture_output=True)
        data = output.read_bytes()
        report = subprocess.run([sys.executable, str(TOOL), str(output)], check=True,
                                capture_output=True, text=True).stdout
        return data, report


def decode(data):
    assert data[:16] == b'MIPI DBI' + bytes(7) + b'\x01'
    i = 16
    result = []
    while i < len(data):
        cmd, count = data[i:i+2]
        params = list(data[i+2:i+2+count])
        assert len(params) == count
        result.append((cmd, params))
        i += 2+count
    return result


class FirmwareTests(unittest.TestCase):
    def test_vendored_tool_is_bit_identical_upstream(self):
        b = TOOL.read_bytes()
        actual = hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()
        self.assertEqual(actual, UPSTREAM_BLOB)

    def test_vendor_initialization_and_gamma(self):
        for orientation, madctl in ((0, 0x00), (90, 0xA0), (180, 0xC0), (270, 0x60)):
            with self.subTest(orientation=orientation):
                data, report = run_tool(orientation)
                self.assertEqual(decode(data), VENDOR_INIT + VENDOR_GAMMA + [
                    (0x36, [madctl]), (0x21, []), (0x11, []),
                    (0x00, [50]), (0x29, []), (0x00, [200]),
                ])
                self.assertIn('command 0x3a 0x05', report)
                self.assertIn('delay 50', report)
                self.assertIn('delay 200', report)

    def test_orientation_diff_is_only_madctl(self):
        a = decode(run_tool(90)[0]); b = decode(run_tool(270)[0])
        self.assertEqual(len(a), len(b))
        self.assertEqual([x for x in a if x[0] != 0x36], [x for x in b if x[0] != 0x36])
        self.assertEqual([x for x in a if x[0] == 0x36], [(0x36, [0xA0])])
        self.assertEqual([x for x in b if x[0] == 0x36], [(0x36, [0x60])])

    def test_bad_input_fails_upstream_converter(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / 'bad.txt'; output = Path(d) / 'bad.bin'
            source.write_text('command 0x100\n')
            result = subprocess.run([sys.executable, str(TOOL), str(output), str(source)],
                                    capture_output=True)
            self.assertNotEqual(result.returncode, 0)


if __name__ == '__main__':
    unittest.main()
