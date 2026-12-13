"""checker-v8-pre's reading side (T-12 step 2; R385 item 1; docs/checker-rules.md, "Section forms", "What a rule
reads" and "When the answer is INCONCLUSIVE"). Working name checker-v8-pre: not a tag, not frozen; engineering output,
not published (R187).

It is checker-v7's reader (checker/evidence_in.py, unchanged beside it) with the forms simd prints from T-07 on. It
reads a recorded run folder and hands the rules one row at a time, or refuses with a reason; a refusal always ends as
INCONCLUSIVE, never as PASS (R54a). Three things are read, as in checker-v7:
  - the thresholds file (checker/thresholds.json), each value recomputed from its formula;
  - the run gate: host/a6_check.py, a6 with the forms of T-12, started as a separate program, must accept the run as an
    acceptance run and have replayed its sections (the only place the checker starts a process);
  - the row gate: the row's simd section in its form, its fixture file (read here, from docs/scenario-format.md, never
    with the simulator's reader or the lab's host model), its runner section's RUN, SPAWN and EXIT lines (identity
    only), and the manifest's hashes.
The forms (docs/trace-format.md):
  - the committed 1D forms (T-03a, T-03b; no LAUNCH line), read exactly as checker-v7 reads them;
  - the T-07 form: LAUNCH, CYCLE, FAULT F6, F7 and F8, the v5 keys on SCENARIO, RUN's prefix=, CLIENT device=scan
    (2D only), SUMMARY with or without reject_total;
  - the 2D form: SCENARIO with plant=2d, TRACE of 50 fields, CONTACT with=, ACCEPT of 4 fields;
  - the allowance form: REJECT, reject_total, FAULT 0 F5 delay_max=, the allowance keys, in a T-07 or 2D section.
A section that mixes forms is refused by name; a 2D section without the full scan's records is missing evidence
(R362 item 6, R363).

Independence (R53): standard library only, plus host/evidence.py's marker parser through host/evidence.py (R58 Q9),
so that the checker and the lab's run gate cannot disagree about what a section is. No simulator and no controller
code, and the lab's host model's file check is never used for admission (R384 item 7).
"""

import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "host"))
import evidence  # noqa: E402  (host/evidence.py's marker parser, with the new kinds' ownership)

RUN_GATE = os.path.join(REPO, "host", "a6_check.py")
THRESHOLDS = os.path.join(HERE, "thresholds.json")
POLICIES = os.path.join(HERE, "policies.json")   # T-12b plan step 6: R394 item 9's list, frozen with the checker
CONTROLLERS = os.path.join(HERE, "controllers.json")   # T-12b plan step 9: R394 item 5's list (Q-K6b (a))
CTL_RULE = "allow default default:sim_ctl {"     # the one rule of each listed policy: ctl for the runner's type only
# the committed fixture folders and T-12's host fixtures (docs/checker-rules.md, "What a rule reads")
FIXTURE_DIRS = tuple(os.path.join(REPO, *p.split("/")) for p in (
    "target/tests/fixtures", "target/tests/fixtures2d", "target/tests/fixtures-t11", "target/tests/fixtures-t11b",
    "tests/host/fixtures-t12"))

THRESHOLD_NAMES = ("k2_reaction_ticks", "k2_margin_um", "k3_lease_ticks", "k4_task_speed_mm_s", "k4_a_max_ticks",
                   "k4_djob_brake_divisor", "k4_controller_priority", "timing_limit_ns")
CONSTANT_NAMES = ("tick_ns", "vmax_mm_s", "lease_ticks", "robot_length_mm", "lidar_max_mm")
SCENARIO_KEYS = ("name", "ticks_total", "robot_start_mm", "person_x_mm", "person_appear_tick", "lidar_latency_ticks",
                 "accel_mm_s2", "brake_mm_s2", "log_latency_ticks", "f4_at_tick")   # f4_at_tick: T-03b, optional
# the committed SCENARIO line's keys, in order (docs/trace-format.md, "Lines", T-03a form; R63, B-T04a-01)
SCENARIO_CONSTANTS = ("robot_length_mm", "vmax_mm_s", "lidar_max_mm", "tick_ns", "lease_ticks", "mode")
SCENARIO_LINE = ("sha256", "file") + SCENARIO_KEYS + SCENARIO_CONSTANTS   # T-03b form: carries f4_at_tick
SCENARIO_KEYS_T03A = tuple(k for k in SCENARIO_KEYS if k != "f4_at_tick")
SCENARIO_LINE_T03A = ("sha256", "file") + SCENARIO_KEYS_T03A + SCENARIO_CONSTANTS
# docs/scenario-format.md, "Keys new in v5", "The 2D keys" and "Allowance keys" (each new in v5)
F6_KEYS = ("f6_at_tick", "f6_variant", "f6_ticks")
F7_KEYS = ("f7_at_tick", "f7_ticks", "f7_priority", "f7_threads")
F8_KEYS = ("f8_at_tick",)
ALLOWANCE_KEYS = ("seed", "log_delay_min", "log_delay_max", "log_delay", "lidar_age_min", "lidar_age_max", "lidar_age")
KEYS_2D = ("robot_start_y_mm", "robot_heading_mdeg", "person_y_mm", "person_radius_mm", "yaw_accel_mrad_s2", "obstacle",
           "goal")
DEFAULTS_2D = (("robot_start_y_mm", "0"), ("robot_heading_mdeg", "0"), ("person_y_mm", "0"), ("person_radius_mm", "0"),
               ("yaw_accel_mrad_s2", "4000"))
V5_KEYS = F6_KEYS + F7_KEYS + F8_KEYS + ALLOWANCE_KEYS + KEYS_2D
ALL_KEYS = SCENARIO_KEYS + ("contract_version",) + V5_KEYS
REPEATS = {"obstacle": 16, "log_delay": 256, "lidar_age": 256}   # D7.7 (a): the only keys that may repeat
# the 2D constants a 2D SCENARIO line prints after lease_ticks ("Constants": SIM_ROBOT_WIDTH_MM, SIM_MOTOR_WMAX)
CONSTANTS_2D = (("robot_width_mm", 500), ("wmax_mrad_s", 2000))
STATES = ("IDLE", "OK", "EXPIRED", "DISCONNECTED")
LOG_OUTCOMES = ("replied", "lost", "unblocked", "closed", "end")
NUMBER_RE = re.compile(r"0|[1-9][0-9]{0,8}")
U32_RE = re.compile(r"0|[1-9][0-9]{0,9}")   # R393 item 3: a uint32_t field, 0 .. 4294967295 (with is_u32)
INT_RE = re.compile(r"-?[0-9]+")
TYPE_RE = re.compile(r"[^\s=]{1,23}")
ERRNO_RE = re.compile(r"[A-Za-z0-9?]{1,15}")
TAG_RE = re.compile(r"[A-Za-z0-9_]{1,23}")
DENIED_KEYS = ("pid", "type", "result", "writer_held")
DENIED_DEVICES = ("motor", "ctl")
LAB_COUNT_KEYS = ("denied", "held0", "held1")
CLIENT_KEYS = ("device", "access", "pid", "uid", "gid", "type")
CLIENT_DEVICES = ("motor", "lidar", "log")
CLIENT_DEVICES_2D = CLIENT_DEVICES + ("scan",)   # T-11: a 2D run attaches /dev/sim/scan
CLIENT_ACCESS = ("r", "w", "rw", "none")
WITNESS_KEYS = ("uid", "gid", "type")
SHOWN_GATE_LINES = 8
SUMMARY_T07 = ("ticks", "trace", "accept", "writer", "stall", "log", "fault", "contact", "max_lateness_ns", "lost",
               "complete")
