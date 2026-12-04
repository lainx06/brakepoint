#!/usr/bin/env python3
"""T-17 close (NEXT 94 item 3; card A7): the owner's compile record and build stamp, checked. Throwaway evidence code,
stdlib only; reads the two committed copies and git's objects, writes nothing.

    env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" python3 -I -B docs/evidence/T-17/stamp_check.py [--planted]

Inputs: docs/evidence/T-17/close/qnx-compile.txt (the owner's `make target` output and its exit line) and
docs/evidence/T-17/close/build-stamp.txt (build/target/build-stamp.txt as that build left it), and COMMIT (4e8752a,
step 2b, the commit NEXT 93 item 3 and NEXT 94 name). Checks, each printed with its values:
  C1 the compile record's last line is exit=0;
  C2 both say git_commit=COMMIT, git_modified_tracked_files=0, git_untracked_target_files=0, mutant=none,
     src_blob_mismatches=0, elf_check_failures=0, and src_blob_files equal to the stamp's src_blob lines' count;
  C3 the stamp's src_blob lines (blob, path, "ok") equal `git ls-tree -r COMMIT -- target` (blob and path), the
     same paths, none missing or extra;
  C4 the compile record's lines from mutant=none, without its exit line, equal the stamp's lines without src_blob;
  C5 neither file holds HOME's value, TMPDIR's value, /tmp/, /var/tmp/, /mnt/ or the login name (a whole word; the
     name itself is never printed: lesson T-04g); the absolute paths each holds are listed (R360's Deviation 2
     accepted git_path=/usr/bin/git, the pinned system program's path).
Last line: STAMP=PASS (C1-C5 hold) or STAMP=FAIL; exit 0 PASS, 1 FAIL.
--planted: the same checks on altered copies held in memory (nothing written), each of which must fail with its own
check among the failures: P1 the exit line 2 (C1); P2 git_commit changed in both (C2 both); P3 one src_blob's blob
changed (C3); P4 one ELF check line changed in the compile record (C4); P5 HOME's value, P6 TMPDIR's value, P7 the
login name, each put into one file's line (C5); a value is never printed. Last line: PLANTED=PASS|FAIL."""

import os
import pwd
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
COMMIT = "4e8752a303f5f3f476840da2d42c3e0a7ac650b0"
COMPILE = "docs/evidence/T-17/close/qnx-compile.txt"
STAMP = "docs/evidence/T-17/close/build-stamp.txt"


