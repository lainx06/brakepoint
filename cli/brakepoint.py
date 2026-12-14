#!/usr/bin/env python3
"""brakepoint (T-13a; R180, R377 items 1 and 3; R418): one command over the lab's frozen checker, so a team can gate
a change on the checker's verdicts and compare two controller versions; explain, export and doctor (R418) show a
cell's reasons, archive a run with the checker's outputs, and check this machine for verify.sh. It never makes or
changes a verdict: every verdict it shows is the checker's own cell, copied from the checker's matrix.json.

  brakepoint grade RUN_DIR [--rows R1,R2,...] [--out DIR]
      Runs the checker's `matrix` command on the run folder and writes into DIR (default
      build/brakepoint/grade-<run>-<UTC time>, under the repository; DIR must be new or empty and outside the run
      folder): junit.xml (one test case per row and rule: FAIL a failure, INCONCLUSIVE an error, "does not apply"
      skipped), summary.md (every cell, then one sentence naming why the exit code is what it is) and checker/, the
      checker's own files unchanged. The summary is printed too.
      Exit, a gate for CI and never a verdict of its own: 0 every applying cell is PASS; 1 a cell is FAIL; 2 no cell
      is FAIL and a cell is INCONCLUSIVE, or no cell applies (nothing was judged); 3 the checker refused the run as
      tampered with (a record's sha256 does not match its claim) or failed on a row, or could not run, or brakepoint's
      own arguments are bad.
  brakepoint diff RUN_A RUN_B [--rows R1,R2,...]
      Runs the checker on both runs and prints, per row, each rule's cell of A beside B's, and the row's device-use
      facts from each run's serial log beside each other: facts from the records, never verdicts. Exit 0 when the
      checker judged both runs, 3 when it could not (or bad arguments).
  brakepoint verify [ARGS...]
      Runs ./verify.sh with the same arguments and exits with its exit code.
  brakepoint explain RUN_DIR ROW RULE
      Prints the checker's own cell and sentence for that rule of that row, the rule's section of the checker's row
      report as written, and the serial log's lines at the ticks its evidence chain names. Exit 0 printed; 3 an
      unknown row or rule, or the checker could not give the row's report (or its exit was not 0).
  brakepoint export RUN_DIR --out FILE [--rows R1,R2,...]
      Writes a reproducible archive (.tar, .tar.gz or .tgz; names sorted, times 0, owner 0) of the run folder, the
      checker's outputs on it, EXPORT.txt and MANIFEST.sha256 (the sha256 of every other file in it). Exit 0 written;
      3 not (FILE exists or is inside the run, the run holds a link, the checker wrote no matrix).
  brakepoint doctor
      Read-only checks of what ./verify.sh and the lab need on this machine, one PASS or FAIL line each. Exit 0 when
      every check verify.sh needs passes, 1 when one fails; the lab's own checks (the pinned QEMU and git, the SDP's
      variables, qcc) are reported and do not change the exit code. Environment values are never printed.

Without --rows, the rows are every simd.<row> section of the run's serial log, in the log's order. A committed copy
of a run (a folder with serial-log.txt and no serial.log) is copied whole into a temporary folder under its own name,
serial-log.txt as serial.log, every file byte for byte, and the checker judges that copy; the output says so.
The checker runs with an environment of PATH, HOME, LANG and TMPDIR only, stdin /dev/null, through a two-line
interpreter wrapper that adds -B (as verify.sh does), so neither it nor the run gate it starts writes bytecode into
the checkout. It writes only into DIR and a temporary folder it removes. Python 3 standard library only; no network.
"""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
CHECKER = "checker/check.py"    # the frozen checker's path in this tree (T-13a plan, "The checker it runs")
VERIFY = "verify.sh"
CHECKER_TIMEOUT = 1800          # seconds for one checker run
LABEL_RE = re.compile(r"[A-Za-z0-9-]{1,24}")   # the checker's row-label form (its --rows parser)
CELLS = ("PASS", "FAIL", "INCONCLUSIVE")
DOES_NOT_APPLY = "does not apply"
GATE_LINE = ("The exit code is a gate for CI, never a verdict of its own: 0 every applying cell is PASS; 1 a cell is "
             "FAIL; 2 no cell is FAIL and a cell is INCONCLUSIVE, or no cell applies; 3 the checker refused the run as "
             "tampered with or broken, or could not run.")
FACTS_LINE = ("The device-use facts are facts from each run's serial log (docs/trace-format.md), never verdicts; a "
              "fact no record holds is \"not recorded\".")


class CannotRun(Exception):
    """brakepoint or the checker cannot give a result: exit 3."""


class Usage(Exception):
    """Bad arguments: exit 3 (never 2, which would read as INCONCLUSIVE)."""


def clean(text):
    """Text taken from a record or a tool, with control characters shown as \\xNN, so no printed line holds them."""
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", lambda m: "\\x%02x" % ord(m.group(0)), str(text))


def rel(path):
    """A path as it is shown: relative to the repository when below it."""
    p = os.path.realpath(path)
    return os.path.relpath(p, REPO) if p == REPO or p.startswith(REPO + os.sep) else p


def serial_of(run_dir):
    """The run's serial log: serial.log, else a committed copy's serial-log.txt; None if neither is a file."""
    for name in ("serial.log", "serial-log.txt"):
        p = os.path.join(run_dir, name)
        if os.path.isfile(p):
            return p
    return None


