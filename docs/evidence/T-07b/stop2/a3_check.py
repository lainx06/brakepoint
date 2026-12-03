#!/usr/bin/env python3
"""throwaway, not product code (T-07b stop 2, the card's acceptance A3; NEXT 77 step 3).

A3: "a script lists each item of scope 2 and finds its paragraph"; NEXT 77: "a script that lists R344's items and finds
each paragraph (each naming its rulings and an existing record path)".

Reads, from git's blobs and tree at --rev (default HEAD; never the working tree):
- docs/tasks/T-07b.md: R344's bullet "Stop 2's amendment" (under the heading "## E3 ruling (R344"). Its list is the
  text after "states, each paragraph naming its rulings and records: " up to the bullet's last full stop, split at
  every semicolon outside parentheses; a leading "and " is dropped. These are R344's items, numbered 1.. in that
  order. Each item's rulings are the R numbers its own text names, plus R344, plus the ones in RULINGS_EXTRA below
  (R344's other bullets name them for that item). Each item's terms are its own D-names (D<n>.<m> with a following
  " (<letter>)"), its own code spans, and the phrases in TERMS below; every TERMS phrase must itself be in the item's
  text at --rev (so the table cannot drift from the card).
- docs/spec-v1.md's section "## Amendments from E3 (T-07b), 2026-12-02". --spec FILE reads the spec from FILE instead
  (the record made before the commit, on the working tree's file, whose SHA-256 the output prints beside the blob's
  at --rev; and the seed tries, run with --try). --card FILE (the seed tries only, with --try) reads the card from
  FILE instead of its blob at --rev.
In the section a paragraph opens with a line starting `**Item <n>, ` and runs to the next such line, the next line
starting `**UNVERIFIED`, or the section's end. The checks:
  (0) the section is the end of the file, appended to docs/spec-v1.md as committed at BASE (8a91f80, R344's commit):
      the file is that blob byte for byte, then the section's heading line, and no later line starts "## ";
  (1) R344's list has 6 items (the count R344's bullet gives today; any other count is a FAIL of the reading);
  (2) each item has exactly one paragraph, and no paragraph names an item number outside 1..6;
  (3) each paragraph names every ruling of its item as a whole name (R<n> not followed by a digit);
  (4) each paragraph holds every term of its item (white space made one space);
  (5) each paragraph holds the labels "Change:", "Why:", "Rulings:" and "Records:" (or "Record:");
  (6) each paragraph names at least one record path under docs/evidence/ in backticks, and every repository path it
      names in backticks (a word whose first part is a top-level entry of the tree at --rev, not a placeholder holding
      "..." or "<"; a trailing ":<line>" or ":<line>-<line>" left out) exists at --rev;
  (7) each paragraph holds at least one command in backticks (a span starting "python3 " or "bash ") whose script
      (its first word with a "/" ending ".py" or ".sh") exists at --rev.
Prints the items, the paragraphs and one line per item, then `a3=PASS (6 items)` or `a3=FAIL (<what>)`. Exit 0 on PASS,
1 on FAIL, 2 on a usage or input error. git runs by its absolute path, read commands only, with an environment built
for it. Stdlib only; no QEMU, no network, no AI; writes nothing.
Usage (repository root): python3 -I -B docs/evidence/T-07b/stop2/a3_check.py [--rev REV] [--spec FILE] [--try]
       (seed tries: ... --card FILE --try)
"""

import argparse
import hashlib
import re
import subprocess
import sys

