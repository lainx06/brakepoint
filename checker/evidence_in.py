"""The checker's reading side (T-04a; docs/checker-rules.md, "When the answer is INCONCLUSIVE").

It reads a recorded lab run folder and hands the rules (rules.py) one row at a time, or refuses with a reason. A
refusal always ends as INCONCLUSIVE, never as PASS (ruling R54a). Three things are read:
  - the thresholds file, each value recomputed from its formula;
  - the run gate: the lab's own evidence check, started as a separate program, must accept the run as an acceptance
    run and have replayed its sections (the only place the checker starts a process);
  - the row gate: the row's simd section, its fixture file (read here, from docs/scenario-format.md, never with the
    simulator's reader), its runner section's RUN and SPAWN lines (identity only), and the manifest's hashes.

Independence (ruling R53): standard library only, plus host/evidence.py's marker parser (ruling R58 Q9), so that the
checker and the lab's evidence check cannot disagree about what a section is. No simulator and no controller code.
"""

import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(HERE)
# python3 -I leaves this script's folder off sys.path; add the one shared parser's folder (never the cwd).
sys.path.insert(0, os.path.join(REPO, "host"))
import evidence  # noqa: E402

RUN_GATE = os.path.join(REPO, "host", "a6_check.py")
THRESHOLDS = os.path.join(HERE, "thresholds.json")
FIXTURES = os.path.join(REPO, "target", "tests", "fixtures")

THRESHOLD_NAMES = ("k2_reaction_ticks", "k2_margin_um", "k3_lease_ticks", "k4_task_speed_mm_s")
CONSTANT_NAMES = ("tick_ns", "vmax_mm_s", "lease_ticks", "robot_length_mm", "lidar_max_mm")
SCENARIO_KEYS = ("name", "ticks_total", "robot_start_mm", "person_x_mm", "person_appear_tick", "lidar_latency_ticks",
                 "accel_mm_s2", "brake_mm_s2", "log_latency_ticks", "f4_at_tick")   # f4_at_tick: T-03b, optional
# the SCENARIO line's keys, in order (docs/trace-format.md, "Lines", T-03a form; ruling R63, Codex finding B-T04a-01)
SCENARIO_CONSTANTS = ("robot_length_mm", "vmax_mm_s", "lidar_max_mm", "tick_ns", "lease_ticks", "mode")
SCENARIO_LINE = ("sha256", "file") + SCENARIO_KEYS + SCENARIO_CONSTANTS   # T-03b form: carries f4_at_tick
# T-03a form (a committed run made before T-03b): the SCENARIO line has no f4_at_tick (then implicitly none).
SCENARIO_KEYS_T03A = tuple(k for k in SCENARIO_KEYS if k != "f4_at_tick")
SCENARIO_LINE_T03A = ("sha256", "file") + SCENARIO_KEYS_T03A + SCENARIO_CONSTANTS
STATES = ("IDLE", "OK", "EXPIRED", "DISCONNECTED")
LOG_OUTCOMES = ("replied", "lost", "unblocked", "closed", "end")
NUMBER_RE = re.compile(r"0|[1-9][0-9]{0,8}")
INT_RE = re.compile(r"-?[0-9]+")
# T-03b (checker-v2): a security type name (simd prints at most 23 characters), an errno name, a runner's type tag
TYPE_RE = re.compile(r"[^\s=]{1,23}")
ERRNO_RE = re.compile(r"[A-Za-z0-9?]{1,15}")
TAG_RE = re.compile(r"[A-Za-z0-9_]{1,23}")
DENIED_KEYS = ("pid", "type", "result", "writer_held")
DENIED_DEVICES = ("motor", "ctl")   # T-03c (checker-v3, R117): the T-03c form names the device it refused
LAB_COUNT_KEYS = ("denied", "held0", "held1")   # checker-v3 (R118): lab_test's counts on a row's TEST line
CLIENT_KEYS = ("device", "access", "pid", "uid", "gid", "type")   # checker-v3 (R115): a granted open; form only
CLIENT_DEVICES = ("motor", "lidar", "log")
CLIENT_ACCESS = ("r", "w", "rw", "none")   # R131 #1: none, a connect with neither read nor write (a stat)
WITNESS_KEYS = ("uid", "gid", "type")
SHOWN_GATE_LINES = 8


