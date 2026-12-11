"""a4_v8b.py: throwaway, not product code (T-12b plan step 11b; NEXT 122 item 2; plan section 8 step 11,
plan.md:469-473; card A4; R384 item 3; R389 items 1 and 2; R391 item 5): T-12's A4 (docs/evidence/T-12/
a4_compare.py) against the committed v8b list (docs/evidence/T-12b/v8b-list.txt, step 11a). checker-v8-pre
(checker8/check.py matrix) runs on every committed lab-/matrix- run folder and is compared cell by cell with today's
cell; a cell whose v8 verdict differs from today's is LISTED when the list names it with exactly that change, else it
is a DIFF.
  Today's cells, as T-12's A4: on the 19 runs with a committed verdict record (each docs/evidence/*matrix.json with its
  row files, and tests/baseline/verdicts.json), every cell a record holds (checker-v1's records hold no K5: only the
  rules a record holds are compared); on the other runs, checker-v7's cells K1-K5 (checker/check.py matrix from
  --v7-root, a clone at the tag checker-v7, at the commit the list's header names), every simd section of the log.
  K6, K7 and K8 on every compared row (NEXT 122 item 2): "does not apply" (applies false, no verdict) on a row whose
  other cells are read, and INCONCLUSIVE with applies unknown on a row the record or checker-v7 refuses (every cell
  so; R389 item 1). K6 by D3.5 (a) (a committed form: "no REJECT record exists before the new form"), K7 by T-12's A4
  (every row 1D: no obstacle), K8 by D2.8 (a) (it judges a row that declares F8). These expectations hold only on a
  committed form without F8: a serial log holding a new-form line (LAUNCH, CYCLE, REJECT) or f8_at_tick is refused.
  The list is read whole: its blob at HEAD, its sha256 the one docs/evidence/T-12b/v8b-list.sha256 records, every
  LISTED= line equal to its count of CELL lines, each key once and of K1-K5; per CELL line, the run's serial log has
  the line's serial_sha256, its source is exactly the records that hold the cell today (or checker-v7 on a run no
  record holds) and its from= is today's cell. A listed cell that v8 does not give as its to=, and one never compared
  (UNSEEN), is a DIFF.
Counts: DIFF=<n> LISTED=<m> on the recorded runs; DIFF_V7=<n> LISTED_V7=<m> on the others; LISTED_TOTAL=<m> of the
list's count, UNSEEN=<n>. A listed key held by two records counts once in LISTED, and only when both agree. Input checks
first (CLAUDE.md "Evidence"): every record, row file, serial log, the list and its sha256 file exists, is non-empty and
equals its blob at HEAD. Each checker runs as its own program with PATH and TMPDIR only. --selftest drives the
comparison and the list reader on planted inputs in memory (no checker runs). Usage (repository root):
    python3 -I -B docs/evidence/T-12b/a4_v8b.py OUT_DIR --v7-root DIR [--v8-root DIR]
    python3 -I -B docs/evidence/T-12b/a4_v8b.py --selftest
--v8-root (default: this repository) names the checkout whose checker8/check.py runs (a planted clone for a red); the
run folders, records and the list are always this repository's. Writes only under OUT_DIR. Exit 0 only when every
input check holds and DIFF=0, DIFF_V7=0 and UNSEEN=0 (--selftest: when every case gives its expected result)."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
LIST = "docs/evidence/T-12b/v8b-list.txt"
LIST_SHA = "docs/evidence/T-12b/v8b-list.sha256"
BASELINE = "tests/baseline/verdicts.json"
RULES = ("K1", "K2", "K3", "K4", "K5")
EXTRA = ("K6", "K7", "K8")
BEGIN = re.compile(r"^=== CRASHLAB BEGIN simd\.([A-Za-z0-9-]{1,24})\r?$")
NEW_FORM = re.compile(rb"^(LAUNCH|CYCLE|REJECT) |f8_at_tick", re.M)
CELL = re.compile(r"^CELL ((?:lab|matrix)-[A-Za-z0-9-]+) ([A-Za-z0-9-]+) (K[1-8]) "
                  r"from=applies=(yes|no|unknown),verdict=([A-Z]+|none) "
                  r"to=applies=(yes|no|unknown),verdict=([A-Z]+|none) "
                  r"serial_sha256=([0-9a-f]{64}) source=(\S+) reason=(\S.*)$")
V7_HEAD = re.compile(r"^# checker-v7: <v7-root> at ([0-9a-f]{40}), checker/check.py sha256 ([0-9a-f]{64})$")
REFUSED = (None, "INCONCLUSIVE")   # a refused row's cell: not even "applies" is known (checker/check.py blocked)
NOT_APPLY = (False, None)


def git(*args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0:
        raise SystemExit("a4_v8b: git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.stdout


def committed(path, problems):
    """The file's bytes, after checking it exists, is non-empty and equals its blob at HEAD."""
    try:
        with open(os.path.join(REPO, path), "rb") as f:
            data = f.read()
    except OSError:
        problems.append("missing: %s" % path)
        return None
    if not data:
        problems.append("empty: %s" % path)
    elif hashlib.sha256(data).hexdigest() != hashlib.sha256(git("cat-file", "blob", "HEAD:" + path)).hexdigest():
        problems.append("not the committed file: %s" % path)
    return data


