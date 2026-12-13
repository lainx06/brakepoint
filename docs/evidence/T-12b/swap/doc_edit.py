#!/usr/bin/env python3
"""T-12b step 15 (plan section 6, the docs/checker-rules.md row: "docs/checker-rules-v8.md's text, the working name
removed (R385 item 1)"): the rules document's text after the swap. Run on a scratch clone after swap.sh:

    python3 -I -B doc_edit.py CLONE

In CLONE's docs/checker-rules.md: the heading and the paragraph that describe the working name are replaced (each an
exact text that must occur once), then every `checker8/`, `host/evidence8.py`, `host/a6_forms8.py` and
`checker-v8-pre` left becomes `checker/`, `host/evidence.py`, `host/a6_check.py` and `checker-v8`, and the one
sentence that begins "checker8 takes" begins "The checker takes". Refuses (exit 1, nothing written) if an exact text
does not occur once or a working name is left.
"""
import os
import sys

HEAD_OLD = "# Checker rules K1-K8: checker-v8 (working name checker-v8-pre; T-12, T-12b)\n"
HEAD_NEW = "# Checker rules K1-K8: checker-v8 (T-12, T-12b)\n"
PARA_OLD = """\
This is the rule text of checker-v8's first part (card T-12), written before its code (R385 item 1). The code it
describes is `checker8/` with two host modules, `host/evidence8.py` and `host/a6_forms8.py`, under the working name
**checker-v8-pre**: it is never a tag and never frozen, and nothing it prints is published (R187); every line it
prints starts `checker-v8-pre (working name; not a tag, not frozen):` and every record it writes says `engineering
output, not published (R187)`. Until the swap in the freeze sequence after T-12b, `docs/checker-rules.md` is
checker-v7's document and `checker/` the checker the lab uses; the swap moves this text there (R385 item 1).
"""
PARA_NEW = """\
This is the rule text of checker-v8 (cards T-12 and T-12b), written before its code (R385 item 1). The code it
describes is `checker/` with two host modules, `host/evidence.py` and `host/a6_check.py` (the run gate). It was built
side by side with checker-v7 under a working name and moved here, with this text, by the swap commit (R385 item 1);
checker-v7's document and files are the tag `checker-v7`'s. Until the freeze makes its tag this checker is not a tag
and not frozen, nothing it prints is published (R187), and every record it writes says `engineering output, not
published (R187)`.
"""
SUBS = (("checker8/", "checker/"), ("host/evidence8.py", "host/evidence.py"), ("host/a6_forms8.py", "host/a6_check.py"),
        ("checker-v8-pre", "checker-v8"), ("`e61bfbd=no`. checker8 takes", "`e61bfbd=no`. The checker takes"))
LEFT = ("checker8", "evidence8", "a6_forms8", "v8-pre", "working name;", "checker-rules-v8")


def main(argv):
    path = os.path.join(argv[0], "docs", "checker-rules.md")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for old, new in ((HEAD_OLD, HEAD_NEW), (PARA_OLD, PARA_NEW)):
        if text.count(old) != 1:
            print("doc_edit: an exact text occurs %d times, not once: %r" % (text.count(old), old[:60]))
            return 1
        text = text.replace(old, new)
    counts = []
    for old, new in SUBS:
        counts.append("%s %d" % (old, text.count(old)))
        text = text.replace(old, new)
    left = [w for w in LEFT if w in text]
    if left:
        print("doc_edit: left in the text: %s" % ", ".join(left))
        return 1
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("doc_edit: heading and paragraph replaced; " + "; ".join(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
