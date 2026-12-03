#!/usr/bin/env python3
"""throwaway, not product code (T-07b stop 3b, NEXT 80; stop-3-design.md section (g) with R346; R328 item 1, R340,
R342, R345 Q-S2-1).

Stop 3b's readout: A5 as R346 fixes it. It reads the block's two boots (~/t07b-scratch/stop3/runs/<x>-<UTC>: serial.log
and run.txt, written by docs/evidence/T-07b/t07b-run.sh), the build record and the clone's manifest beside them
(~/t07b-scratch/stop3/records/build-t07b.txt and clone-ref-deploy-manifest.txt, written by build-t07b.sh), and prints,
per F8 row of the committed row lists, E3's four facts and the data beside them, then `A5=PASS`, `A5=FAIL` or
`A5=INCONCLUSIVE` as its last line. Read only; no QEMU, no network, no AI; stdlib only; git by its absolute path, read
commands only. Serial logs are read as bytes, split at \\n, one trailing \\r removed from each line (CLAUDE.md, T-01b).
The F8 rows are the rows of stop3/rows/t07bn.txt and t07bt.txt whose fault word is `none` and whose committed scenario
declares contract_version=5 and f8_at_tick=N (f8a, f8b, f8c, f8t); the others (f8x2, f8v4) are refusal rows, data only
(R346 Q-D7). entity = the committed HAM configuration's entity_prefix + the row's label; <line> = its restart_line;
<killed> = the runner's SPAWN controller_pid; HAM's pid = the boot's HAMSTART pid.

Inputs (a failed one gives `A5=INCONCLUSIVE "inputs"`: the run is not of stop 3b's set-up, so it says nothing):
- each run's run.txt: image= the boot's name, done_lines=1, serial_sha256 = serial.log's, build_record_sha256 = the
  build record's (not read with --trial); one run of each image;
- the build record: its last line build_t07b=OK, one trial= line and it is trial=SAME, one a2_manifest= line and it is
  a2_manifest=PASS, one `file clone_ref_manifest` line whose SHA-256 is the manifest copy's;
- the manifest: one ham_sha256, hamctrl_sha256 and libham_sha256 line each, equal to lines 51, 53 and 47 of
  docs/evidence/T-07b/ham-install-20261201.txt (A2), and one stage/ham.conf hash line;
- per boot: exactly one `=== CRASHLAB DONE rc=<n>` line; one `secpolgenerate: absent` line in the env section; the
  f8_rows section whole, with one F8POLICY line saying policy_enforced=1 (R346 Q-D5: the image enforces its policy)
  and one HAMSTART line whose ham_sha256 and libham_sha256 are lines 51 and 47 of the HAM record; every od dump whole
  and as it must be: bin/* exactly the boot's `file <boot>_staged_bin_<name>` lines of the build record (each by size
  and SHA-256), ham/ham, ham/hamctrl and ham/libham.so.2 equal to lines 51, 53 and 47 of the HAM record (A2 on the
  target), f8/image the boot's name, f8/run-matrix yes (t07bn) or no (t07bt), f8/rows.txt and f8/<scenario>.scn the
  committed files, ham.conf present and whole; HAM's log section (f8_ham_log) whole and read: its END rc=0 and exactly
  one `HAMLOG bytes=<n>` line, its last (the driver prints rc=1 and bytes=-1 when it cannot read the file: missing
  evidence is INCONCLUSIVE, CLAUDE.md, so a missing log never turns into (a)'s FAIL); whether n is the bytes of the
  lines before it is data;
- the committed configuration holds each of its eight keys once; the committed row lists parse and hold at least
  three F8 rows; the HAM record's lines name their files.
The configuration (R346's A5: "the manifest's configuration hash equal to the committed file's"; this readout also
compares what the target read, which only makes the check stricter): conf=1 when the manifest's stage/ham.conf hash,
each boot's ham.conf dump, each boot's HAMSTART conf_sha256 and each F8 row's HAM line conf_sha256 all equal the
SHA-256 of target/image/ham.conf at --rev.
Per F8 row (label L, N from its scenario):
- `F8ROW L boot=<b> N=<n> killed_pid=<p> complete=<0|1> ham_ran=<0|1> ham_motor_open=<0|1>`:
  - complete=1 (R340, with the lab's lines): the runner's section (begun and ended) has exactly one SPAWN line with a
    controller_pid, one ARM line `ARM fault=F8 at_tick=N pgid=<n> result=OK`, one HAM line with entity=<entity>,
    attach_rc=0 and policy_enforced=1, and one EXIT line; simd's section (begun and ended) ends with `SUMMARY ...
    complete=1`, has exactly one F8 FAULT line, `FAULT N F8 signal=SIGKILL pgid=<n> sent=1`, and no F2 or F3 FAULT
    line; and when HAM's log shows the restart ((a)'s two log lines) the launcher's section (begun and ended) holds a
    HAMLAUNCH line. The runner's exit status and its EXIT fields are data, never a condition (R340). HAM attached
    before N: the runner attaches before it arms (attach_rc=0, then ARM result=OK), and simd fires F8 at N only when
    armed (the FAULT N line);
  - ham_ran=1 (R340): the row's ham_setup section (the set-up program's lines, which the runner appends) holds the
    attach verb's five HAMCALL lines in order, each `rc=0 errno=0` (ham_attach, ham_connect, ham_condition,
    ham_action_restart, ham_disconnect), then at most the detach verb's one ham_detach_name line (its rc is data); and
    HAM's log has exactly one line each matching `^[0-9]+\\.[0-9]{9}s: Ham: Attached Other Entity: <entity>$`,
    `... Condition Added: <entity>/death$` and `... Action Restart Added: <entity>/death/restart$`, in that order;
  - ham_motor_open=1 (R342, R343; also on its own line `(h) L ham_motor_open=<0|1> open_lines= pids= types=`): simd's
    section for L has a CLIENT line of the motor (any access, `none` included) or a WRITER open line whose type is
    default__ham or default__ham__run (read by its words, so a line of another form counts too);
- (a) `ham_restart=1` (R340): HAM's log has exactly one line `^[0-9]+\\.[0-9]{9}s: Ham: Entity "<entity>" with pid:
  <killed> died$`, the line after it is `^[0-9]+\\.[0-9]{9}s: Ham: Restarted: <line>$`, and the row's launcher
  section holds exactly one HAMLAUNCH line, with ppid = HAM's pid, pid != <killed> and result=exec. new_pid is that
  line's pid (the launcher keeps its pid across execv);
- (b) `client=1`: simd's section has at least one CLIENT line of new_pid, and every CLIENT line of new_pid has the uid,
  gid and type of the killed controller's CLIENT lines (all of which must agree on one uid, gid and type);
- (c) `writer=1`: a `WRITER <t> open uid= gid= type=` line with, as the next line, a CLIENT line of the same tick t,
  device=motor, access w or rw, pid=new_pid, the WRITER's uid, gid and type, which are the killed controller's;
- (d) `accept=1 c=<tick>`: after such a WRITER open and before the next `WRITER <t> close` line, an ACCEPT line at a
  tick c > N; c is the first such tick.
- data, no rule (in emulation): c - N; R_regain (R345 Q-S2-1: a tick, N + lease - 1 + ceil(|v| / dv_brk), v the TRACE
  v_um_s of tick N + lease - 1, lease, tick_ns and brake_mm_s2 from SCENARIO, dv_brk = brake_mm_s2 x 1000 x tick_ns /
  10^9 um/s per tick) and its margin R_regain - c; whether the line before the FAULT is CYCLE N; the largest wall_ns -
  deadline_ns of CYCLE N .. c; the runner's END rc and EXIT fields; the HAM line's fields; the driver's ROW fields and
  LEFTOVER lines; the launcher record's steps, types, ids, group and session; DENIED lines; other CLIENT pids; the
  traced row's KTRACE line and decode record.
Refusal rows and the boot's own lines are data: each refusal row's runner_rc (2 wanted: f8x2 by the runner's D7.2
check, f8v4 by its F8 reader, OR8, before simd starts), lab_test's rc, SETUP, HAMSTART, HAMSTOP.
Last line, R332 Q-L4's precedence as E3's readout has it, with R346's A5 ("a complete F8 row where any of them fails
gives A5=FAIL": so the FAIL rows are every complete F8 row that lacks any of (a)-(d), whatever its ham_ran, and they
come before "HAM did not run", which E3's order put first; only stricter): `A5=INCONCLUSIVE "inputs"` when an input
check failed; else `A5=FAIL "HAM opened the motor"` when any F8 row has ham_motor_open=1 (R342: any 1 gives it); else
`A5=FAIL "configuration hash"` when conf=0; else `A5=FAIL rows=<labels>` naming each F8 row with complete=1 that lacks
any of (a)-(d); else `A5=INCONCLUSIVE "HAM did not run"` when no F8 row has ham_ran=1; else
`A5=PASS rows=<labels>` when at least three F8 rows have complete=1, ham_ran=1 and (a)-(d) (with ` others=<labels>`
naming any F8 row that does not); else `A5=INCONCLUSIVE rows=<labels>` naming each F8 row that does not.

Usage (repository root):
  python3 -I -B docs/evidence/T-07b/stop3/readout.py --rev <commit> --run <t07bn run folder> --run <t07bt run folder>
    the row lists, scenarios, HAM configuration and HAM record are read from git at <commit>, and this file must be
    its blob there; the build record and manifest copy from the runs' ../../records/.
  python3 -I -B docs/evidence/T-07b/stop3/readout.py --trial --boot t07bn=<file> --boot t07bt=<file> --record <file>
      --manifest <file>
    for the builder's tries on host-made logs only (docs/evidence/T-07b/stop3/readout_tries.py): the committed inputs
    from the working tree, no run.txt, no rev check; every line starts with TRIAL; never a record.
Exit: 0 when it printed an A5= line; 2 on a usage error or an unreadable file.
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys

GIT = "/usr/bin/git"
SELF_PATH = "docs/evidence/T-07b/stop3/readout.py"
E = "docs/evidence/T-07b/stop3"
ROWS_PATHS = {"t07bn": E + "/rows/t07bn.txt", "t07bt": E + "/rows/t07bt.txt"}
SCNS = ("f8-120", "f8-150", "f8-180", "f8v4-150")
CONF_PATH = "target/image/ham.conf"
HAMREC_PATH = "docs/evidence/T-07b/ham-install-20261201.txt"
BOOTS = ("t07bn", "t07bt")
RUN_MATRIX = {"t07bn": "yes", "t07bt": "no"}
# A2: the dump, the HAM record's line and the path that line names, and the manifest's key (stop-3-design.md (c))
A2 = {"ham/ham": (51, "/target/qnx/x86_64/usr/sbin/ham", "ham_sha256"),
      "ham/hamctrl": (53, "/target/qnx/x86_64/usr/sbin/hamctrl", "hamctrl_sha256"),
      "ham/libham.so.2": (47, "/target/qnx/x86_64/usr/lib/libham.so.2", "libham_sha256")}
CONF_KEYS = ("ham_log", "ham_verbosity", "ham_launcher", "entity_prefix", "condition", "restart_line", "rearm",
             "launch_records")
ATTACH_CALLS = ("ham_attach", "ham_connect", "ham_condition", "ham_action_restart", "ham_disconnect")
LOGT = r"[0-9]+\.[0-9]{9}s: Ham: "
CLIENT_RE = re.compile(r"CLIENT ([0-9]+) device=(motor|lidar|log) access=(r|w|rw|none) pid=([0-9]+) uid=(-?[0-9]+) "
                       r"gid=(-?[0-9]+) type=(\S+)")
WOPEN_RE = re.compile(r"WRITER ([0-9]+) open uid=(-?[0-9]+) gid=(-?[0-9]+) type=(\S+)")
WCLOSE_RE = re.compile(r"WRITER ([0-9]+) close")
HAM_TYPES = ("default__ham", "default__ham__run")   # R342, R343: HAM's two types, which must never open the motor
ACCEPT_RE = re.compile(r"ACCEPT ([0-9]+) ([0-9]+) (-?[0-9]+)")
CYCLE_RE = re.compile(r"CYCLE ([0-9]+) deadline_ns=([0-9]+) wall_ns=([0-9]+) done_ns=([0-9]+) msgs=([0-9]+)")
TRACE_RE = re.compile(r"TRACE ([0-9]+) (-?[0-9]+) (-?[0-9]+) (-?[0-9]+) (IDLE|OK|EXPIRED|DISCONNECTED) .* ([0-9]+)")
HAM_RE = re.compile(r"HAM conf_sha256=(\S+) entity=(\S+) attach_rc=(\S+) detach_rc=(\S+) restarted_pid=(\S+) "
                    r"restarted_killed=(\S+) policy_enforced=(\S+)")
HAMSTART_RE = re.compile(r"HAMSTART conf_sha256=(\S+) ham_sha256=(\S+) libham_sha256=(\S+) pid=(\S+) ms=([0-9]+) "
                         r"result=(\S+)")
POLICY_RE = re.compile(r"F8POLICY policy_enforced=([01]) libsecpol=([01]) secpolgenerate=([01]) secpol_open=([01]) "
                       r"secpol_open_errno=(-?[0-9]+)")
FILE_RE = re.compile(r"file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=([0-9]+)")
KV_RE = re.compile(r"[A-Za-z_0-9]+=\S*")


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


def whole_dump(dm, name):
    """The bytes of the one whole dump NAME, or None (with the reason)."""
    got = dm.get(name, [])
    if len(got) != 1:
        return None, "%d dumps (one wanted)" % len(got)
    size, data, bad = got[0]
    if data is None or bad is not None or size != len(data):
        return None, "not whole (declared %d bytes, read %s; %s)" % (size, None if data is None else len(data), bad)
    return data, None


def parse_rows(text):
    """The row list's rows (label, scenario, traced, fault), or None when a line is out of f8_rows.c's form."""
    rows = []
    for l in text.split("\n"):
        if l.startswith("#") or not l:
            continue
        w = l.split(" ")
        if len(w) != 4 or not re.fullmatch(r"[A-Za-z0-9-]{1,24}", w[0]) or \
                not re.fullmatch(r"[A-Za-z0-9_-]{1,59}\.scn", w[1]) or w[2] not in ("0", "1") or \
                not re.fullmatch(r"none|F2:[1-9][0-9]{0,5}", w[3]):
            return None
        rows.append((w[0], w[1], int(w[2]), w[3]))
    return rows


def scn_f8(text):
    """N when the scenario declares contract_version=5 and f8_at_tick=N (each once), else None."""
    keys = [l.split("=", 1) for l in text.split("\n") if l and not l.startswith("#") and "=" in l]
    cv = [v for k, v in keys if k == "contract_version"]
    at = [v for k, v in keys if k == "f8_at_tick"]
    if cv == ["5"] and len(at) == 1 and re.fullmatch(r"[1-9][0-9]{0,5}", at[0]):
        return int(at[0])
    return None


def parse_conf(text):
    """The configuration's {key: value} when each of CONF_KEYS is there once and nothing else; else None."""
    pairs = []
    for l in text.split("\n"):
        if l.startswith("#") or not l.strip():
            continue
        if "=" not in l:
            return None
        pairs.append(tuple(l.split("=", 1)))
    d = dict(pairs)
    if sorted(d) != sorted(CONF_KEYS) or len(d) != len(pairs):
        return None
    return d


