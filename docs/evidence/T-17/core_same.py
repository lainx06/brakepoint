#!/usr/bin/env python3
"""T-17 plan step 2 (plan.md section 6.4, A6): the branch's core prints every 1D output byte for byte as 44774f6's
core (the card's commit) does. T-16's docs/evidence/T-16/core_same.py, copied with the old core set to 44774f6, its
folder build/t17/same, and the plan's two additions (`scenario`, and sim_replay2d against replay-new); T-16's --mutant
option is left out (T-17's plan has no mutant-moves check).

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/core_same.py [--planted | --planted-2d]

Builds tests/host/sim_replay.c and tests/host/sim_host.c (both unedited) twice with gcc -std=c11 -O2 -Wall -Wextra
-Werror: "old" against 44774f6's target/include (git show of every file into build/t17/same/old/include) and "new"
against the working tree's target/include; and tests/host/sim_replay2d.c once, against the new include (the old core
has no 2D replay parser). Then, for each pair of runs, stdout, stderr and the exit code must be byte-identical:
  sections  the 1293 sections of T-15's identity (docs/evidence/T-15/identity.py, imported read-only: its inputs, its
            reader, its fixture lookup and its exclusions) through both sim_replays, each section that has its inputs
            (the fixture, the accept log of its input lines, its TRACE walls), excluded, refused and incomplete ones
            included, as docs/evidence/T-16/c_trial.py runs one (`sim_replay FIXTURE LOG WALLS T`); and its fixture
            through both sim_hosts' `scenario FIXTURE`; a section whose fixture is not found has no inputs and is
            counted apart (PASS needs none);
  t07       the T-07-form sections among them through both sim_hosts' `replay-new FIXTURE LOG N` (LAUNCH, CYCLE);
  cases     6000 seeded 1D cases, tests/host/sim_model.py's random_case with seeds 0-5999 (contact_prone on the odd
            seeds), through both sim_hosts' `replay SCENARIO LOG T` and `scenario SCENARIO`;
  replay2d  every section with inputs and every case through the new sim_replay2d (`sim_replay2d FIXTURE LOG - N`)
            and the new sim_host's `replay-new FIXTURE LOG N`: exit code and stdout equal byte for byte, and stderr
            equal once each line's leading program name ("sim_replay2d: ", "sim_host: ") is taken off (the drivers
            name themselves before the core's own message, s.replay_err; the try at the green step showed 31 pairs,
            each with rc 4, stdout equal and stderr differing in that name only).
T-15's judge also prints its A6 line for the new core (information here; the identity's record is identity.py's).
--planted: "new" (sim_replay, sim_host and sim_replay2d) is built from a copy of the working tree's target/include
with SIM_MOTOR_LEASE_TICKS 11u (T-16's planted copy, the lease at 11 ticks); the run must report differences between
old and new (exit 0 when it does, PLANTED=PASS).
--planted-2d: only sim_replay2d is built from that planted copy; the replay2d pairs must differ and nothing else
(PLANTED2D=PASS, exit 0): the replay2d comparison is shown to see a change the other pairs cannot.
Each run prints the differing runs by kind (sections, scenario, replay-new, cases, replay2d).
Writes only under build/t17/same (a fixed path, emptied first). Refuses while a GIT_* variable is set (T-15's
listing.git). Last line: CORE_SAME=PASS|FAIL sections=<replayed> t07=<n> cases=<n> scenario=<n> replay2d=<n>, PASS
when 1293 sections, 33 T-07-form sections, 6000 cases, 7293 scenario pairs and 7293 replay2d pairs ran and no pair
differs; exit 0 PASS, 1 FAIL, 2 bad input."""

import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "T-16"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "T-15"))   # first: T-16 has an identity.py of its own
import identity  # noqa: E402  (T-15's; puts listing, a2_ruled and host/evidence.py on the path)
import listing  # noqa: E402
import c_trial  # noqa: E402  (T-16's plan trial: refusal(), c_lines(), recorded())

