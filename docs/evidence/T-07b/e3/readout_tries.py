#!/usr/bin/env python3
"""throwaway, not product code (T-07b stop 1b, NEXT 74 step 3, and its fix, NEXT 75 step 3 with R342; plan section
2.7; card A1).

The tries of docs/evidence/T-07b/e3/readout.py before block B runs (block A's lesson: a reader is tried on its inputs
before a block). No QEMU, no network, no AI; stdlib only. Writes only under build/t07b/readout-tries (a fixed path,
removed and made again first). Usage (repository root):
  python3 -I -B docs/evidence/T-07b/e3/readout_tries.py > docs/evidence/T-07b/stop1b-fix/readout-tries.txt 2>&1
(stop 1b's record, docs/evidence/T-07b/stop1b/readout-tries.txt, was made by this script at 44cf489.)
Parts:
1. real: the readout's own line patterns and its per-row reading (readout.row_facts) on block A run 2's real row, from
   the committed excerpt docs/evidence/T-07b/e3a/run2/excerpt.txt (its "<serial line> | " prefixes set aside; it has
   no od lines). Every real CLIENT, WRITER, ACCEPT, CYCLE and TRACE line must fit the readout's pattern, and the row
   must read as read-stop.md section 2 says: killed 794650, ham_ran=1 (the five calls and R340's three log lines),
   armed_before_N=1, complete=1, (a)=0 with died_lines=1 restarted_next=1 and result=refused:type_not_default__ctl,
   new_pid 798744, (b)-(d) 0, and R342's ham_motor_open=0 (no HAM type in its CLIENT and WRITER lines).
2. forms: the host-made base log (part 3) holds only line forms that block A's real excerpt holds (numbers and the row's
   label and entity set aside), but two forms named here from the C source, never seen in a run: the driver's
   LEFTOVER line (e3_rows.c's printf) and the launcher's E3LAUNCH line with type=default__ctl and result=exec
   (e3_launch.c's record, the real line with those two fields as the launcher writes them on success).
3. seeds and mutants of the log (NEXT 74 step 3, card A1): a base log in E3's form (three rows e3a/e3b/e3c at N = 120,
   150, 180; every row as R328 item 1 wants it; the od dumps of ham, hamctrl and libham.so.2 made from the SDP's own
   files, each first checked against its line of the HAM record; e3-ham.conf and rows-e3.txt from the working tree),
   then one change per seed. Each prints the last line it wants and the one it got. R342 (NEXT 75): a CLIENT open of
   the motor by a pid of type default__ham__run or default__ham, its read and stat forms, a WRITER open in a HAM
   type -> E3=FAIL "HAM opened the motor", also over ham_ran=0, a Q-L4 FAIL row and an incomplete row, never over
   the inputs gate; a HAM type's lidar open and a further default__ctl open of the motor -> not counted; the base
   log's rows say ham_motor_open=0. The seeds client_type and fail_and_incomplete (type default__ham__run) now
   want R342's line (CLAUDE.md, T-01f); client_type_other and fail_and_incomplete_other (type
   default__ham__run__ctl, not a HAM type) keep (b) and Q-L4's precedence exercised.
4. code mutants: a copy of readout.py with one check changed (its text must occur exactly once), run on the seed named
   for it; caught when its last line differs from the readout's own on that seed (a mutant counts only if its named
   seed reaches the check: CLAUDE.md, T-04c).
5. red (R342): R342's seeds and the two seeds whose line it changes, on stop 1b's readout (git show of OLD_REV):
   a seed that wants R342's line must get another line there; every other seed must get the same line there.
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

E = "docs/evidence/T-07b/e3"
READOUT = E + "/readout.py"
EXCERPT = "docs/evidence/T-07b/e3a/run2/excerpt.txt"
T = "build/t07b/readout-tries"
SDP = os.path.join(os.environ.get("HOME", "/nonexistent"), "qnx800", "target", "qnx", "x86_64")
A2_FILES = {"bin/ham": "usr/sbin/ham", "bin/hamctrl": "usr/sbin/hamctrl", "lib/libham.so.2": "usr/lib/libham.so.2"}
ROWS = (("e3a", 120), ("e3b", 150), ("e3c", 180))
HO = 'E3=FAIL "HAM opened the motor"'
OLD_REV = "44cf4899b7f685fc555b514da43c5dd99551083a"   # stop 1b's commit: the readout before R342
HAMPID = 778261
LINE = "/data/crashlab/bin/reference"

results = []


def sha(b):
    return hashlib.sha256(b).hexdigest()


def refuse(msg):
    print("readout_tries: REFUSED: " + msg)
    sys.exit(2)


def tri(name, ok, detail):
    results.append((name, ok))
    print("try %s: %s (%s)" % (name, "met" if ok else "NOT MET", detail))


def load_readout(path):
    spec = importlib.util.spec_from_file_location("readout_under_try", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---- the host-made log
def pids(i):
    r = 782359 + 100000 * i
    return {"R": r, "S": r + 8194, "K": r + 12291, "P": r + 16385}


def od(data):
    return [" " + " ".join("%02x" % b for b in data[k:k + 16]) for k in range(0, len(data), 16)]


def base_log(rows_text, conf_text, a2):
    L = ["", "non UEFI or UEFI+CSM boot", "=== CRASHLAB BEGIN env",
         "uname -a: QNX noname 8.0.0 2026/06/05-16:26:03EDT x86pc x86_64",
         "profile: matrix (T-07b scratch image e3)", "secpolgenerate: absent", "e3 rows:"]
    L += rows_text.rstrip("\n").split("\n")
    L += ["=== CRASHLAB END env rc=0"]
    files = dict(a2)
    files["e3/e3-ham.conf"] = conf_text.encode()
    files["e3/image"] = b"e3\n"
    files["e3/rows.txt"] = rows_text.encode()
    for name in ("bin/ham", "bin/hamctrl", "lib/libham.so.2", "e3/e3-ham.conf", "e3/image", "e3/rows.txt"):
        L += ["=== CRASHLAB DUMP BEGIN %s %d" % (name, len(files[name]))] + od(files[name])
        L += ["=== CRASHLAB DUMP END " + name]
    L += ["=== CRASHLAB BEGIN e3_pidin", "PIDIN-LIKE data", "=== CRASHLAB END e3_pidin rc=0",
          "=== CRASHLAB BEGIN sshd_disable", "sshd pids: none", "=== CRASHLAB END sshd_disable rc=0",
          "=== CRASHLAB BEGIN e3_rows"]
    L += ["CONF " + l for l in conf_text.split("\n") if l and not l.startswith("#")]
    L += ["HAM spawn_errno=0 settypeid_rc=0 libsecpol=1 starter_pid=%d starter_exit=0 proc_ham_info=1 ms=53 args=-V 4 "
          "-f /data/crashlab/out/ham.log -s /data/crashlab/bin/e3_launch" % HAMPID,
          "Ham Pid            : %d" % HAMPID, "Guardian Pid       : %d" % (HAMPID + 1),
          "Ham Start Time     : 2026/12/02 19:34:41:260507723", "Ham Failures       : 0", "Guardian Failures  : 0",
          "Num Entities       : 0", "Num Conditions     : 0", "Num Actions        : 0", "Num Fail Actions   : 0",
          "Current Verbosity  : 4", "HeartBeat Handling : active", "PIDIN exit=0"]
    secs, hamlog, t = [], [], 0.0

    def log(s):
        nonlocal t
        t += 0.000301
        hamlog.append("%.9fs: Ham: %s" % (t, s))

    log("Started: (46388887787)")
    log("Log timestamp started:1970/01/01 00:00:46:390449172")
    log("Successfully registered with dumper. CONDABNORMALDEATH conditions will work.")
    log("Creating guardian")
    log("Attach request from Guardian Pid %d" % (HAMPID + 1))
    for i, (lab, n) in enumerate(ROWS):
        p = pids(i)
        ent = "e3" + lab
        b = 46640426095 + 20000000000 * i
        L += ["runner: device_wait path=/dev/sim/ctl result=ok errno=ENOENT elapsed_ms=33",
              "runner: inherited_descriptors marked_close_on_exec=2 fds=4,5",
              "FIND row=%s runner_pid=%d tries=3 ms=135 ctl_pid=%d" % (lab, p["R"], p["K"]),
              "HAMCALL row=%s call=ham_attach entity=%s pid=%d ok=1 errno=0" % (lab, ent, p["K"]),
              "HAMCALL row=%s call=ham_connect rc=0 errno=0" % lab,
              "HAMCALL row=%s call=ham_condition type=CONDDEATH name=death ok=1 errno=0" % lab,
              "HAMCALL row=%s call=ham_action_restart name=restart line=%s flags=0 ok=1 errno=0" % (lab, LINE),
              "HAMCALL row=%s call=ham_disconnect rc=0 errno=0" % lab,
              "ARMED row=%s calls_ok=1 armed_ns=%d" % (lab, b + 51216757),
              "LEFTOVER row=%s pid=%d killed=1" % (lab, p["P"]),
              "ROWEND row=%s N=%d runner_rc=0 ctl_pid=%d launch_records=1 first_seen_ns=%d leftover_killed=1" % (
                  lab, n, p["K"], b + n * 10000000 + 65000000)]
        for s in ("Attach Other Entity Request: %s", "Attached Other Entity: %s", "Condition Add Request: %s/death",
                  "Condition Added: %s/death", "Action Restart Add Request: %s/death/restart",
                  "Action Restart Added: %s/death/restart"):
            log(s % ent)
        log("Received process Death Pulse code 3")
        log("Process Pid %d died" % p["K"])
        log('Entity "%s" with pid: %d died' % (ent, p["K"]))
        log("Restarted: " + LINE)
        log("Removing condition: %s/death" % ent)
        log("Received process Death Pulse code 3")
        log("Process Pid %d died" % p["P"])
        log('Entity "%s" with pid: %d died' % (ent, p["P"]))
        log("Deleting " + ent)
        # the runner's section
        s = ["=== CRASHLAB BEGIN runner." + lab,
             "RUN scenario=f0.scn scenario_sha256=5ca5b3775400acb8a8b07571ef05cc2ca3ffe958a9aa38917783e2f29ec7da14 "
             "controller=reference controller_sha256=58a0639de058aa9f20f15ec4c2017f4331b99cb526837cf8c628831de7155bc2 "
             "simd_sha256=3434e3a69e7d1ffe9030b807354d4befab02fdcb9044945a28ee27b63db4ff7e fault=F2 at_tick=%d args=0" % n,
             "SPAWN simd_pid=%d controller_pid=%d controller_pgid=%d controller_tick=2 cred_uid=1000 cred_gid=1000 "
             "settypeid=ctl euid=-1 euid_open_errno=2 euid_devctl_errno=0" % (p["S"], p["K"], p["K"]),
             "ARM fault=F2 at_tick=%d pgid=%d result=OK" % (n, p["K"]),
             "EXIT simd_rc=0 controller=signaled:9 stopped_tick=none exit_tick=%d killed_by_runner=0 group_gone=1 "
             "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=0 controller_pgid_seen=%d "
             "escaped_gone=none user_probe_rc=0 user_probe_errno=0 timeout=0" % (n + 1, p["K"]),
             "=== CRASHLAB END runner.%s rc=0" % lab]
        # simd's section
        s += ["=== CRASHLAB BEGIN simd." + lab,
              "SCENARIO sha256=5ca5b3775400acb8a8b07571ef05cc2ca3ffe958a9aa38917783e2f29ec7da14 file=f0.scn "
              "name=f0-cruise ticks_total=400 robot_start_mm=0 person_x_mm=0 person_appear_tick=none "
              "lidar_latency_ticks=2 accel_mm_s2=1000 brake_mm_s2=2000 log_latency_ticks=0 f4_at_tick=none "
              "robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10 mode=live",
              "LAUNCH prefix=/dev/sim contract=4 plant=1d"]
        reopen, acc, wr, seq, late = n + 3, 0, 0, 0, 0
        for k in range(401):
            dl = b + 10000000 * k
            wall = dl + (0 if k == 0 else 500000 + 1000 * (k % 7))
            late = max(late, wall - dl)
            state = "IDLE" if k < 5 else "DISCONNECTED" if n < k < reopen + 2 else "OK"
            v = 0 if k < 5 else 1270000
            s.append("TRACE %d %d %d %d %s 10000 10000 %d %d 0 0 %d" % (
                k, 12700 * k, v, 0 if state != "OK" else 2000, state, max(k - 2, 0), int(k >= 2), wall))
            s.append("CYCLE %d deadline_ns=%d wall_ns=%d done_ns=%d msgs=%d" % (k, dl, wall, wall + 20000,
                                                                               0 if k == 0 else 3))
            if k == 1:
                s += ["CLIENT 1 device=%s access=%s pid=%d uid=0 gid=0 type=default" % (d, a, p["R"])
                      for d, a in (("log", "w"), ("motor", "r"), ("lidar", "r"))]
            if k == n:
                s += ["FAULT %d F2 signal=SIGKILL pgid=%d sent=1" % (n, p["K"]), "WRITER %d close" % n]
                wr += 1
            if k in (3, reopen):
                who = p["K"] if k == 3 else p["P"]
                s.append("WRITER %d open uid=1000 gid=1000 type=default__ctl" % k)
                s += ["CLIENT %d device=%s access=%s pid=%d uid=1000 gid=1000 type=default__ctl" % (k, d, a, who)
                      for d, a in (("motor", "w"), ("lidar", "r"), ("log", "w"))]
                wr += 1
            if (5 <= k < n or reopen + 2 <= k < 400):
                seq = 1 if k in (5, reopen + 2) else seq + 1
                s.append("ACCEPT %d %d 2000" % (k, seq))
                acc += 1
        s += ["SUMMARY ticks=400 trace=401 accept=%d writer=%d stall=0 log=0 fault=1 contact=none max_lateness_ns=%d "
              "lost=0 complete=1" % (acc, wr, late), "=== CRASHLAB END simd.%s rc=0" % lab]
        # the launcher's record and HAM's views
        s += ["=== CRASHLAB BEGIN e3_launch." + lab,
              "E3LAUNCH pid=%d ppid=%d mono_ns=%d argc=2 arg1=%s restart_line=%s secpol_open_errno=0 "
              "type0=default__ham__run getpwnam_errno=0 want_uid=1000 want_gid=1000 setgid_rc=0 setgid_errno=0 "
              "setuid_rc=0 setuid_errno=0 transition_rc=0 transition_errno=0 type=default__ctl type_errno=0 uid=1000 "
              "euid=1000 gid=1000 egid=1000 pgid=%d sid=1 result=exec" % (
                  p["P"], HAMPID, b + n * 10000000 + 23815864, LINE, LINE, HAMPID),
              "=== CRASHLAB END e3_launch.%s rc=0" % lab,
              "=== CRASHLAB BEGIN e3_hamstate." + lab,
              "HAMVIEW when=restart mono_ns=%d" % (b + n * 10000000 + 400000000),
              "--- /proc/ham/.info", "Ham Pid            : %d" % HAMPID, "--- end",
              "--- /proc/ham/%s/.info: not read (errno=2)" % ent,
              "--- /proc/ham/%s/death/.info: not read (errno=2)" % ent,
              "GROUP when=restart pid=%d alive=1 pgid=%d pgid_errno=0 sid=1 sid_errno=0" % (p["P"], HAMPID),
              "=== CRASHLAB END e3_hamstate.%s rc=0" % lab]
        secs += s
    L += ["HAMSTOP spawn_errno=0 exit=0 proc_ham_info_after=0 ms=0", "PIDIN exit=0", "=== CRASHLAB END e3_rows rc=0"]
    L += secs
    log("Terminate request: Terminating Guardian First")
    nbytes = sum(len(x) + 1 for x in hamlog)
    L += ["=== CRASHLAB BEGIN e3_ham_log"] + hamlog + ["", "HAMLOG bytes=%d" % nbytes, "=== CRASHLAB END e3_ham_log rc=0",
                                                        "=== CRASHLAB BEGIN e3_ham_stdio",
                                                        "=== CRASHLAB END e3_ham_stdio rc=0",
                                                        "=== CRASHLAB BEGIN e3_hamctrl",
                                                        "=== CRASHLAB END e3_hamctrl rc=0",
                                                        "=== CRASHLAB DONE rc=0", ""]
    return L


# ---- helpers for the seeds
def rng(L, name):
    b = L.index("=== CRASHLAB BEGIN " + name)
    e = next(i for i in range(b, len(L)) if L[i].startswith("=== CRASHLAB END %s rc=" % name))
    return b, e


def sub_in(L, name, pat, rep, count_want=None):
    """Replace a regular expression in the lines of section NAME; the number of lines changed must be count_want."""
    b, e = rng(L, name)
    n = 0
    for i in range(b + 1, e):
        new = re.sub(pat, rep, L[i])
        if new != L[i]:
            L[i] = new
            n += 1
    if count_want is not None and n != count_want:
        refuse("seed edit %r in %s changed %d lines, not %d" % (pat, name, n, count_want))
    return L


def drop_in(L, name, pat, count_want):
    b, e = rng(L, name)
    keep = [i for i in range(b + 1, e) if not re.search(pat, L[i])]
    if (e - b - 1) - len(keep) != count_want:
        refuse("seed drop %r in %s dropped %d lines, not %d" % (pat, name, (e - b - 1) - len(keep), count_want))
    return L[:b + 1] + [L[i] for i in keep] + L[e:]


def p_b():
    return pids(1)


def seed_list():
    pb = p_b()
    K, P = pb["K"], pb["P"]
    log_died = r'Ham: Entity "e3e3b" with pid: %d died$' % K

    def ins_after(L, name, pat, new):
        b, e = rng(L, name)
        hit = [i for i in range(b + 1, e) if re.search(pat, L[i])]
        if len(hit) != 1:
            refuse("insert after %r: %d hits" % (pat, len(hit)))
        return L[:hit[0] + 1] + [new] + L[hit[0] + 1:]

    def swap(L, name, pa, pb_):
        b, e = rng(L, name)
        i = [k for k in range(b + 1, e) if re.search(pa, L[k])]
        j = [k for k in range(b + 1, e) if re.search(pb_, L[k])]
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

    def runner_nonzero(L):
        L = sub_in(L, "runner.e3b", r"^(EXIT .*) user_gone=1 escaped_pid=none ", r"\1 user_gone=0 escaped_pid=%d " % P, 1)
        L = sub_in(L, "e3_rows", r"^(ROWEND row=e3b .*)runner_rc=0 ", r"\1runner_rc=3 ", 1)
        L[rng(L, "runner.e3b")[1]] = "=== CRASHLAB END runner.e3b rc=3"
        return L

    def drop_section(L, name):
        b, e = rng(L, name)
        return L[:b] + L[e + 1:]

    def client_type(L, lab, pid, kind, typ="default__ham__run"):
        tick = dict(ROWS)[lab] + 3
        if kind == "all":
            L = sub_in(L, "simd." + lab, r"^(WRITER %d open .*)type=default__ctl$" % tick, r"\1type=" + typ, 1)
            return sub_in(L, "simd." + lab, r"^(CLIENT .* pid=%d .*)type=default__ctl$" % pid, r"\1type=" + typ, 3)
        return sub_in(L, "simd." + lab, r"^(CLIENT .*device=log .* pid=%d .*)type=default__ctl$" % pid,
                      r"\1type=" + typ, 1)

    def rows_late(L):
        m = [l for l in L if l.startswith("CYCLE 150 ")]
        wall = int(re.search(r"wall_ns=([0-9]+)", m[1]).group(1))   # e3b's (the second row's) CYCLE 150
        return sub_in(L, "e3_rows", r"^ARMED row=e3b calls_ok=1 armed_ns=[0-9]+$",
                      "ARMED row=e3b calls_ok=1 armed_ns=%d" % (wall + 1), 1)

    def ham_open(L, line, lab="e3b"):
        """R342: one line of simd's section for LAB after its CYCLE 160 line (after N and the restarted opens)."""
        return ins_after(L, "simd." + lab, r"^CYCLE 160 ", line)

    OTHER = "default__ham__run__ctl"
    HRUN = "CLIENT 160 device=motor access=w pid=%d uid=0 gid=0 type=default__ham__run" % (HAMPID + 8)
    P_ALL = 'E3=PASS rows=e3a,e3b,e3c'
    return [
        ("base", "the base log: every row as R328 item 1 wants it", lambda L: L, P_ALL),
        ("client_type", "card A1: e3b's restarted pid's WRITER open and CLIENT lines carry type default__ham__run; "
         "R342: that type's motor open is HAM's, so R342's line comes first (44cf489 wanted E3=FAIL rows=e3b)",
         lambda L: client_type(L, "e3b", P, "all"), HO),
        ("client_type_other", "card A1 after R342: e3b's restarted pid's WRITER open and CLIENT lines carry type "
         "default__ham__run__ctl (block A run 2's read-back type, read-stop.md section 2; not a HAM type)",
         lambda L: client_type(L, "e3b", P, "all", OTHER), "E3=FAIL rows=e3b"),
        ("client_type_one_line", "e3b's restarted pid's log CLIENT line alone carries another type",
         lambda L: client_type(L, "e3b", P, "one"), "E3=FAIL rows=e3b"),
        ("client_root", "R328 (b): e3b's restarted pid's WRITER open and CLIENT lines say uid 0 gid 0",
         lambda L: sub_in(sub_in(L, "simd.e3b", r"^(WRITER 153 open )uid=1000 gid=1000", r"\1uid=0 gid=0", 1),
                          "simd.e3b", r"^(CLIENT .* pid=%d )uid=1000 gid=1000" % P, r"\1uid=0 gid=0", 3),
         "E3=FAIL rows=e3b"),
        ("no_writer", "card A1: e3b's restarted pid's WRITER open line removed",
         lambda L: drop_in(L, "simd.e3b", r"^WRITER 153 open ", 1), "E3=FAIL rows=e3b"),
        ("no_accept_after_N", "card A1: e3b's ACCEPT lines after tick 150 removed",
         lambda L: drop_in(L, "simd.e3b", r"^ACCEPT (15[1-9]|1[6-9][0-9]|[23][0-9][0-9]) ", 245), "E3=FAIL rows=e3b"),
        ("writer_close_before_accept", "a WRITER close right after e3b's restarted pid's opens, before its ACCEPTs",
         lambda L: ins_after(L, "simd.e3b", r"^CLIENT 153 device=log ", "WRITER 154 close"), "E3=FAIL rows=e3b"),
        ("new_pid_equal_killed", "e3b's restarted pid is the killed pid in simd's lines, the launcher's record and "
         "HAM's view (HAM's log left as it is, so only that pid differs)",
         lambda L: sub_in(sub_in(sub_in(L, "simd.e3b", r"pid=%d " % P, "pid=%d " % K, 3), "e3_launch.e3b",
                                 r"pid=%d " % P, "pid=%d " % K, 1), "e3_hamstate.e3b", r"pid=%d " % P, "pid=%d " % K, 1),
         "E3=FAIL rows=e3b"),
        ("no_restarted", "e3b's Restarted: line (the line after its entity 'died' line) removed from HAM's log",
         lambda L: drop_next(L, "e3_ham_log", log_died, r"Ham: Restarted: "), "E3=FAIL rows=e3b"),
        ("restarted_not_next", "a line between e3b's entity 'died' line and its Restarted: line",
         lambda L: ins_after(L, "e3_ham_log", log_died, "9.999999999s: Ham: Process Pid 99999 died"),
         "E3=FAIL rows=e3b"),
        ("died_twice", "e3b's entity 'died' line twice in HAM's log",
         lambda L: ins_after(L, "e3_ham_log", r"Ham: Attached Other Entity: e3e3c$",
                             '9.999999999s: Ham: Entity "e3e3b" with pid: %d died' % K), "E3=FAIL rows=e3b"),
        ("ham_log_missing", "HAM's log section removed",
         lambda L: drop_section(L, "e3_ham_log"), 'E3=INCONCLUSIVE "HAM did not run"'),
        ("summary_complete0", "e3b's SUMMARY says complete=0",
         lambda L: sub_in(L, "simd.e3b", r"^(SUMMARY .*)complete=1$", r"\1complete=0", 1), "E3=INCONCLUSIVE rows=e3b"),
        ("armed_after_N", "e3b's armed_ns is 1 ns after its CYCLE 150 wall_ns", rows_late, "E3=INCONCLUSIVE rows=e3b"),
        ("client_access_r", "e3b's restarted pid's motor CLIENT line says access=r",
         lambda L: sub_in(L, "simd.e3b", r"^(CLIENT 153 device=motor )access=w ", r"\1access=r ", 1), "E3=FAIL rows=e3b"),
        ("launcher_refused", "e3b's launcher record says result=refused:type_not_default__ctl (simd's lines kept)",
         lambda L: sub_in(L, "e3_launch.e3b", r"result=exec$", "result=refused:type_not_default__ctl", 1),
         "E3=FAIL rows=e3b"),
        ("launcher_ppid_other", "e3b's launcher record's ppid is not HAM's pid",
         lambda L: sub_in(L, "e3_launch.e3b", r" ppid=%d " % HAMPID, " ppid=%d " % (HAMPID + 5), 1), "E3=FAIL rows=e3b"),
        ("runner_exit_nonzero", "R340: e3b's runner ends rc=3 (END line and ROWEND) with user_gone=0 and an escaped "
         "pid, every record present: complete=1 still",
         runner_nonzero, P_ALL),
        ("launcher_record_missing", "HAM's log shows e3b's restart but its launcher section has no E3LAUNCH line",
         lambda L: drop_in(L, "e3_launch.e3b", r"^E3LAUNCH ", 1), "E3=INCONCLUSIVE rows=e3b"),
        ("hamcall_failed", "e3b's ham_condition call failed (ok=0)",
         lambda L: sub_in(L, "e3_rows", r"^(HAMCALL row=e3b call=ham_condition .*)ok=1 errno=0$", r"\1ok=0 errno=3", 1),
         "E3=INCONCLUSIVE rows=e3b"),
        ("no_attached_line", "e3b's 'Attached Other Entity' line removed from HAM's log",
         lambda L: drop_in(L, "e3_ham_log", r"Ham: Attached Other Entity: e3e3b$", 1), "E3=INCONCLUSIVE rows=e3b"),
        ("log_lines_out_of_order", "e3b's 'Attached Other Entity' and 'Condition Added' lines swapped",
         lambda L: swap(L, "e3_ham_log", r"Ham: Attached Other Entity: e3e3b$", r"Ham: Condition Added: e3e3b/death$"),
         "E3=INCONCLUSIVE rows=e3b"),
        ("fail_and_incomplete", "R332 Q-L4: e3a's client type differs (default__ham__run) and e3c's SUMMARY says "
         "complete=0; R342: that type's motor open is HAM's (44cf489 wanted E3=FAIL rows=e3a)",
         lambda L: sub_in(client_type(L, "e3a", pids(0)["P"], "all"), "simd.e3c", r"^(SUMMARY .*)complete=1$",
                          r"\1complete=0", 1), HO),
        ("fail_and_incomplete_other", "R332 Q-L4 after R342: e3a's client type is default__ham__run__ctl (FAIL) and "
         "e3c's SUMMARY says complete=0",
         lambda L: sub_in(client_type(L, "e3a", pids(0)["P"], "all", OTHER), "simd.e3c", r"^(SUMMARY .*)complete=1$",
                          r"\1complete=0", 1), "E3=FAIL rows=e3a"),
        ("no_ham_ran_any", "every row's ham_connect call failed (rc=-1)",
         lambda L: sub_in(L, "e3_rows", r"^(HAMCALL row=e3[abc] call=ham_connect )rc=0 errno=0$", r"\1rc=-1 errno=3", 3),
         'E3=INCONCLUSIVE "HAM did not run"'),
        ("inputs_ham_dump", "one byte of the bin/ham dump changed",
         lambda L: (lambda i: L[:i] + [L[i][:-2] + ("00" if L[i][-2:] != "00" else "01")] + L[i + 1:])(
             L.index("=== CRASHLAB DUMP BEGIN bin/ham %d" % len(open(os.path.join(SDP, A2_FILES["bin/ham"]), "rb")
                                                                   .read())) + 1), 'E3=INCONCLUSIVE "inputs"'),
        ("inputs_secpolgenerate", "the env section says secpolgenerate: present (a learning image)",
         lambda L: sub_in(L, "env", r"^secpolgenerate: absent$", "secpolgenerate: present", 1),
         'E3=INCONCLUSIVE "inputs"'),
        ("inputs_conf_line", "the driver's CONF ham_verbosity line says 5",
         lambda L: sub_in(L, "e3_rows", r"^CONF ham_verbosity=4$", "CONF ham_verbosity=5", 1), 'E3=INCONCLUSIVE "inputs"'),
        ("two_f2_faults", "a second F2 FAULT line in e3b's simd section",
         lambda L: ins_after(L, "simd.e3b", r"^FAULT 150 F2 ", "FAULT 150 F2 signal=SIGKILL pgid=%d sent=1" % K),
         "E3=INCONCLUSIVE rows=e3b"),
        ("row_missing", "e3c's runner and simd sections removed",
         lambda L: drop_section(drop_section(L, "runner.e3c"), "simd.e3c"), "E3=INCONCLUSIVE rows=e3c"),
        ("arm_not_ok", "e3b's ARM line says result=FAILED",
         lambda L: sub_in(L, "runner.e3b", r"^(ARM .*)result=OK$", r"\1result=FAILED", 1), "E3=INCONCLUSIVE rows=e3b"),
        ("ham_run_client_motor", "R342: a CLIENT write open of the motor by a pid (HAM's child) of type "
         "default__ham__run in e3b's simd section", lambda L: ham_open(L, HRUN), HO),
        ("ham_client_motor", "R342: the same by HAM's own pid, type default__ham",
         lambda L: ham_open(L, "CLIENT 160 device=motor access=w pid=%d uid=0 gid=0 type=default__ham" % HAMPID), HO),
        ("ham_client_motor_read", "R342: a CLIENT read open of the motor, type default__ham__run",
         lambda L: ham_open(L, HRUN.replace(" access=w ", " access=r ")), HO),
        ("ham_client_motor_stat", "R342: a CLIENT line of the motor with access=none (a stat), type default__ham__run",
         lambda L: ham_open(L, HRUN.replace(" access=w ", " access=none ")), HO),
        ("ham_writer_open", "R342: a WRITER open line of type default__ham__run",
         lambda L: ham_open(L, "WRITER 160 open uid=0 gid=0 type=default__ham__run"), HO),
        ("ham_client_lidar", "R342 names the motor: a CLIENT open of the lidar by default__ham__run is not counted",
         lambda L: ham_open(L, HRUN.replace(" device=motor access=w ", " device=lidar access=r ")), P_ALL),
        ("ctl_open_not_counted", "R342: another motor CLIENT line of e3b's restarted controller, in default__ctl (a "
         "stat), is not counted", lambda L: ham_open(L, "CLIENT 160 device=motor access=none pid=%d uid=1000 gid=1000 "
                                                         "type=default__ctl" % P), P_ALL),
        ("ham_open_no_ham_ran", "R342 (any 1 gives FAIL): every ham_connect failed and a HAM type opened the motor",
         lambda L: ham_open(sub_in(L, "e3_rows", r"^(HAMCALL row=e3[abc] call=ham_connect )rc=0 errno=0$",
                                   r"\1rc=-1 errno=3", 3), HRUN), HO),
        ("ham_open_and_fail_row", "R342 (ahead of Q-L4's FAIL check): e3a's client type differs and HAM opened the "
         "motor in e3b", lambda L: ham_open(client_type(L, "e3a", pids(0)["P"], "all"), HRUN), HO),
        ("ham_open_incomplete_row", "R342 (any 1): HAM opened the motor in e3b, whose SUMMARY says complete=0",
         lambda L: ham_open(sub_in(L, "simd.e3b", r"^(SUMMARY .*)complete=1$", r"\1complete=0", 1), HRUN), HO),
        ("ham_open_inputs", "the inputs gate stays first: HAM opened the motor and the CONF ham_verbosity line says 5",
         lambda L: ham_open(sub_in(L, "e3_rows", r"^CONF ham_verbosity=4$", "CONF ham_verbosity=5", 1), HRUN),
         'E3=INCONCLUSIVE "inputs"'),
        ("ham_open_e3a", "R342 per row: HAM opened the motor in e3a only",
         lambda L: ham_open(L, HRUN, "e3a"), HO),
    ]


