#!/usr/bin/env python3
"""throwaway, not product code (T-12b, NEXT 117 item 2; R396 item 2, R397 item 4): checks that docs/spec-v1.md is its
blob at BASE with only items 4 and 5 of r397_amend.py appended:
  BASE    the file's first bytes are BASE's blob byte for byte, so no earlier line changed;
  PARTS   the appended text, unwrapped paragraph by paragraph, is r397_amend.py's intro, item 4's heading with its two
          quotes, then item 5's heading with its three quotes, in that order, and nothing else;
  ITEMS   item 4's heading cites "(R396 items 1 and 2)" and item 5's "(R397 items 1-3)";
  QUOTES  each block quote, unwrapped, runs from its first words to its last words (r397_amend.py's QUOTES) and occurs
          word for word in the card's unwrapped text at BASE;
  LINES   no appended line is over 120 characters.
--red plants five changes into copies in memory, each of which must fail its own check: one earlier line changed
(BASE), a quote's word changed (QUOTES), item 5's citation dropped (ITEMS), two quote lines joined (LINES), a line
added (PARTS). Prints one line per check and last `R397_AMEND=PASS` or `R397_AMEND=FAIL (<checks>)`; with --red, one
line per plant and last `RED <n>/5`. Exit 0 only when all pass. stdlib only; git with PATH only, GIT_* removed.
Usage (repository root): python3 -I -B docs/evidence/T-12b/r397_amend_check.py --base REV [--doc PATH] [--red]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r397_amend as A  # noqa: E402  the same QUOTES, INTRO and ITEMS


def paragraphs(text):
    """[(is_quote, unwrapped text)] of the text's blank-line-separated paragraphs."""
    out = []
    for para in text.split("\n\n"):
        lines = [l for l in para.split("\n") if l.strip()]
        if not lines:
            continue
        quote = all(l.startswith("> ") for l in lines)
        out.append((quote, A.unwrap("\n".join(l[2:] if quote else l for l in lines))))
    return out


def check(doc_bytes, base_bytes, card_text):
    """{check: (ok, detail)}."""
    res = {}
    res["BASE"] = (doc_bytes.startswith(base_bytes) and len(doc_bytes) > len(base_bytes),
                   "%d bytes of BASE's %d kept, %d appended" % (
                       len(os.path.commonprefix([doc_bytes, base_bytes])), len(base_bytes),
                       len(doc_bytes) - len(base_bytes)))
    tail = doc_bytes[len(base_bytes):].decode("utf-8", "replace") if res["BASE"][0] else ""
    got = paragraphs(tail)
    want = [(False, A.unwrap(A.INTRO))]
    for item in (4, 5):
        want.append((False, A.unwrap(A.ITEMS[item])))
        want += [(True, None) for n, _, _ in A.QUOTES if n == item]
    shape = [(q, t if not q else None) for q, t in got]
    res["PARTS"] = (shape == want, "%d paragraphs, %d expected%s" % (
        len(got), len(want), "" if shape == want else "; first difference at paragraph %d" % next(
            (i for i, (a, b) in enumerate(zip(shape, want)) if a != b), min(len(shape), len(want)))))
    heads = [t for q, t in got if not q and t.startswith("**Item")]
    cites = {4: "(R396 items 1 and 2)", 5: "(R397 items 1-3)"}
    ok = len(heads) == 2 and all(h.startswith("**Item %d," % n) and cites[n] in h for n, h in zip((4, 5), heads))
    res["ITEMS"] = (ok, "%d item headings%s" % (len(heads), "" if ok else ", a citation or number missing"))
    card = A.unwrap(card_text)
    quotes = [t for q, t in got if q]
    bad = []
    if len(quotes) != len(A.QUOTES):
        bad.append("%d quotes, %d expected" % (len(quotes), len(A.QUOTES)))
    for (n, first, last), q in zip(A.QUOTES, quotes):
        if not (q.startswith(first) and q.endswith(last) and q in card):
            bad.append("item %d quote %r..." % (n, first[:24]))
    res["QUOTES"] = (not bad, "; ".join(bad) or "%d quotes word for word" % len(quotes))
    long_lines = [i for i, l in enumerate(tail.split("\n"), 1) if len(l) > A.WIDTH]
    res["LINES"] = (not long_lines, "appended lines over %d: %s" % (A.WIDTH, long_lines or "none"))
    return res


def plants(doc):
    """(name, check expected to fail, planted copy) for --red."""
    lines = doc.split("\n")
    out = []
    i = next(k for k, l in enumerate(lines) if l.startswith("  | Another client was given the motor |"))
    p = list(lines)
    p[i] = p[i].replace("Another client", "Another  client", 1)
    out.append(("earlier-line", "BASE", "\n".join(p)))
    out.append(("quote-word", "QUOTES", doc.replace("> **Q-S3-1: (a), FAIL.**", "> **Q-S3-1: (a), PASS.**", 1)))
    out.append(("item-citation", "ITEMS", doc.replace(" (R397 items 1-3).**", ".**", 1)))
    j = next(k for k, l in enumerate(lines) if l.startswith("> **Q-S3b-2: (a).**"))
    p = list(lines)
    p[j:j + 2] = [p[j] + " " + p[j + 1][2:]]
    out.append(("joined-lines", "LINES", "\n".join(p)))
    out.append(("added-line", "PARTS", doc + "\nAn added line.\n"))
    return out


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--base", required=True)
    ap.add_argument("--doc", default=A.SPEC)
    ap.add_argument("--red", action="store_true")
    a = ap.parse_args()
    for k in [k for k in os.environ if k.startswith("GIT_")]:
        del os.environ[k]
    base = A.git("cat-file", "blob", "%s:%s" % (a.base, A.SPEC))
    card = A.git("cat-file", "blob", "%s:%s" % (a.base, A.CARD)).decode("utf-8")
    with open(a.doc, "rb") as f:
        doc = f.read()
    print("r397_amend_check: base %s; doc %s (%d bytes)" % (A.git("rev-parse", a.base).decode().strip(), a.doc,
                                                            len(doc)))
    res = check(doc, base, card)
    for name, (ok, detail) in res.items():
        print("%s %s: %s" % (name, "PASS" if ok else "FAIL", detail))
    failed = [n for n, (ok, _) in res.items() if not ok]
    print("R397_AMEND=PASS" if not failed else "R397_AMEND=FAIL (%s)" % ", ".join(failed))
    if not a.red:
        return 0 if not failed else 1
    if failed:
        print("RED refused: the document does not pass, so a plant shows nothing")
        return 1
    caught = 0
    for name, want, text in plants(doc.decode("utf-8")):
        r = check(text.encode("utf-8"), base, card)
        fails = [n for n, (ok, _) in r.items() if not ok]
        hit = want in fails
        caught += hit
        print("RED %s: expected %s FAIL; failed %s -> %s" % (name, want, ",".join(fails) or "none",
                                                            "caught" if hit else "MISSED"))
    print("RED %d/5" % caught)
    return 0 if caught == 5 else 1


if __name__ == "__main__":
    sys.exit(main())
