#!/usr/bin/env python3
"""SP-01 spec check: a draft of docs/spec-v1.md against the repository's tree and blobs at one commit.

Usage: python3 -I -B docs/evidence/SP-01/spec_check.py SPEC [--repo DIR] [--rev REV] [--final]

Design: docs/evidence/SP-01/plan.md section 3, accepted by R251 (Q1 the 45 ids, Q2 hermetic tests in tools/, Q3 WORDS,
Q7 PATH-STALE). SPEC is read from disk; everything else comes from git objects at REV, never from the working tree.
git runs by its absolute path with every GIT_* variable removed, no system or global config, --no-replace-objects and
read commands only. Nothing is written anywhere (run it with -B). Stdlib only, no network, no AI.

Output: two header lines, then one `CHECK <TAG> PASS|FAIL <detail>` line for every check in TAGS order, tag first,
whatever the earlier checks found (a check whose input is missing FAILs with "input missing"). Failure details follow on
lines indented by two spaces, each naming its spec line. Last line: `spec_check: PASS` or `spec_check: FAIL (...)`.
Exit: 2 when INPUT FAILs, on a usage error or on an internal error; else 1 when any check FAILs; else 0.
"""

import argparse
import collections
import hashlib
import os
import re
import stat
import subprocess
import sys

GIT = "/usr/bin/git"
TAGS = ("INPUT", "TRACE-TABLE", "TRACE-HEADING", "TRACE-IDS", "HEADING-UNIQUE", "S01-2-ROWS", "PATH", "PATH-LINE",
        "PATH-NEW", "PATH-BARE", "PATH-STALE", "ALLOW", "BLOCK", "WORDS", "FINAL")
SPEC_DEFAULT = "docs/spec-v1.md"          # SPEC's path at REV when SPEC lies outside the repository
ALLOWANCES = "docs/evidence/S-01/allowances.md"
CARD = "docs/tasks/SP-01.md"
RULES = "CLAUDE.md"
GUARD_NOTES = "docs/evidence/external/guard-integration-notes.md"
INPUT_BLOBS = (ALLOWANCES, CARD, RULES, GUARD_NOTES)
ALLOWANCE_IDS = frozenset(range(1, 22))   # allowances.md rows A1..A21

# The required traceability ids and, for each, its source phrase in docs/tasks/SP-01.md (the Scope list and acceptance
# item A1; plan 3.3; R251 Q1). INPUT checks every phrase is in the card at REV, so a card amendment that drops an item
# shows up as an INPUT FAIL.
REQUIRED_IDS = (
    [("R184-%d" % n, "R184 bullet %d" % n) for n in range(1, 7)]
    + [("S1", "1. **The 2D plant**"),
       ("S2", "2. **Checker rules K1-K6 and F8, in 2D**"),
       ("S3", "3. **K5 and K6:**"),
       ("S4", "4. **The timing gate**"),
       ("S5", "5. **How each doubt is closed**"),
       ("S6", "6. **Contract v5**"),
       ("S7", "7. **The scenario grammar and run termination**"),
       ("S8", "8. **One shared record format**"),
       ("S9", "9. **GUARD G1-G7**"),
       ("S10", "10. **HAM and F8:**"),
       ("S11", "11. **The report generator:**"),
       ("S12", "12. **The fault-path secpol auditor**"),
       ("S13", "13. **lab_test's role**"),
       ("S14", "14. **Controller candidates C1-C8**"),
       ("S15", "15. **The traceability table**"),
       ("P2D-1", "arc-exact or explicit integration"),
       ("P2D-2", "robot width"),
       ("P2D-3", "the scan's N and spread"),
       ("P2D-4", "signed coordinates"),
       ("P2D-5", "whether a shelf contact is K1"),
       ("P2D-6", "how K2 treats a person off the path"),
       ("P2D-7", "a goal region for K4"),
       ("P2D-8", "per-beam allowances")]
    + [("GUARD-G%d" % n, "GUARD G1-G7") for n in range(1, 8)]
    + [("OI-7", "OI-7"), ("OI-8", "OI-8"), ("OI-9", "OI-9"), ("R214-COND", "R214's condition"), ("S01-2", "S01-2"),
       ("S01-3", "S01-3"), ("O-S01-1", "O-S01-1"), ("GATEA-G3", "Gate A G3"), ("GATEA-G5A", "Gate A G5a")]
)
# R227: the four committed PASS rows the S01-2 section must name, as (run id, row label)
S01_2_PAIRS = (("matrix-ai-patch-1-20261117T224649Z", "M1"), ("lab-20261114T041215Z", "C5"),
               ("lab-20261116T155030Z", "C6"), ("lab-20261119T173829Z", "C9"))

