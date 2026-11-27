#!/usr/bin/env python3
# throwaway, not product code: S-02 E6 (R186), a scratch parser of the contract-5 scenario grammar as the spec states it.
"""S-02 E6: a scratch reader of the scenario grammar of docs/spec-v1.md section 7 (D7.1-D7.5, D7.7, ruled R253) on top
of today's grammar (docs/scenario-format.md:13-37), written from those texts only, not from simd's C parser.

It is not the product's parser and decides nothing about the lab. It exists so that E6 can show whether a hunt-style
and a minimize-style file can be written and read within the spec's grammar and limits (docs/evidence/S-02/plan.md,
section 3, E6).

Usage:  python3 -I -B docs/evidence/S-02/scratch/e6_scn.py FILE [--arm F2:250] [--arm F3:250]
Prints `ok ...` and exits 0, or `refused reason=<word> line=<n|none> detail=<text>` and exits 2.

What the spec fixes and this reader applies:
- today's file rules (docs/scenario-format.md:13-24): ASCII, every line ends with \\n, no \\r, at most 120 characters
  per line, a line is empty, a comment (`#` first) or key=value with no spaces; numbers `0` or `[1-9][0-9]{0,8}`;
  every v4 key exactly once except `log_latency_ticks` and `f4_at_tick` (optional); today's ranges (26-37);
- `contract_version` optional, absent = 4, `5` for v5; every v5-only key needs `contract_version=5`
  (docs/spec-v1.md:1312-1313, D6.1);
- `seed` 0 .. 999999999 (D7.3, docs/spec-v1.md:1617);
- `log_delay_min`, `log_delay_max` 0 .. 100, repeatable `log_delay=<n>:<ticks>`; `lidar_age_min`, `lidar_age_max`
  0 .. 50, repeatable `lidar_age=<tick>:<age>`; at most 256 override lines per kind; a contract-5 file up to 16384
  bytes, a v4 file 4096 (D7.4, docs/spec-v1.md:1638-1642); n from 1 and ticks 0 .. 100 (D6.2,
  docs/spec-v1.md:1337-1339, 1352); age 0 .. 50 (D6.3, docs/spec-v1.md:1364);
- `f6_at_tick`, `f6_variant=a|b`, `f6_ticks` (a length or `none`); `f7_at_tick`, `f7_ticks`, `f7_priority`,
  `f7_threads` (D7.5, docs/spec-v1.md:1660-1661);
- only `obstacle`, `log_delay` and `lidar_age` repeat; every other key at most once (D7.7, docs/spec-v1.md:1699-1700);
- a row's faults each at most once, F2 and F3 exclusive (D7.2, docs/spec-v1.md:1598-1599). F2 and F3 are armed by the
  runner from its row definition, not by the scenario (D7.5, docs/spec-v1.md:1662-1663), so `check_row` takes the
  armed faults beside the parsed file.

Where the spec leaves a rule open, this reader makes the choice listed in OPEN_RULES (id, the spec line that leaves
it open, the choice, and which E6 input needs it). The 2D keys of D7.1 are recognised as v5-only keys and then refused
as not modelled: E6's files are 1D, and the 2D value grammar lives in section 1, which E6 does not test (a scope
limit of this reader, not a rule of the spec).
"""

import re
import sys

V4_MAX_BYTES = 4096
V5_MAX_BYTES = 16384
MAX_LINE = 120
MAX_OVERRIDES = 256
NUMBER = re.compile(r"^(0|[1-9][0-9]{0,8})$")
NAME = re.compile(r"^[a-z0-9_-]{1,32}$")
KV = re.compile(r"^([a-z0-9_]+)=(\S*)$")
OVERRIDE = re.compile(r"^(0|[1-9][0-9]{0,8}):(0|[1-9][0-9]{0,8})$")

V4_REQUIRED = ("name", "ticks_total", "robot_start_mm", "person_x_mm", "person_appear_tick", "lidar_latency_ticks",
               "accel_mm_s2", "brake_mm_s2")
V4_OPTIONAL = ("log_latency_ticks", "f4_at_tick")
V5_SCALAR = ("seed", "log_delay_min", "log_delay_max", "lidar_age_min", "lidar_age_max", "f6_at_tick", "f6_variant",
             "f6_ticks", "f7_at_tick", "f7_ticks", "f7_priority", "f7_threads")
