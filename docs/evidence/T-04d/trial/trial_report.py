#!/usr/bin/env python3
"""T-04d R199: the trial's report. "Trial, not evidence of any verdict": one `make lab` and its decode, after the owner's
checker-v7 tag and before LAB_FREEZE 3, to see on QNX what milestone 1 could only test on the host.

    trial_report.py RUN_DIR DECODE_DIR OUT_DIR

RUN_DIR     the trial's lab run folder (docs/evidence/T-04d/runs/lab-<UTC>);
DECODE_DIR  the owner's `make ktrace-decode RUN=<run id>` output (build/ktrace/<run id>: <row>.txt, decode.txt);
OUT_DIR     where the builder's records of it go (docs/evidence/T-04d/trial/<run id>): the checker's verdicts, the
            filtered kernel texts and the decoder's reports. Repository paths only.

What it reports (R199), each as facts with CHECK lines, every GIT_* variable removed for its children:
  1. the run: COMPLETE, `TESTS total=15 pass=15 fail=0 inconclusive=0`, a6 PASS (acceptance) with rule 9;
  2. the verdicts: checker-v7 (checker/check.py matrix, rows C1-C9, I1, I2) compared cell by cell with the owner's
     checker-v7 baseline (tests/baseline/verdicts.json, 55 cells) and with T-04c's lab run record
     (docs/evidence/T-04c/verdicts/lab-20261118T222336Z/matrix.json); each TEST line's verdict against T-04c's run's;
  3. per traced row (locks/ktrace: C6 C7), from the owner's full decode, read by this script's own patterns (not
     host/ktrace.py's, so a form that program refuses is still shown):
     - whether tracelogger recorded the User class: the USREVENT lines, their count, and those with event 1000/1001;
     - how traceprinter prints one: the first three USREVENT lines verbatim with the THREAD line before each on the
       same CPU, and whether the printed line itself names a pid or a tid;
     - the marker count per cycle: how many cycle marks (event 1000) carry each cycle 0 .. ticks_total, as a count of
       cycles per number of marks, and the fault marks (event 1001) against simd's FAULT lines;
     - which thread each marker is on (the THRUNNING last seen on its CPU);
     - dropped buffers, with tracing on: every CPU's CONTROL BUFFER numbers consecutive from 1, and ktrace.txt's
       state; and the buffer count beside T-03c's traces of the same rows (information);
     then host/ktrace.py itself: `filter` and `check` (the marker check M1-M4, the cross-check, its measurements);
  4. (information) R198's B1 on the trial run: every section through its own core and 1eb4440's.
The two stop conditions of R199, decided here: any dropped buffer (a gap in a CPU's buffer numbers, or a capture state
that is not ok), or any verdict that differs from T-04c's records (the baseline or T-04c's lab run). Either prints
"R199: STOP before the freeze" with the reasons. Exit 0 when the report was made (whatever it found); 2 when an input
is missing."""

import hashlib
import json
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
ROWS = "C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2"
T04C_RUN = "docs/evidence/T-04c/runs/lab-20261118T222336Z"
T04C_RECORD = "docs/evidence/T-04c/verdicts/lab-20261118T222336Z/matrix.json"
T03C_DECODES = "build/ktrace/lab-20261116T222413Z"     # T-03c's lab run, decoded by the owner in T-04c (not committed)
EVENT = re.compile(r"^t:0x([0-9a-f]+) CPU:(\d\d) (\S+?) *:(\S+)(.*)$")
USR = re.compile(r"^t:0x([0-9a-f]+) CPU:(\d\d) USREVENT *:EVENT:(\d+),? *(.*)$")
DATA = re.compile(r"d0:0x([0-9a-f]+)\s+d1:0x([0-9a-f]+)")
RUNNING = re.compile(r"^t:0x[0-9a-f]+ CPU:(\d\d) THREAD *:THRUNNING +pid:(\d+) tid:(\d+)")
BUFFER = re.compile(r"^t:0x[0-9a-f]+ CPU:(\d\d) CONTROL *:BUFFER +sequence = (\d+), num_events = (\d+)$")
bad, stops = 0, []


def check(ok, what, stop=None):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    bad += 0 if ok else 1
    if not ok and stop:
        stops.append(stop)


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def run(args, timeout=1800):
    return subprocess.run(args, cwd=REPO, capture_output=True, text=True, env=env(), timeout=timeout)


def py(*args):
    return run([sys.executable, "-I", "-B"] + list(args))


