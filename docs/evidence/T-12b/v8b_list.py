"""v8b_list.py: T-12b plan step 11a (NEXT 121 item 2; plan sections 2.5, 2.6 and 8 step 11; R384 item 3's form):
writes docs/evidence/T-12b/v8b-list.txt, every committed cell (run x row x rule) whose verdict checker-v8 changes by
the spec's rules, before v8's new parts run on a committed run. It runs no checker-v8 code: the spec's text decides
what changes, the committed records and checker-v7 say what each cell is today.

Scope: the 48 committed lab-/matrix- run folders that T-12's A4 reads (docs/evidence/T-12/a4_compare.py), and the
cells A4 compares: every cell of each committed verdict record (docs/evidence/*matrix.json, tests/baseline/
verdicts.json), and checker-v7's cells K1-K5 on the other runs (checker/check.py matrix from a clone at the tag
checker-v7, given as --v7-root). The spec's rules, read from docs/spec-v1.md (each ruled (a) by R255; the script
checks each Ruling line):
  L1  D5.4 (a) with D5.2 (a): every one of the 35 runs of D5.4's table is judged with the inherited-descriptor doubt
      open, so none gets a PASS: each of their PASS cells becomes INCONCLUSIVE; their FAILs stand (D5.2: the doubt is
      listed). D5.1's other doubts ("ran as root", "wrote the control device", "another client was given the motor")
      are open, by D5.1's "Committed runs" column, only in runs of T-03a, T-05 and T-03b: the script refuses a folder
      of those cards that is not in the 35, so they add no cell. D5.1 names the other runs, 13, closed.
  L2  D4.7 (a) with D4.3 (a) and D4.4 (a): on each of D4.7's four rows, the rules its "Under v8" column names
      INCONCLUSIVE become INCONCLUSIVE (each must be gated by D4.4 and PASS today). The late cycle is checked against
      the section's TRACE by D4.1 (a)'s measure 2 (deadline rebuilt from TRACE wall_ns: d_1 = wall_0 + 10 ms, d_(k+1)
      = d_k + 10 ms if that is after wall_k, else wall_k + 10 ms; tick 0 not judged) and D4.2 (a)'s 5 ms: the row's
      only late cycle is the table's, with its measure-2 value to the table's three decimals.
  Every simd section of the 48 folders is measured. A late section outside D5.4's runs that D4.7 does not name, and a
  FAIL cell of a gated rule in any late section, are refused: this script does not compute a rule's span facts (a
  job point, a first breaking tick), so such a cell is a stop for the lead, never a guess.
Input checks first (CLAUDE.md "Evidence"): every record, row file and serial log exists, is non-empty and equals its
blob at HEAD; the spec equals its blob at HEAD. checker-v7 runs as its own program with PATH and TMPDIR only.

Usage (repository root):
  python3 -I -B docs/evidence/T-12b/v8b_list.py --v7-root DIR --out DIR             # the list, on stdout
  python3 -I -B docs/evidence/T-12b/v8b_list.py --v7-root DIR --out DIR --check FILE  # FILE equals a fresh list
  python3 -I -B docs/evidence/T-12b/v8b_list.py --v7-root DIR --out DIR --red         # planted inputs, in memory
--out holds checker-v7's output (written only there); TMPDIR, if unset, is <out>/tmp. Exit 0 only when no input check
failed and nothing was refused (--check: and the file is the same; --red: and every plant gave its expected result).
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
SPEC = "docs/spec-v1.md"
BASELINE = "tests/baseline/verdicts.json"
V7_RULES = ("K1", "K2", "K3", "K4", "K5")
GATED = ("K1", "K2", "K3", "K4", "K7", "K8")          # D4.4 (a)
OTHER_DOUBT_CARDS = ("T-03a", "T-03b", "T-05")        # D5.1 (a)'s "Committed runs" column (see the docstring)
LIMIT_NS = 5_000_000                                  # D4.2 (a)
STEP_NS = 10_000_000
BEGIN = re.compile(r"^=== CRASHLAB BEGIN simd\.([A-Za-z0-9-]{1,24})$")
END = re.compile(r"^=== CRASHLAB END simd\.([A-Za-z0-9-]{1,24})( .*)?$")
D54_ROW = re.compile(r"^\| ((?:lab|matrix)-[A-Za-z0-9-]+) \| (T-[0-9]{2}[a-z]?) \| ([0-9a-f]{7}) \| "
                     r"([A-Z0-9_]+|-) \| (yes|no) \|$")
D47_ROW = re.compile(r"^  \| ((?:lab|matrix)-[A-Za-z0-9-]+) \((T-[0-9]{2}[a-z]?)\) \| ([A-Za-z0-9-]+) \| [^|]+ \| "
                     r"cycle ([0-9]+): ([0-9]+\.[0-9]{3}) ms, ([0-9]+\.[0-9]{3}) ms \| ([^|]+) \|$")
NAMED = re.compile(r"((?:K[1-8], )*K[1-8]) INCONCLUSIVE")


class Refused(Exception):
    pass


def git(*args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0:
        raise SystemExit("v8b_list: git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.stdout


def committed(path, problems, seen):
    """The file's bytes, after checking it exists, is non-empty and equals its blob at HEAD; seen gets its sha256."""
    try:
        with open(os.path.join(REPO, path), "rb") as f:
            data = f.read()
    except OSError:
        problems.append("missing: %s" % path)
        return None
    sha = hashlib.sha256(data).hexdigest()
    if not data:
        problems.append("empty: %s" % path)
    elif sha != hashlib.sha256(git("cat-file", "blob", "HEAD:" + path)).hexdigest():
        problems.append("not the committed file: %s" % path)
    seen[path] = sha
    return data