REPO = listing.REPO
OUT = os.path.join(REPO, "build", "t17", "same")
OLD_AT = "44774f6"
REPO_INC = os.path.join(REPO, "target", "include")
FLAGS = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror"]
COUNT = {"replayed": 0, "noinput": 0, "t07": 0, "cases": 0, "scenario": 0, "replay2d": 0, "replay2d_stderr": 0}
DIFF = []
EXE = {}


def git(*args):
    p = subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")})
    if p.returncode != 0:
        raise listing.Bad("git %s: rc=%d" % (" ".join(args), p.returncode))
    return p.stdout


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def builds(planted):
    if any(k.startswith("GIT_") for k in os.environ):
        raise listing.Bad("a GIT_* variable is set (R43)")
    if os.path.lexists(OUT):
        shutil.rmtree(OUT)
    old = os.path.join(OUT, "old", "include")
    os.makedirs(old)
    for name in git("ls-tree", "--name-only", OLD_AT + ":target/include").decode().split():
        with open(os.path.join(old, name), "wb") as f:
            f.write(git("show", "%s:target/include/%s" % (OLD_AT, name)))
    new = REPO_INC
    if planted:
        new = os.path.join(OUT, "planted", "include")
        shutil.copytree(os.path.join(REPO, "target", "include"), new)
        p = os.path.join(new, "sim_motor.h")
        text = open(p, encoding="utf-8").read()
        line = "#define SIM_MOTOR_LEASE_TICKS 10u"
        if text.count(line) != 1:
            raise listing.Bad("the planted line is not once in sim_motor.h")
        with open(p, "w", encoding="utf-8") as f:
            f.write(text.replace(line, "#define SIM_MOTOR_LEASE_TICKS 11u"))
    for side, inc, progs in (("old", old, ("sim_replay", "sim_host")),
                             ("new", REPO_INC if planted == "2d" else new, ("sim_replay", "sim_host")),
                             ("new", new, ("sim_replay2d",))):
        for prog in progs:
            exe = os.path.join(OUT, "%s_%s" % (prog, side))
            cmd = FLAGS + ["-I", inc, "-o", exe, os.path.join(REPO, "tests", "host", prog + ".c")]
            subprocess.run(cmd, check=True, capture_output=True, timeout=300)
            EXE[(prog, side)] = exe
            print("core_same: built %s %s: %s" % (prog, side, " ".join(
                c.replace(REPO + os.sep, "") for c in cmd)))
            print("core_same: %s %s sha256 %s" % (prog, side, sha(exe)))
    for name in sorted(os.listdir(old)):
        print("core_same: old include %s sha256 %s" % (name, sha(os.path.join(old, name))))


def unnamed(err, name):
    """err with the leading `name: ` taken off each line that has it."""
    pre = name.encode() + b": "
    return b"\n".join(l[len(pre):] if l.startswith(pre) else l for l in err.split(b"\n"))


def compare(a, b, what, names=None):
    ea, eb = (a.stderr, b.stderr) if names is None else (unnamed(a.stderr, names[0]), unnamed(b.stderr, names[1]))
    if (a.returncode, a.stdout, ea) != (b.returncode, b.stdout, eb):
        sa, sb = a.stdout.split(b"\n"), b.stdout.split(b"\n")
        i = next((j for j in range(min(len(sa), len(sb))) if sa[j] != sb[j]), min(len(sa), len(sb)))
        DIFF.append("%s: rc %d/%d, stderr %s, first stdout line differing %d: %r / %r%s" % (
            what, a.returncode, b.returncode, "same" if ea == eb else "differs", i + 1,
            sa[i][:90] if i < len(sa) else None, sb[i][:90] if i < len(sb) else None,
            "" if ea == eb else "; stderr %r / %r" % (a.stderr[-120:], b.stderr[-120:])))


def run(exe, args):
    return subprocess.run([exe] + args, capture_output=True, timeout=300, stdin=subprocess.DEVNULL)


def both(prog, args, what):
    """Run prog old and new with args; record a difference. Returns the new run."""
    a, b = (run(EXE[(prog, side)], args) for side in ("old", "new"))
    compare(a, b, what)
    return b