V5_REPEAT = ("log_delay", "lidar_age")
D2_KEYS = ("robot_start_y_mm", "robot_heading_mdeg", "person_y_mm", "person_radius_mm", "yaw_accel_mrad_s2",
           "obstacle", "goal")
REPEATABLE = frozenset(V5_REPEAT + ("obstacle",))
V5_ONLY = frozenset(V5_SCALAR + V5_REPEAT + D2_KEYS)
KNOWN = frozenset(V4_REQUIRED + V4_OPTIONAL + ("contract_version",) + V5_SCALAR + V5_REPEAT + D2_KEYS)
F6_KEYS = ("f6_at_tick", "f6_variant", "f6_ticks")
F7_KEYS = ("f7_at_tick", "f7_ticks", "f7_priority", "f7_threads")
ARMABLE = ("F2", "F3")

# (id, spec place that leaves it open, the choice this reader makes, the E6 inputs that need the choice or "none")
OPEN_RULES = (
    ("OR1-arm-place", "docs/spec-v1.md:1662",
     "F2/F3 have no scenario key; the runner's row definition (a campaign file) has no grammar in the spec; "
     "check_row takes the armed faults as a list beside the file (CLI --arm F2:<tick>)", "neg_f2f3"),
    ("OR2-f5-in-v5", "docs/spec-v1.md:1337",
     "the spec does not say how F5 is declared in a v5 file or how log_latency_ticks combines with the log_delay "
     "keys; a v5 file with log_latency_ticks and any log_delay key is refused (log_latency_with_log_delay); F5 is "
     "present when log_latency_ticks>=1, log_delay_max>=1 or an override has ticks>=1", "hunt,min"),
    ("OR3-lidar-latency-in-v5", "docs/spec-v1.md:1364",
     "D6.3 sets each tick's age from overrides or the generator, while today's required key lidar_latency_ticks "
     "sets one L; the spec does not say what lidar_latency_ticks means in a v5 file with lidar_age keys; it stays "
     "required (today's grammar) and is read but its role is left unset (lidar_latency_role=open)", "hunt,min"),
    ("OR4-f6-ranges", "docs/spec-v1.md:1660",
     "no ranges for f6_at_tick and f6_ticks; f6_at_tick 1..ticks_total-1 (as f4_at_tick), f6_ticks 1..ticks_total "
     "or none", "hunt,min"),
    ("OR5-f7-ranges", "docs/spec-v1.md:1661",
     "no ranges for f7_at_tick, f7_ticks, f7_priority, f7_threads; f7_at_tick 1..ticks_total-1, f7_ticks "
     "1..ticks_total, f7_priority 1..255, f7_threads 1..64", "hunt,min"),
    ("OR6-fault-key-sets", "docs/spec-v1.md:1660",
     "the spec does not say whether F6's and F7's keys are required together; each set is all or none "
     "(incomplete_fault_keys)", "none"),
    ("OR7-new-keys-optional", "docs/spec-v1.md:1617",
     "D7.3-D7.5 do not say whether their keys are optional or what an absent one means (D7.1 says so for the 2D keys "
     "only); every new key is optional and an absent one has no value", "none"),
    ("OR8-v5-only-set", "docs/spec-v1.md:1312",
     "'Every v5-only key (section 7)' does not list which section-7 keys are v5-only; every key section 7 adds is "
     "v5-only (seed, log_delay*, lidar_age*, f6_*, f7_*, the 2D keys)", "none"),
    ("OR9-bounds", "docs/spec-v1.md:1638",
     "no rule for min > max or for one bound without the other; min > max is refused (bounds_reversed), a lone "
     "bound is refused (unpaired_bound)", "none"),
    ("OR10-override-ids", "docs/spec-v1.md:1699",
     "no rule for two override lines with the same n (or tick), nor whether their file order must follow n; a "
     "repeated n or tick is refused (duplicate_override), any order is accepted", "none"),
    ("OR11-override-index-range", "docs/spec-v1.md:1639",
     "no upper bound for n in log_delay=<n>:<ticks>, no range for the tick in lidar_age=<tick>:<age>; n is 1.. the "
     "number syntax's maximum, the tick 0..ticks_total", "none"),
    ("OR12-v5-line-rules", "docs/spec-v1.md:1641",
     "D7.4 raises the byte limit only; today's 120-character line limit and line rules are kept for v5", "none"),
    ("OR13-version-values", "docs/spec-v1.md:1312",
     "contract_version absent means 4 and 5 means v5; an explicit 4 is accepted as v4, other values are refused",
     "none"),
    ("OR14-generator", "docs/spec-v1.md:1618",
     "the SplitMix64 constants, the stream numbers and the seed mixing are not written out; this reader draws no "
     "value (a parse and an override-line count do not depend on drawn values)", "none"),
)


