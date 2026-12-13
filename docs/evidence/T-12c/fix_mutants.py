"""fix_mutants.py: throwaway, not product code (T-12c; R415: "Each: red first on Codex's own case (copied into a host
test), green, a mutant caught"). Each seeded change of the fixed checker, one at a time, in a clone (never the working
tree), with the test file it names run there after each. A mutant counts as caught only when the run fails with the
failure tag it names (that test ran and failed; CLAUDE.md, T-04c). Each change is one or more exact text replacements,
each of which must occur once in its file (T-01f).
Two lists:
  R415   this card's: the three fixes taken back or weakened (F1 the whole rule-9 line, F2 the SPAWN pid, F3 the
         CYCLE and TRACE times), and one of the section reader for the reader test this card changed;
  T-12B  T-12b's own mutants of the timing gate and of the pipeline (docs/evidence/T-12b/step5_mutants.py and
         step9_mutants.py, read from the clone, their `checker8/` paths read as `checker/`): R415 item 3 made this
         card change the late-cycle helper those tests share (tests/host/test_t12b_timing.py late(): the tick's TRACE
         line now gets the CYCLE line's time), so their mutants are run again to show what the changed tests still
         catch. A T-12b mutant whose text is no longer in one place after the swap's patches is listed as not applied
         and counts neither way.
Before the mutants each test file is run on the clone as it is and must pass (the harness, T-05).
Usage:
    python3 -I -B docs/evidence/T-12c/fix_mutants.py <clone> <tmpdir>
Prints one line per mutant, then `R415 MUTANTS caught=<n> of <m>` and `T-12B MUTANTS caught=<n> of <applied> applied;
not applied <k>`; last line MUTANTS=PASS (exit 0) only when every R415 mutant and every applied T-12b mutant is
caught and at least one T-12b mutant of each of its two lists applied."""

import importlib.util
import os
import re
import subprocess
import sys

EV, RU = "checker/evidence_in.py", "checker/rules.py"
TIE, K8, R415, READER = "test_t12b_tie.py", "test_t12b_k8.py", "test_t12c_r415.py", "test_t12b_reader.py"
TAG = re.compile(r"T12[BC]-[A-Za-z0-9-]+")
FAILURE = re.compile(r"^(FAIL|ERROR): (\S+) \((\S+?)\)")
TAIL = ('[^ ]+ at HEAD, "\n'
        '                      r"blob [0-9a-f]{12}; core [0-9a-f]{7}:[^ ]+")\n')
MUTANTS = (   # (name, file, ((old text, new text), ...), the test file, the failure tag that must appear)
    # F1 taken back: the pattern ends at "replay driver " and is matched as a prefix (the code before R415)
    ("f1-taken-back", EV, ((TAIL, '")\n'), ("RULE9_RE.fullmatch(after[0])", "RULE9_RE.match(after[0])")),
     TIE, "T12C-F1-codex"),
    # F1: the whole pattern, matched as a prefix (text after the line is taken)
    ("f1-prefix", EV, (("RULE9_RE.fullmatch(after[0])", "RULE9_RE.match(after[0])"),), TIE, "T12C-F1-field"),
    # F1: a field may be empty or out of the gate's form
    ("f1-empty-driver", EV, (("replay driver [^ ]+ at HEAD, ", "replay driver [^ ]* at HEAD, "),), TIE,
     "T12C-F1-field"),
    ("f1-any-blob", EV, (("blob [0-9a-f]{12}; core ", "blob [^;]*; core "),), TIE, "T12C-F1-field"),
    ("f1-any-core", EV, (("core [0-9a-f]{7}:[^ ]+", "core [^ ]*"),), TIE, "T12C-F1-field"),
    # F1: the label's form no longer checked (the cases that keep a whole tail)
    ("f1-any-label", EV, (("(?: \\((?:[A-Za-z0-9-]{1,24})?(?: [A-Za-z0-9-]{1,24})*\\))?: replay driver [^ ]+",
                           "[^:]*: ?replay driver [^ ]+"),), TIE, "T12C-F1-label"),
    # F2 taken back: SPAWN's pid named again is the restarted controller
    ("f2-taken-back", RU, (('    if pid == row["pgid"]:\n        return None, ("the motor client after',
                            '    if False:\n        return None, ("the motor client after'),), K8, "T12C-F2-codex"),
    # F2: compared with the fault's tick, not SPAWN's pid
    ("f2-other-value", RU, (('    if pid == row["pgid"]:\n        return None, ("the motor client after',
                             '    if pid == n:\n        return None, ("the motor client after'),), K8, "T12C-F2-codex"),
    # F3 taken back: the two times are not compared
    ("f3-taken-back", EV, (("            if k != t[0] or wall != t[TRACE_WALL]:\n", "            if k != t[0]:\n"),),
     R415, "T12C-F3-codex"),
    # F3: tick 0 left out
    ("f3-not-tick-0", EV, (('zip(s["cycles"], s["trace"]):', 'zip(s["cycles"][1:], s["trace"][1:]):'),), R415,
     "T12C-F3-tick"),
    # F3: the last tick left out
    ("f3-not-the-last", EV, (('zip(s["cycles"], s["trace"]):', 'zip(s["cycles"][:-1], s["trace"][:-1]):'),), R415,
     "T12C-F3-tick"),
    # F3: compared with another TRACE field, so every real section is refused
    ("f3-other-field", EV, (("TRACE_WALL = 11 ", "TRACE_WALL = 10 "),), R415, "T12C-F3-control-row"),
    # F3: only a CYCLE time past the TRACE time refuses
    ("f3-one-way", EV, (("            if k != t[0] or wall != t[TRACE_WALL]:\n",
                         "            if k != t[0] or wall > t[TRACE_WALL]:\n"),), R415, "T12C-F3-tick"),
    # the section reader keeps a CYCLE line's done_ns as its wall_ns: the reader test this card changed
    # (test_red_a_changed_wall_ns_is_the_value_kept) must still catch a reader that keeps another value
    ("reader-keeps-done-as-wall", EV, (("tuple(int(m.group(i)) for i in range(1, 6)))   # k, deadline, wall,",
                                        "tuple(int(m.group(i)) for i in (1, 2, 4, 4, 5)))   # k, deadline, wall,"),),
     READER, "T12C-R2-alone"),
)


