#!/usr/bin/env python3
"""T-04b evidence mutants for R134 (plan section 10; "one evidence mutant each"): one edit per rule to a scratch copy of
a committed lab run, each a different edit from Codex's reproducer of that rule (those are host tests:
tests/host/test_t04b_r134.py), made the way the reproducers were made (the TEST line's trace_sha256 recomputed, so the
guard under test is what refuses it, not the hash check):

  M134a (#1) simd.C1: the motor write CLIENT line moved before its WRITER open line (the same tick)
  M134b (#2) simd.I1: a second ctl refusal of the probe at the same tick, with writer_held=1
  M134c (#3) simd.C7-replay: a motor write CLIENT line placed right after the replay's WRITER open, as a live run
             prints the pair

Each must be refused by the new a6 (this tree's host/a6_check.py) with the named reason, and accepted by the a6 of
4419905 (the T-03c close, a fresh clone), so that the mutant reaches the new guard only. The unedited copy is accepted
by both (the control). a6 runs as a separate program with GIT_* removed (R43).

    python3 -I docs/evidence/T-04b/r134/evidence_mutants.py RUN_FOLDER     (the final T-03c run, lab-20261116T222413Z)

The run folder is read, never written; every copy is made in a temporary folder and deleted. A CHECK line per claim;
exit 0 only if every CHECK passes.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import evidence  # noqa: E402

OLD = "4419905"
bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


def span(text, name):
    i = text.index("=== CRASHLAB BEGIN %s\r\n" % name)
    return i, text.index("=== CRASHLAB END %s " % name, i)


def rehash(text, test_label, simd_label):
    log = evidence.parse(text.replace("\r", ""), test_owner=evidence.LAB_TEST)
    sha = evidence.sha_text(evidence.section_text("simd." + simd_label, log.sections["simd." + simd_label]))
    out, n = re.subn(r"(?m)^(TEST %s .* trace_sha256=)[0-9a-f]{64}" % re.escape(test_label),
                     lambda m: m.group(1) + sha, text, count=1)
    assert n == 1, test_label
    return out


def m134a(text):
    """#1: in simd.C1, the WRITER open line and the CLIENT line after it change places."""
    i, j = span(text, "simd.C1")
    sec = text[i:j]
    m = re.search(r"(WRITER (\d+) open uid=\S+ gid=\S+ type=\S+\r\n)(CLIENT \2 device=motor access=w [^\r]*\r\n)", sec)
    sec = sec[:m.start()] + m.group(3) + m.group(1) + sec[m.end():]
    return rehash(text[:i] + sec + text[j:], "C1", "C1"), m.group(2)


def m134b(text):
    """#2: in simd.I1, a second refusal of the probe's ctl open, at the same tick, saying writer_held=1."""
    i, j = span(text, "simd.I1")
    sec = text[i:j]
    m = re.search(r"DENIED (\d+) device=ctl pid=\d+ type=default__ctl result=EPERM writer_held=0\r\n", sec)
    sec = sec[:m.end()] + m.group(0).replace("writer_held=0", "writer_held=1") + sec[m.end():]
    return rehash(text[:i] + sec + text[j:], "I1", "I1"), m.group(1)


def m134c(text):
    """#3: in simd.C7-replay, a motor write CLIENT line right after the replay's WRITER open, with the pid, uid, gid
    and type of the live C7 controller's own CLIENT line."""
    li, lj = span(text, "simd.C7")
    live = re.search(r"CLIENT \d+ device=motor access=w (pid=\S+ uid=\S+ gid=\S+ type=\S+)\r\n", text[li:lj])
    i, j = span(text, "simd.C7-replay")
    sec = text[i:j]
    m = re.search(r"WRITER (\d+) open\r\n", sec)
    line = "CLIENT %s device=motor access=w %s\r\n" % (m.group(1), live.group(1))
    sec = sec[:m.end()] + line + sec[m.end():]
    return rehash(text[:i] + sec + text[j:], "D1", "C7-replay"), m.group(1)