def cell_of(applies, verdict):
    return ({"yes": True, "no": False, "unknown": None}[applies], None if verdict == "none" else verdict)


def show(cell):
    return "none" if cell is None else "applies=%s verdict=%s" % (
        "unknown" if cell[0] is None else "yes" if cell[0] else "no", cell[1] or "none")


def read_list(text, problems):
    """{(run, row, rule): {"from", "to", "serial", "source", "reason"}} from the list's text; problems gets each
    line that is not of the list's forms and each count that does not hold."""
    out, counts, ncell = {}, [], 0
    for n, line in enumerate(text.split("\n"), 1):
        if not line or line.startswith("#") or line.startswith(("RUNS ", "LATE ")):
            continue
        if line.startswith("LISTED="):
            counts.append(line)
            continue
        m = CELL.match(line)
        if m is None:
            problems.append("list line %d is not a CELL line of the list's form" % n)
            continue
        ncell += 1
        key = m.group(1, 2, 3)
        if key[2] not in RULES:
            problems.append("list line %d names %s: the list's scope is K1-K5" % (n, key[2]))
        if key in out:
            problems.append("list line %d repeats %s %s %s" % ((n,) + key))
        out[key] = {"from": cell_of(m.group(4), m.group(5)), "to": cell_of(m.group(6), m.group(7)),
                    "serial": m.group(8), "source": m.group(9), "reason": m.group(10)}
    if not counts or any(c != "LISTED=%d" % ncell for c in counts):
        problems.append("the list's LISTED= lines %s do not all say its %d CELL lines" % (counts, ncell))
    return out


def extra_expected(cells):
    """K6, K7 and K8's cell on a committed-form 1D row without F8 whose other cells (a record's, or checker-v7's)
    are `cells` (R389 item 1's form)."""
    return REFUSED if cells and all(c == REFUSED for c in cells.values()) else NOT_APPLY


class Tally:
    """One comparator's counts; the listed keys it compared and whether every comparison of each agreed."""

    def __init__(self, name, lst, out=print):
        self.name, self.lst, self.out = name, lst, out
        self.cells = self.diff = 0
        self.listed_ok = {}

    def judge(self, key, today, got, holder):
        """One cell: key (run, row, rule), today's cell (a record's, checker-v7's or the K6-K8 expectation; None when
        none), v8's cell (None when v8 gave none), holder (the record path, or checker-v7)."""
        self.cells += 1
        entry = self.lst.get(key)
        why = None
        if today is None:
            why = "no cell today (%s), v8 %s" % (holder, show(got))
        elif entry is None:
            if got != today:
                why = "v8 %s, today %s (%s)" % (show(got), show(today), holder)
        else:
            if holder not in entry["source"].split(","):
                why = "listed with source %s, today's cell is %s's" % (entry["source"], holder)
            elif entry["from"] != today:
                why = "listed from %s, today %s (%s)" % (show(entry["from"]), show(today), holder)
            elif got != entry["to"]:
                why = "listed to %s, v8 %s, today %s (%s)" % (show(entry["to"]), show(got), show(today), holder)
            self.listed_ok[key] = self.listed_ok.get(key, True) and why is None
        if why is not None:
            self.diff += 1
            self.out("%s %s %s %s: %s" % ((self.name,) + key + (why,)))
        elif entry is not None:
            self.out("LISTED %s %s %s: %s -> %s (%s; %s)" % (key + (show(today), show(got), holder,
                                                                     entry["reason"])))

    def listed(self):
        return sum(1 for ok in self.listed_ok.values() if ok)