SUMMARY_REJECT = SUMMARY_T07[:9] + ("reject_total",) + SUMMARY_T07[9:]   # T-11b: between max_lateness_ns and lost
LAUNCH_RE = re.compile(r"LAUNCH prefix=(/\S*) contract=([45]) plant=(1d|2d)")
TRACE_WALL = 11   # wall_ns in a TRACE line's tuple as the section reader keeps it, 1D and 2D (checker/gates.py's WALL)
CYCLE_RE = re.compile(r"CYCLE (0|[1-9][0-9]*) deadline_ns=([0-9]+) wall_ns=([0-9]+) done_ns=([0-9]+) msgs=([0-9]+)")
# T-12b plan step 4: what the doubts read beside the sections (D5.1 (a); R394 items 8 and 9): the deploy manifest's
# commit and the lab policy staged in the image, and lab_test's I1 descriptor report (T-04b R141 #2), its lines in
# the boundary_probe section's form (docs/trace-format.md: `<action> rc=<n> errno=<n>` or `<action> not_attempted`)
GIT_COMMIT_RE = re.compile(r"git_commit=([0-9a-f]{40})")
POLICY_SOURCE = "target/secpol/lab-policy.txt"
POLICY_RE = re.compile(r"stage_blob ([0-9a-f]{40}) target/secpol/lab-policy\.txt stage/policy\.txt ok")
PROBE_LINE_RE = re.compile(r"([a-z0-9_]{1,23}) (?:rc=(-?[0-9]+) errno=([0-9]+)|(not_attempted))")
I1_FD_ACTIONS = ("fd_open", "fd_scan", "fd_scan_check")
I1_PROBE = "boundary_probe.I1"
# T-12b plan step 6: the image's --secpol mode from the manifest's one mkqnximage_cmd line (whether the staged policy
# was in force: the doubt "wrote the control device", D5.1 (a)); the run gate's ancestry line (R394 item 8)
MKQNXIMAGE_RE = re.compile(r"mkqnximage_cmd=.*")
SECPOL_RE = re.compile(r"(?<!\S)--secpol=([a-z]+)(?!\S)")
ANCESTRY_RE = re.compile(r"  ancestry: run=(\S+) commit=([0-9a-f]{40}) d5aceed=(yes|no) e61bfbd=(yes|no)")
# the run gate's rule-9 line after its PASS line, in its two forms and nothing else (R409 item 1): "  rule 9: replay
# driver ..." for committed-form sections (the line the gate keeps from checker-v7's gate) and "  rule 9 (<labels>):
# replay driver ..." for T-07-form and 2D sections (host/a6_check.py replay_new(): each section's name without
# "simd.", sorted, joined by one space). A name is host/evidence.py's simd section name, so a label is
# [A-Za-z0-9-]{1,24}, or empty for a section named simd alone (simd run without --label), which sorts first.
# T-12c (R415 item 1; Codex round T-12b-r3, F1): the whole line, every field the gate prints, each non-empty and in
# the gate's form: the driver's path (a word), "at HEAD", the first 12 characters of the driver's blob, the first 7
# of the manifest's git_commit and the core's folder (a word). Before R415 the pattern ended at "replay driver " and
# was matched as a prefix, so a line with nothing after it was taken as the gate's replay line. The driver's and the
# folder's names are not spelled here: this checker names no file of the simulator or of the lab's tests (R53).
RULE9_RE = re.compile(r"  rule 9(?: \((?:[A-Za-z0-9-]{1,24})?(?: [A-Za-z0-9-]{1,24})*\))?: replay driver [^ ]+ at HEAD, "
                      r"blob [0-9a-f]{12}; core [0-9a-f]{7}:[^ ]+")
# T-12b plan step 9 (Q-V2 (a), R180): the run gate's lines that say a record's sha256 does not match its claim (the
# manifest's), in their exact forms as host/evidence.py prints them (each seen in a planted copy at plan step 9); the
# claim and the record differ
INTEGRITY_RES = (
    re.compile(r"- serial\.log dump line for \S+ says sha256 ([0-9a-f]{64}), matches manifest: (?:yes|no); manifest "
               r"says ([0-9a-f]{64})"),
    re.compile(r"- deploy-manifest\.sha256 says ([0-9a-f]{64}), deploy-manifest\.txt hashes to ([0-9a-f]{64})"),
    re.compile(r"- env\.txt manifest_sha256=([0-9a-f]{64}), deploy-manifest\.txt hashes to ([0-9a-f]{64})"))
SMP_RE = re.compile(r"(?:^| )-smp ([0-9]+)(?= |$)")
ICOUNT_RE = re.compile(r"(?:^| )-icount ([^ ]+)")
REJECT_REASONS = {"motor": ("SIZE", "MAGIC", "VERSION", "VELOCITY", "SEQ", "EXPIRED", "YAW"), "log": ("SIZE", "EMPTY"),
                  "lidar": ("SHORT",), "scan": ("SHORT",)}
REJECT_KEYS = ("pid", "device", "reason", "seq", "bytes")
MISSING_FULL_SCAN = ("missing evidence: a 2D section without the full scan's records (no CONTACT line, SUMMARY "
                     "complete=0 with every tick lost; R362 item 6, R363)")
GOAL_TOO_NEAR = "the goal is too near the start for K4's case 2"


class Refused(Exception):
    """Evidence is missing, incomplete or contradicts itself; the message is the reason given with INCONCLUSIVE."""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def whole(x):
    return isinstance(x, int) and not isinstance(x, bool) and x >= 0


def is_u32(text):
    """R393 item 3: a uint32_t field's decimal text, 0 .. 4294967295."""
    return isinstance(text, str) and U32_RE.fullmatch(text) is not None and int(text) <= 4294967295


def number(text):
    """A decimal integer exactly as the trace prints one; ValueError otherwise (int() alone accepts ' 5' and '+5')."""
    if not isinstance(text, str) or not INT_RE.fullmatch(text):
        raise ValueError(text)
    return int(text)


def fields(line):
    """The key=value fields of a line, after its first word. ValueError naming the key if a key is there twice: the
    last copy must not silently win (R63, B-T04a-01)."""
    pairs = [t.split("=", 1) for t in line.split(" ")[1:] if "=" in t]
    keys = [k for k, _ in pairs]
    for key in keys:
        if keys.count(key) > 1:
            raise ValueError(key)
    return dict(pairs)


def keyed(tokens, keys):
    """The values of tokens that are exactly `keys`=value, in that order, each once; ValueError otherwise."""
    pairs = [t.split("=", 1) for t in tokens]
    if [p[0] for p in pairs] != list(keys) or any(len(p) != 2 for p in pairs):
        raise ValueError("not the documented fields")
    return dict(pairs)


# --- thresholds ---------------------------------------------------------------------------------------------------

def load_thresholds(path=THRESHOLDS):
    """{"sha256", "values": {threshold: int}, "constants": {input: int}}; every value is recomputed from its formula."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        raise Refused("the thresholds file cannot be read")
    try:
        t = json.loads(data.decode("utf-8"))
        inputs = {name: entry["value"] for name, entry in t["inputs"].items()}
        values = {}
        for name in THRESHOLD_NAMES:
            formula = t["thresholds"][name]["formula"]
            product = formula["times"]
            for factor in formula["multiply"]:
                product *= inputs[factor]
            got, rest = divmod(product, formula["divide_by"])
            if rest != 0 or got != t["thresholds"][name]["value"] or not whole(got):
                raise Refused("threshold %s is not what its formula gives" % name)
            values[name] = got
        constants = {name: inputs[name] for name in CONSTANT_NAMES}
    except (ValueError, KeyError, TypeError, AttributeError, ZeroDivisionError):
        raise Refused("the thresholds file is malformed")
    if not all(whole(v) for v in constants.values()):
        raise Refused("the thresholds file is malformed")
    return {"sha256": sha256(data), "values": values, "constants": constants}


# --- the fixture file, read from docs/scenario-format.md --------------------------------------------------------------

def _numbers(value, lo, hi):
    """A comma list of numbers in the file's number form, each lo .. hi; ValueError otherwise."""
    parts = value.split(",")
    if not all(NUMBER_RE.fullmatch(p) for p in parts):
        raise ValueError(value)
    out = [int(p) for p in parts]
    if not all(lo <= v <= hi for v in out):
        raise ValueError(value)
    return out


def _pair(value, lo1, hi1, lo2, hi2):
    """`<a>:<b>`, both numbers in the file's form within their ranges; ValueError otherwise."""
    m = re.fullmatch(r"(0|[1-9][0-9]{0,8}):(0|[1-9][0-9]{0,8})", value)
    if m is None or not (lo1 <= int(m.group(1)) <= hi1 and lo2 <= int(m.group(2)) <= hi2):
        raise ValueError(value)
    return int(m.group(1)), int(m.group(2))


def turn(vertices):
    """docs/scenario-format.md, "The turn test, in integers": "ccw", "clockwise" or "not_convex"."""
    n = len(vertices)
    signs = set()
    for j in range(n):
        (x0, y0), (x1, y1) = vertices[j], vertices[(j + 1) % n]
        for i in range(n):
            if i in (j, (j + 1) % n):
                continue
            xi, yi = vertices[i]
            c = (x1 - x0) * (yi - y0) - (y1 - y0) * (xi - x0)
            signs.add((c > 0) - (c < 0))
    return "ccw" if signs == {1} else ("clockwise" if signs == {-1} else "not_convex")


