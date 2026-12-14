#!/usr/bin/env python3
"""T-22 A1 (NEXT 143, R428): T-20's claims check, unchanged, then T-22's checks of the new lines.

T-20's `docs/evidence/T-20/claims_check.py` runs first, as it is (imported; its lines are printed with "T20 " in front),
over the whole README's first part, the voice lines and the evidence index. Then T-22's checks, each printed as a line:
- IMAGE: the paragraph right under the README's first paragraph is the one line
  `[![...](docs/img/replay-results.png)](<the live page>)`; the image is a tracked, non-empty PNG; the next paragraph is
  one caption line that says "in emulation"; the next is the card's line, word for word (LIVE_LINE); the next starts
  "**The replay:**".
- LINK: every github.io link in the README is the Pages form of a tracked file under docs/ (PAGES + the path below
  docs/), and the live page's link is the committed replay page's.
- NOJEKYLL: docs/.nojekyll is tracked and empty.
- ROW: the README's "Where QNX is" System Profiler row cites T-04d's page and the new page, both tracked.
- PROFILER (docs/evidence/T-20/system-profiler-f1.md):
  - QUOTE: each `file:line`: `text` (or `file:a-b`) in it: the file tracked, the text on that line (or those lines,
    white space collapsed); a citation with no text: the file tracked and the lines there. Further `text` spans that
    follow with ", " belong to the same citation.
  - FILE: the kev_bytes and kev_sha256 the page quotes equal the committed C7.kev's size and SHA-256.
  - SHOT: a table cell or sentence that holds "(owner's screenshot" marks every "..." in it as read off the owner's
    screenshot; the unit itself or its section's heading names a tracked screenshot, or it is about every screenshot
    ("Each screenshot"). A unit with the mark and no "..." in it (the page's key) marks nothing. Each screenshot reading the card lists (CARD_SHOTS, the card's lines 26-29) is such a reading.
  - CLAIM: each derived number (DOC_CLAIMS): the page holds the text the record's numbers give.
  - NUMBER: every number of the page is inside a QUOTE, a SHOT reading or a CLAIM text, or part of a name (C7, T-22,
    f1, a hash, "Thread 1"); one that is not FAILs.
Usage (repository root): python3 -I -B docs/evidence/T-22/claims_check.py [--root DIR]
Exit 0: A1=PASS; 1: a check failed; 2: bad arguments or an input missing. Reads only; stdlib only.
"""
import argparse
import hashlib
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))


