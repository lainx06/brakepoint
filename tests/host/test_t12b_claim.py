"""T-12b plan step 10b (R400 item 1; docs/spec-v1.md Requirement 5.A; docs/trace-format.md's A2 claim): rule 9's second
replay, under a perfect 10 ms clock, compares exactly the determinism claim's lines (host/a6_forms8.py's claim()): every
TRACE field but wall_ns, every CONTACT and FAULT line, and the WRITER, ACCEPT and LOG lines; it leaves out STALL,
wall_ns, SUMMARY's max_lateness_ns, SCENARIO's mode, LAUNCH, CYCLE, DENIED, CLIENT and REJECT. One test per kind on
claim() (a tag spells a kind's _ as -), then the gate's rule 9 (in a child with PATH and TMPDIR only, as
tests/host/test_t12_rule9.py runs it) on a committed-form section (T-03a's lab-20261113T155416Z) and a new-form one
(T-07's readout excerpt t07n-20261202T000504Z, simd.M2), each changed in memory. Tags T12B-C-* come first in every
failure message."""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
T03A = "docs/evidence/T-03a/runs/lab-20261113T155416Z/"
EXCERPT = "docs/evidence/T-07/readout/records/t07n-20261202T000504Z/serial-excerpt.txt"
PREFIX = re.compile(r"^ *[0-9]+(?:: | \| |\t)")   # the committed excerpts' line numbers (test_t12_rule9.PREFIX)
FOLDERS = ("target/tests/fixtures", "target/tests/fixtures2d", "target/tests/fixtures-t11",
           "target/tests/fixtures-t11b", "docs/evidence/T-07/scn", "docs/evidence/T-07b/stop3/scn")
PERFECT = "'s determinism-claim lines are not what the core computes with a perfect 10 ms clock"
RECORDED = " is not what the core computes from its scenario, its accept log and its recorded wall times"
RUNNER = r'''
import importlib.util, json, sys
repo, case_path = sys.argv[1], sys.argv[2]
sys.path.insert(0, repo + "/host")
spec = importlib.util.spec_from_file_location("t12b_claim_forms8", repo + "/host/a6_forms8.py")
f8 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f8)
with open(case_path, encoding="utf-8") as f:
    case = json.load(f)
g = f8.gate("t12b_claim_gate")
secs = {n: s for n, s in g.evidence.parse(case["text"]).sections.items() if n in case["lines"]}
secs = {n: dict(s, lines=case["lines"][n]) for n, s in secs.items()}
json.dump(g.replay_problems(case["run"], secs, case["man"], {k: tuple(v) for k, v in case["table"].items()}),
          sys.stdout)
'''
# one line of each kind, as rule 9's compared lines hold them (a live WRITER already in its plain form)
LINES = [
    "SCENARIO sha256=%s file=x.scn mode=live ticks=10" % ("0" * 64),
    "LAUNCH prefix=/dev/sim contract=5 plant=1d",
    "WRITER 1 open",
    "ACCEPT 2 1 500 0",
    "LOG 3 hello",
    "FAULT 0 F5 delay_max=3",
    "STALL 4 31.000",
    "TRACE 4 1000 500 0 0 0 0 0 0 0 0 1040000000",
    "CYCLE 4 deadline_ns=1040000000 wall_ns=1040000000 done_ns=1040000100 msgs=1",
    "CONTACT 5 9002000 9000000",
    "DENIED 5 pid=12 device=motor",
    "CLIENT 5 pid=12 uid=0 gid=0 type=x",
    "REJECT 5 pid=12 device=motor reason=SIZE seq=1 bytes=8",
    "SUMMARY ticks=10 trace=11 accept=1 writer=1 stall=1 log=1 fault=1 contact=5 max_lateness_ns=30000000 lost=0 "
    "complete=1",
]
COMPARED = {   # kind: (the line's start, the changed line)
    "TRACE": ("TRACE ", "TRACE 4 1001 500 0 0 0 0 0 0 0 0 1040000000"),
    "CONTACT": ("CONTACT ", "CONTACT 6 9002000 9000000"),
    "FAULT": ("FAULT ", "FAULT 1 F5 delay_max=3"),
    "WRITER": ("WRITER ", "WRITER 2 open"),
    "ACCEPT": ("ACCEPT ", "ACCEPT 2 1 400 0"),
    "LOG": ("LOG ", "LOG 3 hello!"),
}
EXCLUDED = {
    "STALL": ("STALL ", "STALL 4 32.000"),
    "wall_ns": ("TRACE ", "TRACE 4 1000 500 0 0 0 0 0 0 0 0 1041000000"),
    "max_lateness_ns": ("SUMMARY ", LINES[-1].replace("max_lateness_ns=30000000", "max_lateness_ns=31000000")),
    "mode": ("SCENARIO ", LINES[0].replace("mode=live", "mode=replay")),
    "LAUNCH": ("LAUNCH ", "LAUNCH prefix=/dev/simx contract=5 plant=1d"),
    "CYCLE": ("CYCLE ", "CYCLE 4 deadline_ns=1040000000 wall_ns=1041000000 done_ns=1041000100 msgs=2"),
    "DENIED": ("DENIED ", "DENIED 6 pid=13 device=motor"),
    "CLIENT": ("CLIENT ", "CLIENT 6 pid=13 uid=0 gid=0 type=x"),
    "REJECT": ("REJECT ", "REJECT 6 pid=13 device=motor reason=SIZE seq=2 bytes=8"),
}
M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setUpModule():
    M["f8"] = load("t12b_claim_a6_forms8", os.path.join(REPO, "host", "a6_forms8.py"))
    M["tmp"] = tempfile.TemporaryDirectory()


