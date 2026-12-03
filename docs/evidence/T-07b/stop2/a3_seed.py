#!/usr/bin/env python3
"""throwaway, not product code (T-07b stop 2, A3's seed tries; NEXT 77 step 3: "with seeds (a paragraph removed, a
ruling removed, a missing path) each FAILing").

Plants copies of the spec (--spec FILE, default docs/spec-v1.md as the file stands: before the commit, the working
tree's file with the section) and of the card (git's blob of docs/tasks/T-07b.md at --rev, default HEAD) under
build/t07b/stop2/a3-seed/, one change per case, and runs docs/evidence/T-07b/stop2/a3_check.py --rev <rev> --spec
<copy> --try on each (with --card <copy> for the card cases). Each case needs its exit status and its
last line exactly. One case per check a3_check.py claims (its docstring's (0)-(7)):
  s0  the copy unchanged: PASS;
  s1  Item 5's paragraph removed (check 2);
  s2  the ruling R332 removed from Item 2's paragraph, each place it is written (check 3; Item 2 holds R332 in no
      term, so only check 3 sees it);
  s3  one record path of Item 2's paragraph made one that does not exist (check 6);
  s4  Item 3's paragraph given twice (check 2);
  s5  a paragraph "**Item 7, " added, a copy of Item 6's (check 2);
  s6  the term `R_regain − c` removed from Item 2's paragraph, each place (check 4);
  s7  Item 6's commands made `python ` instead of `python3 `, so its paragraph holds no command (check 7);
  s8  one byte added to the spec's first line, above the section (check 0);
  s9  Item 1's "Change:" made "Change -" (check 5);
  s10 a line "## Later" added after the section (check 0);
  s11 Item 3's record paths under docs/evidence/ replaced (the path by words, the command by one whose script is
      host/matrix_input.py), so it names no record under docs/evidence/ (check 6);
  s12 the section's heading line removed (check 0's input: no section);
  s13 the spec unchanged, with a planted copy of the card (--card) whose R344 list gains a seventh item (check 1, and
      check 2 for that item);
  s14 the spec unchanged, with a planted copy of the card whose item 4 says "checked each run" (the TERMS table
      against the card: a phrase of the table no longer in R344's item).
These are tries of the check, never a record of the spec. Writes only under build/t07b/stop2/a3-seed/ (a fixed path; it
refuses to run if that folder exists). Stdlib only; no QEMU, no network, no AI.
Usage (repository root): python3 -I -B docs/evidence/T-07b/stop2/a3_seed.py [--rev REV] [--spec FILE]
"""

import argparse
import hashlib
import os
import subprocess
import sys

OUT = "build/t07b/stop2/a3-seed"
GIT = "/usr/bin/git"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "HOME": "/nonexistent"}
CHECK = "docs/evidence/T-07b/stop2/a3_check.py"
MARK = " (TRY: a planted copy, not a record)"
HEAD = "## Amendments from E3 (T-07b), 2026-12-02"


def para(lines, n):
    """The line range [s, e) of the paragraph opening `**Item <n>, ` up to the next opener or `**UNVERIFIED` line."""
    s = [i for i, l in enumerate(lines) if l.startswith("**Item %d, " % n)]
    assert len(s) == 1, n
    e = next(i for i in range(s[0] + 1, len(lines)) if lines[i].startswith("**Item ") or
             lines[i].startswith("**UNVERIFIED"))
    return s[0], e


def swap(lines, n, old, new, count=None):
    s, e = para(lines, n)
    body = "\n".join(lines[s:e])
    k = body.count(old)
    assert k >= 1 and (count is None or k == count), (n, old, k)
    return "\n".join(lines[:s]) + "\n" + body.replace(old, new) + "\n" + "\n".join(lines[e:])