def sections(path):
    """{section name: [lines]} of a serial log, each line without its CR LF (serial logs keep CRLF)."""
    out, name = {}, None
    with open(path, "rb") as f:
        for raw in f.read().split(b"\n"):
            line = raw.rstrip(b"\r").decode("utf-8", "replace")
            words = line.split(" ")
            if words[:3] == ["===", "CRASHLAB", "BEGIN"] and len(words) >= 4:
                name = words[3]
                out.setdefault(name, [])
            elif words[:3] == ["===", "CRASHLAB", "END"]:
                name = None
            elif name is not None:
                out[name].append(line)
    return out


def simd_rows(run_dir):
    """The labels of the run's simd.<row> sections, in the log's order; CannotRun without a serial log or rows."""
    path = serial_of(run_dir)
    if path is None:
        raise CannotRun("the run folder %s holds no serial.log (or a copy's serial-log.txt), so its rows cannot be "
                        "listed; give --rows" % rel(run_dir))
    rows = [n[len("simd."):] for n in sections(path) if n.startswith("simd.")]
    rows = [r for r in rows if LABEL_RE.fullmatch(r)]
    if not rows:
        raise CannotRun("the serial log of %s holds no simd section with a row label the checker takes" % rel(run_dir))
    return rows


def parse_rows(text):
    rows = text.split(",")
    if not all(LABEL_RE.fullmatch(r) for r in rows) or len(set(rows)) != len(rows):
        raise Usage("--rows needs distinct row labels (A-Z, a-z, 0-9 and -, at most 24) separated by commas, like "
                    "C1,C2")
    return rows


def prepare(run_dir, tmp):
    """The folder the checker judges and a note: run_dir itself, or for a committed copy (serial-log.txt and no
    serial.log) a copy of it in tmp under its own name, serial-log.txt as serial.log."""
    if not os.path.isdir(run_dir):
        raise Usage("no such run folder: %s" % run_dir)
    if os.path.isfile(os.path.join(run_dir, "serial.log")) or \
            not os.path.isfile(os.path.join(run_dir, "serial-log.txt")):
        return run_dir, None
    name = os.path.basename(os.path.normpath(os.path.abspath(run_dir)))
    dest = os.path.join(tmp, "runs", name)
    shutil.copytree(run_dir, dest, symlinks=True)
    os.rename(os.path.join(dest, "serial-log.txt"), os.path.join(dest, "serial.log"))
    return dest, ("%s is a committed copy (serial-log.txt, no serial.log): the checker judged a copy of it in a "
                  "temporary folder, under the same folder name, with serial-log.txt as serial.log and every other "
                  "file byte for byte" % rel(run_dir))


def wrapper(tmp):
    """A python3 that adds -B, in tmp/bin (verify.sh's wrapper): exec -a keeps its own path as sys.executable, so the
    checker's children (the run gate) get -B as well."""
    d = os.path.join(tmp, "bin")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, "python3")
    with open(path, "w", encoding="utf-8") as f:
        f.write('#!/bin/bash\nexec -a "$0" %s -B "$@"\n' % shlex.quote(sys.executable))
    os.chmod(path, 0o755)
    return path


def run_checker(run_dir, rows, out_dir, tmp, checker=None, timeout=CHECKER_TIMEOUT):
    """The checker's matrix command on run_dir; {"exit", "output", "matrix", "matrix_md", "checker", "argv"}. The
    exit is None when it could not be started or ran past the time limit (with "why")."""
    checker = checker or os.path.join(REPO, CHECKER)
    argv = [wrapper(tmp), "-I", "-B", checker, "matrix", os.path.abspath(run_dir), "--rows", ",".join(rows),
            "--out", out_dir]
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8",
           "TMPDIR": tmp}
    res = {"exit": None, "output": "", "matrix": None, "matrix_md": None, "checker": checker, "why": None,
           "argv": argv}
    if not os.path.isfile(checker):
        res["why"] = "the checker %s is not there" % rel(checker)
        return res
    try:
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           env=env, cwd=REPO, timeout=timeout)
    except subprocess.TimeoutExpired:
        res["why"] = "the checker ran past its time limit of %d s" % timeout
        return res
    except OSError as e:
        res["why"] = "the checker could not be started (%s)" % type(e).__name__
        return res
    res["exit"], res["output"] = p.returncode, p.stdout.decode("utf-8", "replace")
    try:
        with open(os.path.join(out_dir, "matrix.json"), encoding="utf-8") as f:
            res["matrix"] = json.load(f)
        with open(os.path.join(out_dir, "matrix.md"), encoding="utf-8") as f:
            res["matrix_md"] = f.read()
    except (OSError, ValueError):
        pass
    return res


def rule_titles(matrix_md, rules):
    """{rule: "K1 No contact"} from the header row of the checker's matrix.md; the bare rule name where absent."""
    titles = {r: r for r in rules}
    for line in (matrix_md or "").split("\n"):
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if cols[:4] == ["Row", "Controller", "Scenario", "Fault"]:
            for c in cols[4:]:
                if c.split(" ")[0] in titles:
                    titles[c.split(" ")[0]] = c
            break
    return titles


def cells_of(matrix, rows):
    """[(row entry, [(rule, cell)])] from the checker's matrix.json, the rows in the order asked; CannotRun when its
    rows are not the rows asked for, its rule sets differ, or a verdict is not PASS, FAIL, INCONCLUSIVE or null."""
    if not isinstance(matrix, dict) or not isinstance(matrix.get("rows"), list):
        raise CannotRun("the checker's matrix.json has no list of rows")
    got = [r.get("row") if isinstance(r, dict) else None for r in matrix["rows"]]
    if got != rows:
        raise CannotRun("the checker's matrix.json holds the rows %s, not the rows asked for (%s)" % (
            clean(",".join(str(g) for g in got)), ",".join(rows)))
    out, names = [], None
    for r in matrix["rows"]:
        rules = r.get("rules")
        if not isinstance(rules, dict) or not rules:
            raise CannotRun("the checker's matrix.json row %s has no rules" % clean(r["row"]))
        if names is None:
            names = sorted(rules)
        elif sorted(rules) != names:
            raise CannotRun("the checker's matrix.json rows do not all hold the same rules")
        row_cells = []
        for name in names:
            v = rules[name].get("verdict") if isinstance(rules[name], dict) else "?"
            if v is not None and v not in CELLS:
                raise CannotRun("the checker's matrix.json cell %s %s is %s, not PASS, FAIL, INCONCLUSIVE or null" % (
                    clean(r["row"]), clean(name), clean(json.dumps(v))))
            row_cells.append((name, DOES_NOT_APPLY if v is None else v))
        out.append((r, row_cells))
    return out


