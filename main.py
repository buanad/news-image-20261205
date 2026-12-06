#!/usr/bin/env python3
"""main.py — make.fun news-image-20261205 entry program.

Stdlib only. Copies the bundled entry.png byte-for-byte to the output
directory (MAKEFUN_OUTPUT_DIR, else /output) as entry.png, then verifies
the copy: PNG signature, byte size and SHA-256 must match the bundled
file exactly. A second verification then reads the PNG IHDR chunk and
requires 1024x1024 dimensions. Exits non-zero on any mismatch.

The output directory is never removed — only created with makedirs.
"""
import hashlib
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.png")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def png_dimensions(path):
    """Second verification: read the PNG IHDR chunk and return (w, h)."""
    with open(path, "rb") as f:
        data = f.read(33)
    if len(data) < 33 or data[:8] != PNG_SIGNATURE:
        return None
    length, ctype = struct.unpack(">I4s", data[8:16])
    if ctype != b"IHDR" or length != 13:
        return None
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")

    with open(SRC, "rb") as f:
        head = f.read(len(PNG_SIGNATURE))
    if head != PNG_SIGNATURE:
        print("error: bundled entry.png is not a PNG", file=sys.stderr)
        return 1
    expected_size = os.path.getsize(SRC)
    expected_sha = sha256_of(SRC)

    shutil.copyfile(SRC, dst)
    # flush to disk before verifying, so the checks read the real bytes
    with open(dst, "ab") as f:
        f.flush()
        os.fsync(f.fileno())

    with open(dst, "rb") as f:
        out_head = f.read(len(PNG_SIGNATURE))
    if out_head != PNG_SIGNATURE:
        print("error: output entry.png failed PNG signature check",
              file=sys.stderr)
        return 1
    dims = png_dimensions(dst)
    if dims is None:
        print("error: output entry.png has no readable IHDR chunk",
              file=sys.stderr)
        return 1
    if dims != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        print(f"error: dimensions mismatch: {dims} != "
              f"({EXPECTED_WIDTH}, {EXPECTED_HEIGHT})", file=sys.stderr)
        return 1
    out_size = os.path.getsize(dst)
    if out_size != expected_size:
        print(f"error: size mismatch: {out_size} != {expected_size}",
              file=sys.stderr)
        return 1
    out_sha = sha256_of(dst)
    if out_sha != expected_sha:
        print("error: SHA-256 mismatch after copy", file=sys.stderr)
        return 1
    print(f"wrote {dst} ({out_size} bytes, {dims[0]}x{dims[1]}, "
          f"sha256 {out_sha})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
