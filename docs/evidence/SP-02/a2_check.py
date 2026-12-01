#!/usr/bin/env python3
"""throwaway, not product code (SP-02 acceptance A2; docs/evidence/SP-02/plan.md section 6, accepted by NEXT 59).

A2: "Every row of results.md's table with FAIL or INCONCLUSIVE has a paragraph in the section naming its rule, its
change and its record (a script lists the rows and the paragraphs)."

Reads, from git's blobs at --rev (default HEAD; never the working tree):
- docs/evidence/S-02/results.md, section 1's table. A row is kept when its Verdict cell's first bold text (`**...**`)
  starts with FAIL or INCONCLUSIVE: the bold text is the verdict (E1's cell also names run 1's INCONCLUSIVE outside its
  bold PASS, which is not E1's verdict). The rules of a row are the D-names in its last cell ("Decision or spec rule
  it touches"): D<n> or D<n>.<m>, with a following " (<letter>)" kept as part of the name.
- docs/spec-v1.md's section "## Amendments from S-02 (SP-02)" (from its heading to the next "## " heading or the end).
  --spec FILE reads the spec from FILE instead (for the seed tries only; their output is marked TRY).
In that section a paragraph opens with a line starting `**E<n> (` and runs to the next such line, the next line
starting `**UNVERIFIED`, or the section's end. For each kept row it needs exactly one paragraph for that experiment,
and that paragraph must:
  (1) name every rule of the row, each as a whole name (not followed by a digit, nor by a dot and a digit);
  (2) hold "Change:";
  (3) name at least one record path under docs/evidence/ in backticks, and every repository path it names in backticks
      (a word whose first part is a top-level entry of the tree at --rev, not a placeholder holding "..." or "<"; a
      trailing ":<line>" or ":<line>-<line>" is left out) must exist at --rev (stricter than plan section 6, which
      asks for one).
It prints the rows, the paragraphs and each check, then `a2=PASS (<n> rows)` or `a2=FAIL (<what>)`. Exit 0 on PASS, 1
on FAIL, 2 on a usage or input error. git runs by its absolute path, read commands only, with an environment built for
it. Stdlib only; no QEMU, no network, no AI; writes nothing.
Usage (repository root): python3 -I -B docs/evidence/SP-02/a2_check.py [--rev REV] [--spec FILE]
"""

import argparse
import hashlib
import re
import subprocess
import sys

GIT = "/usr/bin/git"
RESULTS = "docs/evidence/S-02/results.md"
SPEC = "docs/spec-v1.md"
SECTION = "## Amendments from S-02 (SP-02)"
RULE_RE = re.compile(r"\bD\d+(?:\.\d+)?(?: \([a-z]\))?")
OPEN_RE = re.compile(r"^\*\*(E\d+) \(")
SPAN_RE = re.compile(r"`([^`\n]+)`")
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "HOME": "/nonexistent"}


