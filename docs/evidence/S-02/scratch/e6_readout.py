#!/usr/bin/env python3
# throwaway, not product code: S-02 E6 (R186), the readout that judges E6 against its pass condition (R299).
"""S-02 E6 readout: scenario expressiveness for hunt and minimize (docs/evidence/S-02/plan.md section 3, E6; the pass
condition approved as written by R299, docs/tasks/S-02.md).

Usage (repository root):  python3 -I -B docs/evidence/S-02/scratch/e6_readout.py --rev <commit> [--trial]

Reads from git's blobs at --rev only (never the working tree): e6_scn.py, e6_ddmin.py, e6_hunt.scn, e6_min.scn (under
docs/evidence/S-02/scratch/), the serial log of T-04d's lab run lab-20261119T173829Z (the run
docs/evidence/T-04d/system-profiler.md names) and that file. With --trial the four scratch files come from the working
tree instead and every case and verdict line says so: a trial is a try of this script, never a record. Writes nothing.
git runs by its absolute path with every GIT_* variable removed, no system or global config, --no-replace-objects,
stdin from /dev/null. Stdlib only, no network, no AI.

Cases (one line each, E6.<case>=PASS|FAIL|INCONCLUSIVE):
- hunt: e6_hunt.scn is accepted as contract 5 with seed, log_delay_min/max, lidar_age_min/max and the faults
  F1, F5, F6, F7 exactly, within D7.4's limits;
- min: e6_min.scn is accepted as contract 5, every bound pair pinned (min = max), exactly one log_delay override, and
  the same base as the hunt file (every other key equal);
- neg_f2f3: the hunt file's row with F2 and F3 armed is refused (f2_with_f3), with either one alone accepted;
- neg_repeat: the hunt file with a second seed line is refused (duplicate_key);
- neg_v5only: the hunt file without its contract_version line is refused (v5_key_without_contract_version);
- neg_257: the hunt file plus 256 log_delay lines is accepted, plus 257 refused (too_many_overrides);
- neg_size: the hunt file padded with comment lines to 16384 bytes is accepted, to 16385 refused (file_too_long);
- ddmin_g2, ddmin_g4: every ddmin test file at that granularity, over N = the LOG lines of that run's simd.C7
  section, parses within D7.4's limits (e6_ddmin.py's docstring gives the reading).
Then one E6.open_rule line per rule the spec leaves open (e6_scn.OPEN_RULES), and the verdict: FAIL when a case
fails; else INCONCLUSIVE when a case is UNREADABLE or an open rule is needed by one of E6's inputs; else PASS.
"""

import hashlib
import os
import subprocess
import sys
import types

GIT = "/usr/bin/git"
SCRATCH = "docs/evidence/S-02/scratch/"
FILES = ("e6_scn.py", "e6_ddmin.py", "e6_hunt.scn", "e6_min.scn")
RUN = "docs/evidence/T-04d/runs/lab-20261119T173829Z"
PROFILER = "docs/evidence/T-04d/system-profiler.md"
TRIAL = " (TRIAL: inputs from the working tree, not a record)"
HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))


def git(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_OPTIONAL_LOCKS="0")
    p = subprocess.run([GIT, "--no-replace-objects", "-C", ROOT] + list(args), stdin=subprocess.DEVNULL,
                       capture_output=True, env=env, timeout=120)
    return p.returncode, p.stdout


def blob(rev, path):
    rc, out = git("cat-file", "blob", "%s:%s" % (rev, path))
    return out if rc == 0 else None


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(name, data, path):
    mod = types.ModuleType(name)
    mod.__file__ = path
    exec(compile(data.decode("ascii"), path, "exec"), mod.__dict__)
    return mod


def pad(text, target):
    """text plus comment lines (each 2 .. 121 bytes with its \\n) to exactly `target` bytes."""
    need = target - len(text)
    out = []
    while need > 0:
        take = min(121, need)
        if 0 < need - take < 2:
            take = need - 2
        out.append("#" + "x" * (take - 2) + "\n")
        need -= take
    return (text + "".join(out)).encode("ascii")


def try_parse(scn, data, arms=()):
    try:
        parsed = scn.parse(data)
        return parsed, scn.check_row(parsed, list(arms)), None
    except scn.Refused as e:
        return None, None, e