def load(name, path):
    """A module by its file, under a name of its own: T-20's and T-22's checks share their file names."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T20 = load("t20_claims_check", os.path.join(HERE, "..", "T-20", "claims_check.py"))

IMG = "docs/img/replay-results.png"
PAGE = "docs/evidence/T-20/hero/hero.html"
PAGES = "https://lainx06.github.io/brakepoint/"
LIVE = PAGES + PAGE[len("docs/"):]
LIVE_LINE = "Open the replay in a browser, nothing to install: " + LIVE + " (or open the file from a clone)"
NOJEKYLL = "docs/.nojekyll"
PROF = "docs/evidence/T-20/system-profiler-f1.md"
T04D = "docs/evidence/T-04d/system-profiler.md"
KEV = "docs/evidence/T-12c/runs/lab-20261213T210439Z/ktrace/C7.kev"
SHOTS_DIR = "docs/evidence/T-20/profiler/"
MARK = "(owner's screenshot"
CARD = "docs/tasks/T-22.md"
# the card's own readings of the screenshots (its lines 26-29): each must be one of the page's screenshot readings
CARD_SHOTS = [(26, "7.392 s"), (26, "160,715"), (26, "0 of 375"), (28, "5.169 s - 5.252 s (82.967 ms)"),
              (29, "pid 1097751")]
CC = "docs/evidence/T-12c/f1/timeline/C7.check-console.txt"
C7 = "docs/evidence/T-12c/f1/verdicts/C7.md"
# (record, line, record text, pattern on the record's line, the page's text made from the pattern's groups and the
# tick length in ms)
DOC_CLAIMS = [
    (CC, 21, "waits from tick 506 to tick 514", r"from tick (\d+) to tick (\d+)",
     lambda g, tick: "accepted at tick %s and answered at tick %s" % g),
    (CC, 21, "waits from tick 506 to tick 514", r"from tick (\d+) to tick (\d+)",
     lambda g, tick: "that is %d ticks, %d ms of simulated time" % (int(g[1]) - int(g[0]),
                                                                    (int(g[1]) - int(g[0])) * tick)),
    (CC, 21, "waits from tick 506 to tick 514", r"from tick (\d+) to tick (\d+)",
     lambda g, tick: "the record's figure, %d ms" % ((int(g[1]) - int(g[0])) * tick)),
    (T20.F1 + "matrix.md", 1, "# Verdict matrix of run lab-20261213T210439Z", r"run lab-(\d{4})(\d\d)(\d\d)T",
     lambda g, tick: "fresh lab run of %s-%s-%s" % g),
]
TICK = (C7, 179, "- tick length: 10 ms", r"(\d+) ms")
CITE = re.compile(r"`([A-Za-z0-9_./-]+\.[a-z]+):(\d+)(?:-(\d+))?`")
SPAN = re.compile(r"`([^`]+)`")


def tracked_files(root):
    p = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, timeout=120)
    return set(p.stdout.split("\n"))


def flat(s):
    return " ".join(s.split())


def paragraphs(text):
    """(first line number, text) of each paragraph: lines joined, split at blank lines."""
    out, cur, start = [], [], 0
    for i, l in enumerate(text.split("\n"), 1):
        if l.strip():
            if not cur:
                start = i
            cur.append(l)
        elif cur:
            out.append((start, "\n".join(cur)))
            cur = []
    if cur:
        out.append((start, "\n".join(cur)))
    return out


def number_spans(text):
    """Each number of `text` that is not part of a name (T-20's rule, and "Thread <n>" is a name), as (start, end)."""
    out = []
    for m in re.finditer(r"\d{4}-\d\d-\d\d|\d+(?:\.\d+)*", text):
        s, e = m.start(), m.end()
        before = text[s - 1] if s else " "
        after = text[e] if e < len(text) else " "
        if before.isalnum() or before == "_" or after.isalnum() or after == "_" or \
                (before == "-" and s > 1 and text[s - 2].isalnum()):
            continue
        if re.search(r"[Tt]hread $", text[max(0, s - 7):s]):
            continue
        out.append((s, e))
    return out


def units_of(text):
    """(start offset, end offset, section heading) of each table cell and each prose sentence of `text`."""
    out, pos, heading = [], 0, ""
    for l in text.split("\n"):
        if l.startswith("#"):
            heading = l
        elif l.startswith("|"):
            i = pos
            for cell in l.split("|"):
                out.append((i, i + len(cell), heading))
                i += len(cell) + 1
        else:
            out.append((pos, pos + len(l), heading))     # a line; sentences joined below
        pos += len(l) + 1
    # join consecutive prose lines of one paragraph, then split them into sentences at ". "
    merged, cur = [], None
    for s, e, h in out:
        line = text[s:e]
        is_cell = text[s - 1:s] == "|" or text[e:e + 1] == "|"
        if is_cell or not line.strip() or line.startswith("#"):
            if cur:
                merged.append(cur)
                cur = None
            if is_cell:
                merged.append((s, e, h))
            continue
        cur = (cur[0], e, h) if cur else (s, e, h)
    if cur:
        merged.append(cur)
    final = []
    for s, e, h in merged:
        if text[s - 1:s] == "|" or text[e:e + 1] == "|":
            final.append((s, e, h))
            continue
        a = s
        for m in re.finditer(r"\. ", text[s:e]):
            final.append((a, s + m.end(), h))
            a = s + m.end()
        final.append((a, e, h))
    return final


def check_new(root, tracked):
    out, bad = [], 0

    def say(ok, line):
        nonlocal bad
        out.append(("PASS " if ok else "FAIL ") + line)
        bad += 0 if ok else 1

    readme = T20.read(root, "README.md")
    paras = paragraphs(readme)
    # IMAGE: paragraph 1 is the title, 2 the first paragraph
    img_line = "[![%s](" + IMG + ")](" + LIVE + ")"
    p = [t for _, t in paras]
    first = next((i for i, t in enumerate(p) if t.startswith("**Before robot code goes near a real robot")), None)
    say(first == 1, "IMAGE the README's first paragraph is its second block, after the title (found at %s)" % first)
    nxt = p[first + 1:first + 5] if first is not None else []
    nxt += [""] * (4 - len(nxt))
    m = re.fullmatch(re.escape(img_line).replace(re.escape("%s"), r"([^\]\n]+)"), nxt[0])
    say(m is not None, "IMAGE the paragraph under the first one is the image as a link to the live page: %r" % nxt[0][:120])
    say(IMG in tracked, "IMAGE %s is tracked" % IMG)
    ip = os.path.join(root, IMG)
    data = open(ip, "rb").read() if os.path.isfile(ip) else b""
    say(data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 0,
        "IMAGE %s is a PNG, %d bytes, sha256 %s" % (IMG, len(data), hashlib.sha256(data).hexdigest()))
    cap = nxt[1]
    say("\n" not in cap and "in emulation" in cap.lower() and not cap.startswith("[") and not number_spans(cap),
        "IMAGE the caption is one line, says \"in emulation\", holds no number: %r" % cap[:120])
    say(nxt[2] == LIVE_LINE, "IMAGE the next paragraph is the card's line: %r" % nxt[2][:120])
    say(nxt[3].startswith("**The replay:**"), "IMAGE then the \"The replay:\" paragraph: %r" % nxt[3][:40])
    # LINK
    links = re.findall(r"https?://[^\s)\]>\"']*github\.io[^\s)\]>\"']*", readme)
    say(len(links) >= 2, "LINK %d github.io link(s) in the README (the image's and the card's line: 2 or more)" % len(links))
    for u in links:
        rel = "docs/" + u[len(PAGES):] if u.startswith(PAGES) else None
        say(rel is not None and rel in tracked,
            "LINK %s -> %s%s" % (u, rel, "" if rel in tracked else " (NOT the Pages form of a tracked file under docs/)"))
    say(LIVE == PAGES + "evidence/T-20/hero/hero.html" and PAGE in tracked and readme.count(LIVE) >= 2,
        "LINK the live page %s is the Pages form of %s (tracked: %s), named %d time(s)" % (
            LIVE, PAGE, PAGE in tracked, readme.count(LIVE)))
    # NOJEKYLL
    nj = os.path.join(root, NOJEKYLL)
    say(NOJEKYLL in tracked and os.path.isfile(nj) and os.path.getsize(nj) == 0,
        "NOJEKYLL %s tracked: %s, empty: %s" % (NOJEKYLL, NOJEKYLL in tracked,
                                               os.path.isfile(nj) and os.path.getsize(nj) == 0))
    # ROW
    row = [l for l in readme.split("\n") if l.startswith("| QNX System Profiler")]
    say(len(row) == 1 and ("`%s`" % T04D) in row[0] and ("`%s`" % PROF) in row[0] and T04D in tracked and
        PROF in tracked, "ROW the \"Where QNX is\" System Profiler row (%d found) cites %s and %s, both tracked" % (
            len(row), T04D, PROF))

    # PROFILER
    doc = T20.read(root, PROF)
    covered = []
    n_quotes = 0
    for m in CITE.finditer(doc):
        rel, a = m.group(1), int(m.group(2))
        b = int(m.group(3) or a)
        rl = T20.lines_of(root, rel) if rel in tracked else []
        lines_ok = rel in tracked and 0 < a <= b <= len(rl)
        span = flat(" ".join(rl[a - 1:b])) if lines_ok else ""
        end, texts = m.end(), []
        if doc[end:end + 3] == ": `":
            t = SPAN.match(doc, end + 2)
            while t:
                texts.append(t)
                end = t.end()
                t = SPAN.match(doc, end + 2) if doc[end:end + 3] == ", `" else None
        ok = lines_ok and all(flat(t.group(1)) in span for t in texts)
        n_quotes += 1
        say(ok, "QUOTE %s:%s%s %s" % (rel, a, "-%d" % b if b != a else "", (
            "holds %d quoted text(s)" % len(texts) if texts else "exists (no quoted text)") if ok else
            "does NOT hold %r" % [t.group(1)[:50] for t in texts if flat(t.group(1)) not in span] if lines_ok else
            "(NOT a tracked file, or no such line)"))
        if ok:
            covered.append((m.start(), end))
    say(n_quotes > 0, "QUOTE %d citation(s) in %s" % (n_quotes, PROF))
    kb = re.search(r"kev_bytes=(\d+) kev_sha256=([0-9a-f]{64})", doc)
    kp = os.path.join(root, KEV)
    if kb and os.path.isfile(kp):
        kd = open(kp, "rb").read()
        say(int(kb.group(1)) == len(kd) and kb.group(2) == hashlib.sha256(kd).hexdigest(),
            "FILE %s: %d bytes, sha256 %s; the page says %s bytes, %s" % (
                KEV, len(kd), hashlib.sha256(kd).hexdigest(), kb.group(1), kb.group(2)))
    else:
        say(False, "FILE the page quotes no kev_bytes/kev_sha256, or %s is missing" % KEV)
    shots, n_marked = [], 0
    for s, e, h in units_of(doc):
        u = doc[s:e]
        if MARK not in u:
            continue
        reads = list(re.finditer(r"\"([^\"]*)\"", u))
        if not reads:
            out.append("NOTE SHOT %r: the mark with no reading in quotes (the page's key, or a reading in words), covers no number" % flat(u)[:70])
            continue
        n_marked += 1
        png = r"`(" + re.escape(SHOTS_DIR) + r"[A-Za-z0-9_.-]+\.png)`"
        hm = re.search(png, u) or re.search(png, h)
        ok = (hm is not None and hm.group(1) in tracked) or "Each screenshot" in u
        say(ok, "SHOT %r under %r: %s" % (flat(u)[:70], h[:60], "its screenshot %s is tracked" % hm.group(1) if hm and
                                         ok else "about every screenshot" if ok else "NO tracked screenshot named"))
        for q in reads:
            shots.append(q.group(1))
            covered.append((s + q.start(), s + q.end()))
    say(n_marked > 0, "SHOT %d marked unit(s), %d reading(s) in quotes" % (n_marked, len(shots)))
    card = T20.lines_of(root, CARD)
    for n, text in CARD_SHOTS:
        say(text in card[n - 1] and any(text in r for r in shots),
            "SHOT the card's reading %r (%s:%d) is a screenshot reading of the page" % (text, CARD, n))
    tl = T20.lines_of(root, TICK[0])
    tm = re.search(TICK[3], tl[TICK[1] - 1]) if TICK[2] in tl[TICK[1] - 1] else None
    tick = int(tm.group(1)) if tm else None
    say(tick is not None, "CLAIM tick length %s ms (%s:%d)" % (tick, TICK[0], TICK[1]))
    for rec, n, rtext, pat, fn in DOC_CLAIMS:
        rl = T20.lines_of(root, rec)
        line = rl[n - 1] if 0 < n <= len(rl) else ""
        g = re.search(pat, line) if rtext in line else None
        want = fn(g.groups(), tick) if g and tick else None
        hits = [(x.start(), x.end()) for x in re.finditer(r"\s+".join(map(re.escape, want.split())), doc)] \
            if want else []      # the page's text may wrap: any white space between its words
        say(bool(hits), "CLAIM %s:%d gives %r: %s" % (rec, n, want, "in the page" if hits else "NOT in the page"))
        covered += hits
    loose = []
    for s, e in number_spans(doc):
        if not any(a <= s and e <= b for a, b in covered):
            loose.append("%s (line %d)" % (doc[s:e], doc.count("\n", 0, s) + 1))
    say(not loose, "NUMBER %d number(s) of %s outside a quote, a screenshot reading or a claim%s" % (
        len(loose), PROF, (": " + ", ".join(loose)) if loose else ""))
    return out, bad


def check(root, tracked=None, with_t20=True):
    if tracked is None:
        tracked = tracked_files(root)
    out, bad = [], 0
    if with_t20:
        o, b = T20.check(root, tracked)
        out += ["T20 " + l for l in o]
        bad += b
    o, b = check_new(root, tracked)
    return out + o, bad + b


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    try:
        out, bad = check(a.root)
    except T20.Missing as e:
        print("claims_check: %s" % e)
        print("A1=INCONCLUSIVE (an input is missing)")
        return 2
    for l in out:
        print(l)
    print("CHECKS %d, FAILED %d" % (len(out), bad))
    print("A1=%s" % ("PASS" if bad == 0 else "FAIL"))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