class Refused(Exception):
    def __init__(self, reason, line=None, detail=""):
        Exception.__init__(self, reason)
        self.reason, self.line, self.detail = reason, line, detail

    def __str__(self):
        return "refused reason=%s line=%s detail=%s" % (self.reason, self.line if self.line else "none",
                                                         self.detail.replace(" ", "_") or "-")


def _num(key, value, line, lo, hi):
    if not NUMBER.match(value):
        raise Refused("bad_number", line, "%s=%s" % (key, value))
    n = int(value)
    if n < lo or n > hi:
        raise Refused("out_of_range", line, "%s=%s not in %d..%d" % (key, value, lo, hi))
    return n


def parse(data):
    """Parse a scenario file's bytes. Returns a dict; raises Refused with a reason word."""
    if not isinstance(data, bytes):
        raise TypeError("parse() takes bytes")
    if len(data) > V5_MAX_BYTES:
        raise Refused("file_too_long", None, "%d bytes > %d" % (len(data), V5_MAX_BYTES))
    if b"\r" in data:
        raise Refused("cr", None, "a \\r in the file")
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError:
        raise Refused("not_ascii", None, "a byte above 127")
    if text and not text.endswith("\n"):
        raise Refused("no_final_newline", None, "the last line has no \\n")
    scalars, positions, overrides = {}, {}, {"log_delay": [], "lidar_age": [], "obstacle": []}
    for no, line in enumerate(text.split("\n")[:-1] if text else [], start=1):
        if len(line) > MAX_LINE:
            raise Refused("line_too_long", no, "%d characters" % len(line))
        if line == "" or line.startswith("#"):
            continue
        m = KV.match(line)
        if not m or re.search(r"\s", line):
            raise Refused("malformed_line", no, line[:40])
        key, value = m.group(1), m.group(2)
        if key not in KNOWN:
            raise Refused("unknown_key", no, key)
        if key in REPEATABLE:
            overrides[key].append((no, value))
            if len(overrides[key]) > MAX_OVERRIDES:
                raise Refused("too_many_overrides", no, "%s line %d > %d" % (key, len(overrides[key]),
                                                                          MAX_OVERRIDES))
            continue
        if key in scalars:
            raise Refused("duplicate_key", no, key)
        scalars[key], positions[key] = value, no
    # the version (D6.1), then the byte limit of that version (D7.4)
    version = 4
    if "contract_version" in scalars:
        v = scalars["contract_version"]
        if v not in ("4", "5"):
            raise Refused("bad_contract_version", positions["contract_version"], v)
        version = int(v)
    if version == 4:
        used = sorted([positions[k], k] for k in scalars if k in V5_ONLY) + \
            sorted([o[0][0], k] for k, o in overrides.items() if o)
        if used:
            used.sort()
            raise Refused("v5_key_without_contract_version", used[0][0], used[0][1])
        if len(data) > V4_MAX_BYTES:
            raise Refused("file_too_long", None, "%d bytes > %d (v4)" % (len(data), V4_MAX_BYTES))
    d2 = sorted([positions[k], k] for k in scalars if k in D2_KEYS) + \
        ([[overrides["obstacle"][0][0], "obstacle"]] if overrides["obstacle"] else [])
    if d2:
        d2.sort()
        raise Refused("2d_key_not_modelled", d2[0][0], d2[0][1])
    for k in V4_REQUIRED:
        if k not in scalars:
            raise Refused("missing_key", None, k)
    out = {"version": version, "keys": {}, "log_delay": [], "lidar_age": []}
    keys = out["keys"]
    p = positions
    if not NAME.match(scalars["name"]):
        raise Refused("bad_name", p["name"], scalars["name"])
    keys["name"] = scalars["name"]
    ticks = keys["ticks_total"] = _num("ticks_total", scalars["ticks_total"], p["ticks_total"], 1, 60000)
    keys["robot_start_mm"] = _num("robot_start_mm", scalars["robot_start_mm"], p["robot_start_mm"], 0, 100000)
    keys["person_x_mm"] = _num("person_x_mm", scalars["person_x_mm"], p["person_x_mm"], 0, 100000)
    pa = scalars["person_appear_tick"]
    keys["person_appear_tick"] = None if pa == "none" else _num("person_appear_tick", pa, p["person_appear_tick"],
                                                                 0, ticks)
    keys["lidar_latency_ticks"] = _num("lidar_latency_ticks", scalars["lidar_latency_ticks"],
                                       p["lidar_latency_ticks"], 0, 50)
    for k in ("accel_mm_s2", "brake_mm_s2"):
        keys[k] = _num(k, scalars[k], p[k], 10, 20000)
        if keys[k] % 10:
            raise Refused("not_multiple_of_10", p[k], "%s=%d" % (k, keys[k]))
    keys["log_latency_ticks"] = (_num("log_latency_ticks", scalars["log_latency_ticks"], p["log_latency_ticks"],
                                      0, 100) if "log_latency_ticks" in scalars else 0)
    f4 = scalars.get("f4_at_tick", "none")
    keys["f4_at_tick"] = None if f4 == "none" else _num("f4_at_tick", f4, p["f4_at_tick"], 1, ticks - 1)
    keys["contract_version"] = version
    if version == 5:
        if "seed" in scalars:
            keys["seed"] = _num("seed", scalars["seed"], p["seed"], 0, 999999999)
        for kind, hi in (("log_delay", 100), ("lidar_age", 50)):
            lo_k, hi_k = kind + "_min", kind + "_max"
            have = [k for k in (lo_k, hi_k) if k in scalars]
            if len(have) == 1:
                raise Refused("unpaired_bound", p[have[0]], have[0])
            if have:
                a = keys[lo_k] = _num(lo_k, scalars[lo_k], p[lo_k], 0, hi)
                b = keys[hi_k] = _num(hi_k, scalars[hi_k], p[hi_k], 0, hi)
                if a > b:
                    raise Refused("bounds_reversed", p[hi_k], "%s=%d < %s=%d" % (hi_k, b, lo_k, a))
        seen = {}
        for no, value in overrides["log_delay"]:
            m = OVERRIDE.match(value)
            if not m:
                raise Refused("bad_override", no, "log_delay=" + value)
            n = _num("log_delay n", m.group(1), no, 1, 999999999)
            d = _num("log_delay ticks", m.group(2), no, 0, 100)
            if n in seen:
                raise Refused("duplicate_override", no, "log_delay n=%d (line %d)" % (n, seen[n]))
            seen[n] = no
            out["log_delay"].append((n, d))
        seen = {}
        for no, value in overrides["lidar_age"]:
            m = OVERRIDE.match(value)
            if not m:
                raise Refused("bad_override", no, "lidar_age=" + value)
            t = _num("lidar_age tick", m.group(1), no, 0, ticks)
            a = _num("lidar_age age", m.group(2), no, 0, 50)
            if t in seen:
                raise Refused("duplicate_override", no, "lidar_age tick=%d (line %d)" % (t, seen[t]))
            seen[t] = no
            out["lidar_age"].append((t, a))
        if "log_latency_ticks" in scalars and (out["log_delay"] or "log_delay_min" in keys):
            raise Refused("log_latency_with_log_delay", p["log_latency_ticks"], "OR2")
        for group in (F6_KEYS, F7_KEYS):
            have = [k for k in group if k in scalars]
            if have and len(have) != len(group):
                missing = [k for k in group if k not in scalars]
                raise Refused("incomplete_fault_keys", p[have[0]], "missing " + ",".join(missing))
        if "f6_at_tick" in scalars:
            keys["f6_at_tick"] = _num("f6_at_tick", scalars["f6_at_tick"], p["f6_at_tick"], 1, ticks - 1)
            if scalars["f6_variant"] not in ("a", "b"):
                raise Refused("bad_value", p["f6_variant"], "f6_variant=" + scalars["f6_variant"])
            keys["f6_variant"] = scalars["f6_variant"]
            ft = scalars["f6_ticks"]
            keys["f6_ticks"] = None if ft == "none" else _num("f6_ticks", ft, p["f6_ticks"], 1, ticks)
        if "f7_at_tick" in scalars:
            keys["f7_at_tick"] = _num("f7_at_tick", scalars["f7_at_tick"], p["f7_at_tick"], 1, ticks - 1)
            keys["f7_ticks"] = _num("f7_ticks", scalars["f7_ticks"], p["f7_ticks"], 1, ticks)
            keys["f7_priority"] = _num("f7_priority", scalars["f7_priority"], p["f7_priority"], 1, 255)
            keys["f7_threads"] = _num("f7_threads", scalars["f7_threads"], p["f7_threads"], 1, 64)
        out["lidar_latency_role"] = "open" if ("lidar_age_min" in keys or out["lidar_age"]) else "v4"
    else:
        out["lidar_latency_role"] = "v4"
    faults = []
    if keys["person_appear_tick"] is not None and keys["person_appear_tick"] >= 1:
        faults.append("F1")
    if keys["f4_at_tick"] is not None:
        faults.append("F4")
    if (keys["log_latency_ticks"] >= 1 or keys.get("log_delay_max", 0) >= 1
            or any(d >= 1 for _n, d in out["log_delay"])):
        faults.append("F5")
    if "f6_at_tick" in keys:
        faults.append("F6")
    if "f7_at_tick" in keys:
        faults.append("F7")
    out["faults"] = faults
    out["bytes"] = len(data)
    return out


