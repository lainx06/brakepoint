#!/usr/bin/env python3
"""T-13a (docs/evidence/T-12c/suite_summary.py with T-13a's paths; T-12c: docs/evidence/T-12/suite_summary.py; before that docs/evidence/T-11b/suite_summary.py
with T-12's paths; before that docs/evidence/T-11/suite_summary.py):
the summary of one suite.sh run, from its records
(never from memory: CLAUDE.md, counts from a listing).

    python3 -I -B docs/evidence/T-13a/suite_summary.py NAME

Reads build/t13a/suite-NAME-{host,hero,times}.txt and build/t13a/NAME-files.sha256 and prints: the times line; the
R311 and R305 lines; the hash check's result; host-test's runner lines (every "Ran N tests", "OK"/"FAILED (...)",
"host-test...: PASS/FAIL (...)" and the exit line); the names of tests whose result line is FAIL or ERROR; hero-test's
lines; for each record, whether it holds an absolute path under the home, temporary or Windows-mount folders or the
login name as a word (such a record is left uncommitted, plan.md section 11); and the sha256 of each record and of the
hash list. Last line: SUITE=PASS when both exit lines are 0, the hash check printed rc=0 with every file OK and the
kernel log had 0 fault lines; else SUITE=FAIL. Writes nothing. Exit 0 PASS, 1 FAIL, 2 a record is missing."""

import hashlib
import os
import pwd
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
B = os.path.join(REPO, "build", "t13a")
ROOTS = ("/" + "home" + "/", "/" + "tmp" + "/", "/" + "mnt" + "/")   # spelled in parts (R220)


def main(argv):
    if len(argv) != 1 or not re.match(r"^[a-z0-9][a-z0-9-]{0,20}$", argv[0]):
        print(__doc__, file=sys.stderr)
        return 2
    n = argv[0]
    names = ["suite-%s-host.txt" % n, "suite-%s-hero.txt" % n, "suite-%s-times.txt" % n, "%s-files.sha256" % n]
    text = {}
    for f in names:
        p = os.path.join(B, f)
        if not os.path.isfile(p) or os.path.getsize(p) == 0:
            print("suite_summary: missing or empty: build/t13a/%s" % f)
            return 2
        with open(p, "rb") as fh:
            text[f] = fh.read()
    host, hero, times = (text[f].decode("utf-8", "replace").split("\n") for f in names[:3])
    login = pwd.getpwuid(os.getuid()).pw_name
    print("suite run %s: %s" % (n, times[0]))
    ok = True
    for ln in times[1:]:
        if ln.startswith(("r311:", "r305:", "check rc=", "make on PATH")):
            print("  " + ln)
    bad_files = [ln for ln in times if re.match(r"^\S+: (FAILED|FAILED open or read)$", ln)]
    good_files = [ln for ln in times if re.match(r"^\S+: OK$", ln)]
    print("  hash list: %d files OK, %d not" % (len(good_files), len(bad_files)))
    ok = ok and "check rc=0" in times and not bad_files and len(good_files) > 0
    k = [ln for ln in times if ln.startswith("r305: kernel log lines")]
    ok = ok and len(k) == 1 and k[0].endswith(": 0")
    for ln in host:
        if re.match(r"^(Ran [0-9]+ tests|OK$|OK \(|FAILED \(|host-test.*: (PASS|FAIL)|host-test exit=)", ln):
            print("  host: " + ln)
    failing = [ln for ln in host if re.search(r" \.\.\. (FAIL|ERROR)$", ln)]
    print("  host: result lines ending FAIL or ERROR: %d" % len(failing))
    for ln in failing:
        print("    " + ln)
    for ln in hero:
        if ln.startswith("hero-test"):
            print("  hero: " + ln)
    ok = ok and "host-test exit=0" in host and "hero-test exit=0" in hero and not failing
    for f in names:
        t = text[f].decode("utf-8", "replace")
        absn = sum(1 for ln in t.split("\n") if any(r in ln for r in ROOTS))
        logn = len(re.findall(r"\b%s\b" % re.escape(login), t))
        print("  %s  %s  absolute-path lines %d, login-name words %d" % (
            hashlib.sha256(text[f]).hexdigest(), f, absn, logn))
    print("SUITE=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