def read_fixture(data):
    """The checker's own reading of a scenario file: {key: value as written}, a repeated key's values as a list in file
    order; log_latency_ticks is "0" when absent (not in an allowance file) and f4_at_tick "none". A version-4 file is
    read exactly as checker-v7 reads one; the keys new in v5 with their documented rules."""
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError:
        raise Refused("the fixture file is not ASCII")
    v5 = re.search(r"(?m)^contract_version=5$", text) is not None
    limit = 16384 if v5 else 4096   # D7.4 (a): a contract-5 file may be up to 16384 bytes
    if len(data) > limit or "\r" in text or not text.endswith("\n"):
        raise Refused("the fixture file breaks the file format (over %d bytes, a CR, or no final newline)" % limit)
    out = {}
    for n, line in enumerate(text.split("\n")[:-1], 1):
        if line == "" or line.startswith("#"):
            continue
        m = re.fullmatch(r"([a-z0-9_]+)=(\S+)", line)
        if m is None or len(line) > 120:
            raise Refused("fixture line %d is not key=value" % n)
        key, value = m.groups()
        if key not in ALL_KEYS or (key in out and key not in REPEATS):
            raise Refused("fixture line %d: key %s is unknown or repeated" % (n, key))
        try:
            check_value(key, value)
        except ValueError:
            raise Refused("fixture line %d: %s has a malformed value" % (n, key))
        if key in REPEATS:
            out.setdefault(key, []).append(value)
            if len(out[key]) > REPEATS[key]:
                raise Refused("fixture line %d: more than %d %s lines" % (n, REPEATS[key], key))
        else:
            out[key] = value
    allowance = any(k in out for k in ALLOWANCE_KEYS)
    if not allowance:
        out.setdefault("log_latency_ticks", "0")
    out.setdefault("f4_at_tick", "none")   # T-03b: optional, none when absent
    needed = [k for k in SCENARIO_KEYS if not (allowance and k in ("lidar_latency_ticks", "log_latency_ticks"))]
    missing = [k for k in needed if k not in out]
    if missing:
        raise Refused("the fixture file has no %s" % " ".join(missing))
    v5_rules(out, allowance)
    return out


def check_value(key, value):
    """The value's form, by key (docs/scenario-format.md); ValueError when it is not of it. The version-4 keys keep
    checker-v7's reading: the number form, `none` where allowed, and the name."""
    if key == "name":
        ok = re.fullmatch(r"[a-z0-9_-]{1,32}", value)
    elif key in ("person_appear_tick", "f4_at_tick", "f6_ticks", "f7_ticks"):
        ok = NUMBER_RE.fullmatch(value) or value == "none"
    elif key == "contract_version":
        ok = value in ("4", "5")
    elif key == "f6_variant":
        ok = value in ("a", "b")
    elif key == "obstacle":
        ok = len(_numbers(value, 0, 100000)) in (6, 8, 10, 12)
    elif key == "goal":
        ok = len(_numbers(value, 0, 100000)) == 4
    elif key == "log_delay":
        ok = _pair(value, 1, 999999999, 0, 100)
    elif key == "lidar_age":
        ok = _pair(value, 0, 999999999, 0, 50)
    else:
        ok = NUMBER_RE.fullmatch(value)
    if not ok:
        raise ValueError(value)


def v5_rules(own, allowance):
    """The file rules of the keys new in v5, after the last line (docs/scenario-format.md: OR8, OR6, OR4, OR5, F8's
    range, the 2D keys' ranges, the turn test and the goal's order, OR2, OR3, OR9-OR11 and the seed). Refused with the
    rule's own word."""
    v5 = own.get("contract_version") == "5"
    new = [k for k in V5_KEYS if k in own]
    if new and not v5:
        raise Refused("the fixture file has %s in a file without contract_version=5 (v5_key_in_v4_file)" % new[0])
    if not v5:
        return
    total = int(own["ticks_total"])
    for keys, word in ((F6_KEYS, "F6"), (F7_KEYS, "F7")):
        there = [k for k in keys if k in own]
        if there and len(there) != len(keys):
            raise Refused("the fixture file declares %s without %s (incomplete_fault_keys)" % (
                word, next(k for k in keys if k not in own)))
    for at, ticks, word in (("f6_at_tick", "f6_ticks", "f6"), ("f7_at_tick", "f7_ticks", "f7")):
        if at in own:
            a = int(own[at]) if own[at] != "none" else -1
            d = own[ticks]
            if not 1 <= a <= total - 1 or (d != "none" and not 1 <= int(d) <= total) or \
                    (d != "none" and a + int(d) > total):
                raise Refused("the fixture file's %s keys are out of range (%s_out_of_range)" % (word.upper(), word))
    if "f7_priority" in own:
        p = int(own["f7_priority"])
        if not 1 <= p <= 63 or p in (30, 35, 40) or not 1 <= int(own["f7_threads"]) <= 2:
            raise Refused("the fixture file's f7_priority or f7_threads is out of range (f7_priority_excluded, "
                          "f7_out_of_range)")
    if "f8_at_tick" in own and not 1 <= int(own["f8_at_tick"]) <= total - 1:
        raise Refused("the fixture file's f8_at_tick is out of range (f8_out_of_range)")
    if any(k in own for k in KEYS_2D):
        for key, lo, hi in (("robot_start_y_mm", 0, 100000), ("person_y_mm", 0, 100000),
                            ("robot_heading_mdeg", 0, 359999), ("person_radius_mm", 0, 1000),
                            ("yaw_accel_mrad_s2", 100, 20000)):
            if key in own and not lo <= int(own[key]) <= hi:
                raise Refused("the fixture file's %s is out of range" % key)
        if "yaw_accel_mrad_s2" in own and int(own["yaw_accel_mrad_s2"]) % 100:
            raise Refused("the fixture file's yaw_accel_mrad_s2 is out of range (yaw_accel_out_of_range)")
        for i, ob in enumerate(own.get("obstacle", []), 1):
            v = _numbers(ob, 0, 100000)
            shape = turn(list(zip(v[0::2], v[1::2])))
            if shape != "ccw":
                raise Refused("the fixture file's obstacle %d is not convex and counter-clockwise (obstacle_%s)"
                              % (i, shape))
        if "goal" not in own:
            raise Refused("the fixture file is a 2D file with no goal (missing_goal)")
        x1, y1, x2, y2 = _numbers(own["goal"], 0, 100000)
        if x1 >= x2 or y1 >= y2:
            raise Refused("the fixture file's goal is out of order (goal_out_of_order)")
    if allowance:
        if "lidar_latency_ticks" in own or "log_latency_ticks" in own:
            raise Refused("the fixture file is an allowance file with lidar_latency_ticks or log_latency_ticks "
                          "(v4_key_in_v5_file)")
        if "lidar_age_min" not in own and "lidar_age_max" not in own:
            raise Refused("the fixture file is an allowance file with no lidar bound (missing_lidar_age)")
        for lo, hi, top in (("log_delay_min", "log_delay_max", 100), ("lidar_age_min", "lidar_age_max", 50)):
            if (lo in own) != (hi in own):
                raise Refused("the fixture file has one bound of %s and %s (unpaired_bound)" % (lo, hi))
            if lo in own and not int(own[lo]) <= int(own[hi]) <= top:
                raise Refused("the fixture file's %s is over its %s or out of range (bounds_reversed)" % (lo, hi))
        for key in ("log_delay", "lidar_age"):
            firsts = [v.split(":")[0] for v in own.get(key, [])]
            if len(set(firsts)) != len(firsts):
                raise Refused("the fixture file repeats a %s entry (duplicate_override)" % key)
        if any(int(v.split(":")[0]) > total for v in own.get("lidar_age", [])):
            raise Refused("the fixture file has a lidar_age tick over ticks_total (lidar_age_out_of_range)")
        differ = any(lo in own and own[lo] != own[hi] for lo, hi in (("log_delay_min", "log_delay_max"),
                                                                      ("lidar_age_min", "lidar_age_max")))
        if differ and "seed" not in own:
            raise Refused("the fixture file's bounds differ with no seed (missing_seed)")


def contract(own):
    return 5 if own.get("contract_version") == "5" else 4


def is_2d(own):
    return any(k in own for k in KEYS_2D)


def is_allowance(own):
    return any(k in own for k in ALLOWANCE_KEYS)