HEADING_RE = re.compile(r"^(#{1,6}) (.+?)\s*$")
SPAN_RE = re.compile(r"`([^`\n]+)`")
PATH_RE = re.compile(r"^(new:)?([A-Za-z0-9._-]+(?:/[A-Za-z0-9._@+-]+)*/?)(?::(\d+)(?:-(\d+))?)?$")
PLACEHOLDER_MARKS = ("<", ">", "*", "{", "}", chr(0x2026), "...")    # chr(0x2026): the one-character ellipsis
LEAD_CHARS = "([\"'"
TRAIL_CHARS = ".,;)\"'"
SEPARATOR_RE = re.compile(r"^:?-+:?$")
READ_AT_RE = re.compile(r"^Line references read at: `?([0-9a-f]{7,40})`?\s*$")
DECISION_RE = re.compile(r"^D(\d+)\.(\d+) \S")
CLAUSE_RE = re.compile(r"^v5 clause (D6\.\d+)$")
ROW_ID_RE = re.compile(r"^A([1-9]\d*)$")
RULING_RE = re.compile(r"^Ruling: (pending|R\d+\b.*)$")
MARKERS = ("**Options.**", "**Evidence.**", "**Proposed:**", "**S-02 test:**")
R_NUMBER_RE = re.compile(r"\bR\d+\b")
RULE_SENTENCE_RE = re.compile(r"\b[Nn]ever write ((?:[\w-]+)(?:, [\w-]+)*(?: or [\w-]+)?)")
ALLOWANCE_ROW_RE = re.compile(r"^\| A(\d+) \|")

Heading = collections.namedtuple("Heading", "index level text")
Table = collections.namedtuple("Table", "index header rows")        # rows: [(line index, cells)]
PathRef = collections.namedtuple("PathRef", "word new path n m")     # n, m: the line range, or None


class Missing(Exception):
    """A check's input is missing; the check FAILs with "input missing"."""


class GitError(Exception):
    pass


class Result:
    def __init__(self, status, detail, notes=()):
        self.status, self.detail, self.notes = status, detail, list(notes)


def verdict(fails, detail):
    if fails:
        return Result("FAIL", "%s (%d failures)" % (detail, len(fails)), fails)
    return Result("PASS", detail)


# ---------------------------------------------------------------- the spec as Markdown lines

def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


class Spec:
    def __init__(self, text):
        lines = text.split("\n")               # not splitlines(): line numbers must match an editor's and grep's
        if lines and lines[-1] == "":
            lines.pop()
        self.lines = [l[:-1] if l.endswith("\r") else l for l in lines]
        self.fenced = []                        # a fence marker line counts as fenced
        inside = False
        for line in self.lines:
            marker = line.strip().startswith("```")
            if marker:
                inside = not inside
            self.fenced.append(marker or inside)
        self.headings = []
        for i, line in self.plain():
            m = HEADING_RE.match(line)
            if m:
                self.headings.append(Heading(i, len(m.group(1)), m.group(2).strip()))

    def plain(self, start=0, end=None):
        """(index, line) of the non-fenced lines in [start, end)."""
        end = len(self.lines) if end is None else end
        return [(i, self.lines[i]) for i in range(start, end) if not self.fenced[i]]

    def extent(self, h):
        """[start, end): the heading's line up to the next heading of the same or a higher level, or EOF."""
        for g in self.headings:
            if g.index > h.index and g.level <= h.level:
                return h.index, g.index
        return h.index, len(self.lines)

    def named(self, text):
        return [h for h in self.headings if h.text == text]

    def tables(self, start, end):
        """Runs of non-fenced lines starting with `|` whose second line is a separator row; that row is skipped."""
        found, run = [], []
        for i in range(start, end + 1):         # one past the end flushes the last run
            if i < end and not self.fenced[i] and self.lines[i].startswith("|"):
                run.append(i)
                continue
            if len(run) >= 2 and all(SEPARATOR_RE.match(c) for c in cells(self.lines[run[1]])):
                found.append(Table(run[0], cells(self.lines[run[0]]), [(j, cells(self.lines[j])) for j in run[2:]]))
            run = []
        return found


def normalise(word):
    return word.lstrip(LEAD_CHARS).rstrip(TRAIL_CHARS)


def is_placeholder(word):
    return any(mark in word for mark in PLACEHOLDER_MARKS)


