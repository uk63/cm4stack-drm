"""Installer staging test. Uses a fake dtc: this is NOT a DTS compile test."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_firmware import decode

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
            for orientation, madctl in ((0, 0x00), (180, 0xC0), (90, 0xA0), (270, 0x60)):
                with self.subTest(orientation=orientation):
                    before_config, before_fw = config.read_bytes(), fw.read_bytes()
                    geometry = ('hactive=240,vactive=320,width_mm=31,height_mm=41'
                                if orientation in (0, 180) else
                                'hactive=320,vactive=240,width_mm=41,height_mm=31')
                    result = call('--dry-run', '--orientation', str(orientation))
                    self.assertIn(geometry, result.stdout)
                    self.assertEqual(config.read_bytes(), before_config)
                    self.assertEqual(fw.read_bytes(), before_fw)
                    call('--orientation', str(orientation))
                    self.assertIn(geometry, config.read_text())
                    self.assertEqual(config.read_text().count('dtoverlay=cm4stack-drm'), 1)
                    self.assertEqual([x for x in decode(fw.read_bytes()) if x[0] == 0x36],
                                     [(0x36, [madctl])])
                    installed_config, installed_fw = config.read_bytes(), fw.read_bytes()
                    backups = set(stage.rglob('*.before-cm4stack-drm-*'))
                    call('--orientation', str(orientation))
                    self.assertEqual(config.read_bytes(), installed_config)
                    self.assertEqual(fw.read_bytes(), installed_fw)
                    self.assertEqual(set(stage.rglob('*.before-cm4stack-drm-*')), backups)

            before_config, before_fw = config.read_bytes(), fw.read_bytes()
            with self.assertRaises(subprocess.CalledProcessError) as error:
                call('--orientation', '45')
            self.assertEqual(error.exception.returncode, 2)
            self.assertEqual(config.read_bytes(), before_config)
            self.assertEqual(fw.read_bytes(), before_fw)
            self.assertTrue((boot / 'overlays/cm4stack-drm.dtbo').exists())
            self.assertTrue(list((stage / 'lib/firmware').glob('*.before-cm4stack-drm-*')))


if __name__ == '__main__':
    unittest.main()
