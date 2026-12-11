"""T-11b A7 (R373 item 4, R374 item 1; docs/evidence/T-11b/plan.md section 6, "A7"): a run with no allowance key prints
as before T-11b. simd's core is built twice, from target/include at BEFORE (the commit T-11b's code starts from, read
by git into a scratch folder, as test_t11b_grammar.py's G3) and from the working tree, into the same unchanged
drivers (tests/host/sim_section2d_host.c: a live run with the full scan; tests/host/sim_replay2d.c: a replay;
tests/host/sim_host.c: the T-07 replay of a log with LOG writes). Each output must be the same bytes, exit codes
included. A7-files: every committed .scn file with no allowance key, live with no client (a refused file's ERR line
compared as well), and the five committed accept logs replayed; the files left out for an allowance key are the
LEFT_OUT names (R381 item 1; T-12b step 14's four block C files added). A7-random: 300 seeded cases of T-17's case maker
(tests/host/t17_cases.py; 150 2D, 150 1D, contract 4 and 5), live with their entries. A7-log: 100 seeded 1D cases with
LOG writes (sim_model.random_log_writes under one log latency) and armed F2/F3 faults, replayed. No field is left out
of the comparison but SUMMARY's reject_total (T-11b step 4: without_reject_total). Each failure message starts with
its tag."""

import hashlib
import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import sim_model as M  # noqa: E402
import t17_cases as C  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
HOST = os.path.join(REPO, "tests", "host")
BEFORE = "481be7ff81b5712f45710280608a606246419a49"   # the owner's R375 commit: T-11b's code starts from it
DRIVERS = ("sim_section2d_host", "sim_replay2d", "sim_host")
# R381 item 1 (the stop-6 ruling): the committed .scn files A7 leaves out because they hold an allowance key, by name,
# so a fifth fails by name: S-02's two E6 scratch files (refused before and after, test_t11b_grammar.py's G3) and step
# 5's two block fixtures (9e61a3c), allowance files by design.
LEFT_OUT = ("docs/evidence/S-02/scratch/e6_hunt.scn", "docs/evidence/S-02/scratch/e6_min.scn",
            "target/tests/fixtures-t11b/b-1d.scn", "target/tests/fixtures-t11b/b-2d.scn",
            # T-12b step 14 (NEXT 124 item 2; R388 item 2): block C's four log-delay files, allowance files by design
            "target/tests/fixtures-t12b/lb-d0.scn", "target/tests/fixtures-t12b/lb-d100.scn",
            "target/tests/fixtures-t12b/lb-d30.scn", "target/tests/fixtures-t12b/lb-d60.scn")
SEEDS_2D = range(200000, 200150)
SEEDS_1D = range(300000, 300150)
SEEDS_LOG = range(400000, 400100)
TMP = None
EXE = {}


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    old = os.path.join(TMP.name, "before")
    os.makedirs(old)
    names = subprocess.run(["git", "-C", REPO, "ls-tree", "--name-only", BEFORE, "target/include/"],
                           capture_output=True, text=True, timeout=60).stdout.split()
    for path in names:
        blob = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (BEFORE, path)], capture_output=True,
                              timeout=60).stdout
        with open(os.path.join(old, os.path.basename(path)), "wb") as f:
            f.write(blob)
    for name in DRIVERS:
        for side, inc in (("old", old), ("new", INCLUDE)):
            out = os.path.join(TMP.name, "%s-%s" % (side, name))
            subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", inc, "-o", out,
                            os.path.join(HOST, name + ".c")], check=True, capture_output=True, timeout=120)
            EXE[side, name] = out


def tearDownModule():
    TMP.cleanup()


def write(name, text):
    path = os.path.join(TMP.name, name)
    with open(path, "w", encoding="ascii", newline="") as f:
        f.write(text)
    return path


def without_reject_total(stdout):
    """T-11b step 4 (spec D8.6 (a), R374 item 2): every SUMMARY these new-form drivers print now carries
    " reject_total=0" before " lost=" (no client refuses a message here). It is taken out of the new side's output, and
    must be there once on each SUMMARY line: a line without it is left as it is, so the comparison fails."""
    lines = stdout.split(b"\n")
    for i, l in enumerate(lines):
        if l.startswith(b"SUMMARY ") and l.count(b" reject_total=0 lost=") == 1:
            lines[i] = l.replace(b" reject_total=0 lost=", b" lost=")
    return b"\n".join(lines)


def both(name, args):
    """(old, new): each (exit code, stdout's sha256, stdout's size, stderr) of one driver's run on args; the new side's
    stdout without SUMMARY's reject_total (without_reject_total)."""
    out = []
    for side in ("old", "new"):
        p = subprocess.run([EXE[side, name]] + list(args), capture_output=True, timeout=600)
        stdout = without_reject_total(p.stdout) if side == "new" else p.stdout
        out.append((p.returncode, hashlib.sha256(stdout).hexdigest(), len(stdout), p.stderr))
    return out


