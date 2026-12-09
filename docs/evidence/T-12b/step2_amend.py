#!/usr/bin/env python3
"""throwaway, not product code (T-12b step 2; R392 item 2; plan sections 2.8 and 8 step 2): appends the section
"Amendments from T-11b and T-12, 2026-12-09" to docs/spec-v1.md. The section holds three rulings' text, each quoted word
for word from its committed card at REV (git's blob, never the working tree), each item citing its ruling:
  1. R374 item 1 (docs/tasks/T-11b.md): OR2 and OR3 reach allowance files only;
  2. R385 item 8 (docs/tasks/T-12.md): D2.6's refusal of a goal too near the start is the checker's;
  3. R345 Q-S2-2 (docs/tasks/T-07b.md) with R385 items 10 and 11 (docs/tasks/T-12.md): the supervisor rule.
Each quote is found by its first and last words (QUOTES below; each must occur once) in the card's unwrapped text
(each non-blank line stripped, joined by single spaces), so its list number stays out, and is written as a Markdown
block quote wrapped at 120 characters. The same QUOTES and the same rules are used by step2_amend_check.py, which checks the result.
Refuses unless docs/spec-v1.md in the working tree is REV's blob byte for byte (so only an append can follow) and holds
no such section yet. Writes only docs/spec-v1.md. stdlib only; git with PATH only and every GIT_* variable removed.
Usage (repository root): python3 -I -B docs/evidence/T-12b/step2_amend.py [--rev REV]
"""
import argparse
import hashlib
import os
import subprocess
import sys
import textwrap

SPEC = "docs/spec-v1.md"
HEADING = "## Amendments from T-11b and T-12, 2026-12-09"
WIDTH = 120
# (item, card, first words, last words): each quote runs from its first words to its last words, both included
QUOTES = (
    (1, "docs/tasks/T-11b.md", "**Q-L1 (C1): OR2 and OR3 reach allowance files only.**",
     "T-12 records it in the spec's next dated amendment section, citing R374."),
    (2, "docs/tasks/T-12.md", "**Q-K4e: (a), and it stays the checker's.**",
     "T-12b's spec amendment records that D2.6's refusal is the checker's."),
    (3, "docs/tasks/T-07b.md", "**Q-S2-2: a rule for checker-v8 (T-12), fixed now:**",
     "This ruling's text is added to the spec by T-12's card."),
    (3, "docs/tasks/T-12.md", "**Q-K3a: (a).** K3 on an F8 row is INCONCLUSIVE",
     "R345 Q-S2-2's supervisor rule applies to K3 and K4 now."),
    (3, "docs/tasks/T-12.md", "**Q-S1: (a).** R345 Q-S2-2's spec text goes with",
     "T-12 codes the rule citing R345."),
)
INTRO = (
    "Card T-12b (`docs/tasks/T-12b.md`), step 2, as R392 item 2 rules: one dated section, holding only text the rulings "
    "give, each item citing its ruling. Each ruling is quoted word for word from its committed card (the card's line "
    "breaks and list numbers left out), by `docs/evidence/T-12b/step2_amend.py`, and checked by "
    "`docs/evidence/T-12b/step2_amend_check.py`. Nothing above this section is edited, so every line number another "
    "record cites in this file stays true; a line number below without a path is a line of this file above this "
    "section. No ruled decision is changed by it (R392 item 2): each ruling below has applied since it was made, and "
    "this section records it in the spec.")