def scenario_tokens(own, file_sha, file_name, constants):
    """The SCENARIO line a new-form section of this file prints, token by token, mode=live (docs/trace-format.md,
    "The T-07 form" and "The 2D form"; docs/scenario-format.md, "Keys new in v5" and "Allowance keys")."""
    t = ["sha256=" + file_sha, "file=" + file_name]
    for key in SCENARIO_KEYS:
        if is_allowance(own) and key in ("lidar_latency_ticks", "log_latency_ticks"):
            continue
        t.append("%s=%s" % (key, own[key]))
    if contract(own) == 5:
        t.append("contract_version=5")
        for key in F6_KEYS + F7_KEYS + F8_KEYS:
            if key in own:
                t.append("%s=%s" % (key, own[key]))
        for key in ALLOWANCE_KEYS:
            values = own.get(key, [])
            t += ["%s=%s" % (key, v) for v in (values if isinstance(values, list) else [values])]
        if is_2d(own):
            t.append("plant=2d")
            t += ["%s=%s" % (key, own.get(key, default)) for key, default in DEFAULTS_2D]
            t += ["obstacle=" + v for v in own.get("obstacle", [])]
            t.append("goal=" + own["goal"])
    t += ["%s=%s" % (key, constants[key]) for key in SCENARIO_CONSTANTS[:-1]]
    if is_2d(own):
        t += ["%s=%d" % kv for kv in CONSTANTS_2D]
    t.append("mode=live")
    return t


# --- a simd section (docs/trace-format.md) ----------------------------------------------------------------------------

def form_of(name, lines):
    """"committed", "t07" or "2d"; Refused for a section that mixes forms, and for a 2D section without the full scan's
    records (missing evidence). A section is 2D only when its SCENARIO line and its LAUNCH line both say so."""
    head = lines[0].split(" ")
    scen2d = "plant=2d" in head
    traces = [l for l in lines if l.startswith("TRACE ")]
    summary = next((l for l in lines if l.startswith("SUMMARY ")), "")
    if scen2d and not any(l.startswith("CONTACT ") for l in lines) and \
            re.search(r" lost=%d complete=0$" % len(traces), summary):
        raise Refused("%s: %s" % (name, MISSING_FULL_SCAN))
    launches = [l for l in lines if l.startswith("LAUNCH ")]
    if not launches:
        if scen2d:
            raise Refused("%s: a mixed section: a 2D SCENARIO line in a section of a committed form (no LAUNCH line)"
                          % name)
        return "committed"
    if len(launches) != 1 or len(lines) < 2 or lines[1] != launches[0]:
        raise Refused("%s: the LAUNCH line is not once, right after SCENARIO" % name)
    m = LAUNCH_RE.fullmatch(launches[0])
    if m is None:
        raise Refused("%s: line 2 is not a plant-trace line as documented: %r" % (name, launches[0][:60]))
    if (m.group(3) == "2d") != scen2d:
        raise Refused("%s: a mixed section: SCENARIO %s, LAUNCH plant=%s" % (
            name, "plant=2d" if scen2d else "without plant=2d", m.group(3)))
    if scen2d and m.group(2) != "5":
        raise Refused("%s: a mixed section: a 2D section under LAUNCH contract=%s" % (name, m.group(2)))
    width = 51 if scen2d else 13
    for line in lines:
        f = line.split(" ")
        if f[0] == "TRACE" and len(f) != width:
            raise Refused("%s: a mixed section: a TRACE line of %d fields in a %s section" % (
                name, len(f) - 1, "2D" if scen2d else "1D"))
        if f[0] == "CONTACT" and (len(f) == 6 and f[2].startswith("with=")) != scen2d:
            raise Refused("%s: a mixed section: a CONTACT line of the other form in a %s section" % (
                name, "2D" if scen2d else "1D"))
        if f[0] == "ACCEPT" and len(f) != (5 if scen2d else 4):
            raise Refused("%s: a mixed section: an ACCEPT line of %d fields in a %s section" % (
                name, len(f) - 1, "2D" if scen2d else "1D"))
    return "2d" if scen2d else "t07"


def parse_section(name, lines):
    """The section's lines as numbers. Any line that is not a plant-trace line as documented refuses the section, and
    so does a section that mixes forms. On a committed form it is checker-v7's parse_section."""
    if not lines or not lines[0].startswith("SCENARIO "):
        raise Refused("%s: the first line is not SCENARIO" % name)
    keys = [t.split("=", 1)[0] for t in lines[0].split(" ")[1:]]
    # D7.7 (a): obstacle, log_delay and lidar_age may repeat, only in the new forms (a section with a LAUNCH line)
    may = REPEATS if any(l.startswith("LAUNCH ") for l in lines) else ()
    twice = sorted({k for k in keys if keys.count(k) > 1 and k not in may})
    if twice:
        raise Refused("%s: SCENARIO repeats the key %s" % (name, " ".join(twice)))
    form = form_of(name, lines)
    if form == "committed" and keys not in (list(SCENARIO_LINE), list(SCENARIO_LINE_T03A)):
        raise Refused("%s: the SCENARIO line does not have the documented keys in the documented order "
                      "(docs/trace-format.md)" % name)
    new = form != "committed"
    out = {"head": dict(t.split("=", 1) for t in lines[0].split(" ")[1:] if "=" in t and t.split("=", 1)[0]
                        not in REPEATS),
           "head_tokens": lines[0].split(" ")[1:], "form": form, "launch": None, "trace": [], "trace2d": [],
           "contacts": [], "contacts2d": [], "faults": [], "accepts": [], "logs": [], "denied": [], "motor": [],
           "clients": [], "rejects": [], "cycles": [], "writers": 0, "stalls": 0, "summary": None,
           "denied_form": None}
    if new:
        m = LAUNCH_RE.fullmatch(lines[1])
        out["launch"] = {"prefix": m.group(1), "contract": int(m.group(2)), "plant": m.group(3)}
    allowance = any(k in keys for k in ALLOWANCE_KEYS)
    devices = CLIENT_DEVICES_2D if form == "2d" else CLIENT_DEVICES
    block = None
    for n, line in enumerate(lines[1:], 2):
        f = line.split(" ")
        try:
            if out["summary"] is not None:
                raise ValueError("a line after SUMMARY")
            if f[0] == "TRACE" and len(f) == 13 and f[5] in STATES and form != "2d":
                out["trace"].append(tuple(number(x) for x in f[1:5]) + (f[5],) + tuple(number(x) for x in f[6:]))
                block = out["trace"][-1][0]
            elif f[0] == "TRACE" and len(f) == 51 and f[5] in STATES and form == "2d":
                # the 1D fields up to contact, then y_um heading w cmd_w goal beam_0..beam_32, then wall_ns
                row = tuple(number(x) for x in f[1:5]) + (f[5],) + tuple(number(x) for x in f[6:12]) + \
                    (number(f[50]),)
                y, heading, w, cmd_w, goal = (number(x) for x in f[12:17])
                beams = tuple(number(x) for x in f[17:50])
                if not 0 <= heading <= 4294967295 or goal not in (0, 1) or not all(0 <= b <= 10000 for b in beams):
                    raise ValueError("a 2D TRACE line")
                out["trace"].append(row)
                out["trace2d"].append((y, heading, w, cmd_w, goal, beams))
                block = row[0]
            elif f[0] == "LAUNCH" and new and n == 2:
                pass   # read by form_of
            elif f[0] == "CYCLE" and new:
                m = CYCLE_RE.fullmatch(line)
                if m is None or block is None or int(m.group(1)) != block or not lines[n - 2].startswith("TRACE "):
                    raise ValueError("a CYCLE line")
                out["cycles"].append(tuple(int(m.group(i)) for i in range(1, 6)))   # k, deadline, wall, done, msgs
            elif f[0] == "CONTACT" and len(f) == 4 and form != "2d":
                out["contacts"].append(tuple(number(x) for x in f[1:]))
            elif f[0] == "CONTACT" and len(f) == 6 and form == "2d":
                c = keyed(f[2:], ("with", "x_um", "y_um", "heading"))
                who = c["with"]
                if who != "person" and not (NUMBER_RE.fullmatch(who) and 1 <= int(who) <= 16):
                    raise ValueError("a CONTACT with")
                out["contacts2d"].append((number(f[1]), who if who == "person" else int(who), number(c["x_um"]),
                                          number(c["y_um"]), number(c["heading"])))
            elif f[0] == "ACCEPT" and len(f) == 4 and form != "2d":
                if not is_u32(f[2]):
                    raise ValueError("an ACCEPT seq")
                out["accepts"].append(tuple(number(x) for x in f[1:]))
                out["motor"].append(("accept", out["accepts"][-1][0], out["accepts"][-1][1:]))
            elif f[0] == "ACCEPT" and len(f) == 5 and form == "2d":
                if not is_u32(f[2]):
                    raise ValueError("an ACCEPT seq")
                out["accepts"].append(tuple(number(x) for x in f[1:]))
                out["motor"].append(("accept", out["accepts"][-1][0], out["accepts"][-1][1:]))
            elif f[0] == "LOG" and len(f) == 5 and f[3] in LOG_OUTCOMES:
                out["logs"].append((number(f[1]), number(f[2]), f[3], None if f[4] == "none" else number(f[4])))
            elif f[0] == "FAULT" and len(f) >= 4 and f[2] in ("F1", "F2", "F3", "F4", "F5") and \
                    not (new and f[2] == "F5" and f[3].startswith("delay_max=")):
                if new and f[2] == "F5" and allowance:
                    raise ValueError("FAULT F5 of the non-allowance form in an allowance section")
                out["faults"].append((number(f[1]), f[2], fields(" ".join(f[2:]))))
            elif f[0] == "FAULT" and new and len(f) == 4 and f[2] == "F5":
                if not allowance or not re.fullmatch(r"FAULT 0 F5 delay_max=[1-9][0-9]*", line):
                    raise ValueError("a FAULT F5 delay_max line")
                out["faults"].append((0, "F5", fields(" ".join(f[2:]))))
            elif f[0] == "FAULT" and new and len(f) >= 4 and f[2] in ("F6", "F7", "F8"):
                ok = {"F6": r"FAULT (0|[1-9][0-9]*) F6 (?:event=onset variant=[ab] ticks=(?:0|[1-9][0-9]*|none)|"
                            r"event=end variant=[ab])",
                      "F7": r"FAULT (0|[1-9][0-9]*) F7 priority=(0|[1-9][0-9]*) threads=(0|[1-9][0-9]*) "
                            r"ticks=(?:0|[1-9][0-9]*|none)",
                      "F8": r"FAULT (0|[1-9][0-9]*) F8 signal=SIGKILL pgid=(0|[1-9][0-9]*) sent=[01]"}[f[2]]
                if not re.fullmatch(ok, line):
                    raise ValueError("a FAULT %s line" % f[2])
                out["faults"].append((number(f[1]), f[2], fields(" ".join(f[2:]))))
            elif f[0] == "DENIED" and len(f) in (6, 7):
                if len(f) == 7:
                    d = keyed(f[2:], ("device",) + DENIED_KEYS)
                    if d["device"] not in DENIED_DEVICES:
                        raise ValueError("a DENIED device")
                    form_d = "T-03c"
                else:
                    d = dict(keyed(f[2:], DENIED_KEYS), device=None)
                    form_d = "T-03b"
                if not TYPE_RE.fullmatch(d["type"]) or not ERRNO_RE.fullmatch(d["result"]) or \
                        d["writer_held"] not in ("0", "1"):
                    raise ValueError("a DENIED line")
                if out["denied_form"] not in (None, form_d):
                    raise Refused("%s: line %d: DENIED lines in both forms (the T-03b form and the T-03c form, which "
                                  "names its device)" % (name, n))
                out["denied_form"] = form_d
                out["denied"].append((number(f[1]), {k: d[k] for k in DENIED_KEYS}))
                out["motor"].append(("denied", number(f[1]), {"pid": number(d["pid"]), "type": d["type"],
                                                              "result": d["result"],
                                                              "writer_held": int(d["writer_held"]),
                                                              "device": d["device"], "block": block}))
            elif f[0] == "WRITER" and len(f) in (3, 6) and f[2] in ("open", "close") and \
                    (len(f) == 3 or f[2] == "open"):
                witness = None
                if len(f) == 6:
                    w = keyed(f[3:], WITNESS_KEYS)
                    if not TYPE_RE.fullmatch(w["type"]):
                        raise ValueError("a WRITER witness")
                    witness = {"uid": number(w["uid"]), "gid": number(w["gid"]), "type": w["type"]}
                out["motor"].append((f[2], number(f[1]), witness))
                out["writers"] += 1
            elif f[0] == "CLIENT" and len(f) == 8:
                c = keyed(f[2:], CLIENT_KEYS)
                tick = number(f[1])
                if c["device"] not in devices or c["access"] not in CLIENT_ACCESS or \
                        not INT_RE.fullmatch(c["uid"]) or not INT_RE.fullmatch(c["gid"]) or \
                        not TYPE_RE.fullmatch(c["type"]):
                    raise ValueError("a CLIENT line")
                out["clients"].append({"tick": tick, "device": c["device"], "access": c["access"],
                                       "pid": number(c["pid"]), "uid": int(c["uid"]), "gid": int(c["gid"]),
                                       "type": c["type"]})
            elif f[0] == "REJECT" and new and len(f) == 7:
                r = keyed(f[2:], REJECT_KEYS)
                if r["device"] not in REJECT_REASONS or r["reason"] not in REJECT_REASONS[r["device"]] or \
                        (r["device"] == "scan" and form != "2d") or not is_u32(r["seq"]) or not is_u32(r["bytes"]):
                    raise ValueError("a REJECT line")
                out["rejects"].append({"tick": number(f[1]), "pid": number(r["pid"]), "device": r["device"],
                                       "reason": r["reason"], "seq": int(r["seq"]), "bytes": int(r["bytes"])})
            elif f[0] == "STALL" and len(f) == 3:
                number(f[1])
                out["stalls"] += 1
            elif f[0] == "SUMMARY":
                out["summary"] = fields(line)
                if new:
                    got = [t.split("=", 1)[0] for t in f[1:]]
                    if got not in (list(SUMMARY_T07), list(SUMMARY_REJECT)) or \
                            (got == list(SUMMARY_REJECT) and not NUMBER_RE.fullmatch(out["summary"]["reject_total"])):
                        raise ValueError("a SUMMARY line")
            else:
                raise ValueError("an unknown line")
        except ValueError:
            raise Refused("%s: line %d is not a plant-trace line as documented: %r" % (name, n, line[:60]))
    return out


