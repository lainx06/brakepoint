"""T-12 step 3 (R385; plan sections 3 and 8 step 3): rule 9 by form in host/a6_forms8.py. A committed-form section is
replayed by host/a6_check.py's own rule 9 (tests/host/sim_replay.c; the gate's output on the baseline's run is a6's,
test_t12_readers); a T-07-form or 2D section by tests/host/sim_replay2d.c built against the run commit's core, its
fixture taken from the git blob the manifest's stage_blob line names. The first test answers the plan's section 3
UNVERIFIED: every new-form section of the committed excerpts (T-07, T-07b, T-11, T-11b; the allowance records of
T-11b among them) replays to equality, REJECT, CYCLE and CLIENT left out and SUMMARY compared without reject_total
(R374 item 2). Each replay runs in a child with an environment built for it (PATH and TMPDIR only): rule 9 refuses
GIT_* variables (R43). The red run (docs/evidence/T-12/step3_record.sh) runs this file on step 2's a6_forms8.py,
whose gate replays every section with a6's own rule 9."""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
PREFIX = re.compile(r"^ *[0-9]+(?:: | \| |\t)")   # the line numbers of the committed excerpts
FOLDERS = ("target/tests/fixtures", "target/tests/fixtures2d", "target/tests/fixtures-t11",
           "target/tests/fixtures-t11b", "docs/evidence/T-07/scn", "docs/evidence/T-07b/stop3/scn")
RUNNER = r'''
import importlib.util, json, sys
repo, case_path = sys.argv[1], sys.argv[2]
sys.path.insert(0, repo + "/host")
spec = importlib.util.spec_from_file_location("t12_rule9_forms8", repo + "/host/a6_forms8.py")
f8 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f8)
with open(case_path, encoding="utf-8") as f:
    case = json.load(f)
g = f8.gate("t12_rule9_gate")
log = g.evidence.parse(case["text"])
secs = {n: s for n, s in log.sections.items() if n.startswith("simd.")}
for n, lines in case.get("replace", {}).items():
    secs[n] = dict(secs[n], lines=lines)
p = g.replay_problems("run", secs, case["man"], {k: tuple(v) for k, v in case["table"].items()})
json.dump({"problems": p, "info": g.RULE9_INFO.get("run")}, sys.stdout)
'''
TMP = None
EXE = None
HEAD = None


def setUpModule():
    global TMP, EXE, HEAD
    TMP = tempfile.TemporaryDirectory()
    EXE = os.path.join(TMP.name, "sim_section2d_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE,
                    os.path.join(REPO, "tests", "host", "sim_section2d_host.c")], check=True, capture_output=True,
                   timeout=120)
    HEAD = git("rev-parse", "HEAD").strip()


def tearDownModule():
    TMP.cleanup()


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "HOME": TMP.name, "LC_ALL": "C"}
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, text=True, check=True,
                          env=env).stdout


def read(path):
    with open(os.path.join(REPO, path), encoding="latin-1") as f:
        return f.read()


def staged(path):
    """The manifest line a build writes for a fixture staged from path (Makefile, src_stamp.py staged)."""
    return "stage_blob %s %s stage/fixtures/%s ok\n" % (git("rev-parse", "HEAD:" + path).strip(), path,
                                                         os.path.basename(path))


def section(path, entries, label):
    ent = os.path.join(TMP.name, "entries-%s.txt" % label)
    with open(ent, "w", encoding="ascii") as f:
        f.write("".join(e + "\n" for e in entries))
    p = subprocess.run([EXE, "section", os.path.join(REPO, path), ent, label], capture_output=True, text=True,
                       timeout=300)
    assert p.returncode == 0, p.stderr[:200]
    return p.stdout


def rule9(text, man, table, replace=None, git_name=None):
    """(problems, info) of the gate's rule 9 on the sections of text, in a child with PATH and TMPDIR only."""
    case = os.path.join(TMP.name, "case.json")
    with open(case, "w", encoding="utf-8") as f:
        json.dump({"text": text + "=== CRASHLAB DONE rc=0\n", "man": man, "table": table, "replace": replace or {}}, f)
    tmp = os.path.join(TMP.name, "child")
    os.makedirs(tmp, exist_ok=True)
    p = subprocess.run([sys.executable, "-I", "-B", "-c", RUNNER, REPO, case], capture_output=True, text=True,
                       timeout=900, env=dict({"PATH": "/usr/bin:/bin", "TMPDIR": tmp},
                                             **({git_name: "0"} if git_name else {})))
    if p.returncode != 0:
        raise AssertionError("T12-A3-rule9-child: rc=%d %s" % (p.returncode, p.stderr[-300:]))
    out = json.loads(p.stdout)
    return out["problems"], out["info"]


CASES = {"a": ("target/tests/fixtures/f1.scn", ["1 open", "2 accept 1 500 0"]),
         "b": ("target/tests/fixtures-t11b/b-1d.scn", ["1 open", "2 accept 1 500 0", "300 accept 2 0 0"]),
         "c": ("target/tests/fixtures2d/d-aisle.scn", ["1 open", "2 accept 1 500 100"]),
         "d": ("target/tests/fixtures2d/d-contact.scn", [])}


def host_run():
    text = "".join(section(path, ents, label) for label, (path, ents) in CASES.items())
    man = "git_commit=%s\n" % HEAD + "".join(staged(path) for path, _ in CASES.values())
    table = {label: [os.path.basename(path), None] for label, (path, _) in CASES.items()}
    return text, man, table


