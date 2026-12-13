#!/usr/bin/env python3
"""copy_f2.py: throwaway, not product code (T-12c scope item 3; NEXT 138; R419 item 3, R420). The fresh matrix run's
copies: what the owner's command `bash docs/evidence/T-12c/t12c-f.sh f2` left (its second attempt, after the tag
checker-v8 on 013d2b5; the first, stopped at make matrix-ctl's freeze check, is kept by the owner under other names and
not copied), made by docs/evidence/T-12c/copy_f1.py's code with f2's inputs, each file byte for byte:
- runs/<run id>/: the whole run folder host/qemu-run.sh wrote, with its own names, serial.log too (as the lab run's);
- f2/records/: the run's records (build-t12c-f2.txt and its make logs, clone-deploy-manifest.txt, run-f2.txt,
  qemu-run-f2.txt, decode-f2.txt) and the decode recipe's own record (the clone's build/ktrace/<run id>/decode.txt,
  copied as ktrace-decode.txt);
- f2/console/f2-console.txt: the owner's console of the second attempt (build/t12c/f2-console.txt).
Left out, as for the lab run: build-t12c-f2-logs/make-image.txt (it names the SDP's target folder under the home
folder; the build record names its exit status), the clone's raw serial log and the decoded trace text
(build/ktrace/<run id>/M5.txt, about 20 MB; the decode records name its sha256).
Every input is first checked against its SHA-256 and size, pinned below as read when this script was written. Every
copy is checked for the home folder's path, the home and temporary root folders (spelled in parts here), TMPDIR's
value and the login name as a whole word; a copy holding one is refused. With --check nothing is written: each input
is read again and compared with the copy on disk; with --check --dir DIR the copies under DIR are compared instead.
stdlib only; no network; writes only under docs/evidence/T-12c/runs/ and docs/evidence/T-12c/f2/.
Usage (repository root):
  python3 -I -B docs/evidence/T-12c/copy_f2.py > docs/evidence/T-12c/step4/copy-f2.txt
  python3 -I -B docs/evidence/T-12c/copy_f2.py --check > docs/evidence/T-12c/step4/copy-f2-check.txt
Last line: copy_f2=OK (<n> files) or copy_check=PASS (<n> files); any failure prints a REFUSED or FAIL line and
exits 1.
"""

import hashlib
import os
import pwd
import re
import sys

HOME = os.path.expanduser("~")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
OUT = os.path.join(REPO, "docs", "evidence", "T-12c")
SCRATCH = os.path.join(HOME, "t12c-scratch", "run-f2")
RUN_ID = "matrix-reference-20261213T230949Z"
SOURCES = {"run": os.path.join(SCRATCH, "clone", "docs", "evidence", "T-12c", "runs", RUN_ID),
           "rec": os.path.join(SCRATCH, "records"),
           "dec": os.path.join(SCRATCH, "clone", "build", "ktrace", RUN_ID),
           "con": os.path.join(REPO, "build", "t12c")}
