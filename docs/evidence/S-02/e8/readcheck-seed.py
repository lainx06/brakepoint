#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, R186). NEXT 49 step 1: the seed try of e8/readcheck.py.

Each case loads readcheck.py from its own file, changes one expected value (or points it at a planted copy of one of
its inputs under build/s02/e8/seed/, never the owner's file), runs its main() and wants readcheck=FAIL with exactly
the named checks FAILing and every other check PASS (37 check lines in every case). Case S0 changes nothing and wants
readcheck=PASS. So each check of readcheck.py is shown able to fail on its own (CLAUDE.md, T-01 M5). A planted copy
changes only text that holds no shadow field (R312): the nofield2 check is made to fail by a missing script, not by a
planted field 2; nofield2.py's own seed is q3b/nofield2-seed.txt (R313). Read only but for build/s02/e8/seed/; no
QEMU, no network, no AI; stdlib only. Prints one line per case and seed=PASS or seed=FAIL last.
Usage (repository root): python3 -I -B docs/evidence/S-02/e8/readcheck-seed.py
"""

import contextlib
import hashlib
import importlib.util
import io
import os
import re
import shutil
import sys

HERE = "docs/evidence/S-02/e8/readcheck.py"
SEED = "build/s02/e8/seed"
CHECKS = 37
FIRST_COMMIT = "46f87e32b5e16196e7ed1225f8da9d4744bacf81"   # the first E8 build's (R312)
FIRST_SCRIPT = "24e6a77911f9dd55bc94efc9db7c29faeb85d47c82a73d1eaf5e1ce6861baead"   # build-q3.sh before R312
FIRST_RECORD = "37c2d88b8c03207e3b4efa6e42a7d8f5c6279a9d9d09bbde7ab041db83abbcc2"
E1_RUN_SH = "baa7b821"


def load():
    spec = importlib.util.spec_from_file_location("readcheck_seed_copy", HERE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.results = []
    return m


def plant(src, name, edit):
    """A copy of src with one edit, under SEED; returns its path."""
    with open(src, "rb") as f:
        b = f.read()
    nb = edit(b)
    assert nb != b, name
    p = os.path.join(SEED, name)
    with open(p, "xb") as f:
        f.write(nb)
    return p


def once(old, new):
    def edit(b):
        assert b.count(old) == 1, old
        return b.replace(old, new)
    return edit


def p_last(b):
    return b + b"x\n"


def plant_build(m, name, edit):
    m.BUILD = plant(m.BUILD, name, edit)


def plant_log(m, name, edit):
    m.LOG = plant(m.LOG, name, edit)


def plant_listing(m):
    """A copy of build-q3-logs/ whose e8b listing has a Checksums: line added."""
    d = os.path.join(SEED, "logs")
    os.mkdir(d)
    for n in m.LISTINGS:
        shutil.copyfile(os.path.join(m.LOGS, "dumpifs-list-%s.txt" % n), os.path.join(d, "dumpifs-list-%s.txt" % n))
    with open(os.path.join(d, "dumpifs-list-e8b.txt"), "ab") as f:
        f.write(b"Checksums: planted by the seed try\n")
    m.LOGS = d


def plant_run_e8a(m):
    """A copy of e8a's run folder (its five inputs) whose run.txt has one more character in its qemu_line= value."""
    d = os.path.join(SEED, "run-e8a")
    os.mkdir(d)
    src = m.rundir("e8a")
    for f in ("ref-qemu.txt", "qemu-line.txt", "qemu-word-diff.txt", "serial.log"):
        shutil.copyfile(os.path.join(src, f), os.path.join(d, f))
    with open(os.path.join(src, "run.txt"), "rb") as f:
        b = f.read()
    m2 = re.search(rb"\nqemu_line=[^\n]*", b)
    with open(os.path.join(d, "run.txt"), "xb") as f:
        f.write(b[:m2.end()] + b"x" + b[m2.end():])
    old = m.rundir
    m.rundir = lambda x: d if x == "e8a" else old(x)


def cases():
    yield "S0", "nothing changed", lambda m: None, set()
    yield "S1", "the record's commit is the first E8 build's (46f87e3)", \
        lambda m: setattr(m, "BUILD_COMMIT", FIRST_COMMIT), {"build_commit", "build_script"}
    yield "S2", "build-q3.sh's wanted SHA-256 is the script before R312", \
        lambda m: setattr(m, "BUILD_SCRIPT", FIRST_SCRIPT), {"build_script"}
    yield "S3", "the build record's SHA-256 is the first E8 build's", \
        lambda m: setattr(m, "BUILD_SHA", FIRST_RECORD), {"build", "run_build_e8a", "run_build_e8b"}
    yield "S4", "a planted record with trial=DIFFERS", \
        lambda m: plant_build(m, "trial.txt", once(b"\ntrial=SAME\n", b"\ntrial=DIFFERS\n")), {"build", "build_trial"}
    yield "S5", "a planted record with a line after build_q3=OK", \
        lambda m: plant_build(m, "last.txt", p_last), {"build", "build_last"}
    yield "S6", "a planted record with a second commit= line", \
        lambda m: plant_build(m, "commit.txt", once(b"\ncommit=%s\n" % m.BUILD_COMMIT.encode(), b"\ncommit=%s\ncommit=%s\n"
                                                   % (m.BUILD_COMMIT.encode(), FIRST_COMMIT.encode()))), \
        {"build", "build_commit"}
    yield "S7", "the owner's exec count is 1000", \
        lambda m: m.OWNER_EXECS.__setitem__(0, "execs checked: 1000;"), {"log_execs"}
    yield "S8", "the owner's traced QEMU programs are 3", \
        lambda m: m.OWNER_EXECS.__setitem__(1, "pinned QEMU programs traced (locks/host-tools.lock): 3;"), {"log_execs"}
    yield "S9", "the owner's summary says e8b exit=1", \
        lambda m: setattr(m, "OWNER_SUMMARY", m.OWNER_SUMMARY.replace("e8b exit=0", "e8b exit=1")), {"log_summary"}
    yield "S10", "a planted log with block exit=1", \
        lambda m: plant_log(m, "log-exit.log", once(b"\nrun-block: block exit=0\n", b"\nrun-block: block exit=1\n")), \
        {"log"}
    yield "S11", "a planted log whose e8a word diff has one more space", \
        lambda m: plant_log(m, "log-wd.log", once(b"-accel tcg -cpu max -drive [-file=build/run/lab-20261119T173829Z/image"
                                                  b"/output/disk-qemu.vmdk\\,format=vmdk\\,if=ide\\,id=drv0\\,snapshot=on-]"
                                                  b"{+file=~/s02-scratch/q3/runs/e8a-",
                                                  b"-accel tcg -cpu max  -drive [-file=build/run/lab-20261119T173829Z/image"
                                                  b"/output/disk-qemu.vmdk\\,format=vmdk\\,if=ide\\,id=drv0\\,snapshot=on-]"
                                                  b"{+file=~/s02-scratch/q3/runs/e8a-")), \
        {"worddiff_file_e8a"}
    yield "S12", "a planted block file with one byte more", \
        lambda m: setattr(m, "BLOCK_COPY", plant(m.BLOCK_COPY, "block.sh", p_last)), {"block_file"}
    yield "S13", "the owner's e8a serial_bytes is one more", \
        lambda m: m.OWNER_RUN["e8a"].__setitem__("serial_bytes", "18050538"), {"run_e8a", "serial_e8a"}
    yield "S14", "the owner's e8b serial_sha256 is e8a's", \
        lambda m: m.OWNER_RUN["e8b"].__setitem__("serial_sha256", m.OWNER_RUN["e8a"]["serial_sha256"]), \
        {"run_e8b", "serial_e8b"}
    yield "S15", "e8a's run folder prefix is e8b's", \
        lambda m: m.NEW_PREFIX.__setitem__("e8a", m.NEW_PREFIX["e8b"]), {"worddiff_e8a"}
    yield "S16", "the lab's prefix is another run's", \
        lambda m: setattr(m, "OLD_PREFIX", "build/run/lab-20261119T173830Z/"), {"worddiff_e8a", "worddiff_e8b"}
    yield "S17", "a planted e8a run folder whose run.txt qemu_line= has one more character", \
        lambda m: plant_run_e8a(m), {"qemu_line_e8a"}
    yield "S18", "e8-run.sh's wanted SHA-256 is another", \
        lambda m: setattr(m, "E8_RUN_SH", E1_RUN_SH + m.E8_RUN_SH[8:]), {"run_sh_e8a", "run_sh_e8b"}
    yield "S19", "a planted record whose trial_ifs_checksums line names a line", \
        lambda m: plant_build(m, "cks.txt", once(b"\ntrial_ifs_checksums clone=[] trial=[] ",
                                                 b"\ntrial_ifs_checksums clone=[Checksums: x] trial=[] ")), \
        {"build", "checksums_record"}
    yield "S20", "a planted listing folder whose e8b listing has a Checksums: line", \
        lambda m: plant_listing(m), {"checksums_e8b"}
    yield "S21", "e8_monitor_src wants e8_lab_test.c's SHA-256", \
        lambda m: m.TIES.__setitem__(0, m.TIES[0][:2] + (m.TIES[1][2],)), {"tie_e8_monitor_src"}
    yield "S22", "a planted record whose e8_autorun_src line says one byte more", \
        lambda m: plant_build(m, "bytes.txt", once(b"/e8_autorun.sh sha256=917e0847abcf41e8521534ea74d17646f4bd6f8f71de9d"
                                                   b"2955f46784978d5029 bytes=4922\n",
                                                   b"/e8_autorun.sh sha256=917e0847abcf41e8521534ea74d17646f4bd6f8f71de9d"
                                                   b"2955f46784978d5029 bytes=4923\n")), \
        {"build", "tie_e8_autorun_src"}
    yield "S23", "a planted record whose e8_lab_test_src line names another path", \
        lambda m: plant_build(m, "path.txt", once(b"\nfile e8_lab_test_src clone/docs/evidence/S-02/scratch/e8_lab_test.c ",
                                                  b"\nfile e8_lab_test_src clone/docs/evidence/S-02/scratch/e8_lab_test.c.x ")), \
        {"build", "tie_e8_lab_test_src"}
    yield "S24", "the ties are to 88fa041 (before E8's files)", \
        lambda m: setattr(m, "TIE_REV", "88fa041"), {"tie_e8_monitor_src", "tie_e8_lab_test_src", "tie_e8_autorun_src"}
    yield "S25", "a planted record whose trial_shadow line says guard2=FAIL", \
        lambda m: plant_build(m, "guard2.txt", once(b"\ntrial_shadow=ok guard1=ok guard2=ok guard3=ok ",
                                                    b"\ntrial_shadow=ok guard1=ok guard2=FAIL guard3=ok ")), \
        {"build", "shadow_record"}
    yield "S26", "the wanted users are one user", \
        lambda m: m.SHADOW_PARTS.__setitem__(1, "users clone=[rootish] trial=[rootish]"), {"shadow_record"}
    yield "S27", "a planted record whose trial_shadow line leaves out 2 lines", \
        lambda m: plant_build(m, "out.txt", once(b" lines_left_out clone=1 trial=1 (R312", b" lines_left_out clone=2 trial=1 (R312")), \
        {"build", "shadow_record"}
    yield "S28", "a planted record with trial_build_files=differ", \
        lambda m: plant_build(m, "bfiles.txt", once(b"\ntrial_build_files=same ", b"\ntrial_build_files=differ ")), \
        {"build", "shadow_build_files"}
    yield "S29", "nofield2_all.py is missing (its own exit 2)", \
        lambda m: setattr(m, "NOFIELD2_ALL", os.path.join(SEED, "no-such-script.py")), {"nofield2"}
    yield "S30", "the kept folder's record wants another SHA-256", \
        lambda m: setattr(m, "TRY1_SHA", m.BUILD_SHA), {"kept_try1"}
    yield "S31", "a planted log whose run-time check line says FAIL", \
        lambda m: plant_log(m, "log-rt.log", once(b"\nrun-block: run-time check: PASS (",
                                                  b"\nrun-block: run-time check: FAIL (")), {"log", "log_execs"}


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
            1 if want else 0) and len(res) == CHECKS
        oks.append(ok)
        print("seed.%s=%s %s: wants %s with %s; got %s, FAIL %s, %d check lines, exit %d" % (
            tag, "PASS" if ok else "FAIL", what, wv, sorted(want) or "none", last[0].split()[0] if last else "no line",
            sorted(failed) or "none", len(res), rc))
    v = "PASS" if all(oks) else "FAIL"
    print("seed=%s (%d cases)" % (v, len(oks)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
