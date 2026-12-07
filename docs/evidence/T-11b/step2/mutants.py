#!/usr/bin/env python3
"""T-11b step 2 (plan.md sections 6 and 10 step 2; R378 item 6): the grammar step's mutants, each one change in one
of the three readers (simd's parser target/include/sim_scenario.h, the runner's reader target/include/run_faults.h,
the model tests/host/sim_model.py), each run against its named tests in tests/host/test_t11b_grammar.py on a copy
under build/t11b/mutants/ (CLAUDE.md lessons T-04c: a mutant counts only if its named test runs; T-07 M2, M3 and
T-01f: each change is anchored on text that occurs once, tried against the source before the run). The plan's
grammar mutants are m-or2-sim and m-or2-rf (OR2 not refused in simd's parser and, apart, in the reader), m-dupo-sim
(duplicate_override not refused) and m-tick-sim (the lidar tick bound ticks_total - 1); the others are added, one or
more per reader, and m-or8-sim, m-or8-rf and m-dupkey-sim for R378 item 3's rows. The plan named one mutants.py for
the card; each step has its own, so that a later step does not change the script an earlier record names. Throwaway
evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/step2/mutants.py

For the control and for each mutant: a fresh copy (target/, tests/host/, docs/scenario-format.md) under
build/t11b/mutants/<name> (a fixed path, emptied first); the mutant's edits, each refused unless its old text occurs
exactly once in its file; then each named test by itself in the copy, `python3 -I -B -W ignore::ResourceWarning -m
unittest discover -v -s tests/host -t tests/host -p <module> -k <Class.method>`, environment PATH and HOME only.
test_t11b_grammar builds its drivers with gcc into a fresh temporary folder, so every run is a clean build. The named
tests (G1, G1-older, G2) need no git; G3, which does, is not named (the copy is not a checkout).
  control  every named test, on the unmutated copy: each must run and pass (`... ok`, OK);
  mutant   each of its named tests must run and fail: at least one FAIL block for that method whose AssertionError
           line starts with the named tag (lesson T-04c); an ERROR (a driver that does not build, a crash) is not a
           catch. The tags of every FAIL block are printed.
Prints the copy's mutated file's sha256 and, per run, the command, the result lines, the first FAIL message (cut at
200 characters) and its verdict. Last line: MUTANTS=PASS|FAIL caught=<n>/<m> control=ok|FAIL; exit 0 PASS, 1 FAIL,
2 on a usage fault or an anchor that does not occur once."""

import hashlib
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
OUT = os.path.join(REPO, "build", "t11b", "mutants")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
SCN = "target/include/sim_scenario.h"
RF = "target/include/run_faults.h"
MODEL = "tests/host/sim_model.py"
G1C = ("test_t11b_grammar.py", "TestTable.test_g1_table", "G1-c: ")
G1R = ("test_t11b_grammar.py", "TestTable.test_g1_table", "G1-runner: ")
G1M = ("test_t11b_grammar.py", "TestTable.test_g1_table", "G1-model: ")
G1O = ("test_t11b_grammar.py", "TestTable.test_g1_as_an_older_key", "G1-older: ")
G2N = ("test_t11b_grammar.py", "TestKeyLists.test_g2_lists", "G2-names: ")

