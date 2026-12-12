#!/usr/bin/env python3
"""readout_c2_red.py: throwaway evidence script, not product code (T-12b, NEXT 128 item 1; CLAUDE.md T-01 M5: every
condition a check claims to test is in its PASS expression and is shown failing once). It runs
docs/evidence/T-12b/readout_c2.py in one scratch clone of HEAD under OUT_DIR (made fresh: the folder must not exist),
with every file staged in this repository's index written into the clone and staged there (the readout reads the
index's blobs), first as it is (green: A5=PASS, exit 0, the output byte for byte docs/evidence/T-12b/readout/
readout-c2.txt), then once per planted fault, each planted in a file the readout reads, staged, run, and put back:
- missed: block C's qs-f0 K4 cell (separable) made missed;
- differs: block C's qs-f1 K4 cell made differs;
- inconclusive: block C's qs-f2 K4 cell under the addendum made inconclusive;
- qs_pass: block C's R255 line made to count one quit-after-speed PASS on a separable row;
- person: no separable person row, on the target (block C's R255 line) and on the host (step 13's R255 line);
- a_max: block C's counted a_max made 28;
- mutants: block C's last line made to say its mutants are not as built;
- readout_c: one of block C's cell lines removed (the readout is no longer block C's as committed).
Each fault must give exit 1 and the reason named for it. The fault kind (no separable fault row) is not planted: it
is the same loop as person, and its rows are judged live from block C2's serial excerpt.
Each run's environment: PATH=/usr/bin:/bin HOME=<HOME> TMPDIR=<OUT_DIR>/tmp LANG=C.UTF-8 (env -i; the readout refuses
GIT_* names). stdlib only; no network; writes only under OUT_DIR.
Usage (repository root): python3 -I -B docs/evidence/T-12b/readout_c2_red.py OUT_DIR > RECORD
Last line: RED=PASS when the green and every red are as wanted, else RED=FAIL (exit 1).
"""

import hashlib
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
E = "docs/evidence/T-12b"
READOUT = E + "/readout_c2.py"
RECORD = E + "/readout/readout-c2.txt"
RC = E + "/readout/readout-c.txt"
S13 = E + "/step13/readout.txt"

# (name, file, regular expression matched exactly once, replacement, the reason wanted in the A5=FAIL line or the
# refusal)
PLANTS = [
    ("missed", RC,
     r"(?m)^(CAL qs-f0 K4 expected=FAIL got=FAIL separable=yes result=)"
     r"caught( line=calibration\.txt:516 )", r"\1missed\2",
     "missed on separable rows: qs-f0 K4 (C)"),
    ("differs", RC,
     r"(?m)^(CAL qs-f1 K4 expected=FAIL got=FAIL separable=yes result=)"
     r"caught( line=calibration\.txt:517 )", r"\1differs\2",
     "differs=1"),
    ("inconclusive", RC, r"(?m)^(CAL qs-f2 K4 .* under_R404_addendum: expected=PASS result=)as-expected( line=)",
     r"\1inconclusive\2", "inconclusive=1"),
    ("qs_pass", RC, r"(?m)^(R255 target .* qs_pass_on_separable=)0$", r"\g<1>1",
     "quit-after-speed PASSes K4 on separable rows (block C: 1) (R255)"),
    ("person", RC, r"(?m)^(R255 target separable_cruise=\S+ separable_person=)\S+", r"\1none",
     "no separable person row caught"),
    ("a_max", RC, r"(?m)^(A_MAX target counted .* a_max_measured_counted=)22 ", r"\g<1>28 ", "a_max counted 28 > 27"),
    ("mutants", RC, r"(?m)^(A5 not judged here: .* mutants_as_built=)yes$", r"\1NO",
     "a mutant in an image is not the one its clone-mut built"),
    ("readout_c", RC, r"(?m)^CAL qs-f3 K4 [^\n]*\n", "",
     "readout_c2: docs/evidence/T-12b/readout/readout-c.txt is not block C's readout as committed (cells 20)"),
]
# the person fault needs the host's R255 line too (the host's cruise and person rows come from step 13's readout)
PLANT_ALSO = {"person": (S13, r"(?m)^(R255 separable_cruise=\S+ separable_person=)\S+", r"\1none")}


def say(line):
    print(line, flush=True)


