#!/usr/bin/env python3
"""throwaway, not product code (S-02 close, NEXT 57 step 3; card A1, plan.md section 2.1's last item).

A1: "The lead approved every pass condition before its experiment ran (the plan ruling's commit precedes each run's)."
For each record of an experiment's verdict (and E5's data-only part (c)) this prints and checks, from git and the
committed records only:
 1. the record names its readout's commit (`rev=<full hash>`) and says the readout was that commit's blob
    (`at_rev=same` or `script_at_rev=same`); where the record prints the readout's SHA-256, it is the blob's;
 2. the plan ruling's commit 1ae93cd (R299, the pass conditions approved as written) is an ancestor of the readout's
    commit, and every approving commit and the readout's commit are ancestors of HEAD;
 3. the first run the record judges started after every approving commit and after the readout's commit (commit
    times from git's committer date; run starts from the record's own header for the host experiments, else the
    earliest start_utc= of the committed run.txt files the record's folder holds).
Prints one line per check and a1_close=PASS or a1_close=FAIL last.
--seed s1|s2|s3 (a try of the checks, never a record): s1 gives E4's row a wrong readout commit name in its
record (only E4's readout check should fail), s2 takes HEAD as the plan ruling (only the order checks of rows
whose readout commit HEAD does not precede, that is every row's, should fail), s3 adds HEAD as an approving
commit of E4 (only E4's before_run check should fail). Read only; no QEMU, no network, no AI; stdlib
only; git by its absolute path with an environment built for it, stdin from /dev/null.
Usage (repository root): python3 -I -B docs/evidence/S-02/a1_close.py
"""

import datetime
import glob
import hashlib
import os
import re
import subprocess
import sys

E = "docs/evidence/S-02/"
PLAN_RULING = "1ae93cd"
# (row, readout script, readout commit, approving commits with their rulings, record, run source)
ROWS = [
    ("E4", "scratch/e4_records.py", "d2e41d9", [("1ae93cd", "R299")], "e4/records.txt", "header"),
    ("E6", "scratch/e6_readout.py", "d2e41d9", [("1ae93cd", "R299")], "e6/readout.txt", "header"),
    ("E2.h", "scratch/e2h_rows.py", "d2e41d9", [("1ae93cd", "R299")], "e2/e2h.txt", "header"),
    ("E7", "scratch/e7_join.py", "d2e41d9", [("1ae93cd", "R299"), ("4f783de", "R300")], "e7/join.txt", "header"),
    ("E1 run 1", "scratch/e1_readout.py", "88fa041", [("1ae93cd", "R299"), ("aa37e32", "R301")],
     "e1/readout.txt", "e1/records"),
    ("E1 run 2", "scratch/e1_readout.py", "88fa041", [("1ae93cd", "R299"), ("aa37e32", "R301"),
                                                     ("46591ec", "R309")], "e1/run2/readout.txt", "e1/run2/records"),
    ("E2.q", "scratch/e2q_readout.py", "33cc52d", [("1ae93cd", "R299"), ("1df0bfd", "R308")],
     "e2/readout-q.txt", "e2/records-q"),
    ("E8 first record", "scratch/e8_readout.py", "ebde21b", [("1ae93cd", "R299"), ("46f87e3", "R311")],
     "e8/readout.txt", "e8/records"),
    ("E8 block B", "scratch/e8q5_readout.py", "50d0713", [("1ae93cd", "R299"), ("46f87e3", "R311"),
                                                          ("7a40a64", "R321"), ("ec84d47", "R322")],
     "e8q5/readout.txt", "e8q5/records-q5b"),
    ("E5 (a)", "scratch/e5_gate.py", "0c8112a", [("1ae93cd", "R299"), ("ec73e61", "R314")],
     "e5/readout-a.txt", "e5/records-a"),
    ("E5 (b)", "scratch/e5b_gate.py", "66ade0a", [("1ae93cd", "R299"), ("3c3a37f", "R319")],
     "e5b/readout.txt", "e5b/records"),
    ("E5 (c), data only", "scratch/e5c_gate.py", "dfc5464", [("1ae93cd", "R299"), ("5d4586b", "R320")],
     "e5c/readout.txt", "e5c/records"),
]
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
results = []


def git(*args):
    p = subprocess.run(["/usr/bin/git"] + list(args), stdin=subprocess.DEVNULL, capture_output=True, env=ENV,
                       timeout=120)
    return p.returncode, p.stdout


def full(rev):
    rc, out = git("rev-parse", "--verify", rev + "^{commit}")
    return out.decode().strip() if rc == 0 else None


