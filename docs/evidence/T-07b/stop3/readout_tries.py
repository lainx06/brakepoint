#!/usr/bin/env python3
"""throwaway, not product code (T-07b stop 3b, NEXT 80: "the readout with A5 as R346 fixes it and its seeds and
mutants (E3's readout_tries form)").

The tries of docs/evidence/T-07b/stop3/readout.py before the block runs (a reader is tried on its inputs before a
block). No QEMU, no network, no AI; stdlib, the host's gcc and two of the suite's host harnesses. Writes only under
build/t07b/stop3-readout-tries (a fixed path, removed and made again first). Usage (repository root):
  python3 -I -B docs/evidence/T-07b/stop3/readout_tries.py > docs/evidence/T-07b/stop3/readout-tries.txt 2>&1
Parts:
1. real: the readout's own line patterns and its per-row functions (log_attach, log_restart, bcd, regain, max_late,
   ham_motor_line) on E3's three real rows, from the committed excerpt docs/evidence/T-07b/e3/run/excerpt.txt (its
   "<serial line> | " prefixes set aside); every real CLIENT, WRITER, ACCEPT, CYCLE and TRACE line must fit the
   readout's pattern, and each row must give the values E3's committed readout record (e3/run/readout.txt, R344)
   printed for it: killed pid, new pid, R340's log lines, (b)-(d) with their uid, gid, type and ticks, R_regain, the
   largest lateness, ham_motor_open=0. (E3's runner, set-up and launcher lines are E3's driver's, not the lab's, so the
   row's whole reading, row_facts, is tried on the host-made logs of part 3.)
2. forms: the host-made logs of part 3 hold only line forms seen in real output (numbers, hashes, labels, entities and
   scenario names set aside): E3's excerpt (simd's and HAM's lines), the runner's F8 section as M2's report harness
   prints it from target/runner/runner.c (tests/host/test_t07b_runner_report.py, case f8), and simd's F8 lines as
   tests/host/sim_host.c's replay-new prints them for f8-150.scn (SCENARIO with mode=live, E3's real line's mode);
   or forms that the C source's format strings print (each string found in its file first): ham_setup.c's HAMSTART,
   POLICY, HAMCALL, HAMSTOP; ham_launch.c's HAMLAUNCH; lab_spawn.h's policy fields; f8_rows.c's F8POLICY, F8CONF,
   SETUP, ROW, KTRACE, LEFTOVER, LAUNCHREC, the section size lines and DUMPTIME; f8_autorun.sh's secpolgenerate line.
3. seeds: two host-made boots in stop 3b's form (t07bn: f8a, f8b, f8c at N = 120, 150, 180 and the refusal rows f8x2,
   f8v4; t07bt: f8t at 150, traced), every F8 row as R328 item 1 wants it, with the committed row lists, scenarios and
   HAM configuration from the working tree, the od dumps of ham, hamctrl and libham.so.2 made from the SDP's own files
   (each first checked against its line of the HAM record), the build record = the committed try record
   docs/evidence/T-07b/stop3/try-build-t07b.txt (the build script's own lines) with its staged-program and manifest
   lines set to the host-made files', and a host-made manifest; then one change per seed. Each prints the last line it
   wants and the one it got.
4. code mutants: a copy of readout.py with one check changed (its text must occur exactly once), run on the seed named
   for it; caught when its last line differs from the readout's own on that seed (a mutant counts only if its named
   seed reaches the check: CLAUDE.md, T-04c).
5. the readout's own mode (--rev, --run), which parts 3 and 4 do not reach: a scratch clone of this repository at HEAD
   with stop 3b's readout inputs (readout.py, the row lists, the scenarios) committed in the clone only, and a scratch
   folder in the block's form (runs/<image>-<UTC>/serial.log and run.txt as docs/evidence/T-07b/t07b-run.sh writes
   them, ktrace/decode.txt in its form for t07bt, records/build-t07b.txt and clone-ref-deploy-manifest.txt), made from
   part 3's base logs, record and manifest; the readout runs from the clone with --rev at the clone's commit. Seeds:
   the base (PASS, its own blob at --rev, the committed inputs read at --rev, the decode record's line on f8t); run.txt's
   done_lines, serial_sha256 or build_record_sha256 not the files' (inputs); a changed copy of the readout (refused);
   two runs of one image and two scratch folders (refused). Then four mutants of those checks, each committed in the
   clone (so that it is its own blob at --rev) and run on its seed.
Exit 0 when every try gave what it should; 1 otherwise; 2 on a refusal.
"""

import hashlib
import importlib.util
import os
import re
import shutil
import signal
import subprocess
import sys

S3 = "docs/evidence/T-07b/stop3"
READOUT = S3 + "/readout.py"
EXCERPT = "docs/evidence/T-07b/e3/run/excerpt.txt"
E3_REC = "docs/evidence/T-07b/e3/run/readout.txt"
E3_CONF = "docs/evidence/T-07b/e3/e3-ham.conf"
TRY_REC = S3 + "/try-build-t07b.txt"
HAMREC = "docs/evidence/T-07b/ham-install-20261201.txt"
T = "build/t07b/stop3-readout-tries"
SDP = os.path.join(os.environ.get("HOME", "/nonexistent"), "qnx800", "target", "qnx", "x86_64")
A2_FILES = {"ham/ham": "usr/sbin/ham", "ham/hamctrl": "usr/sbin/hamctrl", "ham/libham.so.2": "usr/lib/libham.so.2"}
E3_ROWS = (("e3a", 120), ("e3b", 150), ("e3c", 180))
F8_ROWS = {"t07bn": (("f8a", "f8-120", 120), ("f8b", "f8-150", 150), ("f8c", "f8-180", 180)),
           "t07bt": (("f8t", "f8-150", 150),)}
REFUSAL_ROWS = {"t07bn": (("f8x2", "f8-150.scn", "F2:150"), ("f8v4", "f8v4-150.scn", "none")), "t07bt": ()}
HAMPID = {"t07bn": 578261, "t07bt": 978261}
LINE = "/data/crashlab/bin/reference"
P_ALL = "A5=PASS rows=f8a,f8b,f8c,f8t"
HO = 'A5=FAIL "HAM opened the motor"'
CF = 'A5=FAIL "configuration hash"'
IN = 'A5=INCONCLUSIVE "inputs"'
HN = 'A5=INCONCLUSIVE "HAM did not run"'
BINS = ("f8_rows", "ham_launch", "ham_setup", "hog", "lab_test", "reference", "runner", "simd")
POL = "policy_enforced=1 libsecpol=1 secpolgenerate=0 secpol_open=1 secpol_open_errno=0"

results = []


def sha(b):
    return hashlib.sha256(b).hexdigest()


def refuse(msg):
    print("readout_tries: REFUSED: " + msg)
    sys.exit(2)


def tri(name, ok, detail):
    results.append((name, ok))
    print("try %s: %s (%s)" % (name, "met" if ok else "NOT MET", detail))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def od(data):
    return [" " + " ".join("%02x" % b for b in data[k:k + 16]) for k in range(0, len(data), 16)]


def bin_bytes(x):
    return ("program %s (stop 3b readout try, not a QNX program)\n" % x).encode()


# ---- the host-made logs, record and manifest
def pids(i):
    r = 602359 + 100000 * i
    return {"R": r, "S": r + 8194, "K": r + 12291, "P": r + 16385}


