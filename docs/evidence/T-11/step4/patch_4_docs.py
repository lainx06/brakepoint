#!/usr/bin/env python3
"""T-11 step 4 (plan.md "Other documents T-11 changes", R366 items 6 and 8, R367, R368): the doc changes, made in the
repository given as the only argument, from patch_4_docs.txt beside this script. Throwaway evidence code, stdlib only.

    python3 -I -B patch_4_docs.py <repo>

patch_4_docs.txt holds blocks. A block starts with `@@@ <tag> <path> old`, then the old text's lines, then
`@@@ <tag> new`, then the new text's lines; or `@@@ <tag> <path> wrap` and one line, the first words of a line over 120
characters, which is rewrapped at 120 characters, words unchanged (R331 N1). Each edit is refused unless its old text
(or exactly one line starting with those words) occurs once in its file as the edits before it left it; nothing is
written unless every edit applies. A tag ending in `-rewrap` must keep its words (old and new split on white space are
equal). Prints, per file, the lines over 120 characters the edits add outside table rows (none expected)."""

import os
import sys
import textwrap

HERE = os.path.dirname(os.path.realpath(__file__))


def blocks(path):
    out, cur, part = [], None, None
    with open(path, encoding="utf-8") as f:
        for line in f.read().split("\n")[:-1]:
            if line.startswith("@@@ "):
                w = line.split()
                if len(w) == 4 and w[3] in ("old", "wrap"):
                    cur = {"tag": w[1], "path": w[2], "wrap": w[3] == "wrap", "old": [], "new": []}
                    out.append(cur)
                    part = "old"
                elif len(w) == 3 and w[2] == "new" and cur is not None and w[1] == cur["tag"]:
                    part = "new"
                else:
                    raise SystemExit("patch: refusing: a malformed block line: %r" % line)
            elif cur is None:
                raise SystemExit("patch: refusing: text before the first block")
            else:
                cur[part].append(line)
    for b in out:
        if b["wrap"] and (len(b["old"]) != 1 or b["new"]):
            raise SystemExit("patch: refusing: %s: a wrap block holds one line and no new text" % b["tag"])
        b["old"] = "\n".join(b["old"]) + "\n"
        b["new"] = "\n".join(b["new"]) + "\n"
    return out


def wrap_edit(text, e):
    """The wrap block's old and new text: the one line starting with its words, and that line wrapped at 120."""
    lines = [l for l in text.split("\n") if l.startswith(e["old"][:-1])]
    if len(lines) != 1 or len(lines[0]) <= 120:
        return None, None
    new = textwrap.fill(lines[0], 120, break_long_words=False, break_on_hyphens=False)
    return lines[0] + "\n", new + "\n"


def long_lines(text):
    return {l for l in text.split("\n") if len(l) > 120 and not l.startswith("|")}


def main(argv):
    if len(argv) != 1 or not os.path.isdir(os.path.join(argv[0], ".git")):
        print(__doc__, file=sys.stderr)
        return 2
    repo = argv[0]
    edits = blocks(os.path.join(HERE, "patch_4_docs.txt"))
    texts, before = {}, {}
    for e in edits:
        p = e["path"]
        if p not in texts:
            with open(os.path.join(repo, p), encoding="utf-8") as f:
                texts[p] = before[p] = f.read()
        if e["wrap"]:
            e["old"], e["new"] = wrap_edit(texts[p], e)
            if e["old"] is None:
                print("patch: refusing: %s: not exactly one line over 120 characters starts with its words" % e["tag"])
                return 1
        n = texts[p].count(e["old"])
        if n != 1:
            print("patch: refusing: %s's old text occurs %d times in %s" % (e["tag"], n, p))
            return 1
        if e["tag"].endswith("-rewrap") and e["old"].split() != e["new"].split():
            print("patch: refusing: %s is a rewrap but its words differ" % e["tag"])
            return 1
        texts[p] = texts[p].replace(e["old"], e["new"])
        print("patch: %s applied to %s" % (e["tag"], p))
    for p, text in texts.items():
        with open(os.path.join(repo, p), "w", encoding="utf-8") as f:
            f.write(text)
        added = sorted(long_lines(text) - long_lines(before[p]))
        print("patch: %s written (%d lines, was %d); long lines added: %s" % (
            p, text.count("\n"), before[p].count("\n"), len(added) or "none"))
    print("patch: %d edits applied" % len(edits))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