def a6(a6_path, run_dir, text):
    """(exit code, stdout) of a6 at a6_path on a scratch copy of run_dir (its own name) with `text` as serial.log."""
    d = tempfile.mkdtemp()
    try:
        dst = os.path.join(d, "runs", os.path.basename(run_dir))
        shutil.copytree(run_dir, dst)
        with open(os.path.join(dst, "serial.log"), "wb") as f:
            f.write(text.encode("latin-1"))
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        r = subprocess.run([sys.executable, "-I", a6_path, os.path.join(d, "runs"), "--only", os.path.basename(run_dir)],
                           capture_output=True, text=True, env=env, timeout=900)
        return r.returncode, r.stdout
    finally:
        shutil.rmtree(d)


def main(argv):
    if len(argv) != 2 or not os.path.isfile(os.path.join(argv[1], "serial.log")):
        print(__doc__)
        return 2
    run_dir = os.path.abspath(argv[1])
    with open(os.path.join(run_dir, "serial.log"), "rb") as f:
        text = f.read().decode("latin-1")
    check(len(text) > 0, "%s/serial.log is non-empty (%d bytes)" % (os.path.basename(run_dir), len(text)))
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    tmp = tempfile.mkdtemp()
    try:
        old = os.path.join(tmp, "old")
        subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", REPO, old], check=True, env=env)
        subprocess.run(["git", "-C", old, "checkout", "--quiet", OLD], check=True, env=env)
        print("old a6: %s at %s" % (OLD, subprocess.run(["git", "-C", old, "rev-parse", "HEAD"], capture_output=True,
                                                       text=True, env=env).stdout.strip()))
        new_a6, old_a6 = os.path.join(REPO, "host", "a6_check.py"), os.path.join(old, "host", "a6_check.py")
        accepted = "A6 PASS run=%s (acceptance)" % os.path.basename(run_dir)
        for who, path in (("new", new_a6), ("old", old_a6)):
            rc, out = a6(path, run_dir, text)
            check(rc == 0 and accepted in out, "control: the %s a6 accepts the unedited copy (exit %d)" % (who, rc))
        cases = [
            ("M134a", m134a, lambda t: ["simd.C1: the WRITER open at tick %s is not followed by its CLIENT line" % t,
                                        "simd.C1: CLIENT at tick %s device=motor access=w" % t]),
            ("M134b", m134b, lambda t: ["simd.I1: DENIED at tick %s device=ctl has writer_held=1; a ctl refusal has "
                                        "writer_held=0 (R134 #2)" % t]),
            ("M134c", m134c, lambda t: ["simd.C7-replay: CLIENT at tick %s in a section that is not a live run "
                                        "(mode=replay): a replay has no clients (R134 #3)" % t]),
        ]
        for name, edit, reasons in cases:
            mutated, tick = edit(text)
            check(mutated != text, "%s: the edit changed the serial log" % name)
            rc, out = a6(new_a6, run_dir, mutated)
            lines = [l.strip() for l in out.splitlines() if l.strip().startswith("- ")]
            print("%s new a6 exit %d; its reasons:\n    %s" % (name, rc, "\n    ".join(lines) or "(none)"))
            check(rc == 1 and accepted not in out, "%s: the new a6 refuses the copy" % name)
            for r in reasons(tick):
                check(r in out, "%s: the new a6 says %r" % (name, r))
            check(not any("Q12" in l for l in lines), "%s: refused by the rule under test, not the trace-hash check" % name)
            rc, out = a6(old_a6, run_dir, mutated)
            check(rc == 0 and accepted in out, "%s: the a6 of %s accepts it (only the new guard catches it; exit %d)" % (
                name, OLD, rc))
    finally:
        shutil.rmtree(tmp)
    print("T-04b R134 evidence mutants: %s" % ("every CHECK passed" if not bad else "a CHECK failed"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))
