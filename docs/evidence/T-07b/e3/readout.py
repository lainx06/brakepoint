#!/usr/bin/env python3
"""throwaway, not product code (T-07b stop 1b; plan section 2.7 with R332 Q-L4 and Q-L5, R340, R342; R328 item 1).

E3's readout. It reads block B's one boot (~/t07b-scratch/e3b/runs/e3-<UTC>: serial.log and run.txt, written by
docs/evidence/T-07b/e3b-run.sh) and prints, per row of docs/evidence/T-07b/e3/rows-e3.txt, R328 item 1's four facts and
the data beside them, then `E3=PASS`, `E3=FAIL` or `E3=INCONCLUSIVE` as its last line. Read only; no QEMU, no network,
no AI; stdlib only; git by its absolute path, read commands only. The serial log is read as bytes, split at \\n, one
trailing \\r removed from each line (CLAUDE.md, T-01b).

Inputs (a failed one gives `E3=INCONCLUSIVE "inputs"`: the run is not of E3's set-up, so it says nothing about E3):
- the run: run.txt's `image=e3`, `done_lines=1`, and its `serial_sha256` equal to serial.log's (not read with --trial);
- exactly one `=== CRASHLAB DONE rc=<n>` line, and the env section's `secpolgenerate: absent` (block B's image enforces
  the policy; a learning image has secpolgenerate);
- the od dumps the autorun printed (plan 2.8, A2 repeated): bin/ham, bin/hamctrl and lib/libham.so.2 equal to lines 51,
  53 and 47 of docs/evidence/T-07b/ham-install-20261201.txt; e3/e3-ham.conf and e3/rows.txt equal to the committed
  files; e3/image the one line `e3`;
- the driver's CONF lines (section e3_rows) are the configuration file's seven key=value lines, in its order;
- rows-e3.txt holds three rows.

Per row (label L, N from rows-e3.txt; entity = entity_prefix + L; `<killed>` = the runner's SPAWN controller_pid;
`<line>` = the configuration file's restart_line), in R332 Q-L4's order:
- `E3ROW L N=<n> killed_pid=<p> armed_before_N=<0|1> complete=<0|1> ham_ran=<0|1> ham_motor_open=<0|1>`:
  - armed_before_N=1: the driver's one `ARMED row=L` line has armed_ns > 0 and below simd's CYCLE N wall_ns (plan 2.1
    step 4: the same CLOCK_MONOTONIC);
  - complete=1 (R340): simd's section (begun and ended) ends with `SUMMARY ... complete=1` and has exactly one F2 FAULT
    line, `FAULT N F2 signal=SIGKILL pgid=<n> sent=1`; the runner's section (begun and ended) has exactly one SPAWN
    line, exactly one `ARM ... result=OK` line and exactly one EXIT line; and when HAM's log shows the restart ((a)'s
    two log lines) the launcher's section (begun and ended) holds an E3LAUNCH line. The runner's exit status and its
    EXIT fields are data, never a condition (R340);
  - ham_ran=1 (R340): the driver's HAMCALL lines for L are exactly the five calls in order (ham_attach of the entity
    ok=1, ham_connect rc=0, ham_condition CONDDEATH death ok=1, ham_action_restart restart <line> ok=1,
    ham_disconnect rc=0), and HAM's log has exactly one line each matching
    `^[0-9]+\\.[0-9]{9}s: Ham: Attached Other Entity: <entity>$`, `... Condition Added: <entity>/death$` and
    `... Action Restart Added: <entity>/death/restart$`, in that order;
  - ham_motor_open=1 (R342, also on its own line `(h) L ham_motor_open=<0|1> open_lines= pids= types=`): simd's
    section for L has a CLIENT line of the motor (any access, `none` included) or a WRITER open line whose type is
    default__ham or default__ham__run (read by its words, so a line of another form counts too). The restarted
    controller's lines are in default__ctl and never count;
- (a) `ham_restart=1` (R340): HAM's log has exactly one line `^[0-9]+\\.[0-9]{9}s: Ham: Entity "<entity>" with pid:
  <killed> died$`, the line after it is `^[0-9]+\\.[0-9]{9}s: Ham: Restarted: <line>$`, and the row's launcher section
  holds exactly one E3LAUNCH line, with ppid = HAM's pid (the `Ham Pid` line of /proc/ham/.info that the driver printed
  once after HAM started), pid != <killed> and result=exec. new_pid is that line's pid when it is not <killed> (the pid
  keeps across execv: e3_launch.c); this one check gives (b)-(d) a pid other than the killed one;
- (b) `client=1`: simd's section has at least one CLIENT line of new_pid, and every CLIENT line of new_pid has the uid,
  gid and type of the killed controller's CLIENT lines (all of which must agree on one uid, gid and type);
- (c) `writer=1`: a `WRITER <t> open uid= gid= type=` line with, as the next line of the section, a CLIENT line of the
  same tick t, device=motor, access w or rw, pid=new_pid, the WRITER's uid, gid and type, which are the killed
  controller's (docs/trace-format.md, CLIENT: a motor write open is a WRITER line, then its CLIENT line);
- (d) `accept=1 c=<tick>`: after such a WRITER open and before the next `WRITER <t> close` line, an ACCEPT line at a
  tick c > N; c is the first such tick (taken over new_pid's WRITER opens in order).
- data, no rule (in emulation): c - N; R_regain by R332 Q-L5 (a tick: N + lease - 1 + ceil(|v| / dv_brk), v the TRACE
  v_um_s of tick N + lease - 1, lease, tick_ns and brake_mm_s2 from SCENARIO, dv_brk = brake_mm_s2 x 1000 x tick_ns /
  10^9 um/s per tick) and its margin R_regain - c; the largest wall_ns - deadline_ns of CYCLE N .. c; the runner's END
  rc, the driver's ROWEND fields, the runner's EXIT fields; the launcher record's types, ids, group and session; the
  attach pid against <killed>; DENIED lines; pids with CLIENT lines other than the runner's, <killed> and new_pid.
Last line, R332 Q-L4's precedence: `E3=INCONCLUSIVE "inputs"` when an input check failed; else `E3=FAIL "HAM opened
the motor"` when any row has ham_motor_open=1 (R342: any 1 gives it, ahead of Q-L4's FAIL check, and read here as
ahead of "HAM did not run" too); else `E3=INCONCLUSIVE "HAM did not run"` when no row has ham_ran=1; else
`E3=FAIL rows=<labels>` when a row with ham_ran=1, complete=1 and armed_before_N=1 lacks any of (a)-(d); else
`E3=INCONCLUSIVE rows=<labels>` naming each row that is not complete=1, has ham_ran=0 or has armed_before_N=0; else
`E3=PASS rows=<labels>`.

Usage (repository root):
  python3 -I -B docs/evidence/T-07b/e3/readout.py --rev <commit> --run <e3 run folder>
    rows-e3.txt, e3-ham.conf and the HAM record are read from git at <commit>, and this file must be its blob there.
  python3 -I -B docs/evidence/T-07b/e3/readout.py --trial --serial <file>
    for the builder's tries on host-made logs only (docs/evidence/T-07b/e3/readout_tries.py): the three inputs from
    the working tree, no run.txt, no rev check; every line starts with TRIAL; never a record.
Exit: 0 when it printed an E3= line; 2 on a usage error or an unreadable file.
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys

GIT = "/usr/bin/git"
SELF_PATH = "docs/evidence/T-07b/e3/readout.py"
ROWS_PATH = "docs/evidence/T-07b/e3/rows-e3.txt"
CONF_PATH = "docs/evidence/T-07b/e3/e3-ham.conf"
HAMREC_PATH = "docs/evidence/T-07b/ham-install-20261201.txt"
IMAGE = "e3"
# the A2 dumps: the record line each must equal, and the path its line names (plan 2.8)
A2 = {"bin/ham": (51, "/target/qnx/x86_64/usr/sbin/ham"), "bin/hamctrl": (53, "/target/qnx/x86_64/usr/sbin/hamctrl"),
      "lib/libham.so.2": (47, "/target/qnx/x86_64/usr/lib/libham.so.2")}
CONF_KEYS = ("ham_log", "ham_verbosity", "ham_launcher", "entity_prefix", "condition", "restart_line", "rearm")
LOGT = r"[0-9]+\.[0-9]{9}s: Ham: "
CLIENT_RE = re.compile(r"CLIENT ([0-9]+) device=(motor|lidar|log) access=(r|w|rw|none) pid=([0-9]+) uid=(-?[0-9]+) "
                       r"gid=(-?[0-9]+) type=(\S+)")
WOPEN_RE = re.compile(r"WRITER ([0-9]+) open uid=(-?[0-9]+) gid=(-?[0-9]+) type=(\S+)")
WCLOSE_RE = re.compile(r"WRITER ([0-9]+) close")
HAM_TYPES = ("default__ham", "default__ham__run")   # R342: HAM's two types, which must never open the motor
ACCEPT_RE = re.compile(r"ACCEPT ([0-9]+) ([0-9]+) (-?[0-9]+)")
CYCLE_RE = re.compile(r"CYCLE ([0-9]+) deadline_ns=([0-9]+) wall_ns=([0-9]+) done_ns=([0-9]+) msgs=([0-9]+)")
TRACE_RE = re.compile(r"TRACE ([0-9]+) (-?[0-9]+) (-?[0-9]+) (-?[0-9]+) (IDLE|OK|EXPIRED|DISCONNECTED) .* ([0-9]+)")
KV_RE = re.compile(r"[A-Za-z_0-9]+=\S*")   # ROWEND has N=


def sha(b):
    return hashlib.sha256(b).hexdigest()


def tilde(p):
    h = os.environ.get("HOME", "").rstrip("/")
    return p.replace(h, "~") if h.startswith("/") else p


def git(*args):
    p = subprocess.run([GIT] + list(args), capture_output=True, stdin=subprocess.DEVNULL,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    return p.returncode, p.stdout


def kv(words):
    """{key: value} of a list of key=value words; None if a word is not in that form or a key repeats."""
    out = {}
    for w in words:
        if not KV_RE.fullmatch(w):
            return None
        k, v = w.split("=", 1)
        if k in out:
            return None
        out[k] = v
    return out


def serial_lines(data):
    lines = data.decode("latin-1").split("\n")
    return [l[:-1] if l.endswith("\r") else l for l in lines]


def ham_motor_line(line):
    """R342: a CLIENT line of the motor (any access, a stat's `none` included) or a WRITER open line whose type is one
    of HAM_TYPES. Read by its words, not by CLIENT_RE, so a line of another form is counted too."""
    w = line.split()
    if not w or w[0] not in ("CLIENT", "WRITER"):
        return False
    if w[0] == "CLIENT" and "device=motor" not in w:
        return False
    if w[0] == "WRITER" and w[2:3] != ["open"]:
        return False
    return bool({t[len("type="):] for t in w if t.startswith("type=")} & set(HAM_TYPES))


def section(lines, name):
    """The lines of section NAME when it begins exactly once and ends once after that (`=== CRASHLAB END NAME rc=<n>`);
    else None. Also its END rc (an int) or None."""
    b = [i for i, l in enumerate(lines) if l == "=== CRASHLAB BEGIN " + name]
    endre = re.compile(r"=== CRASHLAB END %s rc=(-?[0-9]+)" % re.escape(name))
    e = [i for i, l in enumerate(lines) if endre.fullmatch(l)]
    if len(b) != 1 or len(e) != 1 or e[0] < b[0]:
        return None, None
    return lines[b[0] + 1:e[0]], int(endre.fullmatch(lines[e[0]]).group(1))


def dumps(lines):
    """{name: [(declared size, bytes or None, the first line that is not od output)]} of every DUMP section."""
    out, i = {}, 0
    while i < len(lines):
        m = re.fullmatch(r"=== CRASHLAB DUMP BEGIN (\S+) ([0-9]+)", lines[i])
        if not m:
            i += 1
            continue
        name, size, data, bad = m.group(1), int(m.group(2)), bytearray(), None
        i += 1
        while i < len(lines) and lines[i] != "=== CRASHLAB DUMP END %s" % name:
            l = lines[i].strip()
            if l and re.fullmatch(r"[0-9a-f]{2}( [0-9a-f]{2})*", l):
                data += bytes.fromhex(l)
            elif l and bad is None:
                bad = "line %d: %s" % (i + 1, l[:60])
            i += 1
        out.setdefault(name, []).append((size, bytes(data) if i < len(lines) else None, bad))
        i += 1
    return out


def parse_rows(text):
    rows = []
    for l in text.split("\n"):
        if l.startswith("#") or not l.strip():
            continue
        w = l.split()
        if len(w) != 3 or not re.fullmatch(r"[A-Za-z0-9_-]{1,24}", w[0]) or not re.fullmatch(r"[0-9]{1,6}", w[2]):
            return None
        rows.append((w[0], w[1], int(w[2])))
    return rows


def parse_conf(text):
    """The configuration file's key=value lines, in order, and {key: value}; None if a key is unknown or repeats."""
    pairs = []
    for l in text.split("\n"):
        if l.startswith("#") or not l.strip():
            continue
        if "=" not in l:
            return None, None
        pairs.append(tuple(l.split("=", 1)))
    d = dict(pairs)
    if sorted(d) != sorted(CONF_KEYS) or len(d) != len(pairs):
        return None, None
    return pairs, d


def hamrec_hash(text, n, suffix):
    lines = text.split("\n")
    m = re.fullmatch(r"([0-9a-f]{64})  (~?/\S+)", lines[n - 1]) if 0 < n <= len(lines) else None
    return m.group(1) if m is not None and m.group(2).endswith(suffix) else None


def inputs(sl, rows_text, conf_text, hamrec_text, run_problems):
    """The input problems (an empty list when every input check passed), and the parsed rows and configuration."""
    probs = list(run_problems)
    done = [l for l in sl if re.fullmatch(r"=== CRASHLAB DONE rc=-?[0-9]+", l)]
    if len(done) != 1:
        probs.append("DONE lines: %d (one wanted)" % len(done))
    env, _ = section(sl, "env")
    if env is None or env.count("secpolgenerate: absent") != 1:
        probs.append("the env section has not exactly one 'secpolgenerate: absent' line (block B enforces its policy)")
    dm = dumps(sl)
    want = {"e3/e3-ham.conf": conf_text.encode("utf-8"), "e3/rows.txt": rows_text.encode("utf-8"),
            "e3/image": (IMAGE + "\n").encode("utf-8")}
    for name, (n, suffix) in sorted(A2.items()):
        h = hamrec_hash(hamrec_text, n, suffix)
        if h is None:
            probs.append("line %d of the HAM record does not name ...%s with a SHA-256" % (n, suffix))
        want[name] = h
    for name in sorted(want):
        got = dm.get(name, [])
        if len(got) != 1:
            probs.append("dump %s: %d dumps (one wanted)" % (name, len(got)))
            continue
        size, data, bad = got[0]
        if data is None or bad is not None or size != len(data):
            probs.append("dump %s: not whole (declared %d bytes, read %s; %s)" % (
                name, size, None if data is None else len(data), bad))
            continue
        if name in A2:
            same = want[name] is not None and sha(data) == want[name]
            what = "A2, HAM record line %d" % A2[name][0]
        else:
            same = data == want[name]
            what = "the committed file" if name != "e3/image" else "the line " + IMAGE
        if not same:
            probs.append("dump %s: not the file it must be (%s)" % (name, what))
    pairs, conf = parse_conf(conf_text)
    rows = parse_rows(rows_text)
    if conf is None:
        probs.append("the configuration file does not hold each of the seven keys once")
    if rows is None or len(rows) != 3:
        probs.append("rows-e3.txt does not hold three rows")
    drv, _ = section(sl, "e3_rows")
    if drv is None:
        probs.append("the e3_rows section is missing or not whole")
    elif pairs is not None and [l for l in drv if l.startswith("CONF ")] != ["CONF %s=%s" % p for p in pairs]:
        probs.append("the driver's CONF lines are not the configuration file's key=value lines")
    return probs, rows or [], conf or {}


def row_facts(sl, drv, hamlog, ham_pid, conf, label, n):
    r = {"label": label, "N": n, "why": []}
    why = r["why"].append
    entity = conf.get("entity_prefix", "?") + label
    line = conf.get("restart_line", "?")
    run, run_rc = section(sl, "runner." + label)
    simd, _ = section(sl, "simd." + label)
    launch, _ = section(sl, "e3_launch." + label)
    state, _ = section(sl, "e3_hamstate." + label)
    # the runner's records
    spawn = [l for l in run or [] if l.startswith("SPAWN ")]
    arm = [l for l in run or [] if l.startswith("ARM ")]
    exit_ = [l for l in run or [] if l.startswith("EXIT ")]
    killed = None
    if len(spawn) == 1:
        m = re.search(r" controller_pid=([0-9]+)( |$)", spawn[0])
        killed = int(m.group(1)) if m else None
    r["killed"] = killed
    # simd's records
    simd = simd or []
    # R342: HAM never opens the motor itself
    hopen = [l for l in simd if ham_motor_line(l)]
    r["ham_motor_open"] = int(len(hopen) > 0)
    r["ham_open_detail"] = "open_lines=%d pids=%s types=%s" % (
        len(hopen), ",".join(sorted({w[4:] for l in hopen for w in l.split() if w.startswith("pid=")})) or "none",
        ",".join(sorted({w[5:] for l in hopen for w in l.split() if w.startswith("type=")})) or "none")
    if hopen:
        why("(h) R342: a HAM type opened the motor: %s" % r["ham_open_detail"])
    f2 = [l for l in simd if l.startswith("FAULT ") and l.split()[2:3] == ["F2"]]
    cyc = [CYCLE_RE.fullmatch(l) for l in simd if l.startswith("CYCLE %d " % n)]
    cycles = {}
    for l in simd:
        m = CYCLE_RE.fullmatch(l)
        if m:
            cycles.setdefault(int(m.group(1)), []).append((int(m.group(2)), int(m.group(3))))
    # (a)'s two log lines (also the condition for the launcher's record in complete)
    died_re = re.compile(LOGT + r'Entity "%s" with pid: %s died' % (re.escape(entity), killed))
    died = [i for i, l in enumerate(hamlog) if died_re.fullmatch(l)]
    restarted_next = len(died) == 1 and died[0] + 1 < len(hamlog) and \
        re.fullmatch(LOGT + "Restarted: " + re.escape(line), hamlog[died[0] + 1]) is not None
    a_log = killed is not None and len(died) == 1 and restarted_next
    elines = [l for l in launch or [] if l.startswith("E3LAUNCH ")]
    # complete (R340)
    c_ok = True
    if run is None:
        c_ok = False
        why("complete: the runner's section is missing or not whole")
    elif len(spawn) != 1 or killed is None or len(arm) != 1 or not arm[0].endswith(" result=OK") or len(exit_) != 1:
        c_ok = False
        why("complete: the runner's section has SPAWN %d, ARM %d (result=OK: %s), EXIT %d" % (
            len(spawn), len(arm), "yes" if len(arm) == 1 and arm[0].endswith(" result=OK") else "no", len(exit_)))
    if not simd:
        c_ok = False
        why("complete: simd's section is missing or not whole")
    elif not re.fullmatch(r"SUMMARY ticks=[0-9]+ .* complete=1", simd[-1]):
        c_ok = False
        why("complete: simd's section does not end with SUMMARY ... complete=1")
    if simd and (len(f2) != 1 or not re.fullmatch(r"FAULT %d F2 signal=SIGKILL pgid=[0-9]+ sent=1" % n, f2[0])):
        c_ok = False
        why("complete: simd's F2 FAULT lines are not the one 'FAULT %d F2 signal=SIGKILL pgid=<n> sent=1' (%d)" % (
            n, len(f2)))
    if a_log and (launch is None or not elines):
        c_ok = False
        why("complete: HAM's log shows the restart but the launcher's record is missing")
    r["complete"] = int(c_ok)
    # armed_before_N
    armed = [l for l in drv if l.startswith("ARMED row=%s " % label)]
    m = re.fullmatch(r"ARMED row=\S+ calls_ok=([01]) armed_ns=([0-9]+)", armed[0]) if len(armed) == 1 else None
    armed_ns = int(m.group(2)) if m else None
    wall_n = int(cyc[0].group(3)) if len(cyc) == 1 and cyc[0] is not None else None
    r["armed"] = int(armed_ns is not None and armed_ns > 0 and wall_n is not None and armed_ns < wall_n)
    if not r["armed"]:
        why("armed_before_N: armed_ns=%s, CYCLE %d wall_ns=%s" % (armed_ns, n, wall_n))
    # ham_ran (R340)
    calls = [l for l in drv if l.startswith("HAMCALL row=%s " % label)]
    pre = re.escape("HAMCALL row=%s call=" % label)
    want_calls = [pre + r"ham_attach entity=%s pid=[0-9]+ ok=1 errno=-?[0-9]+" % re.escape(entity),
                  pre + r"ham_connect rc=0 errno=-?[0-9]+",
                  pre + r"ham_condition type=CONDDEATH name=death ok=1 errno=-?[0-9]+",
                  pre + r"ham_action_restart name=restart line=%s flags=0 ok=1 errno=-?[0-9]+" % re.escape(line),
                  pre + r"ham_disconnect rc=0 errno=-?[0-9]+"]
    calls_ok = len(calls) == 5 and all(re.fullmatch(w, c) is not None for w, c in zip(want_calls, calls))
    logpos = []
    for pat in ("Attached Other Entity: %s", "Condition Added: %s/death", "Action Restart Added: %s/death/restart"):
        hit = [i for i, l in enumerate(hamlog) if re.fullmatch(LOGT + re.escape(pat % entity), l)]
        logpos.append(hit[0] if len(hit) == 1 else None)
    log_ok = None not in logpos and logpos == sorted(logpos)
    r["ham_ran"] = int(calls_ok and log_ok)
    if not calls_ok:
        why("ham_ran: the HAMCALL lines are not the five successful calls in order (%d lines)" % len(calls))
    if not log_ok:
        why("ham_ran: HAM's log lines Attached/Condition Added/Action Restart Added for %s: %s" % (
            entity, ["none or more than one" if p is None else "line %d" % (p + 1) for p in logpos]))
    m = re.match(pre + r"ham_attach entity=\S+ pid=([0-9]+) ", calls[0]) if calls else None
    r["attach_pid"] = int(m.group(1)) if m else None
    # (a)
    rec = kv(elines[0].split()[1:]) if len(elines) == 1 else None
    pid = int(rec["pid"]) if rec and re.fullmatch(r"[0-9]+", rec.get("pid", "")) else None
    new = pid if pid is not None and pid != killed else None
    a = a_log and rec is not None and new is not None and ham_pid is not None and rec.get("ppid") == str(ham_pid) \
        and rec.get("result") == "exec"
    r["a"], r["new"], r["rec"] = int(a), new, rec or {}
    r["a_detail"] = "died_lines=%d restarted_next=%d launch_records=%d ppid_is_ham=%d result=%s" % (
        len(died), int(restarted_next), len(elines), int(bool(rec) and ham_pid is not None and
                                                         rec.get("ppid") == str(ham_pid)), (rec or {}).get("result"))
    if not a:
        why("(a): %s new_pid=%s" % (r["a_detail"], new))
    # (b)
    clients = [CLIENT_RE.fullmatch(l) for l in simd if l.startswith("CLIENT ")]
    clients = [m for m in clients if m]
    kid = {(m.group(5), m.group(6), m.group(7)) for m in clients if killed is not None and int(m.group(4)) == killed}
    kident = next(iter(kid)) if len(kid) == 1 else None
    nid = [(m.group(5), m.group(6), m.group(7)) for m in clients if new is not None and int(m.group(4)) == new]
    r["kident"], r["nident"], r["nclients"] = kident, (nid[0] if nid else None), len(nid)
    b = new is not None and kident is not None and len(nid) >= 1 and all(x == kident for x in nid)
    r["b"] = int(b)
    if not b:
        why("(b): new_pid=%s CLIENT lines %d, killed's uid/gid/type %s, new %s" % (
            new, len(nid), kident if kident else "not one (%d)" % len(kid), sorted(set(nid))))
    # (c) and (d)
    opens = []
    for i, l in enumerate(simd[:-1]):
        w = WOPEN_RE.fullmatch(l)
        c = CLIENT_RE.fullmatch(simd[i + 1])
        if w and c and new is not None and c.group(1) == w.group(1) and c.group(2) == "motor" and \
                c.group(3) in ("w", "rw") and int(c.group(4)) == new and c.group(5, 6, 7) == w.group(2, 3, 4) and \
                w.group(2, 3, 4) == kident:
            opens.append((i, int(w.group(1))))
    r["c"] = int(bool(opens))
    r["wtick"] = opens[0][1] if opens else None
    if not opens:
        why("(c): no WRITER open paired with a motor w/rw CLIENT line of new_pid=%s with the killed's uid/gid/type" % new)
    ctick = None
    for i, _ in opens:
        for l in simd[i + 2:]:
            if WCLOSE_RE.fullmatch(l):
                break
            m = ACCEPT_RE.fullmatch(l)
            if m and int(m.group(1)) > n:
                ctick = int(m.group(1))
                break
        if ctick is not None:
            break
    r["d"], r["ctick"] = int(ctick is not None), ctick
    if ctick is None:
        why("(d): no ACCEPT at a tick > %d in new_pid's writer session" % n)
    # data
    d = {}
    d["c_minus_N"] = ctick - n if ctick is not None else "none"
    scen = [l for l in simd if l.startswith("SCENARIO ")]
    sk = kv(scen[0].split()[1:]) if len(scen) == 1 else None
    reg = "none"
    try:
        lease, tick_ns, brake = int(sk["lease_ticks"]), int(sk["tick_ns"]), int(sk["brake_mm_s2"])
        tv = [TRACE_RE.fullmatch(l) for l in simd if l.startswith("TRACE %d " % (n + lease - 1))]
        if len(tv) == 1 and tv[0] is not None and brake > 0 and tick_ns > 0:
            v = abs(int(tv[0].group(3)))
            reg = n + lease - 1 + -(-v * 10 ** 9 // (brake * 1000 * tick_ns))
    except (TypeError, KeyError, ValueError):
        pass
    d["regain_tick"] = reg
    d["regain_margin"] = reg - ctick if ctick is not None and reg != "none" else "none"
    late = [dl[1] - dl[0] for t in range(n, (ctick if ctick is not None else n) + 1) for dl in cycles.get(t, [])]
    d["max_lateness_ns_N_to_c"] = max(late) if late and ctick is not None else "none"
    d["runner_end_rc"] = run_rc if run is not None else "none"
    rowend = [l for l in drv if l.startswith("ROWEND row=%s " % label)]
    re_kv = kv(rowend[0].split()[1:]) if len(rowend) == 1 else None
    for k in ("runner_rc", "leftover_killed", "launch_records"):
        d["rowend_" + k] = (re_kv or {}).get(k, "none")
    ek = kv(exit_[0].split()[1:]) if len(exit_) == 1 else None
    for k in ("controller", "user_gone", "escaped_pid", "group_gone"):
        d["exit_" + k] = (ek or {}).get(k, "none")
    for k in ("type0", "type", "uid", "gid", "pgid", "sid"):
        d["launcher_" + k] = r["rec"].get(k, "none")
    d["exec_failed_lines"] = sum(1 for l in launch or [] if l.startswith("E3LAUNCH_EXEC "))
    d["attach_pid_is_killed"] = int(r["attach_pid"] is not None and r["attach_pid"] == killed)
    d["denied"] = sum(1 for l in simd if l.startswith("DENIED "))
    runner_pid = None
    if len(spawn) == 1:
        rp = [l for l in drv if l.startswith("FIND row=%s " % label)]
        m = re.search(r" runner_pid=([0-9]+) ", rp[0]) if len(rp) == 1 else None
        runner_pid = int(m.group(1)) if m else None
    d["other_client_pids"] = ",".join(sorted({m.group(4) for m in clients} - {str(x) for x in (
        runner_pid, killed, new) if x is not None})) or "none"
    grp = [l for l in state or [] if new is not None and l.startswith("GROUP ") and " pid=%d " % new in l]
    d["group_lines"] = len(grp)
    r["data"] = d
    return r


def judge(sl, rows_text, conf_text, hamrec_text, run_problems, say):
    probs, rows, conf = inputs(sl, rows_text, conf_text, hamrec_text, run_problems)
    for p in probs:
        say("inputs problem: " + p)
    say("inputs=%s (%d problems)" % ("OK" if not probs else "FAIL", len(probs)))
    drv = section(sl, "e3_rows")[0] or []
    hamlog = section(sl, "e3_ham_log")[0] or []
    hp = [re.fullmatch(r"Ham Pid +: ([0-9]+)", l) for l in drv if l.startswith("Ham Pid")]
    ham_pid = int(hp[0].group(1)) if len(hp) == 1 and hp[0] else None
    say("ham_pid=%s (the driver's one /proc/ham/.info print after HAM started) ham_log_lines=%d" % (ham_pid, len(hamlog)))
    out = []
    for label, _scn, n in rows:
        r = row_facts(sl, drv, hamlog, ham_pid, conf, label, n)
        out.append(r)
        say("E3ROW %s N=%d killed_pid=%s armed_before_N=%d complete=%d ham_ran=%d ham_motor_open=%d" % (
            label, n, r["killed"], r["armed"], r["complete"], r["ham_ran"], r["ham_motor_open"]))
        say("  (h) %s ham_motor_open=%d %s" % (label, r["ham_motor_open"], r["ham_open_detail"]))
        say("  (a) %s ham_restart=%d new_pid=%s %s" % (label, r["a"], r["new"], r["a_detail"]))
        ni = r["nident"] or ("none", "none", "none")
        ki = r["kident"] or ("none", "none", "none")
        say("  (b) %s client=%d new_pid=%s uid=%s gid=%s type=%s client_lines=%d killed_uid=%s killed_gid=%s "
            "killed_type=%s" % ((label, r["b"], r["new"]) + ni + (r["nclients"],) + ki))
        say("  (c) %s writer=%d tick=%s" % (label, r["c"], r["wtick"] if r["wtick"] is not None else "none"))
        say("  (d) %s accept=%d c=%s" % (label, r["d"], r["ctick"] if r["ctick"] is not None else "none"))
        say("  data %s %s" % (label, " ".join("%s=%s" % kvp for kvp in r["data"].items())))
        for w in r["why"]:
            say("  why %s %s" % (label, w))
    labels = lambda rs: ",".join(r["label"] for r in rs)  # noqa: E731
    say("ham_motor_lines_in_log=%d (data: R342's lines anywhere in the serial log, sections or not)" % sum(
        1 for l in sl if ham_motor_line(l)))
    if probs:
        return 'E3=INCONCLUSIVE "inputs"'
    ham_open = [r for r in out if r["ham_motor_open"]]
    if ham_open:
        return 'E3=FAIL "HAM opened the motor"'
    if not any(r["ham_ran"] for r in out):
        return 'E3=INCONCLUSIVE "HAM did not run"'
    fails = [r for r in out if r["ham_ran"] and r["complete"] and r["armed"] and not (r["a"] and r["b"] and r["c"]
                                                                                       and r["d"])]
    if fails:
        return "E3=FAIL rows=%s" % labels(fails)
    incon = [r for r in out if not (r["complete"] and r["ham_ran"] and r["armed"])]
    if incon:
        return "E3=INCONCLUSIVE rows=%s" % labels(incon)
    return "E3=PASS rows=%s" % labels(out)


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev")
    ap.add_argument("--run")
    ap.add_argument("--trial", action="store_true")
    ap.add_argument("--serial")
    a = ap.parse_args(argv)
    pfx = "TRIAL " if a.trial else ""

    def say(s):
        print(pfx + s)

    me = open(os.path.abspath(__file__), "rb").read()
    run_problems = []
    if a.trial:
        if not a.serial or a.run or a.rev:
            print("readout: usage: --trial --serial <file>")
            return 2
        try:
            texts = [open(p, "rb").read().decode("utf-8") for p in (ROWS_PATH, CONF_PATH, HAMREC_PATH)]
        except OSError as e:
            print("readout: cannot read the working tree's inputs (%s); run from the repository root" % e)
            return 2
        serial = a.serial
        say("readout: TRIAL on a host-made log, never a record; script_sha256=%s; inputs from the working tree" % sha(me))
    else:
        if not a.rev or not a.run or a.serial:
            print("readout: usage: --rev <commit> --run <e3 run folder>")
            return 2
        rc, o = git("rev-parse", "--verify", a.rev + "^{commit}")
        rev = o.decode().strip() if rc == 0 else None
        at_rev = None
        if rev is not None:
            rc, at_rev = git("cat-file", "blob", "%s:%s" % (rev, SELF_PATH))
            at_rev = at_rev if rc == 0 else None
        state = "absent" if at_rev is None else "same" if at_rev == me else "differs"
        say("readout: rev=%s script_sha256=%s script_at_rev=%s" % (rev, sha(me), state))
        if state != "same":
            print("readout: this file is not the blob of %s at --rev" % SELF_PATH)
            return 2
        texts = []
        for p in (ROWS_PATH, CONF_PATH, HAMREC_PATH):
            rc, b = git("cat-file", "blob", "%s:%s" % (rev, p))
            if rc != 0:
                print("readout: no %s at %s" % (p, rev))
                return 2
            texts.append(b.decode("utf-8"))
            say("readout: input %s at %s sha256=%s" % (p, rev[:12], sha(b)))
        serial = os.path.join(a.run, "serial.log")
        try:
            runtxt = open(os.path.join(a.run, "run.txt"), "rb").read().decode("utf-8")
        except OSError as e:
            print("readout: cannot read run.txt (%s)" % e)
            return 2
        f = dict(l.split("=", 1) for l in runtxt.split("\n") if re.match(r"[a-z_0-9]+=", l))
        say("readout: run=%s run_txt_sha256=%s" % (tilde(os.path.abspath(a.run)), sha(runtxt.encode("utf-8"))))
        if f.get("image") != IMAGE:
            run_problems.append("run.txt's image is %s, not %s" % (f.get("image"), IMAGE))
        if f.get("done_lines") != "1":
            run_problems.append("run.txt's done_lines is %s, not 1" % f.get("done_lines"))
        try:
            sb = open(serial, "rb").read()
        except OSError as e:
            print("readout: cannot read serial.log (%s)" % e)
            return 2
        if f.get("serial_sha256") != sha(sb):
            run_problems.append("run.txt's serial_sha256 is not serial.log's")
    try:
        sb = open(serial, "rb").read()
    except OSError as e:
        print("readout: cannot read the serial log (%s)" % e)
        return 2
    sl = serial_lines(sb)
    say("readout: serial=%s sha256=%s bytes=%d lines=%d" % (tilde(os.path.abspath(serial)), sha(sb), len(sb), len(sl)))
    say(judge(sl, texts[0], texts[1], texts[2], run_problems, say))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
