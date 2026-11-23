#!/usr/bin/env python3
"""SP-01 (R251 Q2): hermetic tests of ../spec_check.py. Each test runs the checker as a subprocess on a fixture spec
against a scratch git repository made in a folder from Python's tempfile. The tests read no file of the real repository
but spec_check.py itself, so a later card's edits cannot break them (R201). `make host-test` runs this folder
(Makefile, T-04b R136). Every assertion message starts with the tag it is about.

This file may spell CLAUDE.md's Honesty words (it builds a fixture CLAUDE.md from them); spec_check.py must not."""

import hashlib
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
SPEC_CHECK = os.path.normpath(os.path.join(HERE, "..", "spec_check.py"))
GIT = "/usr/bin/git"
GIT_ID = ["-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false"]
TAGS = ["INPUT", "TRACE-TABLE", "TRACE-HEADING", "TRACE-IDS", "HEADING-UNIQUE", "S01-2-ROWS", "PATH", "PATH-LINE",
        "PATH-NEW", "PATH-BARE", "PATH-STALE", "ALLOW", "BLOCK", "WORDS", "FINAL"]
WORDS = ["PROVEN", "verified", "safe", "secure", "guaranteed", "certified", "real-time"]
REQUIRED = (["R184-%d" % n for n in range(1, 7)] + ["S%d" % n for n in range(1, 16)]
            + ["P2D-%d" % n for n in range(1, 9)] + ["GUARD-G%d" % n for n in range(1, 8)]
            + ["OI-7", "OI-8", "OI-9", "R214-COND", "S01-2", "S01-3", "O-S01-1", "GATEA-G3", "GATEA-G5A"])
assert len(REQUIRED) == 45

# ---------------------------------------------------------------- fixture repository files

CLAUDE_MD = """# Fixture rules

## Scope
- Never write the plan twice.

## Honesty
- Verdicts: PASS / FAIL / INCONCLUSIVE only. A test never proves anything:
  never write PROVEN or verified. Never write safe, secure, guaranteed, certified or real-time in code, output or
  docs (be strictest about "real-time").
- Mark anything not run as UNVERIFIED.

## Safety of the machine
- Never write keys anywhere.
"""

CARD = """# SP-01 fixture card

## Scope
1. **The 2D plant** (plant-2d.md): its eight open choices: arc-exact or
   explicit integration; robot width; the scan's N and spread; signed coordinates; whether a shelf contact is K1;
   how K2 treats a person off the path; a goal region for K4; per-beam allowances.
2. **Checker rules K1-K6 and F8, in 2D** (R184 bullet 1), and Gate A
   G5a.
3. **K5 and K6:** (R184 bullet 3).
4. **The timing gate** (R184 bullet 2): R214's condition; S01-2; S01-3.
5. **How each doubt is closed** (R184 bullet 4), Gate A G3.
6. **Contract v5** (R184 bullet 5).
7. **The scenario grammar and run termination**.
8. **One shared record format** (R184 bullet 6).
9. **GUARD G1-G7**.
10. **HAM and F8:** both branches.
11. **The report generator:** OI-7, OI-8, OI-9.
12. **The fault-path secpol auditor**.
13. **lab_test's role** (O-S01-1).
14. **Controller candidates C1-C8**.
15. **The traceability table**.
"""

ALLOWANCES = ("# Fixture allowances\n\n| # | Clause | Range |\n|---|---|---|\n"
              + "".join("| A%d | clause %d | range |\n" % (n, n) for n in range(1, 22))
              + "\n| # | Candidate |\n|---|---|\n| C1 | candidate |\n")
GUARD = "# Fixture guard notes\n\n" + "".join("- **G%d x.** rule %d.\n" % (n, n) for n in range(1, 8))
NOTES = "".join("notes line %d\n" % n for n in range(1, 31))
FILES = {
    "CLAUDE.md": CLAUDE_MD,
    "docs/tasks/SP-01.md": CARD,
    "docs/evidence/S-01/allowances.md": ALLOWANCES,
    "docs/evidence/external/guard-integration-notes.md": GUARD,
    "docs/notes.md": NOTES,
    "host/tool.py": "print('fixture')\n",
}

# ---------------------------------------------------------------- the valid fixture spec


def section_for(rid):
    if rid in ("S4", "R214-COND", "S01-2", "S01-3"):
        return "4. The timing gate"
    if rid in ("S6", "R184-5"):
        return "6. Contract v5"
    if rid == "S9" or rid.startswith("GUARD-"):
        return "9. GUARD G1-G7"
    if rid == "S15":
        return "Traceability"
    if rid.startswith(("OI-", "O-S01", "GATEA-")):
        return "15. Notes"
    return "1. The 2D plant"


DECISIONS = """### D6.1 Mount prefix
**Options.**
- (a) A launch parameter. Costs: one manifest field. Rules out:
  nothing in 1D.
- (b) A fixed path. Costs: none. Rules out: GUARD runs.

**Evidence.** `docs/notes.md:3-4` holds both lines.

**Proposed:** (a), because the default stays.

**S-02 test:** one run with the prefix set.

{ruling}

### D6.2 Scan device
**Options.**
- (a) Eight beams. Costs: a wider record. Rules out: nothing.
- (b) One beam. Costs: none. Rules out: turning.

**Evidence.** R12 set the record size.

**Proposed:** (a).

**S-02 test:** a scan replay.

Ruling: {ruling2}
"""