def repo_path(word, top):
    """A PathRef when `word` (normalised) is a repo path: its first component is a top-level entry at REV."""
    if "://" in word:
        return None
    m = PATH_RE.match(word)
    if not m or m.group(2).split("/")[0] not in top:
        return None
    n = int(m.group(3)) if m.group(3) else None
    last = int(m.group(4)) if m.group(4) else n
    return PathRef(word, bool(m.group(1)), m.group(2), n, last)


def path_refs(spec, top):
    """Repo paths in backtick spans of non-fenced lines and in words of fenced lines, and the placeholder count."""
    refs, placeholders = [], 0
    for i, line in enumerate(spec.lines):
        if spec.fenced[i]:
            words = line.split()
        else:
            words = [w for span in SPAN_RE.findall(line) for w in span.split()]
        for raw in words:
            word = normalise(raw)
            if is_placeholder(word):
                placeholders += 1
                continue
            ref = repo_path(word, top)
            if ref:
                refs.append((i, ref))
    return refs, placeholders


def file_lines(data):
    """A blob's lines, each with its '\\n'; a last line without '\\n' counts too."""
    parts = data.split(b"\n")
    lines = [p + b"\n" for p in parts[:-1]]
    if parts[-1]:
        lines.append(parts[-1])
    return lines


def honesty_words(rules_text):
    """The words CLAUDE.md's Honesty section says never to write, read from its "never write a, b or c" sentences."""
    lines = rules_text.split("\n")
    starts = [i for i, l in enumerate(lines) if l.rstrip() == "## Honesty"]
    if not starts:
        return []
    end = next((j for j in range(starts[0] + 1, len(lines)) if lines[j].startswith("## ")), len(lines))
    section = re.sub(r"\s+", " ", " ".join(lines[starts[0]:end]))
    words = []
    for m in RULE_SENTENCE_RE.finditer(section):
        for w in re.split(r", | or ", m.group(1)):
            if w and w not in words:
                words.append(w)
    return words


# ---------------------------------------------------------------- git, read commands only

def git_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_OPTIONAL_LOCKS="0")
    return env


class Git:
    def __init__(self, repo):
        self.repo, self.env, self.cache = repo, git_env(), {}

    def run(self, *args):
        cmd = [GIT, "--no-replace-objects", "-C", self.repo] + list(args)
        try:   # restore_signals: the child gets SIGPIPE and SIGXFSZ at their defaults (P-01b lesson)
            p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               env=self.env, timeout=120, restore_signals=True)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise GitError("git %s: %s" % (args[0], e))
        return p.returncode, p.stdout

    def toplevel(self):
        rc, out = self.run("rev-parse", "--show-toplevel")
        return out.decode("utf-8", "surrogateescape").rstrip("\n") if rc == 0 else None

    def commit(self, rev):
        rc, out = self.run("rev-parse", "--verify", "--quiet", "--end-of-options", rev + "^{commit}")
        text = out.decode("ascii", "replace").strip()
        return text if rc == 0 and re.fullmatch(r"[0-9a-f]{40}", text) else None

    def kinds(self, commit):
        """Every path at the commit: 'blob', 'tree' or 'commit' (a submodule)."""
        rc, out = self.run("ls-tree", "-r", "-t", "-z", "--full-tree", commit)
        if rc != 0:
            raise GitError("git ls-tree -r %s: exit %d" % (commit, rc))
        kinds = {}
        for entry in out.split(b"\0"):
            if entry:
                meta, _, path = entry.partition(b"\t")
                kinds[path.decode("utf-8", "surrogateescape")] = meta.split(b" ")[1].decode("ascii", "replace")
        return kinds

    def top_names(self, commit):
        rc, out = self.run("ls-tree", "--name-only", "-z", "--full-tree", commit)
        if rc != 0:
            raise GitError("git ls-tree %s: exit %d" % (commit, rc))
        return {n.decode("utf-8", "surrogateescape") for n in out.split(b"\0") if n}

    def blob(self, commit, path):
        """The blob's bytes, or None when the commit has no file at that path."""
        if (commit, path) not in self.cache:
            rc, out = self.run("cat-file", "blob", "%s:%s" % (commit, path))
            self.cache[commit, path] = out if rc == 0 else None
        return self.cache[commit, path]

    def is_ancestor(self, a, b):
        rc, _ = self.run("merge-base", "--is-ancestor", a, b)
        return {0: True, 1: False}.get(rc)


# ---------------------------------------------------------------- inputs (the INPUT check)

