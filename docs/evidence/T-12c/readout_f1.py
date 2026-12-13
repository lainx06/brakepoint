#!/usr/bin/env python3
"""readout_f1.py: throwaway evidence script, not product code, not a checker option (T-12c scope item 3 and A2 for
the fresh lab run; NEXT 137; R419 item 2). It follows T-12b's block L readout (docs/evidence/T-12b/readout_l.py) with
this card's names and the swapped tree's tools. The fresh lab run f1 (lab_test's rows C1-C9, L1-L3, D1, I1, I2; C6
and C7 traced), read from its committed copy docs/evidence/T-12c/runs/<run id>/, beside block L's L1 run
(docs/evidence/T-12b/block-l/l1/, the last lab run before the swap, built without lab_judge.h's change). It prints:
  # input lines: each file read, with its sha256 and size;
  RESULT: result.txt's lines; MANIFEST: profile, ktrace_rows (against locks/ktrace), git_commit;
  TIE <name>=<yes|no>: the run's records (f1/records/) tied to the run folder: the run record's run_id is the
    folder's name; the manifest's git_commit, the run record's built_commit and clone_head and the build record's
    commit and clone_head are one commit; the build record's clone manifest sha256 is the run folder's
    deploy-manifest.txt's; the run record names the build record's, the QEMU record's and the decode record's
    sha256; the run and build records name the sha256 of t12c-f-run.sh and build-t12c-f.sh as they are at the run
    record's repo_head (git show); result status=COMPLETE, qemu_run_rc=0, decode=OK; the console's last line;
  CLOCK: the console's two clock_check.py lines (R417 item 3: before the build and after the run);
  DECODE: the decode record: each row usable and second_pass=identical, each .kev's sha256 the copy's, the rows the
    manifest's ktrace_rows and the lock's (the card's A2: "the lock's rows decoded twice the same");
  RUNGATE a6=<PASS|FAIL>: host/a6_check.py RUNS_DIR --only <run id> (the checker's run gate, D2.1 step 1);
  LABROW <row> lab_test=<verdict> block_l=<verdict> same=<0|1> new_notes=<names>: lab_test's TEST line beside block
    L's; new_notes are the name=value notes f1's line has and block L's has not (lab_judge.h's change adds
    task_speed_tick to C4 and C8: its lj_progress(), docs/spec-v1.md D13.1 (c));
  TESTS and MALFORMED as in block L's readout;
  v8 <row> K1=.. K8=.. and V8_RUN_GATE: checker-v8's cells (checker/check.py matrix RUN --rows ...) on f1, and on
    block L's L1 run remade under build/t12c/readout-f1/ with serial-log.txt as serial.log (every file compared
    with the copy);
  V8DIFF <row> <rule> block_l=<v> f1=<v> for each cell that differs, and CELLS f1=<n> same=<n> differ=<n>.
Last line: A2_F1=PASS when result status=COMPLETE, every TIE is yes, both clock lines say CLOCK=PASS, the decode
holds, the run gate says A6 PASS, every row has one TEST line with block L's verdict and none is INCONCLUSIVE or
names a trace_malformed reason, lab_test's TESTS line counts them, the only new notes are EXPECTED_NOTES (what
lab_judge.h's change adds), checker-v8 accepted the run and every cell equals block L's (so no cell needs an
explanation); else A2_F1=FAIL with the reasons. Exit 0, 1, or 2 on a missing input.
Usage (repository root):  python3 -I -B docs/evidence/T-12c/readout_f1.py > docs/evidence/T-12c/step3/readout-f1.txt
With --root DIR the three inputs are read from DIR/runs/<run id>/, DIR/f1/records/ and DIR/f1/console/ instead (a
scratch copy with one planted change: docs/evidence/T-12c/readout_f1_try.sh shows each giving A2_F1=FAIL).
Both tools run under env -i with PATH, HOME and LANG. stdlib only; no network; writes only under
build/t12c/readout-f1/ (removed first). Timing in these records is in emulation; this readout states none.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
E = os.path.join(REPO, "docs", "evidence", "T-12c")
RUN_ID = "lab-20261213T210439Z"
RUN = os.path.join(E, "runs", RUN_ID)
REC = os.path.join(E, "f1", "records")
CONSOLE = os.path.join(E, "f1", "console", "f1-console.txt")
BLOCK_L = os.path.join(REPO, "docs", "evidence", "T-12b", "block-l", "l1", "lab-20261212T170149Z")
WORK = os.path.join(REPO, "build", "t12c", "readout-f1")
ROWS = ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "L1", "L2", "L3", "D1", "I1", "I2"]
RULES = ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8"]
EXPECTED_NOTES = {"C4": ["task_speed_tick"], "C8": ["task_speed_tick"]}   # lab_judge.h lj_progress(): its lj_note
TEST_RE = re.compile(r"^TEST (\S+) (PASS|FAIL|INCONCLUSIVE)(?: (.*))?$")
TESTS_RE = re.compile(r"^TESTS total=(\d+) pass=(\d+) fail=(\d+) inconclusive=(\d+)$")


def say(line):
    print(line, flush=True)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rel(path):
    return os.path.relpath(path, REPO)


def read(path):
    if not os.path.isfile(path):
        say("readout_f1: %s is missing" % rel(path))
        sys.exit(2)
    with open(path, "rb") as f:
        data = f.read()
    say("# input %s sha256 %s bytes %d" % (rel(path), sha(data), len(data)))
    return data


def lines_of(data):
    return [l[:-1] if l.endswith("\r") else l for l in data.decode("latin-1").split("\n")]


def kv(lines):
    out = {}
    for l in lines:
        if "=" in l:
            k, v = l.split("=", 1)
            out.setdefault(k, v)
    return out


def env():
    return {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}


def tests(lines):
    got, total = {}, None
    for l in lines:
        m = TEST_RE.match(l)
        if m:
            got.setdefault(m.group(1), []).append((m.group(2), m.group(3) or ""))
        m = TESTS_RE.match(l)
        if m:
            total = tuple(int(x) for x in m.groups()) if total is None else "twice"
    return got, total


def note_names(reason):
    return sorted({w.split("=", 1)[0] for w in reason.split(" ") if "=" in w})


def cells(run_dir, name):
    out = os.path.join(WORK, name + "-out")
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(REPO, "checker", "check.py"), "matrix", run_dir,
                        "--rows", ",".join(ROWS), "--out", out], cwd=REPO, env=env(), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    try:
        with open(os.path.join(out, "matrix.json"), encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        return p.returncode, None, {}
    by = {r.get("row"): r for r in m.get("rows", [])}
    return p.returncode, m, {row: [(by[row]["rules"].get(k, {}).get("verdict") or "-") for k in RULES]
                             for row in ROWS if row in by}


def remake_block_l():
    dest = os.path.join(WORK, "block-l", os.path.basename(BLOCK_L))
    shutil.copytree(BLOCK_L, dest)
    os.rename(os.path.join(dest, "serial-log.txt"), os.path.join(dest, "serial.log"))
    n = 0
    for top, _, files in os.walk(BLOCK_L):
        for name in files:
            a = os.path.join(top, name)
            r = os.path.relpath(a, BLOCK_L)
            with open(a, "rb") as f, open(os.path.join(dest, "serial.log" if r == "serial-log.txt" else r), "rb") as g:
                if f.read() != g.read():
                    raise SystemExit("readout_f1: the remade block L folder differs from the copy at %s" % r)
            n += 1
    say("REMADE block L's L1 run %s -> %s: %d files, serial-log.txt as serial.log, each the copy's bytes" % (
        rel(BLOCK_L), rel(dest), n))
    return dest


def git_blob_sha(commit, path):
    p = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (commit, path)], env=env(), stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    return sha(p.stdout) if p.returncode == 0 else None


def main(argv):
    global RUN, REC, CONSOLE
    if argv and (len(argv) != 2 or argv[0] != "--root" or not os.path.isdir(argv[1])):
        say("usage: readout_f1.py [--root DIR]")
        return 2
    if argv:
        root = os.path.abspath(argv[1])
        RUN, REC = os.path.join(root, "runs", RUN_ID), os.path.join(root, "f1", "records")
        CONSOLE = os.path.join(root, "f1", "console", "f1-console.txt")
        say("# --root %s: a scratch copy, not the committed copies" % rel(root))
    reasons = []
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    data = {n: read(os.path.join(RUN, n)) for n in ("serial.log", "deploy-manifest.txt", "result.txt", "ktrace.txt")}
    recs = {k: read(os.path.join(REC, n)) for k, n in (("run", "run-f1.txt"), ("build", "build-t12c-f1.txt"),
                                                       ("qemu", "qemu-run-f1.txt"), ("decode", "decode-f1.txt"),
                                                       ("kdecode", "ktrace-decode.txt"))}
    console = lines_of(read(CONSOLE))
    serial = lines_of(data["serial.log"])
    say("run %s serial=%s sha256=%s bytes=%d lines=%d" % (RUN_ID, rel(os.path.join(RUN, "serial.log")),
                                                         sha(data["serial.log"]), len(data["serial.log"]),
                                                         data["serial.log"].count(b"\n")))
    result = kv(lines_of(data["result.txt"]))
    say("RESULT status=%s stopped_by=%s qemu_exit=%s dump_check_rc=%s image_check_before=%s image_check_after=%s" % (
        result.get("status"), result.get("stopped_by"), result.get("qemu_exit"), result.get("dump_check_rc"),
        result.get("image_check_before"), result.get("image_check_after")))
    if result.get("status") != "COMPLETE":
        reasons.append("result status=%s" % result.get("status"))
    man = kv(lines_of(data["deploy-manifest.txt"]))
    with open(os.path.join(REPO, "locks", "ktrace"), encoding="utf-8") as f:
        lock_rows = f.read().strip()
    say("MANIFEST profile=%s ktrace_rows=%s (locks/ktrace: %s) git_commit=%s" % (
        man.get("profile"), man.get("ktrace_rows"), lock_rows, man.get("git_commit")))
    if man.get("profile") != "lab" or man.get("ktrace_rows") != lock_rows:
        reasons.append("manifest profile or ktrace_rows")

    # the records tied to the run folder
    rr, br = kv(lines_of(recs["run"])), kv(lines_of(recs["build"]))
    rt, bt = recs["run"].decode("latin-1"), recs["build"].decode("latin-1")
    head = man.get("git_commit") or "none"
    built = (rr.get("built_commit") or "").split(" ")[0]
    repo_head = rr.get("repo_head") or "none"
    bm = re.search(r"(?m)^file clone_manifest clone/build/deploy-manifest\.txt sha256=([0-9a-f]{64}) ", bt)
    tl = [("run_id", rr.get("run_id") == RUN_ID, "run record %s, folder %s" % (rr.get("run_id"), RUN_ID)),
          ("commit", len(head) == 40 and built == head and br.get("commit") == head and
           ("clone_head=" + head) in rt and ("clone_head=%s clone_clean=yes" % head) in bt,
           "manifest git_commit %s, run record built_commit %s, build record commit %s" % (
               head[:12], built[:12], (br.get("commit") or "none")[:12])),
          ("manifest", bm is not None and bm.group(1) == sha(data["deploy-manifest.txt"]),
           "build record clone_manifest %s, the run folder's deploy-manifest.txt %s" % (
               bm.group(1)[:12] if bm else None, sha(data["deploy-manifest.txt"])[:12])),
          ("build_record", rr.get("build_record_sha256") == sha(recs["build"]),
           "the run record names %s, the file is %s" % ((rr.get("build_record_sha256") or "none")[:12],
                                                       sha(recs["build"])[:12]))]
    for k, key in (("qemu", "qemu_run_output"), ("decode", "decode_output")):
        named = (rr.get(key) or "").rsplit(" sha256=", 1)[-1]
        tl.append((k + "_record", named == sha(recs[k]), "the run record names %s, the file is %s" % (
            named[:12], sha(recs[k])[:12])))
    for k, got, script in (("run_script", rr.get("t12c_f_run_sh_sha256"), "t12c-f-run.sh"),
                           ("build_script", br.get("script_sha256"), "build-t12c-f.sh")):
        want = git_blob_sha(repo_head, "docs/evidence/T-12c/" + script)
        tl.append((k, want is not None and got == want, "named %s; %s at the run's repo_head %s is %s" % (
            (got or "none")[:12], script, repo_head[:12], (want or "none")[:12])))
    tl.append(("result", rr.get("result status") == "COMPLETE" and rr.get("qemu_run_rc") == "0" and
               rr.get("decode") == "OK" and "build_t12c_f1=OK" in lines_of(recs["build"]),
               "result status=%s qemu_run_rc=%s decode=%s; the build record's line build_t12c_f1=OK" % (
                   rr.get("result status"), rr.get("qemu_run_rc"), rr.get("decode"))))
    last = [l for l in console if l][-1] if any(console) else ""
    tl.append(("console", last == "t12c-f: f1 exit=0" and any(
        l.startswith("t12c-f: f1: started ") and ("the swap commit %s;" % head) in l for l in console),
        "the console's last line %r; its start line names %s" % (last, head[:12])))
    for n, ok, d in tl:
        say("TIE %s=%s (%s)" % (n, "yes" if ok else "no", d))
    bad = [n for n, ok, _ in tl if not ok]
    say("TIE all=%s" % ("no (%s)" % ",".join(bad) if bad else "yes"))
    if bad:
        reasons.append("records do not tie to the run folder (%s)" % ",".join(bad))

    # the clock (R417 item 3)
    clock = [l for l in console if l.startswith("CLOCK ")]
    for l in clock:
        say("CLOCK " + l[len("CLOCK "):])
    if len(clock) != 2 or not all(l.endswith(" CLOCK=PASS") for l in clock):
        reasons.append("the console has not two CLOCK=PASS lines")

    # the decode (A2: the lock's rows decoded twice the same)
    dl = lines_of(recs["decode"])
    drows = [l.split(" ")[0][len("row="):] for l in dl if l.startswith("row=") and l.endswith(" usable=yes")]
    twice = sum(1 for l in dl if l.startswith("text=") and l.endswith(" second_pass=identical"))
    kev_ok = 0
    for l in dl:
        m = re.match(r"kev=(\S+) kev_bytes=(\d+) kev_sha256=([0-9a-f]{64})$", l)
        if m:   # the record names the run folder's own path in the clone; the file is read from the folder read here
            name = os.path.basename(m.group(1))
            with open(os.path.join(RUN, "ktrace", name), "rb") as f:
                b = f.read()
            kev_ok += int(m.group(1) == "docs/evidence/T-12c/runs/%s/ktrace/%s" % (RUN_ID, name) and
                          sha(b) == m.group(3) and len(b) == int(m.group(2)))
    same_record = recs["kdecode"] in recs["decode"] or all(l in dl for l in lines_of(recs["kdecode"]) if l)
    dec_ok = (" ".join(drows) == lock_rows == man.get("ktrace_rows") and twice == len(drows) == kev_ok and
              rr.get("decoded_rows") == "%s lock_rows=%s" % (lock_rows, lock_rows) and same_record)
    say("DECODE rows=%s usable=%d second_pass_identical=%d kev_sha256_is_the_copys=%d lock=%s "
        "the_recipes_record_lines_are_in_the_decode_record=%s: %s" % (
            ",".join(drows), len(drows), twice, kev_ok, lock_rows.replace(" ", ","), "yes" if same_record else "no",
            "OK" if dec_ok else "NOT OK"))
    if not dec_ok:
        reasons.append("the decode record")

    # the run gate
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(REPO, "host", "a6_check.py"), os.path.dirname(RUN),
                        "--only", RUN_ID], cwd=REPO, env=env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       stdin=subprocess.DEVNULL)
    text = p.stdout.decode("utf-8", "replace").rstrip("\n").split("\n")
    gate_ok = (p.returncode == 0 and any(l.startswith("A6 PASS run=%s " % RUN_ID) for l in text)
               and "A6 PASS (1 run(s) checked, 0 failed)" in text)
    say("RUNGATE a6=%s (host/a6_check.py %s --only %s; exit %d)" % ("PASS" if gate_ok else "FAIL",
                                                                   rel(os.path.dirname(RUN)), RUN_ID, p.returncode))
    for l in text[:40]:
        say("  | " + l[:300])
    if not gate_ok:
        reasons.append("run gate a6=FAIL")

    # lab_test's TEST lines beside block L's
    block_l = remake_block_l()
    with open(os.path.join(block_l, "serial.log"), "rb") as f:
        lgot, _ = tests(lines_of(f.read()))
    got, total = tests(serial)
    malformed = []
    for row in ROWS:
        mine, theirs = got.get(row, []), lgot.get(row, [])
        v = mine[0][0] if len(mine) == 1 else ("missing" if not mine else "twice")
        lv = theirs[0][0] if len(theirs) == 1 else ("missing" if not theirs else "twice")
        new = sorted(set(note_names(mine[0][1])) - set(note_names(theirs[0][1]))) if mine and theirs else []
        gone = sorted(set(note_names(theirs[0][1])) - set(note_names(mine[0][1]))) if mine and theirs else []
        say("LABROW %s lab_test=%s block_l=%s same=%d new_notes=%s gone_notes=%s" % (
            row, v, lv, int(v == lv and len(mine) == 1), ",".join(new) or "-", ",".join(gone) or "-"))
        if v != lv or len(mine) != 1:
            reasons.append("row %s: lab_test %s, block L %s" % (row, v, lv))
        if v == "INCONCLUSIVE":
            reasons.append("row %s INCONCLUSIVE: %s" % (row, mine[0][1][:120]))
        if new != EXPECTED_NOTES.get(row, []) or gone:
            reasons.append("row %s: notes new %s gone %s, expected new %s" % (row, new, gone,
                                                                              EXPECTED_NOTES.get(row, [])))
        if mine and "trace_malformed" in " ".join(r for _, r in mine):
            malformed.append(row)
    for row in sorted(EXPECTED_NOTES):
        say("NOTE %s f1's TEST line: %s" % (row, " ".join(w for w in got[row][0][1].split(" ")
                                                          if not w.startswith("runner_section_sha256="))[:200]))
    extra = sorted(r for r in got if r not in ROWS)
    counted = [sum(1 for r in ROWS for x in got.get(r, []) if x[0] == k) for k in ("PASS", "FAIL", "INCONCLUSIVE")]
    say("TESTS %s (lab_test's TESTS line); counted from the TEST lines: total=%d pass=%d fail=%d inconclusive=%d" % (
        ("total=%d pass=%d fail=%d inconclusive=%d" % total) if isinstance(total, tuple) else total,
        sum(counted), counted[0], counted[1], counted[2]))
    if extra or not isinstance(total, tuple) or total != (sum(counted),) + tuple(counted):
        reasons.append("lab_test's TESTS line or TEST lines (rows not listed: %s)" % (",".join(extra) or "none"))
    say("MALFORMED %d%s" % (len(malformed), (" (%s)" % ",".join(malformed)) if malformed else ""))
    if malformed:
        reasons.append("trace_malformed in %s" % ",".join(malformed))

    # checker-v8's cells on f1 and on block L's L1
    rc1, m1, c1 = cells(RUN, "f1")
    rc2, m2, c2 = cells(block_l, "block-l")
    for name, rc, m in (("f1", rc1, m1), ("block_l", rc2, m2)):
        gate = None if m is None else m.get("evidence", {}).get("run_gate", [])
        say("V8 %s exit %d run_gate_problems=%s" % (name, rc, "no matrix.json" if gate is None else len(gate)))
        say("V8_RUN_GATE %s=%s" % (name, "accepted" if gate == [] else "refused"))
        if gate != [] or rc != 0:
            reasons.append("checker-v8 on %s: exit %d, run gate %s" % (name, rc, gate))
    same = differ = 0
    for row in ROWS:
        a, b = c1.get(row), c2.get(row)
        say("v8 %s %s" % (row, " ".join("%s=%s" % kvp for kvp in zip(RULES, a)) if a else "not in the matrix"))
        if not a or not b:
            reasons.append("row %s not in both matrices" % row)
            continue
        for k, x, y in zip(RULES, a, b):
            same += x == y
            if x != y:
                differ += 1
                say("V8DIFF %s %s block_l=%s f1=%s" % (row, k, y, x))
    say("CELLS f1=%d same=%d differ=%d (rows %d x rules %d; verdict or '-' where the rule does not apply)" % (
        same + differ, same, differ, len(ROWS), len(RULES)))
    if differ or same != len(ROWS) * len(RULES):
        reasons.append("%d cell(s) differ from block L's" % differ)
    shutil.rmtree(WORK, ignore_errors=True)
    if reasons:
        say("A2_F1=FAIL " + "; ".join(reasons))
        return 1
    say("A2_F1=PASS (status=COMPLETE, records tied, CLOCK=PASS twice, C6 and C7 decoded twice the same, A6 PASS, 15 "
        "rows with block L's lab_test verdicts, checker-v8 accepted the run, %d of %d cells equal block L's; the "
        "one change in lab_test's lines: task_speed_tick on C4 and C8, lab_judge.h's)" % (same, same + differ))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
