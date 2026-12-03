#!/usr/bin/env python3
"""T-15 step (2): does the 2D model leave every 1D run as it was? (the card's Don't: "change no 1D behaviour")

    python3 -I -B docs/evidence/T-15/model_same.py [--old REV] [--seeds N] [--mutant lease]

"old" is tests/host/sim_model.py at REV (default ea3730e, the commit before the 2D model), read from git's objects;
"new" is the working tree's tests/host/sim_model.py. Checks, each printed:
  text   every top-level statement of old other than its docstring and the classes Motor and Run is a top-level
         statement of new with the same source text (random_case and random_log_writes included: R354 item 2);
  cases  for seeds 0 .. N-1 (default 3000) and contact_prone False and True: old.random_case(old.rng_for(seed)) and
         new.random_case(new.rng_for(seed)) draw the same (scenario, log) (random_case draws through Run; counted
         as "draws different"), and old.run and new.run on old's draw give the same rows, events, contact and
         log_text(events) (counted as "runs different");
  f6     the same with each case given contract_version 5 and an F6 (f6_at_tick 1 .. ticks_total - 1, f6_ticks a
         number or none, variant a; drawn by random.Random(1000000 + seed)), for cases of 2 ticks or more.
--mutant lease sets new.LEASE_TICKS = 11 after loading (no file is edited), to show the cases check sees a change
(expected: MODEL_SAME=FAIL). Prints the time each model took (information). Last line: MODEL_SAME=PASS when every
check is equal, else MODEL_SAME=FAIL with the counts. Exit 0 PASS, 1 FAIL, 2 bad input. Writes nothing."""

import ast
import importlib.util
import os
import random
import sys
import time
import types

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import a2_ruled  # noqa: E402  (git through host/src_stamp.py's pinned git, GIT_* refused)

MODEL = "tests/host/sim_model.py"
CHANGED = ("Motor", "Run")


def stmts(src):
    """The source text of each top-level statement but the docstring, keyed by name for defs and classes."""
    tree = ast.parse(src)
    out = []
    for i, n in enumerate(tree.body):
        if i == 0 and isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
            continue
        name = n.name if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else None
        out.append((name, ast.get_source_segment(src, n)))
    return out


def outcome(m, sc, log):
    r = m.run(sc, log)
    return r.rows, r.events, r.contact, m.log_text(r.events)


def f6_variant(sc, seed):
    rng = random.Random(1000000 + seed)
    ticks = sc["ticks_total"]
    at = rng.randint(1, ticks - 1)
    return dict(sc, contract_version=5, f6_at_tick=at, f6_variant="a",
                f6_ticks=rng.choice([None, rng.randint(1, ticks + 1 - at)]))


def main(argv):
    rev, seeds, mutant = "ea3730e", 3000, None
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--old" and args:
            rev = args.pop(0)
        elif a == "--seeds" and args and args[0].isdigit():
            seeds = int(args.pop(0))
        elif a == "--mutant" and args and args[0] == "lease":
            mutant = args.pop(0)
        else:
            print(__doc__, file=sys.stderr)
            return 2
    try:
        full = a2_ruled.git("rev-parse", "--verify", rev + "^{commit}").decode().strip()
        old_src = a2_ruled.show(full, MODEL).decode("utf-8")
    except (a2_ruled.Bad, UnicodeDecodeError) as e:
        print("model_same: refusing: %s" % e)
        return 2
    path = os.path.join(a2_ruled.REPO, MODEL)
    with open(path, "rb") as f:
        new_bytes = f.read()
    if not old_src or not new_bytes:
        print("model_same: refusing: an input is empty")
        return 2
    print("old: %s at %s, %d bytes, sha256 %s" % (MODEL, full, len(old_src.encode()), a2_ruled.sha(old_src.encode())))
    print("new: %s (working tree), %d bytes, sha256 %s" % (MODEL, len(new_bytes), a2_ruled.sha(new_bytes)))
    old = types.ModuleType("sim_model_old")
    exec(compile(old_src, "%s@%s" % (MODEL, full[:12]), "exec"), old.__dict__)
    spec = importlib.util.spec_from_file_location("sim_model_new", path)
    new = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(new)
    if mutant == "lease":
        assert hasattr(new, "LEASE_TICKS"), "the model has no LEASE_TICKS"
        new.LEASE_TICKS = 11
        print("mutant lease: new.LEASE_TICKS = 11 (was 10), set after loading")
    ok = True
    new_text = {seg for _, seg in stmts(new_bytes.decode("utf-8"))}
    old_st = [(n, seg) for n, seg in stmts(old_src) if n not in CHANGED]
    missing = [n or seg.split("\n")[0][:60] for n, seg in old_st if seg not in new_text]
    print("text: %d top-level statements of old (not its docstring, Motor or Run); not in new with the same text: %d%s"
          % (len(old_st), len(missing), (" " + repr(missing)) if missing else ""))
    ok = ok and not missing
    counts = {"cases": [0, 0, 0], "f6": [0, 0, 0]}   # [compared, draws different, runs different]
    first = {}
    times = {"old": 0.0, "new": 0.0}
    for seed in range(seeds):
        for cp in (False, True):
            a = old.random_case(old.rng_for(seed), contact_prone=cp)
            b = new.random_case(new.rng_for(seed), contact_prone=cp)
            kinds = [("cases", a, b)]
            if a[0]["ticks_total"] >= 2:
                kinds.append(("f6", (f6_variant(a[0], seed), a[1]), (f6_variant(b[0], seed), b[1])))
            for kind, ca, cb in kinds:
                t = time.perf_counter()
                oa = outcome(old, *ca)
                times["old"] += time.perf_counter() - t
                t = time.perf_counter()
                ob = outcome(new, *ca)
                times["new"] += time.perf_counter() - t
                counts[kind][0] += 1
                counts[kind][1] += ca != cb
                counts[kind][2] += oa != ob
                if oa != ob:
                    first.setdefault(kind, (seed, cp, "rows" if oa[0] != ob[0] else "events, contact or log text"))
    for kind in ("cases", "f6"):
        n, dd, dr = counts[kind]
        print("%s: %d compared, draws different %d, runs different %d%s" % (
            kind, n, dd, dr, ("; first run difference: seed %d contact_prone %s (%s)" % first[kind])
            if kind in first else ""))
        ok = ok and n > 0 and dd == 0 and dr == 0
    print("time (information): old %.1f s, new %.1f s" % (times["old"], times["new"]))
    print("MODEL_SAME=%s seeds=%d cases=%d f6=%d draws_different=%d runs_different=%d" % (
        "PASS" if ok else "FAIL", seeds, counts["cases"][0], counts["f6"][0], counts["cases"][1] + counts["f6"][1],
        counts["cases"][2] + counts["f6"][2]))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