def replay2d_pair(scn, log, what):
    """The new sim_replay2d against the new sim_host's replay-new on the same 1D inputs; stderr compared without each
    driver's name (counted in replay2d_stderr when either printed one)."""
    a = run(EXE[("sim_replay2d", "new")], [scn, log, "-", "N"])
    b = run(EXE[("sim_host", "new")], ["replay-new", scn, log, "N"])
    compare(a, b, "replay2d " + what, ("sim_replay2d", "sim_host"))
    COUNT["replay2d"] += 1
    COUNT["replay2d_stderr"] += 1 if a.stderr or b.stderr else 0


def replay_both(path, name, d, fx, body):
    """The section's inputs through both sim_replays and both scenario readers (and, in the T-07 form, both
    sim_hosts' replay-new), and the replay2d pair; None when the fixture's name cannot be a file name here."""
    fname = d["sc"]["file"]
    if not all(c.isalnum() or c in "._-" for c in fname) or not 0 < len(fname) <= 80:
        return None
    fpath, lpath, wpath = os.path.join(OUT, fname), os.path.join(OUT, "accept.log"), os.path.join(OUT, "walls.txt")
    with open(fpath, "wb") as f:
        f.write(fx)
    inputs = [listing.writer_plain(l) for l in body if listing.is_input(l)]
    with open(lpath, "w", encoding="ascii") as f:
        f.write("".join(l + "\n" for l in inputs))
    walls = [l.rsplit(" ", 1)[1] for l in body if l.startswith("TRACE ")]
    with open(wpath, "w", encoding="ascii") as f:
        f.write("".join(w + "\n" for w in walls))
    what = "%s#%s" % (path, name)
    p = both("sim_replay", [fpath, lpath, wpath, "T"], what)
    COUNT["replayed"] += 1
    both("sim_host", ["scenario", fpath], "scenario " + what)
    COUNT["scenario"] += 1
    if d["form"] == "T-07":
        both("sim_host", ["replay-new", fpath, lpath, "N"], "replay-new " + what)
        COUNT["t07"] += 1
    replay2d_pair(fpath, lpath, what)
    os.remove(fpath)
    return p, inputs


def section_kind(inp, sm, path, name, body, rc, probs, man):
    """T-15's section_kind (as T-16's c_trial's), the kind from the new sim_replay; every section whose fixture is
    found is run through both cores and compared, incomplete ones included."""
    d = listing.describe(body)
    probs = list(probs) + d["problems"]
    if rc != 0:
        probs.append("rc=%s" % rc)
    fx = None
    if "sc" in d:
        label, fx = identity.fixture_for(inp, path, d["sc"], man)
        if fx is None:
            probs.append("fixture not found")
    got = replay_both(path, name, d, fx, body) if fx is not None else None
    if got is None:
        COUNT["noinput"] += 1
    if probs:
        if rc is None:
            return "incomplete:unended", "; ".join(probs), d
        if rc != 0:
            return "incomplete:rc=%d" % rc, "; ".join(probs), d
        return "incomplete:other", "; ".join(probs), d
    if got is None:
        return "refused:other", "fixture name %r" % d["sc"]["file"][:40], d
    p, inputs = got
    out, err = p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
    if p.returncode != 0:
        return c_trial.refusal(p.returncode, err, inputs), "rc=%d %s" % (p.returncode, err.strip()[:100]), d
    kind, detail = identity.diff_kind(c_trial.recorded(body, False), c_trial.c_lines(out, d["form"], False))
    return kind, detail, d


def cases():
    import sim_model as M
    sp, lp = os.path.join(OUT, "case.scenario"), os.path.join(OUT, "case.log")
    for seed in range(6000):
        sc, log = M.random_case(M.rng_for(seed), contact_prone=bool(seed % 2))
        with open(sp, "w", encoding="ascii") as f:
            f.write(M.scenario_text(sc))
        with open(lp, "w", encoding="ascii") as f:
            f.write(M.log_text(log))
        both("sim_host", ["replay", sp, lp, "T"], "case seed=%d" % seed)
        COUNT["cases"] += 1
        both("sim_host", ["scenario", sp], "scenario case seed=%d" % seed)
        COUNT["scenario"] += 1
        replay2d_pair(sp, lp, "case seed=%d" % seed)