def valid_spec(read_at, ruling="Ruling: pending", ruling2="R12: adopt (a)."):
    rows = "".join("| %s | item %s | %s |\n" % (rid, rid, section_for(rid)) for rid in REQUIRED)
    allow = "".join("| A%d | allowance %d | %s | reason |\n" % (n, n, "v5 clause D6.1" if n % 2 else "excluded")
                    for n in range(1, 22))
    return """# Fixture spec v1.0

Line references read at: `{read_at}`

Facts come from `docs/notes.md:7`, the folder `host/`, the file `CLAUDE.md` and `docs/evidence/<card>/report.md`.
A planned file is `new:docs/future.md`. A link is `https://example.invalid/docs/a`, and
https://example.invalid/host/b is bare. Anything not run is UNVERIFIED. The rules forbid keys in files.
The spec states the rule only as a rule: never "safe" as a claim.

## Traceability

| Id | Item | Section |
|---|---|---|
{rows}| R192 | carried: the feasibility witness | 6. Contract v5 |

## 1. The 2D plant

The plant reads `docs/notes.md:1-2`.

```sh
python3 -I host/tool.py docs/notes.md
```

## 4. The timing gate

| Run | Row | Under v8 |
|---|---|---|
| `matrix-ai-patch-1-20261117T224649Z` | M1 | INCONCLUSIVE |
| `lab-20261114T041215Z` | C5 | INCONCLUSIVE |
| `lab-20261116T155030Z` | C6 | INCONCLUSIVE |
| `lab-20261119T173829Z` | C9 | INCONCLUSIVE |

## 6. Contract v5

{decisions}
### 6.9 Allowance map

| Row | Allowance | Disposition | Reason |
|---|---|---|---|
{allow}
## 9. GUARD G1-G7

Each rule is a requirement.

## 15. Notes

Nothing more.
""".format(read_at=read_at, rows=rows, allow=allow,
           decisions=DECISIONS.format(ruling=ruling, ruling2=ruling2))


def edit(text, old, new):
    """`text` with the one occurrence of `old` replaced; the fixture must hold it exactly once."""
    assert text.count(old) == 1, "fixture edit: %r occurs %d times" % (old, text.count(old))
    return text.replace(old, new)


def line_of(text, needle):
    hits = [n for n, line in enumerate(text.split("\n"), 1) if needle in line]
    assert len(hits) == 1, "fixture: %r is on %d lines" % (needle, len(hits))
    return hits[0]


# ---------------------------------------------------------------- scratch repository and runs

def git_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_OPTIONAL_LOCKS="0")
    return env


class Run:
    def __init__(self, p):
        self.rc, self.out, self.err = p.returncode, p.stdout, p.stderr
        self.lines = p.stdout.rstrip("\n").split("\n")

    def show(self):
        return "exit %d\n%s%s" % (self.rc, self.out, self.err)

    def check_line(self, tag):
        hits = [l for l in self.lines if l.startswith("CHECK %s " % tag)]
        return hits[0] if len(hits) == 1 else None

    def notes(self, tag):
        """The indented lines after the tag's CHECK line."""
        i = self.lines.index(self.check_line(tag))
        out = []
        for line in self.lines[i + 1:]:
            if not line.startswith("  "):
                break
            out.append(line[2:])
        return out

    def failed(self):
        m = re.match(r"^spec_check: FAIL \((\d+) checks: (.*)\)$", self.lines[-1])
        return set(m.group(2).split(", ")) if m else set()


class Fixture:
    def __init__(self, root, files=None):
        self.root = root
        self.repo = os.path.join(root, "repo")
        self.specs = os.path.join(root, "specs")
        os.makedirs(self.repo)
        os.makedirs(self.specs)
        self.git("init", "-q")
        for rel, text in dict(FILES, **(files or {})).items():
            self.write(rel, text)
        self.base = self.commit("fixture base")

    def git(self, *args):
        p = subprocess.run([GIT] + GIT_ID + ["-C", self.repo] + list(args), stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, env=git_env(), timeout=60)
        if p.returncode != 0:
            raise AssertionError("fixture git %s: %s" % (" ".join(args), p.stderr))
        return p.stdout.strip()

    def write(self, rel, text):
        path = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def commit(self, msg):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", msg)
        return self.git("rev-parse", "HEAD")

    def side_commit(self):
        """A commit whose parent is the base but which no branch holds: never an ancestor of HEAD."""
        return self.git("commit-tree", self.git("rev-parse", "HEAD^{tree}"), "-p", self.base, "-m", "side")

    def check(self, text, *args, path=None, env=None, cwd=None, repo=True):
        path = path or os.path.join(self.specs, "spec.md")
        if text is not None:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        cmd = [sys.executable, "-I", "-B", SPEC_CHECK, path] + (["--repo", self.repo] if repo else []) + list(args)
        return Run(subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60,
                                  env=env, cwd=cwd))


def tree_digest(root):
    """SHA-256 over every path name and file content under root (.git included)."""
    h = hashlib.sha256()
    for d, dirs, files in os.walk(root):
        dirs.sort()
        for name in sorted(dirs + files):
            p = os.path.join(d, name)
            h.update(os.path.relpath(p, root).encode() + b"\0")
            if os.path.isfile(p) and not os.path.islink(p):
                with open(p, "rb") as f:
                    h.update(f.read())
    return h.hexdigest()