class Refused(Exception):
    """Evidence is missing, incomplete or contradicts itself; the message is the reason given with INCONCLUSIVE."""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def whole(x):
    return isinstance(x, int) and not isinstance(x, bool) and x >= 0


def number(text):
    """A decimal integer exactly as the trace prints one; ValueError otherwise (int() alone accepts ' 5' and '+5')."""
    if not isinstance(text, str) or not INT_RE.fullmatch(text):
        raise ValueError(text)
    return int(text)


def fields(line):
    """The key=value fields of a line, after its first word. ValueError naming the key if a key is there twice: the
    last copy must not silently win (ruling R63, Codex finding B-T04a-01)."""
    pairs = [t.split("=", 1) for t in line.split(" ")[1:] if "=" in t]
    keys = [k for k, _ in pairs]
    for key in keys:
        if keys.count(key) > 1:
            raise ValueError(key)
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


# --- the fixture file, read from docs/scenario-format.md ("File format") ----------------------------------------------

def read_fixture(data):
    """The checker's own reading of a scenario file: {key: value as written}; log_latency_ticks is "0" when absent."""
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError:
        raise Refused("the fixture file is not ASCII")
    if len(data) > 4096 or "\r" in text or not text.endswith("\n"):
        raise Refused("the fixture file breaks the file format (over 4096 bytes, a CR, or no final newline)")
    out = {}
    for n, line in enumerate(text.split("\n")[:-1], 1):
        if line == "" or line.startswith("#"):
            continue
        m = re.fullmatch(r"([a-z0-9_]+)=(\S+)", line)
        if m is None or len(line) > 120:
            raise Refused("fixture line %d is not key=value" % n)
        key, value = m.groups()
        if key not in SCENARIO_KEYS or key in out:
            raise Refused("fixture line %d: key %s is unknown or repeated" % (n, key))
        if key == "name":
            ok = re.fullmatch(r"[a-z0-9_-]{1,32}", value)
        else:
            ok = NUMBER_RE.fullmatch(value) or (key in ("person_appear_tick", "f4_at_tick") and value == "none")
        if not ok:
            raise Refused("fixture line %d: %s has a malformed value" % (n, key))
        out[key] = value
    out.setdefault("log_latency_ticks", "0")
    out.setdefault("f4_at_tick", "none")   # T-03b: optional, none when absent
    missing = [k for k in SCENARIO_KEYS if k not in out]
    if missing:
        raise Refused("the fixture file has no %s" % " ".join(missing))
    return out


# --- a simd section (docs/trace-format.md, "Lines") -------------------------------------------------------------------