def hamrec_hash(text, n, suffix):
    lines = text.split("\n")
    m = re.fullmatch(r"([0-9a-f]{64})  (~?/\S+)", lines[n - 1]) if 0 < n <= len(lines) else None
    return m.group(1) if m is not None and m.group(2).endswith(suffix) else None


def manline(lines, key):
    v = [l[len(key) + 1:] for l in lines if l.startswith(key + "=")]
    return v[0] if len(v) == 1 else None


def manhash(lines, path):
    v = [l.split()[0] for l in lines if re.fullmatch(r"[0-9a-f]{64}  " + re.escape(path), l)]
    return v[0] if len(v) == 1 else None


def log_attach(hamlog, entity):
    """R340: HAM's log has exactly one line each of the attach's three, in that order; (ok, their line numbers)."""
    pos = []
    for pat in ("Attached Other Entity: %s", "Condition Added: %s/death", "Action Restart Added: %s/death/restart"):
        hit = [i for i, l in enumerate(hamlog) if re.fullmatch(LOGT + re.escape(pat % entity), l)]
        pos.append(hit[0] if len(hit) == 1 else None)
    return None not in pos and pos == sorted(pos), pos


def log_restart(hamlog, entity, killed, line):
    """R340 (a)'s two log lines: (the number of 'died' lines for entity and killed, 1 when the next line is
    'Restarted: <line>' after exactly one of them)."""
    died_re = re.compile(LOGT + r'Entity "%s" with pid: %s died' % (re.escape(entity), killed))
    died = [i for i, l in enumerate(hamlog) if died_re.fullmatch(l)]
    nxt = len(died) == 1 and died[0] + 1 < len(hamlog) and \
        re.fullmatch(LOGT + "Restarted: " + re.escape(line), hamlog[died[0] + 1]) is not None
    return len(died), int(nxt)