GIT = "/usr/bin/git"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "HOME": "/nonexistent"}
CARD = "docs/tasks/T-07b.md"
SPEC = "docs/spec-v1.md"
BASE = "8a91f80"
SECTION = "## Amendments from E3 (T-07b), 2026-12-02"
RULING_HEAD = "## E3 ruling (R344"
BULLET = "- **Stop 2's amendment**"
LIST_LEAD = "states, each paragraph naming its rulings and records: "
N_ITEMS = 6
# R344's other bullets name these for the item: its first bullet ("R256's ruling on section 10", for D10.1 (a)), R327
# (the install that bullet's PASS rests on) and R340 (the read stop's ruling, which holds read-stop S3).
RULINGS_EXTRA = {1: ["R256", "R327"], 5: ["R340"]}
# Phrases of each item's own text that its paragraph must hold (each checked to be in the item's text at --rev).
TERMS = {1: ["SP-02 E3 paragraph"],
         2: ["K8", "T-12"],
         3: ["R328 item 3"],
         4: ["R332 Q-L1 (a)", "R334's order", "configuration file", "P1", "R342's two statements",
             "HAM never opens the motor", "checked per run"],
         5: ["process group", "read-stop S3", "stop 3"],
         6: ["README", "plain words", "R342's sentence", "never a QNX part"]}
LABELS = ["Change:", "Why:", "Rulings:"]
OPEN_RE = re.compile(r"^\*\*Item (\d+), ")
RULE_RE = re.compile(r"\bD\d+(?:\.\d+)?(?: \([a-z]\))?")
RNUM_RE = re.compile(r"\bR\d+(?!\d)")
SPAN_RE = re.compile(r"`([^`\n]+)`")