def cases(spec):
    lines = spec.split("\n")
    out = [("s0", spec, 0, "a3=PASS (6 items: 1 2 3 4 5 6)")]
    s, e = para(lines, 5)
    out.append(("s1", "\n".join(lines[:s] + lines[e:]), 1, "a3=FAIL (item 5: 0 paragraphs)"))
    out.append(("s2", swap(lines, 2, "R332", "the plan ruling"), 1, "a3=FAIL (item 2)"))
    out.append(("s3", swap(lines, 2, "`docs/evidence/T-07b/e3/run/rowlines.txt`",
                           "`docs/evidence/T-07b/e3/run/rowlines-gone.txt`", 1), 1, "a3=FAIL (item 2)"))
    s, e = para(lines, 3)
    out.append(("s4", "\n".join(lines[:e] + lines[s:e] + lines[e:]), 1, "a3=FAIL (item 3: 2 paragraphs)"))
    s, e = para(lines, 6)
    extra = ["**Item 7, " + lines[s][len("**Item 6, "):]] + lines[s + 1:e]
    out.append(("s5", "\n".join(lines[:e] + extra + lines[e:]), 1, "a3=FAIL (Item 7: not in R344's list)"))
    out.append(("s6", swap(lines, 2, "`R_regain − c`", "the margin"), 1, "a3=FAIL (item 2)"))
    out.append(("s7", swap(lines, 6, "`python3 ", "`python "), 1, "a3=FAIL (item 6)"))
    assert lines[0].startswith("# ")
    out.append(("s8", "\n".join([lines[0] + "."] + lines[1:]), 1, "a3=FAIL (above)"))
    out.append(("s9", swap(lines, 1, "Change:", "Change -", 1), 1, "a3=FAIL (item 1)"))
    out.append(("s10", spec + "## Later\n", 1, "a3=FAIL (above)"))
    t = swap(lines, 3, "`docs/evidence/T-07b/e3/run/rowlines.txt`", "the excerpt's row lines", 1).split("\n")
    t = swap(t, 3, "`python3 -I -B docs/evidence/T-07b/e3/run/rowlines.py`", "`python3 -I -B host/matrix_input.py`", 1)
    out.append(("s11", t, 1, "a3=FAIL (item 3)"))
    h = [i for i, l in enumerate(lines) if l == HEAD]
    assert len(h) == 1
    out.append(("s12", "\n".join(lines[:h[0]] + lines[h[0] + 1:]), 1,
                "a3=FAIL (the spec has 0 lines starting '%s')" % HEAD))
    return out


def card_cases(card):
    out = []
    old = "never a QNX part)."
    assert card.count(old) == 1
    out.append(("s13", card.replace(old, "never a QNX part); a seventh item."), 1,
                "a3=FAIL (7 items, 6 expected; item 7: 0 paragraphs)"))
    old = "checked per run"
    assert card.count(old) == 1
    out.append(("s14", card.replace(old, "checked each run"), 1,
                "a3=FAIL (TERMS 4 'checked per run' not in R344's item)"))
    return out


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--spec", default="docs/spec-v1.md")
    a = ap.parse_args(argv)
    me = open(__file__, "rb").read()
    spec_b = open(a.spec, "rb").read()
    print("a3_seed: script sha256=%s; %s sha256=%s; spec %s sha256=%s bytes=%d; rev %s" % (
        hashlib.sha256(me).hexdigest(), CHECK, hashlib.sha256(open(CHECK, "rb").read()).hexdigest(), a.spec,
        hashlib.sha256(spec_b).hexdigest(), len(spec_b), a.rev))
    if os.path.lexists(OUT):
        print("a3_seed: STOPPED: %s exists" % OUT)
        return 2
    p = subprocess.run([GIT, "--no-replace-objects", "cat-file", "blob", "%s:docs/tasks/T-07b.md" % a.rev],
                       stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=60)
    if p.returncode != 0 or not p.stdout:
        print("a3_seed: STOPPED: no docs/tasks/T-07b.md at %s" % a.rev)
        return 2
    os.makedirs(OUT)
    spec_path = os.path.join(OUT, "spec.md")
    with open(spec_path, "xb") as f:
        f.write(spec_b)
    all_cases = [(n, t, r, l, False) for n, t, r, l in cases(spec_b.decode("utf-8"))]
    all_cases += [(n, t, r, l, True) for n, t, r, l in card_cases(p.stdout.decode("utf-8"))]
    bad = 0
    for name, text, want_rc, want_last, is_card in all_cases:
        path = os.path.join(OUT, "%s.md" % name)
        with open(path, "x", encoding="utf-8") as f:
            f.write(text)
        argv2 = ["--card", path, "--spec", spec_path] if is_card else ["--spec", path]
        r = subprocess.run([sys.executable, "-I", "-B", CHECK, "--rev", a.rev] + argv2 + ["--try"],
                           stdin=subprocess.DEVNULL, capture_output=True, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                           timeout=300)
        lines = r.stdout.decode("utf-8", "replace").rstrip("\n").split("\n")
        last = lines[-1] if lines else ""
        ok = r.returncode == want_rc and last == want_last + MARK
        bad += 0 if ok else 1
        print("a3_seed.%s=%s exit %d (want %d); last line %r (want %r); copy sha256=%s" % (
            name, "PASS" if ok else "FAIL", r.returncode, want_rc, last, want_last + MARK,
            hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]))
        for l in lines:
            if l.startswith(("a3.check", "a3.above", "a3.table", "a3.items")) and (" FAIL" in l or name == "s0"):
                print("  " + l)
    print("a3_seed=%s (%d cases)" % ("PASS" if bad == 0 else "FAIL", len(all_cases)))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
