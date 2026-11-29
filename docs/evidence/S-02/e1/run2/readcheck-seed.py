#!/usr/bin/env python3
"""throwaway, not product code (S-02 E1, R186). NEXT 47 step 1: the seed try of run2/readcheck.py.

Each case loads readcheck.py from its own file, changes one expected value (or points it at a planted copy of the
build record under build/s02/e1run2/seed/, never the owner's file), runs its main() and wants readcheck=FAIL with
exactly the named checks FAILing and every other check PASS. Case S0 changes nothing and wants readcheck=PASS. So each
check the script adds to e1/readcheck.py's (sections 0, 4 and 5, and log_execs and run_build) is shown able to fail
on its own. Read only but for build/s02/e1run2/seed/; no QEMU, no network, no AI; stdlib only. Prints one line per
case and seed=PASS or seed=FAIL last.
Usage (repository root): python3 -I -B docs/evidence/S-02/e1/run2/readcheck-seed.py
"""

import contextlib
import hashlib
import importlib.util
import io
import os
import re
import sys

HERE = "docs/evidence/S-02/e1/run2/readcheck.py"
SEED = "build/s02/e1run2/seed"
FIRST_BUILD_SHA = "50f2f7f10c4385e6852d2eb509e411911af733ddc7ec7bc1b8603b279e37100e"
FIRST_COMMIT = "bf800d20c26edeb8232a1d67b67dbef1c969122b"


def load():
    spec = importlib.util.spec_from_file_location("readcheck_seed_copy", HERE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.results = []
    return m


def plant(name, edit):
    """A copy of the owner's build record with one edit, under SEED; returns its path."""
    with open(load().BUILD, "rb") as f:
        b = f.read()
    nb = edit(b)
    assert nb != b, name
    p = os.path.join(SEED, name)
    with open(p, "xb") as f:
        f.write(nb)
    return p


def p_trial(b):
    assert b.count(b"\ntrial=SAME\n") == 1
    return b.replace(b"\ntrial=SAME\n", b"\ntrial=DIFFERS\n")


def p_last(b):
    return b + b"x\n"


def p_commit(b):
    m = re.search(rb"\ncommit=[0-9a-f]{40}\n", b)
    return b[:m.end()] + b"commit=" + FIRST_COMMIT.encode() + b"\n" + b[m.end():]


def p_bytes(b):
    old = b"/e1_autorun.sh sha256=04f554143177dff290427868752da1c2618020650d929714b5dc225c2a18c2ba bytes=2045\n"
    assert b.count(old) == 1
    return b.replace(old, old.replace(b"bytes=2045", b"bytes=2046"))


def p_path(b):
    old = b"\nfile e1_cli_src clone/docs/evidence/S-02/scratch/e1_cli.c sha256="
    assert b.count(old) == 1
    return b.replace(old, old.replace(b"/e1_cli.c ", b"/e1_cli.c.x "))


def cases():
    yield "S0", "nothing changed", lambda m: None, set()
    yield "S1", "e1_srv_src tied to 88fa041 (the first run's source)", \
        lambda m: m.TIES.__setitem__(0, (m.TIES[0][0], m.TIES[0][1], "88fa041", m.TIES[0][3])), {"tie_e1_srv_src"}
    yield "S2", "e1_cli_src wants e1_srv.c's SHA-256", \
        lambda m: m.TIES.__setitem__(1, m.TIES[1][:3] + (m.TIES[0][3],)), {"tie_e1_cli_src"}
    yield "S3", "a planted record whose e1_autorun_src line says bytes=2046", \
        lambda m: setattr(m, "BUILD", plant("bytes.txt", p_bytes)), {"build", "tie_e1_autorun_src"}
    yield "S4", "the build record's SHA-256 is the first run's", \
        lambda m: setattr(m, "BUILD_SHA", FIRST_BUILD_SHA), {"build", "run_build"}
    yield "S5", "the record's commit is the first build's", \
        lambda m: setattr(m, "BUILD_COMMIT", FIRST_COMMIT), {"build_commit", "tie_e1_srv_src"}
    yield "S6", "the owner's exec count is the first run's 135", \
        lambda m: setattr(m, "OWNER_EXECS", "execs checked: 135;"), {"log_execs"}
    yield "S7", "the owner's serial_bytes is the first run's", \
        lambda m: m.OWNER_E1_RUN.__setitem__("serial_bytes", "303905"), {"e1run"}
    yield "S8", "the run folder's prefix is the first run's", \
        lambda m: setattr(m, "NEW_PREFIX", "~/s02-scratch/runs/e1-20261128T221125Z/"), {"worddiff"}
    yield "S9", "the kept files compared with each other's committed copy", \
        lambda m: setattr(m, "KEPT", [(m.KEPT[0][0], m.KEPT[1][1]), (m.KEPT[1][0], m.KEPT[0][1])]), {"kept"}
    yield "S10", "a planted record with trial=DIFFERS", \
        lambda m: setattr(m, "BUILD", plant("trial.txt", p_trial)), {"build", "build_trial"}
    yield "S11", "a planted record with a line after build_q1=OK", \
        lambda m: setattr(m, "BUILD", plant("last.txt", p_last)), {"build", "build_last"}
    yield "S12", "a planted record with a second commit= line", \
        lambda m: setattr(m, "BUILD", plant("commit.txt", p_commit)), {"build", "build_commit"}
    yield "S13", "a planted record whose e1_cli_src line names another path", \
        lambda m: setattr(m, "BUILD", plant("path.txt", p_path)), {"build", "tie_e1_cli_src"}


def main():
    me = open(os.path.realpath(__file__), "rb").read()
    rc_me = open(HERE, "rb").read()
    print("seed: script sha256=%s; readcheck.py sha256=%s" % (hashlib.sha256(me).hexdigest(),
                                                             hashlib.sha256(rc_me).hexdigest()))
    if os.path.exists(SEED):
        print("seed: STOPPED: %s exists (refusing to reuse planted files)" % SEED)
        return 1
    os.makedirs(SEED)
    oks = []
    for tag, what, change, want in cases():
        m = load()
        change(m)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = m.main()
        out = buf.getvalue().split("\n")
        res = [re.match(r"^readcheck\.(\w+)=(PASS|FAIL) ", l) for l in out]
        res = [(x.group(1), x.group(2)) for x in res if x]
        failed = {n for n, v in res if v == "FAIL"}
        last = [l for l in out if re.match(r"^readcheck=(PASS|FAIL) ", l)]
        wv = "FAIL" if want else "PASS"
        ok = failed == want and len(last) == 1 and last[0].startswith("readcheck=%s " % wv) and rc == (
            1 if want else 0) and len(res) == 22
        oks.append(ok)
        print("seed.%s=%s %s: wants %s with %s; got %s, FAIL %s, %d check lines, exit %d" % (
            tag, "PASS" if ok else "FAIL", what, wv, sorted(want) or "none", last[0].split()[0] if last else "no line",
            sorted(failed) or "none", len(res), rc))
    v = "PASS" if all(oks) else "FAIL"
    print("seed=%s (%d cases)" % (v, len(oks)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