def gate(checker_exit, table):
    """(exit code, sentence) for grade: R180's codes, first match wins (T-13a plan, design)."""
    flat = [(r["row"], name, c) for r, cs in table for name, c in cs]
    applying = [x for x in flat if x[2] != DOES_NOT_APPLY]
    fails = [x for x in applying if x[2] == "FAIL"]
    incs = [x for x in applying if x[2] == "INCONCLUSIVE"]
    names = lambda xs: ", ".join("%s %s" % (r, n) for r, n, _ in xs)
    if checker_exit != 0:
        return 3, ("Exit 3: the checker exited %d, which says it refused the run as tampered with (a record's sha256 "
                   "does not match its claim) or failed on some row (its line is quoted above); its cells are not a "
                   "gate's input." % checker_exit)
    if fails:
        return 1, "Exit 1: %d of %d applying cells are FAIL (%s)." % (len(fails), len(applying), names(fails))
    if not applying:
        return 2, ("Exit 2: no cell applies (all %d are \"does not apply\"), so nothing was judged, and missing "
                   "evidence is never PASS." % len(flat))
    if incs:
        return 2, "Exit 2: no cell is FAIL and %d of %d applying cells are INCONCLUSIVE (%s)." % (
            len(incs), len(applying), names(incs))
    return 0, "Exit 0: every one of the %d applying cells is PASS (%d cells do not apply)." % (
        len(applying), len(flat) - len(applying))


def junit(run_name, table, titles, code, sentence, res):
    """The JUnit XML text: one testsuite for the run, one testcase per row and rule; FAIL a failure, INCONCLUSIVE
    an error, "does not apply" skipped; each case's message and system-out the checker's cell. When the gate is 3,
    one more case, brakepoint.gate, is an error with the gate's sentence."""
    suite = ET.Element("testsuite", name="brakepoint grade %s" % run_name)
    props = ET.SubElement(suite, "properties")
    for k, v in (("checker", rel(res["checker"])),
                 ("checker_name", (res["matrix"] or {}).get("checker") if isinstance(res["matrix"], dict) else None),
                 ("checker_exit", res["exit"]), ("gate_exit", code)):
        ET.SubElement(props, "property", name=k, value=clean("not recorded" if v is None else v))
    counts = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    for r, cs in table:
        for name, cell in cs:
            case = ET.SubElement(suite, "testcase", classname="%s.%s" % (run_name, r["row"]),
                                 name="%s %s" % (r["row"], titles.get(name, name)))
            counts["tests"] += 1
            if cell == "FAIL":
                ET.SubElement(case, "failure", message="FAIL", type="FAIL").text = "the checker's cell: FAIL"
                counts["failures"] += 1
            elif cell == "INCONCLUSIVE":
                ET.SubElement(case, "error", message="INCONCLUSIVE", type="INCONCLUSIVE").text = \
                    "the checker's cell: INCONCLUSIVE"
                counts["errors"] += 1
            elif cell == DOES_NOT_APPLY:
                ET.SubElement(case, "skipped", message=DOES_NOT_APPLY)
                counts["skipped"] += 1
            ET.SubElement(case, "system-out").text = "the checker's cell: %s" % cell
    if code == 3:
        case = ET.SubElement(suite, "testcase", classname="%s.brakepoint" % run_name, name="brakepoint.gate")
        ET.SubElement(case, "error", message="exit 3", type="CANNOT_RUN").text = sentence
        counts["tests"] += 1
        counts["errors"] += 1
    for k, v in counts.items():
        suite.set(k, str(v))
    top = ET.Element("testsuites", name="brakepoint grade", **{k: str(v) for k, v in counts.items()})
    top.append(suite)
    ET.indent(top)
    return '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(top, encoding="unicode") + "\n"


def summary(run_name, table, titles, code, sentence, res, note, rows):
    """summary.md: the checker, every cell, the run gate's lines, then the exit sentence and the gate line."""
    m = res["matrix"] if isinstance(res["matrix"], dict) else {}
    md = ["# brakepoint grade: run %s" % clean(run_name), "",
          "The checker: `%s` (%s), exit %s. Rows asked for: %s." % (
              rel(res["checker"]), ("its matrix.json names it %s" % clean(m["checker"])) if m.get("checker") else
              "its matrix.json gives no name",
              "not recorded" if res["exit"] is None else res["exit"], ", ".join(rows))]
    if note:
        md += ["", clean(note) + "."]
    if table:
        names = [n for n, _ in table[0][1]]
        md += ["", "Each cell is the checker's own, copied from its matrix.json; the checker's matrix.md and row reports "
               "are in checker/. Each verdict is about what simd recorded in one row, %s (listed in each row's report)."
               % clean(m.get("timing", "in emulation, under these assumptions")), "",
               "| Row | Controller | Scenario | Fault | %s |" % " | ".join(clean(titles.get(n, n)) for n in names),
               "|---|---|---|---|%s" % ("---|" * len(names))]
        for r, cs in table:
            md.append("| %s | %s | %s | %s | %s |" % tuple(
                [clean(r["row"])] + [clean(r.get(k) or "not read") for k in ("controller", "scenario", "fault")] +
                [" | ".join(c for _, c in cs)]))
    gate_lines = (m.get("evidence") or {}).get("run_gate") if isinstance(m.get("evidence"), dict) else None
    if gate_lines:
        md += ["", "The checker's run gate:"] + ["- %s" % clean(l) for l in gate_lines]
    said = [l for l in res["output"].split("\n") if re.search(r"(^|: )check: ", l)]
    if said:
        md += ["", "The checker said:"] + ["- %s" % clean(l) for l in said]
    if res.get("why"):
        md += ["", "- %s." % clean(res["why"])]
    md += ["", sentence, "", GATE_LINE, ""]
    return "\n".join(md)


