#!/usr/bin/env python3
"""T-12b step 15 (plan section 6: "each hunk with its reason in reasons.txt"): the reasons of the patches added at NEXT
134, hunk by hunk, and the check that every hunk of every patch has its line.

    python3 -I -B reasons.py write PATCHES TABLE OUT     writes OUT (the second part of reasons.txt)
    python3 -I -B reasons.py check PATCHES REASONS       every hunk of every patch in PATCHES has exactly one line in
                                                         REASONS (both parts), and REASONS has no line for a hunk
                                                         that is not there; prints REASONS=PASS hunks=<n> or FAIL

A hunk whose removed lines become its added lines by the working paths' replacements alone (checker8/ to checker/,
"checker8" to "checker", docs/checker-rules-v8.md to docs/checker-rules.md, host/evidence8.py to host/evidence.py,
host/a6_forms8.py to host/a6_check.py, .evidence8. to .evidence.) is given `paths` by this script; one that needs
checker-v8-pre to checker-v8 as well is given `paths, name`. Every other hunk takes its reasons from TABLE (lines
`<patch> <hunk number>: <keys>`, or `<patch> *: <keys>` for every hunk of a patch not named by number); a hunk with
neither is an error. TABLE's lines starting `#` are copied into OUT as the keys' meanings."""
import os
import re
import sys

PATHS = (("checker-rules-v8.md", "checker-rules.md"), ("a6_forms8.py", "a6_check.py"), ("evidence8.py", "evidence.py"),
         (".evidence8.", ".evidence."), ('"checker8"', '"checker"'), ("checker8/", "checker/"))
NAME = (("checker-v8-pre", "checker-v8"),)
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@")
LINE = re.compile(r"^(\S+\.diff) hunk (\d+) (@@ [^@]+ @@): (.+)$")


def hunks(path):
    """[(header, removed lines, added lines)] of a unified diff."""
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f.read().split("\n"):
            m = HUNK.match(line)
            if m:
                out.append((m.group(0), [], []))
            elif out and line.startswith("-") and not line.startswith("---"):
                out[-1][1].append(line[1:])
            elif out and line.startswith("+") and not line.startswith("+++"):
                out[-1][2].append(line[1:])
    return out


def sub(lines, subs):
    text = "\n".join(lines)
    for old, new in subs:
        text = text.replace(old, new)
    return text


def auto(removed, added):
    if removed and sub(removed, PATHS) == "\n".join(added):
        return "paths"
    if removed and sub(removed, PATHS + NAME) == "\n".join(added):
        return "paths, name"
    return None


def patches(folder):
    return sorted(n for n in os.listdir(folder) if n.endswith(".diff"))


def write(folder, table_path, out_path):
    table, star, head = {}, {}, []
    with open(table_path, encoding="utf-8") as f:
        for line in f.read().split("\n"):
            if line.startswith("#"):
                head.append(line)
            elif line.strip():
                key, reasons = line.split(": ", 1)
                name, n = key.split(" ")
                (star if n == "*" else table)[name if n == "*" else (name, int(n))] = reasons
    lines, missing, used = [], [], set()
    for name in patches(folder):
        if name.startswith("10-"):
            continue        # the first part of reasons.txt (stop 15b)
        for i, (header, removed, added) in enumerate(hunks(os.path.join(folder, name)), 1):
            why = table.get((name, i)) or auto(removed, added) or star.get(name)
            if (name, i) in table:
                used.add((name, i))
            if why is None:
                missing.append("%s hunk %d %s" % (name, i, header))
            lines.append("%s hunk %d %s: %s" % (name, i, header, why))
    unused = sorted(set(table) - used)
    if missing or unused:
        print("reasons: no reason for: %s; table lines for no hunk: %s" % ("; ".join(missing) or "none",
                                                                             unused or "none"))
        return 1
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(head + [""] + lines) + "\n")
    print("reasons: wrote %d hunk lines" % len(lines))
    return 0


def check(folder, reasons_path):
    have = {}
    with open(reasons_path, encoding="utf-8") as f:
        for line in f.read().split("\n"):
            m = LINE.match(line)
            if m:
                have.setdefault((m.group(1), int(m.group(2)), m.group(3)), []).append(m.group(4))
    want = [(name, i, header) for name in patches(folder)
            for i, (header, _, _) in enumerate(hunks(os.path.join(folder, name)), 1)]
    bad = ["no line: %s hunk %d" % k[:2] for k in want if k not in have]
    bad += ["%d lines: %s hunk %d" % (len(v), k[0], k[1]) for k, v in sorted(have.items()) if len(v) != 1]
    bad += ["a line for no hunk: %s hunk %d %s" % k for k in sorted(set(have) - set(want))]
    for b in bad[:20]:
        print(b)
    print("REASONS=%s hunks=%d patches=%d" % ("FAIL" if bad else "PASS", len(want), len(patches(folder))))
    return 1 if bad else 0


def main(argv):
    if len(argv) == 4 and argv[0] == "write":
        return write(*argv[1:])
    if len(argv) == 3 and argv[0] == "check":
        return check(*argv[1:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