def read(path, mode="r"):
    with open(os.path.join(REPO, path), "rb" if mode == "rb" else "r",
              **({} if mode == "rb" else {"encoding": "latin-1"})) as f:
        return f.read()


def cells_of(d):
    if "rows" in d and d["rows"] and "rule" in d["rows"][0]:          # a baseline record: one entry per cell
        return {(r["row"], r["rule"]): (r["applies"], r["verdict"]) for r in d["rows"]}
    return {(r["row"], k): (v["applies"], v["verdict"]) for r in d["rows"] for k, v in r["rules"].items()}


def tests_of(serial):
    return {m.group(1): m.group(2) for m in re.finditer(r"(?m)^TEST (\S+) (PASS|FAIL|INCONCLUSIVE) ",
                                                       serial.replace("\r", ""))}


def trace_facts(text, simd_pid, ctl_pid, n, faults):
    """The facts of one decoded text, by this script's own reading."""
    lines = text.split("\n")
    running, usr, shown, buffers = {}, [], [], {}
    for i, l in enumerate(lines):
        m = RUNNING.match(l)
        if m:
            running[m.group(1)] = (int(m.group(2)), int(m.group(3)), i)
            continue
        b = BUFFER.match(l)
        if b:
            buffers.setdefault(b.group(1), []).append(int(b.group(2)))
            continue
        if "USREVENT" in l[:40] and l.startswith("t:0x"):
            u = USR.match(l)
            d = DATA.search(u.group(4)) if u else None
            who = running.get(u.group(2) if u else l.split(" ")[1][4:])
            usr.append({"line": i + 1, "text": l, "code": int(u.group(3)) if u else None,
                        "d0": int(d.group(1), 16) if d else None, "d1": int(d.group(2), 16) if d else None,
                        "who": who[:2] if who else None, "thread_line": lines[who[2]] if who else None})
    for u in usr[:3]:
        shown.append(u)
    marks = [u for u in usr if u["code"] in (1000, 1001)]
    per = {}
    for u in marks:
        if u["code"] == 1000 and u["d0"] is not None:
            per[u["d0"]] = per.get(u["d0"], 0) + 1
    hist = {}
    for k in range(n + 1):
        hist[per.get(k, 0)] = hist.get(per.get(k, 0), 0) + 1
    fmarks = [(u["d0"], u["d1"]) for u in marks if u["code"] == 1001]
    gaps = {cpu: [s for a, s in zip(seq, seq[1:]) if s != a + 1] + ([seq[0]] if seq and seq[0] != 1 else [])
            for cpu, seq in buffers.items()}
    whos = {}
    for u in marks:
        whos[u["who"]] = whos.get(u["who"], 0) + 1
    return {"usr": len(usr), "marks": len(marks), "unparsed": sum(1 for u in usr if u["code"] is None),
            "shown": shown, "hist": hist, "extra_cycles": sorted(k for k in per if k > n),
            "fault_marks": fmarks, "faults": faults, "whos": whos, "simd": (simd_pid, 1), "ctl": ctl_pid,
            "buffers": {c: len(s) for c, s in sorted(buffers.items())}, "gaps": gaps,
            "pid_or_tid_in_line": [("pid" in u["text"] or "tid" in u["text"]) for u in usr[:20]]}