ITEMS = {
    1: ("**Item 1, OR2 and OR3 reach allowance files only (R374 item 1).** Rules: OR2 (a) and OR3 (a) of the section "
        "\"Amendments from S-02 (SP-02), 2026-12-01\" (lines 2427-2434), which this narrows. R374 item 1, "
        "`docs/tasks/T-11b.md`:"),
    2: ("**Item 2, D2.6's refusal of a goal too near the start is the checker's (R385 item 8).** Rules: D2.6 (a), its "
        "sentence \"The scenario reader refuses (exit 2) a 2D file whose goal is nearer the start than ...\" (lines "
        "592-593): the reader that refuses is the checker's. R385 item 8, `docs/tasks/T-12.md`:"),
    3: ("**Item 3, the supervisor rule on F8 rows (R345 Q-S2-2; R385 items 10 and 11).** Rules: K3 (D2.5), K4 (D2.6) "
        "and K8 (D2.8) on a row whose fixture declares F8. R345 Q-S2-2, `docs/tasks/T-07b.md`, then R385 items 10 and "
        "11, `docs/tasks/T-12.md`:"),
}


def git(*args):
    env = {"PATH": "/usr/bin:/bin"}
    p = subprocess.run(["/usr/bin/git", "--no-replace-objects"] + list(args), capture_output=True, env=env,
                       timeout=120)
    if p.returncode != 0:
        sys.exit("step2_amend: git %s: exit %d: %s" % (" ".join(args), p.returncode, p.stderr.decode()[:200]))
    return p.stdout


def unwrap(text):
    """The text with its line breaks and indentation removed: each non-blank line stripped, joined by single spaces."""
    return " ".join(line.strip() for line in text.split("\n") if line.strip())


def quote_text(card_text, first, last):
    """The card's unwrapped text from `first` to `last`, both included; each must occur once."""
    u = unwrap(card_text)
    if u.count(first) != 1 or u.count(last) != 1:
        raise ValueError("the quote's ends are not each in one place: %r ... %r" % (first[:40], last[-40:]))
    a = u.index(first)
    b = u.index(last) + len(last)
    if b <= a:
        raise ValueError("the quote's last words come before its first: %r" % first[:40])
    return u[a:b]


def wrap(text, prefix=""):
    return textwrap.wrap(text, width=WIDTH, initial_indent=prefix, subsequent_indent=prefix, break_long_words=False,
                         break_on_hyphens=False)


def section(rev):
    cards = {}
    out = ["", HEADING] + wrap(INTRO)
    for item in (1, 2, 3):
        out += [""] + wrap(ITEMS[item])
        for n, card, first, last in QUOTES:
            if n != item:
                continue
            if card not in cards:
                cards[card] = git("cat-file", "blob", "%s:%s" % (rev, card)).decode("utf-8")
            out += [""] + wrap(quote_text(cards[card], first, last), "> ")
    if any(len(line) > WIDTH for line in out):
        raise ValueError("a line over %d characters" % WIDTH)
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", default="HEAD")
    a = ap.parse_args()
    if not (os.path.isfile("docs/tasks/T-12b.md") and os.path.isdir(".git")):
        sys.exit("step2_amend: run it from the repository root")
    for k in [k for k in os.environ if k.startswith("GIT_")]:
        del os.environ[k]
    base = git("cat-file", "blob", "%s:%s" % (a.rev, SPEC))
    with open(SPEC, "rb") as f:
        now = f.read()
    if now != base:
        sys.exit("step2_amend: %s differs from its blob at %s: refused (only an append to REV's file)" % (SPEC, a.rev))
    if HEADING.encode() in now:
        sys.exit("step2_amend: %s already holds %r" % (SPEC, HEADING))
    if not now.endswith(b"\n"):
        sys.exit("step2_amend: %s does not end with a line break" % SPEC)
    add = section(a.rev).encode("utf-8")
    with open(SPEC, "wb") as f:
        f.write(now + add)
    print("step2_amend: rev %s; %s sha256 %s (%d bytes) -> %s (%d bytes), %d lines appended" % (
        git("rev-parse", a.rev).decode().strip(), SPEC, hashlib.sha256(now).hexdigest(), len(now),
        hashlib.sha256(now + add).hexdigest(), len(now + add), add.count(b"\n")))


if __name__ == "__main__":
    main()
