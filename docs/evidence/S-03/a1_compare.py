#!/usr/bin/env python3
"""throwaway, not product code (S-03 A1, A3): the (folder, test id, outcome) lines and the totals of three host-suite
outputs made by docs/evidence/S-03/a1.sh: `make host-test` once and tools/loop/suite-par.py twice.

Usage (repository root): python3 -I -B docs/evidence/S-03/a1_compare.py BUILD_DIR OUT_DIR
Reads BUILD_DIR/suite-a1-{serial,par1,par2}-{host,times}.txt. From each output it takes every `unittest -v` result
line (the result on the test's own line, or on a later line when output came between), grouped by the folder line
that ends each folder's part: in the serial output `host-test: ...` is tests/host and `host-test (<folder>): ...` an
evidence folder; in suite-par.py's output every folder has `host-test (<folder>): ...` and the last `host-test: ...`
line is the total. Each input must exist and not be empty; its own count of result lines must equal the sum of its
runner's `Ran <n> tests` lines and of its folder lines' numbers, and suite-par.py's total line must equal its folder
lines' sum, or the answer is A1=FAIL whatever the diff says.
Writes OUT_DIR/{serial,par1,par2}.ids.txt (sorted `<folder> <test id> <outcome>` lines, then one line per folder and
a TOTAL line) and OUT_DIR/diff.txt (GNU `diff -U0` of serial against par1, then against par2: empty when the three
are the same). Then it plants two changes in a copy of par1's list (one outcome, one test left out) and requires the
diff to show exactly those (PLANTED=seen): a comparison that cannot see a change says so.
Prints the record; last lines A1=PASS|FAIL and A3=PASS|FAIL (each parallel host_seconds at most half the serial).
Exit 0 only if both PASS.
Its first run (inside a1.sh, 2026-12-12; kept whole in a1-run.txt) printed PLANTED=NOT as wanted and so A1=FAIL
on three equal lists: the planted check counted the empty string after the diff's last newline as a changed line
(`"" in "+-"` is true), 4 for the 3 wanted. The test of a line's first character is now against the two characters;
what the check wants is unchanged. The second run, on the same three outputs, is a1-compare.txt.
"""
import collections
import hashlib
import os
import re
import subprocess
import sys

OUTCOME = r"(ok|FAIL|ERROR|expected failure|unexpected success|skipped .*)"
FULL = re.compile(r"^(\w+) \(([\w.]+)\) \.\.\. " + OUTCOME + r"$")
START = re.compile(r"^(\w+) \(([\w.]+)\)( \.\.\. .*)?$")
TAIL = re.compile(r"(?:^|\.\.\. |\s)" + OUTCOME + r"$")
RAN = re.compile(r"^Ran (\d+) tests? in ")
LABEL = re.compile(r"^host-test(?: \((.+?)\))?: (PASS \((\d+) tests, (\d+) skipped\)|FAIL.*)$")
SECONDS = re.compile(r"^host suite: (.+); host_seconds=(\d+)$", re.M)
EXIT = re.compile(r"^host-test exit=(\d+)$", re.M)
NAMES = ("serial", "par1", "par2")


def read(path, parallel):
    """({(folder, id, outcome): n}, {folder: (verdict, tests, skipped)}, total line or None, problems)."""
    with open(path, "rb") as f:
        data = f.read()
    problems = []
    if not data:
        return collections.Counter(), {}, None, ["%s is empty" % path]
    tests, folders, total = collections.Counter(), {}, None
    cur, ran, pending = [], 0, None
    for raw in data.decode("utf-8", "replace").split("\n"):
        line = raw.rstrip("\r")
        m = FULL.match(line)
        if m:
            if pending:
                problems.append("no result line for %s" % pending)
            pending = None
            cur.append((m.group(2), m.group(3)))
            continue
        m = START.match(line)
        if m:
            if pending:
                problems.append("no result line for %s" % pending)
            pending = m.group(2)
            continue
        m = RAN.match(line)
        if m:
            ran += int(m.group(1))
            if pending:
                problems.append("no result line for %s" % pending)
            pending = None
            continue
        m = LABEL.match(line)
        if m:
            numbers = (int(m.group(3)), int(m.group(4))) if m.group(3) else (None, None)
            verdict = "PASS" if m.group(3) else "FAIL"
            if parallel and m.group(1) is None:
                if total is not None or cur or ran:
                    problems.append("a second total line, or results after the last folder line")
                total = (verdict,) + numbers
                continue
            folder = m.group(1) or "tests/host"
            if folder in folders:
                problems.append("two folder lines for %s" % folder)
            for t in cur:
                tests[(folder,) + t] += 1
            folders[folder] = (verdict,) + numbers
            if numbers[0] != len(cur) or ran != len(cur):
                problems.append("%s: %d result lines, the runner's Ran lines say %d, its folder line %s"
                                % (folder, len(cur), ran, numbers[0]))
            cur, ran = [], 0
            continue
        if pending:
            m = TAIL.search(line)
            if m:
                cur.append((pending, m.group(1)))
                pending = None
    if cur or ran or pending:
        problems.append("result lines after the last folder line")
    if not folders:
        problems.append("no folder line")
    if parallel:
        sums = (sum(v[1] or 0 for v in folders.values()), sum(v[2] or 0 for v in folders.values()))
        if total is None or total[1:] != sums:
            problems.append("the total line %s is not the folder lines' sum %s" % (total, sums))
    return tests, folders, total, problems


def ids_text(tests, folders):
    lines = ["%s %s %s" % k for k in sorted(tests.elements())]
    for f in sorted(folders):
        lines.append("FOLDER %s %s tests=%s skipped=%s" % ((f,) + folders[f]))
    lines.append("TOTAL tests=%d skipped=%d folders=%d" % (sum(v[1] or 0 for v in folders.values()),
                                                           sum(v[2] or 0 for v in folders.values()), len(folders)))
    return "\n".join(lines) + "\n"