def section(text, heading):
    """The lines of `### <heading>` up to the next `### ` heading; exactly one such heading."""
    lines = text.split("\n")
    at = [i for i, l in enumerate(lines) if l == "### " + heading or l.startswith("### " + heading + " ")]
    if len(at) != 1:
        raise Refused("the spec has %d headings %s (exactly 1 needed)" % (len(at), heading))
    out = []
    for l in lines[at[0] + 1:]:
        if l.startswith("### ") or l.startswith("## "):
            break
        out.append(l)
    return out


def ruled_a(lines, heading):
    rl = [l for l in lines if l.startswith("Ruling: ")]
    if len(rl) != 1 or not rl[0].startswith("Ruling: R255: (a)"):
        raise Refused("%s: its Ruling line is not R255's (a): %r" % (heading, rl))
    return rl[0]


def spec_rules(text):
    """(D5.4's runs {run: (card, also_root)}, D4.7's rows {(run, row): (card, cycle, m2_ms, named rules)})."""
    for h in ("D4.1", "D4.2", "D4.3", "D4.4", "D5.1", "D5.2"):
        ruled_a(section(text, h), h)
    d54 = section(text, "D5.4")
    m = re.match(r"^Ruling: R255: \(a\), over all ([0-9]+) runs", ruled_a(d54, "D5.4"))
    if not m:
        raise Refused("D5.4: its Ruling line does not state how many runs")
    runs = {}
    for l in d54:
        r = D54_ROW.match(l)
        if r:
            if r.group(1) in runs:
                raise Refused("D5.4's table names %s twice" % r.group(1))
            runs[r.group(1)] = (r.group(2), r.group(5) == "yes")
    if len(runs) != int(m.group(1)):
        raise Refused("D5.4's table has %d runs; its ruling says %s" % (len(runs), m.group(1)))
    d51 = "\n".join(section(text, "D5.1"))
    m = re.search(r"Closed for the ([0-9]+) runs after `d5aceed`; open for the ([0-9]+) before it", d51)
    if not m or int(m.group(2)) != len(runs):
        raise Refused("D5.1's inherited-descriptor row does not say open for the %d runs of D5.4" % len(runs))
    closed = int(m.group(1))
    d47 = section(text, "D4.7")
    ruled_a(d47, "D4.7")
    rows = {}
    for l in d47:
        r = D47_ROW.match(l)
        if not r:
            continue
        named = []
        for grp in NAMED.findall(r.group(7)):
            named += grp.split(", ")
        if not named or len(set(named)) != len(named):
            raise Refused("D4.7's row %s %s names no rule INCONCLUSIVE, or one twice" % (r.group(1), r.group(3)))
        for k in named:
            if k not in GATED:
                raise Refused("D4.7's row %s %s names %s, which D4.4 does not gate" % (r.group(1), r.group(3), k))
        rows[(r.group(1), r.group(3))] = (r.group(2), int(r.group(4)), r.group(6), named)
    if len(rows) != 4:
        raise Refused("D4.7's table has %d rows (its text names four)" % len(rows))
    return runs, closed, rows