def tearDownModule():
    M["tmp"].cleanup()


def changed(start, new):
    i = next(i for i, l in enumerate(LINES) if l.startswith(start))
    return LINES[:i] + [new] + LINES[i + 1:]


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "HOME": M["tmp"].name, "LC_ALL": "C"}
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, text=True, check=True,
                          env=env).stdout


def read(path):
    with open(os.path.join(REPO, path), encoding="latin-1") as f:
        return f.read()


def rule9(run, text, man, lines, table=None):
    """The gate's rule 9 problems on the named sections of text (their lines given), in a child with PATH and TMPDIR."""
    case = os.path.join(M["tmp"].name, "case.json")
    with open(case, "w", encoding="utf-8") as f:
        json.dump({"run": run, "text": text, "man": man, "lines": lines, "table": table or {}}, f)
    child = os.path.join(M["tmp"].name, "child")
    os.makedirs(child, exist_ok=True)
    p = subprocess.run([sys.executable, "-I", "-B", "-c", RUNNER, REPO, case], capture_output=True, text=True,
                       timeout=900, env={"PATH": "/usr/bin:/bin", "TMPDIR": child})
    if p.returncode != 0:
        raise AssertionError("T12B-C-child: rc=%d %s" % (p.returncode, p.stderr[-300:]))
    return json.loads(p.stdout)


def bump_fault(lines, kind):
    """lines with the first FAULT line of kind given a tick one higher (a line simd recomputes from the scenario)."""
    i = next(i for i, l in enumerate(lines) if re.match(r"FAULT \d+ %s " % kind, l))
    tick = lines[i].split()[1]
    return lines[:i] + [lines[i].replace("FAULT %s " % tick, "FAULT %d " % (int(tick) + 1), 1)] + lines[i + 1:]


def committed_case():
    """(text, manifest, the first simd section holding a FAULT F1 line, its lines) of T-03a's committed run."""
    text, man = read(T03A + "serial.log"), read(T03A + "deploy-manifest.txt")
    log = M["f8"].evidence8.parse(text)
    name = next(k for k, v in sorted(log.sections.items()) if k.startswith("simd.") and
                any(re.match(r"FAULT \d+ F1 ", l) for l in v["lines"]))
    return text, man, name, list(log.sections[name]["lines"])


