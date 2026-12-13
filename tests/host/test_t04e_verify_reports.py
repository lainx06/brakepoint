#!/usr/bin/env python3
"""T-04e (R226 finding A01, R263; plan.md section 3.1): ./verify.sh --evidence-only checks what judges read: every
verdict a committed report states, and the report text.

Each case runs verify.sh as test_verify_sh.py does (a cleared environment, a test HOME and TMPDIR, the TMPDIR empty
afterwards). A case that changes a record does it in place in a scratch clone (git clone --shared of this repository
under build/verify-test-t04e/, with this tree's verify files copied in), so the run list's paths stay the committed
ones and no tracked file is touched. T1-T7 take the run's line from the clone's own docs/verify-runs.txt, so on the
base commit (its 4-field list, its verify.sh) they fail for the reason they name, not for a bad line. T8-T10 write
7-field lines; on the base commit those fail because the columns are missing (R263: red for the missing feature).
- T1 Codex's report.json mutation (M5 K1, K2 and run_scope of logblock's report); T2 Codex's report.md FAIL-to-PASS
  edit; T3 one changed scope sentence; T4 the unmodified run list (the card's four);
- T5 an opening line; T6 a missing rule, a missing row; T7 a changed record the report is made from (R263 Q4);
- T8 the generator column decides (HEAD's run_report.py makes another report); T9 a generator that refuses is never
  EQUAL; T10 bad lines (each refusal named).
Every failure message starts with its tag (the T-04c lesson)."""

import json
import os
import re
import shutil
import subprocess
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(REPO, "build", "verify-test-t04e")
ID = "matrix-logblock-20261117T223608Z"
RUN = "docs/evidence/T-04b/runs/" + ID
ROWS = "M1,M2,M3,M4,M5"
VDIR = "docs/evidence/T-04c/verdicts/" + ID
RDIR = "docs/evidence/T-04c/reports/" + ID
SUBJ = "docs/evidence/T-04c/subjects.json"
TL = "docs/evidence/T-04c/timeline/" + ID
GEN = "2d1e7d0544f8d21e44c388bc6be3bab9e8e84b4e"   # R263 Q1: the reports' own commit
VERIFY_FILES = ("verify.sh", "host/verify_compare.py", "host/verify_report.py", "docs/verify-runs.txt",
                "host/verify_planted.py", "docs/verify-planted.txt")   # T-12b R410 item 3: the planted rows' files
REPORT_RE = re.compile(r"^  report verdicts (EQUAL|DIFFERENT)  report text (EQUAL|DIFFERENT)  "
                       r"\(made again by run_report\.py of ([0-9a-f]{7})\)")
GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def fresh(name):
    p = os.path.join(OUT, name)
    assert p.startswith(OUT + os.sep)
    if os.path.isdir(p):
        shutil.rmtree(p)
    os.makedirs(p)
    return p


def line7(gen=GEN, timeline=TL, subjects=SUBJ):
    return " ".join((RUN, ROWS, VDIR, RDIR, subjects, timeline, gen))


def listed_line(root, run_id):
    with open(os.path.join(root, "docs", "verify-runs.txt"), encoding="utf-8") as f:
        got = [l.rstrip("\n") for l in f if l.split() and not l.startswith("#")
               and l.split()[0].endswith("/" + run_id)]
    assert len(got) == 1, "the run list names %s %d times" % (run_id, len(got))
    return got[0]


def read(path):
    with open(path, "rb") as f:
        return f.read()


def write(path, data):
    with open(path, "wb") as f:
        f.write(data)


def replace_once(path, old, new):
    b = read(path)
    assert b.count(old.encode()) == 1, "%s holds %r %d times, not once" % (path, old, b.count(old.encode()))
    write(path, b.replace(old.encode(), new.encode()))