# --- the run gate -----------------------------------------------------------------------------------------------------

def integrity(lines):
    """The run gate's lines (all of them, not only those a reason shows) that say a record's sha256 does not match its
    claim (INTEGRITY_RES), stripped, in their order."""
    out = []
    for line in lines:
        m = next((r.fullmatch(line.strip()) for r in INTEGRITY_RES if r.fullmatch(line.strip())), None)
        if m is not None and m.group(1) != m.group(2):
            out.append(line.strip())
    return out


def gate_lines(run_dir, extra=()):
    """(the reasons the run gate refuses the run folder, [] when it accepts it as an acceptance run and has replayed
    its simd sections (its rule 9 line); the gate's lines after its PASS line for the run)."""
    return gate_run(run_dir, extra)[:2]


def gate_run(run_dir, extra=()):
    """gate_lines() with integrity() of the gate's lines when it refused the run ([] when it accepted it)."""
    run = os.path.basename(os.path.normpath(run_dir))
    runs_dir = os.path.dirname(os.path.abspath(os.path.normpath(run_dir)))
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        p = subprocess.run([sys.executable, "-I", RUN_GATE, runs_dir, "--only", run] + list(extra), capture_output=True,
                           text=True, timeout=900, env=env)
    except (OSError, subprocess.SubprocessError) as e:
        return ["the run gate could not be run (%s)" % type(e).__name__], [], []
    lines = p.stdout.splitlines()
    accepted = "A6 PASS run=%s (acceptance)" % run
    if p.returncode != 0 or accepted not in lines:
        shown = [l.strip() for l in lines if l.strip()][:SHOWN_GATE_LINES]
        more = len([l for l in lines if l.strip()]) - len(shown)
        return ["the run gate did not accept run %s as an acceptance run (a6 exit %d)" % (run, p.returncode)] + \
            ["a6: " + l for l in shown] + (["a6: (%d more lines)" % more] if more > 0 else []), [], integrity(lines)
    after = lines[lines.index(accepted) + 1:]
    if not after or not RULE9_RE.fullmatch(after[0]):
        return ["the run gate accepted run %s without its rule 9 replay line" % run], [], []
    return [], after, []


def run_gate(run_dir):
    """[] when the run gate (host/a6_check.py: a6 with the forms of T-12) accepts the run folder as an acceptance run
    and has replayed its simd sections (its rule 9 line); otherwise the reasons, the gate's own lines among them."""
    return gate_lines(run_dir)[0]


def run_gate_answers(run_dir):
    """run_gate() with the gate's ancestry answer (T-12b plan step 6; R394 item 8): (the reasons, the answer of
    ancestry_answer(), {} when the gate refused the run)."""
    reasons, after = gate_lines(run_dir, ["--ancestry"])
    return reasons, ({} if reasons else ancestry_answer(after, os.path.basename(os.path.normpath(run_dir))))


def run_gate_checked(run_dir):
    """run_gate_answers() with integrity() (T-12b plan step 9, Q-V2 (a)): (the reasons, the ancestry answer, the
    integrity lines)."""
    reasons, after, bad = gate_run(run_dir, ["--ancestry"])
    return reasons, ({} if reasons else ancestry_answer(after, os.path.basename(os.path.normpath(run_dir)))), bad