# (where, the input's name there, the copy under docs/evidence/T-12c/, sha256, bytes)
INPUTS = [
    ("run", "commands.txt", "runs/matrix-reference-20261213T230949Z/commands.txt",
     "6e651fc9cbdbbb6a2f3974b32cfd529331ded1a43e69dbf69195bb36705875a0", 828),
    ("run", "deploy-manifest.sha256", "runs/matrix-reference-20261213T230949Z/deploy-manifest.sha256",
     "b4dc39f5d4a27b6fc79efe21f02ec798563c6e0e762f72bfd1c895281123122c", 65),
    ("run", "deploy-manifest.txt", "runs/matrix-reference-20261213T230949Z/deploy-manifest.txt",
     "fc445002a1c2fdffb95fb539e6afe5e190ba89ba89e506a8c9a01c2395fe17d8", 23086),
    ("run", "dumps.txt", "runs/matrix-reference-20261213T230949Z/dumps.txt",
     "a4062a40804df1d8b907e3dc238930a6f8737ba14fe02fc88b55e1e07387d765", 258),
    ("run", "env.txt", "runs/matrix-reference-20261213T230949Z/env.txt",
     "011cc0e45bf2f24cdc192e85be00a5d0fa321a23fbfd63d5aabc5e8fd32111d2", 1908),
    ("run", "image-check.txt", "runs/matrix-reference-20261213T230949Z/image-check.txt",
     "8af1899b89d21169415bbb8dfee6862a3ee005a4991da2b71331f015316cc9fc", 534),
    ("run", "ktrace.txt", "runs/matrix-reference-20261213T230949Z/ktrace.txt",
     "183ad44f69c53200ec0cf2b38a81f891411c756b3f5527448d45a2d7beb4d47c", 481),
    ("run", "ktrace/M5.kev", "runs/matrix-reference-20261213T230949Z/ktrace/M5.kev",
     "56549cbab2f6eccc13e82b97b6d449010f610520c6a510addcd15b5082dfd337", 6058487),
    ("run", "qemu.stdout", "runs/matrix-reference-20261213T230949Z/qemu.stdout",
     "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", 0),
    ("run", "result.txt", "runs/matrix-reference-20261213T230949Z/result.txt",
     "758f826644ff484cf478c44e0f79e3246ec506cbb5398698aff98672107fde80", 200),
    ("run", "serial-raw.sha256", "runs/matrix-reference-20261213T230949Z/serial-raw.sha256",
     "2a9647986bdb5ac33d6e28716353f833eed3ad7475cf44e399dc82f46dbae1a9", 145),
    ("run", "serial.log", "runs/matrix-reference-20261213T230949Z/serial.log",
     "93bc0dd7678c8c03785bee4a70f03f95ed532d4090b41a0960315ff2acc4fa1c", 533437),
    ("rec", "build-t12c-f2-logs/checkout.txt", "f2/records/build-t12c-f2-logs/checkout.txt",
     "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", 0),
    ("rec", "build-t12c-f2-logs/clone.txt", "f2/records/build-t12c-f2-logs/clone.txt",
     "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", 0),
    ("rec", "build-t12c-f2-logs/make-matrix-ctl.txt", "f2/records/build-t12c-f2-logs/make-matrix-ctl.txt",
     "519303b66db763c24c55721c6a6d37ddc5099782166a42a733ee316c965cddf4", 946),
    ("rec", "build-t12c-f2-logs/make-target.txt", "f2/records/build-t12c-f2-logs/make-target.txt",
     "b6422f43ef67030f22dc3147afdb8a163dbeed2a13b21c8ba4721569eff2f5fb", 6416),
    ("rec", "build-t12c-f2.txt", "f2/records/build-t12c-f2.txt",
     "8c24c9728214d9b61459c615a4eb4b114d7fdeb86927c5af60304bd0d9d76bf2", 3519),
    ("rec", "clone-deploy-manifest.txt", "f2/records/clone-deploy-manifest.txt",
     "fc445002a1c2fdffb95fb539e6afe5e190ba89ba89e506a8c9a01c2395fe17d8", 23086),
    ("rec", "decode-f2.txt", "f2/records/decode-f2.txt",
     "6d50813c4a62e60a8be7bf42615bf46d676d8c8b16b90d0a4a9bdd80a4dfce07", 922),
    ("rec", "qemu-run-f2.txt", "f2/records/qemu-run-f2.txt",
     "6eac5b987b4b6eea7c4498ff80c87249d97866b78e38fe25904fec8862c79cfd", 161),
    ("rec", "run-f2.txt", "f2/records/run-f2.txt",
     "f47b57a58734f491f5c639ddcb901c6ea42c81005033f5b1bed93f55e7423683", 1856),
    ("dec", "decode.txt", "f2/records/ktrace-decode.txt",
     "8d75e0904c27c671c1fe06883b41059b493610618128d02bc2979cba8b059aae", 838),
    ("con", "f2-console.txt", "f2/console/f2-console.txt",
     "0ced881f67f13a18ecd8e13511e089b2b3185b9a01cb199c61f664867608f72a", 1506),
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
    for where, name, rel, sha, size in INPUTS:
        src = os.path.join(SOURCES[where], name)
        if not os.path.isfile(src) or os.path.islink(src):
            print("REFUSED: %s is missing or not a plain file" % tilde(src))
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
        print("usage: copy_f2.py [--check [--dir DIR]]")
        return 2
    made = make_all()
    if check:
        bad, out = 0, (os.path.abspath(argv[2]) if len(argv) == 3 else OUT)
        for rel, body, note in made:
            p = os.path.join(out, rel)
            got = None
            if os.path.isfile(p) and not os.path.islink(p):
                with open(p, "rb") as f:
                    got = f.read()
            ok = got == body
            bad += not ok
            print("%s %s sha256 %s: %s" % ("ok" if ok else "FAIL", rel, hashlib.sha256(body).hexdigest(),
                                           "the copy on disk is its input's bytes" if ok else
                                           "the copy on disk differs or is missing"))
        print("copy_check=%s (%d files)" % ("PASS" if bad == 0 else "FAIL", len(made)))
        return 0 if bad == 0 else 1
    for rel, _, _ in made:
        if os.path.lexists(os.path.join(OUT, rel)):
            print("REFUSED: %s exists already" % rel)
            return 1
    for rel, body, note in made:
        p = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(body)
        print("%s sha256 %s bytes %d %s" % (rel, hashlib.sha256(body).hexdigest(), len(body), note))
    print("copy_f2=OK (%d files)" % len(made))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
