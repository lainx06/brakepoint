#!/usr/bin/env python3
"""throwaway, not product code (T-12b, NEXT 125 item 2; R401 item 2; R402 items 2 and 3). It is T-11b's
docs/evidence/T-11b/copy_runs.py (its functions from DUMP_BEGIN to the end taken unchanged but the usage line) with
block C's inputs: it copies what block C's readout (docs/evidence/T-12b/readout_c.py) reads into
docs/evidence/T-12b/runs/, each copy checked for home or temporary paths and the login name.

Copies, from the owner's block C (built and run at 7b5a5e5, the R402 commit; run folder
~/t12b-scratch/runs/t12bc-20261211T230743Z):
- runs/t12bc-20261211T230743Z/: run.txt, qemu-line.txt, ref-qemu.txt and qemu-word-diff.txt as they are, and
  serial-excerpt.txt: a first line naming serial.log's sha256, size and line count, then every line of serial.log,
  numbered from 1 ("<n>\\t<line>"; split at \\n, one trailing \\r removed), except the od lines inside each
  "=== CRASHLAB DUMP BEGIN <name> <n>" .. "=== CRASHLAB DUMP END <name>" section (the programs' and the scenarios'
  bytes; block C has no out/controller.* dump): of those it keeps the BEGIN and END lines and writes one
  "[<n> lines left out]" line between them. No ktrace/ folder, no serial.log and no deploy-manifest.txt are made, and
  the run folder's name starts with neither lab- nor matrix- (tests walk every card's runs/ for those names: T-11's
  lesson; listed for this card in docs/evidence/T-12b/stop-14c.md);
- runs/build-c/: the build record build-t12b-c.txt and clone-ref-deploy-manifest.txt (~/t12b-scratch/block-c/records/),
  and the owner's build console build/t12b/build-t12b-c-console.txt;
- runs/run-block/: run-block.sh's log of the block and its guard verdict file (build/run-block/).
Every input is first checked against its SHA-256 and size: serial.log's as run.txt and run-block.sh's log print them,
the build record's as its console line and run.txt print it, the manifest's as the build record's clone_ref_manifest
line prints it; the others as read when this script was written (they have no other record). Every copy is checked
for the home folder's path, the home and temporary root folders (spelled in parts here: a committed file that spells
them trips A5's tracked-file check), TMPDIR's value and the login name as a whole word (read at run time, never
written here); a copy holding one is refused. With --check nothing is written: each copy is made again in memory and
compared with the file on disk. stdlib only; no network; writes only under docs/evidence/T-12b/runs/.
Usage (repository root):
  python3 -I -B docs/evidence/T-12b/copy_runs_c.py > docs/evidence/T-12b/readout/copy-c.txt
  python3 -I -B docs/evidence/T-12b/copy_runs_c.py --check > docs/evidence/T-12b/readout/copy-c-check.txt
  (--check --dir DIR compares with the copies under DIR instead.)
Last line: copy_runs=OK (<n> files) or copy_check=PASS (<n> files); any failure prints a REFUSED or FAIL line and
exits 1.
"""

import hashlib
import os
import pwd
import re
import sys

HOME = os.path.expanduser("~")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
OUT = os.path.join(REPO, "docs", "evidence", "T-12b", "runs")
RUN = "t12bc-20261211T230743Z"
RUNDIR = os.path.join(HOME, "t12b-scratch", "runs", RUN)
RECS = os.path.join(HOME, "t12b-scratch", "block-c", "records")
BLK = "903501c554b9361065adcbe0dfd35a629447d3dc390e97f64414b81b0e9ba1b4-20261211T230743Z"
# (source, copy under runs/, sha256, bytes, kind): kind "file" is copied as it is, "excerpt" as described above
INPUTS = [
    (os.path.join(RUNDIR, "run.txt"), RUN + "/run.txt",
     "48f4bd9fe5c3a888aef40aaa8838f60459cbab2a82ac3879a398877bb09dc785", 1880, "file"),
    (os.path.join(RUNDIR, "qemu-line.txt"), RUN + "/qemu-line.txt",
     "8a6deb00a5760d75b4eba79f2954f21745206d86ff5c07c54a36cd98b6d1e763", 623, "file"),
    (os.path.join(RUNDIR, "ref-qemu.txt"), RUN + "/ref-qemu.txt",
     "ff9156df9670ab14b18f4f15e7431d9def7f91d40e1c44b872603d2d2a633877", 628, "file"),
    (os.path.join(RUNDIR, "qemu-word-diff.txt"), RUN + "/qemu-word-diff.txt",
     "602b840caf49fdb1a4d3487923ccd913b7a7e4eed58bfc3b1d4f7e50497d498e", 1165, "file"),
    (os.path.join(RUNDIR, "serial.log"), RUN + "/serial-excerpt.txt",
     "bd3ef52f98d3795fa08c7addced1ddf549e07fd0cf4df9a0df0477986d73222c", 7335171, "excerpt"),
    (os.path.join(RECS, "build-t12b-c.txt"), "build-c/build-t12b-c.txt",
     "399e3164e1d5f4e5b81ba0a2505cfd16f9cfe1066137ee953a62333895a8cbc5", 20108, "file"),
    (os.path.join(RECS, "clone-ref-deploy-manifest.txt"), "build-c/clone-ref-deploy-manifest.txt",
     "7806442c90d1ed86b97e35cb64a355663c27c4f5d8106fba867519631b98bbd4", 24431, "file"),
    (os.path.join(REPO, "build", "t12b", "build-t12b-c-console.txt"), "build-c/build-t12b-c-console.txt",
     "2b6ca2411e791af280fa12693963798f32772072fb10e29cdaeec50d38cdf4b2", 664, "file"),
    (os.path.join(REPO, "build", "run-block", BLK + ".log"), "run-block/" + BLK + ".log",
     "01a1ccc894980b252c0fc75463b1af828d75bef4131c343163ebf4b33e3e5d1b", 2616, "file"),
    (os.path.join(REPO, "build", "run-block", BLK + "-guard.txt"), "run-block/" + BLK + "-guard.txt",
     "74189c7aa3e68deec5d1812f7073fc9517defc43e72601de699999cf797ae279", 292, "file"),
]
DUMP_BEGIN = re.compile(r"^=== CRASHLAB DUMP BEGIN (\S+) (\d+)$")


