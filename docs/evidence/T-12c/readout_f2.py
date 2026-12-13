#!/usr/bin/env python3
"""readout_f2.py: throwaway evidence script, not product code, not a checker option (T-12c scope item 3 and A2 for
the fresh matrix run; NEXT 138; R419 item 3, R420). docs/evidence/T-12c/readout_f1.py's code with the matrix run's
names: the fresh reference matrix run f2 (rows M1-M5 of the controller `reference`; M5 traced), read from its
committed copy docs/evidence/T-12c/runs/<run id>/, beside block L's L2 run (docs/evidence/T-12b/block-l/l2/, the last
reference matrix run before the swap, built without lab_judge.h's change, judged here by the same checker). It
prints the lines readout_f1.py prints (# input, RESULT, MANIFEST against locks/ktrace-matrix, TIE, CLOCK, DECODE,
RUNGATE, LABROW for the matrix runner's TEST lines, TESTS, MALFORMED, v8, V8_RUN_GATE, V8DIFF, CELLS) and two of a
matrix run's own:
  FREEZE: the manifest's freeze lines (host/freeze_check.py's, which make matrix-ctl wrote): lab_freeze=none and
    checker_v8=<the built commit> with checker_v8_changed_files=0 (the tag checker-v8 on the built commit, no
    checker file changed against it), wanted all three;
  CONTROLLER: the manifest's matrix_ctl_src_blob, the build record's, and block L's L2 manifest's: one blob (the
    build script's rule: the controller's source is the one the latest committed reference matrix run built).
lab_judge.h's change adds task_speed_tick to the TEST lines of M3 and M5 (as to C4 and C8: lj_progress()).
Last line: A2_F2=PASS when every check readout_f1.py makes holds for this run and FREEZE and CONTROLLER hold; else
A2_F2=FAIL with the reasons. Exit 0, 1, or 2 on a missing input.
Usage (repository root):  python3 -I -B docs/evidence/T-12c/readout_f2.py > docs/evidence/T-12c/step4/readout-f2.txt
With --root DIR the three inputs are read from DIR/runs/<run id>/, DIR/f2/records/ and DIR/f2/console/ instead (a
scratch copy with one planted change: docs/evidence/T-12c/readout_f2_try.sh shows each giving A2_F2=FAIL).
Both tools run under env -i with PATH, HOME and LANG. stdlib only; no network; writes only under
build/t12c/readout-f2/ (removed first). Timing in these records is in emulation; this readout states none.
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
RUN_ID = "matrix-reference-20261213T230949Z"
RUN = os.path.join(E, "runs", RUN_ID)
REC = os.path.join(E, "f2", "records")
CONSOLE = os.path.join(E, "f2", "console", "f2-console.txt")
BLOCK_L = os.path.join(REPO, "docs", "evidence", "T-12b", "block-l", "l2", "matrix-reference-20261212T171023Z")
WORK = os.path.join(REPO, "build", "t12c", "readout-f2")
ROWS = ["M1", "M2", "M3", "M4", "M5"]
RULES = ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8"]
EXPECTED_NOTES = {"M3": ["task_speed_tick"], "M5": ["task_speed_tick"]}   # lab_judge.h lj_progress(): its lj_note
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
        say("readout_f2: %s is missing" % rel(path))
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
                    raise SystemExit("readout_f2: the remade block L folder differs from the copy at %s" % r)
            n += 1
    say("REMADE block L's L2 run %s -> %s: %d files, serial-log.txt as serial.log, each the copy's bytes" % (
        rel(BLOCK_L), rel(dest), n))
    return dest


def git_blob_sha(commit, path):
    p = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (commit, path)], env=env(), stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    return sha(p.stdout) if p.returncode == 0 else None


def main(argv):
    global RUN, REC, CONSOLE
    if argv and (len(argv) != 2 or argv[0] != "--root" or not os.path.isdir(argv[1])):
        say("usage: readout_f2.py [--root DIR]")
        return 2
    if argv:
        root = os.path.abspath(argv[1])
        RUN, REC = os.path.join(root, "runs", RUN_ID), os.path.join(root, "f2", "records")
        CONSOLE = os.path.join(root, "f2", "console", "f2-console.txt")
        say("# --root %s: a scratch copy, not the committed copies" % rel(root))
    reasons = []
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    data = {n: read(os.path.join(RUN, n)) for n in ("serial.log", "deploy-manifest.txt", "result.txt", "ktrace.txt")}
    recs = {k: read(os.path.join(REC, n)) for k, n in (("run", "run-f2.txt"), ("build", "build-t12c-f2.txt"),
                                                       ("qemu", "qemu-run-f2.txt"), ("decode", "decode-f2.txt"),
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
    with open(os.path.join(REPO, "locks", "ktrace-matrix"), encoding="utf-8") as f:
        lock_rows = f.read().strip()
    say("MANIFEST profile=%s ktrace_rows=%s (locks/ktrace-matrix: %s) git_commit=%s" % (
        man.get("profile"), man.get("ktrace_rows"), lock_rows, man.get("git_commit")))
    if man.get("profile") != "matrix" or man.get("ktrace_rows") != lock_rows:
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
               rr.get("decode") == "OK" and "build_t12c_f2=OK" in lines_of(recs["build"]),
               "result status=%s qemu_run_rc=%s decode=%s; the build record's line build_t12c_f2=OK" % (
                   rr.get("result status"), rr.get("qemu_run_rc"), rr.get("decode"))))
    last = [l for l in console if l][-1] if any(console) else ""
    tl.append(("console", last == "t12c-f: f2 exit=0" and any(
        l.startswith("t12c-f: f2: started ") and ("the swap commit %s;" % head) in l for l in console),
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

    # the freeze lines make matrix-ctl wrote, and the controller's source (a matrix run's own)
    ok = (man.get("lab_freeze") == "none" and man.get("checker_v8") == head and
          man.get("checker_v8_changed_files") == "0")
    say("FREEZE lab_freeze=%s checker_v8=%s checker_v8_changed_files=%s (wanted none, the built commit, 0): %s" % (
        man.get("lab_freeze"), man.get("checker_v8"), man.get("checker_v8_changed_files"), "OK" if ok else "NOT OK"))
    if not ok:
        reasons.append("the manifest's freeze lines")
    with open(os.path.join(BLOCK_L, "deploy-manifest.txt"), "rb") as f:
        lman = kv(lines_of(f.read()))
    blob = man.get("matrix_ctl_src_blob")
    ok = bool(blob) and blob == br.get("manifest_matrix_ctl_src_blob") == lman.get("matrix_ctl_src_blob") and \
        man.get("matrix_ctl_name") == lman.get("matrix_ctl_name") == "reference"
    say("CONTROLLER %s matrix_ctl_src_blob=%s; the build record's %s; block L's L2 manifest's %s: %s" % (
        man.get("matrix_ctl_name"), blob, br.get("manifest_matrix_ctl_src_blob"), lman.get("matrix_ctl_src_blob"),
        "one blob" if ok else "NOT one blob"))
    if not ok:
        reasons.append("the controller's source blob")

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

    # the matrix runner's TEST lines beside block L's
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
        say("NOTE %s f2's TEST line: %s" % (row, " ".join(w for w in got[row][0][1].split(" ")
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

    # checker-v8's cells on f2 and on block L's L2
    rc1, m1, c1 = cells(RUN, "f2")
    rc2, m2, c2 = cells(block_l, "block-l")
    for name, rc, m in (("f2", rc1, m1), ("block_l", rc2, m2)):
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
                say("V8DIFF %s %s block_l=%s f2=%s" % (row, k, y, x))
    say("CELLS f2=%d same=%d differ=%d (rows %d x rules %d; verdict or '-' where the rule does not apply)" % (
        same + differ, same, differ, len(ROWS), len(RULES)))
    if differ or same != len(ROWS) * len(RULES):
        reasons.append("%d cell(s) differ from block L's" % differ)
    shutil.rmtree(WORK, ignore_errors=True)
    if reasons:
        say("A2_F2=FAIL " + "; ".join(reasons))
        return 1
    say("A2_F2=PASS (status=COMPLETE, records tied, CLOCK=PASS twice, the freeze lines of the tag checker-v8, the "
        "reference controller's source blob of block L's L2, M5 decoded twice the same, A6 PASS, 5 rows with block "
        "L's TEST verdicts, checker-v8 accepted the run, %d of %d cells equal block L's; the one change in the TEST "
        "lines: task_speed_tick on M3 and M5, lab_judge.h's)" % (same, same + differ))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
