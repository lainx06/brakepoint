#!/usr/bin/env python3
"""T-15 A2 (R354 item 8): is the new section of docs/scenario-format.md the ruled text, and is it the only change?

    python3 -I -B docs/evidence/T-15/section_check.py [--rev REV | --file PATH]

Reads docs/scenario-format.md at REV (git's objects), or the file PATH (a working copy or a planted copy); with
neither, at HEAD. Compares it with docs/scenario-format.md at 2ac2596 (the old file) and with the ruled text
(a2_ruled.ruled(): the draft between the marker lines of plan.md at cd4a60b, with edit (a)). Checks, each printed:
  prefix   the file starts with the old file, byte for byte (no old line changed or removed);
  blank    after it comes exactly one empty line, then the section (to the end of the file, ending with a newline);
  heading  the section's first line is "## The 2D plant (new in v5)", and none of the section's heading lines is a
           heading line of the old file;
  words    the section's words, runs of white space read as one space, equal the ruled text's (SAME), else the
           first word that differs (DIFF);
  lengths  no line of the section is over 120 characters.
Last line: A2=SAME when every check holds, else A2=DIFF failed=<checks>. Exit 0 SAME; 1 DIFF; 2 an input could not
be read. Writes nothing."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import a2_ruled  # noqa: E402


def words(lines):
    return " ".join(lines).split()


def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return min(len(a), len(b))


def check(data, label):
    body, first = a2_ruled.ruled()
    old = a2_ruled.old()
    print("A2 ruled: %s at %s, plan lines %d..%d (%d lines), edit (a) %r -> %r applied once" % (
        a2_ruled.PLAN, a2_ruled.RULED_AT[:12], first, first + len(body) - 1, len(body), a2_ruled.EDIT_A_OLD,
        a2_ruled.EDIT_A_NEW))
    print("A2 old: %s at %s, %d bytes, sha256 %s" % (a2_ruled.DOC, a2_ruled.OLD_AT[:12], len(old), a2_ruled.sha(old)))
    print("A2 new: %s, %d bytes, sha256 %s" % (label, len(data), a2_ruled.sha(data)))
    failed = []
    if data.startswith(old):
        print("A2 prefix=OK (the first %d lines are the old file's)" % old.count(b"\n"))
        rest = data[len(old):]
    else:
        n = first_diff(data.split(b"\n"), old.split(b"\n"))
        print("A2 prefix=FAIL: line %d differs from the old file's" % (n + 1))
        failed.append("prefix")
        rest = None
    section = None
    if rest is not None:
        if rest.startswith(b"\n") and not rest.startswith(b"\n\n") and rest.endswith(b"\n") and len(rest) > 1:
            section = rest[1:-1].decode("utf-8").split("\n")
            print("A2 blank=OK (one empty line, then %d section lines)" % len(section))
        else:
            print("A2 blank=FAIL: after the old file comes %r..." % rest[:40])
            failed.append("blank")
    if section is not None:
        old_heads = {ln for ln in old.decode("utf-8").split("\n") if ln.startswith("#")}
        clash = [ln for ln in section if ln.startswith("#") and ln in old_heads]
        if section[0] == a2_ruled.HEADING and not clash:
            print("A2 heading=OK (%d heading lines, none an old heading)" % sum(1 for ln in section
                                                                              if ln.startswith("#")))
        else:
            print("A2 heading=FAIL: first line %r; heading lines also in the old file: %s" % (section[0], clash))
            failed.append("heading")
        got, want = words(section), words(body)
        if got == want:
            print("A2 words=SAME (%d words)" % len(want))
        else:
            i = first_diff(got, want)
            print("A2 words=DIFF at word %d: section %r, ruled %r (section %d words, ruled %d)" % (
                i + 1, " ".join(got[max(0, i - 3):i + 4]), " ".join(want[max(0, i - 3):i + 4]), len(got), len(want)))
            failed.append("words")
        long_lines = [(n + 1, len(ln)) for n, ln in enumerate(section) if len(ln) > a2_ruled.WIDTH]
        if not long_lines:
            print("A2 lengths=OK (longest %d characters)" % max(len(ln) for ln in section))
        else:
            print("A2 lengths=FAIL: section lines over %d characters (section line, length): %s" % (
                a2_ruled.WIDTH, long_lines))
            failed.append("lengths")
    else:
        print("A2 heading, words, lengths: not compared (no section found after the old file)")
    if failed:
        print("A2=DIFF failed=%s" % ",".join(failed))
        return 1
    print("A2=SAME")
    return 0


def main(argv):
    try:
        if not argv:
            argv = ["--rev", "HEAD"]
        if len(argv) != 2 or argv[0] not in ("--rev", "--file"):
            print(__doc__, file=sys.stderr)
            return 2
        if argv[0] == "--rev":
            rev = a2_ruled.git("rev-parse", "--verify", argv[1] + "^{commit}").decode().strip()
            data, label = a2_ruled.show(rev, a2_ruled.DOC), "%s at %s" % (a2_ruled.DOC, rev[:12])
        else:
            with open(argv[1], "rb") as f:
                data = f.read()
            label = os.path.relpath(os.path.realpath(argv[1]), a2_ruled.REPO)
        if not data:
            print("A2: refusing: %s is empty" % label)
            return 2
        return check(data, label)
    except (a2_ruled.Bad, OSError, UnicodeDecodeError) as e:
        print("A2: refusing: %s" % e)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
