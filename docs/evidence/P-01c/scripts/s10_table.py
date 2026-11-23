#!/usr/bin/env python3
"""P-01c scope 10 (R260 (c)): each row of docs/evidence/P-01c/tools/p01c_s10_rows.py read by blockcheck's reader of
1887d2d's, 63dc40d's and this checkout's loop files (nothing declared). Read only; prints Markdown.

Usage: python3 -I -B docs/evidence/P-01c/scripts/s10_table.py <1887d2d tools/loop> <63dc40d tools/loop> <repo root>
"""
import importlib.util
import os
import sys


def load(folder, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(folder, "blockcheck.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def result(bc, body):
    r = bc.Runs("block", set())
    r.scan(body + "\n")
    refused = [t for s, _, t in r.out if s == "REFUSED"]
    if refused and all(x.startswith("cannot read the shell text") for x in refused):
        return "REFUSED (the reader can't read it)"
    if refused:
        return "REFUSED"
    return "PASS (%s)" % (", ".join(sorted({s for s, _, _ in r.out})) or "nothing recognised")


def main(argv):
    root = argv[3]
    sys.path.insert(0, os.path.join(root, "docs", "evidence", "P-01c", "tools"))
    import p01c_s10_rows as rows  # noqa: E402
    old, mid, new = load(argv[1], "bc_1887"), load(argv[2], "bc_63dc"), load(os.path.join(root, "tools", "loop"), "bc_now")
    print("# P-01c scope 10: the table of R260 (c)\n")
    print("Every reserved word and every place bash performs an expansion, from bash(1) (GNU Bash 5.2) \"RESERVED "
          "WORDS\", \"EXPANSION\", \"REDIRECTION\" and \"Coprocesses\", with a literal `. attack/x.sh` (an undeclared "
          "file) placed there. Made by `python3 -I -B docs/evidence/P-01c/scripts/s10_table.py "
          "build/p01c-red/base/tools/loop build/p01c-red/63dc40d/tools/loop .` (blockcheck's reader, nothing "
          "declared). The test of each row is `test_p01c_s10_table.py` (through `run-block.sh --check-only`).\n")
    print("| Row | bash(1) | Place | 1887d2d | 63dc40d | After |")
    print("|---|---|---|---|---|---|")
    for rid, section, place, body, _why in rows.ROWS:
        print("| %s | %s | %s | %s | %s | %s |" % (rid, section, place.replace("|", "\\|"), result(old, body),
                                                 result(mid, body), result(new, body)))
    print("\n## Controls (must pass)\n")
    print("| Row | bash(1) | Place | 1887d2d | 63dc40d | After |")
    print("|---|---|---|---|---|---|")
    for rid, section, place, body in rows.CONTROLS:
        print("| %s | %s | %s | %s | %s | %s |" % (rid, section, place, result(old, body), result(mid, body),
                                                 result(new, body)))
    print("\n## Expansions that run no command (no row)\n")
    for what, why in rows.NO_CODE:
        print("- %s: %s." % (what, why))


if __name__ == "__main__":
    main(sys.argv)
