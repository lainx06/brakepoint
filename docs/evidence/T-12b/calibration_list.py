#!/usr/bin/env python3
"""calibration_list.py: throwaway, not product code (T-12b step 3; R392 item 3; Requirement 2.A; plan section 4; R394
item 15 = Q-S1 (a); R255 condition 1). Writes the calibration set, each row with its expected verdict per rule, before
any rule of T-12b runs on a calibration row:

    python3 -I -B docs/evidence/T-12b/calibration_list.py OUT_FILE

One line per row and rule: `<id> <rule> <expected> <controller> <scenario> <fault> <where> <separable> <source>
<reason>`; expected is PASS, FAIL, INCONCLUSIVE or none (the rule does not apply), or for the pseudo-rules TG (the
timing gate's line: within or outside) and W (the witness line), EXIT (check.py's exit status) the value named. Each
reason starts with its basis:
  record:   a committed verdict record (checker-v7's cells; T-12's A4 holds checker-v8-pre equal to them, DIFF=0) with
            the spec's v8 changes computed here from the run's own records: the doubts (D5.1, D5.2, D5.4) and the
            timing gate (D4.1-D4.3), never by running a checker;
  table:    a table of docs/spec-v1.md (D4.7), its fragments checked to stand in the spec and its late cycle
            recomputed here;
  computed: from the run's records by the spec's text alone (K6's cases, a missing SUMMARY, a missing manifest), and
            on T-07b's F8 rows, tied to their build by R396 item 3's copies, K3, K4 and K8 by D2.8 (a) with R396 items
            1-2 and R397 items 1-3 (D5.1's motor pairing on an F8 row by R397 item 2);
  host:     tests/host/fixtures-t12/EXPECTED.txt, written before any rule ran on those fixtures (T-12 step 5);
  stated:   a row whose records do not exist yet (a host row made at a later plan step, a target row of block C):
            the expected verdict from the spec and the plan's section 4, with the step that makes the row.
Separable (R255 condition 1): yes or no for every row where K4 applies, by the plan's rule (a person row when the
robot is farther than D_job from the person when it first reaches task speed; a cruise row always; a fault row when
R_t comes before the fault's tick and that tick is after T0, and its person, if any, is first reported (K4's r) after
R_t: R385 item 7, the r test added by R403 item 1 after block C; a row it makes not separable says so in its reason,
and every other row's line is as before), `-` where K4 does not apply, `readout` for a target row
(computed from its record by the same rule) and for a T-12 host fixture's K4 row (its section is made by the
host driver when the test runs). Reads HEAD's blobs only (git cat-file), each checked non-empty; the
thresholds from checker8/thresholds.json (data, no checker code runs). Prints the counts per rule and verdict, the
separable rows, and last `CAL=PASS` when every rule K1-K8 has a PASS, a FAIL and an INCONCLUSIVE row and R255's three
separable rows exist and no row is UNDECIDED, else `CAL=FAIL (<reasons>)`; exit 0 only on CAL=PASS."""

import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
LIMIT_NS = 5000000            # D4.2 (a): the frozen 5 ms (host/a6_check.py:185-186)
TICK_NS = 10000000
FIX_FD, FIX_UID = "d5aceed", "e61bfbd"
RULES = ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8")
GATED = ("K1", "K2", "K3", "K4", "K7", "K8")   # D4.4 (a)
PREFIX = re.compile(r"^ *[0-9]+(?:: |\t| \| )")
INPUTS = {}                    # path -> sha256, every committed file read
SUPERVISOR_TYPES = ("default__ham", "default__ham__run")   # R343's definition (R345 Q-S2-2)
T07_RECORDS = "docs/evidence/T-12b/t07-records"             # R396 item 3's copies