def ctime(rev):
    rc, out = git("log", "-1", "--format=%cI", rev)
    if rc != 0:
        return None
    return datetime.datetime.fromisoformat(out.decode().strip()).astimezone(datetime.timezone.utc)


def ancestor(a, b):
    return git("merge-base", "--is-ancestor", a, b)[0] == 0


def utc(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def check(name, ok, detail):
    results.append(ok)
    print("a1.%s=%s %s" % (name, "PASS" if ok else "FAIL", detail))


def fmt(d):
    return d.strftime("%Y-%m-%dT%H:%M:%SZ") if d else "none"


def main(argv):
    global PLAN_RULING
    me = open(os.path.realpath(__file__), "rb").read()
    print("a1_close: script sha256=%s" % hashlib.sha256(me).hexdigest())
    seed = argv[1] if len(argv) == 2 and argv[0] == "--seed" and argv[1] in ("s1", "s2", "s3") else None
    if argv and seed is None:
        print("a1_close: usage: a1_close.py [--seed s1|s2|s3]")
        return 2
    if seed:
        print("a1_close: SEED %s (a try of the checks, never a record)" % seed)
        if seed == "s2":
            PLAN_RULING = "HEAD"
        if seed == "s3":
            ROWS[0] = ROWS[0][:3] + (ROWS[0][3] + [("HEAD", "seed")],) + ROWS[0][4:]
    rc, head = git("rev-parse", "HEAD")
    print("a1_close: HEAD %s; the plan ruling %s (R299) at %s" % (head.decode().strip(), full(PLAN_RULING),
                                                                   fmt(ctime(PLAN_RULING))))
    for row, script, rev, approvals, record, runs in ROWS:
        tag = re.sub(r"[^a-z0-9]+", "_", row.lower()).strip("_")
        print("== %s: readout %s at %s; record %s" % (row, script, rev, record))
        rfull = full(rev)
        text = open(E + record, encoding="utf-8", errors="replace").read()
        if seed == "s1" and row == "E4":
            text = text.replace("rev=%s" % rfull, "rev=%s" % ("0" * 40), 1)
        head_lines = "\n".join(text.split("\n")[:6])
        rc, b = git("cat-file", "blob", "%s:%s%s" % (rev, E, script))
        bsha = hashlib.sha256(b).hexdigest() if rc == 0 else None
        printed = re.findall(r"(?:script_sha256=|%s sha256=)([0-9a-f]{64})" % re.escape(os.path.basename(script)),
                             head_lines)
        names = ("rev=%s" % rfull) in head_lines if rfull else False
        same = bool(re.search(r"(^|\s)(script_)?at_rev=same(\s|$)", head_lines))
        ok = names and same and bsha is not None and all(p == bsha for p in printed)
        check("%s.readout" % tag, ok, "the record names rev=%s: %s; at_rev=same: %s; the blob's sha256 %s; the "
              "record prints %s" % (rfull, "yes" if names else "no", "yes" if same else "no", bsha,
                                    printed or "no sha256 of it"))
        anc = ancestor(PLAN_RULING, rev) and ancestor(rev, "HEAD") and all(ancestor(c, "HEAD") for c, _ in approvals)
        check("%s.order" % tag, anc, "%s is an ancestor of %s; %s and %s are ancestors of HEAD: %s" % (
            PLAN_RULING, rev, rev, " ".join(c for c, _ in approvals), "yes" if anc else "no"))
        if runs == "header":
            m = re.search(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)\)", text.split("\n")[0])
            starts = [utc(m.group(1))] if m else []
            src = "the record's first line"
        else:
            starts = []
            files = sorted(glob.glob(E + runs + "/run.txt") + glob.glob(E + runs + "/*/run.txt"))
            for f in files:
                for line in open(f, encoding="utf-8", errors="replace").read().split("\n"):
                    if line.startswith("start_utc="):
                        starts.append(utc(line[len("start_utc="):]))
            src = "start_utc= of %d committed run.txt file(s) under %s" % (len(files), runs)
        first = min(starts) if starts else None
        times = [(c, r, ctime(c)) for c, r in approvals] + [(rev, "readout", ctime(rev))]
        for c, r, t in times:
            print("  %s (%s) committed %s" % (c, r, fmt(t)))
        ok = first is not None and all(t is not None and t < first for _, _, t in times)
        check("%s.before_run" % tag, ok, "first run started %s (%s); every commit above is earlier: %s" % (
            fmt(first), src, "yes" if ok else "no"))
    v = "PASS" if all(results) else "FAIL"
    print("a1_close=%s (%d checks, %d rows)" % (v, len(results), len(ROWS)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
