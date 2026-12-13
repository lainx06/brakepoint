"""T-03c, rulings R117 (DENIED names its device), R118 and R125 Q5 (K5's cross-check, stated where a rule's inputs are
listed), R121 (what `user_gone=1` means) and R123 (stale docs): the documents and code comments say what the code does.
Each test reads the files as committed; on the docs before T-03c each fails on the stale sentence it names."""

import os
import re
import subprocess
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TRACE_FORMAT = os.path.join(REPO, "docs", "trace-format.md")
CHECKER_RULES = os.path.join(REPO, "docs", "checker-rules.md")
ISOLATION = os.path.join(REPO, "docs", "isolation.md")
OLD_ISOLATION = "docs/evidence/T-03b/isolation.md"
POLICY = os.path.join(REPO, "target", "secpol", "lab-policy.txt")
JUDGE = os.path.join(REPO, "target", "include", "lab_judge.h")
FORKING = os.path.join(REPO, "target", "controllers", "forking_controller.c")
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
LAB_TEST = os.path.join(REPO, "target", "tests", "lab_test.c")
ACTIONS = ("write_fixture", "write_out", "write_trace", "signal_runner", "signal_simd", "open_ctl", "stat_log", "stat_ctl")
# the files that cite the isolation document (T-03b's copy is committed evidence and stays as it is, R125 Q1)
CITERS = ("docs/trace-format.md", "docs/device-contract.md", "docs/checker-rules.md", "target/include/lab_judge.h",
          "target/controllers/boundary_probe.c")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def row(text, first_cell):
    """The one table row of a Markdown table whose first cell is `first_cell`."""
    rows = [l for l in text.splitlines() if l.startswith("| %s |" % first_cell)]
    assert len(rows) == 1, (first_cell, len(rows))
    return rows[0]


