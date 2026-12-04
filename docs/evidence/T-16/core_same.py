#!/usr/bin/env python3
"""T-16 plan step 1 (plan.md section 6.3, stricter, added): the branch's core prints every 1D output byte for byte as
2ac2596's core does.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-16/core_same.py [--planted | --mutant PATCH]

Builds tests/host/sim_replay.c and tests/host/sim_host.c (both unedited) twice with gcc -std=c11 -O2 -Wall -Wextra
-Werror: "old" against 2ac2596's target/include (git show of every file into build/t16/same/old/include) and "new"
against the working tree's target/include. Then, for each pair of runs, stdout, stderr and the exit code must be
byte-identical:
  sections  the 1293 sections of T-15's identity (docs/evidence/T-15/identity.py, imported read-only: its inputs, its
            reader, its fixture lookup and its exclusions) through both sim_replays, each section that has its inputs
            (the fixture, the accept log of its input lines, its TRACE walls), excluded, refused and incomplete ones
            included (plan section 6.3), as docs/evidence/T-16/c_trial.py runs one (`sim_replay FIXTURE LOG WALLS
            T`); a section whose fixture is not found has no inputs and is counted apart (PASS needs none);
  t07       the T-07-form sections among them through both sim_hosts' `replay-new FIXTURE LOG N` (LAUNCH, CYCLE);
  cases     6000 seeded 1D cases, tests/host/sim_model.py's random_case with seeds 0-5999 (contact_prone on the odd
            seeds), through both sim_hosts' `replay SCENARIO LOG T`.
T-15's judge also prints its A6 line for the new core (information here; the identity's record is identity.py's).
--planted: "new" is built from a copy of the working tree's target/include with SIM_MOTOR_LEASE_TICKS 11u (the plan's
planted copy, the lease at 11 ticks); the run must report differences (exit 0 when it does, PLANTED=PASS).
--mutant PATCH (R357 item 1, for docs/evidence/T-16/mutant_moves.py): a committed patch that changes sim_core.h is
applied at --fuzz=0 (patch -p3 in the include folder) to both sides, 2ac2596's copy and a copy of the working tree's,
and the same runs are compared: SAME means the mutant changes every 1D output on both cores alike (its catch on these
inputs cannot have moved). Last line: MUTANT=<name> SAME|DIFFERENT <counts>; exit 0 when it ran.
Writes only under build/t16/same (a fixed path, emptied first). Refuses while a GIT_* variable is set (T-15's
listing.git). Last line (the plan's form): CORE_SAME=PASS|FAIL sections=<replayed> t07=<n> cases=<n>, PASS when
1293 sections, 33 T-07-form sections and 6000 cases ran and no run differs; exit 0 PASS, 1 FAIL, 2 bad input."""

import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "T-15"))
sys.path.insert(0, HERE)
import identity  # noqa: E402  (T-15's; puts listing, a2_ruled and host/evidence.py on the path)
import listing  # noqa: E402
import c_trial  # noqa: E402  (this card's plan trial: refusal(), c_lines(), recorded())

REPO = listing.REPO
OUT = os.path.join(REPO, "build", "t16", "same")
OLD_AT = "2ac2596"
FLAGS = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror"]
COUNT = {"replayed": 0, "noinput": 0, "t07": 0, "cases": 0}
DIFF = []
EXE = {}


def git(*args):
    p = subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")})
    if p.returncode != 0:
        raise listing.Bad("git %s: rc=%d" % (" ".join(args), p.returncode))
    return p.stdout


