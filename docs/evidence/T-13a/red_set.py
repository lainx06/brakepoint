#!/usr/bin/env python3
"""throwaway, not product code (T-13a's copy of docs/evidence/T-12c/red_set.py, for the commits on extras between the
swap and the owner's tag, R417 item 2; changed: the records it reads are build/t13a/'s, from
docs/evidence/T-13a/suite_par.sh NAME; the named red set is T-12c's own file. T-12c's text follows: T-12c; R417 items 1 and 2: "the swap commit is made with exactly those 38 tests red,
each named in its suite record with its line ... Any other red test is a stop", and the same for every commit until
the owner's tag). Compares one suite run of this repository (docs/evidence/T-12c/suite_par.sh NAME, the parallel
form: tools/loop/suite-par.py, which runs every folder; `make host-test` stops at the first failing folder) with
the named red set, docs/evidence/T-12c/step1/suite-swap-failures.txt (38 tests of four modules of tests/host).

    python3 -I -B docs/evidence/T-13a/red_set.py NAME

Reads build/t13a/suite-NAME-{host,hero,times}.txt; writes nothing. A red test is one with a failure block
("FAIL: <test> (<id>)" or "ERROR: ...") in the host record. Wanted, each printed with its result:
  1. the red tests' ids are the named ids, no more and no fewer;
  2. every red test is a FAIL (not an ERROR) and its block holds the whole text of verify.sh's line:
       verify.sh: the tag checker-v8 is not in this clone (git fetch --tags)
  3. the result lines that end FAIL or ERROR name the same ids as the blocks (a test with a docstring has its id on
     the line before its result: the runner prints the docstring's first line in between);
  4. the folder lines: tests/host is the one folder that FAILs, with the named count of failures, 0 errors and the
     named ids' modules, no other; every other folder line is PASS; the last line of the suite says the same;
  5. host-test's exit is 1; hero-test's exit is 0 with a PASS line;
  6. the hash list checked (check rc=0) and the kernel log line ends ": 0" (R305).
Prints every red test (its id, whether it is named, whether its block holds the line), every named test that is not
red, the folder lines and the number of tests the "Ran <n> tests" lines add up to. Prints no path of this machine.
Last line: RED_SET=SAME (...) with exit 0, or RED_SET=DIFFERENT (<reasons>) with exit 1; 2 when a record is missing.
A reading of the records only: it says nothing about why a test is red beyond the line its block holds."""

import hashlib
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
B = os.path.join(REPO, "build", "t13a")
NAMED = os.path.join(REPO, "docs", "evidence", "T-12c", "step1", "suite-swap-failures.txt")
LINE = "verify.sh: the tag checker-v8 is not in this clone (git fetch --tags)"
BAR = "=" * 70
DASH = "-" * 70


def blocks(host):
    """[(kind, id, body)] for each failure block; a body ends at the next block or at the runner's "Ran" line."""
    out = []
    for part in ("\n" + host).split("\n" + BAR + "\n")[1:]:
        m = re.match(r"(FAIL|ERROR): (\S+) \((\S+?)\)", part)
        if not m:
            out.append(("UNREADABLE", part.split("\n", 1)[0][:80], ""))
            continue
        body = part.split("\n" + DASH + "\nRan ", 1)[0]
        out.append((m.group(1), m.group(3), body))
    return out