def dump_like_the_generator(d):
    """run_report.py's own JSON form, so a structural edit changes nothing else."""
    return (json.dumps(d, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def load_report(root):
    p = os.path.join(root, RDIR, "report.json")
    d = json.loads(read(p).decode("utf-8"))
    assert dump_like_the_generator(d) == read(p), "the committed report.json is not in the generator's form"
    assert d["verdicts"][4]["row"] == "M5"
    return p, d


# --- the mutations (a3.py imports these, so its record is made by the same code) ---------------------------------

def mutate_codex_json(root):
    """T1: Codex's gateA-r1 A01 mutation as its message gives it: M5's K1 and K2 to PASS with the sentence 'PASS: no
    rule broken in this row.', M5's run_scope 'No rule broken in this run.', written json.dumps(sort_keys, indent=2)."""
    p, d = load_report(root)
    m5 = d["verdicts"][-1]
    assert [(r["rule"], r["verdict"]) for r in m5["rules"] if r["rule"] in ("K1", "K2")] == [("K1", "FAIL"),
                                                                                         ("K2", "FAIL")]
    for rule in m5["rules"]:
        if rule["rule"] in ("K1", "K2"):
            rule["verdict"] = "PASS"
            rule["sentence"] = "PASS: no rule broken in this row."
    m5["run_scope"] = "No rule broken in this run."
    write(p, (json.dumps(d, sort_keys=True, indent=2) + "\n").encode("utf-8"))


def mutate_md_fail_to_pass(root):
    """T2: Codex's report.md edit, one line: M5's `- K1 No contact: **FAIL**.` made **PASS**. Returns its line number."""
    p = os.path.join(root, RDIR, "report.md")
    lines = read(p).split(b"\n")
    hit = [i for i, l in enumerate(lines) if l.startswith(b"- K1 No contact: **FAIL**.")]
    assert len(hit) == 1, hit
    assert lines[hit[0] - 2] == b"### M5", lines[hit[0] - 2]
    lines[hit[0]] = lines[hit[0]].replace(b"**FAIL**", b"**PASS**", 1)
    write(p, b"\n".join(lines))
    return hit[0] + 1


def mutate_scope(root):
    """T3: one scope sentence, in place: M5's run_scope made the PASS form."""
    replace_once(os.path.join(root, RDIR, "report.json"), '"run_scope": "No run-scope statement: K1 FAIL, K2 FAIL."',
                 '"run_scope": "No rule broken in this run: this scenario, these faults, these assumptions."')


def mutate_opening_line(root):
    """T5: the run's scope sentence among the opening lines (first_lines[4]), in place."""
    replace_once(os.path.join(root, RDIR, "report.json"),
                 '"A PASS says only that no rule broke in that row of this run."', '"Every row of this run passed."')


def mutate_drop_rule(root):
    """T6a: M5's K5 entry removed from report.json."""
    p, d = load_report(root)
    rules = d["verdicts"][4]["rules"]
    assert [r["rule"] for r in rules] == ["K1", "K2", "K3", "K4", "K5"]
    del rules[4]
    write(p, dump_like_the_generator(d))


def mutate_drop_row(root):
    """T6b: the M5 row removed from report.json's verdicts."""
    p, d = load_report(root)
    del d["verdicts"][4]
    write(p, dump_like_the_generator(d))


def mutate_record(root):
    """T7: one sentence of the committed checker row report the report is made from (VDIR/M5.md), first place only."""
    p = os.path.join(root, VDIR, "M5.md")
    b = read(p)
    old = b"still moving at 0.40 m/s"
    assert b.count(old) >= 1
    write(p, b.replace(old, b"still moving at 0.10 m/s", 1))


class Base(unittest.TestCase):
    longMessage = False   # each message is the test's own, tag first; unittest's own text would come before it

    def setUp(self):
        self.addCleanup(lambda: shutil.rmtree(OUT) if os.path.isdir(OUT) else None)
        self.home, self.tmp = fresh("home"), fresh("tmp")

    def verify(self, args, root=REPO):
        p = subprocess.run(["bash", os.path.join(root, "verify.sh")] + args, cwd=root, capture_output=True, text=True,
                           env={"PATH": "/usr/bin:/bin", "HOME": self.home, "TMPDIR": self.tmp}, timeout=1800,
                           stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout + p.stderr

    def runs(self, *lines):
        p = os.path.join(fresh("list"), "runs.txt")
        with open(p, "w", encoding="utf-8") as f:
            f.write("# a test run list\n" + "".join(l + "\n" for l in lines))
        return p

    def scratch(self):
        """A scratch clone of this repository, with this tree's verify files copied in."""
        root = os.path.join(fresh("clone"), "repo")
        subprocess.run(["git", "clone", "--quiet", "--shared", REPO, root], check=True, env=GIT_ENV,
                       capture_output=True, timeout=600)
        for rel in VERIFY_FILES:
            if os.path.isfile(os.path.join(REPO, rel)):
                shutil.copy2(os.path.join(REPO, rel), os.path.join(root, rel))
        return root

    def one(self, tag, root, line, want_rc, run_id=ID):
        """verify.sh on a one-run list: its exit must be want_rc; returns (output, the run's line, its report line)."""
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(line)], root)
        self.assertEqual(rc, want_rc, "%s: verify.sh exit %d, not %d\n%s" % (tag, rc, want_rc, out))
        self.assertEqual(os.listdir(self.tmp), [], "%s: verify.sh left files in its TMPDIR" % tag)
        run_line, report = self.lines(tag, out, run_id)
        return out, run_line, report

    def lines(self, tag, out, run_id):
        ls = out.splitlines()
        at = [i for i, l in enumerate(ls) if l.startswith(run_id + "  ")]
        self.assertEqual(len(at), 1, "%s: not one line for run %s\n%s" % (tag, run_id, out))
        nxt = ls[at[0] + 1] if at[0] + 1 < len(ls) else ""
        self.assertRegex(nxt, REPORT_RE, "%s: no report check line for run %s\n%s" % (tag, run_id, out))
        return ls[at[0]], nxt

    def bad_line(self, tag, line, why, root=REPO):
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(line)], root)
        self.assertEqual(rc, 2, "%s: verify.sh exit %d, not 2\n%s" % (tag, rc, out))
        self.assertIn("bad line", out, "%s: no 'bad line'\n%s" % (tag, out))
        self.assertIn(why, out, "%s: the refusal does not say %r\n%s" % (tag, why, out))


