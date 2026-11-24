#!/usr/bin/env python3
"""T-01c A2's conditions (card A2, plan 4, R268 Q8), read from the owner's build records.

Usage: python3 -I -B a2_check.py --lock LOCK --stamp STAMP --bin DIR --make-target-rc N
                                  --manifest MANIFEST --make-image-rc N

Prints one line per condition, `a2_<name>=PASS (<found>)` or `a2_<name>=FAIL (<found>)`, then `a2=PASS` only when
every condition holds, else `a2=FAIL (<names>)`. Exit 0 for a2=PASS, 1 for a2=FAIL, 2 for a usage error. A missing
file is a FAIL of each condition that reads it, never a PASS.

A2 (the card): make target exits 0; the stamp shows the pinned git and the QNX tool paths and versions,
src_blob_mismatches=0, and the executable check passing for every program. A2b (R268 Q8): make image PROFILE=sim exits
0 and its manifest names mkqnximage's and mkifs's paths and packages. The conditions:
  make_target  the make target exit status is 0
  git_pin      exactly one git_path, git_sha256 and git_version line, equal to the lock's one `git` line
  qnx_host     exactly one qnx_host line, not empty
  qcc          exactly one qcc_path=<QNX_HOST>/usr/bin/qcc, one 64-hex qcc_sha256, one non-empty qcc_package
  make_id      exactly one make_path, make_sha256 (64 hex), make_version (not empty) and make_source, and the pair
               (make_path, make_source) is (`/usr/bin/make`, `system`) or (`<QNX_HOST>/usr/bin/make`,
               `sdp <package> <version>`), nothing else (R270: build_tools.py make-id prints the SDP's make with the
               <QNX_HOST> placeholder, as for qcc_path)
  src_blobs    exactly one src_blob_mismatches line, and it is 0
  elf_check    exactly one elf_check_failures=0 and one elf_check_programs=<n>, n the number of files in DIR (at least
               one), and an `elf_check <name> ok` line for every file in DIR
  make_image   the make image exit status is 0
  image_tools  exactly one mkqnximage_path=<QNX_HOST>/../../common/bin/mkqnximage and mkifs_path=<QNX_HOST>/usr/bin/mkifs,
               one 64-hex *_sha256 and one non-empty *_package for each, and profile=sim
  image_stamp  every line of the stamp is a line of the manifest (the image was made from this build)
"""

import argparse
import os
import re
import sys

HEX64 = re.compile(r"^[0-9a-f]{64}$")


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def kv(text):
    out = {}
    for line in (text or "").split("\n"):
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            out.setdefault(k, []).append(v)
    return out


def one(d, key):
    v = d.get(key, [])
    return v[0] if len(v) == 1 else None


def main(argv):
    ap = argparse.ArgumentParser(description="T-01c A2's conditions", allow_abbrev=False)
    for name in ("--lock", "--stamp", "--bin", "--make-target-rc", "--manifest", "--make-image-rc"):
        ap.add_argument(name, required=True)
    a = ap.parse_args(argv)
    lock, stamp, manifest = read(a.lock), read(a.stamp), read(a.manifest)
    s, m = kv(stamp), kv(manifest)
    lines = []

    def cond(name, ok, found):
        lines.append((name, bool(ok), found))

    cond("make_target", a.make_target_rc == "0", "exit %s" % a.make_target_rc)
    pins = [l for l in (lock or "").split("\n") if l.startswith("git ")]
    want = re.match(r"^git path=(\S+) sha256=([0-9a-f]{64}) version=(.+)$", pins[0]) if len(pins) == 1 else None
    got = (one(s, "git_path"), one(s, "git_sha256"), one(s, "git_version"))
    cond("git_pin", stamp is not None and want is not None and got == want.groups(),
         "stamp %s; lock %s" % (got, want.groups() if want else "%d git lines" % len(pins)))
    cond("qnx_host", bool(one(s, "qnx_host")), "qnx_host=%s" % one(s, "qnx_host"))
    q = (one(s, "qcc_path"), one(s, "qcc_sha256"), one(s, "qcc_package"))
    cond("qcc", q[0] == "<QNX_HOST>/usr/bin/qcc" and q[1] is not None and HEX64.match(q[1]) and bool(q[2]),
         "qcc_path=%s qcc_sha256=%s qcc_package=%s" % q)
    mk = (one(s, "make_path"), one(s, "make_sha256"), one(s, "make_version"), one(s, "make_source"))
    pair = (mk[0] == "/usr/bin/make" and mk[3] == "system") or (
        mk[0] == "<QNX_HOST>/usr/bin/make" and mk[3] is not None and re.match(r"^sdp \S+ \S+$", mk[3]))
    cond("make_id", pair and mk[1] is not None and HEX64.match(mk[1]) and bool(mk[2]),
         "make_path=%s make_sha256=%s make_version=%s make_source=%s" % mk)
    cond("src_blobs", one(s, "src_blob_mismatches") == "0", "src_blob_mismatches=%s" % s.get("src_blob_mismatches"))
    try:
        progs = sorted(n for n in os.listdir(a.bin) if os.path.isfile(os.path.join(a.bin, n)))
    except OSError:
        progs = []
    ok_lines = set(l for l in (stamp or "").split("\n") if re.match(r"^elf_check \S+ ok$", l))
    not_ok = [p for p in progs if "elf_check %s ok" % p not in ok_lines]
    cond("elf_check", progs and one(s, "elf_check_failures") == "0"
         and one(s, "elf_check_programs") == str(len(progs)) and not not_ok,
         "elf_check_programs=%s elf_check_failures=%s; %d files in the program folder; without an ok line: %s" % (
             s.get("elf_check_programs"), s.get("elf_check_failures"), len(progs), " ".join(not_ok) or "none"))
    cond("make_image", a.make_image_rc == "0", "exit %s" % a.make_image_rc)
    paths = {"mkqnximage": "<QNX_HOST>/../../common/bin/mkqnximage", "mkifs": "<QNX_HOST>/usr/bin/mkifs"}
    bad = []
    for tool, path in paths.items():
        t = (one(m, tool + "_path"), one(m, tool + "_sha256"), one(m, tool + "_package"))
        if t[0] != path or t[1] is None or not HEX64.match(t[1]) or not t[2]:
            bad.append("%s %s" % (tool, t))
    cond("image_tools", manifest is not None and one(m, "profile") == "sim" and not bad,
         "profile=%s; %s" % (m.get("profile"), "; ".join(bad) or "mkqnximage and mkifs path, sha256, package present"))
    missing = [l for l in (stamp or "").split("\n") if l and l not in set((manifest or "").split("\n"))]
    cond("image_stamp", stamp is not None and manifest is not None and stamp.strip() and not missing,
         "%d stamp lines not in the manifest" % len(missing) if stamp and manifest else "stamp or manifest missing")
    for name, ok, found in lines:
        print("a2_%s=%s (%s)" % (name, "PASS" if ok else "FAIL", found))
    failed = [name for name, ok, _ in lines if not ok]
    print("a2=PASS" if not failed else "a2=FAIL (%s)" % " ".join(failed))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