class Context:
    def __init__(self, args):
        self.args = args
        self.problems = []          # INPUT failures
        self.spec_bytes = self.spec = None
        self.git = self.rev = self.kinds = self.top = None
        self.allowances = self.words = self.refs = None
        self.placeholders = 0
        self.spec_at_rev = "unknown"

    def need(self, *names):
        missing = [n for n in names if getattr(self, n) is None]
        if missing:
            raise Missing(", ".join(missing))
        return [getattr(self, n) for n in names] if len(names) > 1 else getattr(self, names[0])

    def load(self):
        self.load_spec()
        try:
            self.load_repo()
        except GitError as e:
            self.problems.append(str(e))
        if self.spec is not None and self.top is not None:
            self.refs, self.placeholders = path_refs(self.spec, self.top)

    def load_spec(self):
        path = self.args.spec
        try:
            if not stat.S_ISREG(os.stat(path).st_mode):     # never a FIFO or a device: nothing reads stdin
                self.problems.append("spec %s: not a regular file" % path)
                return
            with open(path, "rb") as f:
                data = f.read()
        except OSError as e:
            self.problems.append("spec %s: cannot be read (%s)" % (path, e.strerror or e))
            return
        self.spec_bytes = data
        if not data:
            self.problems.append("spec %s: empty" % path)
            return
        try:
            self.spec = Spec(data.decode("utf-8"))
        except UnicodeDecodeError as e:
            self.problems.append("spec %s: not valid UTF-8 (byte %d)" % (path, e.start))

    def load_repo(self):
        if not os.access(GIT, os.X_OK):
            self.problems.append("git: %s is missing or not executable" % GIT)
            return
        root = Git(self.args.repo or ".").toplevel()
        if not root:
            self.problems.append("repo %s: not inside a git work tree" % (self.args.repo or "."))
            return
        self.git = Git(root)
        self.rev = self.git.commit(self.args.rev)
        if self.rev is None:
            self.problems.append("rev %s: does not resolve to a commit" % self.args.rev)
            return
        self.kinds = self.git.kinds(self.rev)
        self.top = self.git.top_names(self.rev)
        texts = {}
        for path in INPUT_BLOBS:
            data = self.git.blob(self.rev, path)
            if data is None:
                self.problems.append("%s: no such file at REV" % path)
            elif not data:
                self.problems.append("%s: empty at REV" % path)
            else:
                try:
                    texts[path] = data.decode("utf-8")
                except UnicodeDecodeError:
                    self.problems.append("%s: not valid UTF-8 at REV" % path)
        if ALLOWANCES in texts:
            nums = [int(m.group(1)) for m in map(ALLOWANCE_ROW_RE.match, texts[ALLOWANCES].split("\n")) if m]
            if len(nums) == len(ALLOWANCE_IDS) and set(nums) == ALLOWANCE_IDS:
                self.allowances = ALLOWANCE_IDS
            else:
                self.problems.append("%s: %d rows A<n> (%s), expected exactly A1..A21"
                                     % (ALLOWANCES, len(nums), " ".join("A%d" % n for n in nums)))
        if CARD in texts:
            card = re.sub(r"\s+", " ", texts[CARD])
            ids_by_phrase = collections.OrderedDict()
            for rid, phrase in REQUIRED_IDS:
                ids_by_phrase.setdefault(phrase, []).append(rid)
            for phrase, rids in ids_by_phrase.items():
                if phrase not in card:
                    self.problems.append('%s: phrase "%s" (id %s) not found' % (CARD, phrase, " ".join(rids)))
        if GUARD_NOTES in texts:
            for n in range(1, 8):
                if "**G%d " % n not in texts[GUARD_NOTES]:
                    self.problems.append("%s: no **G%d rule" % (GUARD_NOTES, n))
        if RULES in texts:
            self.words = honesty_words(texts[RULES]) or None
            if self.words is None:
                self.problems.append("%s: no words found in the Honesty section's never-write sentences" % RULES)
        if self.spec_bytes is not None:
            rel = os.path.relpath(os.path.realpath(self.args.spec), os.path.realpath(root))
            if rel == os.pardir or rel.startswith(os.pardir + os.sep):
                rel = SPEC_DEFAULT
            committed = self.git.blob(self.rev, rel)
            self.spec_at_rev = "absent" if committed is None else "same" if committed == self.spec_bytes else "differs"


def check_input(ctx):
    if ctx.problems:
        return Result("FAIL", "%d problems" % len(ctx.problems), ctx.problems)
    return Result("PASS", "blobs=%d allowances=%d ids=%d guard=7 words=%d"
                  % (len(INPUT_BLOBS), len(ctx.allowances), len(REQUIRED_IDS), len(ctx.words)))


# ---------------------------------------------------------------- traceability and headings

