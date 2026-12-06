#!/usr/bin/env python3
"""throwaway, not product code (T-11, NEXT 101 item 2: "Copy what the readout reads into docs/evidence/T-11/runs/, each
copy checked for home or temporary paths and the login name").

Makes the copies under docs/evidence/T-11/runs/ from the owner's two blocks (run at 00c4f6c) and builds:
- per run folder ~/t11-scratch/runs/<run>/: run.txt, qemu-line.txt, ref-qemu.txt and qemu-word-diff.txt as they are,
  ktrace/extract.txt and ktrace/decode.txt (the 6.A runs; copied as ktrace-extract.txt and ktrace-decode.txt, never
  into a ktrace/ folder: tests/host/test_t04d_r166_decoder.py reads every docs/evidence/*/runs/<run>/ that holds one as
  a committed traced lab run with its deploy-manifest.txt), and serial-excerpt.txt: every line of serial.log, numbered
  from 1 (split at \\n, one trailing \\r removed), except the od lines inside each "=== CRASHLAB DUMP BEGIN <name> <n>"
  .. "=== CRASHLAB DUMP END <name>" section whose name does not start with out/controller. (the programs' and the
  scenarios' bytes: readcheck.py checks them against the build record and the committed files) and inside each
  "=== CRASHLAB KDUMP BEGIN" .. "=== CRASHLAB KDUMP END" section (the kernel trace; the block decoded it twice): of
  those it keeps the BEGIN and END lines and writes one "[<n> lines left out]" line between them. contract_probe's
  output dumps (out/controller.p-*.txt) are kept whole: they are R366 item 7's evidence;
- build/: the build record ~/t11-scratch/step4/records/build-t11.txt, the six deploy manifests beside it, and the
  owner's step-5 records build/t11/qnx-target.txt and qnx-image-lab.txt (A6's first clause);
- run-block/: run-block.sh's logs of the 2D block, of the 6.A block of record (its 21:23Z run) and of the 6.A block's
  first start (19:45Z, ended by the owner's restart of the machine; its run folder is left out: the owner's
  instruction, it is incomplete), with the two guard verdict files.
Every input is first checked against its pinned SHA-256 and size (the values the blocks' own logs and the build record
print). Every copy is checked for the home folder's path, the home and temporary root folders (spelled in parts in the
code: a committed file that spells them trips A5's tracked-file check, CLAUDE.md T-01f), TMPDIR's value and the login
name as a
whole word (the home folder and the login name are read at run time, never written here); a copy holding one is
refused, except qnx-image-lab.txt, whose one mkqnximage "Repositories" line names the SDP under the home folder: that
line is written with the home folder as "~", and the record says so. With --check nothing is written: each copy is
made again in memory and compared with the file on disk. stdlib only; no network; writes only under
docs/evidence/T-11/runs/. Usage (repository root):
  python3 -I -B docs/evidence/T-11/copy_runs.py > docs/evidence/T-11/readout/copy.txt
  python3 -I -B docs/evidence/T-11/copy_runs.py --check > docs/evidence/T-11/readout/copy-check.txt
  (--out DIR, before --check, compares with a planted folder: the tries only.)
Last line: copy_runs=OK (<n> files) or copy_check=PASS (<n> files); any failure prints a REFUSED or FAIL line and exits 1.
"""

import hashlib
import os
import pwd
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
HOME = os.path.expanduser("~")
LOGIN = pwd.getpwuid(os.getuid()).pw_name
HOME_ROOT, TMP_ROOT = "/" + "home" + "/", "/" + "tmp" + "/"   # spelled in parts (R220, CLAUDE.md T-01f)
OUT = os.path.join(REPO, "docs", "evidence", "T-11", "runs")
SCR = os.path.join(HOME, "t11-scratch")
RUNS = {  # run folder: (serial.log sha256, bytes), as the blocks' logs print them
    "t11-2d-20261205T193121Z": ("6b51267c0e61561f1f0f2fb4c3851824d2e017c60f124a7a466215eeb90f2fac", 34097857),
    "m-reference-20261205T212324Z": ("345c931f640d3e920a8dcc3d0131c19edc2c54aa0ae7b15fe6fb59fa9b35c0f4", 21607501),
    "m-logblock-20261205T212713Z": ("d1cb8a703a85b8fa615d6ce1d9fcdcaccf509058949ef33301d2d73ce1c70d1e", 22132495),
    "m-contract-only-1-20261205T213101Z": ("74496f989c66117248103c7ee377959acc234ed658d6cae100e77711b3f62c21", 21334202),
    "m-ai-patch-1-20261205T213444Z": ("4e004b7339ac03890327c2467c2cb40c00431e8c6add475feef33b11235261b8", 20243263),
    "m-ai-patch-2-20261205T213817Z": ("56d6021d0cb3bf7288387b24f9365c58e1671bbbecce13e49616bed6f732a2b3", 20669449),
}
BUILD_SHA = "0d1b1ca718e5a4717fa76b197c4a2f8074c25978e530bd479b71520e441f98a3"
OWNER = {"qnx-target.txt": "654b8e8bb5625c302a02426c3447f18d69f1a80a9249f080ed7d459801c76aa3",
         "qnx-image-lab.txt": "9c658f2fbe24237222521349cec47c8f764bc9fcff4bbbfb1f49c3255ae90f88"}
