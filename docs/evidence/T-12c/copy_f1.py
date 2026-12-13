#!/usr/bin/env python3
"""copy_f1.py: throwaway, not product code (T-12c scope item 3; NEXT 137; R419 items 2 and 3). The fresh lab run's
copies: what the owner's command `bash docs/evidence/T-12c/t12c-f.sh f1` left (R408's form: outside
tools/loop/run-block.sh, the lab's own host/qemu-run.sh in the scratch clone ~/t12c-scratch/run-f1/clone), copied
into docs/evidence/T-12c/, each file byte for byte:
- runs/<run id>/: the whole run folder host/qemu-run.sh wrote, with its own names, serial.log too: the card asks for
  copies "so the baseline step and the gate can read them", and both read a run folder under a card's runs/
  (host/baseline_gate.py's snapshot; checker/check.py baseline RUN_DIR). Block L's copies (T-12b) had to keep
  serial.log under another name outside any runs/ folder, because the checker in checker/ was checker-v7 then; from
  the swap commit on it is checker-v8, which reads the new form;
- f1/records/: the run's records (build-t12c-f1.txt and its make logs, clone-deploy-manifest.txt, run-f1.txt,
  qemu-run-f1.txt, decode-f1.txt) and the decode recipe's own record (the clone's build/ktrace/<run id>/decode.txt,
  copied as ktrace-decode.txt);
- f1/console/f1-console.txt: the owner's console (build/t12c/f1-console.txt).
Left out: build-t12c-f1-logs/make-image.txt (make image's output names the SDP's target folder under the home
folder, which the copy check refuses; the build record names its exit status), the clone's raw serial log
(build/run/<run id>/serial.log; serial-raw.sha256 names it) and the decoded trace texts (build/ktrace/<run id>/
<row>.txt, about 20 MB each; the decode records name their sha256).
Every input is first checked against its SHA-256 and size, pinned below as read when this script was written (the
readout ties them to each other). Every copy is checked for the home folder's path, the home and temporary root
folders (spelled in parts here), TMPDIR's value and the login name as a whole word (read at run time, never written
here); a copy holding one is refused. With --check nothing is written: each input is read again and compared with
the copy on disk; with --check --dir DIR the copies under DIR are compared instead. stdlib only; no network; writes
only under docs/evidence/T-12c/runs/ and docs/evidence/T-12c/f1/.
Usage (repository root):
  python3 -I -B docs/evidence/T-12c/copy_f1.py > docs/evidence/T-12c/step3/copy-f1.txt
  python3 -I -B docs/evidence/T-12c/copy_f1.py --check > docs/evidence/T-12c/step3/copy-f1-check.txt
Last line: copy_f1=OK (<n> files) or copy_check=PASS (<n> files); any failure prints a REFUSED or FAIL line and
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
SCRATCH = os.path.join(HOME, "t12c-scratch", "run-f1")
RUN_ID = "lab-20261213T210439Z"
SOURCES = {"run": os.path.join(SCRATCH, "clone", "docs", "evidence", "T-12c", "runs", RUN_ID),
           "rec": os.path.join(SCRATCH, "records"),
           "dec": os.path.join(SCRATCH, "clone", "build", "ktrace", RUN_ID),
           "con": os.path.join(REPO, "build", "t12c")}
# (where, the input's name there, the copy under docs/evidence/T-12c/, sha256, bytes)
INPUTS = [
    ("run", "commands.txt", "runs/lab-20261213T210439Z/commands.txt",
     "4558623980b97e988763708edad1963aa5577dd2ecd08ac23544a8867e2e3401", 696),
    ("run", "deploy-manifest.sha256", "runs/lab-20261213T210439Z/deploy-manifest.sha256",
     "8fad7aeaf222d33dedc59ca2c08ba326eb71eaa273cebbc1ee52b6f461c8c7e3", 65),
    ("run", "deploy-manifest.txt", "runs/lab-20261213T210439Z/deploy-manifest.txt",
     "51f6ef00e5d03c893b39f23c267c73ff9759aa18e59eb42c0489b378b8d14f9a", 24431),
    ("run", "dumps.txt", "runs/lab-20261213T210439Z/dumps.txt",
     "1a5a1ef747fea7dd3942e1f3fc0a8fd00ad1f8aa9de52c7b5f6c4899d358b8e0", 782),
    ("run", "env.txt", "runs/lab-20261213T210439Z/env.txt",
     "a4ad3fdb09137e72e744f9082399459409a9dcfbb8183cf7b766cc8f0e71f248", 1879),
    ("run", "image-check.txt", "runs/lab-20261213T210439Z/image-check.txt",
     "1093c0559c64c58e95e34b1ae7bc83c04ea6b638a86fd46d4615d3ff24ed2240", 534),
    ("run", "ktrace.txt", "runs/lab-20261213T210439Z/ktrace.txt",
     "d876a4c508a4e16526f315a984eed3425a30f107ea1046378a7d11b84ab7a885", 939),
    ("run", "ktrace/C6.kev", "runs/lab-20261213T210439Z/ktrace/C6.kev",
     "0d3c79924e1337e319ae32e6728578797ba7c478e96e6a2373854e8a4e1a2db0", 6114887),
    ("run", "ktrace/C7.kev", "runs/lab-20261213T210439Z/ktrace/C7.kev",
     "daab64cbe65618d524de54ea085adfbc98e42c180859420df9e028088a3657a0", 6052583),
    ("run", "qemu.stdout", "runs/lab-20261213T210439Z/qemu.stdout",
     "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", 0),
    ("run", "result.txt", "runs/lab-20261213T210439Z/result.txt",
     "758f826644ff484cf478c44e0f79e3246ec506cbb5398698aff98672107fde80", 200),
    ("run", "serial-raw.sha256", "runs/lab-20261213T210439Z/serial-raw.sha256",
     "b4b97c31874b9ed64a52599f39b4500f86b94fb5d8dc9a3df3b95d2398134acc", 132),
    ("run", "serial.log", "runs/lab-20261213T210439Z/serial.log",
     "d03e20e73c71a21b0e504a13e61fd329492519ca0c8060a47cd6dcc19cc1e54b", 1427156),
    ("rec", "build-t12c-f1-logs/checkout.txt", "f1/records/build-t12c-f1-logs/checkout.txt",
     "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", 0),
    ("rec", "build-t12c-f1-logs/clone.txt", "f1/records/build-t12c-f1-logs/clone.txt",
     "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", 0),
    ("rec", "build-t12c-f1-logs/make-target.txt", "f1/records/build-t12c-f1-logs/make-target.txt",
     "b6422f43ef67030f22dc3147afdb8a163dbeed2a13b21c8ba4721569eff2f5fb", 6416),
    ("rec", "build-t12c-f1.txt", "f1/records/build-t12c-f1.txt",
     "9b2b6af41fb61158c016d570d0c9b7d30067c8a7ce6ad5eea8811737ccf059e8", 3166),
    ("rec", "clone-deploy-manifest.txt", "f1/records/clone-deploy-manifest.txt",
     "51f6ef00e5d03c893b39f23c267c73ff9759aa18e59eb42c0489b378b8d14f9a", 24431),
    ("rec", "decode-f1.txt", "f1/records/decode-f1.txt",
     "5e1c1ecd62530e2e70eb636ec644ba39421d6cf3e441201cc3e6eadd95688fdb", 1449),
    ("rec", "qemu-run-f1.txt", "f1/records/qemu-run-f1.txt",
     "3d8c3799d9cb91e9f56d85f4b77e10a84c02be178c9f9f2dfa06ac2c9f17d443", 148),
    ("rec", "run-f1.txt", "f1/records/run-f1.txt",
     "066568b1a90466816bf8fe940eaa6c0932e860c8c05829c0c535c9e94c568cdb", 1756),
    ("dec", "decode.txt", "f1/records/ktrace-decode.txt",
     "012d2503b94a4fd37781f2e621a18189969200a72d9eceddd6b0d8de47e4bf20", 1375),
    ("con", "f1-console.txt", "f1/console/f1-console.txt",
     "2fe086f1f8932b252571e275fe4181a63a81a9b531364ea5e73acd0feeb0a7cc", 1453),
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
        print("usage: copy_f1.py [--check [--dir DIR]]")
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
    print("copy_f1=OK (%d files)" % len(made))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
