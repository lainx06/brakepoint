#!/usr/bin/env python3
"""T-20 A1 (NEXT 140): every {...} of the README filled, and each number of the README's new sections, of the voice
lines and of the evidence index beside the committed record that gives it.

Checks, each printed as a line; the last line is A1=PASS only when every check passes:
- PLACEHOLDER: no `{...}` is left in the README.
- CLAIM: each entry of CLAIMS below: the README (or voice-lines) text is there, the record's line holds the quoted
  text, and the number shown is the record's value through the stated conversion (um to m, ticks to ms, ...).
- CARD: the README's plain report card, cell by cell, against f1's checker-v8 matrix (K1-K6; "-" is "does not
  apply"); the rules left out (K7, K8) "does not apply" in every row of the card; the four rows left out (L1, L2, L3,
  D1) INCONCLUSIVE in every rule; the card's rows and those four are every row of the matrix.
- COPY: the Commands table and its next paragraph are lines of T-13a's draft (docs/evidence/T-13a/commands.md).
- BLOCK: each example in "Commands": its `$` line is a record's command line (docs/evidence/T-20/commands/), and every
  other line is one of that record's lines, in the record's order (a line ending " ..." is a cut line: the record's
  line starts with it); "..." marks lines left out.
- NUMBER: every number in the prose of the README's new sections (from the top to "## What this repository holds";
  not inside a checked table or block, not part of a name such as C6, T-12c or a hash) is inside a CLAIM text. One
  not covered FAILs.
- INDEX (when docs/evidence-index.md exists): each row's record text is on the cited line (or lines) of a tracked
  file, and each row's claim is a text of the README (in quotes, then at most one note in brackets, R424 item 3) or
  of the voice lines. A cell's `\\|` is a pipe of its text
  (GitHub's table escape); a text holding a backtick is in a double-backtick span; white space is compared
  collapsed.
Usage (repository root): python3 -I -B docs/evidence/T-20/claims_check.py [--root DIR]
Exit 0: A1=PASS; 1: a check failed; 2: bad arguments or an input missing. Reads only; stdlib only.
"""
import argparse
import os
import re
import subprocess
import sys

F1 = "docs/evidence/T-12c/f1/verdicts/"
TL = "docs/evidence/T-12c/f1/timeline/"
CMD = "docs/evidence/T-20/commands/"
END_NEW = "## What this repository holds"


