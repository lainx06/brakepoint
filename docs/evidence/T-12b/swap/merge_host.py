#!/usr/bin/env python3
"""T-12b step 15 (plan section 6, the host/evidence.py and host/a6_check.py row): the swap's merge of the run gate.

    python3 -I -B merge_host.py CLONE

In the scratch clone CLONE (never this tree; swap.sh checks), host/evidence.py takes host/evidence8.py's names and
host/a6_check.py takes host/a6_forms8.py's functions (plan section 6: "the two become one run gate"; freeze_check's
CHECKER_PATHS keeps naming exactly these two host files). Each merged file is the old file's text without its
`if __name__ == "__main__"` tail, a marker line, then the v8 file's code after its docstring, so both parts stay as
they were tested; the v8 code's private copies of the old file (evidence8's `import evidence`, a6_forms8's load_a6)
are made from the merged file's own text up to the marker line, so a copy holds the committed-form part only and runs
as it ran beside the v8 file. Every edit is an exact text that must occur exactly once (else the script refuses,
exit 1, and writes nothing). evidence8.py and a6_forms8.py are left for swap.sh to remove.
"""

import os
import sys

TAIL = '\n\nif __name__ == "__main__":\n    sys.exit(main(sys.argv[1:]))\n'


def read(root, rel):
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        return f.read()


def once(text, old, new, what):
    n = text.count(old)
    if n != 1:
        raise SystemExit("merge_host: %s: the text occurs %d times, not once: %r" % (what, n, old[:80]))
    return text.replace(old, new)


def core(root, rel):
    text = read(root, rel)
    if not text.endswith(TAIL):
        raise SystemExit("merge_host: %s does not end with its __main__ tail" % rel)
    return text[:-len(TAIL)] + "\n"


def body(root, rel, first):
    """The v8 file's text from its first import line on (its shebang and docstring left out)."""
    text = read(root, rel)
    return text[text.index("\n" + first + "\n") + 1:]


def doc_lines(root, rel, start):
    """The v8 file's docstring from the line that starts with `start` to its end, as comment lines."""
    text = read(root, rel)
    doc = text[text.index('"""') + 3:]
    doc = doc[:doc.index('"""')]
    doc = doc[doc.index("\n" + start) + 1:]
    return "".join(("# " + l).rstrip() + "\n" for l in doc.rstrip("\n").split("\n"))


EVIDENCE_HEAD = '''# ===== the new forms (T-12, T-12b; host/evidence8.py's names, taken at the swap) =====
# Everything above this line is the committed-form reader as it was beside host/evidence8.py; CORE below is a private
# copy of exactly those lines (core_copy), which the code below calls `evidence`, as host/evidence8.py did. Names
# defined below replace the ones above in this module: what callers of host/evidence.py read from the swap on.
%s
import types  # noqa: E402

MARK = "# " + "=" * 5 + " the new forms"   # the marker line's start (built here so this line is not the marker)


def core_copy(name):
    """A private copy of the committed-form reader: this file's text up to its marker line, run as module `name`."""
    path = os.path.realpath(__file__)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    mod = types.ModuleType(name)
    mod.__file__ = path
    exec(compile(text[:text.index("\\n" + MARK) + 1], path, "exec"), mod.__dict__)
    return mod


'''

A6_HEAD = '''# ===== the new forms (T-12, T-12b; host/a6_forms8.py's functions, taken at the swap) =====
# Everything above this line is the committed-form gate as it was beside host/a6_forms8.py; load_a6 below makes private
# copies of exactly those lines, with host/evidence.py's committed-form reader (CORE) as their `evidence`, as they had
# beside host/evidence8.py, and gate() makes the copy the command runs, with host/evidence.py's new forms and the four
# functions below (rules 8, 9 and 10), as host/a6_forms8.py's gate() did.
%s
import types  # noqa: E402

MARK = "# " + "=" * 5 + " the new forms"   # the marker line's start (built here so this line is not the marker)

'''


def merge_evidence(root):
    old = core(root, "host/evidence.py")
    new = body(root, "host/evidence8.py", "import argparse")
    reexp_start = new.index("sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))\nimport evidence  #")
    reexp_end = new.index("writer_plain)\n", reexp_start) + len("writer_plain)\n")
    block = new[reexp_start:reexp_end]
    names = block[block.index("(  #"):].split("\n", 1)[1].replace(")", "").replace("\n", " ").split(",")
    names = [n.strip() for n in names if n.strip()]
    repl = ('CORE = core_copy("evidence_core")   # the committed-form reader above, as a module of its own\n'
            'evidence = CORE   # the name the code below calls it by\n'
            'for _name in (%s):   # re-exported from CORE, unchanged\n'
            '    globals()[_name] = getattr(CORE, _name)\n' % ", ".join('"%s"' % n for n in names))
    new = new[:reexp_start] + repl + new[reexp_end:]
    head = EVIDENCE_HEAD % doc_lines(root, "host/evidence8.py", "What this file adds")
    return old + "\n" + head + new


def merge_a6(root):
    old = core(root, "host/a6_check.py")
    new = body(root, "host/a6_forms8.py", "import atexit")
    new = once(new, 'HERE = os.path.dirname(os.path.realpath(__file__))\nsys.path.insert(0, HERE)\n'
                    'import evidence8  # noqa: E402\n\nA6_PATH = os.path.join(HERE, "a6_check.py")\n',
               'HERE = os.path.dirname(os.path.realpath(__file__))\n'
               'A6_PATH = os.path.realpath(__file__)   # this file: its text above the marker line is the committed-'
               'form gate\n', "a6 import")
    new = once(new, '''def load_a6(name):
    """A private copy of host/a6_check.py under `name`: its own module globals."""
    spec = importlib.util.spec_from_file_location(name, A6_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
''', '''def load_a6(name):
    """A private copy of the committed-form gate (this file's text up to the marker line) under `name`: its own module
    globals, its `evidence` the committed-form reader (host/evidence.py's CORE)."""
    with open(A6_PATH, encoding="utf-8") as f:
        text = f.read()
    mod = types.ModuleType(name)
    mod.__file__ = A6_PATH
    exec(compile(text[:text.index("\\n" + MARK) + 1], A6_PATH, "exec"), mod.__dict__)
    mod.evidence = evidence.CORE
    return mod
''', "load_a6")
    new = once(new, "    mod.evidence = evidence8\n", "    mod.evidence = evidence\n", "gate evidence")
    new = new.replace("evidence8.", "evidence.")
    if "evidence8" in new or "a6_forms8" in new:
        raise SystemExit("merge_host: a6: a name of the v8 files is left: %d" % (new.count("evidence8")
                                                                                  + new.count("a6_forms8")))
    head = A6_HEAD % doc_lines(root, "host/a6_forms8.py", "The new forms, from docs/trace-format.md")
    return old + "\n" + head + new


def main(argv):
    if len(argv) != 1:
        raise SystemExit("usage: merge_host.py CLONE")
    root = argv[0]
    out = {"host/evidence.py": merge_evidence(root), "host/a6_check.py": merge_a6(root)}
    for rel, text in out.items():
        compile(text, rel, "exec")
        with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
            f.write(text)
        print("merge_host: wrote %s (%d lines)" % (rel, text.count("\n")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