def git(cwd, *args):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}
    p = subprocess.run(["git"] + list(args), cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise SystemExit("readout_c2_red: git %s failed (%d): %s" % (" ".join(args), p.returncode,
                                                                    p.stderr.decode("latin-1").strip()))
    return p.stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(path, out):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"),
           "TMPDIR": os.path.join(out, "tmp"), "LANG": "C.UTF-8"}
    p = subprocess.run(["python3", "-I", "-B", READOUT], cwd=path, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT)
    return p.returncode, p.stdout


def plant(path, rel, pattern, repl):
    full = os.path.join(path, rel)
    with open(full, "rb") as f:
        old = f.read()
    new, n = re.subn(pattern, repl, old.decode("utf-8"))
    if n != 1:
        raise SystemExit("readout_c2_red: the plant %r matches %d times in %s (wanted once)" % (pattern, n, rel))
    with open(full, "wb") as f:
        f.write(new.encode("utf-8"))
    git(path, "add", "--", rel)
    return old


def main(argv):
    if len(argv) != 2:
        print("usage: readout_c2_red.py OUT_DIR", file=sys.stderr)
        return 2
    if any(k.startswith("GIT_") for k in os.environ):
        print("readout_c2_red: GIT_* variables are set: refused (R43)")
        return 2
    out = os.path.abspath(argv[1])
    if os.path.exists(out):
        print("readout_c2_red: %s exists: refused (each run starts from a fresh clone)" % out)
        return 2
    os.makedirs(os.path.join(out, "tmp"))
    head = git(REPO, "rev-parse", "HEAD").decode().strip()
    staged = [l for l in git(REPO, "diff", "--cached", "--name-only", "--no-renames", "-z").decode().split("\0") if l]
    with open(os.path.abspath(__file__), "rb") as f:
        me = sha(f.read())
    say("# T-12b readout_c2_red.py sha256 %s; HEAD %s; the clone holds HEAD plus the %d files staged in the index"
        % (me, head, len(staged)))
    say("# environment of each run: PATH=/usr/bin:/bin HOME=<HOME> TMPDIR=<OUT_DIR>/tmp LANG=C.UTF-8")
    path = os.path.join(out, "clone")
    git(out, "clone", "-q", "--no-hardlinks", REPO, path)
    git(path, "checkout", "-q", "--detach", head)
    for rel in staged:
        data = git(REPO, "show", ":" + rel)
        full = os.path.join(path, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(data)
    git(path, "add", "--", *staged)
    for rel in (READOUT, RECORD, RC, S13):
        say("# input %s sha256 %s (the index's blob)" % (rel, sha(git(REPO, "show", ":" + rel))))

    bad = 0
    rc, text = run(path, out)
    record = git(REPO, "show", ":" + RECORD)
    last = text.decode("utf-8").rstrip("\n").split("\n")[-1]
    ok = rc == 0 and last == "A5=PASS" and text == record
    bad += not ok
    say("GREEN rc=%d last=%s output_sha256=%s same_as_%s=%s %s" % (
        rc, last, sha(text), RECORD, "yes" if text == record else "NO", "as wanted" if ok else "NOT AS WANTED"))
    for name, rel, pattern, repl, want in PLANTS:
        olds = [(rel, plant(path, rel, pattern, repl))]
        if name in PLANT_ALSO:
            arel, apat, arepl = PLANT_ALSO[name]
            olds.append((arel, plant(path, arel, apat, arepl)))
        rc, text = run(path, out)
        lines = text.decode("utf-8").rstrip("\n").split("\n")
        last = lines[-1]
        ok = rc == 1 and want in last and last != "A5=PASS"
        bad += not ok
        say("RED %s planted in %s: rc=%d last=%s | %s" % (
            name, ",".join(r for r, _ in olds), rc, last[:400],
            "as wanted" if ok else "NOT AS WANTED (wanted %r)" % want))
        for r, data in olds:
            with open(os.path.join(path, r), "wb") as f:
                f.write(data)
            git(path, "add", "--", r)
    rc, text = run(path, out)
    ok = rc == 0 and text == record
    bad += not ok
    say("GREEN_AGAIN rc=%d same_as_%s=%s %s" % (rc, RECORD, "yes" if text == record else "NO",
                                                "as wanted" if ok else "NOT AS WANTED"))
    say("RED=%s (%d of %d runs as wanted)" % ("PASS" if not bad else "FAIL", len(PLANTS) + 2 - bad, len(PLANTS) + 2))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
