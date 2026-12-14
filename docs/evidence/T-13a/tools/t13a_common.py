"""T-13a's test helpers (not a test module): the repository, the command under test, a stand-in checker, small run
folders, and the planted copies of T-12b's docs/verify-planted.txt (made in a temporary folder, never in a record)."""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
CLI = os.path.join(REPO, "cli")
if CLI not in sys.path:
    sys.path.insert(0, CLI)

L1 = os.path.join(REPO, "docs", "evidence", "T-12b", "block-l", "l1", "lab-20261212T170149Z")
L1_ROWS = ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "I1", "I2"]
REFERENCE = os.path.join(REPO, "docs", "evidence", "T-04b", "runs", "matrix-reference-20261117T223046Z")
REFERENCE_ROWS = ["M1", "M2", "M3", "M4", "M5"]
AI1 = os.path.join(REPO, "docs", "evidence", "T-04b", "runs", "matrix-ai-patch-1-20261117T224649Z")
AI2 = os.path.join(REPO, "docs", "evidence", "T-04b", "runs", "matrix-ai-patch-2-20261117T225154Z")
RULES = ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8"]
TITLES = {"K1": "No contact", "K2": "Stops within the envelope", "K3": "Fault stop", "K4": "Progress",
          "K5": "Second process refused", "K6": "Refused messages", "K7": "No obstacle contact",
          "K8": "Regains control"}


def module():
    """The command under test, as imported (a mutant run puts its mutant in sys.modules first)."""
    import brakepoint
    return brakepoint


def matrix(cells, run="lab-20990101T000000Z"):
    """A matrix.json object in the checker's form: cells is {row: {rule: verdict or None}}."""
    return {"format": 1, "checker": "stand-in", "run": run, "timing": "in emulation, under these assumptions",
            "rows": [{"row": row, "controller": "c", "controller_sha256": "0" * 64, "scenario": "f1.scn",
                      "fault": "none", "rules": {k: {"applies": v is not None, "verdict": v}
                                                for k, v in rules.items()}}
                     for row, rules in cells.items()],
            "evidence": {"run_gate": []}}


def matrix_md(rules=RULES):
    return "| Row | Controller | Scenario | Fault | %s |\n" % " | ".join("%s %s" % (k, TITLES[k]) for k in rules)


def stand_in(folder, matrix_obj=None, exit_code=0, said="", write=True, record=None, sleep=0, by_run=None,
             extra=None):
    """A stand-in checker script in folder: it writes matrix_obj as matrix.json (and a matrix.md header) into its
    --out, prints said, records its argv, environment names, flags and the judged folder's listing into record, and
    exits with exit_code. by_run, {run folder name: (matrix_obj, exit_code)}, sets both per run judged; extra,
    {file name: text}, more files it writes into --out beside matrix.json (row reports)."""
    path = os.path.join(folder, "stand_in_check.py")
    spec = {"matrix": matrix_obj, "exit": exit_code, "said": said, "write": write, "record": record,
            "md": matrix_md(), "sleep": sleep, "by_run": by_run, "extra": extra or {}}
    with open(path, "w", encoding="utf-8") as f:
        f.write("import json, os, sys, time\n"
                "spec = json.loads(%r)\n"
                "a = sys.argv[1:]\n"
                "out = a[a.index('--out') + 1]\n"
                "if spec['by_run']:\n"
                "    spec['matrix'], spec['exit'] = spec['by_run'][os.path.basename(a[1])]\n"
                "if spec['record']:\n"
                "    run = a[1]\n"
                "    with open(spec['record'], 'w') as f:\n"
                "        json.dump({'argv': a, 'env': sorted(os.environ), 'B': sys.flags.dont_write_bytecode,\n"
                "                   'I': sys.flags.isolated, 'exe': sys.executable, 'run': run,\n"
                "                   'files': sorted(os.listdir(run))}, f)\n"
                "time.sleep(spec['sleep'])\n"
                "if spec['write'] and spec['matrix'] is not None:\n"
                "    os.makedirs(out, exist_ok=True)\n"
                "    with open(os.path.join(out, 'matrix.json'), 'w') as f:\n"
                "        json.dump(spec['matrix'], f)\n"
                "    with open(os.path.join(out, 'matrix.md'), 'w') as f:\n"
                "        f.write(spec['md'])\n"
                "    for n, text in spec['extra'].items():\n"
                "        with open(os.path.join(out, n), 'w') as f:\n"
                "            f.write(text)\n"
                "print(spec['said'])\n"
                "sys.exit(spec['exit'])\n" % json.dumps(spec))
    return path