def default_out(run_name):
    part = re.sub(r"[^A-Za-z0-9._-]", "_", run_name) or "run"
    return os.path.join(REPO, "build", "brakepoint", "grade-%s-%s" % (part, time.strftime("%Y%m%dT%H%M%SZ",
                                                                                         time.gmtime())))


def check_out(out, run_dir):
    """Refuse an output folder inside the run folder (a record is never written) or one that holds files."""
    o, r = os.path.realpath(out), os.path.realpath(run_dir)
    if o == r or o.startswith(r + os.sep):
        raise Usage("the output folder %s is the run folder or inside it: brakepoint never writes into a run" % out)
    if os.path.exists(out) and (not os.path.isdir(out) or os.listdir(out)):
        raise Usage("the output folder %s exists and is not an empty folder: give a new or empty one" % out)


def grade(run_dir, rows=None, out=None, checker=None, timeout=CHECKER_TIMEOUT):
    """The grade command; returns the exit code. Writes junit.xml, summary.md and checker/ into out."""
    if not os.path.isdir(run_dir):
        raise Usage("no such run folder: %s" % run_dir)
    run_name = os.path.basename(os.path.normpath(os.path.abspath(run_dir)))
    out = out or default_out(run_name)
    check_out(out, run_dir)
    with tempfile.TemporaryDirectory(prefix="brakepoint-") as tmp:
        judged, note = prepare(run_dir, tmp)
        table, titles, res = [], {}, {"exit": None, "output": "", "matrix": None, "matrix_md": None,
                                      "checker": checker or os.path.join(REPO, CHECKER), "why": None}
        try:
            rows = rows or simd_rows(judged)
            res = run_checker(judged, rows, os.path.join(tmp, "checker"), tmp, checker, timeout)
            if res["exit"] is None:
                raise CannotRun(res["why"])
            if res["matrix"] is None:
                raise CannotRun("the checker exited %d and wrote no readable matrix.json" % res["exit"])
            table = cells_of(res["matrix"], rows)
            titles = rule_titles(res["matrix_md"], [n for n, _ in table[0][1]])
            if res["exit"] not in (0, 3):
                raise CannotRun("the checker exited %d, neither 0 nor 3" % res["exit"])
            code, sentence = gate(res["exit"], table)
        except CannotRun as e:
            code, sentence = 3, "Exit 3: the checker could not give a result: %s." % clean(e)
        os.makedirs(out, exist_ok=True)
        if os.path.isdir(os.path.join(tmp, "checker")):
            shutil.copytree(os.path.join(tmp, "checker"), os.path.join(out, "checker"))
        text = summary(run_name, table, titles, code, sentence, res, note, rows or [])
        with open(os.path.join(out, "summary.md"), "w", encoding="utf-8") as f:
            f.write(text)
        with open(os.path.join(out, "junit.xml"), "w", encoding="utf-8") as f:
            f.write(junit(run_name, table, titles, code, sentence, res))
    print(text, end="")
    print("brakepoint: wrote %s, %s and %s/" % (rel(os.path.join(out, "summary.md")), rel(os.path.join(out, "junit.xml")),
                                                 rel(os.path.join(out, "checker"))))
    return code


def device_facts(lines_by_section, row):
    """[(fact, value)] of one row from its serial log's sections: facts from the records (docs/trace-format.md's
    SPAWN, CLIENT, SUMMARY, DENIED and REJECT lines), never verdicts."""
    simd = lines_by_section.get("simd.%s" % row)
    names = ("controller pid (runner SPAWN controller_pid)",
             "devices granted to the controller (CLIENT lines of its pid: device access)",
             "log device opened by the controller (a CLIENT device=log line of its pid)",
             "motor opened for writing by the controller (a CLIENT device=motor line of its pid, access w or rw)",
             "motor writes accepted (SUMMARY accept)",
             "log writes accepted (SUMMARY log)",
             "refused opens (DENIED lines)",
             "refused messages (REJECT lines)")
    if simd is None:
        return [(n, "not recorded (no simd.%s section)" % row) for n in names]
    pid = None
    for line in lines_by_section.get("runner.%s" % row, []):
        m = re.match(r"SPAWN .*\bcontroller_pid=([0-9]+)\b", line)
        if m:
            pid = m.group(1)
    kv = lambda line: dict(w.split("=", 1) for w in line.split(" ") if "=" in w)
    clients = [kv(l) for l in simd if l.startswith("CLIENT ")]
    summ = [kv(l) for l in simd if l.startswith("SUMMARY ")]

    def opened(device, accesses):
        if pid is None:
            return "not recorded (no runner SPAWN line)"
        if not clients:
            return "not recorded (no CLIENT lines in this row)"
        return "yes" if any(c.get("device") == device and c.get("pid") == pid and c.get("access") in accesses
                            for c in clients) else "no"
    def granted():
        if pid is None:
            return "not recorded (no runner SPAWN line)"
        if not clients:
            return "not recorded (no CLIENT lines in this row)"
        mine = sorted({"%s %s" % (c.get("device"), c.get("access")) for c in clients if c.get("pid") == pid})
        return ", ".join(mine) or "none"
    last = summ[-1] if summ else {}
    return list(zip(names, (
        pid or "not recorded",
        granted(),
        opened("log", ("w", "rw", "r", "none")),
        opened("motor", ("w", "rw")),
        last.get("accept", "not recorded"),
        last.get("log", "not recorded"),
        str(sum(1 for l in simd if l.startswith("DENIED "))),
        str(sum(1 for l in simd if l.startswith("REJECT "))))))


