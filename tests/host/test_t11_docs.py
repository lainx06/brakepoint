"""T-11 step 4 (R366 items 6 and 8, R367, R368, R369 item 3): the doc changes, checked on the committed files against
the text R369 rules, docs/evidence/T-11/stop-4/patch_4b_docs.txt (trial b's blocks, read as stop-4/patch_4_docs.py
reads them: `@@@ <tag> <path> old`, the old lines, `@@@ <tag> new`, the new lines; or `@@@ <tag> <path> wrap` and the
first words of one line that is rewrapped).

  D1  each old/new block's new text is in its file exactly once; its old text, where the new text does not hold it,
      is not in the file.
  D2  the S1 text (the 16384-byte limit) is inside docs/scenario-format.md's section "Keys new in v5", and the section
      "File format" is its text at BASE byte for byte (R369 item 3).
  D3  the wrap block's paragraph: its lines are at most 120 characters and its words are the paragraph's words at BASE.
  D4  docs/isolation.md ends with I2's new text (the file's last section).
Each condition is also shown failing on a one-change copy. Each failure message starts with its tag."""

import os
import subprocess
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PATCH = os.path.join(REPO, "docs", "evidence", "T-11", "stop-4", "patch_4b_docs.txt")
BASE = "82a9dfb"   # R369's commit: the docs before step 4
SCN = "docs/scenario-format.md"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def git_show(path):
    return subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (BASE, path)], capture_output=True, text=True,
                          check=True, timeout=30).stdout


def blocks(text):
    out, cur, part = [], None, None
    for line in text.split("\n")[:-1]:
        w = line.split()
        if line.startswith("@@@ ") and len(w) == 4 and w[3] in ("old", "wrap"):
            cur = {"tag": w[1], "path": w[2], "wrap": w[3] == "wrap", "old": [], "new": []}
            out.append(cur)
            part = "old"
        elif line.startswith("@@@ ") and len(w) == 3 and w[2] == "new" and cur is not None and w[1] == cur["tag"]:
            part = "new"
        elif line.startswith("@@@ ") or cur is None:
            raise ValueError("a malformed block line: %r" % line)
        else:
            cur[part].append(line)
    for b in out:
        b["old"] = "\n".join(b["old"]) + "\n"
        b["new"] = "\n".join(b["new"]) + "\n"
    return out


