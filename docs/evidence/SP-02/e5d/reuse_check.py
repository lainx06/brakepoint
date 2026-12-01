#!/usr/bin/env python3
"""SP-02 stop 1 (plan.md section 2.1, Q-P1 as NEXT 59 answered it): may stop Q4c's scratch image and build record
(~/s02-scratch/q4c, made by docs/evidence/S-02/q4c/build-q4c.sh at 5d4586b) be booted again for E5d, with no build?

Read only. stdlib only; git by its absolute path with an environment built for it, read commands only; no QEMU, no
network, no AI. The home folder is written as ~ in what it prints.

Usage (repository root):
  python3 -I -B docs/evidence/SP-02/e5d/reuse_check.py [--scratch DIR] [--head REV] [--tree DIR]
--scratch (default ~/s02-scratch/q4c), --head (default HEAD) and --tree (where the working-tree copies of the three
scripts are read; default the repository root) are for the seed tries on planted copies only: when any is given,
every line says TRY and the output is not a record.

Checks (plan.md section 2.1), each printed as reuse.<name>=PASS|FAIL with what it read; every check runs, none stops
the others:
  record   build-q4c.txt's SHA-256 is the one S-02/e5c/readcheck.txt (HEAD's blob) records as the build record's; its
           last line is build_q4c=OK; it has exactly one trial= line and it is trial=SAME, exactly one
           e5c_ktrace_rows= line and it is e5c_ktrace_rows=none, exactly one commit= line and it is the commit
           readcheck.txt records.
  image    the record's e5c_ifs, e5c_vmdk and e5c_disk files under the scratch folder, and records/
           clone-deploy-manifest.txt (the record's clone_manifest), each exist with the record's SHA-256 and size;
           data: the vmdk descriptor's extent lines (the file it names is e5c_disk's).
  since    `git diff --name-only <the record's commit> <head>` lists no path outside docs/ and CLAUDE.md (so no file a
           build reads, locks/host-tools.lock and locks/accel included, has changed since the image was built).
  scripts  S-02/q4c/e5-run-q4c.sh and S-02/scratch/e5c_gate.py are, at <head> and in the working tree, their blobs at
           dfc5464 with the SHA-256s readcheck.txt's tie lines record; S-02/scratch/e5_gate.py is, at <head> and in the
           working tree, its blob at 0c8112a, whose SHA-256 starts with readcheck.txt's tie prefix.
Last line: reuse=YES when all four pass; else reuse=NO <the failed checks> (stop 1 then comes to the lead as a build
proposal, with no block).
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys

GIT = "/usr/bin/git"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))))
GIT_ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_OPTIONAL_LOCKS": "0"}
READCHECK = "docs/evidence/S-02/e5c/readcheck.txt"
RECORD = "records/build-q4c.txt"
MANIFEST = "records/clone-deploy-manifest.txt"
RUN_SH = "docs/evidence/S-02/q4c/e5-run-q4c.sh"
E5C = "docs/evidence/S-02/scratch/e5c_gate.py"
E5 = "docs/evidence/S-02/scratch/e5_gate.py"
Q4C_REV = "dfc5464"
Q4A_REV = "0c8112a"


def git(*args):
    p = subprocess.run([GIT, "-C", ROOT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL,
                       capture_output=True, env=GIT_ENV, timeout=300)
    return p.returncode, p.stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def tilde(s):
    h = os.path.expanduser("~").rstrip("/")
    return s.replace(h, "~") if h.startswith("/") else s


def record_files(text):
    """{role: (path, sha256, bytes)} from the record's `file ROLE PATH sha256=H bytes=N` lines (the last one wins)."""
    files = {}
    for l in text.split("\n"):
        m = re.match(r"^file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)$", l)
        if m:
            files[m.group(1)] = (m.group(2), m.group(3), int(m.group(4)))
    return files


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--scratch", default=os.path.join(os.path.expanduser("~"), "s02-scratch", "q4c"))
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--tree", default=ROOT)
    a = ap.parse_args(argv)
    tried = (a.scratch != ap.get_default("scratch") or a.head != "HEAD" or a.tree != ROOT)
    mark = " (TRY: not a record)" if tried else ""

    def out(s):
        print(tilde(s) + mark)

    me = read(os.path.realpath(__file__))
    rc, o = git("rev-parse", "--verify", "HEAD^{commit}")
    head_real = o.decode().strip() if rc == 0 else None
    rc, o = git("rev-parse", "--verify", a.head + "^{commit}")
    head = o.decode().strip() if rc == 0 else None
    out("reuse_check: script sha256=%s; HEAD=%s; --head %s = %s; scratch %s; tree %s" % (
        sha(me), head_real, a.head, head, a.scratch, "the repository" if a.tree == ROOT else a.tree))
    failed = []

    def verdict(name, ok, what):
        out("reuse.%s=%s %s" % (name, "PASS" if ok else "FAIL", what))
        if not ok:
            failed.append(name)

    # ---- what S-02/e5c/readcheck.txt recorded (HEAD's blob)
    rc, rcb = git("cat-file", "blob", "HEAD:" + READCHECK)
    rct = rcb.decode("utf-8", "replace") if rc == 0 else ""
    m = re.search(r"^readcheck\.build=PASS the build record's sha256 ([0-9a-f]{64});", rct, re.M)
    want_record = m.group(1) if m else None
    m = re.search(r"^readcheck\.build_commit=PASS the record's commit= line: \['commit=([0-9a-f]{40})'\]$", rct, re.M)
    want_commit = m.group(1) if m else None
    want_tie = {}
    for key, path in (("tie_e5_run_q4c_sh", RUN_SH), ("tie_e5c_gate_py", E5C)):
        m = re.search(r"^readcheck\.%s=PASS %s at %s sha256=([0-9a-f]{64}) " % (key, re.escape(path), Q4C_REV), rct,
                      re.M)
        want_tie[path] = m.group(1) if m else None
    m = re.search(r"^readcheck\.tie_e5_gate_py=PASS scratch/e5_gate\.py at %s, at %s \(([0-9a-f]{16})\) and in the "
                  r"working tree: the same bytes$" % (Q4C_REV, Q4A_REV), rct, re.M)
    want_e5_prefix = m.group(1) if m else None
    out("reuse: readcheck.txt at HEAD: %s; record sha256=%s; commit=%s; e5-run-q4c.sh=%s; e5c_gate.py=%s; "
        "e5_gate.py prefix=%s" % ("read" if rc == 0 else "MISSING", want_record, want_commit, want_tie[RUN_SH],
                                  want_tie[E5C], want_e5_prefix))

    # ---- (1) the record
    rec = read(os.path.join(a.scratch, RECORD))
    rtext = rec.decode("utf-8", "replace") if rec else ""
    lines = rtext.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    trial = [l for l in lines if l.startswith("trial=")]
    rows = [l for l in lines if l.startswith("e5c_ktrace_rows=")]
    commit = [l for l in lines if l.startswith("commit=")]
    parts = [
        ("sha256", rec is not None and want_record is not None and sha(rec) == want_record,
         "%s (readcheck: %s)" % (sha(rec) if rec is not None else "no file", want_record)),
        ("last_line", bool(lines) and lines[-1] == "build_q4c=OK", repr(lines[-1] if lines else None)),
        ("trial", trial == ["trial=SAME"], str(trial)),
        ("ktrace_rows", rows == ["e5c_ktrace_rows=none"], str(rows)),
        ("commit", want_commit is not None and commit == ["commit=" + want_commit], str(commit)),
    ]
    verdict("record", all(p[1] for p in parts), "%s: %s" % (
        os.path.join(a.scratch, RECORD), "; ".join("%s %s %s" % (n, "ok" if ok else "WRONG", w) for n, ok, w in parts)))

    # ---- (2) the image files and the clone's manifest
    bfiles = record_files(rtext)
    items = [(role, bfiles.get(role)) for role in ("e5c_ifs", "e5c_vmdk", "e5c_disk")]
    cm = bfiles.get("clone_manifest")
    items.append(("clone_manifest", (MANIFEST, cm[1], cm[2]) if cm else None))
    got = []
    for role, v in items:
        if v is None:
            got.append((role, False, "the record has no file line for it"))
            continue
        path = os.path.join(a.scratch, v[0])
        b = read(path)
        ok = b is not None and sha(b) == v[1] and len(b) == v[2]
        got.append((role, ok, "%s sha256=%s bytes=%s (record: %s %d)" % (
            v[0], sha(b)[:16] if b is not None else "no file", len(b) if b is not None else "-", v[1][:16], v[2])))
    verdict("image", all(x[1] for x in got), "; ".join("%s %s %s" % (r, "ok" if ok else "WRONG", w)
                                                       for r, ok, w in got))
    vm = read(os.path.join(a.scratch, bfiles["e5c_vmdk"][0])) if "e5c_vmdk" in bfiles else None
    ext = [l for l in (vm or b"").decode("latin-1").split("\n") if re.match(r"^(RW|RDONLY|NOACCESS) ", l)]
    out("reuse: data: the vmdk's extent lines %s; e5c_disk is %s" % (ext, bfiles.get("e5c_disk", ("none",))[0]))

    # ---- (3) nothing a build reads has changed since the record's commit
    base = commit[0][len("commit="):] if len(commit) == 1 else want_commit
    rc, o = git("diff", "--name-only", "%s" % base, head or a.head) if base else (1, b"")
    names = [n for n in o.decode("utf-8", "replace").split("\n") if n] if rc == 0 else []
    outside = [n for n in names if not (n.startswith("docs/") or n == "CLAUDE.md")]
    verdict("since", rc == 0 and base is not None and not outside, "$ git diff --name-only %s %s (exit %d): %d paths, "
            "%d under docs/, %d CLAUDE.md, outside them %d%s" % (
                base, a.head, rc, len(names), sum(1 for n in names if n.startswith("docs/")),
                names.count("CLAUDE.md"), len(outside), "" if not outside else " " + str(outside[:10])))

    # ---- (4) the run script and the readout's two files
    rc, e5blob = git("cat-file", "blob", "%s:%s" % (Q4A_REV, E5))
    e5want = sha(e5blob) if rc == 0 else None
    wants = [(RUN_SH, Q4C_REV, want_tie[RUN_SH]), (E5C, Q4C_REV, want_tie[E5C]), (E5, Q4A_REV, e5want)]
    res = []
    for path, rev, want in wants:
        rc, b = git("cat-file", "blob", "%s:%s" % (rev, path))
        at_rev = sha(b) if rc == 0 else None
        rc, b = git("cat-file", "blob", "%s:%s" % (head or a.head, path))
        at_head = sha(b) if rc == 0 else None
        w = read(os.path.join(a.tree, path))
        in_tree = sha(w) if w is not None else None
        ok = want is not None and at_rev == want and at_head == want and in_tree == want
        if path == E5:
            ok = ok and want_e5_prefix is not None and want.startswith(want_e5_prefix)
        res.append((path, ok, "at %s %s, at head %s, tree %s (want %s)" % (
            rev, (at_rev or "absent")[:16], (at_head or "absent")[:16], (in_tree or "absent")[:16],
            (want or "unknown")[:16])))
    verdict("scripts", all(x[1] for x in res), "; ".join("%s %s %s" % (os.path.basename(p), "ok" if ok else "WRONG", w)
                                                         for p, ok, w in res))

    print(tilde("reuse=YES (no build step, no new image)" if not failed else "reuse=NO %s (stop 1 comes to the lead as "
                "a build proposal, with no block)" % " ".join(failed)) + mark)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