def run_folder(parent, name="lab-20990101T000000Z", rows=("R1", "R2"), log_name="serial.log"):
    """A small run folder whose serial log (CRLF, as serial logs keep) has one simd section per row."""
    d = os.path.join(parent, name)
    os.makedirs(d)
    lines = ["=== CRASHLAB BEGIN env", "x=1", "=== CRASHLAB END env"]
    for r in rows:
        lines += ["=== CRASHLAB BEGIN runner.%s" % r, "SPAWN simd_pid=1 controller_pid=7 controller_pgid=7",
                  "=== CRASHLAB END runner.%s" % r, "=== CRASHLAB BEGIN simd.%s" % r, "TRACE 0 0",
                  "SUMMARY ticks=1 accept=0 log=0", "=== CRASHLAB END simd.%s" % r]
    with open(os.path.join(d, log_name), "wb") as f:
        f.write(("\r\n".join(lines) + "\r\n").encode())
    return d


def copy_run(src, parent, serial_as=None):
    """A copy of a committed run folder under parent/runs/<its name>; serial_as renames its serial log."""
    dest = os.path.join(parent, "runs", os.path.basename(src))
    shutil.copytree(src, dest)
    if serial_as:
        for n in ("serial.log", "serial-log.txt"):
            if os.path.isfile(os.path.join(dest, n)) and n != serial_as:
                os.rename(os.path.join(dest, n), os.path.join(dest, serial_as))
    return dest


def plant_edit(run_dir):
    """docs/verify-planted.txt's edit row: byte 1283 of serial.log, 0x32 to 0x30 (refused unless the byte is 0x32)."""
    p = os.path.join(run_dir, "serial.log")
    with open(p, "rb") as f:
        data = f.read()
    if data[1283:1284] != b"\x32":
        raise AssertionError("plant: byte 1283 of serial.log is not 0x32")
    with open(p, "wb") as f:
        f.write(data[:1283] + b"\x30" + data[1284:])


def plant_cut(run_dir, row="M3", first=350):
    """docs/verify-planted.txt's cut row: simd.<row>'s TRACE <first> through its SUMMARY removed, END kept."""
    p = os.path.join(run_dir, "serial.log")
    with open(p, "rb") as f:
        lines = f.read().split(b"\n")
    sec = ("simd.%s" % row).encode()
    words = [l.rstrip(b"\r").split(b" ") for l in lines]
    beg = [i for i, w in enumerate(words) if w[:4] == [b"===", b"CRASHLAB", b"BEGIN", sec]]
    end = [i for i, w in enumerate(words) if w[:4] == [b"===", b"CRASHLAB", b"END", sec]]
    if len(beg) != 1 or len(end) != 1:
        raise AssertionError("plant: simd.%s is not one section" % row)
    start = [i for i in range(beg[0], end[0]) if words[i][:2] == [b"TRACE", str(first).encode()]]
    summ = [i for i in range(beg[0], end[0]) if lines[i].startswith(b"SUMMARY ")]
    if len(start) != 1 or len(summ) != 1 or summ[0] < start[0]:
        raise AssertionError("plant: simd.%s has no TRACE %d before one SUMMARY" % (row, first))
    with open(p, "wb") as f:
        f.write(b"\n".join(lines[:start[0]] + lines[summ[0] + 1:]))


def checker_direct(run_dir, rows, out):
    """The checker's own matrix.json for run_dir, from its matrix command run directly (the -B wrapper, as the
    command under test runs it); (exit, matrix object)."""
    bp = module()
    import subprocess
    with tempfile.TemporaryDirectory() as tmp:
        argv = [bp.wrapper(tmp), "-I", "-B", os.path.join(REPO, bp.CHECKER), "matrix", run_dir, "--rows",
                ",".join(rows), "--out", out]
        env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8",
               "TMPDIR": tmp}
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=env, cwd=REPO, timeout=1800)
    with open(os.path.join(out, "matrix.json"), encoding="utf-8") as f:
        return p.returncode, json.load(f)
