#!/usr/bin/env python3
"""T-20 item 2 (NEXT 140; R423, R424 items 1-2): the replay page of f1's C6 and C7, made by the committed generator
host/hero_page.py, unchanged on disk. The generator's two rule-title tables hold K1-K4 only, and checker-v8's reports
give K1-K8; as R423 rules, this script imports the generator, adds K5-K8 to both tables in memory, and runs it. Each
added title is copied from the checker's own report heading for that rule in f1's records (`## K<n> <title>` in C7.md),
never written by hand; the "rule broken" table's entry is that title with the suffix every K1-K4 entry of that table
ends with (" rule broken"), read from the table itself. Each title is printed beside the file and line it came from.
Nothing of host/hero_page.py's logic is changed: its checks of the inputs (the run's sections, the verdict file's run
and serial.log hash, the trace's completeness and cross-check) all run.

The generator reads the decode recipe's record as <timeline>/decode.txt (its traceprinter sha256). f1's copy of that
record is f1/records/ktrace-decode.txt (docs/evidence/T-12c/copy_f1.py 12-13, 91), so the generator is given a
folder under build/t20/ holding copies of f1/timeline/'s files and that record under the name decode.txt; each copy's
sha256 is printed beside its original's.

The rows are given as R424 item 1 rules (`--rows C6,C7`): the page opens on the normal log, and its stacked view shows
the normal log on top, the slow log below.

The page's name (R424 item 2): the generator writes "Crash-Test Lab" in two places, the page's <title> and the
header's name (host/hero_page.py lines 1251 and 777). The generator writes its page, unchanged, to BUILD (the
build); this script then replaces those two texts in memory with "Brakepoint", each an exact text that must be in the
build once (NAMES), checks that the page holds "Crash-Test Lab" no more (so the build held it only in those two texts),
prints each replacement with its count, and writes the page. If a count differs, nothing is written.

Usage (repository root): python3 -I -B docs/evidence/T-20/replay_page.py [--out FILE] [--work DIR] [--build FILE]
  default --out docs/evidence/T-20/hero/hero.html, --work build/t20/replay-timeline (a folder that may hold only the
  files this script writes there, which it replaces), --build build/t20/replay-build.html. Both tables are put back as
  they were when the call ends, and so is the working folder, so a later call in the same process starts from the
  committed tables. Prints its facts, then `REPLAY_PAGE=WRITTEN` with the page's sha256, or a refusal. Exit 0 written; 2
  refused (no page written). Standard library only.
"""
import argparse
import hashlib
import os
import re
import shutil
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import hero_page  # noqa: E402

E = "docs/evidence/T-12c/"
RUN = E + "runs/lab-20261213T210439Z"
VERDICTS = E + "f1/verdicts"
TIMELINE = E + "f1/timeline"
DECODE = E + "f1/records/ktrace-decode.txt"
HEADINGS = E + "f1/verdicts/C7.md"      # the checker's own row report, where each rule's heading is written
ROWS = ["C6", "C7"]                       # R424 item 1: the normal log first (on top in the stacked view)
LABEL = "checker-v8"
WORK = "build/t20/replay-timeline"
ADDED = ["K5", "K6", "K7", "K8"]
BUILD = "build/t20/replay-build.html"     # the generator's own page, before the name
OLD_NAME, NEW_NAME = "Crash-Test Lab", "Brakepoint"
NAMES = [   # (the build's exact text, what it becomes, where host/hero_page.py writes it)
    ("<title>Crash-Test Lab</title>", "<title>Brakepoint</title>", "the page's <title> (host/hero_page.py line 1251)"),
    ('L.text("header","name",48,62,"Crash-Test Lab",', 'L.text("header","name",48,62,"Brakepoint",',
     "the header's name (host/hero_page.py line 777)"),
]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def headings(path=None):
    """{rule: (title, line)} from the checker's report: each `## K<n> <title>` line."""
    out = {}
    with open(path or os.path.join(REPO, HEADINGS), encoding="utf-8") as f:
        for n, line in enumerate(f.read().split("\n"), 1):
            m = re.fullmatch(r"## (K[1-8]) (.+)", line)
            if m:
                if m.group(1) in out:
                    raise SystemExit("replay_page: %s holds two headings of %s" % (HEADINGS, m.group(1)))
                out[m.group(1)] = (m.group(2), n)
    return out


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--out", default="docs/evidence/T-20/hero/hero.html")
    ap.add_argument("--work", default=WORK)
    ap.add_argument("--build", default=BUILD)
    a = ap.parse_args(argv)
    saved = (dict(hero_page.RULE_TITLES), dict(hero_page.RULE_BROKEN))
    cwd = os.getcwd()
    try:
        return build(a)
    finally:
        os.chdir(cwd)
        hero_page.RULE_TITLES.clear()
        hero_page.RULE_TITLES.update(saved[0])
        hero_page.RULE_BROKEN.clear()
        hero_page.RULE_BROKEN.update(saved[1])