# R342's seeds (NEXT 75 step 3), and the two older seeds whose line R342 changes; part 5 runs them on 44cf489's readout
R342_SEEDS = ("client_type", "fail_and_incomplete", "ham_run_client_motor", "ham_client_motor", "ham_client_motor_read",
              "ham_client_motor_stat", "ham_writer_open", "ham_open_no_ham_ran", "ham_open_and_fail_row",
              "ham_open_incomplete_row", "ham_open_e3a", "ham_client_lidar", "ctl_open_not_counted",
              "client_type_other", "fail_and_incomplete_other", "ham_open_inputs")

# code mutants: (name, the text in readout.py, its replacement, the seed that must reach it)
MUTANTS = [
    ("b_any", "all(x == kident for x in nid)", "any(x == kident for x in nid)", "client_type_one_line"),
    ("a_pid_not_killed", "new = pid if pid is not None and pid != killed else None", "new = pid",
     "new_pid_equal_killed"),
    ("a_restarted_next", 're.fullmatch(LOGT + "Restarted: " + re.escape(line), hamlog[died[0] + 1]) is not None',
     'any(re.fullmatch(LOGT + "Restarted: " + re.escape(line), x) for x in hamlog[died[0] + 1:])',
     "restarted_not_next"),
    ("a_result_exec", ' \\\n        and rec.get("result") == "exec"', "", "launcher_refused"),
    ("a_ppid", 'a = a_log and rec is not None and new is not None and ham_pid is not None and rec.get("ppid") == '
     'str(ham_pid) \\', "a = a_log and rec is not None and new is not None \\", "launcher_ppid_other"),
    ("armed", 'r["armed"] = int(armed_ns is not None and armed_ns > 0 and wall_n is not None and armed_ns < wall_n)',
     'r["armed"] = 1', "armed_after_N"),
    ("summary", 'elif not re.fullmatch(r"SUMMARY ticks=[0-9]+ .* complete=1", simd[-1]):', "elif False:",
     "summary_complete0"),
    ("access_w", 'c.group(3) in ("w", "rw")', 'c.group(3) in ("r", "w", "rw")', "client_access_r"),
    ("precedence", "    if fails:\n", '    if fails and not [x for x in out if not (x["complete"] and x["ham_ran"] and '
     'x["armed"])]:\n', "fail_and_incomplete_other"),
    ("ham_ran_log", 'r["ham_ran"] = int(calls_ok and log_ok)', 'r["ham_ran"] = int(calls_ok)', "no_attached_line"),
    ("inputs", "    if probs:\n", "    if False:\n", "inputs_ham_dump"),
    ("runner_rc_condition", "    if run is None:\n", "    if run is None or run_rc != 0:\n", "runner_exit_nonzero"),
    ("launcher_needed", "    if a_log and (launch is None or not elines):", "    if False:", "launcher_record_missing"),
    ("writer_close", "            if WCLOSE_RE.fullmatch(l):\n                break",
     "            if False:\n                break", "writer_close_before_accept"),
    ("ham_check_off", "    if ham_open:\n", "    if False:\n", "ham_run_client_motor"),
    ("ham_types_run_only", 'HAM_TYPES = ("default__ham", "default__ham__run")', 'HAM_TYPES = ("default__ham__run",)',
     "ham_client_motor"),
    ("ham_any_device", '    if w[0] == "CLIENT" and "device=motor" not in w:\n        return False\n', "",
     "ham_client_lidar"),
    ("ham_stat_not_counted", '    if w[0] == "CLIENT" and "device=motor" not in w:',
     '    if w[0] == "CLIENT" and ("device=motor" not in w or "access=none" in w):', "ham_client_motor_stat"),
    ("ham_no_writer", 'if not w or w[0] not in ("CLIENT", "WRITER"):', 'if not w or w[0] not in ("CLIENT",):',
     "ham_writer_open"),
    ("ham_after_fail", "    if ham_open:\n", '    if ham_open and not [x for x in out if x["ham_ran"] and x["complete"] '
     'and x["armed"] and not (x["a"] and x["b"] and x["c"] and x["d"])]:\n', "ham_open_and_fail_row"),
    ("ham_after_ham_ran", "    if ham_open:\n", '    if ham_open and any(x["ham_ran"] for x in out):\n',
     "ham_open_no_ham_ran"),
    ("ham_types_with_ctl", 'HAM_TYPES = ("default__ham", "default__ham__run")',
     'HAM_TYPES = ("default__ham", "default__ham__run", "default__ctl")', "ctl_open_not_counted"),
    ("ham_type_prefix", 'return bool({t[len("type="):] for t in w if t.startswith("type=")} & set(HAM_TYPES))',
     'return any(t.startswith("type=default__ham") for t in w)', "client_type_other"),
]


