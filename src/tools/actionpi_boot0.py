#!/usr/bin/env python3
"""Build an experimental ActionPi LPDDR3 DFS boot0 from the stock SD blob."""

import argparse
import hashlib
from pathlib import Path
import struct

STOCK = Path(__file__).resolve().parents[1] / "prebuilt" / "boot0_sdcard.bin"
STOCK_SHA256 = "5f9559df131c60ece56026a6461f494cbd796caa0aa230f3766317c3a2fe1394"
# These clocks use integer PLL and PHY divisors. Higher clocks produced
# memory errors on a board using the stock training algorithm.
PEAKS = (744, 792, 840, 864)
DRAM = 0x38
STAMP = 0x5F0A6C39


def build_boot0(stock, mhz):
    if mhz not in PEAKS:
        raise ValueError(f"unsupported peak {mhz} MHz, expected one of {PEAKS}")
    if hashlib.sha256(stock).hexdigest() != STOCK_SHA256:
        raise ValueError("expected the original ActionPi SD boot0")
    image = bytearray(stock)
    # SCP IDs 0..3 select the low to high bytes. Each holds divisor - 1.
    table = sum((div - 1) << (8 * i) for i, div in enumerate((4, 6, 8, 12)))
    struct.pack_into("<I", image, DRAM, mhz)
    struct.pack_into("<I", image, DRAM + 24 * 4, table)
    image[DRAM + 30 * 4] |= 1 << 2
    # A different boot0 checksum invalidates the old training cache. Leave
    # bootpara untouched so the board trains its own DRAM at first boot.
    struct.pack_into("<I", image, 12, STAMP)
    checksum = sum(word for word, in struct.iter_unpack("<I", image)) & 0xffffffff
    struct.pack_into("<I", image, 12, checksum)
    return bytes(image)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mhz", type=int, choices=PEAKS, required=True)
    parser.add_argument("output", type=Path, help="new boot0 file")
    args = parser.parse_args()
    try:
        data = build_boot0(STOCK.read_bytes(), args.mhz)
        with args.output.open("xb") as f:
            f.write(data)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(f"{args.output}  {args.mhz} MHz  sha256={hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