def section(text, heading):
    """The lines from the line starting with `heading` to the line before the next "## " heading."""
    lines = text.split("\n")
    start = [i for i, l in enumerate(lines) if l.startswith(heading)]
    if len(start) != 1:
        return None
    end = next((i for i in range(start[0] + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[start[0]:end]) + "\n"


def paragraph(text, words):
    """The lines from the one starting with `words` to the line before the next blank line."""
    lines = text.split("\n")
    start = [i for i, l in enumerate(lines) if l.startswith(words)]
    if len(start) != 1:
        return None
    end = next((i for i in range(start[0], len(lines)) if not lines[i].strip()), len(lines))
    return lines[start[0]:end]


def doc_problems(docs, base, patch):
    p = []
    bl = blocks(patch)
    for b in bl:
        text = docs[b["path"]]
        if b["wrap"]:
            words = b["old"][:-1]
            new, old = paragraph(text, words), paragraph(base[b["path"]], words)
            if new is None or old is None:
                p.append("D3: %s: not exactly one line starts with its words" % b["tag"])
            elif any(len(l) > 120 for l in new) or " ".join(new).split() != " ".join(old).split():
                p.append("D3: %s: a line over 120 characters, or the words differ from BASE's" % b["tag"])
            continue
        if text.count(b["new"]) != 1:
            p.append("D1: %s: its new text is in %s %d times" % (b["tag"], b["path"], text.count(b["new"])))
        if b["old"] not in b["new"] and b["old"] in text:
            p.append("D1: %s: its old text is still in %s" % (b["tag"], b["path"]))
    s1 = [b for b in bl if b["tag"] == "S1"]
    keys = section(docs[SCN], "## Keys new in v5")
    if len(s1) != 1 or keys is None or keys.count(s1[0]["new"]) != 1:
        p.append("D2: S1's text is not once inside the section \"Keys new in v5\"")
    if section(docs[SCN], "## File format") != section(base[SCN], "## File format"):
        p.append("D2: the section \"File format\" is not its text at %s" % BASE)
    i2 = [b for b in bl if b["tag"] == "I2"]
    if len(i2) != 1 or not docs["docs/isolation.md"].endswith(i2[0]["new"]):
        p.append("D4: docs/isolation.md does not end with I2's new text")
    return p


class TestT11Docs(unittest.TestCase):
    maxDiff = None
    longMessage = False

    def setUp(self):
        self.patch = read(PATCH)
        paths = sorted({b["path"] for b in blocks(self.patch)})
        self.docs = {p: read(os.path.join(REPO, p)) for p in paths}
        self.base = {p: git_show(p) for p in paths}

    def test_the_committed_docs(self):
        got = doc_problems(self.docs, self.base, self.patch)
        self.assertEqual(got, [], "D: the committed docs: %r" % got)

    def test_each_condition_fails_once(self):
        d, b, t = self.docs, self.base, self.patch
        iso, scn, trc = "docs/isolation.md", SCN, "docs/trace-format.md"
        s1 = "A contract-5 file may be up to 16384 bytes;"
        exit9 = "5 the arm was refused; 9 (T-11, R366 item 8; new in v5)"
        old_i1 = "- The motor and `/dev/sim/ctl` are guarded by the policy; the lidar and log devices are not.\n"
        new_i1 = old_i1.replace("the lidar and log devices are not.", "the lidar, log and scan devices are not (scan: "
                                "new in v5).")
        self.assertEqual((d[scn].count(s1), d[trc].count(exit9), d[iso].count(new_i1)), (1, 1, 1),
                         "D-mutant anchors: the planted copies' anchors are not each once in the docs")

        def with_(path, text):
            return dict(d, **{path: text})

        wrap = [x for x in blocks(t) if x["wrap"]][0]["old"][:-1]
        second = paragraph(d[scn], wrap)[1]
        s1b = [x for x in blocks(t) if x["tag"] == "S1"][0]
        file_format = section(d[scn], "## File format")
        self.assertEqual((d[scn].count(second), file_format.count("4096") > 0, d[scn].count("\n## Ticks")),
                         (1, True, 1), "D-mutant anchors: the wrapped paragraph's second line, 4096 in \"File "
                         "format\" and the \"Ticks\" heading are not each there once")
        moved = d[scn].replace(s1b["new"], s1b["old"], 1).replace("\n## Ticks", s1b["new"][len(s1b["old"]):] +
                                                                  "\n## Ticks", 1)
        cases = (
            ("D1-new", with_(trc, d[trc].replace(exit9, exit9.replace("R366 item 8", "R366 item 9"))), "D1: T2"),
            ("D1-old", with_(iso, d[iso].replace(new_i1, new_i1 + old_i1)), "D1: I1: its old text is still"),
            ("D2-place", with_(scn, moved), "D2: S1's text"),
            ("D2-format", with_(scn, d[scn].replace(file_format, file_format.replace("4096", "4097", 1))),
             "D2: the section \"File format\""),
            ("D3-long", with_(scn, d[scn].replace(wrap, wrap + " " + "x" * 120, 1)), "D3:"),
            ("D3-words", with_(scn, d[scn].replace(second, "zz" + second, 1)), "D3:"),
            ("D4", with_(iso, d[iso] + "\nmore\n"), "D4:"),
        )
        for tag, nd, needle in cases:
            with self.subTest(tag=tag):
                self.assertNotEqual(nd, d, "%s-mutant: the change changed nothing" % tag)
                got = doc_problems(nd, b, t)
                self.assertTrue(any(x.startswith(needle) for x in got), "%s-mutant: %r not among %r" % (tag, needle,
                                                                                                       got))


if __name__ == "__main__":
    unittest.main()