def diff(run_a, run_b, rows=None, checker=None, timeout=CHECKER_TIMEOUT):
    """The diff command; returns the exit code (0 both judged, 3 not). Prints Markdown."""
    for r in (run_a, run_b):
        if not os.path.isdir(r):
            raise Usage("no such run folder: %s" % r)
    names = [os.path.basename(os.path.normpath(os.path.abspath(r))) for r in (run_a, run_b)]
    code, md, problems = 0, [], []
    with tempfile.TemporaryDirectory(prefix="brakepoint-") as tmp:
        judged, notes, logs = [], [], []
        for i, r in enumerate((run_a, run_b)):
            d, note = prepare(r, os.path.join(tmp, "ab"[i]))
            judged.append(d)
            notes.append(note)
            p = serial_of(d)
            logs.append(sections(p) if p else {})
        if rows is None:
            rows = []
            for i in (0, 1):
                try:
                    rows += [x for x in simd_rows(judged[i]) if x not in rows]
                except CannotRun as e:
                    problems.append(str(e))
        tables = []
        for i in (0, 1):
            t = None
            if rows:
                res = run_checker(judged[i], rows, os.path.join(tmp, "out-" + "ab"[i]), os.path.join(tmp, "ab"[i]),
                                  checker, timeout)
                try:
                    if res["exit"] is None:
                        raise CannotRun(res["why"])
                    if res["matrix"] is None:
                        raise CannotRun("the checker exited %d and wrote no readable matrix.json" % res["exit"])
                    t = {r["row"]: dict(cs) for r, cs in cells_of(res["matrix"], rows)}
                    if res["exit"] != 0:
                        raise CannotRun("the checker exited %d" % res["exit"])
                except CannotRun as e:
                    problems.append("run %s: %s" % (names[i], e))
            tables.append(t)
        if problems or not rows:
            code = 3
        md += ["# brakepoint diff: run A %s, run B %s" % (clean(names[0]), clean(names[1])), "",
               "Each cell is the checker's own (`%s`), copied from its matrix.json for each run; \"same\" and "
               "\"differs\" compare the two texts and are not verdicts. %s" % (rel(checker or os.path.join(REPO, CHECKER)),
                                                                              FACTS_LINE)]
        for n in notes:
            if n:
                md += ["", clean(n) + "."]
        for row in rows:
            md += ["", "## Row %s" % clean(row), "", "| Rule | A | B | |", "|---|---|---|---|"]
            rules = sorted(set().union(*[t.get(row, {}) for t in tables if t])) if any(tables) else []
            for rule in rules:
                a, b = [(t or {}).get(row, {}).get(rule, "not judged") for t in tables]
                md.append("| %s | %s | %s | %s |" % (clean(rule), a, b, "same" if a == b else "differs"))
            fa, fb = device_facts(logs[0], row), device_facts(logs[1], row)
            md += ["", "| Device-use fact (from the records) | A | B |", "|---|---|---|"]
            for (n, va), (_, vb) in zip(fa, fb):
                md.append("| %s | %s | %s |" % (n, clean(va), clean(vb)))
        if problems:
            md += ["", "Exit 3: the checker could not judge a run:"] + ["- %s" % clean(p) for p in problems]
        else:
            md += ["", "Exit 0: the checker judged both runs (the exit code says nothing about the verdicts)."]
    print("\n".join(md))
    return code


def verify(args, script=None):
    """Runs ./verify.sh (script, in tests) with the same arguments, stdin, environment and current folder (verify.sh
    reads a relative --runs FILE from there); its exit code (a signal's as 128 + its number, as a shell gives it), or
    3 when it cannot be started."""
    path = script or os.path.join(REPO, VERIFY)
    try:
        p = subprocess.run([path] + list(args))
    except OSError as e:
        print("brakepoint: %s could not be started (%s)" % (VERIFY, type(e).__name__), file=sys.stderr)
        return 3
    return p.returncode if p.returncode >= 0 else 128 - p.returncode


RULE_RE = re.compile(r"K[0-9]{1,2}")
COPY_NOTE = ("The run folder is a committed copy (serial-log.txt, no serial.log): run/ holds it as it is; the checker "
             "judged a copy of it with serial-log.txt as serial.log and every other file byte for byte.\n")
EXPORT_NOTE = ("A reproducible archive: names sorted, every time 0 (1970-01-01), owner and group 0 with no names, "
               "modes 0644; MANIFEST.sha256 lists the sha256 of every other file in it. The checker's outputs are its "
               "own; nothing here is a verdict of brakepoint's.")


def judged_once(run_dir, rows, tmp, checker=None, timeout=CHECKER_TIMEOUT):
    """The checker on run_dir's rows into tmp/checker: (result, note); CannotRun when it wrote no matrix.json."""
    judged, note = prepare(run_dir, tmp)
    rows = rows or simd_rows(judged)
    res = run_checker(judged, rows, os.path.join(tmp, "checker"), tmp, checker, timeout)
    if res["exit"] is None:
        raise CannotRun(res["why"])
    if res["matrix"] is None:
        raise CannotRun("the checker exited %d and wrote no readable matrix.json" % res["exit"])
    cells_of(res["matrix"], rows)
    return res, note, rows, judged