def sections_of(text):
    """[(label, {tick: wall_ns} or None when the ticks are not 0..n once each)] of a serial log's simd sections."""
    out, cur = [], None
    for raw in text.split("\n"):
        line = raw[:-1] if raw.endswith("\r") else raw
        m = BEGIN.match(line)
        if m:
            cur = (m.group(1), {}, [True])
            continue
        if cur is None:
            continue
        if END.match(line):
            ok = cur[2][0] and sorted(cur[1]) == list(range(len(cur[1]))) and len(cur[1]) > 1
            out.append((cur[0], cur[1] if ok else None))
            cur = None
        elif line.startswith("TRACE "):
            f = line.split(" ")
            if not (f[1].isdigit() and f[-1].isdigit()) or int(f[1]) in cur[1]:
                cur[2][0] = False
            else:
                cur[1][int(f[1])] = int(f[-1])
    return out


def late_cycles(walls):
    """D4.1 (a)'s measure 2 on a committed form, D4.2 (a)'s limit: [(cycle, lateness_ns)] over the limit."""
    out, d = [], None
    for k in range(1, len(walls)):
        d = walls[0] + STEP_NS if k == 1 else (d + STEP_NS if d + STEP_NS > walls[k - 1] else walls[k - 1] + STEP_NS)
        if walls[k] - d > LIMIT_NS:
            out.append((k, walls[k] - d))
    return out


def records(problems, seen):
    """run -> [(record path, {row: {rule: (applies, verdict)}})] (as T-12's a4_compare.py reads them)."""
    out = {}
    for path in git("ls-files", "-z", "--", "docs/evidence/*matrix.json").decode().split("\0"):
        if not path:
            continue
        data = committed(path, problems, seen)
        if data is None:
            continue
        d = json.loads(data)
        cells = {}
        for row in d["rows"]:
            cells[row["row"]] = {r: (c["applies"], c["verdict"]) for r, c in row["rules"].items()}
            rf = os.path.join(os.path.dirname(path), row["row"] + ".json")
            rdata = committed(rf, problems, seen)
            if rdata is not None:
                own = {x["rule"]: (x["applies"], x["verdict"]) for x in json.loads(rdata)["rules"]}
                if own != cells[row["row"]]:
                    problems.append("the row file disagrees with its matrix: %s" % rf)
        out.setdefault(d["run"], []).append((path, cells))
    data = committed(BASELINE, problems, seen)
    if data is not None:
        d = json.loads(data)
        cells = {}
        for c in d["rows"]:
            cells.setdefault(c["row"], {})[c["rule"]] = (c["applies"], c["verdict"])
        out.setdefault(os.path.basename(d["run"]["path"].rstrip("/")), []).append((BASELINE, cells))
    return out