def um_m2(v):          # um (or um/s) to metres with two decimals, half up (the checker's own rounding)
    c = (int(v) + 5000) // 10000
    return "%d.%02d" % (c // 100, c % 100)


def um_m1(v):          # um/s to metres a second with one decimal (the voice line's form)
    c = (int(v) + 50000) // 100000
    return "%d.%d" % (c // 10, c % 10)


# (where, text, record, line, record text, conversion of the record's number -> shown text, shown text)
# `where` is README or VOICE; `conv` takes the regex group 1 of `pick` from the record text.
CLAIMS = [
    ("README", "stopped 0.12 m short of the person", F1 + "C6.md", 38, "- `final_gap_um`: 120000",
     r"(\d+)$", um_m2, "0.12"),
    ("README", "still moving at 0.40 m/s", F1 + "C7.md", 11,
     "FAIL: the robot reached the person at tick 594, still moving at 0.40 m/s.", r"at (\d\.\d\d) m/s", str, "0.40"),
    ("README", "still moving at 0.40 m/s", F1 + "C7.md", 18, "- `v_um_s`: 400000", r"(\d+)$", um_m2, "0.40"),
    ("README", "\"braked 0.09 m too late\"", F1 + "C7.md", 44, "FAIL: the robot braked 0.09 m too late.",
     r"braked (\d\.\d\d) m", str, "0.09"),
    ("README", "held the control loop for 80 milliseconds", TL + "C7.check-console.txt", 21,
     "the control thread's write of 53 bytes waits from tick 506 to tick 514 in the kernel trace",
     r"from tick (\d+) to tick (\d+)", None, "80"),
    ("README", "held the control loop for 80 milliseconds", F1 + "C7.md", 179, "- tick length: 10 ms",
     r"(\d+) ms", str, "10"),
    ("README", "new checker is stricter on 30 of their cells", "docs/evidence/T-12c/step4/a4-verify.txt", 39,
     "checker-v8, the checker here, is stricter on 30 of them.", r"stricter on (\d+) of", str, "30"),
    ("README", "at commit `013d2b5ac24f06fd2b87d14c13d227d9190701ea`", "docs/evidence/T-12c/step4/a4-verify.txt", 45,
     "checker: checker-v8 (013d2b5ac24f06fd2b87d14c13d227d9190701ea)", r"\(([0-9a-f]{40})\)", str,
     "013d2b5ac24f06fd2b87d14c13d227d9190701ea"),
    ("README", "A clock fault was found and fixed on 2026-12-13", "docs/evidence/T-12c/swap.md", 11,
     "- The cause and the fix, as the owner found them", None, None, None),
    ("README", "A clock fault was found and fixed on 2026-12-13", "docs/evidence/T-12c/next-136.txt", 9,
     "The clock (owner, 2026-12-13 ~12:50 ET)", r"owner, (\d{4}-\d\d-\d\d)", str, "2026-12-13"),
    ("README", "fresh lab run of 2026-12-13, `lab-20261213T210439Z`", F1 + "matrix.md", 1,
     "# Verdict matrix of run lab-20261213T210439Z", r"run lab-(\d{4})(\d\d)(\d\d)T", None, "2026-12-13"),
    ("README", "fresh lab run of 2026-12-13;", F1 + "matrix.md", 1,
     "# Verdict matrix of run lab-20261213T210439Z", r"run lab-(\d{4})(\d\d)(\d\d)T", None, "2026-12-13"),
    ("README", "exit 0 when\n  every applying rule PASSes, 1 on any FAIL, 2 on INCONCLUSIVE, 3 when a record is tampered or broken",
     CMD + "grade-f1.txt", 27, "0 every applying cell is PASS; 1 a cell is FAIL; 2 no cell is FAIL and a cell is "
     "INCONCLUSIVE, or no cell applies; 3 the checker refused the run as tampered with or broken", None, None, None),
    ("README", "they do not change its\nexit code (0)", CMD + "doctor.txt", 33, "exit=0", r"exit=(\d+)", str, "0"),
    ("README", "on QNX 8.0", "docs/evidence/T-12c/runs/lab-20261213T210439Z/env.txt", 15,
     "marketingVersion=8.0 Build 141", r"marketingVersion=(\d+\.\d+) ", str, "8.0"),
    ("README", "Brakepoint runs a robot's control program on QNX 8.0", "docs/evidence/T-12c/runs/lab-20261213T210439Z/env.txt",
     15, "marketingVersion=8.0 Build 141", r"marketingVersion=(\d+\.\d+) ", str, "8.0"),
    ("README", "QNX SDP 8.0, then `make lab`", "docs/evidence/T-12c/runs/lab-20261213T210439Z/env.txt", 15,
     "name=QNX® Software Development Platform 8.0;", r"Platform (\d+\.\d+);", str, "8.0"),
    ("VOICE", "L5 Top: it stops 0.12 metres short of the person.", F1 + "C6.md", 38, "- `final_gap_um`: 120000",
     r"(\d+)$", um_m2, "0.12"),
    ("VOICE", "still moving at 0.4 metres a second", F1 + "C7.md", 18, "- `v_um_s`: 400000", r"(\d+)$", um_m1, "0.4"),
    ("VOICE", "it braked 0.09 metres too late", F1 + "C7.md", 44, "FAIL: the robot braked 0.09 m too late.",
     r"braked (\d\.\d\d) m", str, "0.09"),
    ("VOICE", "one log write held the control loop for 80 milliseconds", TL + "C7.check-console.txt", 21,
     "waits from tick 506 to tick 514 in the kernel trace", r"from tick (\d+) to tick (\d+)", None, "80"),
]
TICK_MS = 10   # f1's C7.md 179 (the CLAIM above checks it): the wait in ms is (end - start) * TICK_MS
CARD_COLS = ["K1", "K2", "K3", "K4", "K5", "K6"]
LEFT_OUT_RULES = ["K7", "K8"]
LEFT_OUT_ROWS = ["L1", "L2", "L3", "D1"]


class Missing(Exception):
    pass


def read(root, rel):
    p = os.path.join(root, rel)
    if not os.path.isfile(p) or os.path.getsize(p) == 0:
        raise Missing("%s is missing or empty" % rel)
    with open(p, encoding="utf-8") as f:
        return f.read()


def lines_of(root, rel):
    return read(root, rel).split("\n")


def convert(c, rec_line):
    m = re.search(c[5], rec_line) if c[5] else None
    if c[5] and not m:
        return None
    if not c[5]:
        return None
    if len(m.groups()) == 3:     # a run id's date: lab-YYYYMMDDT... -> YYYY-MM-DD
        return "%s-%s-%s" % m.groups()
    if len(m.groups()) == 2:     # a wait from tick a to tick b, in ms of simulated time
        return str((int(m.group(2)) - int(m.group(1))) * TICK_MS)
    return c[6](m.group(1))


def matrix_rows(root):
    rows = {}
    for l in lines_of(root, F1 + "matrix.md"):
        if l.startswith("| ") and not l.startswith("| Row") and not l.startswith("|---"):
            cells = [x.strip() for x in l.strip().strip("|").split("|")]
            rows[cells[0]] = dict(zip(["K%d" % i for i in range(1, 9)], cells[4:12]))
    head = next(l for l in lines_of(root, F1 + "matrix.md") if l.startswith("| Row"))
    want = "| Row | Controller | Scenario | Fault | K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 " \
           "Progress | K5 Second process refused | K6 Refused messages | K7 No obstacle contact | K8 Regains control |"
    return rows, head == want


def new_part(readme):
    i = readme.find(END_NEW)
    return readme if i < 0 else readme[:i]


def fenced(text):
    """The bodies of the ``` blocks of `text`, each a list of its lines."""
    out, cur = [], None
    for l in text.split("\n"):
        if l == "```":
            if cur is None:
                cur = []
            else:
                out.append(cur)
                cur = None
        elif cur is not None:
            cur.append(l)
    return out


def unfenced(text):
    """The lines of `text` outside its ``` blocks."""
    out, inside = [], False
    for l in text.split("\n"):
        if l == "```":
            inside = not inside
        elif not inside:
            out.append(l)
    return out


def section(text, title):
    """From the line `title` to the next "## " heading outside a ``` block (a heading inside a block is output)."""
    lines, out, on, inside = text.split("\n"), [], False, False
    for l in lines:
        if l == "```":
            inside = not inside
        if not inside and l.startswith("## "):
            if on:
                break
            on = l == title
        if on:
            out.append(l)
    return "\n".join(out) if out else None


def check(root, tracked=None):
    """`tracked`: the set of tracked paths for INDEX (None: `git ls-files` of root)."""
    out, bad = [], 0

    def say(ok, line):
        nonlocal bad
        out.append(("PASS " if ok else "FAIL ") + line)
        bad += 0 if ok else 1

    readme = read(root, "README.md")
    voice = read(root, "docs/voice-lines.md")
    new = new_part(readme)
    say(END_NEW in readme, "SECTIONS the README's new sections end at %r" % END_NEW)
    ph = re.findall(r"\{[^{}\n]*\}", readme)
    say(not ph, "PLACEHOLDER %d left in the README%s" % (len(ph), (": " + "; ".join(ph)) if ph else ""))

    covered = []   # spans of `new` inside a CLAIM text
    for c in CLAIMS:
        where, text, rec, n = c[0], c[1], c[2], c[3]
        hay = new if where == "README" else voice
        found = [m.start() for m in re.finditer(re.escape(text), hay)]
        rl = lines_of(root, rec)
        line = rl[n - 1] if 0 < n <= len(rl) else ""
        has = c[4] in line
        shown = convert(c, line) if has else None
        ok = bool(found) and has and (c[7] is None or shown == c[7])
        say(ok, "CLAIM %s %r: %s:%d %s%s" % (where, text.replace("\n", " "), rec, n,
                                               "holds the record text" if has else "does NOT hold %r" % c[4],
                                               "" if c[7] is None else "; record value -> %s (shown %s)" % (shown, c[7])))
        if where == "README":
            covered += [(s, s + len(text)) for s in found]

    # the report card
    rows, head_ok = matrix_rows(root)
    say(head_ok, "CARD the matrix's columns are K1-K8 in order (%s)" % (F1 + "matrix.md"))
    card = section(new, "## The report card, in plain words") or ""
    card_rows = [l for l in card.split("\n") if l.startswith("| ") and not l.startswith("| Test") and
                 not l.startswith("|---")]
    seen = []
    table_lines = set()
    for l in card_rows:
        table_lines.add(l)
        cells = [x.strip().replace("**", "") for x in l.strip().strip("|").split("|")]
        row = cells[0]
        seen.append(row)
        m = rows.get(row)
        if m is None:
            say(False, "CARD %s: no such row in the matrix" % row)
            continue
        got = ["does not apply" if x == "-" else x for x in cells[3:9]]
        want = [m[k] for k in CARD_COLS]
        say(got == want, "CARD %s K1-K6 %s (matrix: %s)" % (row, "/".join(got), "/".join(want)))
        say(all(m[k] == "does not apply" for k in LEFT_OUT_RULES), "CARD %s K7, K8 left out: %s" % (
            row, "/".join(m[k] for k in LEFT_OUT_RULES)))
    for row in LEFT_OUT_ROWS:
        m = rows.get(row, {})
        say(bool(m) and all(m[k] == "INCONCLUSIVE" for k in m), "CARD %s left out: every rule %s" % (
            row, "/".join(sorted(set(m.values()))) if m else "missing"))
    say(sorted(seen + LEFT_OUT_ROWS) == sorted(rows) and len(seen) == 11,
        "CARD rows: %d in the card + %d left out = the matrix's %d" % (len(seen), len(LEFT_OUT_ROWS), len(rows)))

    # Commands: copied lines and the examples
    draft = set(lines_of(root, "docs/evidence/T-13a/commands.md"))
    cmds = section(new, "## Commands") or ""
    plain = unfenced(cmds)
    copied = [l for l in plain if l.startswith("|")] + \
        cmds.split("\n")[cmds.split("\n").index("The exit code of `grade` is a gate for CI, never a verdict of its "
                                                "own: a job that runs `grade` on a recorded run and"):][:3] \
        if "The exit code of `grade` is a gate" in cmds else []
    say(len(copied) == 11, "COPY %d lines of the Commands table and its paragraph found (11 expected)" % len(copied))
    for l in copied:
        table_lines.add(l)
        say(l in draft, "COPY %s" % (l[:60] + "..."))
    records = {}
    for name in sorted(os.listdir(os.path.join(root, CMD))):
        rl = lines_of(root, CMD + name)
        cmd = next((l for l in rl if l.startswith("$ ")), None)
        records[cmd] = (name, rl)
    blocks = fenced(cmds)
    say(len(blocks) == 5, "BLOCK %d examples (5 expected)" % len(blocks))
    for bl in blocks:
        rec = records.get(bl[0])
        if rec is None:
            say(False, "BLOCK %r: no record has this command line" % bl[0][:70])
            continue
        name, rl = rec
        pos, ok, n = rl.index(bl[0]), True, 0
        for l in bl[1:]:
            if l == "...":
                continue
            cut = l.endswith(" ...")
            key = l[:-4] if cut else l
            hit = next((i for i in range(pos + 1, len(rl)) if (rl[i].startswith(key) if cut else rl[i] == key)), None)
            if hit is None:
                ok = False
                out.append("FAIL BLOCK %s: line not in the record after line %d: %r" % (name, pos + 1, l[:80]))
                bad += 1
            else:
                pos, n = hit, n + 1
        say(ok, "BLOCK %s: %d line(s), each a record line in order" % (name, n))

    # every number in the new sections' prose is inside a CLAIM text
    pos, inside = 0, False
    for l in new.split("\n"):
        if l == "```":
            inside = not inside
        if inside or l == "```" or l in table_lines or re.match(r"\| F\d ", l) or l.startswith("| Fault") or \
                l.startswith("|---"):
            covered.append((pos, pos + len(l)))
        pos += len(l) + 1
    loose = []
    for m in re.finditer(r"\d{4}-\d\d-\d\d|\d+(?:\.\d+)*", new):
        s, e = m.start(), m.end()
        before = new[s - 1] if s else " "
        after = new[e] if e < len(new) else " "
        if before.isalnum() or before == "_" or after.isalnum() or after == "_" or \
                (before == "-" and s > 1 and new[s - 2].isalnum()):
            continue   # part of a name: C6, K2, T-12c, x86_64, lab-2026..., a hash
        if not any(a <= s and e <= b for a, b in covered):
            line_no = new.count("\n", 0, s) + 1
            loose.append("%s (README line %d)" % (m.group(0), line_no))
    say(not loose, "NUMBER %d number(s) of the new sections outside a checked claim%s" % (
        len(loose), (": " + ", ".join(loose)) if loose else ""))
    fault = [l for l in unfenced(new) if re.match(r"\| F\d ", l)]
    say(len(fault) == 8 and not any(re.search(r"\d+ of \d+", l) for l in fault),
        "NUMBER the fault table: %d rows, no count in any (no F8 count, numbers.md section 5)" % len(fault))

    # the evidence index
    idx_path = os.path.join(root, "docs/evidence-index.md")
    if os.path.exists(idx_path):
        if tracked is None:
            tracked = set(subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True,
                                         env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, timeout=120).stdout.split("\n"))
        flat_readme, flat_voice = " ".join(readme.split()), " ".join(voice.split())
        rows_i = [l for l in read(root, "docs/evidence-index.md").split("\n")
                  if l.startswith("| ") and not l.startswith("| Claim") and not l.startswith("|---")]
        say(len(rows_i) > 0, "INDEX %d row(s)" % len(rows_i))
        for l in rows_i:
            cells = [x.strip().replace("\\|", "|") for x in re.split(r"(?<!\\)\|", l.strip()[1:-1])]
            if len(cells) != 3:
                say(False, "INDEX row has %d cells, not 3: %r" % (len(cells), l[:70]))
                continue
            claim, ref, text = cells
            mref = re.fullmatch(r"`([^`]+):(\d+)(?:-(\d+))?`", ref)
            mtext = re.fullmatch(r"`` (.+) ``|`([^`]+)`", text)   # a text holding ` is in a double-backtick span
            # a README claim in quotes, then at most one note in brackets (R424 item 3: the rule a row shows)
            cl = re.fullmatch(r"\"(.+?)\"(?: \([^()]+\))?", claim) or re.fullmatch(r"(L\d+) .*", claim)
            if not (mref and mtext and cl):
                say(False, "INDEX row not in the form | \"claim\" [(note)] or L<n> ... | `file:line` | `text` |: %r"
                    % l[:70])
                continue
            rel, a = mref.group(1), int(mref.group(2))
            b = int(mref.group(3) or a)
            ok_file = rel in tracked
            rl = lines_of(root, rel) if ok_file else []
            span = " ".join(" ".join(x.split()) for x in rl[a - 1:b])
            has = " ".join((mtext.group(1) or mtext.group(2)).split()) in span
            if claim.startswith("\""):
                in_doc = " ".join(cl.group(1).split()) in flat_readme
            else:
                in_doc = re.search(r"(?m)^" + re.escape(cl.group(1)) + " ", voice) is not None
            say(ok_file and has and in_doc, "INDEX %s -> %s:%s%s%s%s" % (
                claim[:50], rel, mref.group(2) + ("-%d" % b if b != a else ""),
                "" if ok_file else " (NOT a tracked file)", "" if has else " (the line does NOT hold the text)",
                "" if in_doc else " (the claim is NOT in the README or the voice lines)"))
    return out, bad


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    try:
        out, bad = check(a.root)
    except Missing as e:
        print("claims_check: %s" % e)
        print("A1=INCONCLUSIVE (an input is missing)")
        return 2
    for l in out:
        print(l)
    print("CHECKS %d, FAILED %d" % (len(out), bad))
    print("A1=%s" % ("PASS" if bad == 0 else "FAIL"))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