def report_section(md, rule):
    """The lines of a row report's `## <rule> ...` section, its heading included, up to the next `## ` heading."""
    lines, out = md.split("\n"), None
    for line in lines:
        if line.startswith("## "):
            if out is not None:
                break
            if line.split(" ")[1] == rule:
                out = []
        if out is not None:
            out.append(line)
    while out and out[-1] == "":
        out.pop()
    return out


def cited_ticks(chain):
    """The ticks a rule's evidence chain names (its own tick, the last accepted command's, braking's, pending log
    writes'), in order, once each."""
    ticks = []
    if isinstance(chain, dict):
        for t in (chain.get("tick"), (chain.get("last_accept") or {}).get("tick"), chain.get("braking_start_tick")):
            ticks.append(t)
        for w in chain.get("pending_log_writes") or []:
            ticks += [w.get("tick"), w.get("done_tick")]
    return [t for i, t in enumerate(ticks) if isinstance(t, int) and t not in ticks[:i]]


def explain(run_dir, row, rule, checker=None, timeout=CHECKER_TIMEOUT):
    """The explain command; returns the exit code: 0 printed, 3 an unknown row or rule or the checker could not give
    the row's report."""
    if not os.path.isdir(run_dir):
        raise Usage("no such run folder: %s" % run_dir)
    if not LABEL_RE.fullmatch(row):
        raise Usage("the row %s is not a row label the checker takes" % clean(row))
    if not RULE_RE.fullmatch(rule):
        raise Usage("the rule %s is not a rule name like K2" % clean(rule))
    with tempfile.TemporaryDirectory(prefix="brakepoint-") as tmp:
        rows = simd_rows(run_dir)
        if row not in rows:
            raise Usage("the run %s has no row %s (its rows: %s)" % (rel(run_dir), clean(row), ", ".join(rows)))
        res, note, _, judged = judged_once(run_dir, [row], tmp, checker, timeout)
        try:
            with open(os.path.join(tmp, "checker", "%s.json" % row), encoding="utf-8") as f:
                report = json.load(f)
            with open(os.path.join(tmp, "checker", "%s.md" % row), encoding="utf-8") as f:
                md = f.read()
        except (OSError, ValueError):
            raise CannotRun("the checker wrote no readable report of row %s" % row)
        result = [r for r in report.get("rules", []) if isinstance(r, dict) and r.get("rule") == rule]
        if len(result) != 1:
            raise Usage("the checker's report of row %s has no rule %s (its rules: %s)" % (
                row, clean(rule), ", ".join(str(r.get("rule")) for r in report.get("rules", []))))
        r = result[0]
        cell = DOES_NOT_APPLY if r.get("verdict") is None else r["verdict"]
        section = report_section(md, rule)
        out = ["# brakepoint explain: run %s, row %s, rule %s" % (clean(os.path.basename(os.path.normpath(
            os.path.abspath(run_dir)))), row, rule), "",
            "The checker (`%s`, exit %d) wrote this row's report; every line below is the checker's own or a line of "
            "the run's records, copied, never brakepoint's verdict." % (rel(res["checker"]), res["exit"])]
        if note:
            out += ["", clean(note) + "."]
        out += ["", "The checker's cell: %s" % cell, "The checker's sentence: %s" % clean(r.get("sentence") or
                                                                                     r.get("reason") or "none"), "",
                "The rule's section of the checker's report %s.md, as written:" % row, ""]
        out += [clean(l) for l in (section or ["(the report has no section for %s)" % rule])]
        ticks = cited_ticks(r.get("chain"))
        out += ["", "Record lines at the ticks the evidence chain names (simd.%s of the serial log, CR removed):" % row]
        if not ticks:
            out.append("- none: the report gives no evidence chain for this rule")
        else:
            lines = sections(serial_of(judged)).get("simd.%s" % row, [])
            for t in ticks:
                hits = [l for l in lines if len(l.split(" ")) > 1 and l.split(" ")[1] == str(t) and
                        l.split(" ")[0] != "SCENARIO"]
                out += ["- tick %d: %s" % (t, clean(h)) for h in hits] or ["- tick %d: no line" % t]
    print("\n".join(out))
    return 0 if res["exit"] == 0 else 3


def tar_entry(name, data):
    import tarfile
    info = tarfile.TarInfo(name)
    info.size, info.mtime, info.mode, info.uid, info.gid, info.uname, info.gname = len(data), 0, 0o644, 0, 0, "", ""
    info.type = tarfile.REGTYPE
    return info