def simd_section(lab, scn_name, scn_text, n, p):
    s = ["=== CRASHLAB BEGIN simd." + lab,
         "SCENARIO sha256=%s file=%s.scn name=t07b-%s ticks_total=400 robot_start_mm=0 person_x_mm=0 "
         "person_appear_tick=none lidar_latency_ticks=2 accel_mm_s2=1000 brake_mm_s2=2000 log_latency_ticks=0 "
         "f4_at_tick=none contract_version=5 f8_at_tick=%d robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 "
         "tick_ns=10000000 lease_ticks=10 mode=live" % (sha(scn_text.encode()), scn_name, scn_name, n),
         "LAUNCH prefix=/dev/sim contract=5 plant=1d"]
    b = 46640426095 + 20000000000 * (n // 30)
    reopen, acc, wr, seq, late = n + 3, 0, 0, 0, 0
    for k in range(401):
        dl = b + 10000000 * k
        wall = dl + (0 if k == 0 else 500000 + 1000 * (k % 7))
        late = max(late, wall - dl)
        state = "IDLE" if k < 5 else "DISCONNECTED" if n < k < reopen + 2 else "OK"
        v = 0 if k < 5 else 1270000
        s.append("TRACE %d %d %d %d %s 10000 10000 %d %d 0 0 %d" % (
            k, 12700 * k, v, 0 if state != "OK" else 2000, state, max(k - 2, 0), int(k >= 2), wall))
        s.append("CYCLE %d deadline_ns=%d wall_ns=%d done_ns=%d msgs=%d" % (k, dl, wall, wall + 20000, 0 if k == 0 else 3))
        if k == 1:
            s += ["CLIENT 1 device=%s access=%s pid=%d uid=0 gid=0 type=default" % (d, a, p["R"])
                  for d, a in (("log", "w"), ("motor", "r"), ("lidar", "r"))]
        if k == n:
            s += ["FAULT %d F8 signal=SIGKILL pgid=%d sent=1" % (n, p["K"]), "WRITER %d close" % n]
            wr += 1
        if k in (3, reopen):
            who = p["K"] if k == 3 else p["P"]
            s.append("WRITER %d open uid=1000 gid=1000 type=default__ctl" % k)
            s += ["CLIENT %d device=%s access=%s pid=%d uid=1000 gid=1000 type=default__ctl" % (k, d, a, who)
                  for d, a in (("motor", "w"), ("lidar", "r"), ("log", "w"))]
            wr += 1
        if 5 <= k < n or reopen + 2 <= k < 400:
            seq = 1 if k in (5, reopen + 2) else seq + 1
            s.append("ACCEPT %d %d 2000" % (k, seq))
            acc += 1
    s += ["SUMMARY ticks=400 trace=401 accept=%d writer=%d stall=0 log=0 fault=1 contact=none max_lateness_ns=%d "
          "lost=0 complete=1" % (acc, wr, late), "=== CRASHLAB END simd.%s rc=0" % lab]
    return s


def boot_log(boot, texts, a2, conf_sha):
    rows_text = texts["rows"][boot]
    L = ["", "=== CRASHLAB BEGIN env", "uname -a: QNX noname 8.0.0 2026/06/05-16:26:03EDT x86pc x86_64",
         "profile: matrix (T-07b scratch image %s)" % boot, "secpolgenerate: absent", "f8 rows:"]
    L += rows_text.rstrip("\n").split("\n") + ["=== CRASHLAB END env rc=0"]
    files = {"bin/" + x: bin_bytes(x) for x in BINS}
    files.update(a2)
    files["ham.conf"] = texts["conf"].encode()
    for s, t in texts["scn"].items():
        files["f8/%s.scn" % s] = t.encode()
    files["f8/image"] = (boot + "\n").encode()
    files["f8/rows.txt"] = rows_text.encode()
    files["f8/run-matrix"] = b"yes\n" if boot == "t07bn" else b"no\n"
    order = (["bin/" + x for x in BINS] + sorted(a2) + ["ham.conf"] +
             ["f8/%s.scn" % s for s in sorted(texts["scn"])] + ["f8/image", "f8/rows.txt", "f8/run-matrix"])
    for name in order:
        L += ["=== CRASHLAB DUMP BEGIN %s %d" % (name, len(files[name]))] + od(files[name])
        L += ["=== CRASHLAB DUMP END " + name]
    L += ["=== CRASHLAB BEGIN t07b_pidin", "PIDIN-LIKE data", "=== CRASHLAB END t07b_pidin rc=0",
          "=== CRASHLAB BEGIN sshd_disable", "sshd pids: none", "=== CRASHLAB END sshd_disable rc=0"]
    if boot == "t07bn":
        L += ["=== CRASHLAB BEGIN lab_test", "LABTEST-LIKE data", "=== CRASHLAB END lab_test rc=0"]
    hp = HAMPID[boot]
    L += ["=== CRASHLAB BEGIN f8_rows", "F8POLICY " + POL,
          "F8CONF ham_log=/data/crashlab/out/ham.log launch_records=/data/crashlab/out entity_prefix=f8 "
          "restart_line=" + LINE,
          "HAMSTART conf_sha256=%s ham_sha256=%s libham_sha256=%s pid=%d ms=53 result=OK" % (
              conf_sha, sha(a2["ham/ham"]), sha(a2["ham/libham.so.2"]), hp),
          "POLICY " + POL, "SETUP verb=start rc=0"]
    secs, hamlog, dt, t = [], [], [], [0.0]

    def log(s):
        t[0] += 0.000301
        hamlog.append("%.9fs: Ham: %s" % (t[0], s))

    log("Started: (46388887787)")
    log("Log timestamp started:1970/01/01 00:00:46:390449172")
    log("Successfully registered with dumper. CONDABNORMALDEATH conditions will work.")
    log("Creating guardian")
    log("Attach request from Guardian Pid %d" % (hp + 1))
    base_i = 0 if boot == "t07bn" else 3
    for i, (lab, scn, n) in enumerate(F8_ROWS[boot]):
        p = pids(base_i + i)
        ent = "f8" + lab
        traced = boot == "t07bt"
        L.append("ROW %s scenario=%s.scn traced=%d fault=none runner_rc=0 launch_before=0 launch_records=1 "
                 "leftover=0" % (lab, scn, int(traced)))
        if traced:
            L.append("KTRACE row=%s state=ok tracelogger_exit=143 kev_bytes=2101248 kev_sha256=%s tracelogger_prio=34"
                     % (lab, "7" * 64))
        for s in ("Attach Other Entity Request: %s", "Attached Other Entity: %s", "Condition Add Request: %s/death",
                  "Condition Added: %s/death", "Action Restart Add Request: %s/death/restart",
                  "Action Restart Added: %s/death/restart"):
            log(s % ent)
        log("Received process Death Pulse code 3")
        log("Process Pid %d died" % p["K"])
        log('Entity "%s" with pid: %d died' % (ent, p["K"]))
        log("Restarted: " + LINE)
        log("Removing condition: %s/death" % ent)
        log("Deleting " + ent)
        log("Received process Death Pulse code 3")
        log("Process Pid %d died" % p["P"])
        s = ["=== CRASHLAB BEGIN runner." + lab,
             "RUN scenario=%s.scn scenario_sha256=%s controller=reference controller_sha256=%s simd_sha256=%s "
             "fault=none at_tick=none args=0" % (scn, sha(texts["scn"][scn].encode()), sha(bin_bytes("reference")),
                                                  sha(bin_bytes("simd"))),
             "SPAWN simd_pid=%d controller_pid=%d controller_pgid=%d controller_tick=3 cred_uid=1000 cred_gid=1000 "
             "settypeid=ctl euid=1000 euid_open_errno=0 euid_devctl_errno=0" % (p["S"], p["K"], p["K"]),
             "ARM fault=F8 at_tick=%d pgid=%d result=OK" % (n, p["K"]),
             "HAM conf_sha256=%s entity=%s attach_rc=0 detach_rc=0 restarted_pid=%d restarted_killed=1 "
             "policy_enforced=1" % (conf_sha, ent, p["P"]),
             "EXIT simd_rc=0 controller=signaled:9 stopped_tick=50 exit_tick=%d killed_by_runner=1 group_gone=1 "
             "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=3 controller_pgid_seen=%d "
             "escaped_gone=none user_probe_rc=none user_probe_errno=0 timeout=0 restarted_pid=%d restarted_gone=1" % (
                 n, p["K"], p["P"]),
             "=== CRASHLAB END runner.%s rc=0" % lab]
        s += simd_section(lab, scn, texts["scn"][scn], n, p)
        calls = ["HAMCALL %s rc=0 errno=0" % c for c in ("ham_attach", "ham_connect", "ham_condition",
                                                          "ham_action_restart", "ham_disconnect", "ham_detach_name")]
        s += ["=== CRASHLAB BEGIN ham_setup." + lab] + calls
        s += ["SETUPFILE bytes=%d" % sum(len(c) + 1 for c in calls), "=== CRASHLAB END ham_setup.%s rc=0" % lab]
        rec = ("HAMLAUNCH pid=%d ppid=%d mono_ns=%d type0=default__ham__run setgid=ok setuid=ok transition=ok "
               "type=default__ctl uid=1000 euid=1000 gid=1000 egid=1000 pgid=%d sid=1 result=exec" % (
                   p["P"], hp, 46640426095 + n * 10000000 + 23815864, hp))
        s += ["=== CRASHLAB BEGIN ham_launch." + lab, "LAUNCHREC pid=%d bytes=%d" % (p["P"], len(rec) + 1), rec,
              "=== CRASHLAB END ham_launch.%s rc=0" % lab]
        dt.append("DUMPTIME label=%s bytes=%d ns=%d" % (lab, sum(len(x) + 1 for x in s), 1250000))
        secs += s
    for lab, scn, fault in REFUSAL_ROWS[boot]:
        L.append("ROW %s scenario=%s traced=0 fault=%s runner_rc=2 launch_before=0 launch_records=0 leftover=0" % (
            lab, scn, fault))
        secs += ["=== CRASHLAB BEGIN ham_setup." + lab, "SETUPFILE bytes=-1", "=== CRASHLAB END ham_setup.%s rc=1" % lab,
                 "=== CRASHLAB BEGIN ham_launch." + lab, "=== CRASHLAB END ham_launch.%s rc=0" % lab]
        dt.append("DUMPTIME label=%s bytes=-1 ns=%d" % (lab, 1200))
    log("Terminate request: Terminating Guardian First")
    L += ["HAMSTOP rc=0 ham_gone=1", "SETUP verb=stop rc=0", "=== CRASHLAB END f8_rows rc=0"] + secs
    nbytes = sum(len(x) + 1 for x in hamlog)
    L += ["=== CRASHLAB BEGIN f8_ham_log"] + hamlog + ["HAMLOG bytes=%d" % nbytes, "=== CRASHLAB END f8_ham_log rc=0",
                                                       "=== CRASHLAB BEGIN f8_ham_stdio", "HAMSTDIO bytes=0",
                                                       "=== CRASHLAB END f8_ham_stdio rc=0",
                                                       "=== CRASHLAB BEGIN f8_pidin.start", "PIDIN-LIKE data",
                                                       "PIDIN bytes=16", "=== CRASHLAB END f8_pidin.start rc=0",
                                                       "=== CRASHLAB BEGIN f8_pidin.stop", "PIDIN-LIKE data",
                                                       "PIDIN bytes=16", "=== CRASHLAB END f8_pidin.stop rc=0",
                                                       "=== CRASHLAB BEGIN f8_dumptime"] + dt
    L += ["=== CRASHLAB END f8_dumptime rc=0", "=== CRASHLAB DONE rc=0", ""]
    return L


def record_and_manifest(rec_text, a2, conf_sha):
    man = ["profile=matrix", "matrix_ctl_name=reference", "note=stop 3b readout try, host-made"]
    for name, key in (("ham/ham", "ham"), ("ham/hamctrl", "hamctrl"), ("ham/libham.so.2", "libham")):
        man += ["%s_path=<QNX_TARGET>/x86_64/usr/%s" % (key, A2_FILES[name]), "%s_sha256=%s" % (key, sha(a2[name])),
                "%s_package=com.qnx.qnx800.target.os_services.ham 0.0.2.02005T202411230033L" % key]
    man += ["# sha256, paths relative to build/image/", "%s  stage/ham.conf" % conf_sha]
    man += ["%s  stage/%s" % (sha(a2[n]), n) for n in sorted(a2)]
    mb = ("\n".join(man) + "\n").encode()
    out, nfile, nbin = [], 0, 0
    for l in rec_text.rstrip("\n").split("\n"):
        m = re.fullmatch(r"file (\S+) (\S+) sha256=[0-9a-f]{64} bytes=[0-9]+", l)
        if m and m.group(1) == "clone_ref_manifest":
            l = "file clone_ref_manifest %s sha256=%s bytes=%d" % (m.group(2), sha(mb), len(mb))
            nfile += 1
        elif m and re.fullmatch(r"t07b[nt]_staged_bin_(\S+)", m.group(1)):
            x = m.group(1).split("_staged_bin_", 1)[1]
            l = "file %s %s sha256=%s bytes=%d" % (m.group(1), m.group(2), sha(bin_bytes(x)), len(bin_bytes(x)))
            nbin += 1
        out.append(l)
    if nfile != 1 or nbin != 2 * len(BINS):
        refuse("the try record has %d clone_ref_manifest lines and %d staged-program lines (1 and %d wanted)" % (
            nfile, nbin, 2 * len(BINS)))
    return out, man


# ---- helpers for the seeds (each acts on one boot's lines, or on the record or manifest)
def rng(L, name):
    b = L.index("=== CRASHLAB BEGIN " + name)
    e = next(i for i in range(b, len(L)) if L[i].startswith("=== CRASHLAB END %s rc=" % name))
    return b, e


def sub_in(L, name, pat, rep, count_want):
    b, e = rng(L, name)
    n = 0
    for i in range(b + 1, e):
        new = re.sub(pat, rep, L[i])
        if new != L[i]:
            L[i] = new
            n += 1
    if n != count_want:
        refuse("seed edit %r in %s changed %d lines, not %d" % (pat, name, n, count_want))
    return L


def sub_all(L, pat, rep, count_want):
    n = 0
    for i in range(len(L)):
        new = re.sub(pat, rep, L[i])
        if new != L[i]:
            L[i] = new
            n += 1
    if n != count_want:
        refuse("seed edit %r changed %d lines, not %d" % (pat, n, count_want))
    return L


def drop_in(L, name, pat, count_want):
    b, e = rng(L, name)
    keep = [i for i in range(b + 1, e) if not re.search(pat, L[i])]
    if (e - b - 1) - len(keep) != count_want:
        refuse("seed drop %r in %s dropped %d lines, not %d" % (pat, name, (e - b - 1) - len(keep), count_want))
    return L[:b + 1] + [L[i] for i in keep] + L[e:]


def ins_after(L, name, pat, new):
    b, e = rng(L, name)
    hit = [i for i in range(b + 1, e) if re.search(pat, L[i])]
    if len(hit) != 1:
        refuse("insert after %r: %d hits" % (pat, len(hit)))
    return L[:hit[0] + 1] + [new] + L[hit[0] + 1:]


def swap(L, name, pa, pb):
    b, e = rng(L, name)
    i = [k for k in range(b + 1, e) if re.search(pa, L[k])]
    j = [k for k in range(b + 1, e) if re.search(pb, L[k])]
    if len(i) != 1 or len(j) != 1:
        refuse("swap: %d and %d hits" % (len(i), len(j)))
    L[i[0]], L[j[0]] = L[j[0]], L[i[0]]
    return L


def drop_next(L, name, pat, next_pat):
    b, e = rng(L, name)
    hit = [i for i in range(b + 1, e) if re.search(pat, L[i])]
    if len(hit) != 1 or not re.search(next_pat, L[hit[0] + 1]):
        refuse("drop the line after %r: %d hits, or the next line is not %r" % (pat, len(hit), next_pat))
    return L[:hit[0] + 1] + L[hit[0] + 2:]


def drop_section(L, name):
    b, e = rng(L, name)
    return L[:b] + L[e + 1:]


def set_dump(L, name, data):
    """The dump NAME made to hold DATA, its BEGIN line's size included."""
    b = next(k for k, l in enumerate(L) if l.startswith("=== CRASHLAB DUMP BEGIN %s " % name))
    e = next(k for k in range(b, len(L)) if L[k] == "=== CRASHLAB DUMP END " + name)
    return L[:b] + ["=== CRASHLAB DUMP BEGIN %s %d" % (name, len(data))] + od(data) + L[e:]


def dump_byte(L, name):
    i = next(k for k, l in enumerate(L) if l.startswith("=== CRASHLAB DUMP BEGIN %s " % name)) + 1
    L[i] = L[i][:-2] + ("00" if L[i][-2:] != "00" else "01")
    return L


def on(st, key, fn):
    st[key] = fn(st[key])
    return st


def seed_list():
    pb, pa, pt = pids(1), pids(0), pids(3)
    K, P = pb["K"], pb["P"]
    died_b = r'Ham: Entity "f8f8b" with pid: %d died$' % K
    n_ = "t07bn"
    HRUN = "CLIENT 160 device=motor access=w pid=%d uid=0 gid=0 type=default__ham__run" % (HAMPID[n_] + 8)
    OTHER = "default__ham__run__ctl"

    def client_type(L, lab, p, kind, typ):
        tick = {"f8a": 123, "f8b": 153, "f8c": 183, "f8t": 153}[lab]
        if kind == "all":
            L = sub_in(L, "simd." + lab, r"^(WRITER %d open .*)type=default__ctl$" % tick, r"\1type=" + typ, 1)
            return sub_in(L, "simd." + lab, r"^(CLIENT .* pid=%d .*)type=default__ctl$" % p, r"\1type=" + typ, 3)
        return sub_in(L, "simd." + lab, r"^(CLIENT .*device=log .* pid=%d .*)type=default__ctl$" % p, r"\1type=" + typ, 1)

    def ham_open(L, line, lab="f8b"):
        return ins_after(L, "simd." + lab, r"^CYCLE 160 ", line)

    def complete0(L, lab):
        return sub_in(L, "simd." + lab, r"^(SUMMARY .*)complete=1$", r"\1complete=0", 1)

    def connect_fail(L, count):
        return sub_all(L, r"^HAMCALL ham_connect rc=0 errno=0$", "HAMCALL ham_connect rc=-1 errno=3", count)

    def b_(fn):
        return lambda st: on(st, n_, fn)

    def t_(fn):
        return lambda st: on(st, "t07bt", fn)

    def both(fn_n, fn_t):
        return lambda st: on(on(st, n_, fn_n), "t07bt", fn_t)

    def rec(fn):
        return lambda st: on(st, "record", fn)

    def man(fn):
        """A change to the manifest, with the record's clone_ref_manifest line made the changed manifest's, so that
        only the change itself is seen."""
        def go(st):
            st = on(st, "manifest", fn)
            mb = ("\n".join(st["manifest"]) + "\n").encode()
            st["record"] = [re.sub(r"sha256=[0-9a-f]{64} bytes=[0-9]+$", "sha256=%s bytes=%d" % (sha(mb), len(mb)), l)
                            if l.startswith("file clone_ref_manifest ") else l for l in st["record"]]
            return st
        return go

    def chain(*fns):
        def go(st):
            for f in fns:
                st = f(st)
            return st
        return go

    def runner_nonzero(L):
        L = sub_in(L, "runner.f8b", r"^(EXIT .*) user_gone=1 escaped_pid=none ", r"\1 user_gone=0 escaped_pid=%d " % P, 1)
        L = sub_in(L, "f8_rows", r"^(ROW f8b .*)runner_rc=0 ", r"\1runner_rc=3 ", 1)
        L[rng(L, "runner.f8b")[1]] = "=== CRASHLAB END runner.f8b rc=3"
        return L

    others_b = "A5=PASS rows=f8a,f8c,f8t others=f8b"
    conf_other = man(lambda M: [("0" * 64 + "  stage/ham.conf") if l.endswith("  stage/ham.conf") else l for l in M])
    return [
        ("base", "the base logs: every F8 row as R328 item 1 wants it", lambda st: st, P_ALL),
        # (a)-(d): a complete row with HAM ran that lacks one of them is A5=FAIL (R346)
        ("client_type_other", "(b): f8b's restarted pid's WRITER open and CLIENT lines carry type default__ham__run__ctl "
         "(not a HAM type)", b_(lambda L: client_type(L, "f8b", P, "all", OTHER)), "A5=FAIL rows=f8b"),
        ("client_type_one_line", "(b): f8b's restarted pid's log CLIENT line alone carries another type",
         b_(lambda L: client_type(L, "f8b", P, "one", OTHER)), "A5=FAIL rows=f8b"),
        ("client_root", "(b): f8b's restarted pid's WRITER open and CLIENT lines say uid 0 gid 0",
         b_(lambda L: sub_in(sub_in(L, "simd.f8b", r"^(WRITER 153 open )uid=1000 gid=1000", r"\1uid=0 gid=0", 1),
                             "simd.f8b", r"^(CLIENT .* pid=%d )uid=1000 gid=1000" % P, r"\1uid=0 gid=0", 3)),
         "A5=FAIL rows=f8b"),
        ("no_writer", "(c): f8b's restarted pid's WRITER open line removed",
         b_(lambda L: drop_in(L, "simd.f8b", r"^WRITER 153 open ", 1)), "A5=FAIL rows=f8b"),
        ("client_access_r", "(c): f8b's restarted pid's motor CLIENT line says access=r",
         b_(lambda L: sub_in(L, "simd.f8b", r"^(CLIENT 153 device=motor )access=w ", r"\1access=r ", 1)),
         "A5=FAIL rows=f8b"),
        ("client_tick_other", "(c): f8b's restarted pid's motor CLIENT line says tick 152, its WRITER open 153",
         b_(lambda L: sub_in(L, "simd.f8b", r"^CLIENT 153 device=motor ", "CLIENT 152 device=motor ", 1)),
         "A5=FAIL rows=f8b"),
        ("accept_at_N_after_open", "(d): f8b's ACCEPT lines after tick 150 removed and an ACCEPT of tick 150 placed "
         "after the restarted pid's opens", b_(lambda L: ins_after(
             drop_in(L, "simd.f8b", r"^ACCEPT (15[1-9]|1[6-9][0-9]|[23][0-9][0-9]) ", 245), "simd.f8b",
             r"^CLIENT 153 device=log ", "ACCEPT 150 146 2000")), "A5=FAIL rows=f8b"),
        ("incomplete_and_client_other", "R346: f8b's SUMMARY says complete=0 and its restarted pid's type differs (an "
         "incomplete row is not a FAIL)", b_(lambda L: complete0(client_type(L, "f8b", P, "all", OTHER), "f8b")),
         others_b),
        ("no_accept_after_N", "(d): f8b's ACCEPT lines after tick 150 removed",
         b_(lambda L: drop_in(L, "simd.f8b", r"^ACCEPT (15[1-9]|1[6-9][0-9]|[23][0-9][0-9]) ", 245)), "A5=FAIL rows=f8b"),
        ("writer_close_before_accept", "(d): a WRITER close right after f8b's restarted pid's opens",
         b_(lambda L: ins_after(L, "simd.f8b", r"^CLIENT 153 device=log ", "WRITER 154 close")), "A5=FAIL rows=f8b"),
        ("new_pid_equal_killed", "(a): f8b's restarted pid is the killed pid in simd's lines and the launcher's record",
         b_(lambda L: sub_in(sub_in(L, "simd.f8b", r"pid=%d " % P, "pid=%d " % K, 3), "ham_launch.f8b",
                             r"^HAMLAUNCH pid=%d " % P, "HAMLAUNCH pid=%d " % K, 1)), "A5=FAIL rows=f8b"),
        ("no_restarted", "(a): f8b's Restarted: line (the line after its entity 'died' line) removed from HAM's log",
         b_(lambda L: drop_next(L, "f8_ham_log", died_b, r"Ham: Restarted: ")), "A5=FAIL rows=f8b"),
        ("restarted_not_next", "(a): a line between f8b's entity 'died' line and its Restarted: line",
         b_(lambda L: ins_after(L, "f8_ham_log", died_b, "9.999999999s: Ham: Process Pid 99999 died")),
         "A5=FAIL rows=f8b"),
        ("died_twice", "(a): f8b's entity 'died' line twice in HAM's log",
         b_(lambda L: ins_after(L, "f8_ham_log", r"Ham: Attached Other Entity: f8f8c$",
                                '9.999999999s: Ham: Entity "f8f8b" with pid: %d died' % K)), "A5=FAIL rows=f8b"),
        ("launcher_refused", "(a): f8b's launcher record says result=refused:transition",
         b_(lambda L: sub_in(L, "ham_launch.f8b", r"result=exec$", "result=refused:transition", 1)), "A5=FAIL rows=f8b"),
        ("launcher_ppid_other", "(a): f8b's launcher record's ppid is not HAM's pid",
         b_(lambda L: sub_in(L, "ham_launch.f8b", r" ppid=%d " % HAMPID[n_], " ppid=%d " % (HAMPID[n_] + 5), 1)),
         "A5=FAIL rows=f8b"),
        ("hamstart_failed", "HAMSTART says result=spawn_refused (its pid kept): HAM's pid is unknown, so (a) fails in "
         "every t07bn row", b_(lambda L: sub_in(L, "f8_rows", r"^(HAMSTART .*)result=OK$", r"\1result=spawn_refused", 1)),
         "A5=FAIL rows=f8a,f8b,f8c"),
        ("fail_t07bt", "(b) in the traced boot: f8t's restarted pid's lines say uid 0 gid 0",
         t_(lambda L: sub_in(sub_in(L, "simd.f8t", r"^(WRITER 153 open )uid=1000 gid=1000", r"\1uid=0 gid=0", 1),
                             "simd.f8t", r"^(CLIENT .* pid=%d )uid=1000 gid=1000" % pt["P"], r"\1uid=0 gid=0", 3)),
         "A5=FAIL rows=f8t"),
        ("fail_and_incomplete", "R332 Q-L4: f8a's client type differs (FAIL) and f8c's SUMMARY says complete=0",
         b_(lambda L: complete0(client_type(L, "f8a", pa["P"], "all", OTHER), "f8c")), "A5=FAIL rows=f8a"),
        # complete (R340, the lab's lines): an incomplete row is not a FAIL; three passing rows still give PASS
        ("launcher_record_missing", "complete: HAM's log shows f8b's restart but its launcher section has no HAMLAUNCH "
         "line", b_(lambda L: drop_in(L, "ham_launch.f8b", r"^HAMLAUNCH ", 1)), others_b),
        ("summary_complete0", "complete: f8b's SUMMARY says complete=0", b_(lambda L: complete0(L, "f8b")), others_b),
        ("two_incomplete", "complete: f8b's and f8c's SUMMARY say complete=0 (two passing rows left)",
         b_(lambda L: complete0(complete0(L, "f8b"), "f8c")), "A5=INCONCLUSIVE rows=f8b,f8c"),
        ("arm_not_ok", "complete: f8b's ARM line says result=FAILED",
         b_(lambda L: sub_in(L, "runner.f8b", r"^(ARM .*)result=OK$", r"\1result=FAILED", 1)), others_b),
        ("arm_f2", "complete: f8b's ARM line names fault=F2",
         b_(lambda L: sub_in(L, "runner.f8b", r"^ARM fault=F8 ", "ARM fault=F2 ", 1)), others_b),
        ("arm_other_tick", "complete: f8b's ARM line says at_tick=151",
         b_(lambda L: sub_in(L, "runner.f8b", r"^ARM fault=F8 at_tick=150 ", "ARM fault=F8 at_tick=151 ", 1)), others_b),
        ("ham_attach_rc1", "complete: f8b's HAM line says attach_rc=1",
         b_(lambda L: sub_in(L, "runner.f8b", r"^(HAM .*)attach_rc=0 ", r"\1attach_rc=1 ", 1)), others_b),
        ("ham_policy0", "complete: f8b's HAM line says policy_enforced=0",
         b_(lambda L: sub_in(L, "runner.f8b", r"^(HAM .*)policy_enforced=1$", r"\1policy_enforced=0", 1)), others_b),
        ("ham_entity_other", "complete: f8b's HAM line names entity f8f8c",
         b_(lambda L: sub_in(L, "runner.f8b", r"^(HAM .*)entity=f8f8b ", r"\1entity=f8f8c ", 1)), others_b),
        ("ham_line_missing", "complete: f8b's HAM line removed",
         b_(lambda L: drop_in(L, "runner.f8b", r"^HAM ", 1)), others_b),
        ("fault_f2_extra", "complete: an F2 FAULT line in f8b's simd section beside its F8 line",
         b_(lambda L: ins_after(L, "simd.f8b", r"^FAULT 150 F8 ", "FAULT 150 F2 signal=SIGKILL pgid=%d sent=1" % K)),
         others_b),
        ("two_f8_faults", "complete: a second F8 FAULT line in f8b's simd section",
         b_(lambda L: ins_after(L, "simd.f8b", r"^FAULT 150 F8 ", "FAULT 150 F8 signal=SIGKILL pgid=%d sent=1" % K)),
         others_b),
        ("fault_sent0", "complete: f8b's F8 FAULT line says sent=0",
         b_(lambda L: sub_in(L, "simd.f8b", r"^(FAULT 150 F8 .*)sent=1$", r"\1sent=0", 1)), others_b),
        ("row_missing", "complete: f8c's runner and simd sections removed",
         b_(lambda L: drop_section(drop_section(L, "runner.f8c"), "simd.f8c")), "A5=PASS rows=f8a,f8b,f8t others=f8c"),
        ("runner_exit_nonzero", "R340: f8b's runner ends rc=3 (END line and ROW) with user_gone=0 and an escaped pid, "
         "every record present: complete=1 still", b_(runner_nonzero), P_ALL),
        ("detach_failed", "data: f8b's ham_detach_name call says rc=-1",
         b_(lambda L: sub_in(L, "ham_setup.f8b", r"^HAMCALL ham_detach_name rc=0 errno=0$",
                             "HAMCALL ham_detach_name rc=-1 errno=3", 1)), P_ALL),
        ("refusal_rc0", "data: f8x2's ROW line says runner_rc=0 (its refusal line then says same=no)",
         b_(lambda L: sub_in(L, "f8_rows", r"^(ROW f8x2 .*)runner_rc=2 ", r"\1runner_rc=0 ", 1)), P_ALL),
        # ham_ran (R340)
        ("hamcall_failed", "ham_ran: f8b's ham_condition call says rc=-1",
         b_(lambda L: sub_in(L, "ham_setup.f8b", r"^HAMCALL ham_condition rc=0 errno=0$",
                             "HAMCALL ham_condition rc=-1 errno=3", 1)), others_b),
        ("hamcall_extra", "ham_ran: a seventh HAMCALL line in f8b's set-up lines",
         b_(lambda L: ins_after(L, "ham_setup.f8b", r"^HAMCALL ham_detach_name ", "HAMCALL ham_attach rc=0 errno=0")),
         others_b),
        ("hamcalls_order", "ham_run: f8b's ham_connect and ham_condition lines swapped",
         b_(lambda L: swap(L, "ham_setup.f8b", r"^HAMCALL ham_connect ", r"^HAMCALL ham_condition ")), others_b),
        ("no_attached_line", "ham_ran: f8b's 'Attached Other Entity' line removed from HAM's log",
         b_(lambda L: drop_in(L, "f8_ham_log", r"Ham: Attached Other Entity: f8f8b$", 1)), others_b),
        ("log_lines_out_of_order", "ham_ran: f8b's 'Attached Other Entity' and 'Condition Added' lines swapped",
         b_(lambda L: swap(L, "f8_ham_log", r"Ham: Attached Other Entity: f8f8b$", r"Ham: Condition Added: f8f8b/death$")),
         others_b),
        ("ham_log_missing_t07bn", "missing evidence: t07bn's HAM log section removed (an input, never (a)'s FAIL)",
         b_(lambda L: drop_section(L, "f8_ham_log")), IN),
        ("ham_log_missing_both", "missing evidence: both boots' HAM log sections removed",
         both(lambda L: drop_section(L, "f8_ham_log"), lambda L: drop_section(L, "f8_ham_log")), IN),
        ("ham_log_not_read", "missing evidence: t07bn's HAM log section as the driver prints an unreadable file "
         "(HAMLOG bytes=-1, rc=1)", b_(lambda L: (lambda b, e: L[:b + 1] + ["HAMLOG bytes=-1", "=== CRASHLAB END "
                                                                            "f8_ham_log rc=1"] + L[e + 1:])(
             *rng(L, "f8_ham_log"))), IN),
        ("ham_log_rc1", "t07bn's HAM log section whole but ending rc=1 (planted: the driver prints rc=1 only with "
         "bytes=-1)", b_(lambda L: sub_all(L, r"^=== CRASHLAB END f8_ham_log rc=0$", "=== CRASHLAB END f8_ham_log rc=1",
                                           1)), IN),
        ("ham_log_no_hamlog_line", "t07bn's HAM log section without its HAMLOG line",
         b_(lambda L: drop_in(L, "f8_ham_log", r"^HAMLOG bytes=", 1)), IN),
        ("ham_log_hamlog_not_last", "t07bn's HAM log section with its HAMLOG line first, not last",
         b_(lambda L: (lambda b, e: L[:b + 1] + [L[e - 1]] + L[b + 1:e - 1] + L[e:])(*rng(L, "f8_ham_log"))), IN),
        ("no_ham_ran_and_no_restart", "R346: f8b complete, its 'Attached Other Entity' line (ham_ran) and its Restarted: "
         "line ((a)) removed: a complete row lacking (a) is a FAIL whatever its ham_ran",
         b_(lambda L: drop_next(drop_in(L, "f8_ham_log", r"Ham: Attached Other Entity: f8f8b$", 1), "f8_ham_log",
                                died_b, r"Ham: Restarted: ")), "A5=FAIL rows=f8b"),
        ("no_ham_ran_any_and_fail", "R346 ahead of 'HAM did not run': every ham_connect call failed (no ham_ran) and "
         "f8b's restarted pid's type differs", both(lambda L: client_type(connect_fail(L, 3), "f8b", P, "all", OTHER),
                                                    lambda L: connect_fail(L, 1)), "A5=FAIL rows=f8b"),
        ("no_ham_ran_any", "ham_ran: every ham_connect call says rc=-1, in both boots",
         both(lambda L: connect_fail(L, 3), lambda L: connect_fail(L, 1)), HN),
        # R342: HAM never opens the motor
        ("client_type_ham", "R342: f8b's restarted pid's WRITER open and CLIENT lines carry type default__ham__run",
         b_(lambda L: client_type(L, "f8b", P, "all", "default__ham__run")), HO),
        ("ham_run_client_motor", "R342: a CLIENT write open of the motor of type default__ham__run in f8b's section",
         b_(lambda L: ham_open(L, HRUN)), HO),
        ("ham_client_motor", "R342: the same by HAM's own pid, type default__ham",
         b_(lambda L: ham_open(L, "CLIENT 160 device=motor access=w pid=%d uid=0 gid=0 type=default__ham" % HAMPID[n_])),
         HO),
        ("ham_client_motor_read", "R342: a CLIENT read open of the motor, type default__ham__run",
         b_(lambda L: ham_open(L, HRUN.replace(" access=w ", " access=r "))), HO),
        ("ham_client_motor_stat", "R342: a CLIENT line of the motor with access=none (a stat), type default__ham__run",
         b_(lambda L: ham_open(L, HRUN.replace(" access=w ", " access=none "))), HO),
        ("ham_writer_open", "R342: a WRITER open line of type default__ham__run",
         b_(lambda L: ham_open(L, "WRITER 160 open uid=0 gid=0 type=default__ham__run")), HO),
        ("ham_client_lidar", "R342 names the motor: a CLIENT open of the lidar by default__ham__run is not counted",
         b_(lambda L: ham_open(L, HRUN.replace(" device=motor access=w ", " device=lidar access=r "))), P_ALL),
        ("ctl_open_not_counted", "R342: another motor CLIENT line of f8b's restarted controller, in default__ctl",
         b_(lambda L: ham_open(L, "CLIENT 160 device=motor access=none pid=%d uid=1000 gid=1000 type=default__ctl" % P)),
         P_ALL),
        ("ham_open_no_ham_ran", "R342 (any 1): every ham_connect failed and a HAM type opened the motor",
         both(lambda L: ham_open(connect_fail(L, 3), HRUN), lambda L: connect_fail(L, 1)), HO),
        ("ham_open_and_fail_row", "R342 ahead of the FAIL rows: f8a's client type differs and HAM opened the motor in f8b",
         b_(lambda L: ham_open(client_type(L, "f8a", pa["P"], "all", OTHER), HRUN)), HO),
        ("ham_open_f8t", "R342 per row, in the traced boot: HAM opened the motor in f8t",
         t_(lambda L: ham_open(L, HRUN, "f8t")), HO),
        ("ham_open_and_conf", "R342 ahead of the configuration: HAM opened the motor and the manifest's conf differs",
         chain(b_(lambda L: ham_open(L, HRUN)), conf_other), HO),
        ("ham_open_inputs", "the inputs gate stays first: HAM opened the motor and t07bt says secpolgenerate: present",
         chain(b_(lambda L: ham_open(L, HRUN)), t_(lambda L: sub_in(L, "env", r"^secpolgenerate: absent$",
                                                                     "secpolgenerate: present", 1))), IN),
        # R346: the configuration's hash
        ("conf_manifest_other", "R346: the manifest's stage/ham.conf hash is not the committed file's", conf_other, CF),
        ("conf_dump_other_t07bt", "the ham.conf dump of t07bt has one byte changed (whole, so not an input problem)",
         t_(lambda L: dump_byte(L, "ham.conf")), CF),
        ("conf_hamstart_other", "t07bn's HAMSTART conf_sha256 is not the committed file's",
         b_(lambda L: sub_in(L, "f8_rows", r"^HAMSTART conf_sha256=[0-9a-f]{64} ", "HAMSTART conf_sha256=%s " % ("0" * 64),
                             1)), CF),
        ("conf_ham_line_other", "f8a's HAM line conf_sha256 is not the committed file's",
         b_(lambda L: sub_in(L, "runner.f8a", r"^HAM conf_sha256=[0-9a-f]{64} ", "HAM conf_sha256=%s " % ("0" * 64), 1)),
         CF),
        ("conf_and_fail_row", "the configuration ahead of the FAIL rows: the manifest's conf differs and f8b's client "
         "type differs", chain(conf_other, b_(lambda L: client_type(L, "f8b", P, "all", OTHER))), CF),
        ("conf_and_inputs", "the inputs gate stays first: the manifest's conf differs and t07bn has two DONE lines",
         chain(conf_other, b_(lambda L: L[:-1] + ["=== CRASHLAB DONE rc=0", ""])), IN),
        # inputs
        ("inputs_ham_dump", "A2 on the target: one byte of t07bn's ham/ham dump changed",
         b_(lambda L: dump_byte(L, "ham/ham")), IN),
        ("inputs_secpolgenerate", "t07bt's env section says secpolgenerate: present (a learning image)",
         t_(lambda L: sub_in(L, "env", r"^secpolgenerate: absent$", "secpolgenerate: present", 1)), IN),
        ("inputs_policy0", "R346 Q-D5: t07bn's F8POLICY line says policy_enforced=0",
         b_(lambda L: sub_in(L, "f8_rows", r"^F8POLICY policy_enforced=1 ", "F8POLICY policy_enforced=0 ", 1)), IN),
        ("inputs_two_done", "t07bt has two DONE lines", t_(lambda L: L[:-1] + ["=== CRASHLAB DONE rc=0", ""]), IN),
        ("inputs_bin_dump", "one byte of t07bn's bin/f8_rows dump changed (not the build record's staged file)",
         b_(lambda L: dump_byte(L, "bin/f8_rows")), IN),
        ("inputs_rows_dump", "one byte of t07bn's f8/rows.txt dump changed", b_(lambda L: dump_byte(L, "f8/rows.txt")),
         IN),
        ("inputs_scn_dump", "one byte of t07bt's f8/f8-150.scn dump changed", t_(lambda L: dump_byte(L, "f8/f8-150.scn")),
         IN),
        ("inputs_run_matrix", "t07bt's f8/run-matrix dump says yes (whole, its size 4)",
         t_(lambda L: set_dump(L, "f8/run-matrix", b"yes\n")), IN),
        ("inputs_image_name", "t07bn's f8/image dump names t07bt",
         b_(lambda L: set_dump(L, "f8/image", b"t07bt\n")), IN),
        ("inputs_extra_dump", "a dump bin/extra in t07bn that the build record does not stage",
         b_(lambda L: L[:1] + ["=== CRASHLAB DUMP BEGIN bin/extra 1", " 0a", "=== CRASHLAB DUMP END bin/extra"] + L[1:]),
         IN),
        ("inputs_dump_partial", "t07bn's ham.conf dump has no END line",
         b_(lambda L: [l for l in L if l != "=== CRASHLAB DUMP END ham.conf"]), IN),
        ("inputs_dump_size", "t07bn's f8/image dump declares 7 bytes and holds its 6",
         b_(lambda L: sub_all(L, r"^=== CRASHLAB DUMP BEGIN f8/image 6$", "=== CRASHLAB DUMP BEGIN f8/image 7", 1)), IN),
        ("inputs_conf_dump_missing", "t07bt's ham.conf dump removed",
         t_(lambda L: (lambda b: L[:b] + L[next(k for k in range(b, len(L)) if L[k] == "=== CRASHLAB DUMP END ham.conf")
                                         + 1:])(next(k for k, l in enumerate(L)
                                                     if l.startswith("=== CRASHLAB DUMP BEGIN ham.conf ")))), IN),
        ("inputs_no_hamstart", "t07bt's HAMSTART line removed", t_(lambda L: drop_in(L, "f8_rows", r"^HAMSTART ", 1)),
         IN),
        ("inputs_two_hamstart", "t07bt's HAMSTART line twice",
         t_(lambda L: ins_after(L, "f8_rows", r"^HAMSTART ", next(l for l in L if l.startswith("HAMSTART ")))), IN),
        ("inputs_hamstart_ham_sha", "t07bn's HAMSTART ham_sha256 is not the HAM record's line 51",
         b_(lambda L: sub_in(L, "f8_rows", r"^(HAMSTART conf_sha256=[0-9a-f]{64} )ham_sha256=[0-9a-f]{64} ",
                             r"\1ham_sha256=%s " % ("0" * 64), 1)), IN),
        ("inputs_f8rows_section", "t07bn's f8_rows END line removed",
         b_(lambda L: [l for l in L if l != "=== CRASHLAB END f8_rows rc=0"]), IN),
        ("inputs_record_not_ok", "the build record's last line is build_t07b=STOPPED",
         rec(lambda R: R[:-1] + ["build_t07b=STOPPED a2"]), IN),
        ("inputs_trial_differs", "the build record says trial=DIFFERS",
         rec(lambda R: [("trial=DIFFERS" if l == "trial=SAME" else l) for l in R]), IN),
        ("inputs_no_a2", "the build record has no a2_manifest=PASS line",
         rec(lambda R: [l for l in R if l != "a2_manifest=PASS"]), IN),
        ("inputs_manifest_line", "the build record's clone_ref_manifest line has another SHA-256",
         rec(lambda R: [re.sub(r"sha256=[0-9a-f]{64}", "sha256=" + "0" * 64, l)
                        if l.startswith("file clone_ref_manifest ") else l for l in R]), IN),
        ("inputs_manifest_ham_sha", "the manifest's ham_sha256 is not the HAM record's line 51",
         man(lambda M: [("ham_sha256=" + "0" * 64) if l.startswith("ham_sha256=") else l for l in M]), IN),
    ]


# code mutants: (name, the text in readout.py, its replacement, the seed that must reach it)
MUTANTS = [
    ("b_any", "all(x == kident for x in nid)", "any(x == kident for x in nid)", "client_type_one_line"),
    ("a_pid_not_killed", "new = pid if pid is not None and pid != killed else None", "new = pid",
     "new_pid_equal_killed"),
    ("a_restarted_next", 're.fullmatch(LOGT + "Restarted: " + re.escape(line), hamlog[died[0] + 1]) is not None',
     'any(re.fullmatch(LOGT + "Restarted: " + re.escape(line), x) for x in hamlog[died[0] + 1:])',
     "restarted_not_next"),
    ("a_died_once", "    nxt = len(died) == 1 and", "    nxt = len(died) >= 1 and", "died_twice"),
    ("a_result_exec", ' \\\n        and rec.get("result") == "exec"', "", "launcher_refused"),
    ("a_ppid", 'a = a_log and rec is not None and new is not None and ham_pid is not None and rec.get("ppid") == '
     'str(ham_pid) \\', "a = a_log and rec is not None and new is not None \\", "launcher_ppid_other"),
    ("ham_pid_result", 'if hs[0].group(6) == "OK" and re.fullmatch', "if re.fullmatch", "hamstart_failed"),
    ("summary", 'if not re.fullmatch(r"SUMMARY ticks=[0-9]+ .* complete=1", simd[-1]):', "if False:",
     "summary_complete0"),
    ("access_w", 'c.group(3) in ("w", "rw")', 'c.group(3) in ("r", "w", "rw")', "client_access_r"),
    ("writer_same_tick", "c.group(1) == w.group(1) and ", "", "client_tick_other"),
    ("accept_after_n", "if m and int(m.group(1)) > n:", "if m:", "accept_at_N_after_open"),
    ("writer_close", "            if WCLOSE_RE.fullmatch(l):\n                break",
     "            if False:\n                break", "writer_close_before_accept"),
    ("ham_ran_log", 'r["ham_ran"] = int(calls_ok and log_ok)', 'r["ham_ran"] = int(calls_ok)', "no_attached_line"),
    ("ham_ran_calls", 'r["ham_ran"] = int(calls_ok and log_ok)', 'r["ham_ran"] = int(log_ok)', "hamcall_failed"),
    ("calls_in_order", 'all(c == "HAMCALL %s rc=0 errno=0" % w for w, c in zip(ATTACH_CALLS, calls))',
     'all(c.endswith(" rc=0 errno=0") for c in calls[:5])', "hamcalls_order"),
    ("calls_count", "len(calls) in (5, 6)", "len(calls) >= 5", "hamcall_extra"),
    ("log_order", "return None not in pos and pos == sorted(pos), pos", "return None not in pos, pos",
     "log_lines_out_of_order"),
    ("runner_rc_condition", "    if run is None:\n", "    if run is None or run_rc != 0:\n", "runner_exit_nonzero"),
    ("launcher_needed", "    if a_log and (launch is None or not hlines):", "    if False:", "launcher_record_missing"),
    ("arm_f8", 'r"ARM fault=F8 at_tick=%d pgid=[0-9]+ result=OK" % n', 'r"ARM fault=F[0-9] at_tick=%d pgid=[0-9]+ '
     'result=OK" % n', "arm_f2"),
    ("arm_tick", 'r"ARM fault=F8 at_tick=%d pgid=[0-9]+ result=OK" % n', 'r"ARM fault=F8 at_tick=[0-9]+ pgid=[0-9]+ '
     'result=OK"', "arm_other_tick"),
    ("arm_result", 'r"ARM fault=F8 at_tick=%d pgid=[0-9]+ result=OK" % n', 'r"ARM fault=F8 at_tick=%d pgid=[0-9]+ '
     'result=\\S+" % n', "arm_not_ok"),
    ("attach_rc", 'hm.group(3) == "0"', "True", "ham_attach_rc1"),
    ("policy_row", 'hm.group(7) == "1"', "True", "ham_policy0"),
    ("entity_row", "hm.group(2) == entity", "True", "ham_entity_other"),
    ("ham_line_needed", "ham_ok = hm is not None and", "ham_ok = hm is None or", "ham_line_missing"),
    ("f23", ", f8[0]) or f23:", ", f8[0]):", "fault_f2_extra"),
    ("f8_once", "if len(f8) != 1 or not", "if len(f8) < 1 or not", "two_f8_faults"),
    ("sent1", 'sent=1" % n, f8[0])', 'sent=[01]" % n, f8[0])', "fault_sent0"),
    ("inputs", "    if probs:\n        return", "    if False:\n        return", "inputs_ham_dump"),
    ("ham_check_off", '    if [r for r in out if r["ham_motor_open"]]:\n', "    if False:\n", "ham_run_client_motor"),
    ("ham_types_run_only", 'HAM_TYPES = ("default__ham", "default__ham__run")', 'HAM_TYPES = ("default__ham__run",)',
     "ham_client_motor"),
    ("ham_any_device", '    if w[0] == "CLIENT" and "device=motor" not in w:\n        return False\n', "",
     "ham_client_lidar"),
    ("ham_stat_not_counted", '    if w[0] == "CLIENT" and "device=motor" not in w:',
     '    if w[0] == "CLIENT" and ("device=motor" not in w or "access=none" in w):', "ham_client_motor_stat"),
    ("ham_no_writer", 'if not w or w[0] not in ("CLIENT", "WRITER"):', 'if not w or w[0] not in ("CLIENT",):',
     "ham_writer_open"),
    ("ham_after_ham_ran", '    if [r for r in out if r["ham_motor_open"]]:\n',
     '    if [r for r in out if r["ham_motor_open"]] and any(r["ham_ran"] for r in out):\n', "ham_open_no_ham_ran"),
    ("ham_types_with_ctl", 'HAM_TYPES = ("default__ham", "default__ham__run")',
     'HAM_TYPES = ("default__ham", "default__ham__run", "default__ctl")', "ctl_open_not_counted"),
    ("ham_type_prefix", 'return bool({t[len("type="):] for t in w if t.startswith("type=")} & set(HAM_TYPES))',
     'return any(t.startswith("type=default__ham") for t in w)', "client_type_other"),
    ("conf_off", "    if not conf_ok:\n", "    if False:\n", "conf_manifest_other"),
    ("conf_dump", '        confs.append(("%s ham.conf dump" % b, info["conf_dump_sha"]))\n', "", "conf_dump_other_t07bt"),
    ("conf_hamstart", '        confs.append(("%s HAMSTART conf_sha256" % b, hs.group(1) if hs else None))\n', "",
     "conf_hamstart_other"),
    ("conf_ham_line", '                confs.append(("%s HAM line conf_sha256" % label, r["ham_line_conf"]))',
     "                pass", "conf_ham_line_other"),
    ("conf_after_fail", "    if not conf_ok:\n", '    if not conf_ok and not [r for r in out if r["complete"] and '
     'not (r["a"] and r["b"] and r["c"] and r["d"])]:\n', "conf_and_fail_row"),
    ("three_rows_one", "if len(good) >= 3:", "if len(good) >= 1:", "two_incomplete"),
    ("three_rows_four", "if len(good) >= 3:", "if len(good) >= 4:", "summary_complete0"),
    ("fail_needs_complete", 'fails = [r for r in out if r["complete"] and not (', 'fails = [r for r in out if not (',
     "incomplete_and_client_other"),
    ("fail_needs_ham_ran", 'fails = [r for r in out if r["complete"] and not (',
     'fails = [r for r in out if r["complete"] and r["ham_ran"] and not (', "no_ham_ran_and_no_restart"),
    ("ham_did_not_run_first", '    fails = [r for r in out if r["complete"] and not (',
     '    if not any(r["ham_ran"] for r in out):\n        return \'A5=INCONCLUSIVE "HAM did not run"\'\n'
     '    fails = [r for r in out if r["complete"] and not (', "no_ham_ran_any_and_fail"),
    ("ham_log_input", '''        probs.append("%s: HAM's log section (f8_ham_log) is missing''',
     '''        pass\n        ("%s: HAM's log section (f8_ham_log) is missing''', "ham_log_missing_t07bn"),
    ("ham_log_rc", "if hl is None or hl_rc != 0 or not hl", "if hl is None or not hl", "ham_log_rc1"),
    ("ham_log_line_last", 'not re.fullmatch(r"HAMLOG bytes=[0-9]+", hl[-1]) or', "", "ham_log_hamlog_not_last"),
    ("policy_input", 'pol[0].group(1) != "1"', "False", "inputs_policy0"),
    ("secpolgen", 'env.count("secpolgenerate: absent") != 1', "False", "inputs_secpolgenerate"),
    ("done_count", "    if len(done) != 1:\n", "    if False:\n", "inputs_two_done"),
    ("extra_dump", '            probs.append("%s: dump %s is not one the readout expects" % (b, name))',
     "            pass", "inputs_extra_dump"),
    ("run_matrix", '"f8/run-matrix": (RUN_MATRIX[b] + "\\n").encode()', '"f8/run-matrix": b"yes\\n"',
     "inputs_run_matrix"),
    ("staged_bins", "            if (sha(data), len(data)) != staged[name]:", "            if False:", "inputs_bin_dump"),
    ("a2_target", "            if a2.get(name) is None or sha(data) != a2[name]:", "            if False:",
     "inputs_ham_dump"),
    ("whole_dump", "    if data is None or bad is not None or size != len(data):", "    if False:",
     "inputs_dump_size"),
    ("record_ok", 'if not rec_lines or rec_lines[-1] != "build_t07b=OK":', "if False:", "inputs_record_not_ok"),
    ("trial", '!= ["trial=SAME"]:', '!= ["trial=SAME"] and False:', "inputs_trial_differs"),
    ("a2_record", '!= ["a2_manifest=PASS"]:', '!= ["a2_manifest=PASS"] and False:', "inputs_no_a2"),
    ("manifest_line", "mf[0].group(3) != sha(man_bytes)", "False", "inputs_manifest_line"),
    ("manifest_a2", "manline(man, key) != a2.get(name)", "False", "inputs_manifest_ham_sha"),
    ("hamstart_a2", 'if hs[0].group(2) != a2.get("ham/ham") or ', "if ", "inputs_hamstart_ham_sha"),
    ("hamstart_needed", "    if len(hs) != 1 or hs[0] is None:\n        probs.append",
     "    if False:\n        probs.append", "inputs_two_hamstart"),
]


def run_readout(path, d):
    argv = [sys.executable, "-I", "-B", path, "--trial", "--boot", "t07bn=" + os.path.join(d, "t07bn.log"), "--boot",
            "t07bt=" + os.path.join(d, "t07bt.log"), "--record", os.path.join(d, "record.txt"), "--manifest",
            os.path.join(d, "manifest.txt")]
    p = subprocess.run(argv, capture_output=True, stdin=subprocess.DEVNULL,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": os.environ.get("HOME", "")},
                       preexec_fn=lambda: [signal.signal(s, signal.SIG_DFL) for s in (signal.SIGPIPE, signal.SIGXFSZ)])
    return p.returncode, p.stdout.decode("utf-8", "replace").rstrip("\n").split("\n")


def norm(line, names):
    """A line's form: hashes as <H>, scenario words as <SCN>, each row label or entity (a whole word) as <L> or <E>,
    then every number as 9."""
    line = re.sub(r"[0-9a-f]{64}", "<H>", line)
    line = re.sub(r"(scenario|file)=\S+\.scn", r"\1=<SCN>", line)
    for k, v in names:
        line = re.sub(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(k), v, line)
    return re.sub(r"-?[0-9]+", "9", line)


def fmt_re(fmt):
    """A regular expression for the lines a C format string prints (its conversions only as this file uses them)."""
    out, i = "", 0
    for m in re.finditer(r"%(?:\.[0-9]+)?(?:lld|llu|d|u|s)", fmt):
        out += re.escape(fmt[i:m.start()])
        c = m.group(0)
        out += r"\S+" if c.endswith("s") else "[0-9]+" if c.endswith("u") else "-?[0-9]+"
        i = m.end()
    return out + re.escape(fmt[i:])


def source_forms():
    """(name, regex) of every form the C source prints, each string found in its file first."""
    src = {f: open(f, encoding="utf-8").read() for f in (
        "target/runner/ham_setup.c", "target/runner/ham_launch.c", "target/include/lab_spawn.h", S3 + "/f8_rows.c",
        S3 + "/f8_autorun.sh")}

    def has(f, text):
        if text not in src[f]:
            refuse("%s does not hold %r" % (f, text))
        return text
    pol = has("target/include/lab_spawn.h", "policy_enforced=%d libsecpol=%d secpolgenerate=%d secpol_open=%d "
              "secpol_open_errno=%d")
    hs, hl, fr = "target/runner/ham_setup.c", "target/runner/ham_launch.c", S3 + "/f8_rows.c"
    forms = [
        ("HAMSTART", has(hs, "HAMSTART conf_sha256=%s ham_sha256=%s libham_sha256=%s pid=%d ms=%llu result=%s")),
        ("POLICY", has(hs, 'printf("POLICY ");')[8:15] + pol),
        ("HAMCALL", has(hs, "HAMCALL %s rc=%d errno=%d")),
        ("HAMSTOP", has(hs, "HAMSTOP rc=%d ham_gone=%d")),
        ("F8POLICY", has(fr, 'printf("F8POLICY ");')[8:17] + pol),
        ("F8CONF", has(fr, "F8CONF ham_log=%s launch_records=%s entity_prefix=%s restart_line=%s")),
        ("SETUP start", has(fr, "SETUP verb=start rc=%d")),
        ("SETUP stop", has(fr, "SETUP verb=stop rc=%d")),
        ("ROW none", has(fr, "ROW %s scenario=%s traced=%d fault=none") +
         has(fr, " runner_rc=%d launch_before=%d launch_records=%d leftover=%d")),
        ("ROW F2", has(fr, "ROW %s scenario=%s traced=%d fault=F2:%u") +
         has(fr, " runner_rc=%d launch_before=%d launch_records=%d leftover=%d")),
        ("KTRACE", has(fr, "KTRACE row=%.24s state=%.20s tracelogger_exit=%d kev_bytes=%lld kev_sha256=%.64s ") +
         has(fr, "tracelogger_prio=%d")),
        ("LEFTOVER", has(fr, "LEFTOVER row=%s pid=%d killed=1 gone=%d")),
        ("LAUNCHREC", has(fr, "LAUNCHREC pid=%d bytes=%lld")),
        ("DUMPTIME", has(fr, "DUMPTIME label=%.24s bytes=%lld ns=%llu")),
    ]
    has(fr, '"%s bytes=%lld\\n=== CRASHLAB END %s rc=%d\\n"')
    for what in ("SETUPFILE", "HAMLOG", "HAMSTDIO", "PIDIN"):
        has(fr, '"%s");' % what)
        forms.append((what, what + " bytes=%lld"))
    head = has(hl, "HAMLAUNCH pid=%d ppid=%d mono_ns=%llu type0=%s")
    for step in ("setgid", "setuid", "transition"):
        has(hl, 'put_step("%s", ' % step)
    has(hl, 'put(" %s=ok", key);')
    has(hl, 'put(" %s=none", key);')
    has(hl, 'put(" %s=failed:%d", key, err);')
    tail = has(hl, " type=%s uid=%d euid=%d gid=%d egid=%d pgid=%d sid=%d")
    has(hl, 'put(" result=exec\\n");')
    has(hl, 'put(" result=refused:%s\\n", why);')
    steps = "".join(r" %s=(ok|none|failed:-?[0-9]+)" % s for s in ("setgid", "setuid", "transition"))
    rx = [(n, re.compile(fmt_re(f))) for n, f in forms]
    rx.append(("HAMLAUNCH", re.compile(fmt_re(head) + steps + fmt_re(tail) + r" result=(exec|refused:\S+)")))
    has(S3 + "/f8_autorun.sh", 'echo "secpolgenerate: $([ -e /dev/secpolgenerate/policy ] && echo present || echo '
        'absent)"')
    rx.append(("secpolgenerate", re.compile(r"secpolgenerate: (present|absent)")))
    return rx


RUN_MUTANTS = [   # (name, the text in readout.py, its replacement, the part 5 seed that must reach it)
    ("run_done_lines", 'if f.get("done_lines") != "1":', "if False:", "run_done_lines_2"),
    ("run_serial_sha", 'if f.get("serial_sha256") != sha(sb):', "if False:", "run_serial_sha_other"),
    ("run_build_record", "if brs.get(b) != sha(rec_b):", "if False:", "run_build_record_sha_other"),
    ("run_self_check", 'if state != "same":', 'if state == "absent":', "run_script_differs"),
]


def git_try(args, cwd, home):
    """git with an environment built for it (no global or system configuration, a scratch HOME); refuse on failure."""
    p = subprocess.run(["/usr/bin/git", "-c", "user.name=readout-try", "-c", "user.email=readout-try@invalid", "-c",
                        "commit.gpgsign=false"] + args, cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": home, "GIT_CONFIG_NOSYSTEM": "1"},
                       timeout=600)
    if p.returncode != 0:
        refuse("git %s in the try clone: rc=%d %s" % (args[0], p.returncode, p.stderr.decode("utf-8", "replace")[:300]))
    return p.stdout.decode("utf-8", "replace").strip()


def make_runs(sdir, base, mods):
    """A scratch folder in the block's form from part 3's base seed folder; MODS: {image: {run.txt key: value}}."""
    os.makedirs(os.path.join(sdir, "records"))
    rec = open(os.path.join(base, "record.txt"), "rb").read()
    shutil.copyfile(os.path.join(base, "record.txt"), os.path.join(sdir, "records", "build-t07b.txt"))
    shutil.copyfile(os.path.join(base, "manifest.txt"), os.path.join(sdir, "records", "clone-ref-deploy-manifest.txt"))
    runs = []
    for b in ("t07bn", "t07bt"):
        name = "%s-20261203T1%d0000Z" % (b, len(runs))
        rd = os.path.join(sdir, "runs", name)
        os.makedirs(rd)
        serial = open(os.path.join(base, b + ".log"), "rb").read()
        with open(os.path.join(rd, "serial.log"), "wb") as f:
            f.write(serial)
        fields = [("run", name), ("image", b), ("start_utc", "2026-12-03T1%d:00:00Z" % len(runs)),
                  ("repo_head", "0" * 40), ("t07b_run_sh_sha256", sha(open(S3[:-6] + "/t07b-run.sh", "rb").read())),
                  ("build_record_sha256", sha(rec)), ("accel", "tcg"), ("end_utc", "2026-12-03T1%d:05:00Z" % len(runs)),
                  ("qemu_rc", "0"), ("stop_how", "done"), ("serial_sha256", sha(serial)),
                  ("serial_bytes", str(len(serial))), ("done_lines", "1")]
        fields = [(k, mods.get(b, {}).get(k, v)) for k, v in fields]
        with open(os.path.join(rd, "run.txt"), "w", encoding="utf-8") as f:
            f.write("".join("%s=%s\n" % kv for kv in fields[:6]))
            f.write("file image runs/%s/image/output/disk-qemu.vmdk sha256=%s bytes=4096\n" % (name, "1" * 64))
            f.write("".join("%s=%s\n" % kv for kv in fields[6:]))
        if b == "t07bt":
            os.makedirs(os.path.join(rd, "ktrace"))
            with open(os.path.join(rd, "ktrace", "decode.txt"), "w", encoding="utf-8") as f:
                f.write("traceprinter=<QNX_HOST>/usr/bin/traceprinter sha256=%s\n" % ("2" * 64))
                f.write("decode row=f8t pass=1 rc=0 bytes=901\ndecode row=f8t pass=2 rc=0 bytes=901\n")
                f.write("decode row=f8t same=yes sha256=%s\n" % ("3" * 64))
        runs.append(rd)
    return runs


def run_mode(script, clone, rev, runs):
    argv = [sys.executable, "-I", "-B", script, "--rev", rev]
    for r in runs:
        argv += ["--run", r]
    p = subprocess.run(argv, cwd=clone, capture_output=True, stdin=subprocess.DEVNULL,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": os.environ.get("HOME", "")},
                       preexec_fn=lambda: [signal.signal(x, signal.SIG_DFL) for x in (signal.SIGPIPE, signal.SIGXFSZ)])
    return p.returncode, p.stdout.decode("utf-8", "replace").rstrip("\n").split("\n")


def part5(base, src):
    print("== part 5: the readout's own mode (--rev, --run) in a scratch clone")
    top = os.path.abspath(T)
    home = os.path.join(top, "git-home")
    os.makedirs(home)
    clone = os.path.join(top, "clone")
    git_try(["clone", "-q", "--no-hardlinks", os.getcwd(), clone], top, home)
    head = git_try(["rev-parse", "HEAD"], clone, home)
    names = [READOUT, S3 + "/rows/t07bn.txt", S3 + "/rows/t07bt.txt"] + [S3 + "/scn/%s.scn" % x for x in (
        "f8-120", "f8-150", "f8-180", "f8v4-150")]
    for n in names:
        os.makedirs(os.path.dirname(os.path.join(clone, n)), exist_ok=True)
        shutil.copyfile(n, os.path.join(clone, n))
    git_try(["add", "--"] + names, clone, home)
    git_try(["commit", "-q", "-m", "readout try: stop 3b's readout inputs (this clone only)"], clone, home)
    rev = git_try(["rev-parse", "HEAD"], clone, home)
    st = git_try(["status", "--porcelain"], clone, home)
    print("   clone of HEAD %s with %d files committed in it only; status lines after: %d" % (
        head[:12], len(names), len([x for x in st.split("\n") if x])))
    mine = os.path.join(clone, READOUT)
    seeds = [
        ("run_base", "the block's form, every input as made", {}, None, 0, "A5=PASS rows=f8a,f8b,f8c,f8t"),
        ("run_done_lines_2", "t07bn's run.txt says done_lines=2", {"t07bn": {"done_lines": "2"}}, None, 0, IN),
        ("run_serial_sha_other", "t07bt's run.txt names another serial_sha256",
         {"t07bt": {"serial_sha256": "4" * 64}}, None, 0, IN),
        ("run_build_record_sha_other", "t07bn's run.txt names another build_record_sha256",
         {"t07bn": {"build_record_sha256": "5" * 64}}, None, 0, IN),
        ("run_script_differs", "a copy of the readout with one comment line added, run with --rev at the clone's commit",
         {}, "differs", 2, "readout: this file is not the blob of %s at --rev" % READOUT),
        ("run_same_image_twice", "both --run arguments are the t07bn run", {}, "twice", 2,
         "readout: the runs are not one t07bn run and one t07bt run"),
        ("run_two_scratch_folders", "the t07bt run in another scratch folder", {}, "apart", 2,
         "readout: the two runs are not in one scratch folder"),
    ]
    own = {}

    def go(script, name, mods, how):
        sdir = os.path.join(top, "run-%s-%d" % (name, len(os.listdir(top))))
        runs = make_runs(sdir, base, mods)
        if how == "twice":
            runs = [runs[0], runs[0]]
        elif how == "apart":
            other = os.path.join(top, "run-%s-apart-%d" % (name, len(os.listdir(top))))
            runs[1] = make_runs(other, base, mods)[1]
        if how == "differs":
            d = os.path.join(top, "changed-%d" % len(os.listdir(top)))
            os.makedirs(d)
            shutil.copyfile(script, os.path.join(d, "readout.py"))
            with open(os.path.join(d, "readout.py"), "a", encoding="utf-8") as f:
                f.write("# one line more\n")
            script = os.path.join(d, "readout.py")
        return run_mode(script, clone, rev_now[0], runs)
    rev_now = [rev]
    for name, what, mods, how, wrc, want in seeds:
        rc, out = go(mine, name, mods, how)
        own[name] = (rc, out[-1] if out else "")
        tri("seed_" + name, rc == wrc and own[name][1] == want, "%s; want rc=%d [%s] got rc=%d [%s]" % (
            what, wrc, want, rc, own[name][1]))
        if name == "run_base":
            sel = [l for l in out if l.startswith(("readout: rev=", "readout: input ", "readout: run=", "inputs=", "conf=",
                                                   "  data f8t ktrace="))]
            for l in sel:
                top_t = top.replace(os.environ.get("HOME", "/nonexistent"), "~", 1)
                print("      " + l.replace(rev, "<clone-commit>").replace(rev[:12], "<clone-commit>").replace(top, "<scratch>").replace(
                    top_t, "<scratch>")[:300])
            tri("run_base_lines", sum(1 for l in sel if l.startswith("readout: input ")) == 8 and
                any(l.endswith(" script_at_rev=same") for l in sel) and
                any("decode=[same=yes sha256=%s]" % ("3" * 64) in l for l in sel),
                "the base run read its 8 committed inputs at --rev, found its own blob there (script_at_rev=same) and "
                "printed t07bt's decode record line for f8t")
    for mname, old, new, seed in RUN_MUTANTS:
        if src.count(old) != 1:
            tri("mutant_" + mname, False, "its text occurs %d times in readout.py (one wanted)" % src.count(old))
            continue
        with open(mine, "w", encoding="utf-8") as f:
            f.write(src.replace(old, new))
        git_try(["commit", "-q", "-a", "-m", "readout try: mutant " + mname], clone, home)
        rev_now[0] = git_try(["rev-parse", "HEAD"], clone, home)
        _n, what, mods, how, _wrc, _want = next(x for x in seeds if x[0] == seed)
        rc, out = go(mine, seed, mods, how)
        got = (rc, out[-1] if out else "")
        tri("mutant_" + mname, got != own[seed] and got[0] == 0 and got[1].startswith("A5="),
            "committed in the clone; seed %s: the readout rc=%d [%s], the mutant rc=%d [%s]" % (
                seed, own[seed][0], own[seed][1], got[0], got[1]))


def main():
    if not (os.path.isfile("docs/tasks/T-07b.md") and os.path.isdir(".git")):
        refuse("run me from the repository root")
    for f in (READOUT, EXCERPT, E3_REC, E3_CONF, TRY_REC, HAMREC, "target/image/ham.conf", S3 + "/rows/t07bn.txt",
              S3 + "/rows/t07bt.txt", S3 + "/f8_rows.c", "target/runner/runner.c", "tests/host/sim_host.c",
              "tests/host/test_t07b_runner_report.py"):
        if not os.path.isfile(f):
            refuse("no " + f)
        print("readout_tries: input %s sha256=%s" % (f, sha(open(f, "rb").read())))
    print("readout_tries: this script sha256=%s" % sha(open(os.path.abspath(__file__), "rb").read()))
    if os.path.lexists(T):
        shutil.rmtree(T)
    os.makedirs(T)
    ro = load(READOUT, "readout_under_try")

    print("== part 1: the readout's functions on E3's three real rows (%s)" % EXCERPT)
    real = []
    for l in open(EXCERPT, encoding="utf-8").read().split("\n")[1:]:
        m = re.match(r" *[0-9]+ \| ", l)
        if m:
            real.append(l[m.end():])
    print("   excerpt lines read: %d" % len(real))
    for kw, rx in (("CLIENT ", ro.CLIENT_RE), ("CYCLE ", ro.CYCLE_RE), ("TRACE ", ro.TRACE_RE), ("ACCEPT ", ro.ACCEPT_RE)):
        got = [l for l in real if l.startswith(kw)]
        bad = [l for l in got if not rx.fullmatch(l)]
        tri("real_pattern_" + kw.strip(), len(got) > 0 and not bad, "%d real lines, %d not matched%s" % (
            len(got), len(bad), "; first: " + bad[0] if bad else ""))
    got = [l for l in real if l.startswith("WRITER ")]
    bad = [l for l in got if not (ro.WOPEN_RE.fullmatch(l) or ro.WCLOSE_RE.fullmatch(l))]
    tri("real_pattern_WRITER", len(got) > 0 and not bad, "%d real lines, %d not matched" % (len(got), len(bad)))
    e3conf = dict(l.split("=", 1) for l in open(E3_CONF, encoding="utf-8").read().split("\n")
                  if l and not l.startswith("#") and "=" in l)
    e3rec = open(E3_REC, encoding="utf-8").read().split("\n")
    hamlog = ro.section(real, "e3_ham_log")[0] or []
    for lab, n in E3_ROWS:
        def recval(prefix, key):
            ls = [l for l in e3rec if l.startswith(prefix)]
            m = re.search(r"(?:^| )%s=(\S+)" % re.escape(key), ls[0]) if len(ls) == 1 else None
            return m.group(1) if m else "MISSING"
        run = ro.section(real, "runner." + lab)[0] or []
        simd = ro.section(real, "simd." + lab)[0] or []
        launch = ro.section(real, "e3_launch." + lab)[0] or []
        sp = [re.search(r" controller_pid=([0-9]+) ", l) for l in run if l.startswith("SPAWN ")]
        killed = int(sp[0].group(1)) if len(sp) == 1 and sp[0] else None
        el = [re.match(r"E3LAUNCH pid=([0-9]+) ", l) for l in launch if l.startswith("E3LAUNCH ")]
        new = int(el[0].group(1)) if len(el) == 1 and el[0] else None
        ent = e3conf.get("entity_prefix", "?") + lab
        log_ok, _ = ro.log_attach(hamlog, ent)
        ndied, rnext = ro.log_restart(hamlog, ent, killed, e3conf.get("restart_line", "?"))
        f = ro.bcd(simd, killed, new, n)
        reg = ro.regain(simd, n)
        late = ro.max_late(simd, n, f["ctick"])
        hm = sum(1 for l in simd if ro.ham_motor_line(l))
        ni, ki = f["nident"] or ("none",) * 3, f["kident"] or ("none",) * 3
        got = ("killed=%s new=%s attach_log=%d died_lines=%d restarted_next=%d b=%d uid=%s gid=%s type=%s "
               "client_lines=%d killed_uid=%s killed_gid=%s killed_type=%s c=%d tick=%s d=%d c=%s regain_tick=%s "
               "max_lateness=%s ham_motor_lines=%d" % (killed, new, int(log_ok), ndied, rnext, f["b"], ni[0], ni[1],
                                                       ni[2], f["nclients"], ki[0], ki[1], ki[2], f["c"], f["wtick"],
                                                       f["d"], f["ctick"], reg, late, hm))
        want = ("killed=%s new=%s attach_log=%s died_lines=%s restarted_next=%s b=%s uid=%s gid=%s type=%s "
                "client_lines=%s killed_uid=%s killed_gid=%s killed_type=%s c=%s tick=%s d=%s c=%s regain_tick=%s "
                "max_lateness=%s ham_motor_lines=%s" % (
                    recval("E3ROW %s " % lab, "killed_pid"), recval("  (a) %s " % lab, "new_pid"),
                    recval("E3ROW %s " % lab, "ham_ran"), recval("  (a) %s " % lab, "died_lines"),
                    recval("  (a) %s " % lab, "restarted_next"), recval("  (b) %s " % lab, "client"),
                    recval("  (b) %s " % lab, "uid"), recval("  (b) %s " % lab, "gid"), recval("  (b) %s " % lab, "type"),
                    recval("  (b) %s " % lab, "client_lines"), recval("  (b) %s " % lab, "killed_uid"),
                    recval("  (b) %s " % lab, "killed_gid"), recval("  (b) %s " % lab, "killed_type"),
                    recval("  (c) %s " % lab, "writer"), recval("  (c) %s " % lab, "tick"),
                    recval("  (d) %s " % lab, "accept"), recval("  (d) %s " % lab, "c"),
                    recval("  data %s " % lab, "regain_tick"), recval("  data %s " % lab, "max_lateness_ns_N_to_c"),
                    recval("E3ROW %s " % lab, "ham_motor_open")))
        print("   %s got:  %s" % (lab, got))
        print("   %s want: %s" % (lab, want))
        tri("real_row_" + lab, got == want and "MISSING" not in want, "E3's committed readout record's values for %s "
            "(R344: c = 131, 156, 186; R_regain 178, 228, 272)" % lab)

    print("== part 2 and 3: the host-made logs and their seeds")
    texts = {"rows": {b: open(S3 + "/rows/%s.txt" % b, encoding="utf-8").read() for b in ("t07bn", "t07bt")},
             "scn": {s: open(S3 + "/scn/%s.scn" % s, encoding="utf-8").read() for s in ro.SCNS},
             "conf": open("target/image/ham.conf", encoding="utf-8").read()}
    hamrec = open(HAMREC, encoding="utf-8").read()
    a2 = {}
    for name, rel in sorted(A2_FILES.items()):
        b = open(os.path.join(SDP, rel), "rb").read()
        n, suffix, _key = ro.A2[name]
        h = ro.hamrec_hash(hamrec, n, suffix)
        if h is None or sha(b) != h:
            refuse("the SDP's %s is not line %d of the HAM record" % (rel, n))
        a2[name] = b
        print("   A2 input: the SDP's %s (~/qnx800/target/qnx/x86_64/...), sha256=%s = HAM record line %d" % (
            rel, sha(b), n))
    conf_sha = sha(texts["conf"].encode())
    base = {b: boot_log(b, texts, a2, conf_sha) for b in ("t07bn", "t07bt")}
    rec_lines, man = record_and_manifest(open(TRY_REC, encoding="utf-8").read(), a2, conf_sha)
    print("   the record: %s (%d lines) with its 16 staged-program lines and its manifest line set to the host-made "
          "files'" % (TRY_REC, len(rec_lines)))
    # part 2: forms
    real_names = [x for lab, _ in E3_ROWS for x in ((e3conf.get("entity_prefix", "?") + lab, "<E>"), (lab, "<L>"))]
    real_forms = {norm(l, real_names) for l in real}
    sys.path.insert(0, os.path.join(os.getcwd(), "tests", "host"))
    rr = load(os.path.join("tests", "host", "test_t07b_runner_report.py"), "runner_report_harness")
    hd = os.path.join(T, "runner-harness")
    os.makedirs(hd)
    outs, err = rr.run_cases(rr.current_source(), ("f8",), True, hd)
    if outs is None:
        refuse("the runner report harness did not compile: " + err)
    hlines = outs["f8"].rstrip("\n").split("\n")
    print("   runner harness (case f8) lines: %d" % len(hlines))
    harness_forms = {norm(l, [("f8row-1", "<E>"), ("row-1", "<L>")]) for l in hlines}
    sd = os.path.join(T, "sim-host")
    os.makedirs(sd)
    exe = os.path.join(sd, "sim_host")
    c = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", "target/include", "-o", exe,
                        "tests/host/sim_host.c"], capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
    if c.returncode != 0:
        refuse("sim_host did not compile")
    lp = os.path.join(sd, "f8.log")
    open(lp, "w", encoding="ascii").write("FAULT 150 F8 signal=SIGKILL pgid=4321 sent=1\n")
    sh = subprocess.run([exe, "replay-new", S3 + "/scn/f8-150.scn", lp, "F"], capture_output=True,
                        stdin=subprocess.DEVNULL, timeout=60).stdout.decode().rstrip("\n").split("\n")
    sim_pick = [l for l in sh if l.startswith(("SCENARIO ", "LAUNCH ", "FAULT ", "SUMMARY "))]
    e3_scen = [l for l in real if l.startswith("SCENARIO ")]
    if not e3_scen or not all(l.endswith(" mode=live") for l in e3_scen):
        refuse("E3's real SCENARIO lines do not end with mode=live")
    sim_forms = {norm(l.replace(" mode=replay", " mode=live"), []) for l in sim_pick}
    print("   sim_host replay-new lines taken: %s" % " | ".join(l[:60] for l in sim_pick))
    rx = source_forms()
    names = [x for b in F8_ROWS for lab, _s, _n in F8_ROWS[b] for x in (("f8" + lab, "<E>"), (lab, "<L>"))]
    names += [(lab, "<L>") for b in REFUSAL_ROWS for lab, _s, _f in REFUSAL_ROWS[b]]
    kinds = ("TRACE ", "CYCLE ", "CLIENT ", "WRITER ", "ACCEPT ", "FAULT ", "SUMMARY ", "SCENARIO ", "LAUNCH ", "RUN ",
             "SPAWN ", "ARM ", "EXIT ", "HAM ", "HAMSTART ", "POLICY ", "F8POLICY ", "F8CONF ", "HAMCALL ", "HAMSTOP ",
             "SETUP ", "ROW ", "KTRACE ", "LEFTOVER ", "LAUNCHREC ", "HAMLAUNCH ", "SETUPFILE ", "HAMLOG ", "HAMSTDIO ",
             "PIDIN ", "DUMPTIME ", "secpolgenerate:")
    checked, missing, by = 0, set(), {"real": 0, "harness": 0, "sim_host": 0, "source": 0}
    for b in base:
        for l in base[b]:
            if not (l.startswith(kinds) or re.match(ro.LOGT, l)):
                continue
            checked += 1
            f = norm(l, names)
            if f in real_forms:
                by["real"] += 1
            elif f in harness_forms:
                by["harness"] += 1
            elif f in sim_forms:
                by["sim_host"] += 1
            elif any(r.fullmatch(l) for _n, r in rx):
                by["source"] += 1
            else:
                missing.add(f)
    for f in sorted(missing):
        print("   form not seen: " + f[:200])
    tri("forms", checked > 0 and not missing, "%d host-made lines of the checked kinds: %s; %d forms not seen" % (
        checked, ", ".join("%s %d" % kv for kv in by.items()), len(missing)))
    # part 3: seeds
    dirs = {}
    for name, what, fn, want in seed_list():
        st = {"t07bn": list(base["t07bn"]), "t07bt": list(base["t07bt"]), "record": list(rec_lines),
              "manifest": list(man)}
        st = fn(st)
        d = os.path.join(T, "seed-" + name)
        os.makedirs(d)
        for b in ("t07bn", "t07bt"):
            with open(os.path.join(d, b + ".log"), "wb") as f:
                f.write("\r\n".join(st[b]).encode("latin-1"))
        with open(os.path.join(d, "record.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(st["record"]) + "\n")
        with open(os.path.join(d, "manifest.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(st["manifest"]) + "\n")
        dirs[name] = d
        rc, out = run_readout(READOUT, d)
        got = out[-1] if out else ""
        tri("seed_" + name, rc == 0 and got == "TRIAL " + want, "%s; want [TRIAL %s] got [%s] rc=%d" % (
            what, want, got, rc))
        if name == "base":
            base_out = out
        if name in ("base", "refusal_rc0", "runner_exit_nonzero", "summary_complete0", "conf_dump_other_t07bt"):
            for l in out:
                if re.match(r"TRIAL (F8ROW|  \((a|b|c|d|h)\)|  data|  why|refusal|conf|boot|inputs)", l):
                    print("      " + l[:400])
    rowl = [l for l in base_out if l.startswith("TRIAL F8ROW ")]
    hl = [l for l in base_out if re.match(r"TRIAL   \(h\) ", l)]
    bl = [l for l in base_out if re.match(r"TRIAL   \(b\) ", l)]
    tri("base_ham_motor_open_0", len(rowl) == 4 and all(l.endswith(" ham_motor_open=0") for l in rowl) and
        len(hl) == 4 and all(" ham_motor_open=0 open_lines=0 pids=none types=none" in l for l in hl) and len(bl) == 4
        and all(" type=default__ctl client_lines=3 " in l for l in bl),
        "R342: the base logs' four F8 rows say ham_motor_open=0 with open_lines=0, while each restarted controller "
        "has 3 CLIENT lines in default__ctl (its motor open among them)")
    dl = [l for l in base_out if l.startswith("TRIAL   data f8b ")]
    tri("base_data_f8b", len(dl) == 1 and all(x in dl[0] for x in (
        " c_minus_N=5 ", " regain_tick=223 ", " regain_margin=68 ", " fault_after_cycle_N=1 ", " ham_restarted_pid_is_new=1 ",
        " launcher_type0=default__ham__run ", " launcher_transition=ok ", " detach_call=rc=0,errno=0 ")),
        "f8b's data: c - N 5, R_regain 223 (150 + 10 - 1 + ceil(1270000 / 20000)), margin 68, the FAULT right after CYCLE "
        "150, the runner's restarted pid the launcher's, the launcher's type0 and steps, the detach call")
    rf = [l for l in base_out if l.startswith("TRIAL refusal ")]
    tri("base_refusals", len(rf) == 2 and all(" runner_rc=2 want=2 same=yes " in l for l in rf),
        "the refusal rows f8x2 and f8v4 are data with runner_rc=2")
    print("== part 4: code mutants of readout.py")
    src = open(READOUT, encoding="utf-8").read()
    own = {}
    for mname, old, new, seed in MUTANTS:
        if src.count(old) != 1:
            tri("mutant_" + mname, False, "its text occurs %d times in readout.py (one wanted)" % src.count(old))
            continue
        d = os.path.join(T, "mutant-" + mname)
        os.makedirs(d)
        mp = os.path.join(d, "readout.py")
        with open(mp, "w", encoding="utf-8") as f:
            f.write(src.replace(old, new))
        if seed not in own:
            own[seed] = run_readout(READOUT, dirs[seed])[1][-1]
        rc, out = run_readout(mp, dirs[seed])
        got = out[-1] if out else ""
        tri("mutant_" + mname, rc == 0 and got != own[seed] and got.startswith("TRIAL A5="),
            "seed %s: the readout [%s], the mutant [%s] rc=%d" % (seed, own[seed], got, rc))
    part5(dirs["base"], src)
    bad = [n for n, ok in results if not ok]
    print("readout_tries: %d of %d tries gave what they should; not met: %s" % (
        len(results) - len(bad), len(results), " ".join(bad) or "none"))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