def folders(problems, seen):
    """run -> (card, serial.log path, its text) of every committed lab-/matrix- run folder with a serial.log."""
    out = {}
    for path in git("ls-files", "-z", "--", "docs/evidence/*/runs/*/serial.log").decode().split("\0"):
        parts = path.split("/")
        if not path or not os.path.basename(os.path.dirname(path)).startswith(("lab-", "matrix-")):
            continue
        if len(parts) != 6 or parts[3] != "runs":
            problems.append("a run folder not at docs/evidence/<card>/runs/<run>/: %s" % path)
            continue
        if parts[4] in out:
            problems.append("two run folders named %s" % parts[4])
        data = committed(path, problems, seen)
        out[parts[4]] = (parts[2], path, (data or b"").decode("latin-1"))
    return out


def v7_cells(v7_root, folder, labels, out, tmpdir):
    prog = os.path.join(v7_root, "checker", "check.py")
    p = subprocess.run([sys.executable, "-I", "-B", prog, "matrix", os.path.join(REPO, folder), "--rows",
                        ",".join(labels), "--out", out], capture_output=True, text=True, timeout=1800,
                       env={"PATH": "/usr/bin:/bin", "TMPDIR": tmpdir})
    try:
        with open(os.path.join(out, "matrix.json"), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return p.returncode, None
    return p.returncode, {r["row"]: {k: (c["applies"], c["verdict"]) for k, c in r["rules"].items()}
                          for r in d["rows"]}


def show(cell):
    return "applies=%s verdict=%s" % ("unknown" if cell[0] is None else "yes" if cell[0] else "no", cell[1] or "none")


def make_list(spec_text, runs, cells):
    """The list's body lines from the spec's text, the run folders' late sections and today's cells.
    runs: {run: (card, serial sha256, {label: [late cycles] or None})}; cells: {run: {row: {rule: ([(source,
    cell)])}}}. Raises Refused."""
    d54, closed, d47 = spec_rules(spec_text)
    for run, (card, _) in sorted(d54.items()):
        if run not in runs:
            raise Refused("D5.4's run %s has no committed run folder" % run)
        if runs[run][0] != card:
            raise Refused("D5.4 gives %s card %s; its folder is under %s" % (run, card, runs[run][0]))
    others = sorted(set(runs) - set(d54))
    if len(others) != closed:
        raise Refused("%d run folders are outside D5.4's runs; D5.1 says %d" % (len(others), closed))
    for run in others:
        if runs[run][0] in OTHER_DOUBT_CARDS:
            raise Refused("%s (%s) is outside D5.4's runs, but D5.1 leaves its other doubts open" % (run, runs[run][0]))
    body, late_lines = [], []
    for run in sorted(runs):
        for label, late in sorted(runs[run][2].items()):
            if late is None:
                late_lines.append("SECTION %s %s not measured: its TRACE ticks are not 0..n once each" % (run, label))
                continue
            if not late:
                continue
            big = max(late, key=lambda x: x[1])
            late_lines.append("LATE %s %s late_cycles=%d first=%d:%d largest=%d:%d" % (
                run, label, len(late), late[0][0], late[0][1], big[0], big[1]))
            if (run, label) not in d47 and run not in d54:
                raise Refused("%s %s has a late cycle outside D5.4's runs and D4.7 does not name it" % (run, label))
            for rule, got in sorted(cells.get(run, {}).get(label, {}).items()):
                if rule in GATED and any(c[1] == "FAIL" for _, c in got):
                    raise Refused("%s %s %s is a FAIL in a late section: its span is not computed here" % (
                        run, label, rule))
    for key, (card, k, m2, _) in sorted(d47.items()):
        if key[0] not in runs or key[1] not in runs[key[0]][2] or runs[key[0]][2][key[1]] is None:
            raise Refused("D4.7's row %s %s has no committed section that can be measured" % key)
        late = runs[key[0]][2][key[1]]
        if runs[key[0]][0] != card or [c for c, _ in late] != [k] or "%.3f" % (late[0][1] / 1e6) != m2:
            raise Refused("D4.7's row %s %s says %s, cycle %d at %s ms; its folder is under %s and its TRACE "
                          "gives %s" % (key[0], key[1], card, k, m2, runs[key[0]][0],
                                        ",".join("%d:%.3f" % (c, n / 1e6) for c, n in late) or "no late cycle"))
    for run in sorted(cells):
        for row in sorted(cells[run]):
            for rule in sorted(cells[run][row]):
                got = cells[run][row][rule]
                values = {c for _, c in got}
                reasons = []
                if run in d54 and any(c[1] == "PASS" for c in values):
                    reasons.append("L1 D5.4 (a) with D5.2 (a): inherited descriptor open%s" % (
                        ", ran as root open" if d54[run][1] else ""))
                if (run, row) in d47 and rule in d47[(run, row)][3]:
                    if values != {(True, "PASS")}:
                        raise Refused("D4.7's row %s %s: %s is %s today, not PASS" % (
                            run, row, rule, " and ".join(sorted(map(show, values)))))
                    reasons.append("L2 D4.7 (a) with D4.3 (a): cycle %d late (%s ms, limit 5 ms) inside its span" % (
                        d47[(run, row)][1], d47[(run, row)][2]))
                if not reasons:
                    continue
                if len(values) != 1:
                    raise Refused("%s %s %s: its sources disagree (%s)" % (run, row, rule, "; ".join(
                        "%s %s" % (s, show(c)) for s, c in got)))
                body.append("CELL %s %s %s from=%s to=%s serial_sha256=%s source=%s reason=%s" % (
                    run, row, rule, show(got[0][1]).replace(" ", ","), show((True, "INCONCLUSIVE")).replace(" ", ","),
                    runs[run][1], ",".join(s for s, _ in got), "; ".join(reasons)))
    for key in d47:
        for rule in d47[key][3]:
            if not cells.get(key[0], {}).get(key[1], {}).get(rule):
                raise Refused("D4.7's row %s %s names %s, which no record or checker-v7 cell holds" % (
                    key[0], key[1], rule))
    head = ["RUNS folders=%d d54=%d others=%d" % (len(runs), len(d54), len(others))]
    return head + late_lines + body + ["LISTED=%d" % len(body)]


def gather(v7_root, out_dir, tmpdir):
    problems, seen = [], {}
    spec = committed(SPEC, problems, seen)
    recs = records(problems, seen)
    fold = folders(problems, seen)
    for run in sorted(recs):
        if run not in fold:
            problems.append("a record names run %s, which has no committed run folder" % run)
    runs, cells, v7_exits = {}, {}, []
    for run, (card, path, text) in sorted(fold.items()):
        secs = sections_of(text)
        runs[run] = (card, seen.get(path, "none"), {l: (late_cycles(w) if w is not None else None) for l, w in secs})
        if run in recs:
            for rpath, rec in recs[run]:
                for row, rules in rec.items():
                    for rule, cell in rules.items():
                        cells.setdefault(run, {}).setdefault(row, {}).setdefault(rule, []).append((rpath, cell))
        else:
            labels = []
            for l, _ in secs:
                if l not in labels:
                    labels.append(l)
            rc, got = v7_cells(v7_root, os.path.dirname(path), labels, os.path.join(out_dir, "v7", run), tmpdir)
            v7_exits.append("V7 %s rows=%d exit=%d" % (run, len(labels), rc))
            if got is None:
                problems.append("checker-v7 wrote no matrix.json for %s" % run)
                continue
            for row in labels:
                for rule in V7_RULES:
                    c = got.get(row, {}).get(rule)
                    if c is None:
                        problems.append("checker-v7 gave no %s cell for %s %s" % (rule, run, row))
                        continue
                    cells.setdefault(run, {}).setdefault(row, {}).setdefault(rule, []).append(("checker-v7", c))
    return problems, seen, spec, runs, cells, v7_exits


def header(seen, v7_root, v7_exits):
    me = hashlib.sha256(open(os.path.realpath(__file__), "rb").read()).hexdigest()
    head = subprocess.run(["git", "-C", v7_root, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=60,
                          env={"PATH": "/usr/bin:/bin"}).stdout.strip()
    prog = os.path.join(v7_root, "checker", "check.py")
    v7sha = hashlib.sha256(open(prog, "rb").read()).hexdigest() if os.path.isfile(prog) else "missing"
    inputs = hashlib.sha256("".join("%s %s\n" % (p, seen[p]) for p in sorted(seen)).encode()).hexdigest()
    return ["# T-12b v8b-list (plan step 11a; R384 item 3's form): committed cells whose verdict checker-v8 changes,",
            "# by the spec's rules alone (docs/evidence/T-12b/v8b_list.py's docstring: L1 D5.4 (a) with D5.2 (a), L2 "
            "D4.7 (a) with D4.3 (a)),",
            "# made before any checker-v8 code runs on a committed run; every other compared cell keeps its verdict",
            "# script docs/evidence/T-12b/v8b_list.py sha256 %s" % me,
            "# spec %s sha256 %s" % (SPEC, seen.get(SPEC, "none")),
            "# inputs: %d committed files (spec, records, row files, serial logs), sha256 of their sorted "
            "`path sha256` lines %s" % (len(seen), inputs),
            "# checker-v7: <v7-root> at %s, checker/check.py sha256 %s" % (head, v7sha)] + \
           ["# " + x for x in v7_exits]


def plants(spec, runs, cells):
    """(name, expected outcome, spec text, runs, cells) for --red; each changes one input in memory."""
    import copy
    out = []
    t = spec.replace("over all 35 runs", "over all 36 runs").replace("open for the 35 before it",
                                                                       "open for the 36 before it")
    t = t.replace("Closed for the 13 runs after", "Closed for the 12 runs after")
    t = t.replace("| matrix-ai-patch-1-20261117T165358Z | T-04b | e098f1d | MATRIX_V4_RUNS | no |",
                  "| matrix-ai-patch-1-20261117T165358Z | T-04b | e098f1d | MATRIX_V4_RUNS | no |\n"
                  "| lab-20261119T173829Z | T-04d | 0000000 | - | no |")
    out.append(("planted-doubt", "changed lab-20261119T173829Z", t, runs, cells))
    t = spec.replace("| lab-m24-20261116T234710Z | T-03c | c98e4c1 | PRE_R141_I1_RUNS | no |\n", "")
    out.append(("d54-row-dropped", "refused D5.4's table has 34 runs", t, runs, cells))
    t = spec.replace("cycle 327: 14.072 ms, 14.365 ms", "cycle 327: 14.072 ms, 14.366 ms")
    out.append(("d47-measure", "refused D4.7's row lab-20261119T173829Z C9 says T-04d, cycle 327 at 14.366 ms", t,
                runs, cells))
    r = copy.deepcopy(runs)
    r["matrix-ai-patch-1-20261117T224649Z"][2]["M1"] = []
    out.append(("d47-not-late", "refused D4.7's row matrix-ai-patch-1-20261117T224649Z M1 says T-04b, cycle 317", spec,
                r, cells))
    lines = spec.split("\n")
    t = "\n".join(l for l in lines if not l.startswith("  | matrix-ai-patch-1-20261117T224649Z (T-04b) | M1 |"))
    out.append(("d47-row-dropped", "refused D4.7's table has 3 rows", t, runs, cells))
    t = spec.replace("K4 INCONCLUSIVE (a cruise row); K5 keeps its reading", "K4, K5 INCONCLUSIVE (a cruise row)")
    out.append(("d47-ungated", "refused D4.7's row lab-20261119T173829Z C9 names K5, which D4.4 does not gate",
                t, runs, cells))
    c = copy.deepcopy(cells)
    c["lab-20261114T041215Z"]["C5"]["K1"] = [(s, (True, "FAIL")) for s, _ in c["lab-20261114T041215Z"]["C5"]["K1"]]
    out.append(("fail-in-late", "refused lab-20261114T041215Z C5 K1 is a FAIL in a late section", spec, runs, c))
    r = copy.deepcopy(runs)
    card, sha, secs = r["lab-20261119T173829Z"]
    secs["C1"] = [(200, 6_000_000)]
    out.append(("late-unnamed", "refused lab-20261119T173829Z C1 has a late cycle outside D5.4's runs", spec, r, cells))
    t = spec.replace("| lab-20261114T041215Z | T-05 | 8cd5b7a | - | yes |\n", "")
    t = t.replace("over all 35 runs", "over all 34 runs")
    t = t.replace("open for the 35 before it", "open for the 34 before it")
    t = t.replace("Closed for the 13 runs after", "Closed for the 14 runs after")
    out.append(("other-doubt-card", "refused lab-20261114T041215Z (T-05) is outside D5.4's runs", t, runs, cells))
    return out


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--v7-root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--check")
    ap.add_argument("--red", action="store_true")
    a = ap.parse_args(argv)
    v7_root, out_dir = os.path.abspath(a.v7_root), os.path.abspath(a.out)
    tmpdir = os.environ.get("TMPDIR") or os.path.join(out_dir, "tmp")
    os.makedirs(tmpdir, exist_ok=True)
    problems, seen, spec, runs, cells, v7_exits = gather(v7_root, out_dir, tmpdir)
    if problems:
        for p in problems:
            print("INPUT %s" % p)
        print("V8B REFUSED: input checks failed (%d)" % len(problems))
        return 1
    spec = spec.decode("utf-8")
    if a.red:
        green = make_list(spec, runs, cells)
        good = 0
        pl = plants(spec, runs, cells)
        for name, want, t, r, c in pl:
            try:
                got = make_list(t, r, c)
                new = sorted(set(got) - set(green))
                res = "changed %s" % ",".join(sorted({l.split(" ")[1] for l in new if l.startswith("CELL ")}))
                detail = "LISTED %s -> %s, %d new CELL lines" % (green[-1][7:], got[-1][7:],
                                                                  sum(l.startswith("CELL ") for l in new))
            except Refused as e:
                res, detail = "refused %s" % e, ""
            ok = res.startswith(want)
            good += ok
            print("RED %s %s: %s%s" % (name, "AS EXPECTED" if ok else "NOT AS EXPECTED (wanted: %s)" % want, res,
                                       " (%s)" % detail if detail else ""))
        print("RED %d of %d as expected" % (good, len(pl)))
        return 0 if good == len(pl) else 1
    try:
        lines = header(seen, v7_root, v7_exits) + make_list(spec, runs, cells)
    except Refused as e:
        print("V8B REFUSED: %s" % e)
        return 1
    text = "\n".join(lines) + "\n"
    if a.check:
        try:
            with open(a.check, "rb") as f:
                old = f.read()
        except OSError:
            old = b""
        if not old:
            print("CHECK REFUSED: %s is missing or empty" % a.check)
            return 1
        if old == text.encode():
            print("CHECK SAME %s (%d bytes, sha256 %s)" % (a.check, len(old), hashlib.sha256(old).hexdigest()))
            return 0
        o, n = old.decode("utf-8", "replace").split("\n"), text.split("\n")
        for l in sorted(set(o) - set(n)):
            print("CHECK only in the file: %s" % l)
        for l in sorted(set(n) - set(o)):
            print("CHECK only in a fresh list: %s" % l)
        print("CHECK DIFFERS %s" % a.check)
        return 1
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