MUTANTS = (
    ("m-or2-sim", "simd: OR2 not refused (log_latency_ticks taken in an allowance file)", SCN,
     (("    if (line_of[SIM_K_LOG_LATENCY] != 0) {", "    if (0 && line_of[SIM_K_LOG_LATENCY] != 0) {"),), (G1C,)),
    ("m-or2-rf", "the runner: OR2 not refused", RF,
     (("    if (line_of[RF_K_LOG_LATENCY] != 0) {", "    if (0 && line_of[RF_K_LOG_LATENCY] != 0) {"),), (G1R,)),
    ("m-or2-model", "the model: OR2 not refused", MODEL,
     (('    for k in ("log_latency_ticks", "lidar_latency_ticks"):', '    for k in ("lidar_latency_ticks",):'),),
     (G1M,)),
    ("m-dupo-sim", "simd: duplicate_override not refused", SCN,
     (("            if (idx[j] == (uint32_t)i) {", "            if (0 && idx[j] == (uint32_t)i) {"),), (G1C,)),
    ("m-dupo-rf", "the runner: duplicate_override not refused", RF,
     (("                if (idx[j] == i) {", "                if (0 && idx[j] == i) {"),), (G1R,)),
    ("m-tick-sim", "simd: the lidar tick bound ticks_total - 1", SCN,
     (("        if (sc->age_over_tick[j] > sc->ticks_total) {",
       "        if (sc->age_over_tick[j] >= sc->ticks_total) {"),), (G1C,)),
    ("m-tick-rf", "the runner: the lidar tick bound ticks_total - 1", RF,
     (("        if (al->age_tick[j] > ticks_total) {", "        if (al->age_tick[j] >= ticks_total) {"),), (G1R,)),
    ("m-or8-sim", "simd: OR8 not applied to the allowance keys", SCN,
     (("        if (line_of_a[a] != 0 && sc->contract_version != 5u) {",
       "        if (0 && line_of_a[a] != 0 && sc->contract_version != 5u) {"),), (G1C, G1O)),
    ("m-or8-rf", "the runner: OR8 not applied to the allowance keys", RF,
     (("        if (al.line_of[a] != 0 && contract != 5u) {",
       "        if (0 && al.line_of[a] != 0 && contract != 5u) {"),), (G1R, G1O)),
    ("m-dupkey-sim", "simd: a repeated allowance key taken", SCN,
     (("    if (line_of_a[a] != 0 && a != SIM_A_LOG_DELAY && a != SIM_A_LIDAR_AGE) {",
       "    if (0 && line_of_a[a] != 0 && a != SIM_A_LOG_DELAY && a != SIM_A_LIDAR_AGE) {"),), (G1C, G1O)),
    ("m-miss-sim", "simd: lidar_latency_ticks still required in an allowance file", SCN,
     (("            !(i == SIM_K_LATENCY && sc->allow)) {", "            !(0 && i == SIM_K_LATENCY && sc->allow)) {"),),
     (G1C,)),
    ("m-allow-sim", "simd: the allowance checks run on every file (OR2 and OR3 beyond allowance files)", SCN,
     (("    if (!sc->allow) {\n        return 0;\n    }", "    if (0 && !sc->allow) {\n        return 0;\n    }"),),
     (G1C,)),
    ("m-pair-sim", "simd: a lone lidar bound refused as missing_lidar_age", SCN,
     (("    if (line_of_a[SIM_A_AGE_MIN] == 0 && line_of_a[SIM_A_AGE_MAX] == 0) {",
       "    if (line_of_a[SIM_A_AGE_MIN] == 0 || line_of_a[SIM_A_AGE_MAX] == 0) {"),), (G1C,)),
    ("m-many-rf", "the runner: the 256th override line refused", RF,
     (("        if (*cnt == RF_OVERRIDES_MAX) {", "        if (*cnt == RF_OVERRIDES_MAX - 1u) {"),), (G1R,)),
    ("m-names-rf", "the runner's allowance key list with two keys exchanged", RF,
     (('"seed", "log_delay_min", "log_delay_max", "log_delay", "lidar_age_min", "lidar_age_max", "lidar_age"',
       '"seed", "log_delay_min", "log_delay_max", "log_delay", "lidar_age_max", "lidar_age_min", "lidar_age"'),),
     (G2N,)),
    ("m-seed-model", "the model: missing_seed not refused", MODEL,
     (('    if "seed" not in first and any(', '    if 0 and "seed" not in first and any('),), (G1M,)),
)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def copy(name):
    root = os.path.join(OUT, name)
    if os.path.lexists(root):
        shutil.rmtree(root)
    os.makedirs(os.path.join(root, "tests"))
    os.makedirs(os.path.join(root, "docs"))
    shutil.copytree(os.path.join(REPO, "target"), os.path.join(root, "target"))
    shutil.copytree(os.path.join(REPO, "tests", "host"), os.path.join(root, "tests", "host"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(os.path.join(REPO, "docs", "scenario-format.md"), os.path.join(root, "docs", "scenario-format.md"))
    return root


def tag_of(msg):
    """A failure message's tag: its first word."""
    m = re.match(r"([A-Z][A-Za-z0-9]*-[A-Za-z0-9-]*)", msg)
    return m.group(1) if m else "?"


def run_test(root, test):
    module, method, tag = test
    cmd = [sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover", "-v", "-s",
           "tests/host", "-t", "tests/host", "-p", module, "-k", method]
    p = subprocess.run(cmd, capture_output=True, env=ENV, cwd=root, timeout=3000, stdin=subprocess.DEVNULL)
    text = p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
    print("  $ python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p %s -k %s"
          % (module, method))
    short = method.split(".")[1]
    ran = re.search(r"^Ran (\d+) tests? in", text, re.M)
    passed = re.search(r"^%s \(\S+\) \.\.\. ok$" % re.escape(short), text, re.M) is not None
    fails = re.findall(r"^FAIL: %s \(\S+\)[^\n]*\n-+\n(?:.*\n)*?AssertionError: ([^\n]*)" % re.escape(short), text,
                       re.M)
    errors = re.findall(r"^ERROR: (\S+)", text, re.M)
    print("    exit %d, ran %s, %s, FAIL blocks %d, ERROR blocks %d" % (
        p.returncode, ran.group(1) if ran else "?", "ok" if passed else "not ok", len(fails), len(errors)))
    tagged = [f for f in fails if f.startswith(tag)]
    if fails:
        print("    first FAIL message: %s" % fails[0][:200])
        print("    FAIL tags: %s; with the named tag %r: %d" % (" ".join(sorted({tag_of(f) for f in fails})), tag,
                                                                    len(tagged)))
    return {"ran": ran is not None and int(ran.group(1)) >= 1, "ok": passed and p.returncode == 0,
            "caught": p.returncode != 0 and not errors and len(tagged) >= 1}


def main(argv):
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    if any(k.startswith("GIT_") for k in os.environ):
        print("mutants: refusing: a GIT_* variable is set (R43)")
        return 2
    for p in (SCN, RF, MODEL):
        print("mutants: working tree %s sha256 %s" % (p, sha(os.path.join(REPO, p))))
    for name, _, path, edits, _ in MUTANTS:   # every anchor tried before any run (lesson T-01f)
        with open(os.path.join(REPO, path), encoding="utf-8") as f:
            text = f.read()
        for old, _ in edits:
            if text.count(old) != 1:
                print("%s: refusing: its old text occurs %d times in %s: %r" % (name, text.count(old), path, old))
                return 2
    named = sorted({t[:2] for m in MUTANTS for t in m[4]})
    root = copy("control")
    print("control: the unmutated copy, every named test")
    control = all(run_test(root, t + ("",))["ok"] for t in named)
    print("control: %s" % ("ok" if control else "FAIL"))
    caught = 0
    for name, what, path, edits, tests in MUTANTS:
        root = copy(name)
        f = os.path.join(root, path)
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        for old, new in edits:
            text = text.replace(old, new)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("%s (%s): %s sha256 %s" % (name, what, path, sha(f)))
        res = [run_test(root, t) for t in tests]
        ok = all(r["ran"] and r["caught"] for r in res)
        caught += ok
        print("%s: %s by %s" % (name, "CAUGHT" if ok else "NOT CAUGHT", ", ".join("%s %s %s" % (
            t[0][:-3], t[1], t[2].rstrip(": ")) for t in tests)))
    good = control and caught == len(MUTANTS)
    print("MUTANTS=%s caught=%d/%d control=%s" % ("PASS" if good else "FAIL", caught, len(MUTANTS),
                                                  "ok" if control else "FAIL"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