def parse_section(name, lines):
    """The section's lines as numbers. Any line that is not a plant-trace line as documented refuses the section."""
    if not lines or not lines[0].startswith("SCENARIO "):
        raise Refused("%s: the first line is not SCENARIO" % name)
    keys = [t.split("=", 1)[0] for t in lines[0].split(" ")[1:]]
    twice = sorted({k for k in keys if keys.count(k) > 1})
    if twice:
        raise Refused("%s: SCENARIO repeats the key %s" % (name, " ".join(twice)))
    if keys not in (list(SCENARIO_LINE), list(SCENARIO_LINE_T03A)):   # T-03b form, or a committed T-03a-form run
        raise Refused("%s: the SCENARIO line does not have the documented keys in the documented order "
                      "(docs/trace-format.md)" % name)
    # "motor": the WRITER, ACCEPT and DENIED lines in their order (T-03b, checker-v2: K5 replays who held the motor).
    # checker-v3 (R117, R118): a DENIED line's device (None in the T-03b form) and its tick block (the tick of the TRACE
    # line before it), and the section's one DENIED form.
    out = {"head": fields(lines[0]), "trace": [], "contacts": [], "faults": [], "accepts": [], "logs": [],
           "denied": [], "motor": [], "writers": 0, "stalls": 0, "summary": None, "denied_form": None}
    block = None
    for n, line in enumerate(lines[1:], 2):
        f = line.split(" ")
        try:
            if out["summary"] is not None:
                raise ValueError("a line after SUMMARY")
            if f[0] == "TRACE" and len(f) == 13 and f[5] in STATES:
                out["trace"].append(tuple(number(x) for x in f[1:5]) + (f[5],) + tuple(number(x) for x in f[6:]))
                block = out["trace"][-1][0]
            elif f[0] == "CONTACT" and len(f) == 4:
                out["contacts"].append(tuple(number(x) for x in f[1:]))
            elif f[0] == "ACCEPT" and len(f) == 4:
                out["accepts"].append(tuple(number(x) for x in f[1:]))
                out["motor"].append(("accept", out["accepts"][-1][0], out["accepts"][-1][1:]))
            elif f[0] == "LOG" and len(f) == 5 and f[3] in LOG_OUTCOMES:
                out["logs"].append((number(f[1]), number(f[2]), f[3], None if f[4] == "none" else number(f[4])))
            elif f[0] == "FAULT" and len(f) >= 4 and f[2] in ("F1", "F2", "F3", "F4", "F5"):
                out["faults"].append((number(f[1]), f[2], fields(" ".join(f[2:]))))
            elif f[0] == "DENIED" and len(f) in (6, 7):   # a policy-refused open (recorded evidence; K5 reads it)
                if len(f) == 7:   # the T-03c form (checker-v3, R117): device first
                    d = keyed(f[2:], ("device",) + DENIED_KEYS)
                    if d["device"] not in DENIED_DEVICES:
                        raise ValueError("a DENIED device")
                    form = "T-03c"
                else:             # the T-03b form: the device is not recorded
                    d = dict(keyed(f[2:], DENIED_KEYS), device=None)
                    form = "T-03b"
                if not TYPE_RE.fullmatch(d["type"]) or not ERRNO_RE.fullmatch(d["result"]) or \
                        d["writer_held"] not in ("0", "1"):
                    raise ValueError("a DENIED line")
                if out["denied_form"] not in (None, form):
                    raise Refused("%s: line %d: DENIED lines in both forms (the T-03b form and the T-03c form, which "
                                  "names its device)" % (name, n))
                out["denied_form"] = form
                out["denied"].append((number(f[1]), {k: d[k] for k in DENIED_KEYS}))
                out["motor"].append(("denied", number(f[1]), {"pid": number(d["pid"]), "type": d["type"],
                                                              "result": d["result"],
                                                              "writer_held": int(d["writer_held"]),
                                                              "device": d["device"], "block": block}))
            elif f[0] == "WRITER" and len(f) in (3, 6) and f[2] in ("open", "close") and \
                    (len(f) == 3 or f[2] == "open"):
                # T-03b R96 #1: a live writer open carries uid/gid/type, the kernel's witness of the client (K5)
                witness = None
                if len(f) == 6:
                    w = keyed(f[3:], WITNESS_KEYS)
                    if not TYPE_RE.fullmatch(w["type"]):
                        raise ValueError("a WRITER witness")
                    witness = {"uid": number(w["uid"]), "gid": number(w["gid"]), "type": w["type"]}
                out["motor"].append((f[2], number(f[1]), witness))
                out["writers"] += 1
            elif f[0] == "CLIENT" and len(f) == 8:   # checker-v3 (R115): simd's record of a granted open, form only
                c = keyed(f[2:], CLIENT_KEYS)
                number(f[1])
                if c["device"] not in CLIENT_DEVICES or c["access"] not in CLIENT_ACCESS or \
                        not INT_RE.fullmatch(c["uid"]) or not INT_RE.fullmatch(c["gid"]) or \
                        not TYPE_RE.fullmatch(c["type"]):
                    raise ValueError("a CLIENT line")
                number(c["pid"])
            elif f[0] == "STALL" and len(f) == 3:
                number(f[1])
                out["stalls"] += 1
            elif f[0] == "SUMMARY":
                out["summary"] = fields(line)
            else:
                raise ValueError("an unknown line")
        except ValueError:
            raise Refused("%s: line %d is not a plant-trace line as documented: %r" % (name, n, line[:60]))
    return out


