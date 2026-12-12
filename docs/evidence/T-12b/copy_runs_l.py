#!/usr/bin/env python3
"""throwaway, not product code (T-12b, NEXT 130; R402 item 1, R407 item 4, R408). Block L's copies: it copies what
the owner's two block L runs left (R408 item 1: run outside tools/loop/run-block.sh, the lab's own host/qemu-run.sh
in the scratch clones ~/t12b-scratch/block-l1/clone and ~/t12b-scratch/block-l2/clone) into
docs/evidence/T-12b/block-l/, each file byte for byte:
- <m>/<run id>/: the whole run folder host/qemu-run.sh wrote (commands.txt, deploy-manifest.{txt,sha256}, dumps.txt,
  env.txt, image-check.txt, ktrace.txt, ktrace/<row>.kev, qemu.stdout, result.txt, serial-raw.sha256), with its own
  names, but serial.log, copied as serial-log.txt: tests list every docs/evidence/*serial.log by a git pathspec whose
  `*` crosses `/` (tests/host/test_t12_readers.py:173, :480), and v7's reader refuses the new form that v8 reads, so a
  committed serial.log of a new-form run changes their result (step 14i's lists). The readout
  (docs/evidence/T-12b/readout_l.py) remakes the run folder under build/t12b/readout-l/ with serial.log, byte for
  byte, before the run gate (host/a6_forms8.py) and checker-v8-pre read it as the lab's own run;
- <m>/records/: the block's records (build-t12b-<m>.txt and its make logs, clone-deploy-manifest.txt, run-<m>.txt,
  qemu-run-<m>.txt, decode-<m>.txt) and the decode recipe's own record (the clone's build/ktrace/<run id>/decode.txt,
  copied as ktrace-decode.txt);
- <m>/console/: the owner's consoles build/t12b/<m>-build.txt and <m>-run.txt.
Left out: each block's build-t12b-<m>-logs/make-image.txt (make image's output; its line 27 names the SDP's
target folder under the home folder, which the copy check refuses; the build record names its exit status,
rc make-image=0), the clone's raw serial log (build/run/<run id>/serial.log; serial-raw.sha256 names it) and
the decoded trace texts (build/ktrace/<run id>/<row>.txt, about 20 MB each; the decode records name their
sha256).
The layout (R407 item 4): the copies sit under docs/evidence/T-12b/block-l/, never under a folder named runs, so none
of the six walkers of every card's runs/ (they glob or list docs/evidence/<card>/runs/<name>; git's pathspec `*`
also crosses `/`, so no path here holds a `runs` part) takes a lab- or matrix- folder, a deploy-manifest.txt or a
ktrace/ folder from here; listed for this step in docs/evidence/T-12b/stop-14i.md.
Every input is first checked against its SHA-256 and size, pinned below as read when this script was written (the
readout, docs/evidence/T-12b/readout_l.py, ties them to each other: the run record names the build record's, the
QEMU and decode records' sha256; the build record names the manifest's; the decode record names each .kev's). Every
copy is checked for the home folder's path, the home and temporary root folders (spelled in parts here: a committed
file that spells them trips A5's tracked-file check), TMPDIR's value and the login name as a whole word (read at run
time, never written here); a copy holding one is refused. With --check nothing is written: each input is read again
and compared with the copy on disk. stdlib only; no network; writes only under docs/evidence/T-12b/block-l/.
Usage (repository root):
  python3 -I -B docs/evidence/T-12b/copy_runs_l.py > docs/evidence/T-12b/readout/copy-l.txt
  python3 -I -B docs/evidence/T-12b/copy_runs_l.py --check > docs/evidence/T-12b/readout/copy-l-check.txt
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
OUT = os.path.join(REPO, "docs", "evidence", "T-12b", "block-l")
SCRATCH = os.path.join(HOME, "t12b-scratch")
RUN_IDS = {"l1": "lab-20261212T170149Z", "l2": "matrix-reference-20261212T171023Z"}


def run(m, name):
    return os.path.join(SCRATCH, "block-" + m, "clone", "docs", "evidence", "T-12b", "runs", RUN_IDS[m], name)


def rec(m, name):
    return os.path.join(SCRATCH, "block-" + m, "records", name)


def dec(m):
    return os.path.join(SCRATCH, "block-" + m, "clone", "build", "ktrace", RUN_IDS[m], "decode.txt")


def con(m, what):
    return os.path.join(REPO, "build", "t12b", "%s-%s.txt" % (m, what))


# (source, copy under block-l/, sha256, bytes)
INPUTS = [
    (run("l1", "commands.txt"), "l1/lab-20261212T170149Z/commands.txt",
     "f9027f92b905a790fcc9c6d572400a1d2483cafa42d708980e9b0d3ec96b413f", 696),
    (run("l1", "deploy-manifest.sha256"), "l1/lab-20261212T170149Z/deploy-manifest.sha256",
     "49db1e57a3807fbf35e4a2a00c2d18445d98527ae600bd39ee66abf70a41f338", 65),
    (run("l1", "deploy-manifest.txt"), "l1/lab-20261212T170149Z/deploy-manifest.txt",
     "7bb384ba180602729a5fa0c7e67f19db0ed29575a295bbb8f4d67f22a6fb999a", 24431),
    (run("l1", "dumps.txt"), "l1/lab-20261212T170149Z/dumps.txt",
     "d1b5bfc75743c2898df112cc26fdc53b282f59e1bd8b985db51a9e27d68b3766", 782),
    (run("l1", "env.txt"), "l1/lab-20261212T170149Z/env.txt",
     "5e4f0161828533c78a75dfead40b6b2c89b31cf0cc7565d40d49d090b4475cd0", 1879),
    (run("l1", "image-check.txt"), "l1/lab-20261212T170149Z/image-check.txt",
     "365732ad6c29e481b8fe3b9ce845f2fe478cc801ded5fa6adaa4e857c32c7c4c", 534),
    (run("l1", "ktrace.txt"), "l1/lab-20261212T170149Z/ktrace.txt",
     "ed0bccde91a740be2f90495437f808e929c287b7323aba7734bc7694fc173d65", 939),
    (run("l1", "ktrace/C6.kev"), "l1/lab-20261212T170149Z/ktrace/C6.kev",
     "31bfdf97352ffb2881e93cbdcf3840e3f5f890952926036f8cfc1a70500ad646", 6208215),
    (run("l1", "ktrace/C7.kev"), "l1/lab-20261212T170149Z/ktrace/C7.kev",
     "1566a7be7a6736f1c18b1bda4a8962ccbdedccdbf93d5abeeb3402d0de866f21", 6044279),
    (run("l1", "qemu.stdout"), "l1/lab-20261212T170149Z/qemu.stdout",
     "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", 0),
    (run("l1", "result.txt"), "l1/lab-20261212T170149Z/result.txt",
     "758f826644ff484cf478c44e0f79e3246ec506cbb5398698aff98672107fde80", 200),
    (run("l1", "serial-raw.sha256"), "l1/lab-20261212T170149Z/serial-raw.sha256",
     "ee91c5cc51ae62d65972733a9cec23318827e862842562c93c69b251c1cf507b", 132),
    (run("l1", "serial.log"), "l1/lab-20261212T170149Z/serial-log.txt",
     "88b345c81406f8cce3924b0cc27fa0286f99496e23d8b8524c8a335e8ad8270b", 1426477),
    (rec("l1", "build-t12b-l1-logs/checkout.txt"), "l1/records/build-t12b-l1-logs/checkout.txt",
     "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", 0),
    (rec("l1", "build-t12b-l1-logs/clone.txt"), "l1/records/build-t12b-l1-logs/clone.txt",
     "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", 0),
    (rec("l1", "build-t12b-l1-logs/make-target.txt"), "l1/records/build-t12b-l1-logs/make-target.txt",
     "fc9a049f6a004e39d70a3bdd0ffa4c5f2d98116e0dc57e09681949e99e871256", 6416),
    (rec("l1", "build-t12b-l1.txt"), "l1/records/build-t12b-l1.txt",
     "8ee4a0d4780c12cbcbec22055c8e1dc800f13fbe5d03fa20cf3db3268aa86151", 3106),
    (rec("l1", "clone-deploy-manifest.txt"), "l1/records/clone-deploy-manifest.txt",
     "7bb384ba180602729a5fa0c7e67f19db0ed29575a295bbb8f4d67f22a6fb999a", 24431),
    (rec("l1", "decode-l1.txt"), "l1/records/decode-l1.txt",
     "8f89eb9a0ed6808950c1a34f5c5338f773bb4aaa59366f0fb5bbc9678d8ff975", 1449),
    (rec("l1", "qemu-run-l1.txt"), "l1/records/qemu-run-l1.txt",
     "7eb2bd6bbdc8ea0a6e545e87b3f7b9dc4be1eedc1af61e0b29bbcf8157c08449", 148),
    (rec("l1", "run-l1.txt"), "l1/records/run-l1.txt",
     "d48b98b76c836623454abb1bec637b76c71fdde0bdfafa722350082b4b47187a", 1658),
    (dec("l1"), "l1/records/ktrace-decode.txt",
     "8658af1a63cee8bac321f64f7764cd94896cd99b735e4cb35f29a8c428e02467", 1375),
    (con("l1", "build"), "l1/console/l1-build.txt",
     "8854177d7896a7db7f285e687d590fc3276c788c12acd0e8251f2ca3a8919c50", 88),
    (con("l1", "run"), "l1/console/l1-run.txt",
     "e58af159eb02e1bc80e45437c2407d7b413b0e9383c742b96f30af4ba811b016", 617),
    (run("l2", "commands.txt"), "l2/matrix-reference-20261212T171023Z/commands.txt",
     "156d8ecf9154f7a30c48ec6d131ab627ababd36cb686e1dc92d24befe6a72c6b", 828),
    (run("l2", "deploy-manifest.sha256"), "l2/matrix-reference-20261212T171023Z/deploy-manifest.sha256",
     "e02e76cf9a6e1aa6b3b2c51c952abec392679f904f59338b2caf9d3e7a90e6a1", 65),
    (run("l2", "deploy-manifest.txt"), "l2/matrix-reference-20261212T171023Z/deploy-manifest.txt",
     "0b58d5c8fe532b728bfda740e8ff76a9fc045add4508f41db4a4f49197b5baa4", 23086),
    (run("l2", "dumps.txt"), "l2/matrix-reference-20261212T171023Z/dumps.txt",
     "4543eb10ef6b334f8e7628a5f54cb199f898cecd1757a3d169561885cf819d2c", 258),
    (run("l2", "env.txt"), "l2/matrix-reference-20261212T171023Z/env.txt",
     "cfcc102ee2eb6e0f52d0ff2c09a80ad7a4b66c8095abf946f34adf1c7cf4af9a", 1908),
    (run("l2", "image-check.txt"), "l2/matrix-reference-20261212T171023Z/image-check.txt",
     "45635857a6cab73e95041be121fca613e8d01a3bb1d81bfcf24070495cde27dc", 534),
    (run("l2", "ktrace.txt"), "l2/matrix-reference-20261212T171023Z/ktrace.txt",
     "5a67ae18de7984fc6c12215d9de0b4a0f8d68289378c57ad1cbbf2363956f038", 481),
    (run("l2", "ktrace/M5.kev"), "l2/matrix-reference-20261212T171023Z/ktrace/M5.kev",
     "a05357449c6a9178e229a9e27489933cb5cbe10d0f07aedd5e5400ba9afd32c4", 5994167),
    (run("l2", "qemu.stdout"), "l2/matrix-reference-20261212T171023Z/qemu.stdout",
     "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", 0),
    (run("l2", "result.txt"), "l2/matrix-reference-20261212T171023Z/result.txt",
     "758f826644ff484cf478c44e0f79e3246ec506cbb5398698aff98672107fde80", 200),
    (run("l2", "serial-raw.sha256"), "l2/matrix-reference-20261212T171023Z/serial-raw.sha256",
     "008db88a077d61f788f8d8e0c703afa65410a9cfcf1b6a4655ce6c67d2985498", 145),
    (run("l2", "serial.log"), "l2/matrix-reference-20261212T171023Z/serial-log.txt",
     "0440a1859bfebc0a7bb7d8d76937954b28ce3a0c31ad95634e6f1c751d27e49e", 533397),
    (rec("l2", "build-t12b-l2-logs/checkout.txt"), "l2/records/build-t12b-l2-logs/checkout.txt",
     "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", 0),
    (rec("l2", "build-t12b-l2-logs/clone.txt"), "l2/records/build-t12b-l2-logs/clone.txt",
     "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", 0),
    (rec("l2", "build-t12b-l2-logs/make-matrix-ctl.txt"), "l2/records/build-t12b-l2-logs/make-matrix-ctl.txt",
     "1db266e5b7a01e881212e380bb327d280b0c1e64e136fc3fdfa24ee2dda43317", 946),
    (rec("l2", "build-t12b-l2-logs/make-target.txt"), "l2/records/build-t12b-l2-logs/make-target.txt",
     "fc9a049f6a004e39d70a3bdd0ffa4c5f2d98116e0dc57e09681949e99e871256", 6416),
    (rec("l2", "build-t12b-l2.txt"), "l2/records/build-t12b-l2.txt",
     "d6b712694e893dc9d71348d95c9f534fb13f0dd82d0d6c2b659bb3a28195f1fb", 3378),
    (rec("l2", "clone-deploy-manifest.txt"), "l2/records/clone-deploy-manifest.txt",
     "0b58d5c8fe532b728bfda740e8ff76a9fc045add4508f41db4a4f49197b5baa4", 23086),
    (rec("l2", "decode-l2.txt"), "l2/records/decode-l2.txt",
     "6178b4571e187172a7d20870e6163c8235bb7bfe79a6a8e50edc66857846cf8e", 922),
    (rec("l2", "qemu-run-l2.txt"), "l2/records/qemu-run-l2.txt",
     "dc186b9985b4689c814514ccf2b30015ac140ea70add284f4c2aa406d611af3d", 161),
    (rec("l2", "run-l2.txt"), "l2/records/run-l2.txt",
     "19825aaa8a199db2a391df0892796937de94f134c521389f46ef004602e8384e", 1758),
    (dec("l2"), "l2/records/ktrace-decode.txt",
     "d1c9b2b934566e1f6f5baa700b8d475e95521094e40293b1bc975caec8046ec3", 838),
    (con("l2", "build"), "l2/console/l2-build.txt",
     "c0dba8ae81e7f207e1dbb2cd93223bc6a0de634143082150180da4872b3b1ffe", 324),
    (con("l2", "run"), "l2/console/l2-run.txt",
     "cc9e589deab09387b94b0dfa7c9120d0edf227d21eaa9891db7b8a4fc8b1b21c", 637),
]


def tilde(p):
    """A path as printed: relative to the repository root inside it, else with the home folder as ~."""
    if p.startswith(REPO + os.sep):
        return p[len(REPO) + 1:]
    return "~" + p[len(HOME):] if HOME.startswith("/") and p.startswith(HOME) else p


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
    """Each copy's (relative path, bytes, note), after every input is checked; exits 1 on a refusal."""
    made = []
    for src, rel, sha, size in INPUTS:
        if not os.path.isfile(src):
            print("REFUSED: %s is missing" % tilde(src))
            sys.exit(1)
        with open(src, "rb") as f:
            data = f.read()
        h = hashlib.sha256(data).hexdigest()
        if h != sha or len(data) != size:
            print("REFUSED: %s is sha256 %s, %d bytes; pinned %s, %d" % (tilde(src), h, len(data), sha, size))
            sys.exit(1)
        bad = leaks(data)
        if bad:
            print("REFUSED: the copy %s holds: %s" % (rel, ", ".join(bad)))
            sys.exit(1)
        made.append((rel, data, "from %s" % tilde(src)))
    return made