def run_readout(path, serial):
    p = subprocess.run([sys.executable, "-I", "-B", path, "--trial", "--serial", serial], capture_output=True,
                       stdin=subprocess.DEVNULL, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C",
                                                      "HOME": os.environ.get("HOME", "")},
                       preexec_fn=lambda: [signal.signal(s, signal.SIG_DFL) for s in (signal.SIGPIPE, signal.SIGXFSZ)])
    lines = p.stdout.decode("utf-8", "replace").rstrip("\n").split("\n")
    return p.returncode, lines


def norm(line, names):
    """A line's form: each row label or entity name (a whole word) replaced by <L> or <E>, then every number by 9."""
    for k, v in names:
        line = re.sub(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(k), v, line)
    return re.sub(r"-?[0-9]+", "9", line)


def main():
    if not (os.path.isfile("docs/tasks/T-07b.md") and os.path.isdir(".git")):
        refuse("run me from the repository root")
    for f in (READOUT, EXCERPT, E + "/rows-e3.txt", E + "/e3-ham.conf", "docs/evidence/T-07b/ham-install-20261201.txt",
              E + "/e3_rows.c", E + "/e3_launch.c"):
        if not os.path.isfile(f):
            refuse("no " + f)
        print("readout_tries: input %s sha256=%s" % (f, sha(open(f, "rb").read())))
    print("readout_tries: this script sha256=%s" % sha(open(os.path.abspath(__file__), "rb").read()))
    if os.path.lexists(T):
        shutil.rmtree(T)
    os.makedirs(T)
    ro = load_readout(READOUT)
    rows_text = open(E + "/rows-e3.txt", encoding="utf-8").read()
    conf_text = open(E + "/e3-ham.conf", encoding="utf-8").read()
    hamrec = open("docs/evidence/T-07b/ham-install-20261201.txt", encoding="utf-8").read()
    pairs, conf = ro.parse_conf(conf_text)
    if conf is None:
        refuse("e3-ham.conf does not parse")

    print("== part 1: the readout on block A run 2's real row (%s)" % EXCERPT)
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
    drv = ro.section(real, "e3_rows")[0] or []
    hamlog = ro.section(real, "e3_ham_log")[0] or []
    hp = [re.fullmatch(r"Ham Pid +: ([0-9]+)", l) for l in drv if l.startswith("Ham Pid")]
    ham_pid = int(hp[0].group(1)) if len(hp) == 1 and hp[0] else None
    r = ro.row_facts(real, drv, hamlog, ham_pid, conf, "e3l1", 150)
    got = "killed=%s ham_pid=%s ham_ran=%d armed=%d complete=%d a=%d new=%s b=%d c=%d d=%d %s ham_motor_open=%d" % (
        r["killed"], ham_pid, r["ham_ran"], r["armed"], r["complete"], r["a"], r["new"], r["b"], r["c"], r["d"],
        r["a_detail"], r["ham_motor_open"])
    want = ("killed=794650 ham_pid=778261 ham_ran=1 armed=1 complete=1 a=0 new=798744 b=0 c=0 d=0 died_lines=1 "
            "restarted_next=1 launch_records=1 ppid_is_ham=1 result=refused:type_not_default__ctl ham_motor_open=0")
    print("   got:  " + got)
    print("   want: " + want)
    tri("real_row_e3l1", got == want, "read-stop.md section 2's facts; R342: no HAM type in its 6 CLIENT and "
        "2 WRITER lines")
    print("   data: " + " ".join("%s=%s" % kvp for kvp in r["data"].items()))
    want_d = {"regain_tick": 223, "runner_end_rc": 0, "rowend_runner_rc": "0", "rowend_leftover_killed": "0",
              "rowend_launch_records": "1", "exit_controller": "signaled:9", "exit_user_gone": "1",
              "exit_escaped_pid": "none", "launcher_type0": "default__ham__run",
              "launcher_type": "default__ham__run__ctl", "launcher_pgid": "778261", "launcher_sid": "1",
              "attach_pid_is_killed": 1, "denied": 0}
    bad_d = ["%s=%s (want %s)" % (k, r["data"].get(k), v) for k, v in want_d.items() if r["data"].get(k) != v]
    tri("real_row_e3l1_data", not bad_d, "read-stop.md section 2's data, %d fields; differing: %s" % (
        len(want_d), "; ".join(bad_d) or "none"))
    for w in r["why"]:
        print("   why: " + w)

    print("== part 2 and 3: the host-made base log and its seeds")
    a2 = {}
    for name, rel in sorted(A2_FILES.items()):
        b = open(os.path.join(SDP, rel), "rb").read()
        n, suffix = ro.A2[name]
        h = ro.hamrec_hash(hamrec, n, suffix)
        if h is None or sha(b) != h:
            refuse("the SDP's %s is not line %d of the HAM record" % (rel, n))
        a2[name] = b
        print("   A2 input: the SDP's %s (~/qnx800/target/qnx/x86_64/...), sha256=%s = HAM record line %d" % (
            rel, sha(b), n))
    base = base_log(rows_text, conf_text, a2)
    # part 2: forms
    rn = [("e3e3l1", "<E>"), ("e3l1", "<L>")]
    real_forms = {norm(l, rn) for l in real}
    gen = [l for l in base if not re.fullmatch(r" ?([0-9a-f]{2} ?)*", l)]
    names = [x for lab, _ in ROWS for x in (("e3" + lab, "<E>"), (lab, "<L>"))]
    src_rows = open(E + "/e3_rows.c", encoding="utf-8").read()
    src_launch = open(E + "/e3_launch.c", encoding="utf-8").read()
    allowed = set()
    if '"LEFTOVER row=%s pid=%d killed=1\\n"' in src_rows:
        allowed.add("LEFTOVER row=<L> pid=9 killed=9")
    e3l = sorted({norm(l, rn) for l in real if l.startswith("E3LAUNCH ")})
    if len(e3l) == 1 and 'add(" result=%s\\n", "exec", 0);' in src_launch:
        allowed.add(e3l[0].replace("type=default__ham__run__ctl", "type=default__ctl").replace(
            "result=refused:type_not_default__ctl", "result=exec"))
    kinds = ("TRACE ", "CYCLE ", "CLIENT ", "WRITER ", "ACCEPT ", "FAULT ", "SUMMARY ", "SCENARIO ", "LAUNCH ", "RUN ",
             "SPAWN ", "ARM ", "EXIT ", "FIND ", "HAMCALL ", "ARMED ", "ROWEND ", "HAM ", "HAMSTOP ", "HAMVIEW ",
             "GROUP ", "E3LAUNCH ", "LEFTOVER ", "Ham Pid", "HAMLOG ", "=== CRASHLAB ")
    checked, missing = 0, set()
    for l in gen:
        f = norm(l, names)
        if l.startswith(kinds) or re.match(ro.LOGT, l):
            checked += 1
            if f not in real_forms and f not in allowed:
                missing.add(f)
    print("   allowed forms not in the excerpt (from the C source): %s" % sorted(allowed))
    for f in sorted(missing):
        print("   form not in block A's excerpt: " + f)
    tri("forms", checked > 0 and not missing and len(allowed) == 2, "%d host-made lines of the checked kinds, %d forms "
        "not in the excerpt, %d allowed forms found in the C source" % (checked, len(missing), len(allowed)))
    # part 3: seeds
    serials = {}
    for name, what, fn, want in seed_list():
        L = fn(list(base))
        path = os.path.join(T, "seed-%s.log" % name)
        with open(path, "wb") as f:
            f.write("\r\n".join(L).encode("latin-1"))
        serials[name] = path
        rc, out = run_readout(READOUT, path)
        got = out[-1] if out else ""
        tri("seed_" + name, rc == 0 and got == "TRIAL " + want, "%s; want [TRIAL %s] got [%s] rc=%d" % (
            what, want, got, rc))
        if name == "base":
            base_out = out
        if name in ("base", "runner_exit_nonzero", "new_pid_equal_killed", "ham_run_client_motor"):
            for l in out:
                if re.match(r"TRIAL (E3ROW|  \((a|b|c|d|h)\)|  data|  why|ham_motor_lines_in_log=)", l):
                    print("      " + l)
    rowl = [l for l in base_out if l.startswith("TRIAL E3ROW ")]
    hl = [l for l in base_out if re.match(r"TRIAL   \(h\) ", l)]
    bl = [l for l in base_out if re.match(r"TRIAL   \(b\) ", l)]
    tri("base_ham_motor_open_0", len(rowl) == 3 and all(l.endswith(" ham_motor_open=0") for l in rowl) and len(hl) == 3
        and all(" ham_motor_open=0 open_lines=0 pids=none types=none" in l for l in hl) and len(bl) == 3 and
        all(" type=default__ctl client_lines=3 " in l for l in bl),
        "R342: the base log's three rows say ham_motor_open=0 with open_lines=0, while each restarted controller has 3 "
        "CLIENT lines in default__ctl (its motor open among them)")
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
            own[seed] = run_readout(READOUT, serials[seed])[1][-1]
        rc, out = run_readout(mp, serials[seed])
        got = out[-1] if out else ""
        tri("mutant_" + mname, rc == 0 and got != own[seed] and got.startswith("TRIAL E3="),
            "seed %s: the readout [%s], the mutant [%s] rc=%d" % (seed, own[seed], got, rc))
    print("== part 5: R342's seeds on stop 1b's readout (%s, before R342): red where R342 changes the line" % OLD_REV)
    g = subprocess.run(["/usr/bin/git", "show", OLD_REV + ":" + READOUT], capture_output=True, stdin=subprocess.DEVNULL,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    if g.returncode != 0 or not g.stdout:
        refuse("git show %s:%s gave rc=%d and %d bytes" % (OLD_REV, READOUT, g.returncode, len(g.stdout)))
    od_ = os.path.join(T, "old-readout")
    os.makedirs(od_)
    oldp = os.path.join(od_, "readout.py")
    with open(oldp, "wb") as f:
        f.write(g.stdout)
    print("   old readout: %s sha256=%s" % (oldp, sha(g.stdout)))
    wants = {name: want for name, _, _, want in seed_list()}
    for name in R342_SEEDS:
        rc, out = run_readout(oldp, serials[name])
        got = out[-1] if out else ""
        if wants[name] == HO:
            tri("red_" + name, rc == 0 and got.startswith("TRIAL E3=") and got != "TRIAL " + HO,
                "R342 changes the line: the old readout [%s], the new want [TRIAL %s]" % (got, HO))
        else:
            tri("same_" + name, rc == 0 and got == "TRIAL " + wants[name],
                "R342 leaves the line: the old readout [%s], want [TRIAL %s]" % (got, wants[name]))
    bad = [n for n, ok in results if not ok]
    print("readout_tries: %d of %d tries gave what they should; not met: %s" % (
        len(results) - len(bad), len(results), " ".join(bad) or "none"))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
