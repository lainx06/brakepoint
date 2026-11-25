#!/usr/bin/env python3
"""T-01f plan, section 0: facts the plan rests on, printed one per line. Reads only; writes nothing. The home folder
is printed as ~ (str.replace, as data). Run from the repository root with an environment built for it:

  env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C python3 -I -B docs/evidence/T-01f/facts.py > build/t01f/facts.txt

  S1-S11  the real SDP (~/qnx800, read as the SDP's own layout): each file the build checks, whether a path component
          below the SDP folder is a link, and whether its real path is the SDP folder's real path + its descriptor path
  E1      the planned E1 rule (p_vaddr + p_memsz must not exceed 2**64) next to host/build_tools.py's elf_problem(), on
          every file under build/ that elf_problem() accepts and on both real traceprinters
  H1      the SHA-256 of each file this card plans to change, at the start commit (HEAD when this ran)
"""

import glob
import hashlib
import os
import subprocess
import sys

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "host"))
import build_tools  # noqa: E402

HOME = os.path.expanduser("~")
SDP = os.path.join(HOME, "qnx800")
RELS = ["host/linux/x86_64/usr/bin/qcc", "host/linux/x86_64/usr/bin/mkifs", "host/linux/x86_64/usr/bin/make",
        "host/linux/x86_64/usr/bin/traceprinter", "host/linux/x86_64/usr/bin/mkqnx6fsimg",
        "host/linux/x86_64/usr/bin/diskimage", "host/linux/x86_64/usr/bin/mkfatfsimg",
        "host/linux/x86_64/usr/bin/secpolcompile", "host/common/bin/mkqnximage",
        "target/qnx/x86_64/usr/bin/traceprinter", "target/qnx/x86_64/usr/sbin/tracelogger"]
CHANGED = ["Makefile", "host/build_tools.py", "host/qemu-run.sh", "host/a5-check.sh", "tools/loop/review.sh",
           "tools/loop/common.sh", "verify.sh", "docs/build-chain.md", "tests/host/test_t01d_makefile.py",
           "tests/host/test_t01d_build_inputs.py", "tests/host/test_t01e_build_chain.py",
           "tests/host/test_t01e_paste_sdp.py", "locks/card"]


def show(s):
    return s.replace(HOME, "~")


def planned_e1(data):
    """the planned rule: each PT_LOAD's p_memsz <= 2**64 - p_vaddr (written so nothing wraps)"""
    import struct
    e_phoff = struct.unpack_from("<Q", data, 32)[0]
    e_phnum = struct.unpack_from("<H", data, 56)[0]
    for i in range(e_phnum):
        p_type, _f, _o, p_vaddr = struct.unpack_from("<IIQQ", data, e_phoff + 56 * i)
        p_memsz = struct.unpack_from("<Q", data, e_phoff + 56 * i + 40)[0]
        if p_type == 1 and p_memsz > 2 ** 64 - p_vaddr:
            return "PT_LOAD %d passes 2**64" % i
    return None


def main():
    print("S0 sdp=%s is_link=%s home_is_link=%s" % (show(SDP), os.path.islink(SDP), os.path.islink(HOME)))
    real_sdp = os.path.realpath(SDP)
    for n, rel in enumerate(RELS, 1):
        p, links = SDP, []
        for part in rel.split("/"):
            p = os.path.join(p, part)
            if os.path.islink(p):
                links.append(show(p))
        full = os.path.join(SDP, rel)
        exact = os.path.realpath(full) == os.path.join(real_sdp, rel)
        print("S%d %s exists=%s links_below_the_sdp_folder=%s real_path_is_sdp_real_path_plus_rel=%s"
              % (n, rel, os.path.exists(full), ",".join(links) or "none", exact))
    files = sorted(set(glob.glob(os.path.join(ROOT, "build", "**", "*"), recursive=True)))
    checked = accepted = both = 0
    refused_by_new = []
    for f in files:
        if not os.path.isfile(f) or os.path.islink(f):
            continue
        with open(f, "rb") as fh:
            head = fh.read(4)
        if head != b"\x7fELF":
            continue
        with open(f, "rb") as fh:
            data = fh.read()
        checked += 1
        if build_tools.elf_problem(data) is None:
            accepted += 1
            if planned_e1(data) is None:
                both += 1
            else:
                refused_by_new.append(os.path.relpath(f, ROOT))
    print("E1 ELF files under build/: %d; accepted by elf_problem(): %d; also accepted by the planned rule: %d; "
          "refused by it: %s" % (checked, accepted, both, ",".join(refused_by_new) or "none"))
    for rel in ("host/linux/x86_64/usr/bin/traceprinter", "target/qnx/x86_64/usr/bin/traceprinter"):
        with open(os.path.join(SDP, rel), "rb") as fh:
            data = fh.read()
        print("E1 %s elf_problem=%s planned_rule=%s" % (rel, build_tools.elf_problem(data) or "ok",
                                                         planned_e1(data) or "ok"))
    head = subprocess.run(["/usr/bin/git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True,
                          env={"PATH": "/usr/bin:/bin"}, timeout=60).stdout.strip()
    print("H0 HEAD=%s" % head)
    for rel in CHANGED:
        blob = subprocess.run(["/usr/bin/git", "-C", ROOT, "show", "HEAD:" + rel], capture_output=True,
                              env={"PATH": "/usr/bin:/bin"}, timeout=60).stdout
        print("H1 %s sha256=%s bytes=%d" % (rel, hashlib.sha256(blob).hexdigest(), len(blob)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