def main(argv):
    args = argv[1:]
    trial = "--trial" in args
    rest = [a for a in args if a != "--trial"]
    if len(rest) != 2 or rest[0] != "--rev":
        print("usage: e6_readout.py --rev <commit> [--trial]")
        return 2
    mark = TRIAL if trial else ""
    print("# S-02 E6 readout (throwaway, not product code): python3 -I -B %se6_readout.py --rev %s%s"
          % (SCRATCH, rest[1], " --trial" if trial else ""))
    rc, out = git("rev-parse", "--verify", rest[1] + "^{commit}")
    if rc != 0:
        print("E6.rev=UNREADABLE %s is not a commit%s" % (rest[1], mark))
        print("E6=INCONCLUSIVE rev_unreadable%s" % mark)
        return 0
    rev = out.decode().strip()
    print("rev=%s" % rev)
    print("mode=%s" % ("trial" if trial else "record"))
    print("python=%d.%d.%d" % sys.version_info[:3])
    with open(os.path.realpath(__file__), "rb") as f:
        me = f.read()
    mine = blob(rev, SCRATCH + "e6_readout.py")
    at_rev = "absent" if mine is None else ("same" if mine == me else "differs")
    print("readout sha256=%s at_rev=%s" % (sha(me), at_rev))
    unreadable = []
    if not trial and at_rev != "same":
        unreadable.append("readout_not_at_rev")
    data = {}
    for name in FILES:
        if trial:
            with open(os.path.join(HERE, name), "rb") as f:
                data[name] = f.read()
            src = "working_tree"
        else:
            data[name] = blob(rev, SCRATCH + name)
            src = "rev"
        if data[name] is None:
            print("%s%s UNREADABLE (absent at rev)" % (SCRATCH, name))
            unreadable.append(name)
        else:
            print("%s%s sha256=%s bytes=%d source=%s" % (SCRATCH, name, sha(data[name]), len(data[name]), src))
    serial = blob(rev, RUN + "/serial.log")
    prof = blob(rev, PROFILER)
    named = "yes" if prof is not None and (RUN + "/ktrace/C7.kev").encode() in prof else "no"
    scn = ddmin = None
    n = None
    if not unreadable:
        scn = load("e6_scn", data["e6_scn.py"], SCRATCH + "e6_scn.py")
        ddmin = load("e6_ddmin", data["e6_ddmin.py"], SCRATCH + "e6_ddmin.py")
        if serial is not None:
            n = ddmin.c7_log_count(serial.decode("utf-8", "replace"))
    print("c7_run=%s serial.log sha256=%s named_by_%s=%s c7_log_lines=%s" % (
        RUN, sha(serial) if serial is not None else "absent", os.path.basename(PROFILER), named,
        n if n is not None else "UNREADABLE"))
    if serial is None or named != "yes" or (scn is not None and n is None):
        unreadable.append("c7_record")
    cases = []

    def case(name, verdict, detail):
        cases.append((name, verdict))
        print("E6.%s=%s %s%s" % (name, verdict, detail, mark))

    if scn is None:
        for name in ("hunt", "min", "neg_f2f3", "neg_repeat", "neg_v5only", "neg_257", "neg_size", "ddmin_g2",
                     "ddmin_g4"):
            case(name, "INCONCLUSIVE", "UNREADABLE inputs: %s" % ",".join(unreadable))
        print("E6=INCONCLUSIVE UNREADABLE %s%s" % (",".join(unreadable), mark))
        return 0
    hunt_text = data["e6_hunt.scn"].decode("ascii", "replace")
    min_text = data["e6_min.scn"].decode("ascii", "replace")
    want_keys = ("seed", "log_delay_min", "log_delay_max", "lidar_age_min", "lidar_age_max")

    hp, hrow, he = try_parse(scn, data["e6_hunt.scn"])
    if he is not None:
        case("hunt", "FAIL", str(he))
    else:
        ok = (hp["version"] == 5 and hrow == ["F1", "F5", "F6", "F7"] and all(k in hp["keys"] for k in want_keys)
              and hp["bytes"] <= scn.V5_MAX_BYTES)
        case("hunt", "PASS" if ok else "FAIL", scn.summary(hp, hrow) + " keys_present=%s" % ",".join(
            k for k in want_keys if k in hp["keys"]))

    mp, mrow, me_ = try_parse(scn, data["e6_min.scn"])
    if me_ is not None:
        case("min", "FAIL", str(me_))
    else:
        k = mp["keys"]
        pinned = all(k.get(a + "_min") is not None and k.get(a + "_min") == k.get(a + "_max")
                     for a in ("log_delay", "lidar_age"))
        base = he is None and all(k.get(x) == hp["keys"].get(x) for x in set(k) | set(hp["keys"])
                                  if x not in ("name",) and not x.startswith(("log_delay", "lidar_age")))
        ok = mp["version"] == 5 and pinned and len(mp["log_delay"]) == 1 and base
        case("min", "PASS" if ok else "FAIL", scn.summary(mp, mrow) + " pinned=%d same_base=%d override=%s" % (
            pinned, base, ",".join("%d:%d" % o for o in mp["log_delay"]) or "none"))

    if he is not None:
        for name in ("neg_f2f3", "neg_repeat", "neg_v5only", "neg_257", "neg_size"):
            case(name, "FAIL", "the hunt file, their base, is refused")
    else:
        _p, _r, both = try_parse(scn, data["e6_hunt.scn"], [("F2", "250"), ("F3", "250")])
        _p, r2, e2 = try_parse(scn, data["e6_hunt.scn"], [("F2", "250")])
        _p, r3, e3 = try_parse(scn, data["e6_hunt.scn"], [("F3", "250")])
        ok = both is not None and both.reason == "f2_with_f3" and e2 is None and e3 is None
        case("neg_f2f3", "PASS" if ok else "FAIL", "F2+F3: %s; F2 alone: %s; F3 alone: %s (arms beside the file, "
             "OR1)" % (both if both else "accepted", "faults=" + ",".join(r2) if e2 is None else e2,
                       "faults=" + ",".join(r3) if e3 is None else e3))

        lines = hunt_text.splitlines(True)
        at = next(i for i, l in enumerate(lines) if l.startswith("seed=")) + 1
        _p, _r, e = try_parse(scn, "".join(lines[:at] + ["seed=1\n"] + lines[at:]).encode("ascii"))
        ok = e is not None and e.reason == "duplicate_key"
        case("neg_repeat", "PASS" if ok else "FAIL", "a second seed line: %s" % (e if e else "accepted"))

        no_cv = "".join(l for l in lines if not l.startswith("contract_version="))
        _p, _r, e = try_parse(scn, no_cv.encode("ascii"))
        ok = e is not None and e.reason == "v5_key_without_contract_version"
        case("neg_v5only", "PASS" if ok else "FAIL", "contract_version removed: %s" % (e if e else "accepted"))

        ovr = lambda count: (hunt_text + "".join("log_delay=%d:8\n" % i for i in range(1, count + 1))).encode()
        p256, _r, e256 = try_parse(scn, ovr(256))
        _p, _r, e257 = try_parse(scn, ovr(257))
        ok = e256 is None and e257 is not None and e257.reason == "too_many_overrides"
        case("neg_257", "PASS" if ok else "FAIL", "256 lines: %s; 257 lines: %s" % (
            "accepted bytes=%d" % p256["bytes"] if e256 is None else e256, e257 if e257 else "accepted"))

        p16, _r, e16 = try_parse(scn, pad(hunt_text, 16384))
        _p, _r, e17 = try_parse(scn, pad(hunt_text, 16385))
        ok = e16 is None and e17 is not None and e17.reason == "file_too_long"
        case("neg_size", "PASS" if ok else "FAIL", "16384 bytes: %s; 16385 bytes: %s" % (
            "accepted" if e16 is None else e16, e17 if e17 else "accepted"))

    if n is None or n < 4:
        for g in (2, 4):
            case("ddmin_g%d" % g, "INCONCLUSIVE", "UNREADABLE: C7's LOG count is %s" % n)
    elif me_ is not None:
        for g in (2, 4):
            case("ddmin_g%d" % g, "FAIL", "the minimize file, the test files' base, is refused")
    else:
        res = ddmin.check(scn, min_text, n)
        for g in (2, 4):
            rows = res[g]
            ok = all(r[4] for r in rows)
            case("ddmin_g%d" % g, "PASS" if ok else "FAIL", "N=%d files=%d max_lines=%d max_bytes=%d limits=%d,%d %s"
                 % (n, len(rows), max(r[2] for r in rows), max(r[3] for r in rows), scn.MAX_OVERRIDES,
                    scn.V5_MAX_BYTES, " ".join("%s%d:%d/%d/%s" % (r[0][:5], r[1], r[2], r[3], r[4] and "ok" or r[5])
                                               for r in rows)))
    if he is None:
        for g, chunk, comp in ddmin.lidar_note(hp["keys"]["ticks_total"]):
            print("# note (not judged: the pass condition names the log write count): a per-tick lidar_age ddmin over "
                  "ticks_total+1=%d values at g=%d needs up to %d override lines for a chunk, %d for a complement "
                  "(limit %d)" % (hp["keys"]["ticks_total"] + 1, g, chunk, comp, scn.MAX_OVERRIDES))

    needed = []
    for rid, where, choice, need in scn.OPEN_RULES:
        print("E6.open_rule=%s %s needed_by=%s choice=%s%s" % (rid, where, need, choice, mark))
        if need != "none":
            needed.append(rid)
    fails = [c for c, v in cases if v == "FAIL"]
    incs = [c for c, v in cases if v == "INCONCLUSIVE"]
    if fails:
        print("E6=FAIL cases=%s%s" % (",".join(fails), mark))
    elif unreadable or incs or needed:
        print("E6=INCONCLUSIVE unreadable=%s cases=%s open_rules_needed=%s%s" % (
            ",".join(unreadable) or "none", ",".join(incs) or "none", ",".join(needed) or "none", mark))
    else:
        print("E6=PASS%s" % mark)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
