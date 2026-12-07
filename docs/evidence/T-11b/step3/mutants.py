#!/usr/bin/env python3
"""T-11b step 3 (plan.md sections 6 and 10 step 3; R374): the generator and allowance step's mutants, each one change
in the generator (target/include/sim_allow.h), the core (target/include/sim_core.h), the SCENARIO form
(target/include/sim_scenario.h) or the model (tests/host/sim_model.py), each run against its named tests in
tests/host/test_t11b_gen.py, test_t11b_allow.py and test_t11b_unchanged.py on a copy under build/t11b/mutants3/
(CLAUDE.md lessons T-04c: a mutant counts only if its named test runs; T-07 M2, M3 and T-01f: each change is anchored
on text that occurs once, tried against the source before the run). The plan's mutants of this step: streams
swapped, the start without the 2^32 shift, hi - lo for hi - lo + 1, an override not winning, the monotone min dropped,
+ 0 for + 1, L_0 from the rule with a previous age 0, n counting an EAGAIN write, n counted at the record, F5 not
declared for a file with overrides only, age_max_ticks without the overrides, the allowance block after the F6 block;
added: a mix constant, the scan not sharing the age, the SCENARIO line keeping a v4-only key, two in the model, and
two that show A7 sees a change to a run with no allowance key. Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/step3/mutants.py

For the control and for each mutant: a fresh copy under build/t11b/mutants3/<name> (a fixed path, emptied first) of
target/, tests/host/ and docs/scenario-format.md (the copy of step 2's script); a mutant whose named tests read git
(A7's, test_t11b_unchanged.py: the old headers at BEFORE and the committed .scn files) gets a shared local clone of
the repository (`git clone -q --shared`, HEAD's files) with the working tree's target/, tests/host/ and
docs/scenario-format.md copied over it, removed after its run (a checkout is about 650 MB). Then the mutant's edits,
each refused unless its old text occurs exactly once in its file; then each named test by itself in the copy,
`python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p <module> -k
<Class.method>`, environment PATH and HOME only. The tests build their drivers with gcc into fresh temporary
folders, so every run is a clean build.
  control  every named test, on an unmutated copy of each kind: each must run and pass (`... ok`, OK);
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
OUT = os.path.join(REPO, "build", "t11b", "mutants3")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
ALLOW = "target/include/sim_allow.h"
CORE = "target/include/sim_core.h"
SCN = "target/include/sim_scenario.h"
MODEL = "tests/host/sim_model.py"
GKN = ("test_t11b_gen.py", "TestGenerator.test_known_vectors", "GEN-known: ")
GDOC = ("test_t11b_gen.py", "TestGenerator.test_document_example", "GEN-doc: ")
GDR = ("test_t11b_gen.py", "TestGenerator.test_seed_set", "GEN-draws: ")
RUNS = ("test_t11b_allow.py", "TestRuns.test_seeded_runs", "A4-runs: ")
DROP = ("test_t11b_allow.py", "TestNamed.test_age_drop", "A4-drop: ")
F6 = ("test_t11b_allow.py", "TestNamed.test_f6", "A4-f6: ")
STAT = ("test_t11b_allow.py", "TestNamed.test_status", "A4-status: ")
F5 = ("test_t11b_allow.py", "TestNamed.test_f5", "A4-f5: ")
LREC = ("test_t11b_allow.py", "TestNamed.test_lost_records", "A4-lostrec: ")
LONG = ("test_t11b_allow.py", "TestNamed.test_longest_line", "A4-long: ")
A7R = ("test_t11b_unchanged.py", "TestUnchanged.test_random_cases", "A7-random: ")
A7L = ("test_t11b_unchanged.py", "TestUnchanged.test_log_cases", "A7-log: ")
GIT_TESTS = ("test_t11b_unchanged.py",)
BLOCK = ("    if (s->sc.allow) {   /* T-11b (D6.3 (a)): the applied age L_k for the one latency, the reading taken as "
         "above */\n"
         "        lat = sim_age_next(s, k);\n"
         "        r->rep_valid = (uint8_t)(k >= lat);\n"
         "        r->rep_tick = k >= lat ? k - lat : 0u;\n"
         "        r->range_rep_mm = k >= lat ? s->rec[k - lat].range_true_mm : SIM_LIDAR_MAX_MM;\n"
         "    }\n")
F6_END = "        r->range_rep_mm = s->rec[s->sc.f6_at_tick - 1u].range_rep_mm;\n    }\n"

MUTANTS = (
    ("m-streams", "the generator's two streams exchanged", ALLOW,
     (("#define SIM_GEN_STREAM_LOG 1u", "#define SIM_GEN_STREAM_LOG 2u"),
      ("#define SIM_GEN_STREAM_AGE 2u", "#define SIM_GEN_STREAM_AGE 1u")), (GDOC,)),
    ("m-shift", "a stream's start without the 2^32 shift (stream + seed)", ALLOW,
     (("((uint64_t)stream << 32) + seed", "(uint64_t)stream + seed"),), (GDR,)),
    ("m-range", "a value drawn into lo .. hi with hi - lo for hi - lo + 1", ALLOW,
     (("x % ((uint64_t)hi - lo + 1u)", "x % ((uint64_t)hi - lo)"),), (GDOC,)),
    ("m-mix", "one bit of mix's first constant", ALLOW,
     (("0xBF58476D1CE4E5B9ull", "0xBF58476D1CE4E5B8ull"),), (GKN,)),
    ("m-logover", "a log_delay override not winning", ALLOW,
     (("if (sc->log_over_n[j] == n) {", "if (0 && sc->log_over_n[j] == n) {"),), (GDOC,)),
    ("m-ageover", "a lidar_age override not winning", ALLOW,
     (("if (sc->age_over_tick[j] == k) {", "if (0 && sc->age_over_tick[j] == k) {"),), (DROP,)),
    ("m-min", "the monotone min dropped (L_k the raw age)", CORE,
     (("s->age = k == 0 || raw <= s->age + 1u ? raw : s->age + 1u;", "s->age = raw;"),), (GDOC,)),
    ("m-plus0", "the monotone rule with + 0 for + 1", CORE,
     (("s->age = k == 0 || raw <= s->age + 1u ? raw : s->age + 1u;",
       "s->age = k == 0 || raw <= s->age + 0u ? raw : s->age + 0u;"),), (GDOC,)),
    ("m-l0", "L_0 from the rule with a previous age 0", CORE,
     (("s->age = k == 0 || raw <= s->age + 1u ? raw : s->age + 1u;",
       "s->age = raw <= s->age + 1u ? raw : s->age + 1u;"),), (DROP,)),
    ("m-eagain", "n counting a write refused with EAGAIN", CORE,
     (("    if (s->nlogw >= SIM_LOG_PENDING_MAX) {\n",
       "    if (s->nlogw >= SIM_LOG_PENDING_MAX) {\n        s->log_n += s->sc.allow;\n"),), (GDOC,)),
    ("m-record", "n counted at the record (a lost LOG record skips n)", CORE,
     (("        s->log_n++;\n", "        s->log_n += s->logw[slot].rec != SIM_REC_NONE;\n"),), (LREC,)),
    ("m-f5", "F5 not declared for a file with log_delay overrides only", CORE,
     (("if (s->tick == 0 && s->sc.allow && sim_delay_bound(&s->sc) >= 1) {",
       "if (s->tick == 0 && s->sc.allow && s->sc.log_delay_max != SIM_KEY_ABSENT && sim_delay_bound(&s->sc) >= 1) {"),),
     (F5,)),
    ("m-agemax", "age_max_ticks without the overrides", CORE,
     (("        out->age_max_ticks = sim_age_bound(&s->sc);", "        out->age_max_ticks = s->sc.lidar_age_max;"),),
     (STAT,)),
    ("m-f6order", "the allowance block after the F6 block (the age wins over F6)", CORE,
     ((BLOCK, ""), (F6_END, F6_END + BLOCK)), (F6,)),
    ("m-scan", "the scan keeping the one latency (not sharing L_k)", CORE,
     (("        sim_rule_sample_2d(s, present, mask, lat);",
       "        sim_rule_sample_2d(s, present, mask, s->sc.lidar_latency_ticks);"),), (RUNS,)),
    ("m-v4key", "the allowance SCENARIO line keeping lidar_latency_ticks", SCN,
     (('snprintf(v4only[0], sizeof v4only[0], "%s=0", sim_key_names[SIM_K_LATENCY]);',
       'snprintf(v4only[0], sizeof v4only[0], "%s=9", sim_key_names[SIM_K_LATENCY]);'),), (LONG,)),
    ("m-model-stream", "the model: write n's delay from stream 2", MODEL,
     (('return lo if lo == hi else draw(sc["seed"], 1, n, lo, hi)',
       'return lo if lo == hi else draw(sc["seed"], 2, n, lo, hi)'),), (GDOC,)),
    ("m-model-min", "the model: the monotone min dropped", MODEL,
     (("    return a if prev is None else min(a, prev + 1)", "    return a"),), (GDOC,)),
    ("m-allow-all", "the age block in every run, not only an allowance run (A7)", CORE,
     (("    if (s->sc.allow) {   /* T-11b (D6.3 (a))", "    if (1) {   /* T-11b (D6.3 (a))"),), (A7R,)),
    ("m-f5-all", "F5's allowance form printed in every run (A7)", CORE,
     (("} else if (e->fault == SIM_FAULT_F5 && s->sc.allow) {", "} else if (e->fault == SIM_FAULT_F5) {"),), (A7L,)),
)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def git(args):
    p = subprocess.run(["git"] + args, capture_output=True, env=ENV, timeout=600, stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        raise SystemExit("mutants: git %s: exit %d: %s" % (args[0], p.returncode, p.stderr.decode()[:300]))
    return p.stdout.decode()


def overlay(root):
    for sub in ("target", os.path.join("tests", "host")):
        if os.path.lexists(os.path.join(root, sub)):
            shutil.rmtree(os.path.join(root, sub))
        shutil.copytree(os.path.join(REPO, sub), os.path.join(root, sub), ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(os.path.join(REPO, "docs", "scenario-format.md"), os.path.join(root, "docs", "scenario-format.md"))


def copy(name, clone):
    root = os.path.join(OUT, name)
    if os.path.lexists(root):
        shutil.rmtree(root)
    os.makedirs(OUT, exist_ok=True)
    if clone:
        git(["clone", "-q", "--shared", REPO, root])
        print("  copy: a shared clone at %s, then the working tree's files" % git(["-C", root, "rev-parse",
                                                                                     "HEAD"]).strip())
    else:
        os.makedirs(os.path.join(root, "tests"))
        os.makedirs(os.path.join(root, "docs"))
    overlay(root)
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


def needs_clone(tests):
    return any(t[0] in GIT_TESTS for t in tests)


def main(argv):
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    if any(k.startswith("GIT_") for k in os.environ):
        print("mutants: refusing: a GIT_* variable is set (R43)")
        return 2
    for p in (ALLOW, CORE, SCN, MODEL):
        print("mutants: working tree %s sha256 %s" % (p, sha(os.path.join(REPO, p))))
    for name, _, path, edits, _ in MUTANTS:   # every anchor tried before any run (lesson T-01f)
        with open(os.path.join(REPO, path), encoding="utf-8") as f:
            text = f.read()
        for old, _ in edits:
            if text.count(old) != 1:
                print("%s: refusing: its old text occurs %d times in %s: %r" % (name, text.count(old), path, old))
                return 2
    named = sorted({t[:2] for m in MUTANTS for t in m[4]})
    control = True
    for clone in (False, True):
        tests = [t for t in named if (t[0] in GIT_TESTS) == clone]
        root = copy("control-clone" if clone else "control", clone)
        print("control%s: the unmutated copy, every named test" % (" (clone)" if clone else ""))
        control = all([run_test(root, t + ("",))["ok"] for t in tests]) and control
        if clone:
            shutil.rmtree(root)
    print("control: %s" % ("ok" if control else "FAIL"))
    caught = 0
    for name, what, path, edits, tests in MUTANTS:
        root = copy(name, needs_clone(tests))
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
        if needs_clone(tests):
            shutil.rmtree(root)
    good = control and caught == len(MUTANTS)
    print("MUTANTS=%s caught=%d/%d control=%s" % ("PASS" if good else "FAIL", caught, len(MUTANTS),
                                                  "ok" if control else "FAIL"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
