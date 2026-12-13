#!/usr/bin/env python3
"""Pull only default.xex out of an Xbox 360 game ISO.

Made for phones: no mmap, plain reads, standard library only.
Works in a-Shell (iPhone) or Termux (Android).

Usage:
    python3 get_xex.py "Rumble Roses XX.iso"            -> writes default.xex next to you
    python3 get_xex.py "Rumble Roses XX.iso" out.xex    -> custom output name
"""
import struct
import sys

SECTOR = 2048
MAGIC = b"MICROSOFT*XBOX*MEDIA"
OFFSETS = (0x00000000, 0x0000FB20, 0x00020600, 0x02080000, 0x0FD90000)
TARGET = "default.xex"


def read_at(f, offset, size):
    f.seek(offset)
    return f.read(size)


def find_partition(f):
    for off in OFFSETS:
        if read_at(f, off + 32 * SECTOR, len(MAGIC)) == MAGIC:
            return off
    sys.exit("Not an Xbox 360 game ISO (no XDVDFS header found).")


def find_in_root(table):
    """Walk the root directory's binary tree for default.xex (case-insensitive)."""
    stack, seen = [0], set()
    while stack:
        ordinal = stack.pop()
        if ordinal in seen:
            continue
        seen.add(ordinal)
        pos = ordinal * 4
        if pos + 14 > len(table):
            continue
        left, right, sector, size = struct.unpack_from("<HHII", table, pos)
        name_len = table[pos + 13]
        name = table[pos + 14:pos + 14 + name_len].decode("utf-8", "replace")
        if name.lower() == TARGET:
            return sector, size
        if left:
            stack.append(left)
        if right:
            stack.append(right)
    sys.exit("default.xex was not found in the root of this ISO.")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    iso = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else TARGET
    with open(iso, "rb") as f:
        base = find_partition(f)
        header = read_at(f, base + 32 * SECTOR, 28)
        root_sector, root_size = struct.unpack_from("<II", header, 20)
        table = read_at(f, base + root_sector * SECTOR, root_size)
        sector, size = find_in_root(table)
        f.seek(base + sector * SECTOR)
        with open(out, "wb") as o:
            left = size
            while left:
                chunk = f.read(min(4 * 1024 * 1024, left))
                if not chunk:
                    sys.exit("ISO ended early; the file may be incomplete.")
                o.write(chunk)
                left -= len(chunk)
    print(f"Saved {out} ({size / (1024 * 1024):.1f} MiB)")


if __name__ == "__main__":
    main()
