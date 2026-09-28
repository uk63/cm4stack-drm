#!/usr/bin/env python3
"""Produce a safe Raspberry Pi config.txt with one CM4Stack-managed block.

Reads input and writes the result to stdout. Does not touch disk itself.
"""
import argparse
import re
from pathlib import Path

START = '# BEGIN cm4stack-drm managed'
END = '# END cm4stack-drm managed'


def update(source: str, orientation: int = 90) -> str:
    if orientation not in (0, 90, 180, 270):
        raise ValueError('Orientation must be 0, 90, 180 or 270')
    if orientation in (0, 180):
        geometry = 'hactive=240,vactive=320,width_mm=31,height_mm=41'
    else:
        geometry = 'hactive=320,vactive=240,width_mm=41,height_mm=31'
    if source.count(START) != source.count(END) or source.count(START) > 1:
        raise ValueError('Damaged or repeated cm4stack-drm managed block')
    if START in source:
        start = source.index(START)
        end = source.index(END) + len(END)
        if end < start:
            raise ValueError('Misordered managed block')
        # Remove both markers, preserve other lines without rewriting their text.
        source = source[:start].rstrip('\n') + '\n' + source[end:].lstrip('\n')

    overlay = re.compile(r'^\s*dtoverlay\s*=\s*([^\s#]+)', re.I | re.M)
    existing = [m.group(1) for m in overlay.finditer(source)]
    for item in existing:
        name = item.split(',')[0]
        if name in ('m5stack-cm4', 'mipi-dbi-spi', 'cm4stack-drm'):
            raise ValueError(f'Conflicting LCD overlay: dtoverlay={item}')
        if name == 'i2c0' and item != 'i2c0,pins_44_45':
            raise ValueError(f'Conflicting I2C0 pin mapping: dtoverlay={item}')

    # Preserve a pre-existing correct bus pin overlay; don't apply it twice.
    i2c = '' if 'i2c0,pins_44_45' in existing else 'dtoverlay=i2c0,pins_44_45\n'
    block = f'{START}\n[all]\n{i2c}dtoverlay=cm4stack-drm,speed=40000000,{geometry}\n{END}\n'
    return source.rstrip('\n') + '\n\n' + block


def main():
    p = argparse.ArgumentParser()
    p.add_argument('config', type=Path)
    p.add_argument('--orientation', type=int, choices=(0, 90, 180, 270), default=90)
    args = p.parse_args()
    try:
        print(update(args.config.read_text(encoding='utf-8'), args.orientation), end='')
    except ValueError as exc:
        p.exit(1, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