def excerpt_case():
    """(text, manifest, table, lines) of the T-07 readout excerpt's simd.M2, its fixture staged from HEAD."""
    text = "".join(l[m.end():] + "\n" for l in read(EXCERPT).split("\n") for m in [PREFIX.match(l)] if m)
    text += "=== CRASHLAB DONE rc=0\n"
    sc = re.search(r"(?ms)^=== CRASHLAB BEGIN simd\.M2\n(SCENARIO sha256=([0-9a-f]{64}) file=(\S+) )", text)
    by_sha = {}
    for folder in FOLDERS:
        for path in git("ls-files", "--", folder + "/*.scn").split():
            by_sha[hashlib.sha256(read(path).encode("latin-1")).hexdigest()] = path
    path = by_sha[sc.group(2)]
    man = "git_commit=%s\nstage_blob %s %s stage/fixtures/%s ok\n" % (
        git("rev-parse", "HEAD").strip(), git("rev-parse", "HEAD:" + path).strip(), path, os.path.basename(path))
    lines = M["f8"].evidence8.parse(text).sections["simd.M2"]["lines"]
    return text, man, {"M2": [sc.group(3), None]}, list(lines)


class Kinds(unittest.TestCase):
    longMessage = False


def compared_test(kind, start, new):
    def test(self):
        got = M["f8"].claim(changed(start, new)) != M["f8"].claim(LINES)
        self.assertTrue(got, "T12B-C-compared-%s: a changed %s line leaves claim() the same" % (kind, kind))
    return test


def excluded_test(kind, start, new):
    def test(self):
        a, b = M["f8"].claim(LINES), M["f8"].claim(changed(start, new))
        self.assertEqual(b, a, "T12B-C-excluded-%s: a changed %s changes claim(): %r" % (
            kind.replace("_", "-"), kind, [x for x in b if x not in a]))
    return test


for _k, (_s, _n) in COMPARED.items():
    setattr(Kinds, "test_compared_%s" % _k.lower(), compared_test(_k, _s, _n))
for _k, (_s, _n) in EXCLUDED.items():
    setattr(Kinds, "test_excluded_%s" % _k.lower(), excluded_test(_k, _s, _n))


class Gate(unittest.TestCase):
    longMessage = False

    def test_red_committed_form_fault_line(self):
        text, man, name, lines = committed_case()
        got = rule9("lab-20261113T155416Z", text, man, {name: bump_fault(lines, "F1")})
        self.assertEqual([any(x.startswith("rule 9: %s%s" % (name, e)) for x in got) for e in (RECORDED, PERFECT)],
                         [True, True], "T12B-C-gate-committed-fault: %r" % got)

    def test_red_new_form_fault_line(self):
        text, man, table, lines = excerpt_case()
        got = rule9("run", text, man, {"simd.M2": bump_fault(lines, "F1")}, table)
        self.assertEqual([any(x.startswith("rule 9: simd.M2%s" % e) for x in got) for e in (RECORDED, PERFECT)],
                         [True, True], "T12B-C-gate-new-fault: %r" % got)

    def test_the_sections_replay_unchanged(self):
        text, man, name, lines = committed_case()
        etext, eman, table, elines = excerpt_case()
        got = (rule9("lab-20261113T155416Z", text, man, {name: lines}), rule9("run", etext, eman, {"simd.M2": elines},
                                                                            table))
        self.assertEqual(got, ([], []), "T12B-C-gate-hold: %r" % (got,))

    def test_a_stall_line_is_left_to_the_first_replay(self):
        text, man, name, lines = committed_case()
        t = next(i for i, l in enumerate(lines) if l.startswith("TRACE 100 "))
        got = rule9("lab-20261113T155416Z", text, man, {name: lines[:t] + ["STALL 100 31.000"] + lines[t:]})
        self.assertEqual([any(x.startswith("rule 9: %s%s" % (name, e)) for x in got) for e in (RECORDED, PERFECT)],
                         [True, False], "T12B-C-gate-stall: %r" % got)

    def test_a_trace_field_is_worded_for_the_claim(self):
        text, man, name, lines = committed_case()
        t = next(i for i, l in enumerate(lines) if l.startswith("TRACE 100 "))
        f = lines[t].split(" ")
        moved = lines[:t] + [" ".join(f[:2] + [str(int(f[2]) + 1)] + f[3:])] + lines[t + 1:]
        got = rule9("lab-20261113T155416Z", text, man, {name: moved})
        self.assertEqual(([x for x in got if "perfect 10 ms clock" in x and PERFECT not in x],
                          any(x.startswith("rule 9: %s%s" % (name, PERFECT)) for x in got)), ([], True),
                         "T12B-C-gate-wording: %r" % got)


if __name__ == "__main__":
    unittest.main()
