#!/usr/bin/env python3
"""throwaway, not product code (T-11b step 6; plan.md section 10 step 6, "The readout"). It is T-11's
docs/evidence/T-11/copy_runs.py's rules with T-11b's one block: it copies what the readout reads into
docs/evidence/T-11b/runs/, each copy checked for home or temporary paths and the login name.

Copies, from the owner's block (run at 9e61a3c, run folder ~/t11b-scratch/runs/t11b-20261207T205333Z):
- runs/t11b-20261207T205333Z/: run.txt, qemu-line.txt, ref-qemu.txt and qemu-word-diff.txt as they are, and
  serial-excerpt.txt: a first line naming serial.log's sha256, size and line count, then every line of serial.log,
  numbered from 1 ("<n>\\t<line>"; split at \\n, one trailing \\r removed), except the od lines inside each
  "=== CRASHLAB DUMP BEGIN <name> <n>" .. "=== CRASHLAB DUMP END <name>" section whose name does not start with
  out/controller. (the programs' and the scenarios' bytes: readcheck.py checks them against the build record and the
  committed files): of those it keeps the BEGIN and END lines and writes one "[<n> lines left out]" line between them.
  The two probes' output dumps (out/controller.p-5.txt and out/controller.flood.txt) are kept whole. No ktrace/ folder
  and no serial.log are made (tests walk every card's runs/ for those names; T-11's lesson);
- runs/build/: the build record build-t11b.txt and clone-ref-deploy-manifest.txt (~/t11b-scratch/step5/records/), and
  the owner's step-5 records build/t11b/qnx-target.txt and build-t11b-console.txt (A6's first clause);
- runs/run-block/: run-block.sh's log of the block and its guard verdict file (build/run-block/).
Every input is first checked against its SHA-256 and size: serial.log's as run.txt and run-block.sh's log print them,
the build record's as its console line and run.txt print it, the manifest's as the build record's
clone_ref_manifest line prints it; the others as read when this script was written (they have no other record). Every
copy is checked for the home folder's path, the home and temporary root folders (spelled in parts here: a committed
file that spells them trips A5's tracked-file check), TMPDIR's value and the login name as a whole word (read at run
time, never written here); a copy holding one is refused. With --check nothing is written: each copy is made again in
memory and compared with the file on disk. stdlib only; no network; writes only under docs/evidence/T-11b/runs/.
Usage (repository root):
  python3 -I -B docs/evidence/T-11b/copy_runs.py > docs/evidence/T-11b/readout/copy.txt
  python3 -I -B docs/evidence/T-11b/copy_runs.py --check > docs/evidence/T-11b/readout/copy-check.txt
  (--check --dir DIR compares with the copies under DIR instead: the tries' planted copies only.)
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
OUT = os.path.join(REPO, "docs", "evidence", "T-11b", "runs")
RUN = "t11b-20261207T205333Z"
RUNDIR = os.path.join(HOME, "t11b-scratch", "runs", RUN)
RECS = os.path.join(HOME, "t11b-scratch", "step5", "records")
BLK = "24d2dcb3b5467547b7210dd6336b31439c66a2889223195b191a59f88b87cd75-20261207T205333Z"
# (source, copy under runs/, sha256, bytes, kind): kind "file" is copied as it is, "excerpt" as described above
INPUTS = [
    (os.path.join(RUNDIR, "run.txt"), RUN + "/run.txt",
     "70af00b9a70081ba6bc5f8ee6020bfd89c6a39fe37341e4bc74ad87840822e7f", 1860, "file"),
    (os.path.join(RUNDIR, "qemu-line.txt"), RUN + "/qemu-line.txt",
     "dd2715d8a5f4224cb7ac1f1b118063ba2aec1902409e5936b6c6357d8dbe4512", 618, "file"),
    (os.path.join(RUNDIR, "ref-qemu.txt"), RUN + "/ref-qemu.txt",
     "ff9156df9670ab14b18f4f15e7431d9def7f91d40e1c44b872603d2d2a633877", 628, "file"),
    (os.path.join(RUNDIR, "qemu-word-diff.txt"), RUN + "/qemu-word-diff.txt",
     "69f565b3a13af16ffabe1e504594b097337a35d1cf3c0901f7207f1ec1b1bf4c", 1160, "file"),
    (os.path.join(RUNDIR, "serial.log"), RUN + "/serial-excerpt.txt",
     "c42fcabfce0822ef4f8fc9b0b98b0bf28e25876c4801d609051eec40168a3c65", 9346962, "excerpt"),
    (os.path.join(RECS, "build-t11b.txt"), "build/build-t11b.txt",
     "f61e8a2b9569100e3dcc1d8e8fcb127694ae11f90b6797cb07d6b708cfee1f17", 15310, "file"),
    (os.path.join(RECS, "clone-ref-deploy-manifest.txt"), "build/clone-ref-deploy-manifest.txt",
     "d40522369b131cd106ec01e1380f8f0431b02ac75ffd94c108484e827dc40a8f", 23692, "file"),
    (os.path.join(REPO, "build", "t11b", "qnx-target.txt"), "build/qnx-target.txt",
     "197d0e6c3e8948b389572f7de78a23b2aafff37281f84fcdb53cff42dc90bc78", 6422, "file"),
    (os.path.join(REPO, "build", "t11b", "build-t11b-console.txt"), "build/build-t11b-console.txt",
     "dd7910d440636a138f5c395dc2a6fe0e7eacfefff8e7c596cf7654c260680fec", 569, "file"),
    (os.path.join(REPO, "build", "run-block", BLK + ".log"), "run-block/" + BLK + ".log",
     "b4205d6c7225a63b23c73e7a074435fedf27622377993948b4e11347c1b24df2", 2580, "file"),
    (os.path.join(REPO, "build", "run-block", BLK + "-guard.txt"), "run-block/" + BLK + "-guard.txt",
     "7a41f51ba6bf0d69a4c4ecc32aa45dc7646dac5b952440de51cc1f3910df7e0f", 292, "file"),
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
        print("usage: copy_runs.py [--check [--dir DIR]]")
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
