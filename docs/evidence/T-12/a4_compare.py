"""a4_compare.py: throwaway, not product code (T-12 step 7, A4; R384 item 3; R385 item 2 = Q-A4 (a); R389):
checker-v8-pre (`checker8/check.py matrix`) on every committed lab-/matrix- run folder, cell by cell (row x K1-K5,
and K7: "does not apply" on every row whose evidence is read, all of them 1D; on a refused row, one whose record or
checker-v7 gives INCONCLUSIVE with applies None on every rule it holds, K7 INCONCLUSIVE with applies None, R389
item 1).
  - The 19 runs with a committed verdict record (each `docs/evidence/*matrix.json` with its row files, and
    `tests/baseline/verdicts.json`): every cell a record holds is compared with v8-pre's (checker-v1's records hold
    no K5 cell; only the rules a record holds are compared). `DIFF=<n> LISTED=<m>`: LISTED counts the differences
    `docs/evidence/T-12/v8-list.txt` names; that list is committed empty (R385 item 4), and this script refuses a list
    with rows (it has no code for one).
  - The other committed run folders: checker-v7 (`checker/check.py matrix`, from the root given as --v7-root, a clone
    checked out at the tag checker-v7) and v8-pre on the same rows, every simd section of the log; `DIFF_V7=<n>`.
A difference in either count is printed on its own line; any is a stop (R385 item 2). Input checks first (CLAUDE.md
"Evidence"): every record, row file and serial log exists, is non-empty and has the sha256 of its blob at HEAD; the
list has its committed sha256 and says LISTED=0. Each checker runs as its own program under a given environment
(PATH and TMPDIR only). Usage (repository root):
    python3 -I -B docs/evidence/T-12/a4_compare.py OUT_DIR --v7-root DIR [--v8-root DIR] [--only-recorded]
--v8-root (default: this repository) names the checkout whose checker8/check.py runs (a planted copy for the red);
the run folders and records are always this repository's. --only-recorded (for a red on the records) skips the
unrecorded folders and says so in place of DIFF_V7. Writes only under OUT_DIR. Exit 0 only when every input
check holds and DIFF=0 and DIFF_V7=0."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
LIST = "docs/evidence/T-12/v8-list.txt"
BASELINE = "tests/baseline/verdicts.json"
RULES = ("K1", "K2", "K3", "K4", "K5")
BEGIN = re.compile(r"^=== CRASHLAB BEGIN simd\.([A-Za-z0-9-]{1,24})\r?$")


def git(*args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0:
        raise SystemExit("a4_compare: git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.stdout


def committed(path, problems):
    """The file's bytes, after checking it exists, is non-empty and equals its blob at HEAD."""
    full = os.path.join(REPO, path)
    try:
        with open(full, "rb") as f:
            data = f.read()
    except OSError:
        problems.append("missing: %s" % path)
        return None
    if not data:
        problems.append("empty: %s" % path)
    elif hashlib.sha256(data).hexdigest() != hashlib.sha256(git("cat-file", "blob", "HEAD:" + path)).hexdigest():
        problems.append("not the committed file: %s" % path)
    return data


def records(problems):
    """run name -> [(record path, {row: {rule: (applies, verdict)}})]."""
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
            rdata = committed(rf, problems)   # the row file says the same as the matrix (a record checked whole)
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
    """run name -> folder (repository-relative) of every committed lab-/matrix- run with a serial.log."""
    out = {}
    for path in git("ls-files", "-z", "--", "docs/evidence/*/runs/*/serial.log").decode().split("\0"):
        folder = os.path.dirname(path)
        name = os.path.basename(folder)
        if not path or not name.startswith(("lab-", "matrix-")):
            continue
        if name in out:
            problems.append("two run folders named %s" % name)
        committed(path, problems)
        out[name] = folder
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
    """Run one checker's matrix command; (exit status, {row: {rule: (applies, verdict)}}), cells None if it wrote
    no matrix.json."""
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


REFUSED = (None, "INCONCLUSIVE")   # a refused row's cell: not even "applies" is known (checker/check.py blocked)


def k7_expected(cells):
    """K7's cell for a row whose other cells (a record's, or checker-v7's) are `cells` (R389 item 1)."""
    return REFUSED if cells and all(c == REFUSED for c in cells.values()) else (False, None)