def kind(entry):
    for k in ("scenario ", "replay-new ", "replay2d ", "case "):
        if entry.startswith(k):
            return k.strip()
    return "sections"


def main(argv):
    if argv not in ([], ["--planted"], ["--planted-2d"]):
        print(__doc__, file=sys.stderr)
        return 2
    planted = {(): None, ("--planted",): "all", ("--planted-2d",): "2d"}[tuple(argv)]
    try:
        builds(planted)
        inp = identity.load_inputs()
    except (listing.Bad, OSError, subprocess.CalledProcessError, KeyError, ValueError) as e:
        print("core_same: refusing: %s" % e)
        return 2
    for mod in (identity, listing, c_trial):
        print("core_same: imported %s from %s" % (mod.__name__, os.path.relpath(mod.__file__, REPO)))
    print("core_same: new include: %s" % (
        "a copy of target/include with SIM_MOTOR_LEASE_TICKS 11u (--planted)" if planted == "all" else
        "target/include in the working tree; sim_replay2d's a copy with SIM_MOTOR_LEASE_TICKS 11u (--planted-2d)"
        if planted == "2d" else "target/include in the working tree"))
    for name in ("sim_core.h", "sim_scenario.h", "sim_motor.h"):
        print("core_same: working tree target/include/%s sha256 %s" % (name, sha(os.path.join(REPO, "target",
                                                                                             "include", name))))
    print("core_same: sections read at %s; ruled listing at %s (sha256 %s)" % (
        inp["commit"], identity.RULED_AT[:12], inp["ruled_sha"]))
    identity.section_kind = section_kind
    fails, line, found = identity.judge(inp, None, True)
    total = COUNT["replayed"] + COUNT["noinput"]
    print("information (T-15's judge on the new core's sim_replay): %s; its other lines: %d" % (line, len(fails)))
    cases()
    for x in DIFF[:40]:
        print("DIFFERENT %s" % x)
    if len(DIFF) > 40:
        print("DIFFERENT ... %d more" % (len(DIFF) - 40))
    ok = (not DIFF and total == 1293 and COUNT["replayed"] == 1293 and COUNT["t07"] == 33 and COUNT["cases"] == 6000
          and COUNT["scenario"] == 7293 and COUNT["replay2d"] == 7293)
    print("core_same: sections %d (replayed %d, no inputs %d), T-07 form %d, cases %d, scenario pairs %d, replay2d "
          "pairs %d (%d with stderr), differing runs %d" % (
              total, COUNT["replayed"], COUNT["noinput"], COUNT["t07"], COUNT["cases"], COUNT["scenario"],
              COUNT["replay2d"], COUNT["replay2d_stderr"], len(DIFF)))
    last = "sections=%d t07=%d cases=%d scenario=%d replay2d=%d" % (
        COUNT["replayed"], COUNT["t07"], COUNT["cases"], COUNT["scenario"], COUNT["replay2d"])
    by = {k: sum(1 for x in DIFF if kind(x) == k) for k in ("sections", "scenario", "replay-new", "case", "replay2d")}
    print("core_same: differing runs by kind: %s" % " ".join("%s=%d" % kv for kv in by.items()))
    if planted == "all":
        print("PLANTED=%s %s different=%d" % ("PASS" if DIFF else "FAIL", last, len(DIFF)))
        return 0 if DIFF else 1
    if planted == "2d":
        good = by["replay2d"] > 0 and len(DIFF) == by["replay2d"]
        print("PLANTED2D=%s %s different=%d" % ("PASS" if good else "FAIL", last, len(DIFF)))
        return 0 if good else 1
    print("CORE_SAME=%s %s" % ("PASS" if ok else "FAIL", last))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
