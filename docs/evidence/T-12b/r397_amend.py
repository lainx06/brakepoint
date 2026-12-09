#!/usr/bin/env python3
"""throwaway, not product code (T-12b, NEXT 117 item 2; R396 item 2, R397 item 4): appends items 4 and 5 to the section
"Amendments from T-11b and T-12, 2026-12-09" at the end of docs/spec-v1.md (R392 item 2's section, appended at step 2
by step2_amend.py). Each item quotes its rulings word for word from docs/tasks/T-12b.md at REV (git's blob, never the
working tree), unwrapped (each non-blank line stripped, joined by single spaces, so the card's list numbers stay out),
each quote found by its first and last words (QUOTES below; each must occur once), and written as a Markdown block
quote wrapped at 120 characters:
  4. R396 items 1 and 2: K8 when K4 judged from c on is FAIL, or INCONCLUSIVE;
  5. R397 items 1-3: K3 on an F8 row whose span is empty, or ends with the robot still braking; D5.1's motor pairing on
     an F8 row.
Refuses unless docs/spec-v1.md in the working tree is REV's blob byte for byte (so only an append can follow), its last
"## " heading is the section's and items 4 and 5 are not in it yet. Writes only docs/spec-v1.md. r397_amend_check.py
checks the result with the same QUOTES. stdlib only; git with PATH only and every GIT_* variable removed.
Usage (repository root): python3 -I -B docs/evidence/T-12b/r397_amend.py [--rev REV]
"""
import argparse
import hashlib
import os
import subprocess
import sys
import textwrap

SPEC = "docs/spec-v1.md"
CARD = "docs/tasks/T-12b.md"
HEADING = "## Amendments from T-11b and T-12, 2026-12-09"
WIDTH = 120
# (item, first words, last words): each quote runs from its first words to its last words, both included
QUOTES = (
    (4, "**Q-S3-1: (a), FAIL.**", "INCONCLUSIVE stays for missing or contradictory evidence only."),
    (4, "**Q-S3-1b: (a), INCONCLUSIVE.**",
     "Items 1 and 2 go into R392 item 2's spec amendment section, citing this ruling."),
    (5, "**Q-S3b-1: (a).**", "A PASS with nothing judged is refused."),
    (5, "**Q-S3b-2: (a).**", "keeps K3 and K4 INCONCLUSIVE (R385 item 10)."),
    (5, "**Q-S3b-3: (a).**", "the span ends at the restarted controller's command\"."),
)
INTRO = (
    "Items 4 and 5 are appended to this section as R396 item 2 and R397 item 4 rule (card T-12b, NEXT 117 item 2), in "
    "the form of items 1-3, by `docs/evidence/T-12b/r397_amend.py`, and checked by "
    "`docs/evidence/T-12b/r397_amend_check.py`.")
ITEMS = {
    4: ("**Item 4, K8 when K4 judged from `c` on is FAIL or INCONCLUSIVE (R396 items 1 and 2).** Rules: K8 (D2.8 (a), "
        "lines 647-676), its PASS when the restarted controller's command `c` comes by `R_regain`, read with R394 item "
        "7 (K4 judged from `c` on). R396 items 1 and 2, `docs/tasks/T-12b.md`:"),
    5: ("**Item 5, K3 and the motor doubt on an F8 row (R397 items 1-3).** Rules: K3 (D2.5) on an F8 row, whose span "
        "D2.8 (a) and R385 item 10 end at the tick before `c`; and D5.1 (a)'s doubt \"another client was given the "
        "motor\" (line 1162). R397 items 1-3, `docs/tasks/T-12b.md`:"),
}


def git(*args):
    env = {"PATH": "/usr/bin:/bin"}
    p = subprocess.run(["/usr/bin/git", "--no-replace-objects"] + list(args), capture_output=True, env=env,
                       timeout=120)
    if p.returncode != 0:
        sys.exit("r397_amend: git %s: exit %d: %s" % (" ".join(args), p.returncode, p.stderr.decode()[:200]))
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


def addition(rev):
    """The lines appended: the intro, then items 4 and 5 with their quotes."""
    card = git("cat-file", "blob", "%s:%s" % (rev, CARD)).decode("utf-8")
    out = [""] + wrap(INTRO)
    for item in (4, 5):
        out += [""] + wrap(ITEMS[item])
        for n, first, last in QUOTES:
            if n == item:
                out += [""] + wrap(quote_text(card, first, last), "> ")
    if any(len(line) > WIDTH for line in out):
        raise ValueError("a line over %d characters" % WIDTH)
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", default="HEAD")
    a = ap.parse_args()
    if not (os.path.isfile(CARD) and os.path.isdir(".git")):
        sys.exit("r397_amend: run it from the repository root")
    for k in [k for k in os.environ if k.startswith("GIT_")]:
        del os.environ[k]
    base = git("cat-file", "blob", "%s:%s" % (a.rev, SPEC))
    with open(SPEC, "rb") as f:
        now = f.read()
    if now != base:
        sys.exit("r397_amend: %s differs from its blob at %s: refused (only an append to REV's file)" % (SPEC, a.rev))
    heads = [l for l in now.decode("utf-8").split("\n") if l.startswith("## ")]
    if not heads or heads[-1] != HEADING:
        sys.exit("r397_amend: the last '## ' heading of %s is not %r" % (SPEC, HEADING))
    if b"**Item 4," in now.split(HEADING.encode(), 1)[1] or not now.endswith(b"\n"):
        sys.exit("r397_amend: %s already holds item 4, or does not end with a line break" % SPEC)
    add = addition(a.rev).encode("utf-8")
    with open(SPEC, "wb") as f:
        f.write(now + add)
    print("r397_amend: rev %s; %s sha256 %s (%d bytes) -> %s (%d bytes), %d lines appended" % (
        git("rev-parse", a.rev).decode().strip(), SPEC, hashlib.sha256(now).hexdigest(), len(now),
        hashlib.sha256(now + add).hexdigest(), len(now + add), add.count(b"\n")))


if __name__ == "__main__":
    main()