def trace_table(spec):
    """(table, problem): the first table in the extent of the one `Traceability` heading."""
    hs = spec.named("Traceability")
    if len(hs) != 1:
        return None, "%d headings named Traceability, expected 1%s" % (
            len(hs), "".join(" (line %d)" % (h.index + 1) for h in hs))
    tables = spec.tables(*spec.extent(hs[0]))
    if not tables:
        return None, "line %d: no table under the Traceability heading" % (hs[0].index + 1)
    if tables[0].header != ["Id", "Item", "Section"]:
        return None, "line %d: header cells %s, expected Id | Item | Section" % (
            tables[0].index + 1, " | ".join(tables[0].header))
    return tables[0], None


def need_trace(ctx):
    table, _ = trace_table(ctx.need("spec"))
    if table is None:
        raise Missing("traceability table")
    return table


def check_trace_table(ctx):
    table, problem = trace_table(ctx.need("spec"))
    return verdict([problem] if problem else [], "rows=%d" % (len(table.rows) if table else 0))


def check_trace_heading(ctx):
    spec, table = ctx.need("spec"), need_trace(ctx)
    fails = []
    for i, row in table.rows:
        if len(row) != len(table.header):
            fails.append("line %d: %d cells, the header has %d" % (i + 1, len(row), len(table.header)))
            continue
        n = len(spec.named(row[2]))
        if n != 1:
            fails.append('line %d: Section "%s" is the text of %d headings, expected 1' % (i + 1, row[2], n))
    return verdict(fails, "rows=%d" % len(table.rows))


def check_trace_ids(ctx):
    table = need_trace(ctx)
    lines_by_id = collections.OrderedDict()
    for i, row in table.rows:
        lines_by_id.setdefault(row[0], []).append(i + 1)
    required = [rid for rid, _ in REQUIRED_IDS]
    header = table.index + 1
    fails = ["line %d: no row for required id %s" % (header, rid) for rid in required if rid not in lines_by_id]
    fails += ["lines %s: id %s has %d rows" % (", ".join(map(str, ls)), rid, len(ls))
              for rid, ls in lines_by_id.items() if len(ls) > 1]
    extra = [rid for rid in lines_by_id if rid not in required]
    return verdict(fails, "required=%d rows=%d extra=%d" % (len(required), len(table.rows), len(extra)))


def check_heading_unique(ctx):
    spec = ctx.need("spec")
    fails = []
    by_text, by_decision = collections.OrderedDict(), collections.OrderedDict()
    for h in spec.headings:
        by_text.setdefault(h.text, []).append(h.index + 1)
        m = DECISION_RE.match(h.text)
        if h.level == 3 and m:
            by_decision.setdefault("D%d.%d" % (int(m.group(1)), int(m.group(2))), []).append(h.index + 1)
    fails += ['lines %s: heading "%s" appears %d times' % (", ".join(map(str, ls)), text, len(ls))
              for text, ls in by_text.items() if len(ls) > 1]
    fails += ["lines %s: decision id %s is used by %d headings" % (", ".join(map(str, ls)), d, len(ls))
              for d, ls in by_decision.items() if len(ls) > 1]
    return verdict(fails, "headings=%d decisions=%d" % (len(spec.headings), len(by_decision)))


def check_s01_2_rows(ctx):
    spec, table = ctx.need("spec"), need_trace(ctx)
    rows = [(i, row) for i, row in table.rows if row[0] == "S01-2" and len(row) == len(table.header)]
    if not rows:
        return Result("FAIL", "no S01-2 row", ["line %d: no S01-2 row with three cells" % (table.index + 1)])
    i, row = rows[0]
    hs = spec.named(row[2])
    if len(hs) != 1:
        return Result("FAIL", "no section", ['line %d: S01-2 names "%s", the text of %d headings' % (
            i + 1, row[2], len(hs))])
    lines = spec.plain(*spec.extent(hs[0]))
    fails = []
    for run, label in S01_2_PAIRS:
        word = re.compile(r"\b%s\b" % re.escape(label))
        if not any(run in line and word.search(line) for _, line in lines):
            fails.append("line %d: no line in this section holds run %s with row %s" % (hs[0].index + 1, run, label))
    return verdict(fails, "pairs=%d section line %d" % (len(S01_2_PAIRS) - len(fails), hs[0].index + 1))


# ---------------------------------------------------------------- repository paths

def exists_at_rev(kinds, path):
    if path.endswith("/"):
        return kinds.get(path.rstrip("/")) == "tree"
    return path in kinds