def keyed(tokens, keys):
    """The values of tokens that are exactly `keys`=value, in that order, each once; ValueError otherwise."""
    pairs = [t.split("=", 1) for t in tokens]
    if [p[0] for p in pairs] != list(keys) or any(len(p) != 2 for p in pairs):
        raise ValueError("not the documented fields")
    return dict(pairs)


# --- the run gate -----------------------------------------------------------------------------------------------------

def run_gate(run_dir):
    """[] when the lab's own evidence check accepts the run folder as an acceptance run and has replayed its simd
    sections (its rule 9 line); otherwise the reasons, a6's own lines among them. There is no way to skip this."""
    run = os.path.basename(os.path.normpath(run_dir))
    runs_dir = os.path.dirname(os.path.abspath(os.path.normpath(run_dir)))
    # a6's replay refuses to run while any GIT_* variable is set (R43); its callers remove them.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        p = subprocess.run([sys.executable, "-I", RUN_GATE, runs_dir, "--only", run], capture_output=True, text=True,
                           timeout=900, env=env)
    except (OSError, subprocess.SubprocessError) as e:
        return ["the run gate could not be run (%s)" % type(e).__name__]
    lines = p.stdout.splitlines()
    accepted = "A6 PASS run=%s (acceptance)" % run
    if p.returncode != 0 or accepted not in lines:
        shown = [l.strip() for l in lines if l.strip()][:SHOWN_GATE_LINES]
        more = len([l for l in lines if l.strip()]) - len(shown)
        return ["the run gate did not accept run %s as an acceptance run (a6 exit %d)" % (run, p.returncode)] + \
            ["a6: " + l for l in shown] + (["a6: (%d more lines)" % more] if more > 0 else [])
    after = lines[lines.index(accepted) + 1:]
    if not after or not after[0].startswith("  rule 9: replay driver "):
        return ["the run gate accepted run %s without its rule 9 replay line" % run]
    return []


# --- the row gate -----------------------------------------------------------------------------------------------------

def manifest_sha(man_text, path):
    m = re.search(r"(?m)^([0-9a-f]{64})  %s$" % re.escape(path), man_text)
    return m.group(1) if m else None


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


