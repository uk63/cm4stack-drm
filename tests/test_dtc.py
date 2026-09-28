import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('dtc'), 'device-tree-compiler not installed')
class DtcTests(unittest.TestCase):
    def test_compile_and_decompile(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / 'cm4stack-drm.dtbo'
            subprocess.run(['dtc', '-@', '-I', 'dts', '-O', 'dtb', '-o', str(target),
                            str(ROOT / 'cm4stack-drm-overlay.dts')], check=True, capture_output=True)
            self.assertGreater(target.stat().st_size, 100)
            decoded = subprocess.run(['dtc', '-I', 'dtb', '-O', 'dts', str(target)],
                                     check=True, text=True, capture_output=True).stdout
            self.assertIn('panel-mipi-dbi-spi', decoded)
            self.assertIn('goodix,gt911', decoded)
            # dtc must resolve the timing label and all four parameter fixups.
            self.assertIn('cm4stack_timing = "/fragment@1/__overlay__/panel@0/panel-timing";', decoded)
            for property_name in ('hactive', 'vactive', 'width-mm', 'height-mm'):
                self.assertIn(f'{property_name}:0\0'.encode(), target.read_bytes())


if __name__ == '__main__':
    unittest.main()