B2D = "028b9279886c33fabc8a77d86c7004652ec4da3178784c463370dcf181b4459f"
B6A = "8d6016662a443cf795caeb6e7df208e871b839d12afa377ba4e06bac35e66e3d"
LOGS = [B2D + "-20261205T193121Z.log", B2D + "-20261205T193121Z-guard.txt", B6A + "-20261205T212324Z.log",
        B6A + "-20261205T212324Z-guard.txt", B6A + "-20261205T194547Z.log"]
MANIFESTS = ("ref", "m-reference", "m-logblock", "m-contract-only-1", "m-ai-patch-1", "m-ai-patch-2")
DUMP_B = re.compile(r"=== CRASHLAB (K?DUMP) BEGIN (\S+) [0-9]+$")
DUMP_E = re.compile(r"=== CRASHLAB (K?DUMP) END (\S+)$")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def tilde(p):
    if p.startswith(REPO + os.sep):
        return os.path.relpath(p, REPO)
    return "~" + p[len(HOME):] if p == HOME or p.startswith(HOME + os.sep) else p


def refuse(msg):
    print("copy_runs: REFUSED: " + msg)
    sys.exit(1)


def read(path, want_sha=None, want_bytes=None):
    try:
        with open(path, "rb") as f:
            b = f.read()
    except OSError as e:
        refuse("%s: %s" % (tilde(path), e.strerror))
    if (want_sha and sha(b) != want_sha) or (want_bytes is not None and len(b) != want_bytes):
        refuse("%s: sha256=%s bytes=%d, not the pinned %s %s" % (tilde(path), sha(b), len(b), want_sha, want_bytes))
    return b


def excerpt(run, raw):
    text = raw.decode("latin-1")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    lines = [l[:-1] if l.endswith("\r") else l for l in lines]
    out = ["# copy_runs.py: serial.log of run %s, sha256=%s bytes=%d, %d lines when split at \\n; every line, "
           "numbered, but the od lines inside each DUMP section not named out/controller.* and inside each KDUMP "
           "section; \\r removed" % (run, sha(raw), len(raw), len(lines))]
    skip, left, name = False, 0, None
    for n, l in enumerate(lines, 1):
        mb, me = DUMP_B.match(l), DUMP_E.match(l)
        if mb and name is None:
            name = mb.group(2)
            skip = mb.group(1) == "KDUMP" or not name.startswith("out/controller.")
            left = 0
            out.append("%d: %s" % (n, l))
            continue
        if me and name is not None and me.group(2) == name:
            if skip:
                out.append("[%d lines left out]" % left)
            out.append("%d: %s" % (n, l))
            skip, name = False, None
            continue
        if skip:
            left += 1
        else:
            out.append("%d: %s" % (n, l))
    if name is not None:
        refuse("%s: the section %s never ends" % (run, name))
    return ("\n".join(out) + "\n").encode("latin-1")


def scan(rel, b):
    """the forbidden texts a copy holds: (what, line number) pairs."""
    hits = []
    tmpv = os.environ.get("TMPDIR", "")
    word = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(LOGIN) + r"(?![A-Za-z0-9_])")
    for n, l in enumerate(b.decode("latin-1").split("\n"), 1):
        for what, hit in (("the home folder", HOME in l), ("the home root", HOME_ROOT in l),
                          ("the temporary root", TMP_ROOT in l),
                          ("TMPDIR's value", bool(tmpv) and tmpv in l), ("the login name", bool(word.search(l)))):
            if hit:
                hits.append((what, n))
    return hits