class CardTests(Base):
    def test_t1_codex_report_json_mutation(self):
        root = self.scratch()
        mutate_codex_json(root)
        tag = "T1 (A01, Codex's report.json mutation: M5 K1, K2 PASS where the checker says FAIL)"
        out, run_line, rep = self.one(tag, root, listed_line(root, ID), 1)
        self.assertIn("  verdicts EQUAL  ", run_line, "%s: the cell check changed: %s" % (tag, run_line))
        self.assertTrue(rep.startswith("  report verdicts DIFFERENT  report text DIFFERENT  "), "%s: %s" % (tag, rep))
        for s in ("[M5 K1: report.json says PASS, here FAIL]", "[M5 K2: report.json says PASS, here FAIL]",
                  '[M5 run scope: report.json says "No rule broken in this run.", made again "No run-scope '
                  'statement: K1 FAIL, K2 FAIL."]',
                  "[report.json: verdicts[4].rules[0].sentence, verdicts[4].rules[0].verdict, "
                  "verdicts[4].rules[1].sentence, verdicts[4].rules[1].verdict, verdicts[4].run_scope]"):
            self.assertIn(s, rep, "%s: not named: %s\n%s" % (tag, s, rep))
        self.assertIn("1 of 1 run(s) differ from the committed evidence:", out, tag)
        self.assertIn("its report states verdicts or scope sentences that are not its checker-v6 record's, or a "
                      "verdict on which the checker here is not stricter", out, tag)

    def test_t2_codex_report_md_fail_to_pass(self):
        root = self.scratch()
        n = mutate_md_fail_to_pass(root)
        tag = "T2 (A01, Codex's report.md FAIL-to-PASS edit, line %d)" % n
        out, run_line, rep = self.one(tag, root, listed_line(root, ID), 1)
        self.assertTrue(rep.startswith("  report verdicts EQUAL  report text DIFFERENT  "), "%s: %s" % (tag, rep))
        self.assertIn("[report.md: line %d, under M5]" % n, rep, "%s: %s" % (tag, rep))
        self.assertIn("its report files are not what run_report.py of 2d1e7d0 makes from the committed records", out,
                      tag)

    def test_t3_one_changed_scope_sentence(self):
        root = self.scratch()
        mutate_scope(root)
        tag = "T3 (one changed scope sentence: M5's run_scope)"
        out, run_line, rep = self.one(tag, root, listed_line(root, ID), 1)
        self.assertTrue(rep.startswith("  report verdicts DIFFERENT  report text DIFFERENT  "), "%s: %s" % (tag, rep))
        self.assertIn('[M5 run scope: report.json says "No rule broken in this run: this scenario, these faults, these '
                      'assumptions.", made again "No run-scope statement: K1 FAIL, K2 FAIL."]', rep, "%s: %s" % (tag, rep))
        self.assertIn("[report.json: verdicts[4].run_scope]", rep, "%s: %s" % (tag, rep))

    def test_t4_the_unmodified_run_list_passes(self):
        tag = "T4 (the unmodified run list)"
        with open(os.path.join(REPO, "docs", "verify-runs.txt"), encoding="utf-8") as f:
            ids = [l.split()[0].rsplit("/", 1)[1] for l in f if l.split() and not l.startswith("#")]
        self.assertEqual(len(ids), 8, "%s: the run list names %d runs" % (tag, len(ids)))
        rc, out = self.verify(["--evidence-only"])
        self.assertEqual(rc, 0, "%s: verify.sh exit %d\n%s" % (tag, rc, out))
        for i in ids:
            run_line, rep = self.lines(tag, out, i)
            self.assertRegex(run_line, r"^%s  a6 PASS  .*  verdicts EQUAL  replay SAME$" % re.escape(i), tag)
            # T-12b R410 item 1: the line goes on with the count of the report's verdicts on which checker-v8 is
            # stricter, and no difference in brackets
            self.assertRegex(rep, r"^  report verdicts EQUAL  report text EQUAL  \(made again by run_report\.py of "
                             r"2d1e7d0\)  the checker here is stricter on \d+ of the report's \d+ verdicts; \d+ "
                             r"cell\(s\) of rules the report does not state$", "%s: run %s" % (tag, i))
        self.assertIn("The 8 committed report(s) state checker-v6's verdicts; checker-v8, the checker here, is "
                      "stricter on 30 of them.", " ".join(out.split()), tag)
        self.assertIn("verify.sh, evidence-only: 8 committed run(s) were checked again on this computer", out, tag)
        self.assertIn("every report.md and report.json is byte for byte what run_report.py", " ".join(out.split()), tag)
        self.assertEqual(os.listdir(self.tmp), [], "%s: verify.sh left files in its TMPDIR" % tag)