def check_path(ctx):
    refs, kinds = ctx.need("refs", "kinds")
    old = [(i, r) for i, r in refs if not r.new]
    fails = ["line %d: %s does not exist at REV" % (i + 1, r.path) for i, r in old if not exists_at_rev(kinds, r.path)]
    return verdict(fails, "paths=%d placeholders=%d" % (len(old), ctx.placeholders))


def check_path_line(ctx):
    refs, kinds = ctx.need("refs", "kinds")
    fails, ranges = [], 0
    for i, r in refs:
        if r.n is None:
            continue
        ranges += 1
        if r.new:
            fails.append("line %d: %s: a new: path cannot carry a line range" % (i + 1, r.word))
        elif kinds.get(r.path) != "blob":
            fails.append("line %d: %s: %s is not a file at REV" % (i + 1, r.word, r.path))
        else:
            count = len(file_lines(ctx.git.blob(ctx.rev, r.path)))
            if not 1 <= r.n <= r.m <= count:
                fails.append("line %d: %s: the file has %d lines at REV" % (i + 1, r.word, count))
    return verdict(fails, "ranges=%d" % ranges)


def check_path_new(ctx):
    refs, kinds = ctx.need("refs", "kinds")
    new = [(i, r) for i, r in refs if r.new]
    fails = ["line %d: %s already exists at REV" % (i + 1, r.word) for i, r in new if r.path.rstrip("/") in kinds]
    return verdict(fails, "new=%d" % len(new))


def check_path_bare(ctx):
    spec, top = ctx.need("spec", "top")
    fails = []
    for i, line in spec.plain():
        for raw in SPAN_RE.sub(" ", line).split():
            word = normalise(raw)
            if "/" in word and repo_path(word, top):
                fails.append("line %d: repo path %s outside backticks" % (i + 1, word))
    return verdict(fails, "bare=%d" % len(fails))


def check_path_stale(ctx):
    spec, refs, rev = ctx.need("spec", "refs", "rev")
    headers = []
    for i, line in spec.plain():
        m = READ_AT_RE.match(line)
        if m:
            headers.append((i, m.group(1)))
    if len(headers) != 1:
        return Result("FAIL", "read_at=none", ["%d lines `Line references read at: <commit>`, expected 1%s" % (
            len(headers), "".join(" (line %d)" % (i + 1) for i, _ in headers))])
    line, short = headers[0]
    read_at = ctx.git.commit(short)
    if read_at is None:
        return Result("FAIL", "read_at=none", ["line %d: %s does not resolve to a commit" % (line + 1, short)])
    ancestor = ctx.git.is_ancestor(read_at, rev)
    if not ancestor:
        return Result("FAIL", "read_at=%s" % read_at, ["line %d: %s is not an ancestor of REV %s%s" % (
            line + 1, read_at, rev, "" if ancestor is False else " (merge-base failed)")])
    fails, ranges = [], 0
    for i, r in refs:
        if r.n is None or r.new:
            continue
        ranges += 1
        old, new = ctx.git.blob(read_at, r.path), ctx.git.blob(rev, r.path)
        if old is None or new is None:
            fails.append("line %d: %s: no such file at %s" % (i + 1, r.word, "read_at" if old is None else "REV"))
            continue
        old, new = file_lines(old), file_lines(new)
        if not 1 <= r.n <= r.m <= min(len(old), len(new)):
            fails.append("line %d: %s: lines outside the file (read_at %d lines, REV %d)"
                         % (i + 1, r.word, len(old), len(new)))
        elif old[r.n - 1:r.m] != new[r.n - 1:r.m]:
            fails.append("line %d: %s: the cited lines differ between read_at and REV" % (i + 1, r.word))
    return verdict(fails, "ranges=%d read_at=%s" % (ranges, read_at))


# ---------------------------------------------------------------- section 6's allowance map