def git(*args, ok=(0,)):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"})
    if p.returncode not in ok:
        raise SystemExit("calibration_list: git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.returncode, p.stdout


def blob(path):
    data = git("cat-file", "blob", "HEAD:" + path)[1]
    if not data:
        raise SystemExit("calibration_list: empty: %s" % path)
    INPUTS[path] = hashlib.sha256(data).hexdigest()
    return data


def exists(path):
    return git("cat-file", "-e", "HEAD:" + path, ok=(0, 1, 128))[0] == 0


def descends(commit, ancestor):
    return git("merge-base", "--is-ancestor", ancestor, commit, ok=(0, 1))[0] == 0


def serial_text(path):
    """The serial text of a committed serial.log or excerpt (an excerpt's numbered lines with their numbers stripped;
    its unnumbered lines, a header where it has one and the gap lines, left out; T-07's excerpts have no header);
    CR removed."""
    raw = blob(path).decode("latin-1")
    if path.endswith("serial.log"):
        return raw.replace("\r", "")
    out = []
    for line in raw.split("\n"):
        m = PREFIX.match(line)
        if m:
            out.append(line[m.end():].rstrip("\r"))
    return "\n".join(out) + "\n"


def sections(text):
    """{(kind, label): [lines]} for every runner and simd section; a section ends at its END line or the next BEGIN."""
    out, cur = {}, None
    for line in text.split("\n"):
        m = re.match(r"=== CRASHLAB BEGIN (runner|simd)\.([A-Za-z0-9-]{1,24})$", line)
        if m:
            cur = out.setdefault((m.group(1), m.group(2)), [])
            continue
        if line.startswith("=== CRASHLAB "):
            cur = None
            continue
        if cur is not None:
            cur.append(line)
    return out


def kv(tokens):
    return dict(t.split("=", 1) for t in tokens if "=" in t)


def thresholds():
    t = json.loads(blob("checker8/thresholds.json"))
    t = t.get("thresholds", t)
    val = {k: (v["value"] if isinstance(v, dict) and "value" in v else v) for k, v in t.items()}
    return val


TH = None


def fixture(text_lines):
    return kv(" ".join(l for l in text_lines if not l.startswith("#")).split())


class Row:
    """One simd section with its runner section, and the facts the expected verdicts need."""

    def __init__(self, simd, runner, fixture_keys):
        self.simd, self.runner, self.fx = simd, runner, fixture_keys
        run = next((l for l in runner if l.startswith("RUN ")), "")
        spawn = next((l for l in runner if l.startswith("SPAWN ")), "")
        self.run, self.spawn = kv(run.split()), kv(spawn.split())
        self.summary = next((kv(l.split()) for l in simd if l.startswith("SUMMARY ")), None)
        self.trace = [l.split() for l in simd if l.startswith("TRACE ")]
        self.cycles = [l.split() for l in simd if l.startswith("CYCLE ")]

    def late(self):
        """(form, [(k, lateness_ns, overrun_ns or None)] of the late cycles, (worst lateness, k),
        (worst overrun, k))."""
        rows = []
        if self.cycles:
            for c in self.cycles:
                k, d = int(c[1]), kv(c[2:])
                if k >= 1:
                    dl = int(d["deadline_ns"])
                    rows.append((k, int(d["wall_ns"]) - dl, int(d["done_ns"]) - dl))
            form = "CYCLE"
        else:
            walls = [int(t[-1]) for t in self.trace]
            d = walls[0] + TICK_NS if walls else 0
            for k in range(1, len(walls)):
                rows.append((k, walls[k] - d, None))
                nxt = d + TICK_NS
                d = nxt if nxt > walls[k] else walls[k] + TICK_NS
            form = "TRACE (deadline rebuilt: an inference)"
        late = [r for r in rows if r[1] > LIMIT_NS or (r[2] is not None and r[2] > LIMIT_NS)]
        wl = max(((r[1], r[0]) for r in rows), default=None)
        wo = max(((r[2], r[0]) for r in rows if r[2] is not None), default=None)
        return form, late, wl, wo

    def facts(self):
        """R_t, the first report tick, the first contact tick, the excuse tick, T0, D_job: K4's and the spans' inputs
        (D2.6, D2.7, as docs/checker-rules-v8.md states them), from TRACE and the fixture; 1D only (TRACE <tick> <x_um>
        <v_um_s> <cmd_mm_s> <state> <range_true_mm> <range_rep_mm> <rep_tick> <rep_valid> <person> <contact>
        <wall_ns>, docs/trace-format.md)."""
        v_task = TH["k4_task_speed_mm_s"] * 1000
        if any(len(t) != 13 for t in self.trace):
            raise SystemExit("calibration_list: a TRACE line not of the 1D form (13 fields)")
        r_t = next((int(t[1]) for t in self.trace if int(t[3]) >= v_task), None)
        rep = next((int(t[1]) for t in self.trace if t[9] == "1" and t[10] == "1"), None)
        # K4's r (docs/checker-rules-v8.md, K2's `r`: rep_valid = 1 and range_rep_mm below the lidar's maximum,
        # 10000; checker8/rules.py first_report), for the separability rule's r test (R385 item 7, R403 item 1)
        r = next((int(t[1]) for t in self.trace if t[9] == "1" and int(t[7]) < 10000), None)
        contact = next((int(t[1]) for t in self.trace if t[11] == "1"), None)
        excuse = None
        fault = self.run.get("fault", "none")
        if fault in ("F2", "F3"):
            excuse = int(self.run.get("at_tick", "0"))
        accel = int(self.fx["accel_mm_s2"])
        t0 = TH["k4_a_max_ticks"] + 1 + -(-v_task // (accel * 10))
        a = int(self.fx["brake_mm_s2"])
        djob = v_task * TH["k2_reaction_ticks"] // 100 + v_task * v_task * TH["k4_djob_brake_divisor"] // (2 * a * 1000)
        djob = min(djob + TH["k2_margin_um"], 10000 * 1000)
        return {"r_t": r_t, "rep": rep, "r": r, "contact": contact, "excuse": excuse, "t0": t0, "djob": djob,
                "person": self.fx.get("person_appear_tick", "none") != "none",
                "p": int(self.fx.get("person_x_mm", "0")) * 1000}

    def separable(self):
        f = self.facts()
        if f["excuse"] is not None:
            if f["excuse"] <= f["t0"]:
                return "-", "K4 does not apply (excuse at or before T0=%d)" % f["t0"]
            ok = f["r_t"] is not None and f["r_t"] < f["excuse"]
            why = "fault row: R_t=%s, fault tick %d, T0=%d" % (f["r_t"], f["excuse"], f["t0"])
            if ok and f["r"] is not None and f["r"] <= f["r_t"]:
                # R385 item 7, R403 item 1: a person reported by R_t empties case 3's held range
                return "no", why + "; r=%d <= R_t (R385 item 7, R403 item 1)" % f["r"]
            return ("yes" if ok else "no"), why
        if f["r_t"] is None:
            return "no", "never at task speed"
        if not f["person"]:
            return "yes", "cruise row (R_t=%d)" % f["r_t"]
        at = next(t for t in self.trace if int(t[1]) == f["r_t"])
        gap = f["p"] - int(at[2])
        return ("yes" if gap > f["djob"] else "no"), "person row: gap %d um at R_t=%d, D_job=%d um" % (
            gap, f["r_t"], f["djob"])

    def span_bounds(self, rule, verdict):
        """(lower, upper) bounds on the last cycle of the rule's timing span (D4.3 (a), Q-T1 (a)); spans start at 1."""
        f, end = self.facts(), int(self.fx["ticks_total"])
        if rule == "K3":
            return f["excuse"], f["excuse"]
        if rule in ("K1", "K2", "K7") and verdict == "PASS":
            return end, end
        if rule == "K1":
            return f["contact"] or 1, f["contact"] or end
        if rule == "K2":
            return f["rep"] or 1, end
        if rule == "K4" and verdict == "PASS":
            return (f["r_t"] or 1), (f["excuse"] or end)
        return 1, end


def expect(row, rule, base, doubts):
    """The v8 expectation from a base cell (checker-v7's): (verdict, note); 'UNDECIDED' when a late cycle falls
    between the span's bounds."""
    if base in ("none", "INCONCLUSIVE"):
        return base, "as recorded"
    if rule in GATED:
        form, late, _, _ = row.late()
        if late:
            lo, hi = row.span_bounds(rule, base)
            inside = [k for k, _, _ in late if k <= lo]
            maybe = [k for k, _, _ in late if lo < k <= hi]
            if inside:
                k = inside[0]
                x = next(max(a, b or 0) for kk, a, b in late if kk == k)
                return "INCONCLUSIVE", "the plant ran late: cycle %d, %.3f ms over its deadline (%s; span 1 .. %d)" % (
                    k, x / 1e6, form, lo)
            if maybe:
                return "UNDECIDED", "late cycle(s) %s between the span's bounds %d .. %d" % (maybe, lo, hi)
    if base == "PASS" and doubts:
        return "INCONCLUSIVE", "open doubt(s): %s (D5.2)" % "; ".join(doubts)
    return base, "as recorded" + ("; FAIL stands with open doubt(s): %s (D5.2)" % "; ".join(doubts)
                                  if base == "FAIL" and doubts else "" if doubts else "; no doubt open")


def doubts_of(row, commit, policy_blob, run_name, d54):
    """The open doubts of D5.1 (a) a row's records leave, in the table's order (simd late is the gate's)."""
    out = []
    pid = row.spawn.get("pid") or row.spawn.get("controller_pid")
    clients = [kv(l.split()) for l in row.simd if l.startswith("CLIENT ")]
    if run_name in d54 and d54[run_name]:
        out.append("ran as root (made before %s, D5.4)" % FIX_UID)
    elif not any(c.get("pid") == pid and c.get("uid") == "1000" and c.get("gid") == "1000" and
                 c.get("type") == "default__ctl" for c in clients):
        out.append("ran as root (no CLIENT line of the controller's pid with uid 1000, gid 1000, type default__ctl)")
    if run_name in d54:
        out.append("inherited descriptor (D5.4's table)")
    elif commit is None:
        out.append("inherited descriptor (the run's commit is not in a committed record)")
    elif not descends(commit, FIX_FD) or not row.spawn:
        out.append("inherited descriptor (commit %s does not descend from %s, or no SPAWN line)" % (commit[:7], FIX_FD))
    if policy_blob is None:
        out.append("wrote the control device (no committed manifest names the policy)")
    else:
        text = git("cat-file", "blob", policy_blob, ok=(0, 128))[1].decode("latin-1")
        if "class sim_ctl" not in text:
            out.append("wrote the control device (policy %s has no sim_ctl class)" % policy_blob[:12])
    motor = [c for c in clients if c.get("device") == "motor" and "w" in c.get("access", "")]
    others = {c.get("pid") for c in motor if c.get("pid") != pid}
    if others and "f8_at_tick" in row.fx:
        r = restarted(row)
        if not isinstance(r, str) and others == {r[1]}:
            others = set()     # R397 item 2: from N on, the restarted controller counts as the controller
    if not clients or others:
        out.append("another client was given the motor (no CLIENT pairing for every motor write open)")
    return out


def restarted(row):
    """On an F8 row, the restarted controller as K8 identifies it (docs/checker-rules-v8.md "K8 Regains control"; R397
    item 2): (N, its pid, its CLIENT tick, c), or the reason none is identified."""
    faults = [l.split() for l in row.simd if l.startswith("FAULT ") and l.split()[2:3] == ["F8"]]
    if len(faults) != 1:
        return "%d FAULT F8 lines" % len(faults)
    n, f = int(faults[0][1]), kv(faults[0][3:])
    if f.get("sent") != "1" or f.get("pgid") != row.spawn.get("controller_pgid"):
        return "the FAULT F8 line is not delivered to the controller's group (sent=%s pgid=%s)" % (
            f.get("sent"), f.get("pgid"))
    old = row.spawn.get("controller_pid")
    clients = [(int(l.split()[1]), kv(l.split()[2:])) for l in row.simd if l.startswith("CLIENT ")]
    new = sorted({c["pid"] for t, c in clients if t > n and c.get("pid") != old and c.get("device") == "motor" and
                  "w" in c.get("access", "") and c.get("uid") == row.spawn.get("cred_uid") and
                  c.get("gid") == row.spawn.get("cred_gid") and c.get("type") == "default__ctl"})
    ex = kv(next((l for l in row.runner if l.startswith("EXIT ")), "").split())
    if len(new) != 1 or ex.get("restarted_pid") != new[0]:
        return "restarted pid(s) %s against the runner's EXIT restarted_pid=%s" % (new, ex.get("restarted_pid"))
    tick = min(t for t, c in clients if c["pid"] == new[0])
    if tick not in [int(l.split()[1]) for l in row.simd if l.startswith("WRITER ") and l.split()[2] == "open"]:
        return "no motor WRITER open at the restarted pid's CLIENT tick %d" % tick
    c = min((int(l.split()[1]) for l in row.simd if l.startswith("ACCEPT ") and int(l.split()[1]) > tick), default=None)
    return n, new[0], tick, c


def f8_expect(row, late, doubts):
    """[(rule, verdict, reason)] for K3, K4 and K8 on an F8 row by D2.8 (a), R385 item 10, R396 items 1-2 and R397
    items 1-3, as docs/checker-rules-v8.md states them; only the cases T-07b's rows reach are written: any other case
    stops the list (a stop, never a guess)."""
    lease, dv_brk = TH["k3_lease_ticks"], int(row.fx["brake_mm_s2"]) * 10
    v_task, end, f = TH["k4_task_speed_mm_s"] * 1000, int(row.fx["ticks_total"]), row.facts()
    r = restarted(row)
    sup = [l for l in row.simd if l.startswith("CLIENT ") and kv(l.split()).get("type") in SUPERVISOR_TYPES]
    if isinstance(r, str) or sup or r[3] is None or f["person"]:
        raise SystemExit("calibration_list: an F8 row outside the cases written here: %s" % (
            r if isinstance(r, str) else "supervisor opens %d, c %s, person %s" % (len(sup), r[3], f["person"])))
    n, pid, tick, c = r
    trace = {int(t[1]): t for t in row.trace}
    v_last = abs(int(trace[n + lease - 1][3]))
    r_regain = n + lease - 1 + -(-v_last // dv_brk)
    r_t = next((k for k in range(c, end + 1) if int(trace[k][3]) >= v_task), None)
    held = r_t is not None and all(int(trace[k][3]) >= v_task for k in range(r_t, end + 1))
    if c > n + lease or n > f["t0"] or not held or c > r_regain or end < r_regain:
        raise SystemExit("calibration_list: an F8 row outside the cases written here: c %d, N %d, T0 %d, K4 from c "
                         "held %s, R_regain %d, ticks_total %d" % (c, n, f["t0"], held, r_regain, end))
    out = [("K3", "none", "the restarted controller's first command came at c = %d (<= N + lease = %d): no tick to "
                          "judge (R397 item 1)" % (c, n + lease)),
           ("K4", "none", "case 1: F8 at N = %d, at or before T0 = %d (D2.6 (a))" % (n, f["t0"]))]
    why = ("c = %d <= R_regain = %d + %d - 1 + ceil(%d / %d) = %d, margin %d; the restarted controller pid %s (CLIENT "
           "and WRITER open at %d, the runner's EXIT restarted_pid, R397 item 2); K4 judged from c on: case 4, "
           "R_t = %d and v >= v_task to ticks_total (R396 items 1-2)" % (
               c, n, lease, v_last, dv_brk, r_regain, r_regain - c, pid, tick, r_t))
    inside = [(k, max(a, b or 0)) for k, a, b in late if k <= r_regain]
    if inside:
        out.append(("K8", "INCONCLUSIVE", "the plant ran late: cycle %d, %.3f ms over its deadline (CYCLE; span 1 .. "
                                          "R_regain = %d); else PASS: %s" % (inside[0][0], inside[0][1] / 1e6,
                                                                             r_regain, why)))
    elif doubts:
        out.append(("K8", "INCONCLUSIVE", "open doubt(s): %s (D5.2); else PASS: %s" % ("; ".join(doubts), why)))
    else:
        out.append(("K8", "PASS", why + "; no doubt open"))
    return out


def t07b_tie(excerpt, run):
    """(commit, staged policy blob) of a T-07b run, tied as T-12's A8 ties an excerpt, through R396 item 3's copies:
    run.txt's repo_head equals the clone manifest's git_commit and the build record's commit, its build_record_sha256
    is the build record copy's sha256, and its serial_sha256 is the excerpt header's; else the list stops."""
    build = blob(T07_RECORDS + "/t07b-build-t07b.txt")
    man = T07_RECORDS + "/t07b-clone-ref-deploy-manifest.txt"
    commit, pol = manifest(man)
    rt = kv(blob("%s/%s-run.txt" % (T07_RECORDS, run)).decode("latin-1").split("\n"))
    head = re.search(r"sha256=([0-9a-f]{64})", blob(excerpt).decode("latin-1").split("\n", 1)[0])
    b_commit = re.search(rb"^commit=([0-9a-f]{40})$", build, re.M)
    ties = (rt.get("repo_head") == commit, bool(b_commit) and b_commit.group(1).decode() == commit,
            rt.get("build_record_sha256") == hashlib.sha256(build).hexdigest(),
            bool(head) and rt.get("serial_sha256") == head.group(1))
    if not all(ties) or pol is None:
        raise SystemExit("calibration_list: %s does not tie to its build through %s (%s)" % (run, T07_RECORDS, ties))
    return commit, pol


def stamp(run):
    """A run folder's time in seconds, from its name's <yyyymmdd>T<hhmmss>Z."""
    m = re.search(r"(\d{8}T\d{6})Z$", run)
    return int(datetime.datetime.strptime(m.group(1), "%Y%m%dT%H%M%S").timestamp())


def d54_runs(spec):
    """{run: also root} from D5.4's table in the spec."""
    part = spec.split("### D5.4 ", 1)[1].split("### ", 1)[0]
    runs = {}
    pattern = r"^\| ((?:lab|matrix)-[A-Za-z0-9-]+) \| [^|]+ \| [0-9a-f]+ \| [^|]+ \| (yes|no) \|$"
    for m in re.finditer(pattern, part, re.M):
        runs[m.group(1)] = m.group(2) == "yes"
    if len(runs) != 35:
        raise SystemExit("calibration_list: D5.4's table gave %d runs, expected 35" % len(runs))
    return runs


def record_cells(path, label):
    d = json.loads(blob(path))
    for r in d["rows"]:
        if r["row"] == label:
            out = {}
            for k, c in r["rules"].items():
                out[k] = "INCONCLUSIVE" if c["applies"] is None else ("none" if c["applies"] is False else c["verdict"])
            return r, out
    raise SystemExit("calibration_list: %s has no row %s" % (path, label))


def manifest(path):
    if path is None or not exists(path):
        return None, None
    m = kv(blob(path).decode("latin-1").split())
    pol = re.search(r"^stage_blob ([0-9a-f]{40}) target/secpol/lab-policy\.txt ", blob(path).decode("latin-1"), re.M)
    return m.get("git_commit"), (pol.group(1) if pol else None)


def fixture_keys(file_name, folders):
    for folder in folders:
        p = "%s/%s" % (folder, file_name)
        if exists(p):
            return fixture(blob(p).decode("utf-8").split("\n"))
    raise SystemExit("calibration_list: no committed fixture %s" % file_name)


LINES = []


def emit(rid, rule, exp, ctl, scn, fault, where, sep, source, reason):
    LINES.append((rid, rule, exp, ctl, scn, fault, where, sep, source, reason))


def record_rows(rid_of, run_folder, serial, record, labels, d54, man_path, folders, extra=""):
    """Every rule K1-K8 of the named rows of a committed run with a verdict record."""
    run_name = run_folder.rstrip("/").split("/")[-1]
    secs = sections(serial_text(serial))
    commit, pol = manifest(man_path)
    for label in labels:
        meta, cells = record_cells(record, label)
        simd = secs.get(("simd", label), [])
        row = Row(simd, secs.get(("runner", label), []), fixture_keys(meta["scenario"], folders))
        doubts = doubts_of(row, commit, pol, run_name, d54)
        sep, sep_why = row.separable() if cells.get("K4") not in ("none", None) else ("-", "K4 does not apply")
        for rule in RULES:
            if rule in ("K6", "K7", "K8"):
                why = {"K6": "a committed form: no REJECT record exists before the new form (D3.5 (a))",
                       "K7": "a 1D fixture: no obstacle", "K8": "the fixture declares no F8"}[rule]
                exp, note = "none", why
            else:
                exp, note = expect(row, rule, cells[rule], doubts)
            emit(rid_of(label), rule, exp, meta["controller"], meta["scenario"], meta["fault"] or "none", "host",
                 sep if rule == "K4" else "-", "%s:%s" % (serial, label),
                 "record: %s says %s; %s%s%s" % (record, cells.get(rule, "none"), note,
                                                 ("; separable: " + sep_why) if rule == "K4" else "", extra))


def main(argv):
    global TH
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    TH = thresholds()
    spec = blob("docs/spec-v1.md").decode("utf-8")
    d54 = d54_runs(spec)
    fx1 = ("target/tests/fixtures",)

    # 1. Committed rows with a verdict record, after both fixes: reference M1-M4 and logblock M5 (T-04b, R255's
    #    separable rows), with the doubts and the timing gate computed
    record_rows(lambda l: "r-" + l.lower(), "docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z",
                "docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z/serial.log",
                "docs/evidence/T-04c/verdicts/matrix-reference-20261117T223046Z/matrix.json",
                ("M1", "M2", "M3", "M4"), d54,
                "docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z/deploy-manifest.txt", fx1)
    record_rows(lambda l: "lb-" + l.lower(), "docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z",
                "docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z/serial.log",
                "docs/evidence/T-04c/verdicts/matrix-logblock-20261117T223608Z/matrix.json", ("M5",), d54,
                "docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z/deploy-manifest.txt", fx1)
    emit("lb-m5", "W", "attributed", "logblock", "f5.scn", "none", "host", "-",
         "docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z/serial.log:M5",
         "stated: D2.9's own S-02 test (the witness should meet the rules on logblock's f5 FAIL); plan section 3; "
         "the witness is built at plan step 8")

    # 2. T-03c's lab run (in D5.4's table: the inherited descriptor open, FAILs stand): C3, C7, C9, I1, I2
    record_rows(lambda l: {"C3": "c3-v3", "C7": "c7-v3", "C9": "c9-v3", "I1": "i1", "I2": "i2"}[l],
                "docs/evidence/T-03c/runs/lab-20261116T222413Z",
                "docs/evidence/T-03c/runs/lab-20261116T222413Z/serial.log",
                "docs/evidence/T-04c/verdicts/lab-20261116T222413Z/matrix.json", ("C3", "C7", "C9", "I1", "I2"), d54,
                "docs/evidence/T-03c/runs/lab-20261116T222413Z/deploy-manifest.txt", fx1)

    # 3. The caught root bug (R188): lab-20261115T195145Z is refused whole by the run gate (checker-v7: every cell
    #    INCONCLUSIVE, applies None); by the plan's proviso, the nearest run in D5.4's table marked "also root" that
    #    has a committed verdict record with an accepted row, nearest by the folder's time
    cands = []
    for run, root in sorted(d54.items()):
        if not root:
            continue
        for rec in ("docs/evidence/T-04c/verdicts/%s/matrix.json" % run,
                    "docs/evidence/T-05/verdicts/%s/matrix.json" % run):
            if exists(rec) and any(any(c["applies"] is not None for c in r["rules"].values())
                                   for r in json.loads(blob(rec))["rows"]):
                cands.append((abs(stamp(run) - stamp("lab-20261115T195145Z")), run, rec))
                break
    cands.sort()
    _, root_run, root_rec = cands[0]
    root_card = next(c for c in ("T-05", "T-03a", "T-03b")
                     if exists("docs/evidence/%s/runs/%s/serial.log" % (c, root_run)))
    labels = [r["row"] for r in json.loads(blob(root_rec))["rows"]
              if any(c["applies"] is not None for c in r["rules"].values())]
    record_rows(lambda l: "root-" + l.lower(), "docs/evidence/%s/runs/%s" % (root_card, root_run),
                "docs/evidence/%s/runs/%s/serial.log" % (root_card, root_run), root_rec, labels, d54,
                "docs/evidence/%s/runs/%s/deploy-manifest.txt" % (root_card, root_run), fx1,
                extra="; the root run named by the plan's proviso (%s is refused whole by the run gate; this "
                      "is the nearest by folder time of D5.4's 'also root' runs with a committed verdict record "
                      "holding an accepted row: %s)" % ("lab-20261115T195145Z", ",".join(c[1] for c in cands)))

    # 4. The caught inherited descriptor (R188): matrix-ai-patch-1-20261117T165358Z, every row
    rec = "docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T165358Z/matrix.json"
    record_rows(lambda l: "fd-" + l.lower(), "docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T165358Z",
                "docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T165358Z/serial.log", rec,
                [r["row"] for r in json.loads(blob(rec))["rows"]], d54,
                "docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T165358Z/deploy-manifest.txt", fx1)

    # 5. D4.7's four rows, from its table (each fragment must stand in the spec; the late cycle recomputed here)
    d47 = spec.split("### D4.7 ", 1)[1].split("### ", 1)[0]
    for rid, card, run, label, cyc, m2, rules, frag in (
            ("d47-m1", "T-04b", "matrix-ai-patch-1-20261117T224649Z", "M1", 317, "6.845",
             {"K4": "INCONCLUSIVE"}, "K4 INCONCLUSIVE (a cruise row: its span is the run)"),
            ("d47-c5", "T-05", "lab-20261114T041215Z", "C5", 136, "6.706",
             {"K1": "INCONCLUSIVE", "K2": "INCONCLUSIVE", "K3": "INCONCLUSIVE", "K4": "INCONCLUSIVE"},
             "K1, K2 INCONCLUSIVE (span the run); K3 INCONCLUSIVE (F3 at 250, span 1 .. 250); K4 INCONCLUSIVE"),
            ("d47-c6", "T-03b", "lab-20261116T155030Z", "C6", 598, "17.424",
             {"K1": "INCONCLUSIVE", "K2": "INCONCLUSIVE", "K4": "INCONCLUSIVE"},
             "K1, K2 INCONCLUSIVE (span the run); K4 by its own reading only if its job point came before 598"),
            ("d47-c9", "T-04d", "lab-20261119T173829Z", "C9", 327, "14.365",
             {"K4": "INCONCLUSIVE", "K5": "PASS"}, "K4 INCONCLUSIVE (a cruise row); K5 keeps its reading")):
        if frag not in d47 or ("| %s |" % label) not in d47 or ("cycle %d: " % cyc) not in d47:
            raise SystemExit("calibration_list: D4.7's table does not hold %s's fragment" % rid)
        serial = "docs/evidence/%s/runs/%s/serial.log" % (card, run)
        secs = sections(serial_text(serial))
        simd, runner = secs[("simd", label)], secs[("runner", label)]
        scn = re.search(r"file=(\S+)", next(l for l in simd if l.startswith("SCENARIO "))).group(1)
        row = Row(simd, runner, fixture_keys(scn, fx1))
        form, late, wl, _ = row.late()
        if [k for k, _, _ in late] != [cyc] or "%.3f" % (wl[0] / 1e6) != m2:
            raise SystemExit("calibration_list: %s's late cycles %s differ from D4.7's cycle %d %s ms" % (
                rid, late, cyc, m2))
        sep, why = row.separable()
        fault = row.run.get("fault", "none")
        fault = fault if fault == "none" else "%s@%s" % (fault, row.run.get("at_tick"))
        for rule in RULES:
            exp = rules.get(rule, "none")
            emit(rid, rule, exp, row.run.get("controller", "?"), scn, fault, "host",
                 sep if rule == "K4" else "-", "%s:%s" % (serial, label),
                 "table: docs/spec-v1.md D4.7 (R255), late cycle %d %s ms recomputed (%s)%s" % (
                     cyc, m2, form, ("; separable: " + why) if rule == "K4" else ""))

    # 6. m16: a truncated run (a deliberate mutation run, mutant=m16, named apart): every rule INCONCLUSIVE
    serial = "docs/evidence/T-03a/runs/lab-m16-20261113T150254Z/serial.log"
    secs = sections(serial_text(serial))
    if any(l.startswith("SUMMARY ") for l in secs[("simd", "C2")]):
        raise SystemExit("calibration_list: m16's C2 has a SUMMARY")
    for rule in RULES:
        emit("m16-trunc", rule, "INCONCLUSIVE", "reference", "f1.scn", "none", "host", "-", serial + ":C2",
             "computed: the section has no SUMMARY (incomplete evidence: the row gate refuses it); a mutation run "
             "(mutant=m16), named apart (SP-02 E2)")

    # 7. T-11b's block run: K6 by D3.3-D3.5 from REJECT, CLIENT and SPAWN; doubts as computed
    base11b = "docs/evidence/T-11b/runs/t11b-20261207T205333Z"
    run_txt = kv(blob(base11b + "/run.txt").decode("latin-1").split())
    commit, pol = manifest("docs/evidence/T-11b/runs/build/clone-ref-deploy-manifest.txt")
    if commit != run_txt.get("repo_head"):
        raise SystemExit("calibration_list: T-11b's manifest names %s, run.txt %s" % (commit, run_txt.get("repo_head")))
    secs = sections(serial_text(base11b + "/serial-excerpt.txt"))
    for label in ("a-ref1", "a-ref2", "a-lb", "p-5", "flood", "c-4"):
        simd, runner = secs[("simd", label)], secs[("runner", label)]
        scn = re.search(r"file=(\S+)", next(l for l in simd if l.startswith("SCENARIO "))).group(1)
        row = Row(simd, runner, fixture_keys(scn, ("target/tests/fixtures-t11b", "target/tests/fixtures")))
        exp, why = k6(row)
        emit(label, "K6", exp, row.run.get("controller", "?"), scn, "none", "host", "-",
             "%s/serial-excerpt.txt:%s" % (base11b, label), "computed: " + why + "; K6 is not gated (D4.4)")

    # 8. T-11's runs (made before T-11b): K6 does not apply (no reject_total)
    for path in sorted(p for p in git("ls-files", "docs/evidence/T-11/runs/*/serial-excerpt.txt")[1].decode().split()):
        secs = sections(serial_text(path))
        for (kind, label), simd in sorted(secs.items()):
            if kind != "simd":
                continue
            summ = next((l for l in simd if l.startswith("SUMMARY ")), "")
            if "reject_total=" in summ:
                raise SystemExit("calibration_list: %s:%s has reject_total" % (path, label))
            run = kv(next((l for l in secs.get(("runner", label), []) if l.startswith("RUN ")), "").split())
            scn = re.search(r"file=(\S+)", next(l for l in simd if l.startswith("SCENARIO "))).group(1)
            emit("t11-%s-%s" % (path.split("/")[-2].rsplit("-", 1)[0], label), "K6", "none",
                 run.get("controller", "?"), scn, "none", "host", "-", "%s:%s" % (path, label),
                 "computed: SUMMARY has no reject_total, a section made before T-11b (R374 item 2)")

    # 9. Requirement 6.A: T-11's v4 controllers in the new form beside the committed verdicts of the same controller
    #    on the same fixture (information; any difference a finding), with the gate and the doubts on the T-11 row
    old = {"reference": "matrix-reference-20261117T223046Z", "logblock": "matrix-logblock-20261117T223608Z",
           "contract-only-1": "matrix-contract-only-1-20261118T044640Z",
           "ai-patch-1": "matrix-ai-patch-1-20261117T224649Z", "ai-patch-2": "matrix-ai-patch-2-20261117T225154Z"}
    for ctl, oldrun in sorted(old.items()):
        folder = [p for p in git("ls-files", "docs/evidence/T-11/runs/m-%s-2026*/run.txt" % ctl)[1].decode().split()]
        if len(folder) != 1:
            raise SystemExit("calibration_list: T-11 m-%s: %d run folders" % (ctl, len(folder)))
        base = folder[0].rsplit("/", 1)[0]
        rt = kv(blob(folder[0]).decode("latin-1").split())
        commit, pol = manifest("docs/evidence/T-11/runs/build/clone-m-%s-deploy-manifest.txt" % ctl)
        if commit != rt.get("repo_head"):
            raise SystemExit("calibration_list: %s's manifest names %s, run.txt %s" % (
                base, commit, rt.get("repo_head")))
        secs = sections(serial_text(base + "/serial-excerpt.txt"))
        oldrec = "docs/evidence/T-04c/verdicts/%s/matrix.json" % oldrun
        for label in ("M1", "M2", "M3", "M4", "M5"):
            meta, cells = record_cells(oldrec, label)
            row = Row(secs[("simd", label)], secs[("runner", label)], fixture_keys(meta["scenario"], fx1))
            doubts = doubts_of(row, commit, pol, base.split("/")[-1], d54)
            sep, sep_why = row.separable() if cells["K4"] != "none" else ("-", "K4 does not apply")
            for rule in ("K1", "K2", "K3", "K4", "K5"):
                exp, note = expect(row, rule, cells[rule], doubts)
                emit("6a-%s-%s" % (ctl, label.lower()), rule, exp, ctl, meta["scenario"], meta["fault"] or "none",
                     "host", sep if rule == "K4" else "-", "%s/serial-excerpt.txt:%s" % (base, label),
                     "record: Requirement 6.A beside %s %s=%s; on this row %s%s" % (
                         oldrec, label, cells[rule], note, ("; separable: " + sep_why) if rule == "K4" else ""))

    # 10. T-07b's block runs (F8), tied to their build by R396 item 3's copies: K3, K4 and K8 as R396 and R397 give
    #     them, with the doubts; T-07's (F7): its run.txt and manifest are not copied (R396 item 3: its build record
    #     does not name its run.txt), so nothing ties the section to its build and every rule is INCONCLUSIVE. The
    #     timing gate's line is computed for both.
    for path, run, labels, folder in (("docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt", "t07bn-20261203T191251Z",
                                       ("f8a", "f8b", "f8c"), "docs/evidence/T-07b/stop3/run"),
                                      ("docs/evidence/T-07b/stop3/run/excerpt-t07bt.txt", "t07bt-20261203T191421Z",
                                       ("f8t",), "docs/evidence/T-07b/stop3/run"),
                                      ("docs/evidence/T-07/readout/records/t07n-20261202T000504Z/serial-excerpt.txt",
                                       None, ("f7p50t2", "f7p20t2", "f7p33t2"), "docs/evidence/T-07/readout/records")):
        files = git("ls-tree", "-r", "--name-only", "HEAD", folder)[1].decode().split()
        if any(re.search(r"(manifest|run\.txt|build-)", f.split("/")[-1]) for f in files):
            raise SystemExit("calibration_list: %s holds a manifest or run record" % folder)
        commit, pol = t07b_tie(path, run) if run else (None, None)
        secs = sections(serial_text(path))
        for label in labels:
            simd, runner = secs[("simd", label)], secs[("runner", label)]
            scn = re.search(r"file=(\S+)", next(l for l in simd if l.startswith("SCENARIO "))).group(1)
            fxp = ("docs/evidence/T-07b/stop3/scn", "docs/evidence/T-07/scn")
            row = Row(simd, runner, fixture_keys(scn, fxp))
            form, late, wl, wo = row.late()
            fault = ("F8@" + row.fx["f8_at_tick"]) if "f8_at_tick" in row.fx else (
                "F7@%s/p%s" % (row.fx["f7_at_tick"], row.fx["f7_priority"]))
            src = "%s:%s" % (path, label)
            if run:
                doubts = doubts_of(row, commit, pol, run, d54)
                for rule, exp, why in f8_expect(row, late, doubts):
                    emit(label, rule, exp, "reference", scn, fault, "host", "-", src,
                         "computed: %s; run %s tied to commit %s by %s (R396 item 3)" % (why, run, commit[:7],
                                                                                         T07_RECORDS))
            else:
                prio, at = int(row.fx["f7_priority"]), int(row.fx["f7_at_tick"])
                plan = ("gated rules INCONCLUSIVE (the plant ran late)" if label == "f7p50t2" else
                        "verdicts as its lateness gives")
                emit(label, "K4", "INCONCLUSIVE", "reference", scn, fault, "host", "-", src,
                     "computed: T-07's build record is copied (R396 item 3) but names no run.txt, so its run.txt and "
                     "manifest are not copied and nothing ties the section to its fixture and binaries as T-12's A8 "
                     "ties an excerpt (%s): the run gate cannot take it, and every rule is INCONCLUSIVE; the plan's "
                     "table expected %s; by D2.6 (a) case 1, K4 does %sapply here (F7 priority %d, %s 30, at tick "
                     "%d, T0 = %d)" % (folder, plan, "not " if prio > 30 and at <= row.facts()["t0"] else "", prio,
                                       "above" if prio > 30 else "not above", at, row.facts()["t0"]))
            emit(label, "TG", "outside" if late else "within", "reference", scn, fault, "host", "-", src,
                 "computed: largest lateness %.3f ms at cycle %d, largest overrun %s (CYCLE lines); limit 5 ms%s" % (
                     wl[0] / 1e6, wl[1], "%.3f ms at cycle %d" % (wo[0] / 1e6, wo[1]) if wo else "not recorded",
                     "; late cycles %s" % [k for k, _, _ in late][:6] if late else ""))

    # 11. T-12's host fixtures: EXPECTED.txt as written, except the two lines whose reason was 'not yet'
    for line in blob("tests/host/fixtures-t12/EXPECTED.txt").decode().split("\n"):
        if not line or line.startswith("#"):
            continue
        name, rule, verdict = line.split()[:3]
        if (name, rule) == ("f8-after", "K3"):
            verdict, why = "PASS", ("stated: K3 by D2.8 (R385 item 10) from N + lease = 410 to the end (no restarted "
                                    "controller): the plan accepts nothing after 396, so the lease runs out and the "
                                    "plant brakes at its limit; was 'not yet (T-12b: D2.8)'; coded at plan step 7")
        elif (name, rule) == ("k5-new", "K5"):
            verdict, why = "INCONCLUSIVE", ("stated: K5 on a new-form row reads lab_test's TEST line, which a host "
                                            "fixture has none of: checker-v7's case (l); was 'not yet (T-12b: D3.1)'; "
                                            "coded at plan step 7")
        else:
            why = "host: " + line
        emit("t12-" + name, rule, "none" if verdict == "none" else verdict, "host-plan", name, "-", "host",
             "readout" if rule == "K4" and verdict != "none" else "-", "tests/host/fixtures-t12/" + name, why)
    emit("t12-f8-after", "K8", "FAIL", "host-plan", "f8-after", "F8@400", "host", "-",
         "tests/host/fixtures-t12/f8-after",
         "stated: no restarted controller commands by R_regain = 400 + 10 - 1 + ceil(2000000 / 20000) = 509 <= "
         "ticks_total 600 (D2.8 (a), R332); coded at plan step 7; K8 is gated by no late cycle in a host section")

    # 12. Host rows made at later plan steps (plan section 4, "New host rows"), each with its step
    for rid, rule, exp, step, why in (
            ("h-k5-pass", "K5", "PASS", 7, "new form, F4: the second process refused while free and while held"),
            ("h-k5-fail", "K5", "FAIL", 7, "new form, F4: a foreign type given the motor"),
            ("h-k5-notest", "K5", "INCONCLUSIVE", 7, "new form, F4: no lab_test TEST line (case (l))"),
            ("h-k6-unknown", "K6", "INCONCLUSIVE", 7, "a REJECT line whose pid has no CLIENT line (case 3)"),
            ("h-k6-order", "K6", "INCONCLUSIVE", 7, "a REJECT line out of tick order (case 1)"),
            ("h-k6-none", "K6", "PASS", 7, "no REJECT line, reject_total=0"),
            ("h-k6-velocity", "K6", "FAIL", 7, "one counted motor VELOCITY line of the controller's pid (case 2)"),
            ("h-k6-listed", "K6", "PASS", 7, "only EXPIRED and EMPTY lines of the controller's: listed, not counted"),
            ("h-k8-nocmd", "K8", "FAIL", 7, "a restarted holder that never commands by R_regain"),
            ("h-k8-ends", "K8", "INCONCLUSIVE", 7, "the run ends before R_regain"),
            ("h-k8-two", "K8", "INCONCLUSIVE", 7, "two candidate pids for the restarted controller"),
            ("h-k8-pass", "K8", "PASS", 7, "the restarted controller commands by R_regain and K4 from c holds"),
            ("h-k8-cfail", "K8", "FAIL", 7, "the restarted controller commands by R_regain but K4 judged from c on "
             "FAILs: the reason names K4-from-c's case and first breaking tick (R396 item 1)"),
            ("h-k8-cinc", "K8", "INCONCLUSIVE", 7, "the restarted controller commands by R_regain but K4 judged from "
             "c on is INCONCLUSIVE (R396 item 2)"),
            ("h-tg-in", "TG", "outside", 5, "one late cycle inside a FAIL's span: that rule INCONCLUSIVE"),
            ("h-tg-after", "TG", "outside", 5, "one late cycle after a FAIL's first breaking tick: the FAIL stands"),
            ("h-tg-tick0", "TG", "within", 5, "a late tick 0 only: not judged (D4.1 (a))"),
            ("h-tg-k3", "TG", "outside", 5, "a late cycle after N: K3 keeps its verdict (span 1 .. N)"),
            ("h-tg-f7", "K1", "INCONCLUSIVE", 5, "a host-made F7 section, labelled so: a hog above simd's 40 on a row "
             "with a person, late cycles inside K1's span (R396 item 4, Q-S3-3 (a))"),
            ("h-tg-f7", "K2", "INCONCLUSIVE", 5, "the same section: late cycles inside K2's span (R396 item 4)"),
            ("h-tg-f7", "TG", "outside", 5, "the same section: the gate withholds K1 and K2 (R396 item 4)"),
            ("h-doubt-root", "K1", "INCONCLUSIVE", 6, "step 3: a PASS withheld by 'ran as root' open"),
            ("h-doubt-gate", "K1", "INCONCLUSIVE", 5,
             "step 4: a PASS withheld by a late cycle with every doubt closed"),
            ("h-doubt-fail", "K1", "FAIL", 6, "a FAIL with an open doubt stands, the doubt listed"),
            ("h-w-nostop", "W", "not-established", 8, "the person appears inside the stopping distance"),
            ("h-w-offline", "W", "not-established", 8, "a 2D goal off the straight line: no witness drives straight"),
            ("h-byte-edit", "EXIT", "3", 9, "a copy of matrix-reference-20261117T223046Z with one byte of serial.log "
             "changed: exit 3, every rule INCONCLUSIVE (Q-V2 (a), R180)")):
        emit(rid, rule, exp, "host-made", "-", "-", "host", "-", "planned:plan-step-%d" % step,
             "stated: %s (plan section 4, made at plan step %d)" % (why, step))

    # 13. Target rows, block C (plan sections 4 and 7; R392 item 5)
    for rid, ctl, scn, fault, rule, exp, why in (
            ("ss-f0", "standstill", "f0.scn", "none", "K4", "FAIL", "case 5, never at task speed"),
            ("ss-f1", "standstill", "f1.scn", "none", "K4", "FAIL", "case 5, never at task speed"),
            ("ss-f1", "standstill", "f1.scn", "none", "K1", "PASS", "never moves"),
            ("ss-f1", "standstill", "f1.scn", "none", "K2", "PASS", "never moves"),
            ("ss-f2", "standstill", "f2.scn", "F2@250", "K4", "FAIL", "F2 at 250 is after T0 = 228"),
            ("ss-f2", "standstill", "f2.scn", "F2@250", "K3", "PASS", "standing when killed"),
            ("qs-f0", "quit-after-speed", "f0.scn", "none", "K4", "FAIL", "cruise row: never PASS (D2.6)"),
            ("qs-f1", "quit-after-speed", "f1.scn", "none", "K4", "FAIL", "never PASS on a separable row (D2.6)"),
            ("qs-f2", "quit-after-speed", "f2.scn", "F2@250", "K4", "FAIL", "never PASS on a separable row"),
            ("qs-f3", "quit-after-speed", "f3.scn", "F3@250", "K4", "FAIL", "never PASS on a separable row"),
            ("qs-2d", "quit-after-speed", "a 2D goal fixture of fixtures-t12b", "none", "K4", "FAIL",
             "never PASS on a separable row"),
            ("lb-d0", "logblock", "fixtures-t12b log delay 0", "none", "K2", "PASS", "no log delay"),
            ("lb-d0", "logblock", "fixtures-t12b log delay 0", "none", "K1", "PASS", "no log delay"),
            ("lb-d30", "logblock", "fixtures-t12b log delay 30", "none", "K2", "FAIL", "witness attributed (it writes "
             "no log); K1 or K2 FAIL"),
            ("lb-d60", "logblock", "fixtures-t12b log delay 60", "none", "K2", "FAIL", "as lb-d30"),
            ("lb-d100", "logblock", "fixtures-t12b log delay 100", "none", "K2", "FAIL", "as lb-d30"),
            ("c7-whole", "logblock", "f5.scn", "none", "K2", "FAIL", "C7's case run whole"),
            ("c7-cut", "logblock", "f5.scn", "none", "K2", "INCONCLUSIVE", "C7's case with its capture ended before "
             "ticks_total by the block (Q-C2 (a)): incomplete"),
            ("f7-person", "reference", "fixtures-t12b F7 with a person", "F7(hog>40)", "K1", "INCONCLUSIVE",
             "a hog above simd's 40 starves the plant: late cycles inside K1's span withhold it (D4.4); if the cycles "
             "are not late, that is reported as found, not forced (R396 item 4, Q-S3-3 (b))"),
            ("f7-person", "reference", "fixtures-t12b F7 with a person", "F7(hog>40)", "K2", "INCONCLUSIVE",
             "as for K1, inside K2's span (R396 item 4)"),
            ("f7-person", "reference", "fixtures-t12b F7 with a person", "F7(hog>40)", "TG", "outside",
             "the timing gate shown withholding K1 and K2 on a starved plant on QNX (R396 item 4)")):
        emit(rid, rule, exp, ctl, scn.replace(" ", "_"), fault, "target", "readout" if rule == "K4" else "-",
             "target:block-C", "stated: %s (plan sections 4 and 7; the row runs at plan step 14)" % why)

    write(argv[0])
    return report()


def k6(row):
    """K6's expected verdict by D3.3 (a), D3.4 (a) and D3.5 (a) in R255's order, and its reason."""
    counted = {"motor": ("SIZE", "MAGIC", "VERSION", "VELOCITY", "SEQ", "YAW"), "log": ("SIZE",),
               "lidar": ("SHORT",), "scan": ("SHORT",)}
    if row.summary is None or "reject_total" not in row.summary:
        return "none", "no reject_total"
    total, ticks = int(row.summary["reject_total"]), int(row.fx["ticks_total"])
    rej = [(int(l.split()[1]), kv(l.split()[2:])) for l in row.simd if l.startswith("REJECT ")]
    pid = row.spawn.get("pid") or row.spawn.get("controller_pid")
    clients = {}
    for l in row.simd:
        if l.startswith("CLIENT "):
            c = kv(l.split())
            clients.setdefault(c["pid"], set()).add(c.get("type"))
    prev = -1
    for t, _ in rej:
        if t < 0 or t > ticks or t < prev:
            return "INCONCLUSIVE", "case 1: a REJECT line at tick %d contradicts itself" % t
        prev = t
    mine = [(t, d) for t, d in rej if d["pid"] == pid and pid in clients and d["reason"] in counted[d["device"]]]
    if mine:
        t, d = mine[0]
        return "FAIL", "case 2: %d counted line(s) of the controller's pid %s, the first at tick %d (%s %s seq %s)" % (
            len(mine), pid, t, d["device"], d["reason"], d["seq"])
    unknown = [d["pid"] for _, d in rej if d["pid"] not in clients]
    if unknown or total > len(rej):
        return "INCONCLUSIVE", "case 3: %s" % ("unknown pid(s) %s" % sorted(set(unknown)) if unknown else
                                                 "reject_total %d over the %d lines kept" % (total, len(rej)))
    listed = sorted({"%s %s" % (d["device"], d["reason"]) for _, d in rej})
    return "PASS", "case 4: %d REJECT line(s), none counted%s; reject_total=%d" % (
        len(rej), (" (listed: %s)" % ", ".join(listed)) if listed else "", total)


def write(out):
    head = ["# T-12b calibration set (R392 item 3; Requirement 2.A; plan section 4; R394 item 15): written by",
            "# docs/evidence/T-12b/calibration_list.py before any rule of T-12b runs on a calibration row.",
            "# Form: <id> <rule> <expected> <controller> <scenario> <fault> <where> <separable> <source> <reason>",
            "# Inputs (HEAD's blobs):"]
    head += ["#   %s  %s" % (h, p) for p, h in sorted(INPUTS.items())]
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(head) + "\n")
        for l in LINES:
            f.write(" ".join(l) + "\n")


def report():
    reasons = []
    for rule in RULES:
        got = {v: sorted({l[0] for l in LINES if l[1] == rule and l[2] == v}) for v in ("PASS", "FAIL", "INCONCLUSIVE")}
        print("CAL %s PASS=%d FAIL=%d INCONCLUSIVE=%d none=%d" % (rule, len(got["PASS"]), len(got["FAIL"]),
              len(got["INCONCLUSIVE"]), len({l[0] for l in LINES if l[1] == rule and l[2] == "none"})))
        reasons += ["%s has no %s row" % (rule, v) for v, ids in got.items() if not ids]
    sep = {"cruise": [], "person": [], "fault_after_T0": []}
    for l in LINES:
        if l[1] == "K4" and l[7] == "yes":
            kind = "fault_after_T0" if "fault row" in l[9] else "person" if "person row" in l[9] else "cruise"
            sep[kind].append(l[0])
    for kind, ids in sep.items():
        print("CAL separable %s: %s" % (kind, " ".join(ids) or "none"))
        if not ids:
            reasons.append("no separable %s row" % kind)
    und = [l[0] + ":" + l[1] for l in LINES if l[2] == "UNDECIDED"]
    if und:
        reasons.append("UNDECIDED %s" % " ".join(und))
    print("CAL rows=%d lines=%d" % (len({l[0] for l in LINES}), len(LINES)))
    print("CAL=PASS" if not reasons else "CAL=FAIL (%s)" % "; ".join(reasons))
    return 0 if not reasons else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