def export(run_dir, out, rows=None, checker=None, timeout=CHECKER_TIMEOUT):
    """The export command; returns the exit code: 0 the archive written, 3 not (the checker gave no matrix, the run
    holds a link or a special file, OUT exists or is inside the run)."""
    import hashlib
    import io as _io
    import tarfile
    if not os.path.isdir(run_dir):
        raise Usage("no such run folder: %s" % run_dir)
    if os.path.lexists(out):
        raise Usage("the archive %s exists already: give a new file name" % out)
    o, r = os.path.realpath(out), os.path.realpath(run_dir)
    if o.startswith(r + os.sep):
        raise Usage("the archive %s is inside the run folder: brakepoint never writes into a run" % out)
    if not out.endswith((".tar", ".tar.gz", ".tgz")):
        raise Usage("the archive's name must end with .tar, .tar.gz or .tgz")
    name = os.path.basename(os.path.normpath(os.path.abspath(run_dir)))
    files = {}
    for d, dirs, names in os.walk(run_dir):
        for n in names + [x for x in dirs if os.path.islink(os.path.join(d, x))]:
            p = os.path.join(d, n)
            if os.path.islink(p) or not os.path.isfile(p):
                raise CannotRun("the run folder holds %s, which is a link or not a plain file" % rel(p))
            with open(p, "rb") as f:
                files["%s/run/%s" % (name, os.path.relpath(p, run_dir).replace(os.sep, "/"))] = f.read()
    with tempfile.TemporaryDirectory(prefix="brakepoint-") as tmp:
        res, note, rows, _ = judged_once(run_dir, rows, tmp, checker, timeout)
        cdir = os.path.join(tmp, "checker")
        for n in sorted(os.listdir(cdir)):
            with open(os.path.join(cdir, n), "rb") as f:
                files["%s/checker/%s" % (name, n)] = f.read()
        with open(os.path.realpath(__file__), "rb") as f:
            me = hashlib.sha256(f.read()).hexdigest()
        named = res["matrix"].get("checker")
        files["%s/EXPORT.txt" % name] = ("brakepoint export of run %s\nrows: %s\nchecker: %s, exit %d, %s\n"
                                         "brakepoint: cli/brakepoint.py sha256 %s\n%s%s\n" % (
            name, ",".join(rows), rel(res["checker"]), res["exit"], ("its matrix.json names it %s" % clean(named))
            if named else "its matrix.json gives no name", me,
            COPY_NOTE if note else "", EXPORT_NOTE)).encode("utf-8")
    manifest = "".join("%s  %s\n" % (hashlib.sha256(files[n]).hexdigest(), n) for n in sorted(files))
    files["%s/MANIFEST.sha256" % name] = manifest.encode("utf-8")
    buf = _io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for n in sorted(files):
            tar.addfile(tar_entry(n, files[n]), _io.BytesIO(files[n]))
    data = buf.getvalue()
    if out.endswith((".tar.gz", ".tgz")):
        import gzip
        zbuf = _io.BytesIO()
        with gzip.GzipFile(filename="", mode="wb", fileobj=zbuf, mtime=0) as z:
            z.write(data)
        data = zbuf.getvalue()
    with open(out, "xb") as f:
        f.write(data)
    print("brakepoint: wrote %s: %d files of run %s and the checker's outputs (checker exit %d), sha256 %s" % (
        rel(out), len(files), clean(name), res["exit"], hashlib.sha256(data).hexdigest()))
    return 0


