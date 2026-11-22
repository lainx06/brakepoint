#!/usr/bin/env python3
"""R220 (a): write each trial HOME path prefix as <trial-home> in four S-01 files, plus one substitution line.

Usage: python3 -I -B build/a5fix/subst.py check|apply
  check: builds every new file in memory, prints the plan, and verifies; writes nothing.
  apply: the same, then writes the four files (only if every check passed).
Checks per file: the original is rebuilt byte for byte from the new file (drop the substitution line, put back each
recorded prefix on its recorded lines); A5 item 4's abs_path search, read from host/a5-check.sh, counts 0 lines;
the expected number of lines changed.
"""
import hashlib
import re
import sys

S = "docs/evidence/S-01/"
DATE = "2026-11-22"
# file -> list of trial HOME prefixes (exact strings as they stand), the first one being the file's main trial HOME
FILES = {
    S + "trial-1b.txt": ["~/dev/crashlab/build/s01-1b/trial/home"],
    S + "trial-1c.txt": ["<trial>/home", "~/dev/crashlab/build/s01/qtrial/t1/home"],
    S + "scratch-copies/s01-1c-trial.sh": ["<trial>/home", "$W/home", "$PWD/build/s01/qtrial/t1/home",
                                           "build/s01/qtrial/t1/home"],
    S + "part1b/qtrial/word-diffs.txt": ["<qtrial>/home", "<qtrial>/t2/home", "<qtrial>/t1/home"],
}
NEW = "<trial-home>"


def a5_pattern():
    src = open("host/a5-check.sh", encoding="utf-8").read()
    m = re.search(r"counts abs_path -IE -e '([^']+)'", src)
    if not m:
        sys.exit("subst: A5's abs_path pattern not found in host/a5-check.sh")
    return re.compile(m.group(1))


def prefix_re(p):
    # the prefix, not preceded by a path character and not followed by a word character (so $W/home2 is no match)
    return re.compile(r"(?<![\w/.~$<>-])" + re.escape(p) + r"(?![\w])")


def build(path, prefixes):
    old = open(path, "rb").read().decode("utf-8")
    lines = old.split("\n")
    regs = [(p, prefix_re(p)) for p in prefixes]
    # longest first, so build/s01/qtrial/t1/home inside $PWD/build/... is taken as the longer prefix
    regs.sort(key=lambda x: -len(x[0]))
    used = {p: [] for p in prefixes}
    out = []
    for i, line in enumerate(lines):
        spans = []
        for p, r in regs:
            for m in r.finditer(line):
                if not any(m.start() < e and s < m.end() for s, e, _ in spans):
                    spans.append((m.start(), m.end(), p))
        spans.sort()
        new = line
        for s, e, p in reversed(spans):
            new = new[:s] + NEW + new[e:]
        for _s, _e, p in spans:
            if i not in used[p]:
                used[p].append(i)
        out.append((line, new, [p for _s, _e, p in spans]))
    script = path.endswith(".sh")
    at = 1 if script else 0          # the substitution line goes after the shebang in a script
    shift = 1                        # every line from `at` on moves down one
    main = prefixes[0]
    others = [p for p in prefixes[1:] if used[p]]
    nums = lambda p: ",".join(str(i + 1 + (shift if i >= at else 0)) for i in used[p])
    text = ("R220 (%s): every %s in this file stands for the trial HOME %s (A5 item 4 counted a folder named "
            "home as an absolute path)" % (DATE, NEW, "`%s`" % main))
    if others:
        text += ", except on line(s) " + "; ".join("%s: `%s`" % (nums(p), p) for p in others)
    text += ". Nothing else changed."
    if script:
        text += " This copy no longer runs as written."
    head = ("# " if script else "") + text
    new_lines = [n for _o, n, _p in out]
    new_lines.insert(at, head)
    newtxt = "\n".join(new_lines)
    # rebuild the original from the new text and the recorded line lists only
    back = newtxt.split("\n")
    assert back[at] == head
    del back[at]
    for i, b in enumerate(back):
        ps = out[i][2]
        for p in ps:
            k = b.find(NEW)
            assert k >= 0, (path, i)
            b = b[:k] + p + b[k + len(NEW):]
        back[i] = b
    rebuilt = "\n".join(back)
    changed = sum(1 for o, n, _p in out if o != n)
    return old, newtxt, rebuilt, changed, used, head


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode not in ("check", "apply"):
        sys.exit("usage: subst.py check|apply")
    pat = a5_pattern()
    ok = True
    results = []
    for path, prefixes in FILES.items():
        old, new, rebuilt, changed, used, head = build(path, prefixes)
        a5_old = sum(1 for l in old.split("\n") if pat.search(l))
        a5_new = sum(1 for l in new.split("\n") if pat.search(l))
        nleft = sum(1 for l in new.split("\n") if l != head for p in prefixes if prefix_re(p).search(l))
        good = rebuilt == old and a5_new == 0 and nleft == 0 and all(used[p] for p in prefixes)
        ok &= good
        print("== %s" % path)
        print("old sha256=%s bytes=%d lines=%d" % (sha(old.encode()), len(old.encode()), old.count("\n")))
        print("new sha256=%s bytes=%d lines=%d" % (sha(new.encode()), len(new.encode()), new.count("\n")))
        print("lines changed=%d (+1 substitution line); A5 abs_path lines old=%d new=%d; prefixes left=%d; "
              "original rebuilt from new + recorded lines: %s" % (
                  changed, a5_old, a5_new, nleft, "EQUAL" if rebuilt == old else "DIFFERENT"))
        for p in prefixes:
            print("  prefix `%s`: on %d line(s)" % (p, len(used[p])))
        print("  substitution line: %s" % head)
        print("  %s" % ("OK" if good else "CHECK FAILED"))
        results.append((path, new))
    if not ok:
        sys.exit("subst: a check failed; nothing written")
    if mode == "apply":
        for path, new in results:
            with open(path, "wb") as f:
                f.write(new.encode("utf-8"))
        print("written: %d files" % len(results))


if __name__ == "__main__":
    main()