def show(cell):
    return "none" if cell is None else "applies=%s verdict=%s" % (
        "unknown" if cell[0] is None else "yes" if cell[0] else "no", cell[1] or "none")


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("out_dir")
    ap.add_argument("--v7-root", required=True)
    ap.add_argument("--v8-root", default=REPO)
    ap.add_argument("--only-recorded", action="store_true")
    a = ap.parse_args(argv)
    out_dir, v7_root, v8_root = (os.path.abspath(x) for x in (a.out_dir, a.v7_root, a.v8_root))
    tmpdir = os.environ.get("TMPDIR") or os.path.join(out_dir, "tmp")
    os.makedirs(tmpdir, exist_ok=True)
    problems = []
    print("# T-12 A4: checker-v8-pre on every committed lab-/matrix- run folder (R384 item 3; R385 item 2)")
    print("# script sha256 %s" % hashlib.sha256(open(os.path.realpath(__file__), "rb").read()).hexdigest())
    print("# HEAD %s" % git("rev-parse", "HEAD").decode().strip())
    for root, which in ((v8_root, "v8"), (v7_root, "v7")):
        head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=60,
                              env={"PATH": "/usr/bin:/bin"}).stdout.strip()
        prog = os.path.join(root, "checker8" if which == "v8" else "checker", "check.py")
        sha = hashlib.sha256(open(prog, "rb").read()).hexdigest() if os.path.isfile(prog) else "missing"
        print("# %s root: %s at %s, check.py sha256 %s" % (
            which, "this repository" if root == REPO else "<v8-root>" if which == "v8" else "<v7-root>", head, sha))
    listed = committed(LIST, problems)
    if listed is not None:
        rows = [l for l in listed.decode().split("\n") if l and not l.startswith("#")]
        if rows != ["LISTED=0"]:
            problems.append("%s holds rows or no LISTED=0 line: this script handles only the empty list" % LIST)
        print("# %s sha256 %s" % (LIST, hashlib.sha256(listed).hexdigest()))
    recs = records(problems)
    folders = run_folders(problems)
    for run in sorted(recs):
        if run not in folders:
            problems.append("a record names run %s, which has no committed run folder" % run)
    print("INPUTS records=%d recorded_runs=%d run_folders=%d unrecorded_runs=%d problems=%d" % (
        sum(len(v) for v in recs.values()), len(recs), len(folders), len(set(folders) - set(recs)), len(problems)))
    for p in problems:
        print("INPUT %s" % p)
    if problems:
        print("A4 REFUSED: input checks failed")
        return 1
    diff = diff_v7 = cells = cells_v7 = 0
    for run in sorted(recs):
        rows = []
        for _, rec in recs[run]:
            rows += [r for r in rec if r not in rows]
        rc, got = matrix(v8_root, folders[run], rows, os.path.join(out_dir, "v8", run), tmpdir, "v8")
        print("RUN %s folder=%s records=%d rows=%d v8_exit=%d" % (run, folders[run], len(recs[run]), len(rows), rc))
        for path, rec in recs[run]:
            for row in rec:
                mine = (got or {}).get(row, {})
                for rule, cell in sorted(rec[row].items()):
                    cells += 1
                    if mine.get(rule) != cell:
                        diff += 1
                        print("DIFF %s %s %s: v8 %s, record %s (%s)" % (run, row, rule, show(mine.get(rule)),
                                                                         show(cell), path))
        for row in rows:
            k7 = (got or {}).get(row, {}).get("K7")
            want = {k7_expected(rec[row]) for _, rec in recs[run] if row in rec}
            cells += 1
            if len(want) != 1 or k7 not in want:
                diff += 1
                print("DIFF %s %s K7: v8 %s, expected %s" % (run, row, show(k7), " or ".join(sorted(map(show, want)))))
    for run in sorted(set(folders) - set(recs)) if not a.only_recorded else ():
        rows = labels(folders[run])
        rc8, got8 = matrix(v8_root, folders[run], rows, os.path.join(out_dir, "v8", run), tmpdir, "v8")
        rc7, got7 = matrix(v7_root, folders[run], rows, os.path.join(out_dir, "v7", run), tmpdir, "v7")
        print("RUN %s folder=%s unrecorded rows=%d v8_exit=%d v7_exit=%d" % (run, folders[run], len(rows), rc8, rc7))
        for row in rows:
            a8, a7 = (got8 or {}).get(row, {}), (got7 or {}).get(row, {})
            for rule in RULES:
                cells_v7 += 1
                if a8.get(rule) != a7.get(rule) or a7.get(rule) is None:
                    diff_v7 += 1
                    print("DIFF_V7 %s %s %s: v8 %s, v7 %s" % (run, row, rule, show(a8.get(rule)), show(a7.get(rule))))
            cells_v7 += 1
            want = k7_expected({k: a7.get(k) for k in RULES})
            if a8.get("K7") != want:
                diff_v7 += 1
                print("DIFF_V7 %s %s K7: v8 %s, expected %s" % (run, row, show(a8.get("K7")), show(want)))
    print("CELLS recorded=%d unrecorded=%d" % (cells, cells_v7))
    print("DIFF=%d LISTED=0" % diff)
    print("DIFF_V7=%d" % diff_v7 if not a.only_recorded else "DIFF_V7 not run (--only-recorded)")
    return 0 if diff == 0 and diff_v7 == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