def records(problems):
    """run name -> [(record path, {row: {rule: (applies, verdict)}})] (T-12's A4, unchanged in meaning)."""
    out = {}
    for path in git("ls-files", "-z", "--", "docs/evidence/*matrix.json").decode().split("\0"):
        if not path:
            continue
        data = committed(path, problems)
        if data is None:
            continue
        d = json.loads(data)
        cells = {}
        for row in d["rows"]:
            cells[row["row"]] = {r: (c["applies"], c["verdict"]) for r, c in row["rules"].items()}
            rf = os.path.join(os.path.dirname(path), row["row"] + ".json")
            rdata = committed(rf, problems)
            if rdata is not None:
                own = {x["rule"]: (x["applies"], x["verdict"]) for x in json.loads(rdata)["rules"]}
                if own != cells[row["row"]]:
                    problems.append("the row file disagrees with its matrix: %s" % rf)
        out.setdefault(d["run"], []).append((path, cells))
    data = committed(BASELINE, problems)
    if data is not None:
        d = json.loads(data)
        cells = {}
        for c in d["rows"]:
            cells.setdefault(c["row"], {})[c["rule"]] = (c["applies"], c["verdict"])
        out.setdefault(os.path.basename(d["run"]["path"].rstrip("/")), []).append((BASELINE, cells))
    return out


def run_folders(problems):
    """run name -> (folder, serial log sha256) of every committed lab-/matrix- run with a serial.log; a log holding a
    new-form line or f8_at_tick is a problem (the K6-K8 expectations hold only without them)."""
    out = {}
    for path in git("ls-files", "-z", "--", "docs/evidence/*/runs/*/serial.log").decode().split("\0"):
        folder = os.path.dirname(path)
        name = os.path.basename(folder)
        if not path or not name.startswith(("lab-", "matrix-")):
            continue
        if name in out:
            problems.append("two run folders named %s" % name)
        data = committed(path, problems)
        if data is not None and NEW_FORM.search(data.replace(b"\r\n", b"\n")):
            problems.append("%s holds a new-form line or f8_at_tick: K6-K8's expectation is unknown" % path)
        out[name] = (folder, hashlib.sha256(data or b"").hexdigest())
    return out


def labels(folder):
    with open(os.path.join(REPO, folder, "serial.log"), "rb") as f:
        text = f.read().decode("latin-1")
    seen = []
    for line in text.split("\n"):
        m = BEGIN.match(line)
        if m and m.group(1) not in seen:
            seen.append(m.group(1))
    return seen