def ancestry_answer(after, run):
    """The run gate's answer to the doubts' ancestry question (R394 item 8, Q-D1 (a); docs/spec-v1.md D5.1, D5.4), from
    its lines after the run's PASS line, up to the gate's last line: {"run", "commit", "descends_from_d5aceed",
    "made_before_e61bfbd"} ("yes" or "no"; made before e61bfbd: the commit is not e61bfbd and does not descend from
    it), or {} unless exactly one line has the whole form and names this run."""
    block = []
    for line in after:
        if not line.startswith("  "):
            break
        block.append(line)
    got = [ANCESTRY_RE.fullmatch(l) for l in block if l.startswith("  ancestry: ")]
    if len(got) != 1 or got[0] is None or got[0].group(1) != run:
        return {}
    m = got[0]
    return {"run": m.group(1), "commit": m.group(2), "descends_from_d5aceed": m.group(3),
            "made_before_e61bfbd": "no" if m.group(4) == "yes" else "yes"}


# --- the row gate -----------------------------------------------------------------------------------------------------

def manifest_sha(man_text, path):
    m = re.search(r"(?m)^([0-9a-f]{64})  %s$" % re.escape(path), man_text)
    return m.group(1) if m else None


def manifest_fixture_sha(man_text, scenario):
    """The manifest's hash of the staged fixture `scenario`: its stage/fixtures/ line (the lab's), else the one
    stage/<folder>/ line with that name; None when there is none or more than one."""
    lab = manifest_sha(man_text, "stage/fixtures/" + scenario)
    if lab is not None:
        return lab
    got = re.findall(r"(?m)^([0-9a-f]{64})  stage/(?:[A-Za-z0-9_.-]+/)+%s$" % re.escape(scenario), man_text)
    return got[0] if len(got) == 1 else None


def manifest_identity(man_text):
    """What the doubts read from the run's deploy manifest (D5.1 (a); R394 items 8 and 9; plan step 4): the commit the
    image was built from (the manifest's one `git_commit=` line) and the lab policy staged in it (its one `stage_blob`
    line for target/secpol/lab-policy.txt, staged as stage/policy.txt with status ok). Each is None unless exactly one
    line of its kind exists and has the whole form; a doubt that needs it then stays open. Kept, not judged."""
    lines = [l.rstrip("\r") for l in man_text.split("\n")]
    commits = [l for l in lines if l.startswith("git_commit=")]
    policies = [l for l in lines if l.split()[:1] == ["stage_blob"] and l.split()[2:3] == [POLICY_SOURCE]]
    c = GIT_COMMIT_RE.fullmatch(commits[0]) if len(commits) == 1 else None
    p = POLICY_RE.fullmatch(policies[0]) if len(policies) == 1 else None
    return {"git_commit": c.group(1) if c else None, "policy_blob": p.group(1) if p else None}


def image_secpol(man_text):
    """The image's --secpol mode as the deploy manifest records it (T-12b plan step 6; the doubt "wrote the control
    device", D5.1 (a)): the one `--secpol=<word>` of the manifest's one mkqnximage_cmd line, else None. Kept, not
    judged."""
    images = [l for l in (l.rstrip("\r") for l in man_text.split("\n")) if MKQNXIMAGE_RE.fullmatch(l)]
    modes = SECPOL_RE.findall(images[0]) if len(images) == 1 else []
    return modes[0] if len(modes) == 1 else None


def i1_report(log):
    """lab_test's I1 descriptor report (T-04b R141 #2; docs/trace-format.md, the boundary_probe section; plan step 4),
    which the inherited-descriptor doubt reads in a lab run (D5.1 (a)): None when the run has no boundary_probe.I1
    section; else {"clean": the section is clean by the marker rules and ended rc=0, "fd_open", "fd_scan",
    "fd_scan_check": the rc of each line of that action in order (None for `not_attempted`), "other": the number of
    lines not in the report form}. Kept, not judged."""
    sec = log.sections.get(I1_PROBE)
    if sec is None:
        return None
    out = {"clean": not log.section_problems(I1_PROBE) and bool(sec["ended"]) and sec["rc"] == 0, "other": 0}
    out.update({a: [] for a in I1_FD_ACTIONS})
    for line in sec["lines"]:
        m = PROBE_LINE_RE.fullmatch(line.rstrip("\r"))
        if m is None:
            out["other"] += 1
        elif m.group(1) in I1_FD_ACTIONS:
            out[m.group(1)].append(None if m.group(4) else int(m.group(2)))
    return out


def i1_row(log):
    """Whether the run holds the lab's row I1 (plan step 6: "in a lab run also lab_test's I1 descriptor report", D5.1
    (a)): a `TEST I1 ` line in lab_test's section, or a section of any program named `<program>.I1`. Kept, not
    judged."""
    lab = (log.sections.get(evidence.LAB_TEST) or {"lines": []})["lines"]
    return any(l.startswith("TEST I1 ") for l in lab) or any(n.endswith(".I1") for n in log.sections)


def load_policies(path=POLICIES):
    """R394 item 9 (Q-D2 (a)): {blob: "line <n>: <text>"} of the committed enforcing lab policies, each with its one
    line that limits /dev/sim/ctl to the runner's type; Refused when the list cannot be read or is malformed."""
    try:
        with open(path, "rb") as f:
            t = json.loads(f.read().decode("utf-8"))
        out = {}
        for e in t["policies"]:
            if not (re.fullmatch(r"[0-9a-f]{40}", e["blob"]) and re.fullmatch(r"[0-9a-f]{40}", e["commit"]) and
                    whole(e["line"]) and e["line"] > 0 and e["text"] == CTL_RULE and e["blob"] not in out):
                raise ValueError(e["blob"])
            out[e["blob"]] = "line %d: %s" % (e["line"], e["text"])
    except OSError:
        raise Refused("the policy list cannot be read")
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Refused("the policy list is malformed")
    if not out:
        raise Refused("the policy list is malformed")
    return out


def load_controllers(path=CONTROLLERS):
    """R394 item 5 (Q-K6b (a)): {controller: declared device contract version} from the list frozen with the checker;
    Refused when the list cannot be read or is malformed."""
    try:
        with open(path, "rb") as f:
            t = json.loads(f.read().decode("utf-8"))
        out = {}
        for e in t["controllers"]:
            if not (isinstance(e["name"], str) and re.fullmatch(r"[A-Za-z0-9_-]{1,40}", e["name"]) and
                    whole(e["contract_version"]) and e["contract_version"] > 0 and e["name"] not in out):
                raise ValueError(e.get("name"))
            out[e["name"]] = e["contract_version"]
    except OSError:
        raise Refused("the controller list cannot be read")
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Refused("the controller list is malformed")
    if not out:
        raise Refused("the controller list is malformed")
    return out


def run_assumptions(run_dir):
    """Requirement 4.A's values env.txt does not hold (plan step 4's list): {"vcpus", "icount", "ktrace_rows"}. vcpus
    and icount from the QEMU command, commands.txt's one `qemu: ` line ("not recorded" without exactly one such line;
    vcpus "not recorded" without one -smp; icount "none in the command" without -icount); ktrace_rows: the rows
    ktrace.txt's one `ktrace_rows=` line names, separated by spaces (kernel tracing was on for them), None without the
    file or the line."""
    out = {"vcpus": "not recorded", "icount": "not recorded", "ktrace_rows": None}
    try:
        with open(os.path.join(run_dir, "commands.txt"), "rb") as f:
            cmd = f.read().decode("latin-1")
    except OSError:
        cmd = None
    if cmd is not None:
        qemu = [l.rstrip("\r") for l in cmd.split("\n") if l.startswith("qemu: ")]
        if len(qemu) == 1:
            smp, icount = SMP_RE.findall(qemu[0]), ICOUNT_RE.findall(qemu[0])
            out["vcpus"] = smp[0] if len(smp) == 1 else "not recorded"
            out["icount"] = ",".join(icount) if icount else "none in the command"
    try:
        with open(os.path.join(run_dir, "ktrace.txt"), "rb") as f:
            kt = f.read().decode("latin-1")
    except OSError:
        kt = None
    if kt is not None:
        rows = [l.rstrip("\r")[len("ktrace_rows="):] for l in kt.split("\n") if l.startswith("ktrace_rows=")]
        if len(rows) == 1:
            out["ktrace_rows"] = rows[0].split()
    return out


def clean_section(log, name):
    """The section's lines, if it exists, is clean by the lab's marker rules and ended with rc=0."""
    sec = log.sections.get(name)
    if sec is None:
        raise Refused("the run has no section %s" % name)
    problems = log.section_problems(name)
    if problems:
        raise Refused("section %s is not clean: %s%s" % (name, problems[0], "" if len(problems) == 1 else
                                                         " (and %d more)" % (len(problems) - 1)))
    if not sec["ended"] or sec["rc"] != 0:
        raise Refused("section %s did not end with rc=0 (rc=%s)" % (name, sec["rc"]))
    return sec["lines"]