def git(*args):
    p = subprocess.run([GIT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL, capture_output=True,
                       env=ENV, timeout=120)
    return p.returncode, p.stdout


def blob(rev, path):
    rc, out = git("cat-file", "blob", "%s:%s" % (rev, path))
    return out if rc == 0 else None


def flat(s):
    return re.sub(r"\s+", " ", s).strip()


def items(card):
    """R344's items: [(n, text)], or (None, reason)."""
    lines = card.split("\n")
    heads = [i for i, l in enumerate(lines) if l.startswith(RULING_HEAD)]
    if len(heads) != 1:
        return None, "%d headings starting %r" % (len(heads), RULING_HEAD)
    end = next((i for i in range(heads[0] + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    starts = [i for i in range(heads[0] + 1, end) if lines[i].startswith(BULLET)]
    if len(starts) != 1:
        return None, "%d bullets starting %r" % (len(starts), BULLET)
    body = [lines[starts[0]]]
    for i in range(starts[0] + 1, end):
        if not lines[i].startswith("  "):
            break
        body.append(lines[i])
    text = flat("\n".join(body))
    at = text.find(LIST_LEAD)
    if at < 0:
        return None, "no %r in the bullet" % LIST_LEAD
    rest = text[at + len(LIST_LEAD):]
    if not rest.endswith("."):
        return None, "the bullet does not end with a full stop"
    rest = rest[:-1]
    out, depth, cur = [], 0, []
    for ch in rest:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == ";" and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    res = []
    for k, t in enumerate(out, 1):
        t = t.strip()
        if t.startswith("and "):
            t = t[4:]
        res.append((k, t))
    return res, None


def paragraphs(lines, s, e):
    """[(n, first line number, last line number, text)] for the openers in lines[s+1:e]; bad openers too."""
    out, cur = [], None
    for i in range(s + 1, e):
        m = OPEN_RE.match(lines[i])
        if m or lines[i].startswith("**UNVERIFIED"):
            if cur:
                out.append(cur)
            cur = [int(m.group(1)), i + 1, i + 1, [lines[i]]] if m else None
            continue
        if cur:
            cur[2] = i + 1
            cur[3].append(lines[i])
    if cur:
        out.append(cur)
    for c in out:   # a paragraph ends at its last line that is not blank
        while c[3] and c[3][-1].strip() == "":
            c[3].pop()
            c[2] -= 1
    return [(c[0], c[1], c[2], "\n".join(c[3])) for c in out]


def named(name, text):
    return re.search(r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?!\d)", text) is not None


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--spec")
    ap.add_argument("--card")
    ap.add_argument("--try", dest="trial", action="store_true")
    a = ap.parse_args(argv)
    if a.card and not a.trial:
        print("a3=FAIL (--card is for the seed tries only: give --try)")
        return 2
    mark = " (TRY: a planted copy, not a record)" if a.trial else ""
    me = open(__file__, "rb").read()
    rc, out = git("rev-parse", "--verify", a.rev + "^{commit}")
    rc2, base = git("rev-parse", "--verify", BASE + "^{commit}")
    if rc != 0 or rc2 != 0:
        print("a3=FAIL (no commit %s or %s)%s" % (a.rev, BASE, mark))
        return 2
    rev, base = out.decode().strip(), base.decode().strip()
    print("a3: script sha256=%s; rev=%s; base=%s%s" % (hashlib.sha256(me).hexdigest(), rev, base, mark))
    card = open(a.card, "rb").read() if a.card else blob(rev, CARD)
    card_where = a.card if a.card else "%s at %s" % (CARD, rev[:7])
    at_rev = blob(rev, SPEC)
    base_spec = blob(base, SPEC)
    if a.spec:
        try:
            spec = open(a.spec, "rb").read()
        except OSError as e:
            print("a3=FAIL (cannot read %s: %s)%s" % (a.spec, e.strerror, mark))
            return 2
        where = "%s (read from the file)" % a.spec
        same = "absent" if at_rev is None else "same" if at_rev == spec else "differs"
    else:
        spec, where, same = at_rev, "%s at %s" % (SPEC, rev[:7]), "same"
    if not card or not spec or not base_spec:
        print("a3=FAIL (input missing: %s)%s" % (CARD if not card else where if not spec else SPEC + " at base", mark))
        return 2
    print("a3: %s sha256=%s bytes=%d" % (card_where, hashlib.sha256(card).hexdigest(), len(card)))
    print("a3: %s sha256=%s bytes=%d spec_at_rev=%s" % (where, hashlib.sha256(spec).hexdigest(), len(spec), same))
    print("a3: %s at base %s sha256=%s bytes=%d" % (SPEC, base[:7], hashlib.sha256(base_spec).hexdigest(),
                                                    len(base_spec)))
    fails = []
    # (0) the section is appended to the base file and is the file's end
    text = spec.decode("utf-8")
    lines = text.split("\n")
    heads = [i for i, l in enumerate(lines) if l.startswith(SECTION)]
    if len(heads) != 1:
        print("a3=FAIL (the spec has %d lines starting %r)%s" % (len(heads), SECTION, mark))
        return 1
    s = heads[0]
    later = [i + 1 for i in range(s + 1, len(lines)) if lines[i].startswith("## ")]
    prefix = "\n".join(lines[:s]) + "\n"
    above_ok = prefix.encode("utf-8") == base_spec and lines[s] == SECTION
    print("a3.above %s: the file before line %d is %s at base byte for byte (%d bytes): %s; the heading line is the "
          "section's own: %s; later \"## \" lines: %s" % (
              "PASS" if above_ok and not later else "FAIL", s + 1, SPEC, len(prefix.encode("utf-8")),
              "yes" if prefix.encode("utf-8") == base_spec else "NO", "yes" if lines[s] == SECTION else "NO",
              ", ".join(map(str, later)) or "none"))
    if not above_ok or later:
        fails.append("above")
    e = len(lines)
    print("a3: section lines %d-%d (%d lines), sha256=%s" % (
        s + 1, e if lines[-1] != "" else e - 1, (e if lines[-1] != "" else e - 1) - s,
        hashlib.sha256("\n".join(lines[s:]).encode("utf-8")).hexdigest()))
    # (1) R344's items
    its, why = items(card.decode("utf-8"))
    if its is None:
        print("a3=FAIL (R344's list not read: %s)%s" % (why, mark))
        return 2
    for n, t in its:
        print("a3.item %d: %s" % (n, t))
    if len(its) != N_ITEMS:
        fails.append("%d items, %d expected" % (len(its), N_ITEMS))
        print("a3.items FAIL: %d items, %d expected" % (len(its), N_ITEMS))
    # the tables against the card
    for n, phrases in sorted(TERMS.items()):
        t = dict(its).get(n, "")
        for p in phrases:
            if p not in t:
                fails.append("TERMS %d %r not in R344's item" % (n, p))
                print("a3.table FAIL: TERMS[%d] %r is not in R344's item %d" % (n, p, n))
    rc, out = git("ls-tree", "--name-only", rev)
    top = set(out.decode().split("\n")) - {""}
    paras = paragraphs(lines, s, e)
    for n, ps, pe, _ in paras:
        print("a3.paragraph Item %d lines %d-%d" % (n, ps, pe))
    numbers = [n for n, _ in its]
    for n in sorted(set(p[0] for p in paras) - set(numbers)):
        fails.append("Item %d: not in R344's list" % n)
        print("a3.check Item %d FAIL: no such item in R344's list" % n)
    for n, t in its:
        mine = [p for p in paras if p[0] == n]
        if len(mine) != 1:
            fails.append("item %d: %d paragraphs" % (n, len(mine)))
            print("a3.check item %d paragraphs=%d FAIL (exactly 1 needed)" % (n, len(mine)))
            continue
        _, ps, pe, body = mine[0]
        f = flat(body)
        rulings = []
        for r in RNUM_RE.findall(t) + ["R344"] + RULINGS_EXTRA.get(n, []):
            if r not in rulings:
                rulings.append(r)
        r_missing = [r for r in rulings if not named(r, f)]
        terms = []
        for x in RULE_RE.findall(t) + ["`%s`" % sp for sp in SPAN_RE.findall(t)] + TERMS.get(n, []):
            if x not in terms:
                terms.append(x)
        t_missing = [x for x in terms if x not in f]
        l_missing = [x for x in LABELS if x not in f] + ([] if ("Records:" in f or "Record:" in f) else ["Records:"])
        spans = SPAN_RE.findall(body)
        paths = []
        for sp in spans:
            for w in sp.split():
                w = w.strip("(),;.")
                if "..." in w or "<" in w or "/" not in w or w.split("/")[0] not in top or w in paths:
                    continue
                paths.append(w)
        absent = [p for p in paths if git("cat-file", "-e", "%s:%s" % (rev, re.sub(r":\d+(?:-\d+)?$", "",
                                                                                p).rstrip("/")))[0] != 0]
        records = [p for p in paths if p.startswith("docs/evidence/") and p not in absent]
        cmds = []
        for sp in spans:
            if not (sp.startswith("python3 ") or sp.startswith("bash ")):
                continue
            script = next((w for w in sp.split() if "/" in w and (w.endswith(".py") or w.endswith(".sh"))), None)
            if script and git("cat-file", "-e", "%s:%s" % (rev, script))[0] == 0:
                cmds.append(script)
        ok = not r_missing and not t_missing and not l_missing and bool(records) and not absent and bool(cmds)
        if not ok:
            fails.append("item %d" % n)
        print("a3.check item %d lines %d-%d rulings %d named %d%s; terms %d held %d%s; labels%s; paths %d, under "
              "docs/evidence/ and present %d, absent %d%s; commands with a script at rev %d: %s" % (
                  n, ps, pe, len(rulings), len(rulings) - len(r_missing),
                  " (missing %s)" % ", ".join(r_missing) if r_missing else "",
                  len(terms), len(terms) - len(t_missing),
                  " (missing %s)" % ", ".join(repr(x) for x in t_missing) if t_missing else "",
                  " missing %s" % ", ".join(l_missing) if l_missing else " all",
                  len(paths), len(records), len(absent), " (%s)" % ", ".join(absent) if absent else "",
                  len(cmds), "PASS" if ok else "FAIL"))
        print("  rulings: %s" % ", ".join(rulings))
    if fails:
        print("a3=FAIL (%s)%s" % ("; ".join(fails), mark))
        return 1
    print("a3=PASS (%d items: %s)%s" % (len(its), " ".join(str(n) for n, _ in its), mark))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