def matrix(root, folder, rows, out, tmpdir, which):
    """Run one checker's matrix command: (exit status, {row: {rule: (applies, verdict)}}), cells None if it wrote no
    matrix.json."""
    prog = os.path.join(root, "checker8" if which == "v8" else "checker", "check.py")
    p = subprocess.run([sys.executable, "-I", "-B", prog, "matrix", os.path.join(REPO, folder), "--rows",
                        ",".join(rows), "--out", out], capture_output=True, text=True, timeout=1800,
                       env={"PATH": "/usr/bin:/bin", "TMPDIR": tmpdir})
    try:
        with open(os.path.join(out, "matrix.json"), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return p.returncode, None
    return p.returncode, {r["row"]: {k: (c["applies"], c["verdict"]) for k, c in r["rules"].items()}
                          for r in d["rows"]}


def check_list(lst, recs, folders, problems):
    """Each CELL line against the run folders and the records (its run, serial log, source)."""
    for (run, row, rule), e in sorted(lst.items()):
        if run not in folders:
            problems.append("the list names run %s, which has no committed run folder" % run)
            continue
        if e["serial"] != folders[run][1]:
            problems.append("the list's serial_sha256 for %s is not its serial log's" % run)
        if run in recs:
            holders = [p for p, rec in recs[run] if rule in rec.get(row, {})]
            if not holders or set(e["source"].split(",")) != set(holders):
                problems.append("the list's source for %s %s %s is %s, the records holding it %s" % (
                    run, row, rule, e["source"], ",".join(holders) or "none"))
        elif e["source"] != "checker-v7":
            problems.append("the list's source for %s %s %s is %s on a run no record holds" % (
                run, row, rule, e["source"]))


def selftest():
    """Planted inputs, in memory: each case with its expected count; prints one line per case."""
    p, q = (True, "PASS"), (True, "INCONCLUSIVE")
    good = ("CELL lab-x R1 K1 from=applies=yes,verdict=PASS to=applies=yes,verdict=INCONCLUSIVE serial_sha256=%s "
            "source=a.json reason=L1 test\nLISTED=1\n" % ("0" * 64))
    lst = read_list(good, [])
    cases = []

    def tally_case(name, key, today, got, holder, want_diff, want_listed):
        lines = []
        t = Tally("DIFF", lst, lines.append)
        t.judge(key, today, got, holder)
        cases.append((name, t.diff == want_diff and t.listed() == want_listed,
                      "diff=%d listed=%d" % (t.diff, t.listed())))
    tally_case("unlisted-same", ("lab-x", "R2", "K1"), p, p, "a.json", 0, 0)
    tally_case("unlisted-changed", ("lab-x", "R2", "K1"), p, q, "a.json", 1, 0)
    tally_case("listed-as-listed", ("lab-x", "R1", "K1"), p, q, "a.json", 0, 1)
    tally_case("listed-kept", ("lab-x", "R1", "K1"), p, p, "a.json", 1, 0)
    tally_case("listed-other-change", ("lab-x", "R1", "K1"), p, (True, "FAIL"), "a.json", 1, 0)
    tally_case("listed-from-not-today", ("lab-x", "R1", "K1"), (True, "FAIL"), q, "a.json", 1, 0)
    tally_case("listed-other-source", ("lab-x", "R1", "K1"), p, q, "b.json", 1, 0)
    tally_case("no-cell-today", ("lab-x", "R2", "K1"), None, p, "checker-v7", 1, 0)
    t = Tally("DIFF", lst, lambda s: None)
    t.judge(("lab-x", "R1", "K1"), p, q, "a.json")
    t.judge(("lab-x", "R1", "K1"), p, p, "a.json")      # the same key from a second record that disagrees
    cases.append(("listed-two-records-one-kept", t.diff == 1 and t.listed() == 0, "diff=%d listed=%d" % (
        t.diff, t.listed())))
    cases.append(("extra-refused-row", extra_expected({"K1": REFUSED, "K2": REFUSED}) == REFUSED, "refused"))
    cases.append(("extra-read-row", extra_expected({"K1": REFUSED, "K2": p}) == NOT_APPLY, "does not apply"))
    cases.append(("extra-no-cells", extra_expected({}) == NOT_APPLY, "does not apply"))
    for name, text, want in (
            ("list-count-wrong", good.replace("LISTED=1", "LISTED=2"), 1),
            ("list-no-count", good.replace("LISTED=1\n", ""), 1),
            ("list-repeated-key", good.replace("LISTED=1\n", good.split("\n")[0] + "\nLISTED=2\n"), 1),
            ("list-k6-key", good.replace(" K1 ", " K6 "), 1),
            ("list-bad-line", good.replace("serial_sha256=0", "serial_sha256=x"), 2),
            ("list-good", good, 0)):
        probs = []
        read_list(text, probs)
        cases.append((name, len(probs) == want, "problems=%d" % len(probs)))
    folders = {"lab-x": ("f", "0" * 64)}
    for name, recs, fol, want in (
            ("check-good", {"lab-x": [("a.json", {"R1": {"K1": p}})]}, folders, 0),
            ("check-source-two-holders", {"lab-x": [("a.json", {"R1": {"K1": p}}), ("b.json", {"R1": {"K1": p}})]},
             folders, 1),
            ("check-serial", {"lab-x": [("a.json", {"R1": {"K1": p}})]}, {"lab-x": ("f", "1" * 64)}, 1),
            ("check-unrecorded-source", {}, folders, 1),
            ("check-no-folder", {"lab-x": [("a.json", {"R1": {"K1": p}})]}, {}, 1)):
        probs = []
        check_list(lst, recs, fol, probs)
        cases.append((name, len(probs) == want, "problems=%d" % len(probs)))
    ok = 0
    for name, good_case, got in cases:
        ok += good_case
        print("SELFTEST %s %s (%s)" % (name, "as expected" if good_case else "NOT AS EXPECTED", got))
    print("SELFTEST %d of %d as expected" % (ok, len(cases)))
    return 0 if ok == len(cases) else 1


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("out_dir", nargs="?")
    ap.add_argument("--v7-root")
    ap.add_argument("--v8-root", default=REPO)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.out_dir or not a.v7_root:
        ap.error("OUT_DIR and --v7-root are needed")
    out_dir, v7_root, v8_root = (os.path.abspath(x) for x in (a.out_dir, a.v7_root, a.v8_root))
    tmpdir = os.environ.get("TMPDIR") or os.path.join(out_dir, "tmp")
    os.makedirs(tmpdir, exist_ok=True)
    problems = []
    print("# T-12b A4 (plan step 11b): checker-v8-pre on every committed lab-/matrix- run folder against the v8b list")
    print("# script sha256 %s" % hashlib.sha256(open(os.path.realpath(__file__), "rb").read()).hexdigest())
    print("# HEAD %s" % git("rev-parse", "HEAD").decode().strip())
    heads = {}
    for root, which in ((v8_root, "v8"), (v7_root, "v7")):
        head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=60,
                              env={"PATH": "/usr/bin:/bin"}).stdout.strip()
        prog = os.path.join(root, "checker8" if which == "v8" else "checker", "check.py")
        sha = hashlib.sha256(open(prog, "rb").read()).hexdigest() if os.path.isfile(prog) else "missing"
        heads[which] = (head, sha)
        print("# %s root: %s at %s, check.py sha256 %s" % (
            which, "this repository" if root == REPO else "<v8-root>" if which == "v8" else "<v7-root>", head, sha))
    data = committed(LIST, problems)
    sha_file = committed(LIST_SHA, problems)
    lst = {}
    if data is not None and sha_file is not None:
        sha = hashlib.sha256(data).hexdigest()
        if sha_file.decode() != "%s  %s\n" % (sha, LIST):
            problems.append("%s does not record the list's sha256 %s" % (LIST_SHA, sha))
        print("# %s sha256 %s" % (LIST, sha))
        text = data.decode("utf-8")
        lst = read_list(text, problems)
        v7 = [m for m in (V7_HEAD.match(l) for l in text.split("\n")) if m]
        if len(v7) != 1 or v7[0].group(1, 2) != heads["v7"]:
            problems.append("the v7 root is not the checker-v7 commit and check.py the list was made with")
    recs = records(problems)
    folders = run_folders(problems)
    for run in sorted(recs):
        if run not in folders:
            problems.append("a record names run %s, which has no committed run folder" % run)
    check_list(lst, recs, folders, problems)
    print("INPUTS records=%d recorded_runs=%d run_folders=%d unrecorded_runs=%d list_cells=%d problems=%d" % (
        sum(len(v) for v in recs.values()), len(recs), len(folders), len(set(folders) - set(recs)), len(lst),
        len(problems)))
    for p in problems:
        print("INPUT %s" % p)
    if problems:
        print("A4 REFUSED: input checks failed")
        return 1
    rec_t, v7_t = Tally("DIFF", lst), Tally("DIFF_V7", lst)
    for run in sorted(recs):
        rows = []
        for _, rec in recs[run]:
            rows += [r for r in rec if r not in rows]
        rc, got = matrix(v8_root, folders[run][0], rows, os.path.join(out_dir, "v8", run), tmpdir, "v8")
        print("RUN %s folder=%s records=%d rows=%d v8_exit=%d" % (run, folders[run][0], len(recs[run]), len(rows), rc))
        for path, rec in recs[run]:
            for row in rec:
                mine = (got or {}).get(row, {})
                for rule, cell in sorted(rec[row].items()):
                    rec_t.judge((run, row, rule), cell, mine.get(rule), path)
        for row in rows:
            mine = (got or {}).get(row, {})
            want = {extra_expected(rec[row]) for _, rec in recs[run] if row in rec}
            today = next(iter(want)) if len(want) == 1 else None
            holder = "the records' expectation" if len(want) == 1 else "records that disagree on the row's refusal"
            for rule in EXTRA:
                rec_t.judge((run, row, rule), today, mine.get(rule), holder)
    for run in sorted(set(folders) - set(recs)):
        rows = labels(folders[run][0])
        rc8, got8 = matrix(v8_root, folders[run][0], rows, os.path.join(out_dir, "v8", run), tmpdir, "v8")
        rc7, got7 = matrix(v7_root, folders[run][0], rows, os.path.join(out_dir, "v7", run), tmpdir, "v7")
        print("RUN %s folder=%s unrecorded rows=%d v8_exit=%d v7_exit=%d" % (run, folders[run][0], len(rows), rc8, rc7))
        for row in rows:
            a8, a7 = (got8 or {}).get(row, {}), (got7 or {}).get(row, {})
            for rule in RULES:
                v7_t.judge((run, row, rule), a7.get(rule), a8.get(rule), "checker-v7")
            want = extra_expected({k: a7.get(k) for k in RULES})
            for rule in EXTRA:
                v7_t.judge((run, row, rule), want, a8.get(rule), "checker-v7's expectation")
    unseen = sorted(set(lst) - set(rec_t.listed_ok) - set(v7_t.listed_ok))
    for key in unseen:
        print("UNSEEN %s %s %s: listed, never compared" % key)
    print("CELLS recorded=%d unrecorded=%d" % (rec_t.cells, v7_t.cells))
    print("DIFF=%d LISTED=%d" % (rec_t.diff, rec_t.listed()))
    print("DIFF_V7=%d LISTED_V7=%d" % (v7_t.diff, v7_t.listed()))
    print("LISTED_TOTAL=%d of %d UNSEEN=%d" % (rec_t.listed() + v7_t.listed(), len(lst), len(unseen)))
    return 0 if rec_t.diff == 0 and v7_t.diff == 0 and not unseen else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