def git(*args):
    p = subprocess.run([GIT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL, capture_output=True,
                       env=ENV, timeout=120)
    return p.returncode, p.stdout


def blob(rev, path):
    rc, out = git("cat-file", "blob", "%s:%s" % (rev, path))
    return out if rc == 0 else None


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def rows(text):
    """The kept rows of results.md's table: [(exp, verdict, rules, line number)], and every row as data."""
    lines = text.split("\n")
    start = next((i for i, l in enumerate(lines) if l.startswith("## 1. ")), None)
    if start is None:
        return None, []
    head = next((i for i in range(start, len(lines)) if lines[i].startswith("| Exp |")), None)
    if head is None:
        return None, []
    header = cells(lines[head])
    vcol = header.index("Verdict") if "Verdict" in header else None
    if vcol is None:
        return None, []
    kept, every = [], []
    for i in range(head + 2, len(lines)):
        if not lines[i].startswith("|"):
            break
        c = cells(lines[i])
        if len(c) != len(header):
            return None, []
        m = re.search(r"\*\*(.+?)\*\*", c[vcol])
        verdict = m.group(1) if m else ""
        rules = []
        for r in RULE_RE.findall(c[-1]):
            if r not in rules:
                rules.append(r)
        every.append((c[0], verdict, rules, i + 1))
        if verdict.startswith("FAIL") or verdict.startswith("INCONCLUSIVE"):
            kept.append((c[0], verdict, rules, i + 1))
    return kept, every


def paragraphs(text):
    """The section's E-paragraphs: [(exp, first line number, last line number, text)], or None without the section."""
    lines = text.split("\n")
    starts = [i for i, l in enumerate(lines) if l.startswith(SECTION)]
    if len(starts) != 1:
        return None
    s = starts[0]
    e = next((i for i in range(s + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    out, cur = [], None
    for i in range(s + 1, e):
        m = OPEN_RE.match(lines[i])
        if m or lines[i].startswith("**UNVERIFIED"):
            if cur:
                out.append(cur)
            cur = [m.group(1), i + 1, i + 1, [lines[i]]] if m else None
            continue
        if cur:
            cur[2] = i + 1
            cur[3].append(lines[i])
    if cur:
        out.append(cur)
    return [(x[0], x[1], x[2], "\n".join(x[3])) for x in out]


def named(rule, text):
    return re.search(r"(?<![A-Za-z0-9])" + re.escape(rule) + r"(?!\.?\d)", text) is not None


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--spec")
    a = ap.parse_args(argv)
    mark = " (TRY: --spec, not a record)" if a.spec else ""
    me = open(__file__, "rb").read()
    rc, out = git("rev-parse", "--verify", a.rev + "^{commit}")
    if rc != 0:
        print("a2=FAIL (no commit %s)%s" % (a.rev, mark))
        return 2
    rev = out.decode().strip()
    print("a2: script sha256=%s; rev=%s%s" % (hashlib.sha256(me).hexdigest(), rev, mark))
    res = blob(rev, RESULTS)
    if a.spec:
        try:
            spec = open(a.spec, "rb").read()
        except OSError as e:
            print("a2=FAIL (cannot read %s: %s)%s" % (a.spec, e.strerror, mark))
            return 2
        where = a.spec
    else:
        spec = blob(rev, SPEC)
        where = "%s at %s" % (SPEC, rev[:7])
    if not res or not spec:
        print("a2=FAIL (input missing: %s)%s" % ("results.md" if not res else where, mark))
        return 2
    print("a2: %s sha256=%s bytes=%d; %s sha256=%s bytes=%d" % (RESULTS, hashlib.sha256(res).hexdigest(), len(res),
                                                               where, hashlib.sha256(spec).hexdigest(), len(spec)))
    kept, every = rows(res.decode("utf-8"))
    if kept is None:
        print("a2=FAIL (results.md's table not read)%s" % mark)
        return 2
    for exp, verdict, rules, ln in every:
        print("a2.row %s line %d verdict=%s rules=[%s] %s" % (exp, ln, verdict.split(" ")[0].strip('"'),
                                                             ", ".join(rules), "KEPT" if (exp, verdict, rules, ln)
                                                             in kept else "not kept"))
    paras = paragraphs(spec.decode("utf-8"))
    if paras is None:
        print("a2=FAIL (the spec has not exactly one line starting %r)%s" % (SECTION, mark))
        return 1
    rc, out = git("ls-tree", "--name-only", rev)
    top = set(out.decode().split("\n")) - {""}
    for exp, s, e, _ in paras:
        print("a2.paragraph %s lines %d-%d" % (exp, s, e))
    fails = []
    for exp, verdict, rules, ln in kept:
        mine = [p for p in paras if p[0] == exp]
        if len(mine) != 1:
            fails.append("%s: %d paragraphs" % (exp, len(mine)))
            print("a2.check %s paragraphs=%d FAIL (exactly 1 needed)" % (exp, len(mine)))
            continue
        _, s, e, text = mine[0]
        flat = re.sub(r"\s+", " ", text)   # a name may be wrapped across a line break
        missing = [r for r in rules if not named(r, flat)]
        change = "Change:" in flat
        words = [w.strip("(),;.") for span in SPAN_RE.findall(text) for w in span.split()]
        paths = []
        for w in words:
            if "..." in w or "<" in w or "/" not in w or w.split("/")[0] not in top or w in paths:
                continue
            paths.append(w)
        absent = [p for p in paths if git("cat-file", "-e", "%s:%s" % (rev, re.sub(r":\d+(?:-\d+)?$", "",
                                                                                p).rstrip("/")))[0] != 0]
        records = [p for p in paths if p.startswith("docs/evidence/") and p not in absent]
        ok = not missing and change and bool(records) and not absent
        if not ok:
            fails.append(exp)
        print("a2.check %s lines %d-%d rules %d named %d%s; Change: %s; paths %d, under docs/evidence/ and present %d, "
              "absent %d%s: %s" % (exp, s, e, len(rules), len(rules) - len(missing),
                                   " (missing %s)" % ", ".join(missing) if missing else "",
                                   "yes" if change else "NO", len(paths), len(records), len(absent),
                                   " (%s)" % ", ".join(absent) if absent else "", "PASS" if ok else "FAIL"))
    extra = [p[0] for p in paras if p[0] not in [k[0] for k in kept]]
    if extra:
        print("a2: data: paragraphs for rows not kept: %s" % ", ".join(extra))
    if fails:
        print("a2=FAIL (%s)%s" % ("; ".join(fails), mark))
        return 1
    print("a2=PASS (%d rows: %s)%s" % (len(kept), " ".join(k[0] for k in kept), mark))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