def run(clone, tmpdir, test):
    p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover",
                        "-t", "tests/host", "-s", "tests/host", "-p", test, "-v"], cwd=clone, capture_output=True,
                       text=True, timeout=1800, env={"PATH": "/usr/bin:/bin", "TMPDIR": tmpdir})
    failed = sorted({m.group(3).split(".")[1] + "." + m.group(2)
                     for m in map(FAILURE.match, p.stderr.split("\n")) if m})
    return p.returncode, failed, sorted(set(TAG.findall(p.stderr)))


def one(clone, tmpdir, name, path, pairs, test, tag):
    """Apply the change, run the test file, put the file back: (caught, the printed line)."""
    full = os.path.join(clone, path)
    with open(full, encoding="utf-8") as h:
        orig = h.read()
    text = orig
    for old, new in pairs:
        text = text.replace(old, new)
    try:
        with open(full, "w", encoding="utf-8") as h:
            h.write(text)
        rc, failed, tags = run(clone, tmpdir, test)
    finally:
        with open(full, "w", encoding="utf-8") as h:
            h.write(orig)
    hit = rc != 0 and tag in tags
    return hit, "MUTANT %s file=%s test=%s exit=%d caught=%s named=%s failed=%d tags=%s" % (
        name, path, test, rc, "YES" if hit else "NO", tag, len(failed), ",".join(tags) or "-")


def in_one_place(clone, path, pairs):
    with open(os.path.join(clone, path), encoding="utf-8") as h:
        src = h.read()
    return all(src.count(old) == 1 for old, _ in pairs)


def t12b_lists(clone):
    """T-12b's mutants of the changed tests: [(list, name, file, pairs, test, tag)]."""
    out = []
    for script in ("step5_mutants.py", "step9_mutants.py"):
        spec = importlib.util.spec_from_file_location("t12c_" + script[:-3],
                                                      os.path.join(clone, "docs", "evidence", "T-12b", script))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for m in mod.MUTANTS:
            if len(m) == 4:
                name, path, old, new, tag = m[0], "checker8/gates.py", m[1], m[2], m[3]
            else:
                name, path, old, new, tag = m
            out.append((script, name, path.replace("checker8/", "checker/", 1), ((old, new),), mod.TEST, tag))
    return out


def main(clone, tmpdir):
    ok = True
    for test in (TIE, K8, R415, READER, "test_t12b_timing.py", "test_t12b_pipeline.py"):
        rc, failed, _ = run(clone, tmpdir, test)
        print("UNCHANGED test=%s exit=%d failed=%d" % (test, rc, len(failed)))
        ok = ok and rc == 0
    if not ok:
        print("MUTANTS=FAIL (a test file fails on the clone as it is)")
        return 1
    bad = [m[0] for m in MUTANTS if not in_one_place(clone, m[1], m[2])]
    if bad:
        print("MUTANTS=FAIL (not in one place: %s)" % " ".join(bad))
        return 1
    caught = 0
    for name, path, pairs, test, tag in MUTANTS:
        hit, line = one(clone, tmpdir, name, path, pairs, test, tag)
        caught += hit
        print("R415 " + line)
    print("R415 MUTANTS caught=%d of %d" % (caught, len(MUTANTS)))
    kept, applied, skipped, lists = 0, 0, [], set()
    for script, name, path, pairs, test, tag in t12b_lists(clone):
        if not in_one_place(clone, path, pairs):
            skipped.append(name)
            print("T-12B MUTANT %s list=%s file=%s: not applied (its text is not in one place in this tree)" % (
                name, script, path))
            continue
        hit, line = one(clone, tmpdir, name, path, pairs, test, tag)
        applied += 1
        kept += hit
        lists.add(script)
        print("T-12B list=%s %s" % (script, line))
    print("T-12B MUTANTS caught=%d of %d applied; not applied %d%s" % (
        kept, applied, len(skipped), " (%s)" % " ".join(skipped) if skipped else ""))
    good = caught == len(MUTANTS) and kept == applied and len(lists) == 2
    print("MUTANTS=%s" % ("PASS" if good else "FAIL"))
    return 0 if good else 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
