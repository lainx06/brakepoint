#!/usr/bin/env python3
"""throwaway, not product code (T-12b, NEXT 118 item 2; R398 item 1): appends item 6 to the section "Amendments from
T-11b and T-12, 2026-12-09" at the end of docs/spec-v1.md (R392 item 2's section; items 4 and 5 appended by
r397_amend.py), right after item 5, which holds R397 item 2, as R398 item 1 asks ("The spec amendment records it beside
R397 item 2"). The item quotes R398 item 1 word for word from docs/tasks/T-12b.md at REV (git's blob, never the working
tree), unwrapped (each non-blank line stripped, joined by single spaces, so the card's list numbers stay out), found by
its first and last words (QUOTES below; each must occur once), and written as a Markdown block quote wrapped at 120
characters:
  6. R398 item 1: on an F8 row, the restarted controller as K8 identifies it is the controller for D3.4's attribution.
Refuses unless docs/spec-v1.md in the working tree is REV's blob byte for byte (so only an append can follow), its last
"## " heading is the section's, item 5 is in it and item 6 is not. Writes only docs/spec-v1.md. step7c_amend_check.py
checks the result with the same QUOTES. stdlib only; git with PATH only and every GIT_* variable removed.
Usage (repository root): python3 -I -B docs/evidence/T-12b/step7c_amend.py [--rev REV]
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
    (6, "**Q-7b-1: (b).**", "Built in step 7c with K8, red first on a host row."),
)
INTRO = (
    "Item 6 is appended to this section as R398 item 1 rules (card T-12b, NEXT 118 item 2), beside item 5's R397 item "
    "2, in the form of items 1-5, by `docs/evidence/T-12b/step7c_amend.py`, and checked by "
    "`docs/evidence/T-12b/step7c_amend_check.py`.")
ITEMS = {
    6: ("**Item 6, the restarted controller in K6's attribution (R398 item 1).** Rules: D3.4 (a) (lines 854-877), who "
        "sent a refused message, on a row whose fixture declares F8, read with item 5's R397 item 2 (the restarted "
        "controller as K8 identifies it). R398 item 1, `docs/tasks/T-12b.md`:"),
}


def git(*args):
    env = {"PATH": "/usr/bin:/bin"}
    p = subprocess.run(["/usr/bin/git", "--no-replace-objects"] + list(args), capture_output=True, env=env,
                       timeout=120)
    if p.returncode != 0:
        sys.exit("step7c_amend: git %s: exit %d: %s" % (" ".join(args), p.returncode, p.stderr.decode()[:200]))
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
    """The lines appended: the intro, then item 6 with its quote."""
    card = git("cat-file", "blob", "%s:%s" % (rev, CARD)).decode("utf-8")
    out = [""] + wrap(INTRO)
    for item in (6,):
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
        sys.exit("step7c_amend: run it from the repository root")
    for k in [k for k in os.environ if k.startswith("GIT_")]:
        del os.environ[k]
    base = git("cat-file", "blob", "%s:%s" % (a.rev, SPEC))
    with open(SPEC, "rb") as f:
        now = f.read()
    if now != base:
        sys.exit("step7c_amend: %s differs from its blob at %s: refused (only an append to REV's file)" % (SPEC, a.rev))
    heads = [l for l in now.decode("utf-8").split("\n") if l.startswith("## ")]
    if not heads or heads[-1] != HEADING:
        sys.exit("step7c_amend: the last '## ' heading of %s is not %r" % (SPEC, HEADING))
    section = now.split(HEADING.encode(), 1)[1]
    if b"**Item 5," not in section or b"**Item 6," in section or not now.endswith(b"\n"):
        sys.exit("step7c_amend: %s lacks item 5, already holds item 6, or does not end with a line break" % SPEC)
    add = addition(a.rev).encode("utf-8")
    with open(SPEC, "wb") as f:
        f.write(now + add)
    print("step7c_amend: rev %s; %s sha256 %s (%d bytes) -> %s (%d bytes), %d lines appended" % (
        git("rev-parse", a.rev).decode().strip(), SPEC, hashlib.sha256(now).hexdigest(), len(now),
        hashlib.sha256(now + add).hexdigest(), len(now + add), add.count(b"\n")))


if __name__ == "__main__":
    main()