class Rule9ByForm(unittest.TestCase):
    longMessage = False

    def test_every_new_form_section_of_the_committed_excerpts_replays_to_equality(self):
        paths = git("ls-files", "--", "docs/evidence/T-07/readout/records/*/serial-excerpt.txt",
                    "docs/evidence/T-07b/*excerpt*.txt", "docs/evidence/T-07b/*/*excerpt*.txt",
                    "docs/evidence/T-07b/*/*/*excerpt*.txt", "docs/evidence/T-11/runs/*/serial-excerpt.txt",
                    "docs/evidence/T-11b/runs/*/serial-excerpt.txt").split()
        by_sha = {}
        for folder in FOLDERS:
            for path in git("ls-files", "--", folder + "/*.scn").split():
                by_sha[hashlib.sha256(read(path).encode("latin-1")).hexdigest()] = path
        n, rejects, bad = 0, 0, []
        for path in paths:
            text = "".join(l[m.end():] + "\n" for l in read(path).split("\n") for m in [PREFIX.match(l)] if m)
            labels = re.findall(r"(?m)^=== CRASHLAB BEGIN simd\.(\S+)$", text)
            if not labels:   # an excerpt of a run with no simd section (T-07b's e3a: a program dump only)
                continue
            scenarios = re.findall(r"(?m)^SCENARIO sha256=([0-9a-f]{64}) file=(\S+) ", text)
            missing = [f for s, f in scenarios if s not in by_sha]
            self.assertEqual(missing, [], "T12-A3-rule9-excerpts %s: no committed fixture" % path)
            man = "git_commit=%s\n" % HEAD + "".join(sorted({staged(by_sha[s]) for s, _ in scenarios}))
            table = {label: [f, None] for label, (_, f) in zip(labels, scenarios)}
            problems, info = rule9(text, man, table)
            n += len(labels)
            rejects += len(re.findall(r"(?m)^REJECT ", text))
            if problems:
                bad.append("%s: %s" % (path, problems[0][:160]))
            self.assertIn(DRIVER_WORDS, info or "", "T12-A3-rule9-excerpts %s: driver line %r" % (path, info))
        self.assertEqual(bad, [], "T12-A3-rule9-excerpts: not replayed to equality")
        # 74 sections (63 of the T-07 form, 11 2D: docs/evidence/T-12/step2/facts.txt); REJECT: T-11b's a-lb 1995,
        # flood 4096 and p-5 71 (the T-11b readout)
        self.assertEqual((n, rejects), (74, 6162), "T12-A3-rule9-excerpts: sections and REJECT lines %r" % (
            (n, rejects),))

    def test_host_made_new_form_sections_replay_to_equality(self):
        text, man, table = host_run()
        problems, info = rule9(text, man, table)
        self.assertEqual(problems, [], "T12-A3-rule9-host")
        self.assertIn("rule 9 (a b c d): " + DRIVER_WORDS, info or "", "T12-A3-rule9-host: driver line %r" % info)

    def test_each_rule9_fault_is_found(self):
        text, man, table = host_run()
        c = re.search(r"(?ms)^=== CRASHLAB BEGIN simd\.c\n(.*?)\n=== CRASHLAB END", text).group(1).split("\n")
        t = next(i for i, l in enumerate(c) if l.startswith("TRACE 50 "))
        f = c[t].split(" ")
        moved = c[:t] + [" ".join(f[:2] + [str(int(f[2]) + 1)] + f[3:])] + c[t + 1:]
        a = next(i for i, l in enumerate(c) if l.startswith("ACCEPT "))
        accepted = c[:a] + [c[a].replace(" 500 ", " 400 ")] + c[a + 1:]
        other = dict(table, c=[table["c"][0], "live:a"])
        no_stage = "".join(l + "\n" for l in man.split("\n") if l and "d-aisle.scn" not in l)
        wrong = man.replace(staged("target/tests/fixtures2d/d-aisle.scn"),
                            staged("target/tests/fixtures2d/d-turn.scn").replace("d-turn.scn ok", "d-aisle.scn ok"))
        cases = [
            # R400 item 1 (T-12b step 10b): the perfect-clock comparison is the determinism claim's, and its line
            # names the claim's lines; the case, a moved TRACE field found by both replays, is unchanged
            ("trace", (text, man, table, {"simd.c": moved}),
             ["rule 9: simd.c is not what the core computes from its scenario, its accept log and its recorded wall",
              "rule 9: simd.c's determinism-claim lines are not what the core computes with a perfect 10 ms clock"]),
            ("accept", (text, man, table, {"simd.c": accepted}), ["rule 9: simd.c is not what the core computes"]),
            ("source", (text, man, other), ["rule 9: simd.c's accept-log lines are not its replay source a's"]),
            ("no fixture", (text, no_stage, table), ["rule 9: simd.c: no fixture d-aisle.scn"]),
            ("staged other", (text, wrong, table), ["rule 9: simd.c: SCENARIO sha256="]),
            ("no commit", (text, man.replace("git_commit=", "commit="), table),
             ["rule 9: the manifest has no git_commit"]),
        ]
        problems, _ = rule9(text, man, table, git_name="GIT_CONFIG_COUNT")
        self.assertEqual(problems, ["rule 9: refused, GIT_* variables are set (GIT_CONFIG_COUNT); run it with them "
                                    "removed (R43)"], "T12-A3-rule9-fault git: %r" % problems[:2])
        for what, args, words in cases:
            problems, _ = rule9(*args)
            for w in words:
                self.assertTrue(any(x.startswith(w) for x in problems), "T12-A3-rule9-fault %s: %r" % (
                    what, [x[:120] for x in problems[:3]]))


DRIVER_WORDS = "replay driver tests/host/sim_replay2d.c at HEAD, blob "


if __name__ == "__main__":
    unittest.main()