def lines_of(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        return f.read().split("\n")[:-1]


def keys(lines):
    return dict(l.split("=", 1) for l in lines if re.match(r"^[a-z_0-9]+=", l))


def main(argv):
    if argv not in ([], ["--planted"]):
        print(__doc__, file=sys.stderr)
        return 2
    comp, stamp = lines_of(COMPILE), lines_of(STAMP)
    if argv:
        return planted(comp, stamp)
    print("stamp_check: %s %d lines; %s %d lines; commit %s" % (COMPILE, len(comp), STAMP, len(stamp), COMMIT))
    bad = check(comp, stamp)
    print("STAMP=%s%s" % ("PASS" if not bad else "FAIL", "" if not bad else " (" + ", ".join(bad) + ")"))
    return 0 if not bad else 1


def planted(comp, stamp):
    home = os.environ.get("HOME", "")
    tmp = os.environ.get("TMPDIR", "").rstrip("/")
    login = pwd.getpwuid(os.getuid()).pw_name
    if len(home) < 2 or len(tmp) < 2:
        print("planted: refusing: HOME and TMPDIR must be given")
        return 2
    i_elf = comp.index("elf_check simd ok")
    i_blob = next(i for i, l in enumerate(stamp) if l.startswith("src_blob "))
    i_path = stamp.index("git_path=/usr/bin/git")

    def sub(ls, i, new):
        return ls[:i] + [new] + ls[i + 1:]

    def commit_changed(ls):
        return [("git_commit=" + "0" * 40) if l.startswith("git_commit=") else l for l in ls]

    blob = stamp[i_blob].split(" ")
    plants = [
        ("P1", comp[:-1] + ["exit=2"], stamp, ["C1"]),
        ("P2", commit_changed(comp), commit_changed(stamp), ["C2 compile record", "C2 build stamp"]),
        ("P3", comp, sub(stamp, i_blob, " ".join([blob[0], "0" * 40] + blob[2:])), ["C3"]),
        ("P4", sub(comp, i_elf, "elf_check simd changed"), stamp, ["C4"]),
        ("P5", comp, sub(stamp, i_path, "git_path=" + home + "/bin/git"), ["C5 build stamp"]),
        ("P6", sub(comp, i_elf, "elf_check simd ok " + tmp + "/x"), stamp, ["C5 compile record"]),
        ("P7", sub(comp, i_elf, "elf_check simd ok " + login), stamp, ["C5 compile record"]),
    ]
    good = 0
    for name, c, s, want in plants:
        with open(os.devnull, "w") as quiet:
            old, sys.stdout = sys.stdout, quiet
            try:
                bad = check(c, s)
            finally:
                sys.stdout = old
        ok = all(w in bad for w in want)
        good += ok
        print("planted %s: failures %s; wanted %s -> %s" % (name, ", ".join(bad) or "none", ", ".join(want),
                                                             "as wanted" if ok else "NOT AS WANTED"))
    print("PLANTED=%s %d of %d" % ("PASS" if good == len(plants) else "FAIL", good, len(plants)))
    return 0 if good == len(plants) else 1


def check(comp, stamp):
    bad = []
    c1 = comp[-1:] == ["exit=0"]
    print("C1 the compile record's last line: %r -> %s" % (comp[-1] if comp else "", "ok" if c1 else "FAIL"))
    bad += [] if c1 else ["C1"]
    blobs = [l.split(" ") for l in stamp if l.startswith("src_blob ")]
    want = {"git_commit": COMMIT, "git_modified_tracked_files": "0", "git_untracked_target_files": "0",
            "mutant": "none", "src_blob_mismatches": "0", "elf_check_failures": "0",
            "src_blob_files": str(len(blobs))}
    for name, kv in (("compile record", keys(comp)), ("build stamp", keys(stamp))):
        got = {k: kv.get(k) for k in want}
        ok = got == want
        print("C2 %s: %s -> %s" % (name, " ".join("%s=%s" % (k, got[k]) for k in want), "ok" if ok else "FAIL"))
        bad += [] if ok else ["C2 " + name]
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/"), "LC_ALL": "C"}
    tree = subprocess.run(["git", "-C", REPO, "ls-tree", "-r", COMMIT, "--", "target"], capture_output=True,
                          text=True, check=True, env=env, timeout=60, stdin=subprocess.DEVNULL).stdout
    tree = sorted((l.split()[2], l.split("\t", 1)[1]) for l in tree.splitlines())
    got = sorted((b[1], b[2]) for b in blobs if len(b) == 4 and b[3] == "ok")
    c3 = got == tree and len(got) == len(blobs)
    print("C3 src_blob lines %d (marked ok %d), git ls-tree -r %s -- target %d, equal: %s -> %s" % (
        len(blobs), len(got), COMMIT[:7], len(tree), got == tree, "ok" if c3 else "FAIL"))
    bad += [] if c3 else ["C3"]
    if "mutant=none" in comp:
        part = comp[comp.index("mutant=none"):-1]
    else:
        part = []
    rest = [l for l in stamp if not l.startswith("src_blob ")]
    c4 = part == rest and len(part) > 0
    print("C4 compile record from mutant=none (%d lines) equals the stamp without src_blob (%d lines): %s" % (
        len(part), len(rest), "ok" if c4 else "FAIL"))
    bad += [] if c4 else ["C4"]
    login = pwd.getpwuid(os.getuid()).pw_name
    for name, ls in (("compile record", comp), ("build stamp", stamp)):
        text = "\n".join(ls)
        home = os.environ.get("HOME", "")
        tmp = os.environ.get("TMPDIR", "").rstrip("/")
        counts = {
            "HOME": text.count(home) if len(home) > 1 else 0,
            "TMPDIR": text.count(tmp) if len(tmp) > 1 else 0,
            "/tmp/": text.count("/tmp/"), "/var/tmp/": text.count("/var/tmp/"), "/mnt/": text.count("/mnt/"),
            "login name": len(re.findall(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(login), text)),
        }
        absolute = [l for l in ls if re.search(r"(^|[ =])/[A-Za-z]", l)]
        ok = not any(counts.values())
        print("C5 %s: %s; HOME given %s, TMPDIR given %s; absolute paths %d: %s -> %s" % (
            name, " ".join("%s %d" % kv for kv in counts.items()), "yes" if len(home) > 1 else "no",
            "yes" if len(tmp) > 1 else "no", len(absolute), " | ".join(absolute) or "none", "ok" if ok else "FAIL"))
        bad += [] if ok else ["C5 " + name]
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