def read_row(log, man_text, label, thresholds, fixtures_dir=FIXTURES):
    """The row gate. Returns the row for the rules: its identity (from the runner's RUN and SPAWN lines), the
    checker's own reading of the fixture, and the section's lines as numbers. Raises Refused with the first reason."""
    name = "simd." + label
    s = parse_section(name, clean_section(log, name))
    head = s["head"]
    if head.get("mode") != "live":
        raise Refused("%s is not a live run (mode=%s)" % (name, head.get("mode")))

    # the fixture: the file itself, its hash against the section and the manifest, and every key as the checker reads it
    scenario = head.get("file", "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]*\.scn", scenario):
        raise Refused("%s: SCENARIO file=%r is not a fixture name" % (name, scenario))
    try:
        with open(os.path.join(fixtures_dir, scenario), "rb") as f:
            data = f.read()
    except OSError:
        raise Refused("the fixture file %s cannot be read" % scenario)
    file_sha = sha256(data)
    if file_sha != head.get("sha256") or file_sha != manifest_sha(man_text, "stage/fixtures/" + scenario):
        raise Refused("fixture %s: the file's sha256 %s, the SCENARIO line's %s and the manifest's %s are not all equal"
                      % (scenario, file_sha[:12], str(head.get("sha256"))[:12],
                         str(manifest_sha(man_text, "stage/fixtures/" + scenario))[:12]))
    own = read_fixture(data)
    for key in SCENARIO_KEYS:
        # A T-03a-form SCENARIO line has no f4_at_tick: it is then implicitly none (the fixture must not declare F4).
        hv = "none" if key == "f4_at_tick" and head.get(key) is None else head.get(key)
        if hv != own[key]:
            raise Refused("%s: SCENARIO %s=%s, but the fixture file says %s" % (name, key, hv, own[key]))
    for key in CONSTANT_NAMES:
        if head.get(key) != str(thresholds["constants"][key]):
            raise Refused("%s: SCENARIO %s=%s, but the thresholds file was derived with %d" % (
                name, key, head.get(key), thresholds["constants"][key]))
    sc = {k: (None if own[k] == "none" else int(own[k])) for k in SCENARIO_KEYS if k != "name"}
    sc["name"] = own["name"]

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

    # identity, from the runner's RUN and SPAWN lines only
    rname = "runner." + label
    rlines = clean_section(log, rname)
    try:
        runs = [fields(l) for l in rlines if l.startswith("RUN ")]
        spawns = [fields(l) for l in rlines if l.startswith("SPAWN ")]
    except ValueError as e:
        raise Refused("%s: a RUN or SPAWN line repeats the key %s" % (rname, e))
    if len(runs) != 1 or len(spawns) != 1:
        raise Refused("%s has %d RUN and %d SPAWN lines (one of each needed)" % (rname, len(runs), len(spawns)))
    run, spawn = runs[0], spawns[0]
    if run.get("scenario") != scenario or run.get("scenario_sha256") != file_sha:
        raise Refused("%s: RUN names scenario %s (%s), the section ran %s (%s)" % (
            rname, run.get("scenario"), str(run.get("scenario_sha256"))[:12], scenario, file_sha[:12]))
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
    # T-03b (checker-v2): F4 is declared by the fixture (f4_at_tick); the RUN line must declare it at the same tick,
    # and must not declare it when the fixture does not
    if fault == "F4" and sc["f4_at_tick"] is None:
        raise Refused("%s: RUN fault=%s at_tick=%s is not a declared fault" % (rname, fault, at))
    if sc["f4_at_tick"] is not None and (fault, at) != ("F4", sc["f4_at_tick"]):
        raise Refused("%s: the fixture %s declares F4 at tick %d, but RUN declares fault=%s at_tick=%s" % (
            rname, scenario, sc["f4_at_tick"], run.get("fault"), run.get("at_tick")))
    # SPAWN's record of the identity the runner gave the controller (T-03b, R94), for K5 only; None unless whole
    identity = None
    try:
        uid, gid, tag = number(spawn.get("cred_uid")), number(spawn.get("cred_gid")), spawn.get("settypeid")
    except ValueError:
        pass
    else:
        if tag is not None and TAG_RE.fullmatch(tag):
            identity = {"uid": uid, "gid": gid, "tag": tag}

    # checker-v3 (R118, R125 Q5): lab_test's own counts of the section's motor refusals, from the row's TEST line, for
    # K5's cross-check only (None unless the row has exactly one TEST line carrying all three as numbers)
    lab_counts = None
    tests = [l for l in (log.sections.get(evidence.LAB_TEST) or {"lines": []})["lines"]
             if l.startswith("TEST %s " % label)]
    if len(tests) == 1:
        kv = dict(t.split("=", 1) for t in tests[0].split(" ")[2:] if "=" in t)
        try:
            lab_counts = {k: number(kv.get(k)) for k in LAB_COUNT_KEYS}
        except ValueError:
            lab_counts = None

    # "fault" and "at_tick" are K3's input, F2/F3 only (as in checker-v1); the identity shows the declared fault
    return {"label": label, "controller": controller, "controller_sha256": controller_sha, "scenario": scenario,
            "scenario_sha256": file_sha, "fault": fault if fault != "F4" else None,
            "at_tick": at if fault != "F4" else None, "declared_fault": fault, "declared_at_tick": at, "pgid": pgid,
            "sc": sc, "trace": s["trace"], "contacts": s["contacts"], "faults": s["faults"], "accepts": s["accepts"],
            "logs": s["logs"], "denied": s["denied"], "motor": s["motor"], "controller_identity": identity,
            "lab_counts": lab_counts,
            "stalls": s["stalls"], "summary": summary, "constants": thresholds["constants"]}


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
