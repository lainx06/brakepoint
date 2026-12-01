#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, R186). NEXT 56 step 3: the candidate copy and its whole diff against the lab
policy, for the read stop (docs/evidence/S-02/stop-q5r.md).

Reads docs/evidence/S-02/e8q5/candidate.txt (learned.py's --out file, copied byte for byte), and at --rev 50d0713 the
blobs of target/secpol/lab-policy.txt, docs/evidence/S-02/q5/e8mon-type.txt and docs/evidence/S-02/q5/build-q5b.sh.
Writes build/s02/q5/r1/candidate-copy.txt = lab policy + type file + candidate, in build-q5b.sh's order (its `cat`
line), and prints:
- the copy's SHA-256 and size, and the whole `diff -u` of the lab policy against it (GNU diff, run by its path);
- build-q5b.sh's own learned_check (its python3 -c text, taken from the blob between `lcheck=$(python3 -I -c '` and
  the closing `' docs/evidence/S-02/q5/e8mon-learned.txt)`), run on the candidate in place of e8mon-learned.txt;
  this is a try only: build-q5b.sh reads the committed e8mon-learned.txt, which does not exist until the lead rules;
- the same learned_check on build/s02/q5/r1/planted-ii.txt (the candidate plus one line,
  `allow_attach e8mon_t /dev/name/local/_tracelog;`, stop-q5r.md's choice (ii)): a try only, never a record of rules.
Read only but for build/s02/q5/r1/; no QEMU, no network, no AI; stdlib only.
Usage (repository root): python3 -I -B docs/evidence/S-02/e8q5/candidate_copy.py
"""

import hashlib
import os
import subprocess
import sys

REV = "50d0713"
CAND = "docs/evidence/S-02/e8q5/candidate.txt"
OUTD = "build/s02/q5/r1"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def blob(path):
    p = subprocess.run(["/usr/bin/git", "cat-file", "blob", "%s:%s" % (REV, path)], stdin=subprocess.DEVNULL,
                       capture_output=True, env=ENV, timeout=60)
    return p.stdout if p.returncode == 0 else None


def main():
    me = open(os.path.realpath(__file__), "rb").read()
    print("candidate_copy: script sha256=%s; rev %s" % (sha(me), REV))
    cand = open(CAND, "rb").read()
    lab, typ, b5 = (blob("target/secpol/lab-policy.txt"), blob("docs/evidence/S-02/q5/e8mon-type.txt"),
                    blob("docs/evidence/S-02/q5/build-q5b.sh"))
    if not cand or lab is None or typ is None or b5 is None:
        print("candidate_copy=FAIL an input is missing or empty")
        return 1
    for n, b in (("candidate.txt", cand), ("lab-policy.txt", lab), ("e8mon-type.txt", typ), ("build-q5b.sh", b5)):
        print("input %s sha256=%s bytes=%d" % (n, sha(b), len(b)))
    cat = b'cat -- "$C/target/secpol/lab-policy.txt" "$C/docs/evidence/S-02/q5/e8mon-type.txt" ' \
          b'"$C/docs/evidence/S-02/q5/e8mon-learned.txt" > "$O/policy-copy.txt"'
    print("build-q5b.sh's cat line (lab, type, learned) found once: %s" % ("yes" if b5.count(cat) == 1 else "NO"))
    copy = lab + typ + cand
    os.makedirs(OUTD, exist_ok=True)
    labp, copyp = os.path.join(OUTD, "lab-policy.txt"), os.path.join(OUTD, "candidate-copy.txt")
    with open(labp, "wb") as f:
        f.write(lab)
    with open(copyp, "wb") as f:
        f.write(copy)
    print("candidate copy sha256=%s bytes=%d lines=%d (lab %d + type %d + candidate %d lines)" % (
        sha(copy), len(copy), copy.count(b"\n"), lab.count(b"\n"), typ.count(b"\n"), cand.count(b"\n")))
    print("$ /usr/bin/diff -u %s %s" % (labp, copyp))
    p = subprocess.run(["/usr/bin/diff", "-u", labp, copyp], stdin=subprocess.DEVNULL, capture_output=True, env=ENV,
                       timeout=60)
    for line in p.stdout.decode("ascii", "replace").splitlines():
        print("  " + line)
    print("  (exit %d)" % p.returncode)
    head, tail = b"lcheck=$(python3 -I -c '", b"' docs/evidence/S-02/q5/e8mon-learned.txt)"
    i, j = b5.find(head), b5.find(tail)
    ok_text = b5.count(head) == 1 and b5.count(tail) == 1 and 0 <= i < j
    print("learned_check text taken from build-q5b.sh at %s: %s" % (REV, "yes" if ok_text else "NO"))
    if not ok_text:
        print("candidate_copy=FAIL")
        return 1
    code = b5[i + len(head):j].decode("ascii")
    print("learned_check code sha256=%s bytes=%d" % (sha(code.encode()), len(code)))
    p = subprocess.run(["/usr/bin/python3", "-I", "-c", code, CAND], stdin=subprocess.DEVNULL, capture_output=True,
                       env=ENV, timeout=60)
    print("learned_check on candidate.txt (a try, not build-q5b.sh's run): %s (exit %d)" % (
        (p.stdout + p.stderr).decode("ascii", "replace").strip(), p.returncode))
    planted = os.path.join(OUTD, "planted-ii.txt")
    with open(planted, "wb") as f:
        f.write(cand + b"\n# ---- from the docs, not learned (secpolgen_t's minimum set, renamed): a try only\n"
                b"allow_attach e8mon_t /dev/name/local/_tracelog;\n")
    p = subprocess.run(["/usr/bin/python3", "-I", "-c", code, planted], stdin=subprocess.DEVNULL, capture_output=True,
                       env=ENV, timeout=60)
    print("learned_check on %s (candidate + one allow_attach line; a try): %s (exit %d)" % (
        planted, (p.stdout + p.stderr).decode("ascii", "replace").strip(), p.returncode))
    print("candidate_copy=DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