def main(argv):
    if len(argv) != 1 or not re.match(r"^[a-z0-9][a-z0-9-]{0,20}$", argv[0]):
        print("usage: red_set.py NAME", file=sys.stderr)
        return 2
    n = argv[0]
    text = {}
    for kind in ("host", "hero", "times"):
        p = os.path.join(B, "suite-%s-%s.txt" % (n, kind))
        if not os.path.isfile(p) or os.path.getsize(p) == 0:
            print("red_set: missing or empty: build/t13a/suite-%s-%s.txt" % (n, kind))
            return 2
        with open(p, "rb") as f:
            raw = f.read()
        text[kind] = raw.decode("utf-8", "replace")
        print("# %s  suite-%s-%s.txt" % (hashlib.sha256(raw).hexdigest(), n, kind))
    with open(NAMED, "rb") as f:
        raw = f.read()
    print("# %s  step1/suite-swap-failures.txt (the named red set)" % hashlib.sha256(raw).hexdigest())
    named = re.findall(r"^FAIL (\S+): the tag line: yes$", raw.decode("utf-8"), re.M)
    bad = []
    if len(named) != 38 or len(set(named)) != 38:
        bad.append("the named list gives %d ids (%d different), not 38" % (len(named), len(set(named))))
    named_set = set(named)
    host = text["host"]
    bl = blocks(host)
    red = {}
    for kind, tid, body in bl:
        if kind == "UNREADABLE":
            bad.append("a block whose first line is not a failure's: %r" % tid)
            continue
        red.setdefault(tid, []).append((kind, LINE in body))
    for tid in sorted(red):
        kinds = sorted(set(k for k, _ in red[tid]))
        has = all(h for _, h in red[tid])
        print("RED %s: %s; named: %s; the tag line: %s%s" % (
            tid, "+".join(kinds), "yes" if tid in named_set else "NO", "yes" if has else "NO",
            "" if len(red[tid]) == 1 else "; blocks: %d" % len(red[tid])))
        if tid not in named_set:
            bad.append("red and not named: %s" % tid)
        if kinds != ["FAIL"]:
            bad.append("not a plain FAIL: %s" % tid)
        if not has:
            bad.append("no tag line in its block: %s" % tid)
    for tid in sorted(named_set - set(red)):
        print("NOT RED %s (named)" % tid)
        bad.append("named and not red: %s" % tid)
    res, hl = set(), host.split("\n")
    for i, ln in enumerate(hl):
        if not re.search(r" \.\.\. (?:FAIL|ERROR)$", ln):
            continue
        # the runner's line "<test> (<id>) ... FAIL"; with a docstring, "<test> (<id>)" and then "<its first line> ... FAIL"
        m = re.match(r"\s*\S+ \((\w+(?:\.\w+)+)\)", ln) or (re.fullmatch(r"\S+ \((\w+(?:\.\w+)+)\)", hl[i - 1]) if i else None)
        if m is None:
            bad.append("a result line whose test cannot be read: %r" % ln[:80])
        else:
            res.add(m.group(1))
    print("result lines ending FAIL or ERROR: %d ids; the same ids as the blocks: %s" % (
        len(res), "yes" if res == set(red) else "NO"))
    if res != set(red):
        bad.append("the result lines and the blocks name different tests")
    mods = sorted(set(t.split(".")[0] + ".py" for t in named_set))
    folders = re.findall(r"^host-test \((\S+)\): (PASS|FAIL) \((.*)\)$", host, re.M)
    for name, verdict, rest in folders:
        print("folder %s: %s (%s)" % (name, verdict, rest))
    want = "%d failures, 0 errors; %s" % (len(named_set), ", ".join(mods))
    failing = [(name, rest) for name, verdict, rest in folders if verdict == "FAIL"]
    if failing != [("tests/host", want)]:
        bad.append("the failing folder lines are not the one wanted, tests/host: FAIL (%s)" % want)
    if len(folders) < 2 or len(set(name for name, _, _ in folders)) != len(folders):
        bad.append("%d folder lines (a folder twice, or fewer than 2)" % len(folders))
    last = [ln for ln in host.split("\n") if ln.startswith("host-test: ")]
    print("suite line: %s" % (last[-1] if last else "none"))
    if len(last) != 1 or last[0] != "host-test: FAIL (%d failures, 0 errors; tests/host: %s)" % (
            len(named_set), ", ".join(mods)):
        bad.append("the suite's last line is not the one wanted")
    ran = sum(int(x) for x in re.findall(r"^Ran ([0-9]+) tests? in ", host, re.M))
    print("tests run in all (the Ran lines added up): %d; red: %d; not red: %d" % (ran, len(red), ran - len(red)))
    hx = [ln for ln in host.split("\n") if ln.startswith("host-test exit=")]
    print("exit lines: %s; %s" % (" ".join(hx) or "none", " ".join(
        ln for ln in text["hero"].split("\n") if ln.startswith(("hero-test exit=", "hero-test: PASS", "hero-test: FAIL")))))
    if hx != ["host-test exit=1"]:
        bad.append("host-test's exit line is not exit=1")
    hero = text["hero"].split("\n")
    if "hero-test exit=0" not in hero or not any(ln.startswith("hero-test: PASS (") for ln in hero):
        bad.append("hero-test did not pass")
    times = text["times"].split("\n")
    k = [ln for ln in times if ln.startswith("r305: kernel log lines")]
    files_ok = sum(1 for ln in times if re.match(r"^\S+: OK$", ln))
    files_bad = sum(1 for ln in times if re.match(r"^\S+: FAILED", ln))
    print("hash list: %d files OK, %d not; %s; %s" % (
        files_ok, files_bad, "check rc=0" if "check rc=0" in times else "no check rc=0 line",
        k[0] if len(k) == 1 else "no single r305 line"))
    if "check rc=0" not in times or files_bad or not files_ok:
        bad.append("the hash list did not check")
    if len(k) != 1 or not k[0].endswith(": 0"):
        bad.append("the kernel log line does not end ': 0'")
    if bad:
        print("RED_SET=DIFFERENT (%s)" % "; ".join(bad[:8]))
        return 1
    print("RED_SET=SAME (%d red = the %d named, each a FAIL whose block holds the tag line; no other failure or "
          "error; tests/host the one failing folder; hero-test PASS)" % (len(red), len(named_set)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