def check_row(parsed, arms):
    """D7.2 on one row: the scenario's faults plus the runner's armed ones (a list of (fault, at_tick) pairs). Each
    fault at most once; F2 and F3 exclusive. Returns the row's faults in D7.2's delivery order."""
    armed = []
    for fault, at in arms:
        if fault not in ARMABLE:
            raise Refused("not_armable", None, fault)
        if not NUMBER.match(str(at)) or not 1 <= int(at) <= parsed["keys"]["ticks_total"] - 1:
            raise Refused("bad_arm_tick", None, "%s:%s" % (fault, at))
        if fault in armed:
            raise Refused("fault_repeated", None, fault)
        armed.append(fault)
    if "F2" in armed and "F3" in armed:
        raise Refused("f2_with_f3", None, "D7.2: F2 and F3 are exclusive")
    return list(parsed["faults"]) + [f for f in ARMABLE if f in armed]


def summary(parsed, row):
    return "ok version=%d bytes=%d faults=%s log_delay_lines=%d lidar_age_lines=%d lidar_latency_role=%s" % (
        parsed["version"], parsed["bytes"], ",".join(row) or "none", len(parsed["log_delay"]),
        len(parsed["lidar_age"]), parsed["lidar_latency_role"])


def main(argv):
    args, arms, path = argv[1:], [], None
    i = 0
    while i < len(args):
        if args[i] == "--arm" and i + 1 < len(args):
            m = re.match(r"^(F[0-9]):(\S+)$", args[i + 1])
            if not m:
                print("usage: e6_scn.py FILE [--arm F2:<tick>]...")
                return 2
            arms.append((m.group(1), m.group(2)))
            i += 2
        elif path is None and not args[i].startswith("--"):
            path, i = args[i], i + 1
        else:
            print("usage: e6_scn.py FILE [--arm F2:<tick>]...")
            return 2
    if path is None:
        print("usage: e6_scn.py FILE [--arm F2:<tick>]...")
        return 2
    with open(path, "rb") as f:
        data = f.read()
    try:
        parsed = parse(data)
        row = check_row(parsed, arms)
    except Refused as e:
        print(str(e))
        return 2
    print(summary(parsed, row))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