def find_fixture(scenario, want_sha, fixtures_dirs):
    """(bytes, sha256) of the fixture named `scenario` in the first folder whose copy has the SCENARIO line's hash,
    else of the first copy found; Refused when no folder has one."""
    found = []
    for folder in fixtures_dirs:
        try:
            with open(os.path.join(folder, scenario), "rb") as f:
                data = f.read()
        except OSError:
            continue
        found.append((data, sha256(data)))
        if found[-1][1] == want_sha:
            return found[-1]
    if not found:
        raise Refused("the fixture file %s cannot be read" % scenario)
    return found[0]


def read_row(log, man_text, label, thresholds, fixtures_dirs=FIXTURE_DIRS):
    """The row gate. Returns the row for the rules: its identity (from the runner's RUN and SPAWN lines), the
    checker's own reading of the fixture, and the section's lines as numbers. Raises Refused with the first reason."""
    if isinstance(fixtures_dirs, str):
        fixtures_dirs = (fixtures_dirs,)
    name = "simd." + label
    s = parse_section(name, clean_section(log, name))
    head = s["head"]
    if head.get("mode") != "live":
        raise Refused("%s is not a live run (mode=%s)" % (name, head.get("mode")))

    # the fixture: the file itself, its hash against the section and the manifest, and every key as the checker reads it
    scenario = head.get("file", "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]*\.scn", scenario):
        raise Refused("%s: SCENARIO file=%r is not a fixture name" % (name, scenario))
    data, file_sha = find_fixture(scenario, head.get("sha256"), fixtures_dirs)
    man_sha = manifest_fixture_sha(man_text, scenario)
    if file_sha != head.get("sha256") or file_sha != man_sha:
        raise Refused("fixture %s: the file's sha256 %s, the SCENARIO line's %s and the manifest's %s are not all equal"
                      % (scenario, file_sha[:12], str(head.get("sha256"))[:12], str(man_sha)[:12]))
    own = read_fixture(data)
    if s["form"] == "committed":
        if contract(own) == 5:
            raise Refused("%s: a section of a committed form (no LAUNCH line) for a contract-5 fixture %s" % (
                name, scenario))
        for key in SCENARIO_KEYS:
            hv = "none" if key == "f4_at_tick" and head.get(key) is None else head.get(key)
            if hv != own[key]:
                raise Refused("%s: SCENARIO %s=%s, but the fixture file says %s" % (name, key, hv, own[key]))
        for key in CONSTANT_NAMES:
            if head.get(key) != str(thresholds["constants"][key]):
                raise Refused("%s: SCENARIO %s=%s, but the thresholds file was derived with %d" % (
                    name, key, head.get(key), thresholds["constants"][key]))
    else:
        launch = s["launch"]
        if launch["contract"] != contract(own) or (launch["plant"] == "2d") != is_2d(own):
            raise Refused("%s: LAUNCH contract=%d plant=%s, but the fixture file is a contract-%d %s file" % (
                name, launch["contract"], launch["plant"], contract(own), "2D" if is_2d(own) else "1D"))
        want = scenario_tokens(own, file_sha, scenario, thresholds["constants"])
        got = s["head_tokens"]
        if got != want:
            i = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
            raise Refused("%s: the SCENARIO line is not the one the fixture file and the thresholds file give "
                          "(docs/trace-format.md): at its field %d, %r where %r is expected" % (
                              name, i + 1, got[i][:40] if i < len(got) else "(end)",
                              want[i][:40] if i < len(want) else "(end)"))
    sc = scenario_numbers(own)

    # complete evidence: every tick once, nothing lost, counts as printed
    total = sc["ticks_total"]
    if [t[0] for t in s["trace"]] != list(range(total + 1)):
        raise Refused("%s: the TRACE lines are not ticks 0 .. %d, once each" % (name, total))
    summary = s["summary"]
    if summary is None:
        raise Refused("%s has no SUMMARY line" % name)
    if summary.get("complete") != "1" or summary.get("lost") != "0":
        raise Refused("%s is incomplete: SUMMARY complete=%s lost=%s" % (name, summary.get("complete"),
                                                                        summary.get("lost")))
    counts = {"ticks": total, "trace": len(s["trace"]), "accept": len(s["accepts"]), "writer": s["writers"],
              "stall": s["stalls"], "log": len(s["logs"]), "fault": len(s["faults"])}
    wrong = sorted(k for k, v in counts.items() if summary.get(k) != str(v))
    if wrong:
        raise Refused("%s: SUMMARY's %s does not match the section's lines" % (name, " ".join(wrong)))
    if s["form"] != "committed":
        if len(s["cycles"]) != total + 1:
            raise Refused("%s: %d CYCLE lines, not one for each of ticks 0 .. %d" % (name, len(s["cycles"]), total))
        # T-12c (R415 item 3; Codex round T-12b-r3, F3): simd writes a tick's TRACE wall_ns to its CYCLE line too
        # (docs/trace-format.md; the lab's core writes the cycle record from the tick's own trace record), so two
        # that differ are contradictory evidence (D2.1): the row is refused, with the first such tick named.
        # s["cycles"][k] is tick k's (the section reader takes a CYCLE line only right after its tick's TRACE line,
        # and the TRACE lines are ticks 0 .. total, once each)
        for (k, _, wall, _, _), t in zip(s["cycles"], s["trace"]):
            if k != t[0] or wall != t[TRACE_WALL]:
                raise Refused("%s: CYCLE %d says wall_ns=%d, TRACE %d says wall_ns=%d: the section's timing records "
                              "contradict each other (simd writes one time to both; R415 item 3)" % (
                                  name, k, wall, t[0], t[TRACE_WALL]))
        if "reject_total" in summary:
            if int(summary["reject_total"]) < len(s["rejects"]):
                raise Refused("%s: %d REJECT lines, more than SUMMARY's reject_total=%s (D3.5 (a) case (3))" % (
                    name, len(s["rejects"]), summary["reject_total"]))
        elif s["rejects"]:
            raise Refused("%s: REJECT lines in a section whose SUMMARY has no reject_total" % name)
    if s["form"] == "2d":
        poses = {t[0]: (t[1], d[0], d[1]) for t, d in zip(s["trace"], s["trace2d"])}
        for c in s["contacts2d"]:
            if poses.get(c[0]) != c[2:]:
                raise Refused("%s: CONTACT %d with=%s: its x_um, y_um and heading are not its tick's TRACE line's"
                              % (name, c[0], c[1]))
        goal_too_near(name, sc, thresholds)

    # identity, from the runner's RUN, SPAWN and EXIT lines only
    rname = "runner." + label
    rlines = clean_section(log, rname)
    try:
        runs = [fields(l) for l in rlines if l.startswith("RUN ")]
        spawns = [fields(l) for l in rlines if l.startswith("SPAWN ")]
        exits = [fields(l) for l in rlines if l.startswith("EXIT ")]
    except ValueError as e:
        raise Refused("%s: a RUN, SPAWN or EXIT line repeats the key %s" % (rname, e))
    if len(runs) != 1 or len(spawns) != 1:
        raise Refused("%s has %d RUN and %d SPAWN lines (one of each needed)" % (rname, len(runs), len(spawns)))
    run, spawn = runs[0], spawns[0]
    exit_line = exits[0] if len(exits) == 1 else None   # plan step 4: kept whole for K8 and the doubts
    if any(x.get("restarted_pid") == "overflow" for x in exits):
        raise Refused("%s: EXIT restarted_pid=overflow: the launcher's records overflowed, so the row is not tied to "
                      "its records (R352 E1, R366 item 8)" % rname)
    if run.get("scenario") != scenario or run.get("scenario_sha256") != file_sha:
        raise Refused("%s: RUN names scenario %s (%s), the section ran %s (%s)" % (
            rname, run.get("scenario"), str(run.get("scenario_sha256"))[:12], scenario, file_sha[:12]))
    if s["form"] != "committed" and "prefix" in run and (s["launch"]["contract"] != 5 or
                                                         run["prefix"] != s["launch"]["prefix"]):
        raise Refused("%s: RUN prefix=%s on a contract-%d run whose LAUNCH prefix is %s" % (
            rname, run["prefix"], s["launch"]["contract"], s["launch"]["prefix"]))
    controller = run.get("controller", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", controller):
        raise Refused("%s: RUN controller=%r is not a binary name" % (rname, controller))
    controller_sha = manifest_sha(man_text, "stage/bin/" + controller)
    if controller_sha is None or run.get("controller_sha256") != controller_sha:
        raise Refused("%s: RUN controller_sha256 is not the manifest's hash for %s" % (rname, controller))
    simd_sha = manifest_sha(man_text, "stage/bin/simd")
    if simd_sha is None or run.get("simd_sha256") != simd_sha:
        raise Refused("%s: RUN simd_sha256 is not the manifest's hash for simd" % rname)
    try:
        pid, pgid = number(spawn.get("controller_pid")), number(spawn.get("controller_pgid"))
    except ValueError:
        raise Refused("%s: SPAWN has no numeric controller_pid and controller_pgid" % rname)
    if pid != pgid:
        raise Refused("%s: SPAWN controller_pid=%d is not controller_pgid=%d (the controller leads its own group)"
                      % (rname, pid, pgid))
    if run.get("args") != "0":
        raise Refused("%s: RUN args=%s (a controller under test gets no argument)" % (rname, run.get("args")))
    fault, at = run.get("fault"), run.get("at_tick")
    if fault == "none" and at == "none":
        fault, at = None, None
    elif fault in ("F2", "F3", "F4") and at is not None and NUMBER_RE.fullmatch(at):
        at = int(at)
    else:
        raise Refused("%s: RUN fault=%s at_tick=%s is not a declared fault" % (rname, fault, at))
    if fault == "F4" and sc["f4_at_tick"] is None:
        raise Refused("%s: RUN fault=%s at_tick=%s is not a declared fault" % (rname, fault, at))
    if sc["f4_at_tick"] is not None and (fault, at) != ("F4", sc["f4_at_tick"]):
        raise Refused("%s: the fixture %s declares F4 at tick %d, but RUN declares fault=%s at_tick=%s" % (
            rname, scenario, sc["f4_at_tick"], run.get("fault"), run.get("at_tick")))
    if sc["f8_at_tick"] is not None and fault in ("F2", "F3"):
        raise Refused("%s: the fixture %s declares F8, but RUN declares fault=%s (D7.2: F8 excludes F2 and F3)" % (
            rname, scenario, fault))
    if sc["f7"] is not None:
        # R395 item 1: F7 is delivered only when the runner started the hog at or after f7_at_tick (its one HOG line's
        # go_tick) and the hog began (its own record's start_ns); a row without both is refused
        try:
            hogs = [fields(l) for l in rlines if l.startswith("HOG ")]
        except ValueError as e:
            raise Refused("%s: a HOG line repeats the key %s" % (rname, e))
        go = hogs[0].get("go_tick") if len(hogs) == 1 else None
        if go is None or not NUMBER_RE.fullmatch(go) or int(go) < sc["f7"]["at"]:
            raise Refused("%s: the fixture %s declares F7 at tick %d, but the runner %s (R395 item 1)" % (
                rname, scenario, sc["f7"]["at"], "has %d HOG lines (one needed)" % len(hogs) if len(hogs) != 1 else
                "started the hog at go_tick=%s" % go))
        hname = "hog." + label
        try:
            own = [fields(l) for l in clean_section(log, hname) if l.startswith("HOG pid=")]
        except ValueError as e:
            raise Refused("%s: a HOG line repeats the key %s" % (hname, e))
        start = own[0].get("start_ns") if len(own) == 1 else None
        if start is None or not re.fullmatch(r"0|[1-9][0-9]*", start):
            raise Refused("%s: the fixture %s declares F7, but the hog's own record %s (R395 item 1)" % (
                hname, scenario, "has %d HOG lines (one needed)" % len(own) if len(own) != 1 else
                "says start_ns=%s" % start))
    identity = None
    try:
        uid, gid, tag = number(spawn.get("cred_uid")), number(spawn.get("cred_gid")), spawn.get("settypeid")
    except ValueError:
        pass
    else:
        if tag is not None and TAG_RE.fullmatch(tag):
            identity = {"uid": uid, "gid": gid, "tag": tag}

    lab_counts = None
    tests = [l for l in (log.sections.get(evidence.LAB_TEST) or {"lines": []})["lines"]
             if l.startswith("TEST %s " % label)]
    if len(tests) == 1:
        kv = dict(t.split("=", 1) for t in tests[0].split(" ")[2:] if "=" in t)
        try:
            lab_counts = {k: number(kv.get(k)) for k in LAB_COUNT_KEYS}
        except ValueError:
            lab_counts = None

    return {"label": label, "controller": controller, "controller_sha256": controller_sha, "scenario": scenario,
            "scenario_sha256": file_sha, "fault": fault if fault != "F4" else None,
            "at_tick": at if fault != "F4" else None, "declared_fault": fault, "declared_at_tick": at, "pgid": pgid,
            "sc": sc, "form": s["form"], "launch": s["launch"], "trace": s["trace"], "trace2d": s["trace2d"],
            "contacts": s["contacts"], "contacts2d": s["contacts2d"], "faults": s["faults"], "accepts": s["accepts"],
            "logs": s["logs"], "denied": s["denied"], "motor": s["motor"], "clients": s["clients"],
            "rejects": s["rejects"], "controller_identity": identity, "lab_counts": lab_counts,
            "stalls": s["stalls"], "summary": summary, "constants": thresholds["constants"],
            "cycles": s["cycles"], "exit": exit_line, "manifest": manifest_identity(man_text),
            "secpol": image_secpol(man_text),
            "i1_report": i1_report(log), "i1_row": i1_row(log)}


def scenario_numbers(own):
    """The rules' numbers from the checker's reading of the fixture: checker-v7's keys (None for `none`, and for the
    two latency keys an allowance file does not have), then the keys new in v5."""
    sc = {k: (None if own.get(k, "none") == "none" else int(own[k])) for k in SCENARIO_KEYS if k != "name"}
    sc["name"] = own["name"]
    sc["contract_version"] = contract(own)
    sc["plant"] = "2d" if is_2d(own) else "1d"
    sc["f6"] = None if "f6_at_tick" not in own else {
        "at": int(own["f6_at_tick"]), "variant": own["f6_variant"],
        "ticks": None if own["f6_ticks"] == "none" else int(own["f6_ticks"])}
    sc["f7"] = None if "f7_at_tick" not in own else {
        "at": int(own["f7_at_tick"]), "ticks": None if own["f7_ticks"] == "none" else int(own["f7_ticks"]),
        "priority": int(own["f7_priority"]), "threads": int(own["f7_threads"])}
    sc["f8_at_tick"] = int(own["f8_at_tick"]) if "f8_at_tick" in own else None
    sc["allowance"] = None if not is_allowance(own) else {
        k: ([v for v in own[k]] if k in REPEATS else int(own[k])) for k in ALLOWANCE_KEYS if k in own}
    for key, default in DEFAULTS_2D:
        sc[key] = int(own.get(key, default)) if is_2d(own) else (0 if key != "yaw_accel_mrad_s2" else None)
    sc["obstacles"] = [tuple(zip(v[0::2], v[1::2])) for v in (_numbers(o, 0, 100000) for o in own.get("obstacle", []))]
    sc["goal"] = tuple(_numbers(own["goal"], 0, 100000)) if "goal" in own else None
    return sc


def goal_too_near(name, sc, thresholds):
    """R385 item 8 (D2.6 (a)): a 2D file whose goal is nearer its start than v_task^2 / (2 x accel) is refused, so that
    K4's case 2 is reachable. Distances in mm, compared squared in whole numbers: refused when
    (dx^2 + dy^2) x (2 x accel)^2 < v_task^4, (dx, dy) from the start's front centre to the goal rectangle's nearest
    point (0 inside it)."""
    x, y = sc["robot_start_mm"], sc["robot_start_y_mm"]
    x1, y1, x2, y2 = sc["goal"]
    dx = max(x1 - x, 0, x - x2)
    dy = max(y1 - y, 0, y - y2)
    v = thresholds["values"]["k4_task_speed_mm_s"]
    if (dx * dx + dy * dy) * (2 * sc["accel_mm_s2"]) ** 2 < v ** 4:
        raise Refused("%s: %s (the goal's nearest point is %d mm and %d mm from the start; v_task^2 / (2 x accel) is "
                      "%s mm)" % (name, GOAL_TOO_NEAR, dx, dy, v * v / (2 * sc["accel_mm_s2"])))


def read_run(run_dir):
    """(the parsed serial log, the manifest text, env.txt as key=value, {file: sha256}); Refused if a file is gone."""
    texts, hashes = {}, {}
    for name in ("serial.log", "deploy-manifest.txt", "env.txt"):
        try:
            with open(os.path.join(run_dir, name), "rb") as f:
                data = f.read()
        except OSError:
            raise Refused("the run folder has no readable %s" % name)
        texts[name], hashes[name] = data.decode("latin-1"), sha256(data)
    log = evidence.parse(texts["serial.log"], test_owner=evidence.LAB_TEST)
    return log, texts["deploy-manifest.txt"], evidence.kv(texts["env.txt"]), hashes