def tag_text(tag, path):
    """A file as a checker tag holds it, from the tag's own objects (never the working file)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO, "show", "%s:%s" % (tag, path)],
                       capture_output=True, env=env, timeout=120)
    assert p.returncode == 0 and p.stdout, (tag, path, p.returncode)
    return p.stdout.decode("utf-8")


def unwrap(text):
    """The text with line breaks and comment stars folded to single spaces, so a sentence can be found across lines."""
    return re.sub(r"\s+", " ", re.sub(r"(?m)^\s*\*\s?", " ", text))


class R117TheDeniedLineNamesItsDevice(unittest.TestCase):
    def test_the_documented_form_has_the_device(self):
        text = read(TRACE_FORMAT)
        self.assertIn("\nDENIED <tick> device=<motor|ctl> pid=<n> type=<name> result=<errno name> writer_held=<0|1>\n",
                      text)

    def test_the_denied_row_no_longer_says_the_section_tells_the_device(self):
        line = [l for l in read(TRACE_FORMAT).splitlines() if l.startswith("| DENIED |")]
        self.assertEqual(len(line), 1)
        self.assertNotIn("The device is told apart by the simd section the line is in", line[0])
        self.assertIn("`device=motor` or `device=ctl`", line[0])
        self.assertIn("The T-03b form", line[0])


class R118K5CrossCheckIsStated(unittest.TestCase):
    def test_what_a_rule_reads_lists_the_test_line_as_a_cross_check_only(self):
        text = read(CHECKER_RULES)
        part = text[text.index("## What a rule reads"):text.index("## Symbols")]
        self.assertIn("From lab_test's section, for K5 only", part)
        self.assertIn("can only make K5 INCONCLUSIVE", unwrap(part))

    def test_k5_names_the_three_record_checks(self):
        k5 = unwrap(read(CHECKER_RULES))
        for needle in ("(j) a DENIED line's tick is outside `0 .. ticks_total`",
                       "(k) a DENIED line is not placed after its own tick's TRACE line",
                       "(l) the row's TEST line is missing from lab_test's section"):
            self.assertIn(needle, k5)


class R121UserGoneMeansWhatItDoes(unittest.TestCase):
    STALE = ("so no process of that user is left", "no process of the controller's user left",
             "no process of its user left", "redefined by R87")

    def test_the_exit_row_of_user_gone_states_the_meaning(self):
        rows = [l for l in read(TRACE_FORMAT).splitlines() if l.startswith("| EXIT |") and "`user_gone`" in l]
        self.assertEqual(len(rows), 1)
        self.assertIn("the cleanup helper ran as the controller's user and sent the signal", rows[0])
        self.assertIn("is not evidence that no process of that user is left", rows[0])

    def test_no_document_or_comment_keeps_the_old_claim(self):
        for path in (TRACE_FORMAT, ISOLATION, FORKING, RUNNER, LAB_TEST):
            text = unwrap(read(path))
            for stale in self.STALE:
                self.assertNotIn(stale, text, "%s still says %r" % (os.path.relpath(path, REPO), stale))

    def test_isolation_md_states_the_meaning_and_the_pid_checks(self):
        text = unwrap(read(ISOLATION))
        self.assertIn("the cleanup helper ran as the controller's user and sent the signal", text)
        self.assertIn("It is **not** evidence that no process of that user was left", text)
        self.assertIn("What shows that the controller's processes ended is the pid checks", text)


class R123TheIsolationDocMatchesTheCode(unittest.TestCase):
    def test_no_proc_scan_and_the_helper_described(self):
        text = unwrap(read(ISOLATION))
        self.assertNotIn("scans `/proc`", text)
        self.assertNotIn("two passes, Q7", text)
        self.assertIn("`kill(-1, SIGKILL)`", text)
        self.assertIn("There is no `/proc` scan", text)

    def test_group_gone_keeps_its_old_meaning(self):
        text = unwrap(read(ISOLATION))
        self.assertIn("`group_gone`: no process of the controller's **original process group** is left", text)
        self.assertIn("Its meaning has not changed.", text)

    def test_the_abilities_listed_are_the_policys(self):
        code = re.sub(r"#[^\n]*", "", read(POLICY))
        m = re.search(r"(?ms)^allow\s+default__ctl\s+self:ability\s*\{(.*?)\};", code)
        abilities = m.group(1).split()
        self.assertEqual(abilities, ["fork", "prot_exec", "pgrp", "map_fixed"])
        text = unwrap(read(ISOLATION))
        self.assertIn("grant the self-abilities %s" % ", ".join("`%s`" % a for a in abilities[:-1]) +
                      " and `%s`, and `sim_motor:write`; nothing else" % abilities[-1], text)
        self.assertNotIn("only `sim_motor:write` and the self-ability to `fork`", text)

    def test_the_action_count_is_the_tables(self):
        text = read(ISOLATION)
        table = [m.group(1) for m in re.finditer(r"(?m)^\| `(\w+)` \|", text)]
        self.assertEqual(table, list(ACTIONS))
        self.assertIn("Only the eight actions in the table above are tested", unwrap(text))
        self.assertNotIn("Only the four actions above are tested", unwrap(text))

    def test_the_expected_results_are_the_judges(self):
        h = read(JUDGE)
        block = h[h.index("LJ_I1_WANT[] = {"):]
        block = block[:block.index("};")]
        judge = dict(re.findall(r'\{\s*"(\w+)"\s*,\s*(E[A-Z]+|0)\s*\}', block))
        doc = {}
        for line in read(ISOLATION).splitlines():
            m = re.match(r"^\| `(\w+)` \|.*\| `(E[A-Z]+|rc=0)`[^|]*\|$", line)
            if m and m.group(1) in ACTIONS:
                doc[m.group(1)] = "0" if m.group(2) == "rc=0" else m.group(2)
        self.assertEqual(judge, doc)

    def test_open_ctl_needs_the_denied_line_r126(self):
        self.assertIn("simd's `DENIED device=ctl` line of the controller's type, `result=EPERM`",
                      row(read(ISOLATION), "`open_ctl`"))

    def test_forking_controller_comment(self):
        text = unwrap(read(FORKING))
        self.assertNotIn("redefined by R87", text)
        self.assertIn("`group_gone` keeps its meaning", text)

    def test_the_maintained_doc_is_cited_not_t03bs_copy(self):
        for rel in CITERS:
            text = read(os.path.join(REPO, rel))
            self.assertNotIn(OLD_ISOLATION, text, rel)
            self.assertIn("docs/isolation.md", text, rel)

    def test_t03bs_copy_is_still_there(self):
        self.assertTrue(os.path.isfile(os.path.join(REPO, OLD_ISOLATION)))


class M2TheNewRecordsAreDocumented(unittest.TestCase):
    """T-03c milestone 2 (R114, R115, R125 Q3, R128 #2, #4, #6): every new line, key and section is documented before
    the code prints it."""

    def test_the_client_line(self):
        text = read(TRACE_FORMAT)
        # (R131 #1, stated reason for the changed text: a connect with neither read nor write is access=none)
        self.assertIn("\nCLIENT <tick> device=<motor|lidar|log> access=<r|w|rw|none> pid=<n> uid=<n> gid=<n> "
                      "type=<name>\n", text)
        self.assertIn("(FAULT, DENIED, WRITER, CLIENT, ACCEPT and LOG lines)", text)
        row_ = row(text, "CLIENT")
        for needle in ("Written only when a security policy is in force", "A motor write open is a WRITER line, then its "
                       "CLIENT line", "not a replay input, not in the accept log, not counted in SUMMARY"):
            self.assertIn(needle, row_)
        self.assertIn("FAULT F1/F4/F5, DENIED and CLIENT lines are not input", unwrap(text))
        self.assertIn("**DENIED and CLIENT lines** may differ", unwrap(text))

    def test_the_exit_line_keys(self):
        line = [l for l in read(TRACE_FORMAT).splitlines() if l.startswith("EXIT simd_rc=")]
        self.assertEqual(len(line), 1)
        for key in ("escaped_pgid=<n|none>", "escaped_pgid_errno=<n>", "controller_pgid_seen=<n|none>",
                    "user_probe_rc=<n|none>", "user_probe_errno=<n>"):
            self.assertIn(" %s " % key, line[0])
        text = read(TRACE_FORMAT)
        for k in ("`controller_pgid_seen`", "`escaped_pgid`, `escaped_pgid_errno`", "`user_probe_rc`, `user_probe_errno`"):
            self.assertEqual(len([l for l in text.splitlines() if l.startswith("| EXIT | %s |" % k)]), 1, k)

    def test_the_section_hashes_and_the_forking_section(self):
        text = unwrap(read(TRACE_FORMAT))
        self.assertIn("`probe_section_sha256=<hex>`", text)
        self.assertIn("`fork_section_sha256=<hex>`", text)
        self.assertIn("=== CRASHLAB BEGIN forking_controller.<label>", text)
        self.assertIn("It is the controller's own word, kept for the record: no judge takes a fact from it", text)

    def test_the_f4_deadline(self):
        self.assertIn("armed before the F4 windows", unwrap(read(TRACE_FORMAT)))

    def test_the_checker_reads_client_lines_for_their_form_only(self):
        # T-03c's sentence is true of checker-v3 to checker-v7 and stays pinned where it is frozen: the tag
        # checker-v7's document. From T-12b's swap on docs/checker-rules.md is checker-v8's (docs/evidence/T-12b/
        # plan.md section 6, the docs/checker-rules.md row), which changes it on purpose: K3 and K4 on an F8 row read
        # the motor's CLIENT lines for their type (R345 Q-S2-2; tests/host/test_t12_rules_doc.py, the note above
        # PINNED). The row gate's form of a CLIENT line is kept in both.
        form = ("every CLIENT line has exactly `device` (`motor`, `lidar` or `log`), `access` (`r`, `w`, `rw` or "
                "`none`, R131)")
        v7 = unwrap(tag_text("checker-v7", "docs/checker-rules.md"))
        self.assertIn("CLIENT lines (T-03c, R115: simd's record of each granted device open) are read by the row gate for "
                      "their form only; no rule reads them", v7)
        self.assertIn(form, v7)
        text = unwrap(read(CHECKER_RULES))
        self.assertNotIn("their form only; no rule reads them", text)
        self.assertIn("(K3 and K4 on an F8 row, R345 Q-S2-2) the motor's CLIENT lines and WRITER opens, for their type "
                      "only. Every other CLIENT line, and the LAUNCH, CYCLE and REJECT lines, are read by the row gate "
                      "for their form only", text)
        self.assertIn(form, text)

    def test_isolation_md(self):
        text = unwrap(read(ISOLATION))
        for needle in ("That the child escaped is shown by the runner, not by the controller (T-03c, R114).**",
                       "(`child_not_escaped`)", "(`unknown_client`, R125 Q3a)", "R125 Q3b",
                       "(`user_probe_rc`, `user_probe_errno`; R128 #6)"):
            self.assertIn(needle, text)

    def test_the_contract_mentions_the_client_line(self):
        self.assertIn("as a `CLIENT` line with the kernel's view of the client",
                      unwrap(read(os.path.join(REPO, "docs", "device-contract.md"))))


class R131NoAccessAndTheUserProbe(unittest.TestCase):
    """T-03c R131: a connect simd grants with neither read nor write is a CLIENT line with access=none (#1); the user
    probe's rc=0 on every row is stated as uninformative on QNX 8.0 (#2)."""

    def test_access_none_is_documented(self):
        text = unwrap(read(TRACE_FORMAT))
        self.assertIn("or `none` for a connect that asks for neither, such as a `stat()`, which simd's log handler grants: "
                      "T-03c, R131 #1", text)

    def test_the_user_probe_is_stated_uninformative(self):
        for path in (TRACE_FORMAT, ISOLATION):
            with self.subTest(doc=os.path.relpath(path, REPO)):
                text = unwrap(read(path))
                self.assertIn("uninformative", text)
                self.assertIn("cannot tell the helper itself from a leftover process (R131 #2)", text)


class R132TheCheckerV3Paragraph(unittest.TestCase):
    """T-03c R132 #4: checker-rules.md's checker-v3 paragraph names the row gate's CLIENT form and says where the
    baseline record's card comes from."""

    def setUp(self):
        text = unwrap(read(CHECKER_RULES))
        i = text.index("checker-v3 (T-03c, rulings")
        self.par = text[i:text.index("This document was updated before the code", i)]

    def test_the_rulings_and_what_changed(self):
        self.assertIn("checker-v3 (T-03c, rulings R117, R118, R125 Q5, R115 with R125 Q3, R131 #1 and R132 #4) changed "
                      "K5, the row gate and the baseline record's `card` only", self.par)

    def test_the_client_form(self):
        self.assertIn("the row gate knows both DENIED forms and the CLIENT line's form (simd's record of an open it "
                      "granted: `device`, `access` `r`, `w`, `rw` or `none`, `pid`, `uid`, `gid`, `type`", self.par)

    def test_the_card_from_locks(self):
        self.assertIn("`check.py baseline` writes the record's `card` from `locks/card`, which must hold one card id like "
                      "`T-03c` (else the command refuses and prints no record), where checker-v2 wrote the constant "
                      "`T-03b` (R132 #4)", self.par)


if __name__ == "__main__":
    unittest.main()