def diff(a, b):
    p = subprocess.run(["diff", "-U0", a, b], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    return p.returncode, p.stdout.decode("utf-8", "replace")


def main(argv):
    if len(argv) != 3:
        print("usage: a1_compare.py BUILD_DIR OUT_DIR")
        return 2
    build, out = argv[1], argv[2]
    os.makedirs(out, exist_ok=False)
    why = []
    seconds = {}
    texts = {}
    for name in NAMES:
        host = os.path.join(build, "suite-a1-%s-host.txt" % name)
        times = os.path.join(build, "suite-a1-%s-times.txt" % name)
        for p in (host, times):
            if not os.path.isfile(p) or os.path.getsize(p) == 0:
                print("A1=FAIL (%s is missing or empty)" % p)
                print("A3=FAIL (no times)")
                return 1
        with open(host, "rb") as f:
            raw = f.read()
        with open(times, encoding="utf-8") as f:
            ttext = f.read()
        tests, folders, total, problems = read(host, name != "serial")
        m, x = SECONDS.search(ttext), EXIT.search(raw.decode("utf-8", "replace"))
        seconds[name] = int(m.group(2)) if m else None
        texts[name] = ids_text(tests, folders)
        with open(os.path.join(out, name + ".ids.txt"), "w", encoding="utf-8") as f:
            f.write(texts[name])
        outcomes = collections.Counter(k[2].split(" ")[0] for k in tests.elements())
        print("%-6s %s sha256 %s bytes %d" % (name, os.path.basename(host), hashlib.sha256(raw).hexdigest(), len(raw)))
        print("       %s; exit line: %s; hash list check: %s" % (
            m.group(0) if m else "no host_seconds line", x.group(0) if x else "none",
            "rc=0" if "\ncheck rc=0\n" in ttext else "NOT rc=0"))
        print("       result lines %d in %d folders, outcomes %s; folder lines PASS %d FAIL %d%s" % (
            sum(tests.values()), len(folders), dict(sorted(outcomes.items())),
            sum(1 for v in folders.values() if v[0] == "PASS"), sum(1 for v in folders.values() if v[0] != "PASS"),
            "" if total is None else "; total line %s (%s tests, %s skipped)" % total))
        print("       %s.ids.txt sha256 %s lines %d" % (name, hashlib.sha256(texts[name].encode("utf-8")).hexdigest(),
                                                       texts[name].count("\n")))
        if "\ncheck rc=0\n" not in ttext:
            problems.append("the hash list check after the run is not rc=0")
        if not x or x.group(1) != "0":
            problems.append("the run's exit line is not 0")
        if not tests:
            problems.append("no result lines")
        for p in problems:
            why.append("%s: %s" % (name, p))
    d1 = diff(os.path.join(out, "serial.ids.txt"), os.path.join(out, "par1.ids.txt"))
    d2 = diff(os.path.join(out, "serial.ids.txt"), os.path.join(out, "par2.ids.txt"))
    with open(os.path.join(out, "diff.txt"), "w", encoding="utf-8") as f:
        f.write(d1[1] + d2[1])
    print("diff -U0 serial.ids.txt par1.ids.txt: exit %d, %d bytes" % (d1[0], len(d1[1])))
    print("diff -U0 serial.ids.txt par2.ids.txt: exit %d, %d bytes" % (d2[0], len(d2[1])))
    print("diff.txt bytes %d" % os.path.getsize(os.path.join(out, "diff.txt")))
    if d1[0] != 0 or d2[0] != 0 or d1[1] or d2[1]:
        why.append("the three lists differ (diff.txt)")
    # the comparison shown a change: one outcome altered and one test left out of a copy of par1's list
    lines = texts["par1"].split("\n")
    seen = "no result line to change"
    idx = [i for i, x in enumerate(lines) if x.endswith(" ok")]
    if len(idx) >= 2:
        a, b = idx[0], idx[-1]
        gone, changed = lines[b], lines[a][:-3] + " FAIL"
        planted = lines[:a] + [changed] + lines[a + 1:b] + lines[b + 1:]
        path = os.path.join(out, "planted.ids.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(planted))
        rc, text = diff(os.path.join(out, "serial.ids.txt"), path)
        os.remove(path)
        body = sorted(x for x in text.split("\n") if x[:1] in ("+", "-") and not x.startswith(("+++", "---")))
        want = sorted(["-" + lines[a], "+" + changed, "-" + gone])
        seen = "seen" if rc == 1 and body == want and not d1[1] else \
            "NOT as wanted (exit %d, %d changed lines; needs an empty diff.txt first)" % (rc, len(body))
    print("PLANTED=%s (one outcome changed to FAIL and one test left out of a copy of par1.ids.txt, against "
          "serial.ids.txt: diff exit 1 with exactly those three lines)" % seen)
    if seen != "seen":
        why.append("the planted change was not shown")
    print("A1=%s" % ("PASS" if not why else "FAIL (%s)" % "; ".join(why)))
    s = seconds
    if None in s.values() or not s["serial"]:
        a3 = "FAIL (a host_seconds line is missing)"
    else:
        worst = max(s["par1"], s["par2"])
        a3 = "%s (serial %d s, parallel %d s and %d s; the slower is %.1f%% of serial, the limit 50%%)" % (
            "PASS" if 2 * worst <= s["serial"] else "FAIL", s["serial"], s["par1"], s["par2"],
            100.0 * worst / s["serial"])
    print("A3=%s" % a3)
    return 0 if not why and a3.startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
