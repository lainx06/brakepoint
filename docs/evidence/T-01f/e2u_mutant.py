#!/usr/bin/env python3
"""T-01f stop-fix (stop-fix.md section 2): T-01e's E2u cases on this checkout's host/build_tools.py (the uncommitted
fix) and on one mutant of it. E1's new rule now refuses E2u's case "an entry that is inside only if e_entry - p_vaddr
wraps" first (its PT_LOAD passes 2^64), so that case no longer reaches the entry rule. This shows the entry rule's
lower bound (`p_vaddr <= e_entry`) is still exercised by another case: the mutant drops it, and the case "an entry
inside a non-exec PT_LOAD only" (e_entry 0x10, the exec PT_LOAD at 0x10000) must then pass where the clean code
refuses it. The cases are test_t01e_units.py's REFUSED_ENTRIES and ACCEPTED_ENTRIES, read from that file. Reads only.

  python3 -I -B docs/evidence/T-01f/e2u_mutant.py > build/t01f/e2u-mutant.txt
"""

import importlib.util
import os
import sys

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tests", "host"))
sys.path.insert(0, os.path.join(ROOT, "host"))
import test_t01e_units as t  # noqa: E402  (its case lists only)

OLD = "if p_filesz >= 1 and p_vaddr <= e_entry and e_entry - p_vaddr < p_filesz:"
NEW = "if p_filesz >= 1 and e_entry - p_vaddr < p_filesz:"


def load(name, text):
    spec = importlib.util.spec_from_loader(name, loader=None)
    mod = importlib.util.module_from_spec(spec)
    exec(compile(text, name, "exec"), mod.__dict__)
    return mod


def main():
    with open(os.path.join(ROOT, "host", "build_tools.py"), encoding="utf-8") as f:
        clean = f.read()
    n = clean.count(OLD)
    print("mutant: %r -> %r (%d place)" % (OLD, NEW, n))
    if n != 1:
        print("e2u_mutant: WRONG, the text must occur once")
        return 1
    mods = (("clean", load("bt_clean", clean)), ("mutant", load("bt_mutant", clean.replace(OLD, NEW))))
    for kind, cases in (("refused", t.REFUSED_ENTRIES), ("accepted", t.ACCEPTED_ENTRIES)):
        for why, data in cases:
            print("%-8s %-62s %s" % (kind, why, " | ".join("%s: %s" % (k, m.elf_problem(data)) for k, m in mods)))
    case3 = [d for w, d in t.REFUSED_ENTRIES if w == "an entry inside a non-exec PT_LOAD only"][0]
    ok = mods[0][1].elf_problem(case3) is not None and mods[1][1].elf_problem(case3) is None
    print("e2u_mutant: %s (the clean code refuses the case below p_vaddr, the mutant passes it)" % ("PASS" if ok else
                                                                                                 "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