def tilde(p):
    """A path as printed: relative to the repository root inside it, else with the home folder as ~."""
    if p.startswith(REPO + os.sep):
        return p[len(REPO) + 1:]
    return "~" + p[len(HOME):] if HOME.startswith("/") and p.startswith(HOME) else p


def excerpt(data, sha, size):
    lines = data.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    out = ["serial-excerpt of serial.log sha256=%s bytes=%d lines=%d: every line numbered from 1, the od lines of each"
           " DUMP section not named out/controller.* left out" % (sha, size, len(lines))]
    skip, n_left, skipped_total = None, 0, 0
    for i, raw in enumerate(lines, 1):
        l = raw[:-1] if raw.endswith(b"\r") else raw
        s = l.decode("latin-1")
        if skip is not None:
            if s == "=== CRASHLAB DUMP END " + skip:
                out.append("[%d lines left out]" % n_left)
                out.append("%d\t%s" % (i, s))
                skip, n_left = None, 0
            else:
                n_left += 1
                skipped_total += 1
            continue
        out.append("%d\t%s" % (i, s))
        m = DUMP_BEGIN.match(s)
        if m and not m.group(1).startswith("out/controller."):
            skip = m.group(1)
    if skip is not None:
        raise ValueError("the DUMP section %s has no END line" % skip)
    return ("\n".join(out) + "\n").encode("latin-1"), skipped_total


def leaks(b):
    """The forbidden texts a copy holds, by kind (never the texts themselves)."""
    t = b.decode("latin-1")
    found = []
    roots = ["/" + "home" + "/", "/" + "tmp" + "/"]
    if HOME.startswith("/") and len(HOME) > 1 and HOME in t:
        found.append("home folder path")
    for r in roots:
        if r in t:
            found.append("root folder %s" % ("home" if "home" in r else "tmp"))
    td = os.environ.get("TMPDIR", "")
    if td.startswith("/") and len(td) > 1 and td in t:
        found.append("TMPDIR's value")
    login = pwd.getpwuid(os.getuid()).pw_name
    if login and re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(login), t):
        found.append("login name")
    return found


def make_all():
    """Each copy's (relative path, bytes, note), after every input is checked; raises SystemExit on a refusal."""
    made = []
    for src, rel, sha, size, kind in INPUTS:
        if not os.path.isfile(src):
            print("REFUSED: %s is missing" % tilde(src))
            sys.exit(1)
        data = open(src, "rb").read()
        h = hashlib.sha256(data).hexdigest()
        if h != sha or len(data) != size:
            print("REFUSED: %s is sha256 %s, %d bytes; pinned %s, %d" % (tilde(src), h, len(data), sha, size))
            sys.exit(1)
        if kind == "excerpt":
            body, left = excerpt(data, sha, size)
            note = "excerpt, %d od lines left out" % left
        else:
            body, note = data, "as it is"
        bad = leaks(body)
        if bad:
            print("REFUSED: the copy %s holds: %s" % (rel, ", ".join(bad)))
            sys.exit(1)
        made.append((rel, body, "from %s (sha256 %s, %d bytes): %s" % (tilde(src), sha, size, note)))
    return made


def main(argv):
    check = argv[:1] == ["--check"] and len(argv) in (1, 3) and argv[1:2] in ([], ["--dir"])
    if argv and not check:
        print("usage: copy_runs_c.py [--check [--dir DIR]]")
        return 2
    made = make_all()
    if check:
        bad, out = 0, (os.path.abspath(argv[2]) if len(argv) == 3 else OUT)
        for rel, body, note in made:
            p = os.path.join(out, rel)
            got = open(p, "rb").read() if os.path.isfile(p) else None
            ok = got == body
            bad += not ok
            print("%s runs/%s sha256 %s: %s" % ("ok" if ok else "FAIL", rel, hashlib.sha256(body).hexdigest(),
                                                "the copy on disk is the one made again" if ok else
                                                "the copy on disk differs or is missing"))
        print("copy_check=%s (%d files)" % ("PASS" if bad == 0 else "FAIL", len(made)))
        return 0 if bad == 0 else 1
    for rel, _, _ in made:
        if os.path.lexists(os.path.join(OUT, rel)):
            print("REFUSED: runs/%s exists already" % rel)
            return 1
    for rel, body, note in made:
        p = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(body)
        print("runs/%s sha256 %s bytes %d %s" % (rel, hashlib.sha256(body).hexdigest(), len(body), note))
    print("copy_runs=OK (%d files)" % len(made))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
