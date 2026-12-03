#!/usr/bin/env python3
"""T-15 A2's red runs (R354 item 8: each check shown red on a planted copy).

    python3 -I -B docs/evidence/T-15/a2_planted.py NEW DIR

NEW is a candidate docs/scenario-format.md (section_make.py's output); DIR a new folder for the planted copies. Each
copy is NEW with one change made by exact text replacement (refused unless the text is there once); then
section_check.py runs on it in a child process (python3 -I -B), and its exit status and failed checks are compared
with the expected ones. Also runs the check on docs/scenario-format.md at 2ac2596 (no section) and on NEW itself
(expected SAME). Prints one line per case and PLANTED=PASS when every case came out as expected, else PLANTED=FAIL.
Exit 0 PASS, 1 FAIL, 2 bad input."""

import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import a2_ruled  # noqa: E402

CHECK = os.path.join(a2_ruled.HERE, "section_check.py")
SECTION_START = "\n\n" + a2_ruled.HEADING + "\n"

# (name, what it shows, (old text, new text) or a function of the whole text, expected exit, expected failed checks)
CASES = [
    ("word", "one word of the section changed: words",
     ("The scan has 33 beams, numbered 0 to 32.", "The scan has 32 beams, numbered 0 to 32."), 1, "words"),
    ("edit-a", "the draft without R354 edit (a): words",
     ("(T-17; T-11)", "(P2D-3; T-11 with P2D-4)"), 1, "words"),
    ("above", "a line above the section changed: prefix",
     ("- The robot occupies `[x − 600000, x]` (um)", "- The robot covers `[x − 600000, x]` (um)"), 1, "prefix"),
    ("long", "two section lines joined into one of 161 characters, words unchanged: lengths",
     ("\"Single writer\"; spec D6.4: \"its expiry sets\n  both targets to 0\").",
      "\"Single writer\"; spec D6.4: \"its expiry sets both targets to 0\")."), 1, "lengths"),
    ("blank", "the empty line before the section removed: blank",
     (SECTION_START, SECTION_START[1:]), 1, "blank"),
    ("heading", "the section's heading made an old heading (## Lidar): heading and words",
     (SECTION_START, "\n\n## Lidar\n"), 1, "heading,words"),
    ("tail", "a line added after the section: words",
     None, 1, "words"),
]


def run_check(path):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
    p = subprocess.run([sys.executable, "-I", "-B", CHECK, "--file", path], capture_output=True, env=env,
                       timeout=120, stdin=subprocess.DEVNULL)
    out = p.stdout.decode("utf-8", "replace")
    last = out.rstrip("\n").split("\n")[-1] if out.strip() else ""
    m = re.match(r"^A2=DIFF failed=(\S+)$", last)
    return p.returncode, (m.group(1) if m else ("" if last == "A2=SAME" else "?")), last, out


def main(argv):
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    new_path, d = argv
    if os.path.lexists(d):
        print("a2_planted: refusing: %s exists" % d, file=sys.stderr)
        return 2
    with open(new_path, encoding="utf-8") as f:
        new = f.read()
    os.mkdir(d)
    ok = True
    cases = [("today", "docs/scenario-format.md at 2ac2596 (no section): blank", a2_ruled.old().decode("utf-8"),
              1, "blank"), ("new", "the candidate itself", new, 0, "")]
    for name, what, change, code, failed in CASES:
        if change is None:
            text = new + "A line that is not in the ruled text.\n"
        else:
            a, b = change
            if new.count(a) != 1:
                print("a2_planted: refusing: case %s: %r is in NEW %d times" % (name, a, new.count(a)), file=sys.stderr)
                return 2
            text = new.replace(a, b)
        cases.append((name, what, text, code, failed))
    for name, what, text, code, failed in cases:
        path = os.path.join(d, "%s.md" % name)
        with open(path, "x", encoding="utf-8") as f:
            f.write(text)
        rc, got, last, out = run_check(path)
        good = rc == code and got == failed
        ok = ok and good
        print("%s case=%s expected exit=%d failed=%s; got exit=%d, last line %r (%s)" % (
            "AS-EXPECTED" if good else "UNEXPECTED", name, code, failed or "-", rc, last, what))
        for ln in out.split("\n"):
            if " words=DIFF" in ln or "=FAIL" in ln:
                print("    " + ln)
    print("PLANTED=%s cases=%d" % ("PASS" if ok else "FAIL", len(cases)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
