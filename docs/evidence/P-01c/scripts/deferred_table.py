#!/usr/bin/env python3
"""P-01c A2: every deferred form of the S-01 part 1d block (block-1d.sh and its uses file s01-rr-1d.sh), with
blockcheck's result before (1887d2d's loop files) and after (this checkout's). Read only; prints Markdown.

Usage: python3 -I -B docs/evidence/P-01c/scripts/deferred_table.py <1887d2d tools/loop folder> <repo root>
"""
import hashlib
import importlib.util
import os
import sys
import tempfile

S01 = "docs/evidence/S-01/part1d/s01-rr-1d.sh"
BLOCK = "docs/evidence/S-01/part1d/block-1d.sh"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(path, "blockcheck.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def forms(bc, f, declared):
    with open(f, encoding="utf-8") as fh:
        text = fh.read()
    r = bc.Runs("uses", {bc.path_key(p) for p in declared})
    r.scan(text)
    return r.out, text.split("\n")


def count_line(bc, root, extra_uses):
    """check() on a scratch copy of block-1d.sh with extra uses lines and a scratch APPROVED.txt: its count lines."""
    with open(os.path.join(root, BLOCK), encoding="utf-8") as f:
        lines = f.read().split("\n")
    k = max(i for i, l in enumerate(lines) if l.startswith("# uses:"))
    for p in extra_uses:
        with open(os.path.join(root, p), "rb") as f:
            lines.insert(k + 1, "# uses: %s %s" % (p, hashlib.sha256(f.read()).hexdigest()))
    with tempfile.TemporaryDirectory() as d:
        b = os.path.join(d, "block.sh")
        with open(b, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        with open(b, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        with open(os.path.join(d, "APPROVED.txt"), "w") as f:
            f.write("%s  block.sh\n" % sha)
        out, _bad = bc.check(b, os.path.join(d, "APPROVED.txt"), root)
    return [l for l in out if l.startswith(("run forms:", "blockcheck:", "REFUSED"))]


def main(argv):
    old_dir, root = argv[1], argv[2]
    os.chdir(root)
    old, new = load(old_dir, "bc_old"), load(os.path.join(root, "tools", "loop"), "bc_new")
    print("# P-01c deferred forms of the S-01 block (A2), made by `python3 -I -B docs/evidence/P-01c/scripts/"
          "deferred_table.py build/p01c-red/base/tools/loop .`\n")
    for f, declared in ((BLOCK, {S01}), (S01, {S01, "host/serial_dump.py"})):
        o_out, lines = forms(old, f, declared)
        n_out, _ = forms(new, f, declared)
        o_by, n_by = {}, {}
        for s, l, t in o_out:
            o_by.setdefault(l, []).append((s, t))
        for s, l, t in n_out:
            n_by.setdefault(l, []).append((s, t))
        print("## %s (declared: %s)\n" % (f, ", ".join(sorted(declared))))
        print("| Line | Form (start of the line) | 1887d2d | After | After, blockcheck's words |")
        print("|---|---|---|---|---|")
        for l in sorted(set(o_by) | set(n_by)):
            if not any(s == "deferred" for s, _ in o_by.get(l, [])):
                continue
            src = lines[l - 1].strip().replace("|", "\\|")[:70]
            print("| %d | `%s` | %s | %s | %s |" % (
                l, src, ", ".join(s for s, _ in o_by.get(l, [])), ", ".join(s for s, _ in n_by.get(l, [])),
                "; ".join(t.replace("|", "\\|")[:150] for _, t in n_by.get(l, []))))
        print()
    n_old = sum(s == "deferred" for f in (BLOCK, S01) for s, _, _ in forms(old, f, {S01})[0])
    print("Deferred forms at 1887d2d, counted from the two files: %d (R242's 29).\n" % n_old)
    for label, extra in (("block-1d.sh as committed", []), ("with host/serial_dump.py also declared", ["host/serial_dump.py"])):
        print("## check() on %s\n" % label)
        for which, bc in (("1887d2d", old), ("after", new)):
            print("- %s: %s" % (which, " / ".join(count_line(bc, root, extra))))
        print()
    print("**Not kept: none.** Row 616 (`\"$PY\" -I host/serial_dump.py`) passes only with `host/serial_dump.py` declared, "
          "as the run-time check already requires (plan 1c, row 23). Line 38 of block-1d.sh (the qnxsdp-env.sh source) "
          "stays refused, as plan 1c of P-01b said.")


if __name__ == "__main__":
    main(sys.argv)
