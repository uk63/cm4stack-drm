#!/usr/bin/env python3
"""Pack mipi-dbi-cmd-style command/delay text into upstream panel-mipi-dbi v1 firmware.

The binary format is documented by drivers/gpu/drm/tiny/panel-mipi-dbi.c.
For reference, the established converter is https://github.com/notro/panel-mipi-dbi.
"""
import argparse
from pathlib import Path

MAGIC = b"MIPI DBI" + b"\x00" * 7 + b"\x01"


def compile_commands(source: str) -> bytes:
    output = bytearray(MAGIC)
    count = 0
    for lineno, raw in enumerate(source.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        words = line.split()
        action, *args = words
        try:
            nums = [int(a, 0) for a in args]
        except ValueError as exc:
            raise ValueError(f"line {lineno}: invalid byte: {line}") from exc
        if any(x < 0 or x > 255 for x in nums):
            raise ValueError(f"line {lineno}: values must fit in a byte")
        if action == "command" and nums:
            output.extend((nums[0], len(nums) - 1, *nums[1:]))
        elif action == "delay" and len(nums) == 1:
            output.extend((0, 1, nums[0]))
        else:
            raise ValueError(f"line {lineno}: invalid command/delay: {line}")
        count += 1
    if not count:
        raise ValueError("no display commands")
    return bytes(output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = compile_commands(args.input.read_text(encoding="utf-8"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    print(f"Wrote {args.output}: {len(data)} bytes")


if __name__ == "__main__":
    main()