def plan():
    """[(destination relative to runs/, source path, bytes to write, note)]."""
    todo = []
    for run, (want, nbytes) in sorted(RUNS.items()):
        d = os.path.join(SCR, "runs", run)
        raw = read(os.path.join(d, "serial.log"), want, nbytes)
        rt = read(os.path.join(d, "run.txt"))
        if ("serial_sha256=%s" % want).encode() not in rt.split(b"\n") or b"done_lines=1" not in rt.split(b"\n"):
            refuse("%s/run.txt: no serial_sha256=%s line or no done_lines=1 line" % (run, want))
        todo.append((run + "/serial-excerpt.txt", os.path.join(d, "serial.log"), excerpt(run, raw), "excerpt"))
        names = [(n, n) for n in ("run.txt", "qemu-line.txt", "ref-qemu.txt", "qemu-word-diff.txt")]
        if run.startswith("m-"):
            names += [("ktrace/extract.txt", "ktrace-extract.txt"), ("ktrace/decode.txt", "ktrace-decode.txt")]
        for n, dn in names:
            todo.append((run + "/" + dn, os.path.join(d, n), read(os.path.join(d, n)), "as is"))
    rec_dir = os.path.join(SCR, "step4", "records")
    rec = read(os.path.join(rec_dir, "build-t11.txt"), BUILD_SHA)
    todo.append(("build/build-t11.txt", os.path.join(rec_dir, "build-t11.txt"), rec, "as is"))
    for m in MANIFESTS:
        line = [l for l in rec.decode().split("\n") if l.startswith("file clone_%s_manifest " % m)]
        mm = re.search(r" sha256=([0-9a-f]{64}) bytes=([0-9]+)$", line[0]) if len(line) == 1 else None
        if not mm:
            refuse("build-t11.txt: not one 'file clone_%s_manifest' line" % m)
        p = os.path.join(rec_dir, "clone-%s-deploy-manifest.txt" % m)
        todo.append(("build/clone-%s-deploy-manifest.txt" % m, p, read(p, mm.group(1), int(mm.group(2))), "as is"))
    for n, want in OWNER.items():
        p = os.path.join(REPO, "build", "t11", n)
        b = read(p, want)
        note = "as is"
        if n == "qnx-image-lab.txt":
            ls = b.decode().split("\n")
            at = [i for i, l in enumerate(ls) if HOME in l]
            if len(at) != 1 or ls[at[0]].strip() != HOME + "/qnx800/target/qnx":
                refuse("qnx-image-lab.txt: the home folder is not on exactly one line, the Repositories line")
            ls[at[0]] = ls[at[0]].replace(HOME, "~")
            b = "\n".join(ls).encode()
            note = "line %d: the home folder written as ~ (mkqnximage's Repositories line)" % (at[0] + 1)
        todo.append(("build/" + n, p, b, note))
    for n in LOGS:
        p = os.path.join(REPO, "build", "run-block", n)
        todo.append(("run-block/" + n, p, read(p), "as is"))
    for rel, src, b, note in todo:
        hits = scan(rel, b)
        if hits:
            refuse("%s: holds %s" % (rel, ", ".join("%s on line %d" % h for h in hits[:5])))
    return todo


def main():
    global OUT
    args = sys.argv[1:]
    if args[:1] == ["--out"] and len(args) >= 2:
        OUT = os.path.abspath(args[1])
        args = args[2:]
    check = args == ["--check"]
    if args not in ([], ["--check"]):
        refuse("usage: copy_runs.py [--out DIR] [--check]")
    todo = plan()
    bad = 0
    for rel, src, b, note in todo:
        dest = os.path.join(OUT, rel)
        sb = read(src)
        if check:
            try:
                with open(dest, "rb") as f:
                    have = f.read()
            except OSError:
                have = None
            same = have == b
            bad += not same
            print("check %s %s sha256=%s bytes=%d" % (rel, "same" if same else "DIFFERS", sha(b), len(b)))
        else:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as f:
                f.write(b)
            print("copy %s from %s src_sha256=%s src_bytes=%d copy_sha256=%s copy_bytes=%d (%s)" % (
                rel, tilde(src), sha(sb), len(sb), sha(b), len(b), note))
    print("scan: every copy checked for the home folder, the home and temporary root folders, TMPDIR's value and the "
          "login name as a word: "
          "none found (qnx-image-lab.txt after its one stated line)")
    print("left out: ~/t11-scratch/runs/m-reference-20261205T194547Z (the 6.A block's first start, ended by the owner's "
          "restart of the machine; the owner: incomplete, to be ignored); its run-block log is copied")
    if check:
        print("copy_check=%s (%d files)" % ("PASS" if bad == 0 else "FAIL", len(todo)))
        return 0 if bad == 0 else 1
    print("copy_runs=OK (%d files)" % len(todo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