class ConditionTests(Base):
    """Each condition of the two checks, shown failing once (the T-01 M5 lesson), and the parts R263 Q4 added."""

    def test_t5_an_opening_line(self):
        root = self.scratch()
        mutate_opening_line(root)
        tag = "T5 (the run's scope sentence among the opening lines)"
        out, run_line, rep = self.one(tag, root, listed_line(root, ID), 1)
        self.assertTrue(rep.startswith("  report verdicts DIFFERENT  report text DIFFERENT  "), "%s: %s" % (tag, rep))
        self.assertIn("[opening line 5 differs]", rep, "%s: %s" % (tag, rep))
        self.assertIn("[report.json: first_lines[4]]", rep, "%s: %s" % (tag, rep))

    def test_t6a_a_missing_rule(self):
        root = self.scratch()
        mutate_drop_rule(root)
        tag = "T6a (M5's K5 missing from report.json)"
        out, run_line, rep = self.one(tag, root, listed_line(root, ID), 1)
        self.assertIn("[M5 K5: report.json says none, here does not apply]", rep, "%s: %s" % (tag, rep))
        self.assertIn("verdicts[4].rules (4 items, made again 5)", rep, "%s: %s" % (tag, rep))

    def test_t6b_a_missing_row(self):
        root = self.scratch()
        mutate_drop_row(root)
        tag = "T6b (the M5 row missing from report.json's verdicts)"
        out, run_line, rep = self.one(tag, root, listed_line(root, ID), 1)
        self.assertIn("[report rows M1,M2,M3,M4, not the listed M1,M2,M3,M4,M5]", rep, "%s: %s" % (tag, rep))
        self.assertIn("[M5 K1: report.json says none, here FAIL]", rep, "%s: %s" % (tag, rep))

    def test_t7_a_changed_record(self):
        root = self.scratch()
        mutate_record(root)
        tag = "T7 (R263 Q4: a sentence of the verdict record the report is made from, changed here only)"
        out, run_line, rep = self.one(tag, root, listed_line(root, ID), 1)
        self.assertIn("  verdicts EQUAL  ", run_line, "%s: %s" % (tag, run_line))
        self.assertTrue(rep.startswith("  report verdicts EQUAL  report text DIFFERENT  "), "%s: %s" % (tag, rep))
        self.assertIn("[input %s/M5.md: not 2d1e7d0's]" % VDIR, rep, "%s: %s" % (tag, rep))

    def test_t8_the_generator_column_decides(self):
        head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], env=GIT_ENV, capture_output=True, text=True,
                              check=True).stdout.strip()
        tag = "T8 (the generator column: HEAD's run_report.py makes a newer report)"
        out, run_line, rep = self.one(tag, REPO, line7(gen=head), 1)
        self.assertTrue(rep.startswith("  report verdicts EQUAL  report text DIFFERENT  (made again by run_report.py "
                                       "of %s)" % head[:7]), "%s: %s" % (tag, rep))
        self.assertIn("[report.json: device_use (only made again), evidence.run_gate_sha256]", rep, "%s: %s" % (tag, rep))
        self.assertIn("[report.md: line ", rep, "%s: %s" % (tag, rep))

    def test_t9_a_generator_that_refuses(self):
        tag = "T9 (no --timeline: the generator refuses, which is never EQUAL)"
        out, run_line, rep = self.one(tag, REPO, line7(timeline="-"), 1)
        self.assertTrue(rep.startswith("  report verdicts DIFFERENT  report text DIFFERENT  "), "%s: %s" % (tag, rep))
        self.assertIn("[run_report.py of 2d1e7d0 refused (exit 1): ", rep, "%s: %s" % (tag, rep))
        self.assertIn("no --timeline was given", rep, "%s: %s" % (tag, rep))
        self.assertIn("[the scope sentences were not compared: the report was not made again]", rep, tag)

    def test_t10a_a_line_without_the_report_columns(self):
        self.bad_line("T10a (4 fields)", " ".join((RUN, ROWS, VDIR, RDIR)), "needs 7 fields")

    def test_t10b_a_short_generator(self):
        self.bad_line("T10b (generator 2d1e7d0)", line7(gen="2d1e7d0"), "is not 40 lowercase hex")

    def test_t10c_a_generator_that_is_no_commit(self):
        self.bad_line("T10c (generator 0*40)", line7(gen="0" * 40), "is not a commit of this clone")

    def test_t10d_a_generator_off_the_history(self):
        root = self.scratch()
        c = subprocess.run(["git", "-C", root, "-c", "user.name=t04e", "-c", "user.email=t04e@example.invalid",
                            "commit-tree", "HEAD^{tree}", "-m", "T10d: not on HEAD's history"], env=GIT_ENV,
                           capture_output=True, text=True, check=True).stdout.strip()
        self.bad_line("T10d (a commit that is not an ancestor of HEAD)", line7(gen=c), "is not an ancestor of HEAD",
                      root)

    def test_t10e_a_timeline_that_is_not_a_folder(self):
        self.bad_line("T10e (timeline = a file)", line7(timeline=SUBJ), "the timeline is neither - nor a folder")

    def test_t10f_subjects_that_are_not_a_file(self):
        self.bad_line("T10f (subjects = a folder)", line7(subjects=VDIR), "no subjects file")


if __name__ == "__main__":
    unittest.main()