def bcd(simd, killed, new, n):
    """E3's (b), (c) and (d) on simd's section: {b, c, d, kident, nident, nclients, nkid, wtick, ctick, clients}."""
    clients = [CLIENT_RE.fullmatch(l) for l in simd if l.startswith("CLIENT ")]
    clients = [m for m in clients if m]
    kid = {(m.group(5), m.group(6), m.group(7)) for m in clients if killed is not None and int(m.group(4)) == killed}
    kident = next(iter(kid)) if len(kid) == 1 else None
    nid = [(m.group(5), m.group(6), m.group(7)) for m in clients if new is not None and int(m.group(4)) == new]
    r = {"kident": kident, "nident": nid[0] if nid else None, "nclients": len(nid), "nkid": len(kid),
         "clients": clients, "nidset": sorted(set(nid))}
    r["b"] = int(new is not None and kident is not None and len(nid) >= 1 and all(x == kident for x in nid))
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
    return r


def regain(simd, n):
    """R345 Q-S2-1's R_regain (a tick), or 'none'."""
    scen = [l for l in simd if l.startswith("SCENARIO ")]
    sk = kv(scen[0].split()[1:]) if len(scen) == 1 else None
    try:
        lease, tick_ns, brake = int(sk["lease_ticks"]), int(sk["tick_ns"]), int(sk["brake_mm_s2"])
        tv = [TRACE_RE.fullmatch(l) for l in simd if l.startswith("TRACE %d " % (n + lease - 1))]
        if len(tv) == 1 and tv[0] is not None and brake > 0 and tick_ns > 0:
            v = abs(int(tv[0].group(3)))
            return n + lease - 1 + -(-v * 10 ** 9 // (brake * 1000 * tick_ns))
    except (TypeError, KeyError, ValueError):
        pass
    return "none"


def max_late(simd, n, ctick):
    cycles = {}
    for l in simd:
        m = CYCLE_RE.fullmatch(l)
        if m:
            cycles.setdefault(int(m.group(1)), []).append((int(m.group(2)), int(m.group(3))))
    late = [dl[1] - dl[0] for t in range(n, (ctick if ctick is not None else n) + 1) for dl in cycles.get(t, [])]
    return max(late) if late and ctick is not None else "none"


def row_facts(sl, drv, hamlog, ham_pid, conf, label, n):
    r = {"label": label, "N": n, "why": []}
    why = r["why"].append
    entity = conf.get("entity_prefix", "?") + label
    line = conf.get("restart_line", "?")
    run, run_rc = section(sl, "runner." + label)
    simd, _ = section(sl, "simd." + label)
    setup, _ = section(sl, "ham_setup." + label)
    launch, _ = section(sl, "ham_launch." + label)
    # the runner's records
    spawn = [l for l in run or [] if l.startswith("SPAWN ")]
    arm = [l for l in run or [] if l.startswith("ARM ")]
    hams = [l for l in run or [] if l.startswith("HAM ")]
    exit_ = [l for l in run or [] if l.startswith("EXIT ")]
    killed = None
    if len(spawn) == 1:
        m = re.search(r" controller_pid=([0-9]+)( |$)", spawn[0])
        killed = int(m.group(1)) if m else None
    r["killed"] = killed
    hm = HAM_RE.fullmatch(hams[0]) if len(hams) == 1 else None
    r["ham_line_conf"] = hm.group(1) if hm else None
    simd = simd or []
    # R342: HAM never opens the motor itself
    hopen = [l for l in simd if ham_motor_line(l)]
    r["ham_motor_open"] = int(len(hopen) > 0)
    r["ham_open_detail"] = "open_lines=%d pids=%s types=%s" % (
        len(hopen), ",".join(sorted({w[4:] for l in hopen for w in l.split() if w.startswith("pid=")})) or "none",
        ",".join(sorted({w[5:] for l in hopen for w in l.split() if w.startswith("type=")})) or "none")
    if hopen:
        why("(h) R342: a HAM type opened the motor: %s" % r["ham_open_detail"])
    faults = [l for l in simd if l.startswith("FAULT ")]
    f8 = [l for l in faults if l.split()[2:3] == ["F8"]]
    f23 = [l for l in faults if l.split()[2:3] in (["F2"], ["F3"])]
    # (a)'s two log lines (also the condition for the launcher's record in complete)
    ndied, rnext = log_restart(hamlog, entity, killed, line)
    a_log = killed is not None and rnext == 1   # rnext is 1 only after exactly one 'died' line
    hlines = [l for l in launch or [] if l.startswith("HAMLAUNCH ")]
    # complete (R340)
    c_ok = True
    if run is None:
        c_ok = False
        why("complete: the runner's section is missing or not whole")
    else:
        arm_ok = len(arm) == 1 and re.fullmatch(r"ARM fault=F8 at_tick=%d pgid=[0-9]+ result=OK" % n, arm[0])
        ham_ok = hm is not None and hm.group(2) == entity and hm.group(3) == "0" and hm.group(7) == "1"
        if len(spawn) != 1 or killed is None or not arm_ok or not ham_ok or len(exit_) != 1:
            c_ok = False
            why("complete: the runner's section has SPAWN %d (controller_pid %s), ARM %d (F8 at %d result=OK: %s), "
                "HAM %d (entity %s, attach_rc=0, policy_enforced=1: %s), EXIT %d" % (
                    len(spawn), killed, len(arm), n, "yes" if arm_ok else "no", len(hams), entity,
                    "yes" if ham_ok else "no", len(exit_)))
    if not simd:
        c_ok = False
        why("complete: simd's section is missing or not whole")
    else:
        if not re.fullmatch(r"SUMMARY ticks=[0-9]+ .* complete=1", simd[-1]):
            c_ok = False
            why("complete: simd's section does not end with SUMMARY ... complete=1")
        if len(f8) != 1 or not re.fullmatch(r"FAULT %d F8 signal=SIGKILL pgid=[0-9]+ sent=1" % n, f8[0]) or f23:
            c_ok = False
            why("complete: simd's F8 FAULT lines are not the one 'FAULT %d F8 signal=SIGKILL pgid=<n> sent=1' (%d), "
                "or it has F2/F3 FAULT lines (%d)" % (n, len(f8), len(f23)))
    if a_log and (launch is None or not hlines):
        c_ok = False
        why("complete: HAM's log shows the restart but the launcher's record is missing")
    r["complete"] = int(c_ok)
    # ham_ran (R340)
    calls = [l for l in setup or [] if l.startswith("HAMCALL ")]
    calls_ok = setup is not None and len(calls) in (5, 6) and \
        all(c == "HAMCALL %s rc=0 errno=0" % w for w, c in zip(ATTACH_CALLS, calls)) and \
        (len(calls) == 5 or re.fullmatch(r"HAMCALL ham_detach_name rc=-?[0-9]+ errno=-?[0-9]+", calls[5]) is not None)
    log_ok, logpos = log_attach(hamlog, entity)
    r["ham_ran"] = int(calls_ok and log_ok)
    if not calls_ok:
        why("ham_ran: the ham_setup lines are not the attach's five successful calls in order, then at most "
            "ham_detach_name (%d HAMCALL lines, section %s)" % (len(calls), "whole" if setup is not None else "missing"))
    if not log_ok:
        why("ham_ran: HAM's log lines Attached/Condition Added/Action Restart Added for %s: %s" % (
            entity, ["none or more than one" if p is None else "line %d" % (p + 1) for p in logpos]))
    # (a)
    rec = kv(hlines[0].split()[1:]) if len(hlines) == 1 else None
    pid = int(rec["pid"]) if rec and re.fullmatch(r"[0-9]+", rec.get("pid", "")) else None
    new = pid if pid is not None and pid != killed else None
    a = a_log and rec is not None and new is not None and ham_pid is not None and rec.get("ppid") == str(ham_pid) \
        and rec.get("result") == "exec"
    r["a"], r["new"], r["rec"] = int(a), new, rec or {}
    r["a_detail"] = "died_lines=%d restarted_next=%d launch_records=%d ppid_is_ham=%d result=%s" % (
        ndied, rnext, len(hlines), int(bool(rec) and ham_pid is not None and rec.get("ppid") == str(ham_pid)),
        (rec or {}).get("result"))
    if not a:
        why("(a): %s new_pid=%s" % (r["a_detail"], new))
    # (b), (c), (d)
    f = bcd(simd, killed, new, n)
    r.update({k: f[k] for k in ("b", "c", "d", "kident", "nident", "nclients", "wtick", "ctick")})
    if not f["b"]:
        why("(b): new_pid=%s CLIENT lines %d, killed's uid/gid/type %s, new %s" % (
            new, f["nclients"], "/".join(f["kident"]) if f["kident"] else "not one (%d)" % f["nkid"],
            ",".join("/".join(x) for x in f["nidset"]) or "none"))
    if not f["c"]:
        why("(c): no WRITER open paired with a motor w/rw CLIENT line of new_pid=%s with the killed's uid/gid/type" % new)
    if not f["d"]:
        why("(d): no ACCEPT at a tick > %d in new_pid's writer session" % n)
    # data
    ctick = f["ctick"]
    d = {}
    d["c_minus_N"] = ctick - n if ctick is not None else "none"
    reg = regain(simd, n)
    d["regain_tick"] = reg
    d["regain_margin"] = reg - ctick if ctick is not None and reg != "none" else "none"
    fi = [i for i, l in enumerate(simd) if l in f8]
    d["fault_after_cycle_N"] = int(len(fi) == 1 and fi[0] > 0 and simd[fi[0] - 1].startswith("CYCLE %d " % n))
    d["max_lateness_ns_N_to_c"] = max_late(simd, n, ctick)
    d["runner_end_rc"] = run_rc if run is not None else "none"
    rows_ = [l for l in drv if l.startswith("ROW %s " % label)]
    rk = kv(rows_[0].split()[2:]) if len(rows_) == 1 else None
    for k in ("runner_rc", "launch_records", "leftover"):
        d["row_" + k] = (rk or {}).get(k, "none")
    d["leftover_lines"] = sum(1 for l in drv if l.startswith("LEFTOVER row=%s " % label))
    ek = kv(exit_[0].split()[1:]) if len(exit_) == 1 else None
    for k in ("controller", "user_gone", "group_gone", "escaped_pid", "timeout", "restarted_pid", "restarted_gone"):
        d["exit_" + k] = (ek or {}).get(k, "none")
    for i, k in ((3, "attach_rc"), (4, "detach_rc"), (5, "restarted_pid"), (6, "restarted_killed")):
        d["ham_" + k] = hm.group(i) if hm else "none"
    d["ham_restarted_pid_is_new"] = int(hm is not None and new is not None and hm.group(5) == str(new))
    for k in ("type0", "setgid", "setuid", "transition", "type", "uid", "gid", "pgid", "sid"):
        d["launcher_" + k] = r["rec"].get(k, "none")
    d["exec_failed_lines"] = sum(1 for l in launch or [] if l.startswith("HAMLAUNCH_EXEC "))
    d["launchrec_lines"] = sum(1 for l in launch or [] if l.startswith("LAUNCHREC "))
    d["detach_call"] = calls[5].split(" ", 2)[2].replace(" ", ",") if len(calls) == 6 else "none"
    d["denied"] = sum(1 for l in simd if l.startswith("DENIED "))
    d["other_client_pids"] = ",".join(sorted({m.group(4) for m in f["clients"]} - {str(x) for x in (
        killed, new) if x is not None})) or "none"
    r["data"] = d
    return r


def committed_inputs(texts):
    """The problems of the committed inputs, and the parsed configuration, rows ({boot: rows}), scenarios' N, A2 hashes."""
    probs = []
    conf = parse_conf(texts["conf"])
    if conf is None:
        probs.append("the committed HAM configuration does not hold each of its eight keys once")
    rows = {}
    for b in BOOTS:
        rows[b] = parse_rows(texts["rows"][b])
        if rows[b] is None:
            probs.append("the committed row list for %s does not parse" % b)
            rows[b] = []
    ns = {s: scn_f8(texts["scn"][s]) for s in SCNS}
    nf8 = sum(1 for b in BOOTS for r in rows[b] if r[3] == "none" and ns.get(r[1][:-4]) is not None)
    if nf8 < 3:
        probs.append("the committed row lists hold %d F8 rows (three or more wanted)" % nf8)
    a2 = {}
    for name, (n, suffix, _key) in sorted(A2.items()):
        a2[name] = hamrec_hash(texts["hamrec"], n, suffix)
        if a2[name] is None:
            probs.append("line %d of the HAM record does not name ...%s with a SHA-256" % (n, suffix))
    return probs, conf or {}, rows, ns, a2


def record_inputs(rec_lines, man_bytes, a2):
    probs = []
    if not rec_lines or rec_lines[-1] != "build_t07b=OK":
        probs.append("the build record's last line is not build_t07b=OK")
    if [l for l in rec_lines if l.startswith("trial=")] != ["trial=SAME"]:
        probs.append("the build record has not one trial= line, trial=SAME")
    if [l for l in rec_lines if l.startswith("a2_manifest=")] != ["a2_manifest=PASS"]:
        probs.append("the build record has not one a2_manifest= line, a2_manifest=PASS")
    mf = [FILE_RE.fullmatch(l) for l in rec_lines if l.startswith("file clone_ref_manifest ")]
    if len(mf) != 1 or mf[0] is None or mf[0].group(3) != sha(man_bytes):
        probs.append("the build record's file clone_ref_manifest line is not the manifest copy's SHA-256")
    man = man_bytes.decode("utf-8", "replace").split("\n")
    for name, (n, _suffix, key) in sorted(A2.items()):
        if manline(man, key) is None or manline(man, key) != a2.get(name):
            probs.append("A2: the manifest's %s is not one line equal to the HAM record's line %d" % (key, n))
    return probs, man


def boot_inputs(b, sl, rec_lines, texts, a2):
    """A boot's input problems, and its facts: {ham_pid, hamstart, conf_dump_sha, policy}."""
    probs = []
    info = {"ham_pid": None, "hamstart": None, "conf_dump_sha": None}
    done = [l for l in sl if re.fullmatch(r"=== CRASHLAB DONE rc=-?[0-9]+", l)]
    if len(done) != 1:
        probs.append("%s: DONE lines: %d (one wanted)" % (b, len(done)))
    env, _ = section(sl, "env")
    if env is None or env.count("secpolgenerate: absent") != 1:
        probs.append("%s: the env section has not exactly one 'secpolgenerate: absent' line" % b)
    drv, _ = section(sl, "f8_rows")
    if drv is None:
        probs.append("%s: the f8_rows section is missing or not whole" % b)
        drv = []
    hl, hl_rc = section(sl, "f8_ham_log")
    if hl is None or hl_rc != 0 or not hl or not re.fullmatch(r"HAMLOG bytes=[0-9]+", hl[-1]) or \
            sum(1 for l in hl if l.startswith("HAMLOG ")) != 1:
        probs.append("%s: HAM's log section (f8_ham_log) is missing, not whole or not read (rc=0 and one HAMLOG "
                     "bytes=<n> line last wanted)" % b)
    pol = [POLICY_RE.fullmatch(l) for l in drv if l.startswith("F8POLICY")]
    if len(pol) != 1 or pol[0] is None or pol[0].group(1) != "1":
        probs.append("%s: not one F8POLICY line with policy_enforced=1 (R346 Q-D5)" % b)
    hs = [HAMSTART_RE.fullmatch(l) for l in drv if l.startswith("HAMSTART")]
    if len(hs) != 1 or hs[0] is None:
        probs.append("%s: not one HAMSTART line in its form" % b)
    else:
        info["hamstart"] = hs[0]
        if hs[0].group(2) != a2.get("ham/ham") or hs[0].group(3) != a2.get("ham/libham.so.2"):
            probs.append("%s: HAMSTART's ham_sha256 or libham_sha256 is not the HAM record's line 51 or 47" % b)
        if hs[0].group(6) == "OK" and re.fullmatch(r"[0-9]+", hs[0].group(4)):
            info["ham_pid"] = int(hs[0].group(4))
    dm = dumps(sl)
    want = {"f8/image": (b + "\n").encode(), "f8/run-matrix": (RUN_MATRIX[b] + "\n").encode(),
            "f8/rows.txt": texts["rows"][b].encode("utf-8")}
    for s in SCNS:
        want["f8/%s.scn" % s] = texts["scn"][s].encode("utf-8")
    staged = {}
    for l in rec_lines:
        m = FILE_RE.fullmatch(l)
        if m and m.group(1).startswith(b + "_staged_bin_"):
            staged["bin/" + m.group(1)[len(b + "_staged_bin_"):]] = (m.group(3), int(m.group(4)))
    if not staged:
        probs.append("%s: the build record has no staged program lines" % b)
    for name in sorted(dm):
        top = name.split("/")[0]
        if (top == "bin" and name not in staged) or (top == "f8" and name not in want) or \
                (top == "ham" and name not in A2) or (top not in ("bin", "f8", "ham") and name != "ham.conf"):
            probs.append("%s: dump %s is not one the readout expects" % (b, name))
    for name in sorted(set(want) | set(staged) | set(A2) | {"ham.conf"}):
        data, bad = whole_dump(dm, name)
        if data is None:
            probs.append("%s: dump %s: %s" % (b, name, bad))
            continue
        if name == "ham.conf":
            info["conf_dump_sha"] = sha(data)
        elif name in A2:
            if a2.get(name) is None or sha(data) != a2[name]:
                probs.append("%s: dump %s is not the HAM record's line %d (A2)" % (b, name, A2[name][0]))
        elif name in staged:
            if (sha(data), len(data)) != staged[name]:
                probs.append("%s: dump %s is not the build record's staged file" % (b, name))
        elif data != want[name]:
            probs.append("%s: dump %s is not the file it must be" % (b, name))
    return probs, info, drv


def judge(boots, texts, rec_lines, man_bytes, run_problems, decode, say):
    probs, conf, rows, ns, a2 = committed_inputs(texts)
    probs = list(run_problems) + probs
    p2, man = record_inputs(rec_lines, man_bytes, a2)
    probs += p2
    committed_conf = sha(texts["conf"].encode("utf-8"))
    man_conf = manhash(man, "stage/ham.conf")
    if man_conf is None:
        probs.append("the manifest has no single stage/ham.conf hash line")
    confs = [("manifest stage/ham.conf", man_conf)]
    out, refusals, bdata = [], [], {}
    for b in BOOTS:
        sl = boots[b]
        p3, info, drv = boot_inputs(b, sl, rec_lines, texts, a2)
        probs += p3
        confs.append(("%s ham.conf dump" % b, info["conf_dump_sha"]))
        hs = info["hamstart"]
        confs.append(("%s HAMSTART conf_sha256" % b, hs.group(1) if hs else None))
        hamlog = section(sl, "f8_ham_log")[0] or []
        hlb = re.fullmatch(r"HAMLOG bytes=([0-9]+)", hamlog[-1]) if hamlog else None
        hamlog = hamlog[:-1] if hlb else hamlog
        stop = [l for l in drv if l.startswith("HAMSTOP ")]
        setup = [l for l in drv if l.startswith("SETUP ")]
        lt = section(sl, "lab_test")[1]
        bdata[b] = ("ham_pid=%s hamstart_result=%s hamstart_ms=%s hamstop=[%s] setup=[%s] lab_test_rc=%s "
                    "ham_log_lines=%d ham_log_bytes_equal=%s leftover_lines=%d ham_motor_lines_in_log=%d" % (
                        info["ham_pid"], hs.group(6) if hs else "none", hs.group(5) if hs else "none",
                        " | ".join(stop) or "none", " | ".join(setup) or "none", lt if lt is not None else "none",
                        len(hamlog), "none" if hlb is None else int(int(hlb.group(1)) == sum(
                            len(l) + 1 for l in hamlog)), sum(1 for l in drv if l.startswith("LEFTOVER ")),
                        sum(1 for l in sl if ham_motor_line(l))))
        for label, scn, traced, fault in rows[b]:
            n = ns.get(scn[:-4])
            rl = [l for l in drv if l.startswith("ROW %s " % label)]
            rk = kv(rl[0].split()[2:]) if len(rl) == 1 else None
            if fault != "none" or n is None:
                rc = (rk or {}).get("runner_rc", "none")
                refusals.append("refusal %s boot=%s scenario=%s fault=%s runner_rc=%s want=2 same=%s "
                                "runner_section_lines=%d simd_section=%s" % (
                                    label, b, scn, fault, rc, "yes" if rc == "2" else "no",
                                    len(section(sl, "runner." + label)[0] or []),
                                    "present" if section(sl, "simd." + label)[0] is not None else "absent"))
                continue
            r = row_facts(sl, drv, hamlog, info["ham_pid"], conf, label, n)
            r["boot"] = b
            if r["ham_line_conf"] is not None:   # a row with no HAM line in its form is incomplete, not conf=0
                confs.append(("%s HAM line conf_sha256" % label, r["ham_line_conf"]))
            kt = [l for l in drv if l.startswith("KTRACE row=%s " % label)]
            r["ktrace"] = kt[0] if traced and len(kt) == 1 else ("none" if not traced else "lines=%d" % len(kt))
            r["decode"] = decode.get(b, {}).get(label, "none") if traced else "none"
            out.append(r)
    for p in probs:
        say("inputs problem: " + p)
    say("inputs=%s (%d problems)" % ("OK" if not probs else "FAIL", len(probs)))
    say("conf committed %s sha256=%s" % (CONF_PATH, committed_conf))
    conf_ok = True
    for where, h in confs:
        same = h == committed_conf
        conf_ok = conf_ok and same
        say("conf %s sha256=%s equal=%d" % (where, h, int(same)))
    say("conf=%d" % int(conf_ok))
    for b in BOOTS:
        say("boot %s %s" % (b, bdata[b]))
    for r in out:
        say("F8ROW %s boot=%s N=%d killed_pid=%s complete=%d ham_ran=%d ham_motor_open=%d" % (
            r["label"], r["boot"], r["N"], r["killed"], r["complete"], r["ham_ran"], r["ham_motor_open"]))
        say("  (h) %s ham_motor_open=%d %s" % (r["label"], r["ham_motor_open"], r["ham_open_detail"]))
        say("  (a) %s ham_restart=%d new_pid=%s %s" % (r["label"], r["a"], r["new"], r["a_detail"]))
        ni = r["nident"] or ("none", "none", "none")
        ki = r["kident"] or ("none", "none", "none")
        say("  (b) %s client=%d new_pid=%s uid=%s gid=%s type=%s client_lines=%d killed_uid=%s killed_gid=%s "
            "killed_type=%s" % ((r["label"], r["b"], r["new"]) + ni + (r["nclients"],) + ki))
        say("  (c) %s writer=%d tick=%s" % (r["label"], r["c"], r["wtick"] if r["wtick"] is not None else "none"))
        say("  (d) %s accept=%d c=%s" % (r["label"], r["d"], r["ctick"] if r["ctick"] is not None else "none"))
        say("  data %s %s" % (r["label"], " ".join("%s=%s" % kvp for kvp in r["data"].items())))
        if r["ktrace"] != "none":
            say("  data %s ktrace=[%s] decode=[%s]" % (r["label"], r["ktrace"], r["decode"]))
        for w in r["why"]:
            say("  why %s %s" % (r["label"], w))
    for l in refusals:
        say(l)
    labels = lambda rs: ",".join(r["label"] for r in rs)  # noqa: E731
    if probs:
        return 'A5=INCONCLUSIVE "inputs"'
    if [r for r in out if r["ham_motor_open"]]:
        return 'A5=FAIL "HAM opened the motor"'
    if not conf_ok:
        return 'A5=FAIL "configuration hash"'
    fails = [r for r in out if r["complete"] and not (r["a"] and r["b"] and r["c"] and r["d"])]
    if fails:
        return "A5=FAIL rows=%s" % labels(fails)
    if not any(r["ham_ran"] for r in out):
        return 'A5=INCONCLUSIVE "HAM did not run"'
    good = [r for r in out if r["complete"] and r["ham_ran"] and r["a"] and r["b"] and r["c"] and r["d"]]
    others = [r for r in out if r not in good]
    if len(good) >= 3:
        return "A5=PASS rows=%s%s" % (labels(good), " others=%s" % labels(others) if others else "")
    return "A5=INCONCLUSIVE rows=%s" % labels(others)


def read_committed(get):
    texts = {"rows": {}, "scn": {}}
    for b in BOOTS:
        texts["rows"][b] = get(ROWS_PATHS[b])
    for s in SCNS:
        texts["scn"][s] = get("%s/scn/%s.scn" % (E, s))
    texts["conf"] = get(CONF_PATH)
    texts["hamrec"] = get(HAMREC_PATH)
    return texts


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev")
    ap.add_argument("--run", action="append", default=[])
    ap.add_argument("--trial", action="store_true")
    ap.add_argument("--boot", action="append", default=[])
    ap.add_argument("--record")
    ap.add_argument("--manifest")
    a = ap.parse_args(argv)
    pfx = "TRIAL " if a.trial else ""

    def say(s):
        print(pfx + s)

    me = open(os.path.abspath(__file__), "rb").read()
    run_problems, serials, decode, brs = [], {}, {}, {}
    if a.trial:
        bootargs = dict(x.split("=", 1) for x in a.boot if "=" in x)
        if a.run or a.rev or sorted(bootargs) != sorted(BOOTS) or len(a.boot) != 2 or not a.record or not a.manifest:
            print("readout: usage: --trial --boot t07bn=<file> --boot t07bt=<file> --record <file> --manifest <file>")
            return 2
        try:
            texts = read_committed(lambda p: open(p, "rb").read().decode("utf-8"))
        except OSError as e:
            print("readout: cannot read the working tree's inputs (%s); run from the repository root" % e)
            return 2
        serials = bootargs
        rec_path, man_path = a.record, a.manifest
        say("readout: TRIAL on host-made logs, never a record; script_sha256=%s; inputs from the working tree" % sha(me))
    else:
        if not a.rev or len(a.run) != 2 or a.boot or a.record or a.manifest:
            print("readout: usage: --rev <commit> --run <t07bn run folder> --run <t07bt run folder>")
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

        def get(p):
            rc, b = git("cat-file", "blob", "%s:%s" % (rev, p))
            if rc != 0:
                raise OSError("no %s at %s" % (p, rev))
            say("readout: input %s at %s sha256=%s" % (p, rev[:12], sha(b)))
            return b.decode("utf-8")
        try:
            texts = read_committed(get)
        except OSError as e:
            print("readout: %s" % e)
            return 2
        tops = set()
        for run in a.run:
            run = os.path.abspath(run)
            if os.path.basename(os.path.dirname(run)) != "runs":
                print("readout: %s is not in a runs folder" % tilde(run))
                return 2
            tops.add(os.path.dirname(os.path.dirname(run)))
            try:
                runtxt = open(os.path.join(run, "run.txt"), "rb").read().decode("utf-8")
                sb = open(os.path.join(run, "serial.log"), "rb").read()
            except OSError as e:
                print("readout: cannot read run.txt or serial.log (%s)" % e)
                return 2
            f = dict(l.split("=", 1) for l in runtxt.split("\n") if re.match(r"[a-z_0-9]+=", l))
            img = f.get("image")
            say("readout: run=%s image=%s run_txt_sha256=%s" % (tilde(run), img, sha(runtxt.encode("utf-8"))))
            if img not in BOOTS or img in serials:
                print("readout: the runs are not one t07bn run and one t07bt run")
                return 2
            serials[img] = os.path.join(run, "serial.log")
            if f.get("done_lines") != "1":
                run_problems.append("%s: run.txt's done_lines is %s, not 1" % (img, f.get("done_lines")))
            if f.get("serial_sha256") != sha(sb):
                run_problems.append("%s: run.txt's serial_sha256 is not serial.log's" % img)
            brs[img] = f.get("build_record_sha256")
            dp = os.path.join(run, "ktrace", "decode.txt")
            if os.path.isfile(dp):
                dl = open(dp, "rb").read().decode("utf-8", "replace").split("\n")
                decode[img] = {}
                for l in dl:
                    m = re.fullmatch(r"decode row=(\S+) (same=\S+.*)", l)
                    if m:
                        decode[img][m.group(1)] = m.group(2)
        if len(tops) != 1:
            print("readout: the two runs are not in one scratch folder")
            return 2
        top = tops.pop()
        rec_path = os.path.join(top, "records", "build-t07b.txt")
        man_path = os.path.join(top, "records", "clone-ref-deploy-manifest.txt")
    try:
        rec_b = open(rec_path, "rb").read()
        man_b = open(man_path, "rb").read()
    except OSError as e:
        print("readout: cannot read the build record or the manifest copy (%s)" % e)
        return 2
    say("readout: build_record=%s sha256=%s manifest=%s sha256=%s" % (
        tilde(os.path.abspath(rec_path)), sha(rec_b), tilde(os.path.abspath(man_path)), sha(man_b)))
    if not a.trial:
        for b in BOOTS:
            if brs.get(b) != sha(rec_b):
                run_problems.append("%s: run.txt's build_record_sha256 is not the build record's" % b)
    boots = {}
    for b in BOOTS:
        try:
            sb = open(serials[b], "rb").read()
        except OSError as e:
            print("readout: cannot read the serial log of %s (%s)" % (b, e))
            return 2
        boots[b] = serial_lines(sb)
        say("readout: boot %s serial=%s sha256=%s bytes=%d lines=%d" % (
            b, tilde(os.path.abspath(serials[b])), sha(sb), len(sb), len(boots[b])))
    rec_lines = rec_b.decode("utf-8", "replace").rstrip("\n").split("\n")
    say(judge(boots, texts, rec_lines, man_b, run_problems, decode, say))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