def main(argv):
    if len(argv) != 4:
        print(__doc__)
        return 2
    run_dir, decode_dir, out = (os.path.normpath(a) for a in argv[1:])
    rid = os.path.basename(run_dir)
    for p in (os.path.join(run_dir, "serial.log"), os.path.join(run_dir, "result.txt"),
              os.path.join(run_dir, "ktrace.txt"), os.path.join(decode_dir, "decode.txt")):
        if not os.path.isfile(os.path.join(REPO, p)) or os.path.getsize(os.path.join(REPO, p)) == 0:
            print("trial report: missing or empty input %s" % p)
            return 2
    os.makedirs(os.path.join(REPO, out), exist_ok=True)
    head = run(["git", "rev-parse", "HEAD"]).stdout.strip()
    print("R199 trial report (trial, not evidence of any verdict): run %s, at HEAD %s" % (rid, head))
    serial = read(os.path.join(run_dir, "serial.log"))
    man = read(os.path.join(run_dir, "deploy-manifest.txt"))
    print("the run's commit: %s; simd %s" % (
        (re.search(r"(?m)^git_commit=(\S+)$", man) or [None, "?"])[1],
        (re.search(r"(?m)^([0-9a-f]{64})  stage/bin/simd$", man) or [None, "?"])[1]))
    # 1. the run
    result = read(os.path.join(run_dir, "result.txt"))
    check("status=COMPLETE" in result.split("\n"), "result.txt says status=COMPLETE")
    check(re.search(r"(?m)^TESTS total=15 pass=15 fail=0 inconclusive=0\r?$", serial) is not None,
          "lab_test: TESTS total=15 pass=15 fail=0 inconclusive=0", stop="a lab row is not PASS")
    p = py("host/a6_check.py", os.path.dirname(run_dir), "--only", rid)
    print("$ python3 -I -B host/a6_check.py %s --only %s   (exit %d)" % (os.path.dirname(run_dir), rid, p.returncode))
    print("\n".join("  " + l[:200] for l in p.stdout.splitlines()[-6:]))
    check(p.returncode == 0 and "A6 PASS run=%s (acceptance)" % rid in p.stdout, "a6 PASS (acceptance)",
          stop="a6 does not accept the run")
    # 2. the verdicts
    vout = os.path.join(out, "verdicts")
    p = py("checker/check.py", "matrix", run_dir, "--rows", ROWS, "--out", vout)
    print("$ python3 -I -B checker/check.py matrix %s --rows %s --out %s   (exit %d)" % (run_dir, ROWS, vout,
                                                                                      p.returncode))
    new = cells_of(json.loads(read(os.path.join(vout, "matrix.json"))))
    for name, path in (("the checker-v7 baseline (tests/baseline/verdicts.json)", "tests/baseline/verdicts.json"),
                       ("T-04c's lab run record (%s)" % T04C_RECORD, T04C_RECORD)):
        old = cells_of(json.loads(read(path)))
        diff = sorted(c for c in set(old) | set(new) if old.get(c) != new.get(c))
        check(len(old) == 55 and not diff, "%d of %d cells equal to %s%s" % (
            len(old) - len([c for c in diff if c in old]), len(old), name, ("; differ: %s" % diff) if diff else ""),
            stop="a verdict differs from %s" % name)
    t_new, t_old = tests_of(serial), tests_of(read(os.path.join(T04C_RUN, "serial.log")))
    diff = sorted(k for k in set(t_new) | set(t_old) if t_new.get(k) != t_old.get(k))
    check(len(t_new) == 15 and not diff, "every TEST line's verdict equals T-04c's lab run's (%d rows)%s" % (
        len(t_new), ("; differ: %s" % diff) if diff else ""), stop="a TEST verdict differs from T-04c's run")
    # 3. the kernel traces
    sys.path.insert(0, os.path.join(REPO, "host"))
    import evidence  # noqa: E402
    log = evidence.parse(serial, test_owner=evidence.LAB_TEST)
    ktxt = read(os.path.join(run_dir, "ktrace.txt"))
    rows = [l.split()[0][4:] for l in ktxt.splitlines() if l.startswith("row=")]
    print("ktrace.txt: %s" % " | ".join(l for l in ktxt.splitlines() if l.startswith(("row=", "overall="))))
    check("overall=OK" in ktxt.splitlines(), "ktrace.txt: overall=OK", stop="the capture report is not OK")
    for row in rows:
        kl = dict(t.split("=", 1) for t in next(l for l in ktxt.splitlines() if l.startswith("row=%s " % row)).split()
                  if "=" in t)
        check(kl.get("state") == "ok" and kl.get("usable") == "yes", "%s: capture state=%s usable=%s" % (
            row, kl.get("state"), kl.get("usable")), stop="%s's capture is not ok and usable" % row)
        tpath = os.path.join(decode_dir, "%s.txt" % row)
        if not os.path.isfile(os.path.join(REPO, tpath)):
            check(False, "%s: the owner's decode %s exists" % (row, tpath), stop="%s has no decode" % row)
            continue
        data = read(tpath, "rb")
        text = data.decode("latin-1")
        simd = log.sections["simd." + row]["lines"]
        n = int(dict(t.split("=", 1) for t in simd[0].split()[1:] if "=" in t)["ticks_total"])
        spawn = dict(t.split("=", 1) for t in next(l for l in log.sections["runner." + row]["lines"]
                                                     if l.startswith("SPAWN ")).split()[1:] if "=" in t)
        faults = [(int(l.split()[1]), int(l.split()[2][1:])) for l in simd if l.startswith("FAULT ")]
        f = trace_facts(text, int(spawn["simd_pid"]), int(spawn["controller_pid"]), n, faults)
        print("== %s: decoded text %s, %d bytes, sha256 %s" % (row, tpath, len(data), hashlib.sha256(data).hexdigest()))
        print("  USREVENT lines: %d; with event 1000 or 1001: %d; not in a form read here: %d" % (
            f["usr"], f["marks"], f["unparsed"]))
        check(f["marks"] > 0, "%s: tracelogger recorded the User class (simd's markers are in the trace)" % row)
        for u in f["shown"]:
            print("  printed (line %d): %s" % (u["line"], u["text"]))
            print("    the THREAD line before it on its CPU: %s" % (u["thread_line"] or "none"))
        print("  does the printed USREVENT line itself name a pid or tid? %s" % (
            "yes" if any(f["pid_or_tid_in_line"]) else "no (the thread is the one last seen running on its CPU)"))
        print("  cycle marks per cycle, 0 .. %d: %s (number of marks: number of cycles)%s" % (
            n, ", ".join("%d: %d" % kv for kv in sorted(f["hist"].items())),
            "; marks for cycles past the last: %s" % f["extra_cycles"] if f["extra_cycles"] else ""))
        check(f["hist"] == {1: n + 1} and not f["extra_cycles"], "%s: exactly one cycle mark per cycle" % row)
        print("  fault marks (tick, number): %s; simd's FAULT lines: %s" % (f["fault_marks"], f["faults"]))
        check(f["fault_marks"] == f["faults"], "%s: one fault mark per FAULT line, in order" % row)
        print("  markers by thread (pid, tid): %s; simd is %s, the controller pid %d" % (
            f["whos"], f["simd"], f["ctl"]))
        check(set(f["whos"]) == {f["simd"]}, "%s: every marker is on simd's thread 1" % row)
        print("  CONTROL buffers per CPU: %s; gaps (missing numbers): %s" % (f["buffers"], f["gaps"]))
        check(all(not g for g in f["gaps"].values()) and f["buffers"], "%s: no dropped buffer (every CPU's buffer "
              "numbers consecutive from 1)" % row, stop="%s dropped buffers with tracing on" % row)
        old = os.path.join(T03C_DECODES, "%s.txt" % row)
        if os.path.isfile(os.path.join(REPO, old)):
            ob = {}
            for l in read(old).split("\n"):
                b = BUFFER.match(l)
                if b:
                    ob[b.group(1)] = ob.get(b.group(1), 0) + 1
            print("  (information) T-03c's %s trace, before the markers, used %s buffers per CPU" % (row, ob))
        tl = os.path.join(out, "timeline")
        os.makedirs(os.path.join(REPO, tl), exist_ok=True)
        p = py("host/ktrace.py", "filter", run_dir, "--row", row, "--text", tpath, "--decode",
               os.path.join(decode_dir, "decode.txt"), "--out", os.path.join(tl, "%s.filtered.txt" % row),
               "--record", os.path.join(tl, "%s.filter.txt" % row))
        print("$ python3 -I -B host/ktrace.py filter ... --row %s   (exit %d): %s" % (row, p.returncode,
                                                                                    (p.stdout + p.stderr).strip()[:200]))
        p = py("host/ktrace.py", "check", run_dir, "--row", row, "--text", os.path.join(tl, "%s.filtered.txt" % row),
               "--verdict", os.path.join(vout, "%s.json" % row), "--out", tl)
        print("$ python3 -I -B host/ktrace.py check ... --row %s   (exit %d)" % (row, p.returncode))
        print("\n".join("  " + l[:220] for l in p.stdout.splitlines() if l.startswith((
            "trace:", "markers", "crosscheck:", "A2 ", "A4 ", "measured", "INCONCLUSIVE"))))
        check(p.returncode == 0 and "\nmarkers: AGREE " in "\n" + p.stdout, "%s: host/ktrace.py check exit 0, "
              "markers AGREE" % row)
    # 4. B1 (information)
    p = py("docs/evidence/T-04d/tools/plant_identity.py", "b1", run_dir)
    print("$ python3 -I -B docs/evidence/T-04d/tools/plant_identity.py b1 %s   (exit %d, information)" % (
        run_dir, p.returncode))
    print("\n".join("  " + l[:200] for l in p.stdout.splitlines() if not l.startswith("B1 simd.")))
    print("R199 trial report: %d CHECK(s) failed" % bad if bad else "R199 trial report: every CHECK passed")
    if stops:
        print("R199: STOP before the freeze: %s" % "; ".join(stops))
    else:
        print("R199: no dropped buffer and no verdict differs from T-04c's records; the freeze may follow if the "
              "lead agrees")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