def differs(name, args):
    """None when both builds print the same bytes, else the reason."""
    old, new = both(name, args)
    if old[2] == 0 and old[0] == 0:
        return "%s printed nothing (exit 0)" % name
    if old != new:
        return "%s %s: before rc %d %d bytes %s, now rc %d %d bytes %s" % (
            name, " ".join(os.path.basename(a) for a in args), old[0], old[2], old[1][:12], new[0], new[2],
            new[1][:12])
    return None


class TestUnchanged(unittest.TestCase):
    longMessage = False

    def test_committed_files(self):
        files = subprocess.run(["git", "-C", REPO, "ls-files", "*.scn"], capture_output=True, text=True,
                               timeout=60).stdout.split()
        keys = [k for k in M.ALLOW_KEYS]
        empty = write("empty.ent", "")
        n, left = 0, []
        for path in files:
            with open(os.path.join(REPO, path), encoding="utf-8", errors="replace") as f:
                text = f.read()
            if any(re.search(r"^%s=" % k, text, re.M) for k in keys):
                left.append(path)   # LEFT_OUT (R381): S-02's two scratch files and step 5's two block fixtures
                continue
            d = differs("sim_section2d_host", ["section", os.path.join(REPO, path), empty])
            self.assertIsNone(d, "A7-files: %s: %s" % (path, d))
            n += 1
        self.assertEqual(left, list(LEFT_OUT), "A7-left-out: the committed .scn files left out for an allowance key: "
                         "%r, R381 names %r" % (left, list(LEFT_OUT)))
        self.assertEqual(n, len(files) - len(LEFT_OUT), "A7-count: %d committed .scn files compared of %d" % (
            n, len(files)))
        logs = subprocess.run(["git", "-C", REPO, "ls-files", "*.accept"], capture_output=True, text=True,
                              timeout=60).stdout.split()
        self.assertEqual(len(logs), 5, "A7-count: %d committed accept logs" % len(logs))
        for log in logs:
            scn = os.path.join(REPO, log[:-len(".accept")] + ".scn")
            d = differs("sim_replay2d", [scn, os.path.join(REPO, log), "-", "a7"])
            self.assertIsNone(d, "A7-files: %s: %s" % (log, d))

    def test_random_cases(self):
        v = {4: 0, 5: 0}
        for seed in list(SEEDS_2D) + list(SEEDS_1D):
            sc, ents = C.case(seed, seed in SEEDS_2D)
            scn, ent = C.write_case(TMP.name, "a7-%d" % seed, sc, ents)
            d = differs("sim_section2d_host", ["section", scn, ent] + (["a7"] if seed % 2 else []))
            self.assertIsNone(d, "A7-random: seed %d: %s" % (seed, d))
            v[M.contract_version(sc)] += 1
        self.assertTrue(v[4] >= 50 and v[5] >= 50, "A7-count: contract 4 and 5 cases %r" % v)

    def test_log_cases(self):
        n_logs = 0
        for seed in SEEDS_LOG:
            rng = M.rng_for(seed)
            sc, log = M.random_case(rng)
            sc["log_latency_ticks"] = rng.choice([0, 1, 3, 8, rng.randint(0, 100)])
            if rng.random() < 0.3:
                sc["contract_version"] = 5
            writes = M.random_log_writes(rng, sc)
            entries = [(e[0], 0, M.log_text([e]).rstrip("\n")) for e in log]
            entries += [(w[0], 1, M.log_write_line(w)) for w in writes]
            for _ in range(rng.choice([0, 0, 1])):
                k = rng.randint(0, sc["ticks_total"] - 1)
                f = rng.choice(["F2 signal=SIGKILL", "F3 signal=SIGSTOP"])
                entries.append((k, 2, "FAULT %d %s pgid=%d sent=%d" % (k, f, rng.randint(2, 99999),
                                                                       rng.choice([0, 1]))))
            entries.sort(key=lambda e: (e[0], e[1]))
            scn = write("a7-log-%d.scn" % seed, M.scenario_text(sc))
            log_path = write("a7-log-%d.log" % seed, "".join(e[2] + "\n" for e in entries))
            d = differs("sim_host", ["replay-new", scn, log_path] + (["L"] if seed % 2 else []))
            self.assertIsNone(d, "A7-log: seed %d: %s" % (seed, d))
            n_logs += len(writes)
        self.assertGreater(n_logs, 200, "A7-count: only %d log writes" % n_logs)


if __name__ == "__main__":
    unittest.main()