def check_allow(ctx):
    spec, expected = ctx.need("spec", "allowances")
    sixes = [h for h in spec.headings if h.level == 2 and h.text.startswith("6. ")]
    if len(sixes) != 1:
        return Result("FAIL", "no section 6", ["%d level-2 headings start with '6. ', expected 1" % len(sixes)])
    tables = [t for t in spec.tables(*spec.extent(sixes[0])) if t.header[0] == "Row" and "Disposition" in t.header]
    if not tables:
        return Result("FAIL", "no allowance table", ["line %d: no table with a Row and a Disposition column" % (
            sixes[0].index + 1)])
    table = tables[0]
    col = table.header.index("Disposition")
    clauses = {h.text.split(" ")[0] for h in spec.headings if h.level == 3 and re.match(r"^D6\.\d+ ", h.text)}
    fails, seen, mapped, counts = [], collections.OrderedDict(), set(), collections.Counter()
    for i, row in table.rows:
        if len(row) != len(table.header):
            fails.append("line %d: %d cells, the header has %d" % (i + 1, len(row), len(table.header)))
            continue
        m = ROW_ID_RE.match(row[0])
        if not m:
            fails.append('line %d: first cell "%s" is not A<n>' % (i + 1, row[0]))
            continue
        n = int(m.group(1))
        seen.setdefault(n, []).append(i + 1)
        clause = CLAUSE_RE.match(row[col])
        if row[col] == "excluded":
            counts["excluded"] += 1
        elif clause and clause.group(1) in clauses:
            counts["v5_clause"] += 1
        elif clause:
            fails.append("line %d: A%d: no level-3 heading %s" % (i + 1, n, clause.group(1)))
            continue
        else:
            fails.append('line %d: A%d: Disposition "%s" is neither "excluded" nor "v5 clause D6.<m>"'
                         % (i + 1, n, row[col]))
            continue
        mapped.add(n)
    for n, lines in seen.items():
        if n not in expected:
            fails.append("line %s: A%d is not a row of %s" % (lines[0], n, ALLOWANCES))
        elif len(lines) > 1:
            fails.append("lines %s: A%d has %d rows" % (", ".join(map(str, lines)), n, len(lines)))
    fails += ["line %d: A%d has no row" % (table.index + 1, n) for n in sorted(expected) if n not in seen]
    return verdict(fails, "allowances=%d mapped=%d v5_clause=%d excluded=%d" % (
        len(expected), len(mapped & expected), counts["v5_clause"], counts["excluded"]))


# ---------------------------------------------------------------- decision blocks

def is_marker(line):
    return line.startswith(MARKERS) or line.startswith("Ruling:")


def option_items(spec, start, end):
    """Option items between two lines: from a `- (` line over its continuation lines up to the next item, a blank line,
    a fenced line or a marker. Returns [(index, text)]."""
    items = []
    for i in range(start, end):
        line = spec.lines[i]
        if spec.fenced[i] or not line.strip() or is_marker(line):
            items.append(None)
        elif line.startswith("- ("):
            items.append([i, line])
        elif items and items[-1] is not None:
            items[-1][1] += " " + line.strip()
    return [tuple(it) for it in items if it is not None]


def block_problems(spec, start, end):
    """What is wrong with the decision block whose heading is line `start`; its extent ends before `end`."""
    body = spec.plain(start + 1, end)
    at = {}
    for marker in MARKERS:
        at[marker] = next((i for i, line in body if line.startswith(marker)), None)
    missing = [mk for mk in MARKERS if at[mk] is None]
    if missing:
        return ["missing %s" % " ".join(missing)]
    order = [at[mk] for mk in MARKERS]
    if order != sorted(order):
        return ["markers out of order (lines %s)" % ", ".join(str(i + 1) for i in order)]
    problems = []
    rulings = [i for i, line in body if line.startswith("Ruling:")]
    if len(rulings) != 1:
        problems.append("%d Ruling: lines, expected 1" % len(rulings))
    for i in rulings:
        if i < at["**S-02 test:**"]:
            problems.append("line %d: Ruling: comes before **S-02 test:**" % (i + 1))
        if not RULING_RE.match(spec.lines[i].rstrip()):
            problems.append('line %d: "%s" is neither "Ruling: pending" nor "Ruling: R<n>..."' % (
                i + 1, spec.lines[i].strip()))
    items = option_items(spec, at["**Options.**"] + 1, at["**Evidence.**"])
    if len(items) < 2:
        problems.append("line %d: %d option items, expected at least 2" % (at["**Options.**"] + 1, len(items)))
    for i, text in items:
        for need in ("Costs:", "Rules out:"):
            if need not in text:
                problems.append("line %d: option item without %s" % (i + 1, need))
    evidence = []
    for i in range(at["**Evidence.**"], end):
        line = spec.lines[i]
        if i > at["**Evidence.**"] and (not line.strip() or is_marker(line) or spec.fenced[i]):
            break
        evidence.append(line)
    text = " ".join(evidence)
    if not SPAN_RE.search(text) and not R_NUMBER_RE.search(text):
        problems.append("line %d: the Evidence paragraph has no backticked citation and no R number"
                        % (at["**Evidence.**"] + 1))
    return problems