def apply_patch(folder, patch):
    with open(patch, "rb") as f:
        p = subprocess.run(["patch", "-p3", "--batch", "--forward", "--fuzz=0", "-d", folder], stdin=f,
                           capture_output=True, timeout=60, env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0:
        raise listing.Bad("%s does not apply at fuzz 0 in %s: %r" % (
            os.path.relpath(patch, REPO), os.path.relpath(folder, REPO), (p.stdout + p.stderr)[-200:]))


def builds(planted, mutant=None):
    if any(k.startswith("GIT_") for k in os.environ):
        raise listing.Bad("a GIT_* variable is set (R43)")
    if os.path.lexists(OUT):
        shutil.rmtree(OUT)
    old = os.path.join(OUT, "old", "include")
    os.makedirs(old)
    for name in git("ls-tree", "--name-only", OLD_AT + ":target/include").decode().split():
        with open(os.path.join(old, name), "wb") as f:
            f.write(git("show", "%s:target/include/%s" % (OLD_AT, name)))
    new = os.path.join(REPO, "target", "include")
    if mutant:
        new = os.path.join(OUT, "new", "include")
        shutil.copytree(os.path.join(REPO, "target", "include"), new)
        apply_patch(old, mutant)
        apply_patch(new, mutant)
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
    for side, inc in (("old", old), ("new", new)):
        for prog in ("sim_replay", "sim_host"):
            exe = os.path.join(OUT, "%s_%s" % (prog, side))
            cmd = FLAGS + ["-I", inc, "-o", exe, os.path.join(REPO, "tests", "host", prog + ".c")]
            subprocess.run(cmd, check=True, capture_output=True, timeout=300)
            EXE[(prog, side)] = exe
            print("core_same: built %s %s: %s" % (prog, side, " ".join(
                c.replace(REPO + os.sep, "") for c in cmd)))
    for name in sorted(os.listdir(old)):
        print("core_same: old include %s sha256 %s" % (name, sha(os.path.join(old, name))))


def sha(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def both(prog, args, what):
    """Run prog old and new with args; record a difference. Returns the new run."""
    runs = [subprocess.run([EXE[(prog, side)]] + args, capture_output=True, timeout=300) for side in ("old", "new")]
    a, b = runs
    if (a.returncode, a.stdout, a.stderr) != (b.returncode, b.stdout, b.stderr):
        sa, sb = a.stdout.split(b"\n"), b.stdout.split(b"\n")
        i = next((j for j in range(min(len(sa), len(sb))) if sa[j] != sb[j]), min(len(sa), len(sb)))
        DIFF.append("%s: rc %d/%d, stderr %s, first stdout line differing %d: %r / %r" % (
            what, a.returncode, b.returncode, "same" if a.stderr == b.stderr else "differs", i + 1,
            sa[i][:90] if i < len(sa) else None, sb[i][:90] if i < len(sb) else None))
    return b


def replay_both(path, name, d, fx, body):
    """The section's inputs through both sim_replays (and, in the T-07 form, both sim_hosts' replay-new); None when
    the fixture's name cannot be a file name here."""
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
    p = both("sim_replay", [fpath, lpath, wpath, "T"], "%s#%s" % (path, name))
    COUNT["replayed"] += 1
    if d["form"] == "T-07":
        both("sim_host", ["replay-new", fpath, lpath, "N"], "replay-new %s#%s" % (path, name))
        COUNT["t07"] += 1
    os.remove(fpath)
    return p, inputs


def section_kind(inp, sm, path, name, body, rc, probs, man):
    """T-15's section_kind (as c_trial's), the kind from the new sim_replay; every section whose fixture is found is
    run through both cores and compared, incomplete ones included."""
    d = listing.describe(body)
    probs = list(probs) + d["problems"]
    if rc != 0:
        probs.append("rc=%s" % rc)
    fx = None
    if "sc" in d:
        label, fx = identity.fixture_for(inp, path, d["sc"], man)
        if fx is None:
            probs.append("fixture not found")
    run = replay_both(path, name, d, fx, body) if fx is not None else None
    if run is None:
        COUNT["noinput"] += 1
    if probs:
        if rc is None:
            return "incomplete:unended", "; ".join(probs), d
        if rc != 0:
            return "incomplete:rc=%d" % rc, "; ".join(probs), d
        return "incomplete:other", "; ".join(probs), d
    if run is None:
        return "refused:other", "fixture name %r" % d["sc"]["file"][:40], d
    p, inputs = run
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


def main(argv):
    mutant = None
    if len(argv) == 2 and argv[0] == "--mutant":
        mutant = os.path.realpath(argv[1])
        if not mutant.startswith(os.path.join(REPO, "docs", "evidence") + os.sep) or not mutant.endswith(".patch"):
            print("core_same: --mutant takes a committed .patch under docs/evidence")
            return 2
    elif argv not in ([], ["--planted"]):
        print(__doc__, file=sys.stderr)
        return 2
    planted = argv == ["--planted"]
    try:
        builds(planted, mutant)
        inp = identity.load_inputs()
    except (listing.Bad, OSError, subprocess.CalledProcessError, KeyError, ValueError) as e:
        print("core_same: refusing: %s" % e)
        return 2
    if mutant:
        print("core_same: mutant %s sha256 %s applied at fuzz 0 to both sides" % (os.path.relpath(mutant, REPO),
                                                                                  sha(mutant)))
    print("core_same: new include: %s" % ("a copy of target/include with SIM_MOTOR_LEASE_TICKS 11u (--planted)"
                                          if planted else "a patched copy of target/include (--mutant)" if mutant
                                          else "target/include in the working tree"))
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
    ok = not DIFF and total == 1293 and COUNT["replayed"] == 1293 and COUNT["t07"] == 33 and COUNT["cases"] == 6000
    print("core_same: sections %d (replayed %d, no inputs %d), T-07 form %d, cases %d, differing runs %d" % (
        total, COUNT["replayed"], COUNT["noinput"], COUNT["t07"], COUNT["cases"], len(DIFF)))
    last = "sections=%d t07=%d cases=%d" % (COUNT["replayed"], COUNT["t07"], COUNT["cases"])
    if mutant:
        print("MUTANT=%s %s %s different=%d" % (os.path.basename(mutant)[:-len(".patch")],
                                                "DIFFERENT" if DIFF else "SAME", last, len(DIFF)))
        return 0
    if planted:
        print("PLANTED=%s %s different=%d" % ("PASS" if DIFF else "FAIL", last, len(DIFF)))
        return 0 if DIFF else 1
    print("CORE_SAME=%s %s" % ("PASS" if ok else "FAIL", last))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