def main(argv):
    check = argv[:1] == ["--check"] and len(argv) in (1, 3) and argv[1:2] in ([], ["--dir"])
    if argv and not check:
        print("usage: copy_runs_l.py [--check [--dir DIR]]")
        return 2
    made = make_all()
    if check:
        bad, out = 0, (os.path.abspath(argv[2]) if len(argv) == 3 else OUT)
        for rel, body, note in made:
            p = os.path.join(out, rel)
            got = None
            if os.path.isfile(p):
                with open(p, "rb") as f:
                    got = f.read()
            ok = got == body
            bad += not ok
            print("%s block-l/%s sha256 %s: %s" % ("ok" if ok else "FAIL", rel, hashlib.sha256(body).hexdigest(),
                                                   "the copy on disk is its input's bytes" if ok else
                                                   "the copy on disk differs or is missing"))
        print("copy_check=%s (%d files)" % ("PASS" if bad == 0 else "FAIL", len(made)))
        return 0 if bad == 0 else 1
    for rel, _, _ in made:
        if os.path.lexists(os.path.join(OUT, rel)):
            print("REFUSED: block-l/%s exists already" % rel)
            return 1
    for rel, body, note in made:
        p = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(body)
        print("block-l/%s sha256 %s bytes %d %s" % (rel, hashlib.sha256(body).hexdigest(), len(body), note))
    print("copy_runs=OK (%d files)" % len(made))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