def check_block(ctx):
    spec = ctx.need("spec")
    decisions = [h for h in spec.headings if h.level == 3 and DECISION_RE.match(h.text)]
    fails, inside, pending = [], set(), 0
    for h in decisions:
        start, end = spec.extent(h)
        inside.update(range(start, end))
        decision = h.text.split(" ")[0]
        fails += ["line %d: %s: %s" % (h.index + 1, decision, p) for p in block_problems(spec, start, end)]
        pending += sum(1 for i, line in spec.plain(start, end) if line.rstrip() == "Ruling: pending")
    fails += ["line %d: Ruling: outside every decision" % (i + 1)
              for i, line in spec.plain() if line.startswith("Ruling:") and i not in inside]
    if not decisions:
        fails.append("no decision headings (### D<n>.<m> ...)")
    return verdict(fails, "decisions=%d pending=%d" % (len(decisions), pending))


# ---------------------------------------------------------------- CLAUDE.md's Honesty words (R251 Q3)

def check_words(ctx):
    spec, words = ctx.need("spec", "words")
    fails, allowed = [], []
    for w in words:
        pattern = re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(w) + r"(?![A-Za-z0-9_-])", re.IGNORECASE)
        for i, line in enumerate(spec.lines):
            for m in pattern.finditer(line):
                if line[:m.start()].count('"') % 2 == 1 and '"' in line[m.end():]:
                    allowed.append((i, m.start(), line))
                else:
                    fails.append((i, m.start(), 'line %d: "%s" outside double quotation marks' % (i + 1, m.group(0))))
    notes = [text for _, _, text in sorted(fails)]
    notes += ["allowed line %d: %s" % (i + 1, line.strip()[:160]) for i, _, line in sorted(allowed)]
    detail = "words=%d allowed=%d" % (len(words), len(allowed))
    if fails:
        return Result("FAIL", "%s (%d failures)" % (detail, len(fails)), notes)
    return Result("PASS", detail, notes)


def check_final(ctx):
    if not ctx.args.final:
        return Result("SKIP", "not requested")
    spec = ctx.need("spec")
    fails = ["line %d: Ruling: pending" % (i + 1) for i, line in spec.plain() if line.startswith("Ruling: pending")]
    if ctx.spec_at_rev != "same":
        fails.append("spec_at_rev=%s: the file read is not the one committed at REV" % ctx.spec_at_rev)
    return verdict(fails, "spec_at_rev=%s" % ctx.spec_at_rev)


CHECKS = (check_input, check_trace_table, check_trace_heading, check_trace_ids, check_heading_unique,
          check_s01_2_rows, check_path, check_path_line, check_path_new, check_path_bare, check_path_stale,
          check_allow, check_block, check_words, check_final)


def run_check(check, ctx):
    """(result, internal error?). A check never stops the others."""
    try:
        return check(ctx), False
    except Missing as e:
        return Result("FAIL", "input missing (%s)" % e), False
    except GitError as e:
        return Result("FAIL", "git error", [str(e)]), True
    except Exception as e:  # report it as this check's FAIL; the remaining checks still run
        return Result("FAIL", "internal error", ["%s: %s" % (type(e).__name__, e)]), True


def parse_args(argv):
    p = argparse.ArgumentParser(prog="spec_check.py", allow_abbrev=False,
                                description="Check a draft of docs/spec-v1.md against the repository at REV.")
    p.add_argument("spec", help="the spec file to check (read from disk)")
    p.add_argument("--repo", help="the repository (default: the git top level of the current directory)")
    p.add_argument("--rev", default="HEAD", help="the commit whose tree and blobs are read (default HEAD)")
    p.add_argument("--final", action="store_true", help="also require no pending ruling and the committed file")
    return p.parse_args(argv)


def main(argv):
    sys.stdout.reconfigure(errors="backslashreplace")
    args = parse_args(argv)
    ctx = Context(args)
    ctx.load()
    data = ctx.spec_bytes
    print("spec_check: spec=%s sha256=%s bytes=%s" % (
        args.spec, hashlib.sha256(data).hexdigest() if data is not None else "none",
        len(data) if data is not None else "none"))
    print("spec_check: rev=%s spec_at_rev=%s" % (ctx.rev or "none", ctx.spec_at_rev))
    failed, internal = [], False
    for tag, check in zip(TAGS, CHECKS):
        result, error = run_check(check, ctx)
        internal = internal or error
        print("CHECK %s %s %s" % (tag, result.status, result.detail))
        for note in result.notes:
            print("  " + note)
        if result.status == "FAIL":
            failed.append(tag)
    if failed:
        print("spec_check: FAIL (%d checks: %s)" % (len(failed), ", ".join(failed)))
    else:
        print("spec_check: PASS")
    sys.stdout.flush()
    if "INPUT" in failed or internal:
        return 2
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