def build(a):
    h = headings()
    missing = [k for k in ["K%d" % i for i in range(1, 9)] if k not in h]
    if missing:
        print("replay_page: %s has no heading of %s: refused" % (HEADINGS, ", ".join(missing)))
        return 2
    for k in ["K1", "K2", "K3", "K4"]:
        print("TITLE %s generator %r, the checker's heading %r (%s:%d): %s" % (
            k, hero_page.RULE_TITLES[k], h[k][0], HEADINGS, h[k][1],
            "same" if hero_page.RULE_TITLES[k] == h[k][0] else "different (the generator's own is kept)"))
    suffixes = {v[len(v) - len(" rule broken"):] for v in hero_page.RULE_BROKEN.values()}
    if sorted(hero_page.RULE_TITLES) != ["K1", "K2", "K3", "K4"] or sorted(hero_page.RULE_BROKEN) != \
            ["K1", "K2", "K3", "K4"] or suffixes != {" rule broken"}:
        print("replay_page: the generator's tables are not the K1-K4 tables R423 describes: refused")
        return 2
    for k in ADDED:
        hero_page.RULE_TITLES[k] = h[k][0]
        hero_page.RULE_BROKEN[k] = h[k][0] + " rule broken"
        print("TITLE %s added in memory: RULE_TITLES %r, RULE_BROKEN %r, from %s:%d" % (
            k, hero_page.RULE_TITLES[k], hero_page.RULE_BROKEN[k], HEADINGS, h[k][1]))
    work = os.path.join(REPO, a.work)
    names = sorted(os.listdir(os.path.join(REPO, TIMELINE))) + ["decode.txt"]
    os.makedirs(work, exist_ok=True)
    other = sorted(set(os.listdir(work)) - set(names))
    if other:
        print("replay_page: %s holds files this script does not write (%s): refused" % (a.work, ", ".join(other)))
        return 2
    for name in names:   # only the files this script writes, never a folder
        if os.path.lexists(os.path.join(work, name)):
            os.remove(os.path.join(work, name))
    for name in names[:-1]:
        src = os.path.join(REPO, TIMELINE, name)
        shutil.copyfile(src, os.path.join(work, name))
        print("INPUT %s/%s sha256 %s (copy %s)" % (TIMELINE, name, sha(src),
                                                   "same" if sha(src) == sha(os.path.join(work, name)) else "DIFFERS"))
    shutil.copyfile(os.path.join(REPO, DECODE), os.path.join(work, "decode.txt"))
    print("INPUT %s sha256 %s, given as decode.txt (copy %s)" % (
        DECODE, sha(os.path.join(REPO, DECODE)),
        "same" if sha(os.path.join(REPO, DECODE)) == sha(os.path.join(work, "decode.txt")) else "DIFFERS"))
    for name in ("serial.log", "env.txt", "ktrace.txt", "deploy-manifest.txt"):
        print("INPUT %s/%s sha256 %s" % (RUN, name, sha(os.path.join(REPO, RUN, name))))
    for r in ROWS:
        print("INPUT %s/%s.json sha256 %s" % (VERDICTS, r, sha(os.path.join(REPO, VERDICTS, r + ".json"))))
    print("GENERATOR host/hero_page.py sha256 %s (unchanged on disk; K5-K8 added in memory only)" % sha(
        os.path.join(REPO, "host", "hero_page.py")))
    out = os.path.join(REPO, a.out)
    build = os.path.join(REPO, a.build)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    os.makedirs(os.path.dirname(build), exist_ok=True)
    if os.path.lexists(build):
        os.remove(build)
    os.chdir(REPO)   # the generator is given the inputs' paths from the repository's root, as T-05's command gave them
    rc = hero_page.main(["--run", RUN, "--rows", ",".join(ROWS), "--verdicts", VERDICTS, "--timeline", work,
                         "--checker-label", LABEL, "--out", build])
    if rc != 0:
        print("replay_page: the generator refused (exit %d): nothing written" % rc)
        return 2
    with open(build, encoding="utf-8", newline="") as f:
        html = f.read()
    print("BUILD %s sha256 %s (the generator's page; %r %d time(s))" % (a.build, sha(build), OLD_NAME,
                                                                      html.count(OLD_NAME)))
    bad = []
    for old, new, where in NAMES:
        n = html.count(old)
        print("NAME %s: %r -> %r, %d time(s) in the build (wanted 1)" % (where, old, new, n))
        if n != 1:
            bad.append(where)
        html = html.replace(old, new)
    left = html.count(OLD_NAME)
    print("NAME %r left in the page: %d (wanted 0)" % (OLD_NAME, left))
    if bad or left:
        print("replay_page: a name count differs from the build's: no page written")
        return 2
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(html)
    print("REPLAY_PAGE=WRITTEN %s sha256 %s" % (a.out, sha(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
