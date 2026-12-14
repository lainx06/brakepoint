#!/usr/bin/env python3
"""T-20 A3 (NEXT 140; the card's scope item 4): the words check over the judge-facing files.

1. Barred words: none of the words CLAUDE.md bars from code, output and docs, as a claim, in any judge-facing file
   (whole words, any case; the list is test_t13a_words.py's, which a test here compares). A hit is allowed only by an
   exact entry of ALLOW_WORDS (file, the exact text, how many times, the reason); the entry's count must be the file's.
2. Timing: every timing number (a number followed by ms, millisecond(s), s, second(s), minute(s), tick(s), cycle(s))
   stands in a unit of text that says "in emulation": a paragraph, a list item, a table row with its caption (the
   paragraph right above the table), a line of a code block. A unit that does not is a FAIL unless an exact entry of
   TIMING_EXEMPT covers each of its timing numbers: a setting of the lab (not a measured result), the host's own wall
   clock (where "in emulation" would be false), or a voice line qualified by the next line (which must say "in
   emulation"). The replay page (when it exists) is one unit: its footer must say "in emulation".
Each entry is printed with its reason; an entry whose text is not in its file the stated number of times FAILs (an
exemption never outlives its text).
Prints one line per check, then `HITS=<n>` (barred words not allowed) and `A3=PASS` or `A3=FAIL`.
Usage (repository root): python3 -I -B docs/evidence/T-20/words_check.py [--root DIR]
Exit 0: A3=PASS; 1: FAIL; 2: an input missing or bad arguments. Reads only; stdlib only.
"""
import argparse
import os
import re
import sys

FILES = ["README.md", "docs/evidence-index.md", "docs/voice-lines.md", "docs/report-card-plain.md",
         "docs/readme-top.md"]
PAGE = "docs/evidence/T-20/hero/hero.html"
WORDS = ["proven", "proved", "verified", "safe", "safely", "safety", "secure", "securely", "guaranteed", "guarantee",
         "certified", "certify", "real-time", "realtime", "no bugs"]
BARRED = re.compile(r"\b(" + "|".join(re.escape(w) for w in WORDS) + r")\b", re.IGNORECASE)
TIME = re.compile(r"(?<![\w.])\d+(?:\.\d+)?\s?(?:ms|milliseconds?|seconds?|minutes?|ticks?|cycles?|control cycles|s)"
                  r"\b(?!/)")
EMU = "in emulation"
# (file, the exact text, times in the file, reason)
ALLOW_WORDS = [
    ("README.md", "`--secpol=secure`", 1,
     "the name of mkqnximage's option that compiles the security policy in (the README's \"Where QNX is\" table), "
     "a command's spelling, not a claim"),
]
# (file, the exact text holding the timing number, times in the file, kind, reason)
TIMING_EXEMPT = [
    ("README.md", "fixed control cycles of 10 ms of simulated time", 1, "setting",
     "the tick length the simulator is set to (docs/scenario-format.md, \"Ticks\"), not a measured result"),
    ("README.md", "wakes it for each 10 ms control cycle", 1, "setting",
     "the same tick length, as simd's timer is set (the README's \"Where QNX is\" table), not a measured result"),
    ("README.md", "about 11 minutes here", 1, "host",
     "how long the host tests took on the host's own clock; they run no emulation, so \"in emulation\" would be false"),
    ("README.md", "a 1200 s limit", 1, "setting",
     "the wall-clock limit `make lab` sets for one QEMU run, a setting, not a measured result"),
    ("docs/voice-lines.md", "held the control loop for 80 milliseconds", 1, "next-line",
     "voice line L10; the next line, L11, says \"Measured in emulation, under the assumptions on screen\""),
]


class Missing(Exception):
    pass


def read(root, rel):
    p = os.path.join(root, rel)
    if not os.path.isfile(p) or os.path.getsize(p) == 0:
        raise Missing("%s is missing or empty" % rel)
    with open(p, encoding="utf-8") as f:
        return f.read()