def checker_namespace():
    """spec_check.py's functions, from its source, without importing it (no bytecode is written)."""
    with open(SPEC_CHECK, encoding="utf-8") as f:
        source = f.read()
    ns = {"__name__": "spec_check_source"}
    exec(compile(source, SPEC_CHECK, "exec"), ns)
    return source, ns


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="sp01-spec-check-")
        cls.fx = Fixture(os.path.join(cls.tmp.name, "shared"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def fresh(self, name, files=None):
        return Fixture(os.path.join(self.tmp.name, name), files)

    def valid(self, fx=None, **kw):
        return valid_spec((fx or self.fx).base, **kw)

    def assert_all_ran(self, tag, run):
        for t in TAGS:
            self.assertIsNotNone(run.check_line(t), msg="%s: no single CHECK %s line:\n%s" % (tag, t, run.show()))

    def assert_fails(self, tag, run, expected, rc=1):
        """Exit `rc`, a `CHECK <tag> FAIL` line, every check ran, and exactly the `expected` checks FAILed."""
        self.assertEqual(run.rc, rc, msg="%s: exit code\n%s" % (tag, run.show()))
        self.assertTrue(run.check_line(tag) and run.check_line(tag).startswith("CHECK %s FAIL" % tag),
                        msg="%s: no CHECK %s FAIL line\n%s" % (tag, tag, run.show()))
        self.assert_all_ran(tag, run)
        self.assertEqual(run.failed(), set(expected), msg="%s: the checks that FAILed\n%s" % (tag, run.show()))

    def assert_note(self, tag, run, pattern):
        notes = run.notes(tag)
        self.assertTrue(any(re.search(pattern, n) for n in notes),
                        msg="%s: no note matching %r\n%s" % (tag, pattern, run.show()))


# ---------------------------------------------------------------- the valid spec

class Valid(Base):
    def test_valid_spec_passes_every_check(self):
        text = self.valid()
        run = self.fx.check(text)
        self.assertEqual(run.rc, 0, msg="VALID: exit code\n" + run.show())
        self.assert_all_ran("VALID", run)
        for t in TAGS[:-1]:
            self.assertTrue(run.check_line(t).startswith("CHECK %s PASS" % t), msg="VALID: %s\n%s" % (t, run.show()))
        self.assertEqual(run.check_line("FINAL"), "CHECK FINAL SKIP not requested", msg="FINAL: " + run.show())
        self.assertEqual(run.lines[-1], "spec_check: PASS", msg="VALID: last line\n" + run.show())
        data = text.encode()
        self.assertEqual(run.lines[0], "spec_check: spec=%s sha256=%s bytes=%d" % (
            os.path.join(self.fx.specs, "spec.md"), hashlib.sha256(data).hexdigest(), len(data)),
            msg="VALID: header line 1\n" + run.show())
        self.assertEqual(run.lines[1], "spec_check: rev=%s spec_at_rev=absent" % self.fx.base,
                         msg="VALID: header line 2\n" + run.show())
        self.assertIn("placeholders=1", run.check_line("PATH"), msg="PATH: " + run.show())
        self.assertIn("allowances=21 mapped=21 v5_clause=11 excluded=10", run.check_line("ALLOW"),
                      msg="ALLOW: " + run.show())
        self.assertIn("decisions=2 pending=1", run.check_line("BLOCK"), msg="BLOCK: " + run.show())
        self.assertIn("read_at=%s" % self.fx.base, run.check_line("PATH-STALE"), msg="PATH-STALE: " + run.show())
        self.assertIn("ranges=3", run.check_line("PATH-STALE"), msg="PATH-STALE: " + run.show())
        self.assertIn("required=45 rows=46 extra=1", run.check_line("TRACE-IDS"), msg="TRACE-IDS: " + run.show())
        self.assertEqual(run.check_line("WORDS"), "CHECK WORDS PASS words=7 allowed=1", msg="WORDS: " + run.show())
        n = line_of(text, '"safe"')
        self.assertEqual(run.notes("WORDS"), ["allowed line %d: %s" % (n, text.split("\n")[n - 1].strip())],
                         msg="WORDS: the allowed line is printed with its number\n" + run.show())

    def test_unverified_alone_is_not_a_banned_word(self):
        text = self.valid() + "\nUNVERIFIED and unverified are allowed unquoted.\n"
        run = self.fx.check(text)
        self.assertEqual(run.rc, 0, msg="WORDS: " + run.show())
        self.assertTrue(run.check_line("WORDS").startswith("CHECK WORDS PASS words=7 allowed=1"),
                        msg="WORDS: " + run.show())
        self.assertFalse(any("UNVERIFIED" in n or "unverified" in n for n in run.notes("WORDS")),
                         msg="WORDS: " + run.show())

    def test_git_variables_in_the_environment_are_ignored(self):
        env = dict(os.environ, GIT_DIR=os.path.join(self.tmp.name, "nowhere"), GIT_WORK_TREE=self.tmp.name,
                   GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="core.bare", GIT_CONFIG_VALUE_0="true")
        run = self.fx.check(self.valid(), env=env)
        self.assertEqual(run.rc, 0, msg="INPUT: GIT_* must not reach git\n" + run.show())

    def test_default_repo_is_the_top_level_of_the_current_directory(self):
        run = self.fx.check(self.valid(), repo=False, cwd=os.path.join(self.fx.repo, "docs"))
        self.assertEqual(run.rc, 0, msg="INPUT: default --repo\n" + run.show())
        self.assertEqual(run.lines[1], "spec_check: rev=%s spec_at_rev=absent" % self.fx.base,
                         msg="INPUT: " + run.show())

    def test_the_checker_writes_nothing(self):
        self.fx.check(self.valid())     # the test writes the spec file here, before the digest is taken
        before = tree_digest(self.fx.root)
        for args in ((), ("--final",), ("--rev", "HEAD")):
            run = self.fx.check(None, *args)
            self.assertIn(run.rc, (0, 1), msg="WRITES: " + run.show())
        self.assertEqual(tree_digest(self.fx.root), before, msg="WRITES: the scratch tree (.git included) changed")
        found = [d for d, dirs, _ in os.walk(self.fx.root) if "__pycache__" in dirs]
        self.assertEqual(found, [], msg="WRITES: __pycache__ appeared")

    def test_checker_source_does_not_spell_the_honesty_words(self):
        source, ns = checker_namespace()
        words = ns["honesty_words"](CLAUDE_MD)
        self.assertEqual(words, WORDS, msg="WORDS: the checker's parse of the fixture CLAUDE.md")
        for w in words:
            hit = re.search(r"(?<![A-Za-z0-9_-])" + re.escape(w) + r"(?![A-Za-z0-9_-])", source, re.IGNORECASE)
            self.assertIsNone(hit, msg="WORDS: spec_check.py spells a Honesty word at offset %s"
                              % (hit.start() if hit else None))

    def test_checker_required_ids_are_the_45(self):
        _, ns = checker_namespace()
        self.assertEqual([rid for rid, _ in ns["REQUIRED_IDS"]], REQUIRED, msg="TRACE-IDS: the checker's id list")
        self.assertEqual(list(ns["TAGS"]), TAGS, msg="TAGS: the checker's tag list")


# ---------------------------------------------------------------- traceability and headings

class Trace(Base):
    def test_no_traceability_heading(self):
        run = self.fx.check(edit(self.valid(), "## Traceability\n", "## Trace list\n"))
        self.assert_fails("TRACE-TABLE", run, {"TRACE-TABLE", "TRACE-HEADING", "TRACE-IDS", "S01-2-ROWS"})
        for t in ("TRACE-HEADING", "TRACE-IDS", "S01-2-ROWS"):
            self.assertIn("input missing", run.check_line(t), msg="%s: %s" % (t, run.show()))

    def test_wrong_traceability_header(self):
        run = self.fx.check(edit(self.valid(), "| Id | Item | Section |\n", "| Id | Item | Where |\n"))
        self.assert_fails("TRACE-TABLE", run, {"TRACE-TABLE", "TRACE-HEADING", "TRACE-IDS", "S01-2-ROWS"})
        self.assert_note("TRACE-TABLE", run, r"header cells Id \| Item \| Where, expected Id \| Item \| Section$")

    def test_missing_heading(self):
        text = self.valid()
        run = self.fx.check(edit(text, "## 9. GUARD G1-G7\n", ""))
        self.assert_fails("TRACE-HEADING", run, {"TRACE-HEADING"})
        self.assert_note("TRACE-HEADING", run, r'^line %d: Section "9\. GUARD G1-G7" is the text of 0 headings'
                         % line_of(text, "| GUARD-G1 |"))

    def test_required_id_row_removed(self):
        text = self.valid()
        run = self.fx.check(edit(text, "| S5 | item S5 | 1. The 2D plant |\n", ""))
        self.assert_fails("TRACE-IDS", run, {"TRACE-IDS"})
        self.assert_note("TRACE-IDS", run, r"^line %d: no row for required id S5$" % line_of(text, "| Id | Item |"))

    def test_every_required_id_is_required(self):
        text = self.valid()
        for rid in REQUIRED:
            text = edit(text, "| %s | item %s | %s |\n" % (rid, rid, section_for(rid)), "")
        run = self.fx.check(text)
        self.assert_fails("TRACE-IDS", run, {"TRACE-IDS", "S01-2-ROWS"})
        missing = {m.group(1) for n in run.notes("TRACE-IDS") for m in [re.search(r"required id (\S+)$", n)] if m}
        self.assertEqual(missing, set(REQUIRED), msg="TRACE-IDS: every one of the 45 ids is named\n" + run.show())

    def test_duplicated_id_row(self):
        text = self.valid()
        row = "| S5 | item S5 | 1. The 2D plant |\n"
        run = self.fx.check(edit(text, row, row + "| S5 | again | 15. Notes |\n"))
        self.assert_fails("TRACE-IDS", run, {"TRACE-IDS"})
        n = line_of(text, "| S5 |")
        self.assert_note("TRACE-IDS", run, r"^lines %d, %d: id S5 has 2 rows$" % (n, n + 1))

    def test_duplicated_heading(self):
        run = self.fx.check(self.valid() + "\n## 16. Appendix\n\n### 6.9 Allowance map\n\nA copy.\n")
        self.assert_fails("HEADING-UNIQUE", run, {"HEADING-UNIQUE"})
        self.assert_note("HEADING-UNIQUE", run, r'heading "6\.9 Allowance map" appears 2 times')

    def test_row_naming_a_duplicated_heading(self):
        text = self.valid()
        run = self.fx.check(text + "\n## 15. Notes\n\nA second section of the same name.\n")
        self.assert_fails("TRACE-HEADING", run, {"TRACE-HEADING", "HEADING-UNIQUE"})
        self.assert_note("TRACE-HEADING", run, r'^line %d: Section "15\. Notes" is the text of 2 headings'
                         % line_of(text, "| OI-7 |"))

    def test_duplicated_decision_id(self):
        text = self.valid()
        block = DECISIONS.split("### D6.2 Scan device\n")[1].format(ruling2="R12: adopt (a).")
        run = self.fx.check(edit(text, "### 6.9 Allowance map\n", "### D6.2 Scan device, again\n" + block
                                 + "\n### 6.9 Allowance map\n"))
        self.assert_fails("HEADING-UNIQUE", run, {"HEADING-UNIQUE"})
        self.assert_note("HEADING-UNIQUE", run, r"decision id D6\.2 is used by 2 headings")

    def test_s01_2_pair_removed(self):
        run = self.fx.check(edit(self.valid(), "| `lab-20261116T155030Z` | C6 | INCONCLUSIVE |\n", ""))
        self.assert_fails("S01-2-ROWS", run, {"S01-2-ROWS"})
        self.assert_note("S01-2-ROWS", run, r"run lab-20261116T155030Z with row C6$")

    def test_s01_2_label_is_a_whole_word(self):
        run = self.fx.check(edit(self.valid(), "| `lab-20261116T155030Z` | C6 |", "| `lab-20261116T155030Z` | C61 |"))
        self.assert_fails("S01-2-ROWS", run, {"S01-2-ROWS"})


# ---------------------------------------------------------------- repository paths

class Paths(Base):
    def test_bad_path(self):
        text = self.valid()
        run = self.fx.check(edit(text, "the folder `host/`", "the folder `host/missing/`"))
        self.assert_fails("PATH", run, {"PATH"})
        self.assert_note("PATH", run, r"^line %d: host/missing/ does not exist at REV$" % line_of(text, "`host/`"))

    def test_bad_path_in_a_fenced_block(self):
        text = self.valid()
        run = self.fx.check(edit(text, "host/tool.py docs/notes.md", "host/missing.py docs/notes.md"))
        self.assert_fails("PATH", run, {"PATH"})
        self.assert_note("PATH", run, r"^line %d: host/missing\.py does not exist" % line_of(text, "host/tool.py"))

    def test_placeholders_are_counted_not_checked(self):
        # one mark per word, so dropping any one mark from the checker changes the count
        words = ["docs/<card", "docs/card>", "docs/*.md", "docs/{a", "docs/a}", "docs/x" + chr(0x2026), "docs/x...md"]
        run = self.fx.check(edit(self.valid(), "Nothing more.\n", "Nothing more: %s.\n"
                                 % ", ".join("`%s`" % w for w in words)))
        self.assertEqual(run.rc, 0, msg="PATH: placeholders are never checked\n" + run.show())
        self.assertIn("placeholders=%d" % (1 + len(words)), run.check_line("PATH"), msg="PATH: " + run.show())

    def test_file_cited_as_a_directory(self):
        run = self.fx.check(edit(self.valid(), "the file `CLAUDE.md`", "the file `CLAUDE.md/`"))
        self.assert_fails("PATH", run, {"PATH"})

    def test_line_range_beyond_the_file(self):
        text = self.valid()
        run = self.fx.check(edit(text, "`docs/notes.md:7`", "`docs/notes.md:29-31`"))
        self.assert_fails("PATH-LINE", run, {"PATH-LINE", "PATH-STALE"})
        self.assert_note("PATH-LINE", run, r"^line %d: docs/notes\.md:29-31: the file has 30 lines at REV$"
                         % line_of(text, "`docs/notes.md:7`"))

    def test_last_line_of_the_file_is_inside(self):
        run = self.fx.check(edit(self.valid(), "`docs/notes.md:7`", "`docs/notes.md:30`"))
        self.assertEqual(run.rc, 0, msg="PATH-LINE: line 30 of 30\n" + run.show())

    def test_new_path_with_a_line_suffix(self):
        run = self.fx.check(edit(self.valid(), "`new:docs/future.md`", "`new:docs/future.md:3`"))
        self.assert_fails("PATH-LINE", run, {"PATH-LINE"})
        self.assert_note("PATH-LINE", run, r"new:docs/future\.md:3: a new: path cannot carry a line range")

    def test_new_path_that_exists(self):
        run = self.fx.check(edit(self.valid(), "`new:docs/future.md`", "`new:docs/notes.md`"))
        self.assert_fails("PATH-NEW", run, {"PATH-NEW"})
        self.assert_note("PATH-NEW", run, r"new:docs/notes\.md already exists at REV")

    def test_bare_repo_path(self):
        text = self.valid()
        run = self.fx.check(edit(text, "Nothing more.\n", "Nothing more; see (docs/notes.md).\n"))
        self.assert_fails("PATH-BARE", run, {"PATH-BARE"})
        self.assert_note("PATH-BARE", run, r"^line %d: repo path docs/notes\.md outside backticks$"
                         % line_of(text, "Nothing more."))


class Stale(Base):
    def notes_with(self, changed_line):
        return NOTES.replace("notes line %d\n" % changed_line, "notes line %d, changed\n" % changed_line)

    def test_cited_range_changed_after_read_at(self):
        fx = self.fresh("stale")
        text = self.valid(fx)
        fx.write("docs/notes.md", self.notes_with(20))
        fx.commit("change a line no range cites")
        run = fx.check(text)
        self.assertEqual(run.rc, 0, msg="PATH-STALE: a change outside the cited ranges\n" + run.show())
        fx.write("docs/notes.md", self.notes_with(3))
        head = fx.commit("change a cited line")
        run = fx.check(text, "--rev", head)
        self.assert_fails("PATH-STALE", run, {"PATH-STALE"})
        self.assert_note("PATH-STALE", run, r"^line %d: docs/notes\.md:3-4: the cited lines differ"
                         % line_of(text, "**Evidence.** `docs/notes.md:3-4`"))
        run = fx.check(text, "--rev", fx.base)
        self.assertEqual(run.rc, 0, msg="PATH-STALE: at REV = read_at nothing is stale\n" + run.show())

    def test_cited_file_added_after_read_at(self):
        fx = self.fresh("added")
        text = edit(self.valid(fx), "Nothing more.\n", "Nothing more; see `docs/later.md:1`.\n")
        fx.write("docs/later.md", "a later file\n")
        fx.commit("add a file after the read_at commit")
        run = fx.check(text)
        self.assert_fails("PATH-STALE", run, {"PATH-STALE"})
        self.assert_note("PATH-STALE", run, r"docs/later\.md:1: no such file at read_at$")

    def test_missing_header_line(self):
        run = self.fx.check(edit(self.valid(), "Line references read at: `%s`\n" % self.fx.base, ""))
        self.assert_fails("PATH-STALE", run, {"PATH-STALE"})

    def test_two_header_lines(self):
        line = "Line references read at: `%s`\n" % self.fx.base
        run = self.fx.check(edit(self.valid(), line, line + line))
        self.assert_fails("PATH-STALE", run, {"PATH-STALE"})

    def test_short_hash_header(self):
        run = self.fx.check(edit(self.valid(), "`%s`" % self.fx.base, self.fx.base[:7]))
        self.assertEqual(run.rc, 0, msg="PATH-STALE: a 7-hex header without backticks\n" + run.show())

    def test_header_names_a_commit_that_is_not_an_ancestor(self):
        fx = self.fresh("side")
        side = fx.side_commit()
        run = fx.check(valid_spec(side))
        self.assert_fails("PATH-STALE", run, {"PATH-STALE"})
        self.assert_note("PATH-STALE", run, r"%s is not an ancestor of REV" % side)

    def test_header_names_no_commit(self):
        run = self.fx.check(edit(self.valid(), "`%s`" % self.fx.base, "`%s`" % ("0" * 40)))
        self.assert_fails("PATH-STALE", run, {"PATH-STALE"})


# ---------------------------------------------------------------- section 6's allowance map

class Allow(Base):
    def test_allowance_row_removed(self):
        run = self.fx.check(edit(self.valid(), "| A5 | allowance 5 | v5 clause D6.1 | reason |\n", ""))
        self.assert_fails("ALLOW", run, {"ALLOW"})
        self.assert_note("ALLOW", run, r"A5 has no row$")

    def test_disposition_names_no_clause(self):
        run = self.fx.check(edit(self.valid(), "| A5 | allowance 5 | v5 clause D6.1 |",
                                 "| A5 | allowance 5 | v5 clause D6.99 |"))
        self.assert_fails("ALLOW", run, {"ALLOW"})
        self.assert_note("ALLOW", run, r"A5: no level-3 heading D6\.99$")

    def test_disposition_not_of_either_form(self):
        run = self.fx.check(edit(self.valid(), "| A6 | allowance 6 | excluded |", "| A6 | allowance 6 | later |"))
        self.assert_fails("ALLOW", run, {"ALLOW"})

    def test_extra_allowance_row(self):
        run = self.fx.check(edit(self.valid(), "| A21 | allowance 21 | v5 clause D6.1 | reason |\n",
                                 "| A21 | allowance 21 | v5 clause D6.1 | reason |\n| A22 | x | excluded | r |\n"))
        self.assert_fails("ALLOW", run, {"ALLOW"})
        self.assert_note("ALLOW", run, r"A22 is not a row of docs/evidence/S-01/allowances\.md$")

    def test_two_section_six_headings(self):
        run = self.fx.check(self.valid() + "\n## 6. Appendix\n\nMore.\n")
        self.assert_fails("ALLOW", run, {"ALLOW"})
        self.assert_note("ALLOW", run, r"^2 level-2 headings start with '6\. ', expected 1$")

    def test_row_with_an_extra_pipe(self):
        # cells are split on every `|`, so an escaped pipe in a cell shows as a cell-count FAIL, never a misread
        run = self.fx.check(edit(self.valid(), "| A7 | allowance 7 |", "| A7 | allowance \\| 7 |"))
        self.assert_fails("ALLOW", run, {"ALLOW"})
        self.assert_note("ALLOW", run, r"^line \d+: 5 cells, the header has 4$")

    def test_duplicated_allowance_row(self):
        row = "| A3 | allowance 3 | v5 clause D6.1 | reason |\n"
        run = self.fx.check(edit(self.valid(), row, row + "| A3 | again | excluded | r |\n"))
        self.assert_fails("ALLOW", run, {"ALLOW"})
        self.assert_note("ALLOW", run, r"A3 has 2 rows$")


# ---------------------------------------------------------------- decision blocks

class Block(Base):
    def test_missing_options_marker(self):
        text = self.valid()
        head, tail = text.split("### D6.2", 1)
        run = self.fx.check(edit(head, "**Options.**\n", "") + "### D6.2" + tail)
        self.assert_fails("BLOCK", run, {"BLOCK"})
        self.assert_note("BLOCK", run, r"^line %d: D6\.1: missing \*\*Options\.\*\*$" % line_of(text, "### D6.1"))

    def test_option_without_rules_out(self):
        run = self.fx.check(edit(self.valid(), " Rules out: turning.", ""))
        self.assert_fails("BLOCK", run, {"BLOCK"})
        self.assert_note("BLOCK", run, r"D6\.2: line \d+: option item without Rules out:$")

    def test_only_one_option(self):
        run = self.fx.check(edit(self.valid(), "- (b) One beam. Costs: none. Rules out: turning.\n", ""))
        self.assert_fails("BLOCK", run, {"BLOCK"})
        self.assert_note("BLOCK", run, r"D6\.2: line \d+: 1 option items, expected at least 2$")

    def test_malformed_ruling(self):
        run = self.fx.check(self.valid(ruling2="maybe"))
        self.assert_fails("BLOCK", run, {"BLOCK"})
        self.assert_note("BLOCK", run, r'D6\.2: line \d+: "Ruling: maybe" is neither')

    def test_ruling_outside_every_decision(self):
        text = edit(self.valid(), "Nothing more.\n", "Nothing more.\n\nRuling: pending\n")
        run = self.fx.check(text)
        self.assert_fails("BLOCK", run, {"BLOCK"})
        last = len(text.rstrip("\n").split("\n"))
        self.assert_note("BLOCK", run, r"^line %d: Ruling: outside every decision$" % last)

    def test_markers_out_of_order(self):
        run = self.fx.check(edit(self.valid(), "**Proposed:** (a).\n\n**S-02 test:** a scan replay.\n",
                                 "**S-02 test:** a scan replay.\n\n**Proposed:** (a).\n"))
        self.assert_fails("BLOCK", run, {"BLOCK"})
        self.assert_note("BLOCK", run, r"D6\.2: markers out of order")

    def test_two_ruling_lines(self):
        run = self.fx.check(self.valid(ruling2="R12: adopt (a).\nRuling: R13: adopt (b)."))
        self.assert_fails("BLOCK", run, {"BLOCK"})
        self.assert_note("BLOCK", run, r"D6\.2: 2 Ruling: lines, expected 1$")

    def test_ruling_before_the_s02_test(self):
        run = self.fx.check(edit(self.valid(), "**S-02 test:** a scan replay.\n\nRuling: R12: adopt (a).\n",
                                 "Ruling: R12: adopt (a).\n\n**S-02 test:** a scan replay.\n"))
        self.assert_fails("BLOCK", run, {"BLOCK"})
        self.assert_note("BLOCK", run, r"D6\.2: line \d+: Ruling: comes before \*\*S-02 test:\*\*$")

    def test_evidence_without_citation(self):
        run = self.fx.check(edit(self.valid(), "**Evidence.** R12 set the record size.", "**Evidence.** It is so."))
        self.assert_fails("BLOCK", run, {"BLOCK"})
        self.assert_note("BLOCK", run, r"D6\.2: line \d+: the Evidence paragraph has no backticked citation")

    def test_no_decisions_at_all(self):
        # stricter than the brief: a spec with no decision headings has nothing BLOCK could check, so it is a FAIL
        text = self.valid().replace("### D6.1 ", "### X6.1 ").replace("### D6.2 ", "### X6.2 ")
        text = edit(edit(text, "Ruling: pending\n", ""), "Ruling: R12: adopt (a).\n", "")
        text = text.replace("v5 clause D6.1", "excluded")
        run = self.fx.check(text)
        self.assert_fails("BLOCK", run, {"BLOCK"})
        self.assert_note("BLOCK", run, r"^no decision headings")


# ---------------------------------------------------------------- words and --final

class Words(Base):
    def test_unquoted_banned_words(self):
        text = (self.valid() + '\nThe plant is safe.\nA "quoted" word then verified.\nSecure before "a quote".\n'
                'An open "quote, then certified and no closing one.\n'
                "```text\nreal-time inside a fence\n```\n")
        run = self.fx.check(text)
        self.assert_fails("WORDS", run, {"WORDS"})
        lines = text.split("\n")
        for needle, found in (("The plant is safe.", "safe"), ("then verified", "verified"),
                              ("Secure before", "Secure"), ("then certified", "certified"),
                              ("real-time inside", "real-time")):
            n = lines.index(next(l for l in lines if needle in l)) + 1
            self.assert_note("WORDS", run, r'^line %d: "%s" outside double quotation marks$' % (n, found))
        self.assert_note("WORDS", run, r"^allowed line %d: " % line_of(text, '"safe"'))

    def test_final_with_a_pending_ruling(self):
        fx = self.fresh("final-pending")
        fx.write("docs/spec-v1.md", self.valid(fx))
        fx.commit("spec with a pending ruling")
        run = fx.check(None, "--final", path=os.path.join(fx.repo, "docs", "spec-v1.md"))
        self.assertIn("spec_at_rev=same", run.lines[1], msg="FINAL: " + run.show())
        self.assert_fails("FINAL", run, {"FINAL"})
        self.assert_note("FINAL", run, r"^line \d+: Ruling: pending$")

    def test_final_with_a_spec_that_differs_from_rev(self):
        fx = self.fresh("final-differs")
        text = self.valid(fx, ruling="Ruling: R999: adopt (a).")
        fx.write("docs/spec-v1.md", text)
        fx.commit("spec, every ruling given")
        run = fx.check(text + "\nOne more line.\n", "--final", path=os.path.join(fx.repo, "docs", "spec-v1.md"))
        self.assertIn("spec_at_rev=differs", run.lines[1], msg="FINAL: " + run.show())
        self.assert_fails("FINAL", run, {"FINAL"})
        self.assert_note("FINAL", run, r"^spec_at_rev=differs")

    def test_final_on_a_committed_spec_with_every_ruling(self):
        fx = self.fresh("final-pass")
        fx.write("docs/spec-v1.md", self.valid(fx, ruling="Ruling: R999: adopt (a)."))
        fx.commit("spec, every ruling given")
        run = fx.check(None, "--final", path=os.path.join(fx.repo, "docs", "spec-v1.md"))
        self.assertEqual(run.rc, 0, msg="FINAL: " + run.show())
        self.assertEqual(run.check_line("FINAL"), "CHECK FINAL PASS spec_at_rev=same", msg="FINAL: " + run.show())
        self.assertIn("pending=0", run.check_line("BLOCK"), msg="BLOCK: " + run.show())


# ---------------------------------------------------------------- INPUT (exit 2)

class Input(Base):
    def test_allowances_with_20_rows(self):
        fx = self.fresh("allow20", {"docs/evidence/S-01/allowances.md":
                                    edit(ALLOWANCES, "| A21 | clause 21 | range |\n", "")})
        run = fx.check(self.valid(fx))
        self.assert_fails("INPUT", run, {"INPUT", "ALLOW"}, rc=2)
        self.assert_note("INPUT", run, r"allowances\.md: 20 rows A<n>")
        self.assertIn("input missing", run.check_line("ALLOW"), msg="ALLOW: " + run.show())

    def test_card_missing_one_phrase(self):
        fx = self.fresh("card", {"docs/tasks/SP-01.md": edit(CARD, "per-beam allowances", "per-beam limits")})
        run = fx.check(self.valid(fx))
        self.assert_fails("INPUT", run, {"INPUT"}, rc=2)
        self.assert_note("INPUT", run, r'phrase "per-beam allowances" \(id P2D-8\) not found$')

    def test_every_phrase_is_looked_for(self):
        fx = self.fresh("card-empty", {"docs/tasks/SP-01.md": "# A card with none of the phrases\n"})
        run = fx.check(self.valid(fx))
        self.assert_fails("INPUT", run, {"INPUT"}, rc=2)
        named = {rid for n in run.notes("INPUT") for m in [re.search(r"\(id ([^)]*)\)", n)] if m
                 for rid in m.group(1).split()}
        self.assertEqual(named, set(REQUIRED), msg="INPUT: every id's phrase is checked\n" + run.show())

    def test_empty_spec(self):
        run = self.fx.check("")
        self.assertEqual(run.rc, 2, msg="INPUT: " + run.show())
        self.assertTrue(run.check_line("INPUT").startswith("CHECK INPUT FAIL"), msg="INPUT: " + run.show())
        self.assert_all_ran("INPUT", run)
        self.assert_note("INPUT", run, r"empty$")

    def test_spec_that_is_not_a_regular_file(self):
        # a FIFO would block a reader for ever: the checker must refuse it before opening it
        fifo = os.path.join(self.fx.root, "spec.fifo")
        os.mkfifo(fifo)
        try:
            run = self.fx.check(None, path=fifo)
        finally:
            os.unlink(fifo)
        self.assertEqual(run.rc, 2, msg="INPUT: " + run.show())
        self.assert_all_ran("INPUT", run)
        self.assert_note("INPUT", run, r"not a regular file$")

    def test_guard_rule_missing(self):
        fx = self.fresh("guard", {"docs/evidence/external/guard-integration-notes.md":
                                  edit(GUARD, "- **G4 x.** rule 4.\n", "")})
        run = fx.check(self.valid(fx))
        self.assert_fails("INPUT", run, {"INPUT"}, rc=2)
        self.assert_note("INPUT", run, r"no \*\*G4 rule$")

    def test_unresolvable_rev(self):
        run = self.fx.check(self.valid(), "--rev", "no-such-branch")
        self.assertEqual(run.rc, 2, msg="INPUT: " + run.show())
        self.assert_all_ran("INPUT", run)
        self.assert_note("INPUT", run, r"rev no-such-branch: does not resolve to a commit$")


if __name__ == "__main__":
    unittest.main()
