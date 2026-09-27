"""Installer staging test. Uses a fake dtc: this is NOT a DTS compile test."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class InstallStagingTests(unittest.TestCase):
    def test_dry_run_install_repeat_and_change_orientation(self):
        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp) / 'stage'
            boot = stage / 'boot/firmware'
            (boot / 'overlays').mkdir(parents=True)
            (stage / 'lib/firmware').mkdir(parents=True)
            config = boot / 'config.txt'
            config.write_text('[all]\narm_64bit=1\n')
            shims = Path(temp) / 'bin'; shims.mkdir()
            fake = shims / 'dtc'
            fake.write_text('#!/bin/sh\n# Test-only stub; NOT a compiled dtbo.\n'
                            'while [ "$#" -gt 0 ]; do\n'
                            '  if [ "$1" = "-o" ]; then shift; printf MOCK > "$1"; exit 0; fi\n'
                            '  shift\ndone\nexit 1\n')
            fake.chmod(0o755)
            env = dict(os.environ, PATH=f'{shims}:{os.environ["PATH"]}')
            def call(*args):
                return subprocess.run(['bash', str(ROOT / 'install.sh'), '--root', str(stage), *args],
                                      cwd=ROOT, env=env, capture_output=True, text=True, check=True)

            before = config.read_bytes()
            call('--dry-run')
            self.assertEqual(config.read_bytes(), before)
            call('--orientation', '90')
            cfg = config.read_text()
            self.assertIn('dtoverlay=cm4stack-drm,speed=40000000', cfg)
            self.assertEqual(cfg.count('# BEGIN cm4stack-drm managed'), 1)
            fw = stage / 'lib/firmware/m5stack,cm4stack-st7789.bin'
            a = fw.read_bytes()
            call('--orientation', '90')
            self.assertEqual(config.read_text(), cfg)
            call('--orientation', '270')
            self.assertNotEqual(fw.read_bytes(), a)
            self.assertEqual(config.read_text(), cfg)
            self.assertTrue((boot / 'overlays/cm4stack-drm.dtbo').exists())
            self.assertTrue(list((stage / 'lib/firmware').glob('*.before-cm4stack-drm-*')))


if __name__ == '__main__':
    unittest.main()
