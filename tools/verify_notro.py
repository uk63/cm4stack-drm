#!/usr/bin/env python3
"""Check that the bundled converter is the exact upstream notro Git blob."""
from hashlib import sha1
from pathlib import Path

PATH = Path(__file__).resolve().parent / 'notro' / 'mipi-dbi-cmd'
EXPECTED = '9f15a5003ca425b1d1564a01b6ea38909b658935'
contents = PATH.read_bytes()
actual = sha1(b'blob ' + str(len(contents)).encode('ascii') + b'\0' + contents).hexdigest()
if actual != EXPECTED:
    raise SystemExit(f'Official mipi-dbi-cmd checksum mismatch: {actual} != {EXPECTED}')
print(f'Verified upstream notro/mipi-dbi-cmd blob {actual}')
