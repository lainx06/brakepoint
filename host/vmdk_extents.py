#!/usr/bin/env python3
"""List the data files a VMDK descriptor refers to (fix a, T-01 M1), or fail.

The image tool writes output/disk-qemu.vmdk as a small text descriptor whose extent line names the real disk data
file, e.g.  RW 300937 FLAT "disk-qemu" 0  (access, size in 512-byte sectors, type, file name, offset in sectors).
Hashing only the descriptor would leave the disk contents unchecked, so the manifest and host/qemu-run.sh hash every
file listed here too.

Usage: vmdk_extents.py DESCRIPTOR
Prints one path per extent: the descriptor's directory joined with the extent's file name, as given on the command
line (run from build/image/ with output/disk-qemu.vmdk, it prints output/disk-qemu).
Exit 0 only if: the descriptor is a text descriptor with at least one extent; every extent is FLAT; every file name
is a plain name in the descriptor's own directory (no "/", no ".."); every file exists and holds at least
(offset + sectors) * 512 bytes. Anything else exits 1 with the reason on stderr.
"""

import os
import re
import sys

EXTENT_RE = re.compile(r'^(RW|RDONLY|NOACCESS)\s+(\d+)\s+(\w+)\s+"([^"]*)"(?:\s+(\d+))?\s*$')
MAX_DESCRIPTOR_BYTES = 64 * 1024


def extents(descriptor):
    """Return [(path, sectors, offset)], or raise ValueError with the reason."""
    size = os.path.getsize(descriptor)
    if size == 0 or size > MAX_DESCRIPTOR_BYTES:
        raise ValueError("%s: %d bytes is not a VMDK text descriptor" % (descriptor, size))
    with open(descriptor, "rb") as f:
        raw = f.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("%s: not a UTF-8 text descriptor" % descriptor)
    if "# Disk DescriptorFile" not in text:
        raise ValueError("%s: no '# Disk DescriptorFile' header" % descriptor)
    base = os.path.dirname(descriptor)
    found = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" in line:
            continue
        m = EXTENT_RE.match(line)
        if not m:
            raise ValueError("%s: unrecognised line: %r" % (descriptor, line))
        access, sectors, kind, name, offset = m.group(1), int(m.group(2)), m.group(3), m.group(4), int(m.group(5) or 0)
        if kind != "FLAT":
            raise ValueError("%s: extent type %s is not supported (only FLAT)" % (descriptor, kind))
        if not name or "/" in name or "\\" in name or name in (".", ".."):
            raise ValueError("%s: extent file name %r must be a plain name in the same folder" % (descriptor, name))
        path = os.path.join(base, name) if base else name
        if not os.path.isfile(path):
            raise ValueError("%s: extent file %s is missing" % (descriptor, path))
        need = (offset + sectors) * 512
        have = os.path.getsize(path)
        if sectors == 0 or have < need:
            raise ValueError("%s: extent file %s has %d bytes, descriptor needs %d" % (descriptor, path, have, need))
        found.append((path, sectors, offset))
    if not found:
        raise ValueError("%s: no extent lines" % descriptor)
    return found


def main(argv):
    if len(argv) != 2:
        print("usage: vmdk_extents.py DESCRIPTOR", file=sys.stderr)
        return 1
    try:
        for path, _, _ in extents(argv[1]):
            print(path)
    except (OSError, ValueError) as e:
        print("vmdk_extents: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