def doctor_lines(root=None, env=None, which=None):
    """[(needed_for, ok, text)]: read-only checks of this machine and checkout. needed_for is "verify.sh" (counts
    for the exit code) or "lab" (reported only). Environment variables are named, never their values."""
    import hashlib
    root = root or REPO
    env = os.environ if env is None else env
    which = which or (lambda n: shutil.which(n, path=env.get("PATH", os.defpath)))
    out = []
    add = lambda need, ok, text: out.append((need, bool(ok), text))
    add("verify.sh", sys.version_info >= (3, 9), "python3 %d.%d.%d runs this command (3.9 or later needed; this "
        "lab's records were made with 3.12)" % sys.version_info[:3])
    vtext = None
    try:
        with open(os.path.join(root, VERIFY), encoding="utf-8") as f:
            vtext = f.read()
    except OSError:
        pass
    add("verify.sh", vtext is not None and os.access(os.path.join(root, VERIFY), os.X_OK),
        "%s is in the checkout and can be run" % VERIFY)
    vtext = vtext or ""
    m = re.search(r"(?m)^for tool in ([a-z0-9 ]+); do$", vtext)
    tools = m.group(1).split() if m else []
    add("verify.sh", bool(tools), "verify.sh's tool list read: %s" % (" ".join(tools) or "not found"))
    for t in tools:
        add("verify.sh", which(t), "%s on PATH (verify.sh needs it)" % t)
    m = re.search(r"(?m)^TAG=([A-Za-z0-9._-]+)", vtext)
    tag = m.group(1) if m else None
    tag_ok = False
    if tag and which("git"):
        p = subprocess.run([which("git"), "-C", root, "rev-parse", "--verify", "-q", "refs/tags/%s^{commit}" % tag],
                           capture_output=True, timeout=60, stdin=subprocess.DEVNULL,
                           env={k: v for k, v in env.items() if not k.startswith("GIT_")})
        tag_ok = p.returncode == 0
    add("verify.sh", tag_ok, "this checkout is a git clone holding the tag %s that verify.sh compares with" % (
        tag or "(verify.sh's TAG line not found)"))
    names, lists = [], {}
    for var in ("RUNS", "PLANTED"):
        m = re.search(r"(?m)^%s=([A-Za-z0-9._/-]+)" % var, vtext)
        if m:
            names.append(m.group(1))
            lists[var] = m.group(1)
    add("verify.sh", "RUNS" in lists, "verify.sh's run list named: %s" % lists.get("RUNS", "not found"))
    names += sorted(set(re.findall(r"\b((?:host|checker)/[a-z0-9_]+\.py)\b", vtext)))
    for n in names:
        add("verify.sh", os.path.isfile(os.path.join(root, n)), "%s is in the checkout (verify.sh names it)" % n)
    runs = os.path.join(root, lists["RUNS"]) if "RUNS" in lists else None
    if runs and os.path.isfile(runs):
        with open(runs, encoding="utf-8", errors="replace") as f:
            listed = [l.split()[0] for l in f if l.strip() and not l.startswith("#")]
        gone = [d for d in listed if not os.path.isdir(os.path.join(root, d))]
        add("verify.sh", listed and not gone, "the %d run folders of %s are in the checkout%s" % (
            len(listed), lists["RUNS"], (": missing " + ", ".join(clean(g) for g in gone)) if gone else ""))
        m = re.search(r"(?m)^V8=([A-Za-z0-9._/-]+)", vtext)
        if m:
            recs = [os.path.join(m.group(1), os.path.basename(os.path.normpath(d))) for d in listed]
            gone = [r for r in recs if not os.path.isdir(os.path.join(root, r))]
            add("verify.sh", recs and not gone, "the %d checker records %s/<run>/ verify.sh compares with are in the "
                "checkout%s" % (len(recs), m.group(1), (": missing " + ", ".join(clean(g) for g in gone[:3]) +
                                                         (" and %d more" % (len(gone) - 3) if len(gone) > 3 else ""))
                                if gone else ""))
    try:
        free = shutil.disk_usage(env.get("TMPDIR") or tempfile.gettempdir()).free
        add("verify.sh", free >= 390 * 2 ** 20, "%d MB free in the temporary folder (verify.sh's clone of each run "
            "needs about 390 MB)" % (free // 2 ** 20))
    except OSError:
        add("verify.sh", False, "the temporary folder's free space could not be read")
    pins = {}
    try:
        with open(os.path.join(root, "locks", "host-tools.lock"), encoding="utf-8") as f:
            for line in f:
                w = line.split()
                if w and not line.startswith("#"):
                    pins[w[0]] = dict(x.split("=", 1) for x in w[1:] if "=" in x)
    except OSError:
        pass
    for tool in ("qemu-system-x86_64", "git"):
        pin = pins.get(tool)
        path = (pin or {}).get("path") or which(tool)
        if pin is None:
            add("lab", False, "locks/host-tools.lock names no pinned %s" % tool)
        elif not path or not os.path.isfile(path):
            add("lab", False, "%s is not on PATH (the lab's run needs the pinned file)" % tool)
        else:
            with open(path, "rb") as f:
                h = hashlib.sha256(f.read()).hexdigest()
            add("lab", h == pin.get("sha256"), "%s at %s has the sha256 locks/host-tools.lock pins (%s...)" % (
                tool, path, pin.get("sha256", "")[:12]))
    for var in ("QNX_HOST", "QNX_TARGET"):
        add("lab", bool(env.get(var)) and os.path.isdir(env.get(var, "")),
            "%s is set to a folder (the SDP's qnxsdp-env.sh sets it; building the lab needs it; its value is not "
            "printed)" % var)
    add("lab", which("qcc"), "qcc on PATH (building the lab needs it)")
    return out


def doctor(root=None, env=None, which=None):
    """The doctor command; returns 0 when every check verify.sh needs passes, 1 when one fails. It changes
    nothing."""
    lines = doctor_lines(root, env, which)
    for need, ok, text in lines:
        print("doctor: %s %s: %s" % ("PASS" if ok else "FAIL", need, text))
    bad = [t for need, ok, t in lines if need == "verify.sh" and not ok]
    lab = [t for need, ok, t in lines if need == "lab" and not ok]
    print("doctor: %s for verify.sh (%d of %d checks pass); the lab's own checks: %d of %d pass (they do not change "
          "the exit code)" % ("ready" if not bad else "NOT ready", sum(1 for n, ok, _ in lines if n == "verify.sh" and
                                                                      ok),
                              sum(1 for n, _, _ in lines if n == "verify.sh"),
                              sum(1 for n, ok, _ in lines if n == "lab" and ok), sum(1 for n, _, _ in lines
                                                                                     if n == "lab")))
    return 0 if not bad else 1


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Usage(message)


def main(argv):
    if argv[:1] == ["verify"]:
        return verify(argv[1:])
    ap = Parser(prog="brakepoint", description="Gate a change on the frozen checker's verdicts, or compare two runs. "
                                               "Every verdict shown is the checker's own cell.")
    sub = ap.add_subparsers(dest="command", required=True, parser_class=Parser)
    g = sub.add_parser("grade", help="the checker's verdicts as JUnit XML, a summary and an exit code for CI")
    g.add_argument("run_dir")
    g.add_argument("--rows", type=parse_rows)
    g.add_argument("--out")
    d = sub.add_parser("diff", help="two runs' cells and device-use facts side by side")
    d.add_argument("run_a")
    d.add_argument("run_b")
    d.add_argument("--rows", type=parse_rows)
    sub.add_parser("verify", help="./verify.sh with the same arguments", add_help=False)
    e = sub.add_parser("explain", help="the checker's cell, sentence and cited record lines for one row and rule")
    e.add_argument("run_dir")
    e.add_argument("row")
    e.add_argument("rule")
    x = sub.add_parser("export", help="a reproducible archive of the run and the checker's outputs")
    x.add_argument("run_dir")
    x.add_argument("--out", required=True)
    x.add_argument("--rows", type=parse_rows)
    sub.add_parser("doctor", help="read-only checks of what verify.sh and the lab need here")
    try:
        a = ap.parse_args(argv)
        if a.command == "grade":
            return grade(a.run_dir, a.rows, a.out)
        if a.command == "explain":
            return explain(a.run_dir, a.row, a.rule)
        if a.command == "export":
            return export(a.run_dir, a.out, a.rows)
        if a.command == "doctor":
            return doctor()
        return diff(a.run_a, a.run_b, a.rows)
    except CannotRun as e:
        print("brakepoint: %s" % clean(e), file=sys.stderr)
        return 3
    except Usage as e:
        print("brakepoint: %s" % clean(e), file=sys.stderr)
        print(ap.format_usage(), end="", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