def units(text):
    """(first line number, text) per unit: a paragraph, a list item, a table row joined to its caption (the paragraph
    right above the table), a code-block line."""
    out, cur, start, inside, caption = [], [], 0, False, ""
    for i, l in enumerate(text.split("\n"), 1):
        if l.startswith("```"):
            if cur:
                out.append((start, " ".join(cur)))
                caption, cur = " ".join(cur), []
            inside = not inside
            continue
        if inside:
            out.append((i, l))
            continue
        if l.startswith("|"):
            if cur:
                out.append((start, " ".join(cur)))
                caption, cur = " ".join(cur), []
            out.append((i, caption + " " + l))
            continue
        if l.startswith("#"):           # a heading: its own unit, and never a table's caption
            if cur:
                out.append((start, " ".join(cur)))
                cur = []
            out.append((i, l))
            caption = ""
            continue
        if l.strip() == "" or re.match(r"^\s*(?:[-*]|\d+\.)\s", l):
            if cur:
                out.append((start, " ".join(cur)))
                caption, cur = " ".join(cur), []
        if l.strip():
            if not cur:
                start = i
            cur.append(l)
    if cur:
        out.append((start, " ".join(cur)))
    return out


def check(root):
    out, bad, hits = [], 0, 0

    def say(ok, line):
        nonlocal bad
        out.append(("PASS " if ok else "FAIL ") + line)
        bad += 0 if ok else 1

    files = list(FILES) + ([PAGE] if os.path.exists(os.path.join(root, PAGE)) else [])
    texts = {f: read(root, f) for f in files}
    for f, text, n, reason in ALLOW_WORDS:
        got = texts.get(f, "").count(text)
        say(got == n, "ALLOW %s %r %d time(s) (the entry says %d): %s" % (f, text, got, n, reason))
    for f, text, n, kind, reason in TIMING_EXEMPT:
        got = texts.get(f, "").count(text)
        say(got == n, "EXEMPT %s %r %d time(s) (the entry says %d), %s: %s" % (f, text, got, n, kind, reason))
    for f in files:
        t = texts[f]
        for af, text, n, _ in ALLOW_WORDS:
            if af == f:
                t = t.replace(text, " " * len(text))
        found = [(t.count("\n", 0, m.start()) + 1, m.group(0)) for m in BARRED.finditer(t)]
        hits += len(found)
        say(not found, "WORDS %s hits=%d%s" % (f, len(found), (": " + ", ".join("line %d %r" % x for x in found))
                                                 if found else ""))
    for f in files:
        if f == PAGE:
            ok = re.search(r"Recorded in emulation", texts[f]) is not None
            say(ok, "TIMING %s: the page is one unit; its footer %s \"Recorded in emulation\"" % (
                f, "says" if ok else "does NOT say"))
            continue
        us = units(texts[f])
        n_t, n_emu, n_ex = 0, 0, 0
        for k, (line, u) in enumerate(us):
            nums = [m for m in TIME.finditer(u)]
            if not nums:
                continue
            n_t += 1
            if EMU in u.lower():
                n_emu += 1
                continue
            left = []
            for m in nums:
                ex = [e for e in TIMING_EXEMPT if e[0] == f and e[1] in u and m.start() >= u.find(e[1]) and
                      m.end() <= u.find(e[1]) + len(e[1])]
                if not ex:
                    left.append(m.group(0))
                elif ex[0][3] == "next-line":
                    nxt = us[k + 1][1] if k + 1 < len(us) else ""
                    if EMU not in nxt.lower():
                        left.append(m.group(0) + " (the next line does not say in emulation)")
            if left:
                say(False, "TIMING %s:%d: %s with no \"in emulation\" in its unit: %s" % (f, line, ", ".join(left),
                                                                                      u.strip()[:100]))
            else:
                n_ex += 1
        out.append("TIMING_COUNT %s units_with_timing=%d in_emulation=%d exempt=%d" % (f, n_t, n_emu, n_ex))
    return out, bad, hits


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    try:
        out, bad, hits = check(a.root)
    except Missing as e:
        print("words_check: %s" % e)
        print("A3=INCONCLUSIVE (an input is missing)")
        return 2
    for l in out:
        print(l)
    print("HITS=%d" % hits)
    print("A3=%s" % ("PASS" if bad == 0 else "FAIL"))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
