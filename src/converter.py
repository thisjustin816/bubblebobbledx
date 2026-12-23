#!/usr/bin/env python3
"""Make docs/bubble-bobble-dx.bps, which the converter page turns the three original ROMs into Bubble Bobble DX with.

    python3 converter.py CLASSIC PART1 PART2

The inputs are the original ROMs, without any patch."""
import argparse
import hashlib
import tempfile
from pathlib import Path

import build
from bps import make_bps
from ips import apply_ips
from tools import HERE, PATCHES

IPS = ("classicbubblebobble/ClassicBubbleBobble-physics-savedpassword.ips", "bubblebobble/BubbleBobble-tilefix-savedpassword.ips",
       "bubblebobble2/BubbleBobble2-tearfix-savedpassword.ips")
OUTPUT = HERE.parent / "docs" / "bubble-bobble-dx.bps"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("roms", nargs=3, type=Path, metavar="ROM")
    originals = [path.read_bytes() for path in parser.parse_args().roms]
    with tempfile.TemporaryDirectory() as folder:
        patched = []
        for rom, ips, name in zip(originals, IPS, "123"):
            patched.append(Path(folder, name))
            patched[-1].write_bytes(apply_ips(rom, (PATCHES / ips).read_bytes()))
        rom, _ = build.combine(*build.load(patched), Path(folder))
    patch = make_bps(b"".join(originals), rom)
    OUTPUT.write_bytes(patch)
    print(f"{OUTPUT}: {len(patch)} bytes; makes md5 {hashlib.md5(rom).hexdigest()}")


if __name__ == "__main__":
    main()
