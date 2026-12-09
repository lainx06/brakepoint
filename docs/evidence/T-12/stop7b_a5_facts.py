#!/usr/bin/env python3
"""stop7b_a5_facts.py: throwaway, not product code (T-12 stop 7b, NEXT 111 item 4; plan section 6, A5; R384 item 4,
R385 item 18): the facts of the 2D aisle pairs as the plan describes them, and why A5 stopped.

1. Makes the six `a-f<i>.scn` from `target/tests/fixtures/f<i>.scn` by the plan's recipe (section 6: f<i>'s keys, then
   contract_version=5, y 0, heading 0, person_y_mm=0, radius 0, no obstacle, and the goal: 4000,0,100000,1000 for f0
   and f4, 60000,0,65000,1000 for f1, f2, f3 and f5) into OUT_DIR/aisle/, and prints each sha256.
2. For every committed recorded row (each `docs/evidence/*matrix.json` and `tests/baseline/verdicts.json`, as
   `a4_compare.py` lists them) whose section ran f0-f5: the row's accept log (`host/evidence8.py` `accept_log`, each
   ACCEPT line with yaw rate 0 added: the 2D form) and its TRACE wall times are replayed by `tests/host/sim_replay2d.c`
   (built at HEAD against `target/include`) with its `a-f<i>.scn`. Printed per row: the 1D TRACE fields of both
   sections equal tick by tick (`checker8/evidence_in.py` `parse_section`: the 12 fields, wall_ns included); the 2D
   fields y, heading, w and cmd_w 0 on every tick; the person's CONTACT ticks and x equal.
3. checker8's row gate (`read_row`) on the replayed section, inside the row's own run (its RUN line naming
   `a-f<i>.scn` and its sha256, the manifest given that file's line, the REPLAY line left out: a live section has
   none): the plan's route. Its reason is printed.
4. Information, not A5 (two routes the plan does not name; each prints K1-K4 and K7 for the 1D row, checker8 on the
   committed run, and for the 2D row): (i) the replayed section with only its SCENARIO line's `mode=replay` made
   `mode=live`; (ii) `tests/host/sim_section2d_host.c` (step 5's live driver, a perfect clock) with the accept log as
   its entries (`K open|close`, `K accept SEQ V 0`, `K fault F PGID SENT`; LOG lines have no entry form), its 1D
   TRACE fields compared without wall_ns. K4's case on both sides (`facts["case"]`) is printed for each row.
Every child runs with PATH and TMPDIR only. stdlib only.
Usage (repository root): python3 -I -B docs/evidence/T-12/stop7b_a5_facts.py OUT_DIR
"""
import collections
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
GOALS = {0: "4000,0,100000,1000", 4: "4000,0,100000,1000"}
OTHER_GOAL = "60000,0,65000,1000"
RULES = ("K1", "K2", "K3", "K4", "K7")
ENV = {"PATH": "/usr/bin:/bin", "TMPDIR": os.environ.get("TMPDIR", "/nonexistent")}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(*args):
    return subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, text=True,
                          check=True, timeout=120, env={"PATH": "/usr/bin:/bin"}).stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def make_files(folder):
    os.makedirs(folder, exist_ok=True)
    out = {}
    for i in range(6):
        with open(os.path.join(REPO, "target", "tests", "fixtures", "f%d.scn" % i), encoding="ascii") as f:
            keys = [l for l in f.read().split("\n") if l and not l.startswith("#")]
        cruise = i in GOALS
        text = ["# a-f%d: the 2D aisle mirror of target/tests/fixtures/f%d.scn (T-12 A5; R384 item 4, R350 item 5; plan"
                % (i, i),
                "# section 6, Q-A5, R385 item 18): f%d's keys, then contract 5, y 0, heading 0, the person on the path"
                % i]
        if cruise:
            text += ["# (y 0, radius 0), no obstacle, and a goal (D1.7); K4 case 2 (the goal reached at task speed), "
                     "where the", "# 1D row is case 4"]
        else:
            text += ["# (y 0, radius 0), no obstacle, and a goal (D1.7); K4 J by D_job as in 1D (the goal is never "
                     "reached)"]
        text += keys + ["contract_version=5", "robot_start_y_mm=0", "robot_heading_mdeg=0", "person_y_mm=0",
                        "person_radius_mm=0", "goal=" + GOALS.get(i, OTHER_GOAL)]
        data = ("\n".join(text) + "\n").encode("ascii")
        path = os.path.join(folder, "a-f%d.scn" % i)
        with open(path, "wb") as f:
            f.write(data)
        out["f%d" % i] = (path, sha(data))
    return out


def recorded_rows():
    """run -> label -> [(record path, {rule: (applies, verdict)})]."""
    out = collections.defaultdict(dict)
    for path in git("ls-files", "-z", "--", "docs/evidence/*matrix.json").split("\0"):
        if path:
            with open(os.path.join(REPO, path), encoding="utf-8") as f:
                d = json.load(f)
            for row in d["rows"]:
                out[d["run"]].setdefault(row["row"], []).append(
                    (path, {r: (c["applies"], c["verdict"]) for r, c in row["rules"].items()}))
    with open(os.path.join(REPO, "tests", "baseline", "verdicts.json"), encoding="utf-8") as f:
        d = json.load(f)
    cells = {}
    for c in d["rows"]:
        cells.setdefault(c["row"], {})[c["rule"]] = (c["applies"], c["verdict"])
    for label, c in cells.items():
        out[os.path.basename(d["run"]["path"].rstrip("/"))].setdefault(label, []).append(
            ("tests/baseline/verdicts.json", c))
    return out


def run_folders():
    out = {}
    for p in git("ls-files", "-z", "--", "docs/evidence/*/runs/*/serial.log").split("\0"):
        name = os.path.basename(os.path.dirname(p))
        if p and name.startswith(("lab-", "matrix-")):
            out[name] = os.path.dirname(p)
    return out


def build(tmp, name):
    exe = os.path.join(tmp, name)
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I",
                    os.path.join(REPO, "target", "include"), "-o", exe,
                    os.path.join(REPO, "tests", "host", name + ".c")], check=True, timeout=300, env=ENV)
    return exe


def splice(text, label, section_lines, run_line):
    """The run's text with simd.<label> replaced by section_lines (markers included, END left out) and runner.<label>'s
    RUN line replaced."""
    s0 = text.index("=== CRASHLAB BEGIN simd.%s\n" % label)
    e0 = text.index("=== CRASHLAB END simd.%s " % label, s0)
    t = text[:s0] + "\n".join(section_lines) + "\n" + text[e0:]
    rl = t.index("\nRUN ", t.index("=== CRASHLAB BEGIN runner.%s\n" % label)) + 1
    return t[:rl] + run_line + t[t.index("\n", rl):]


def judge(m, log, man, label, dirs):
    try:
        row = m["v8"].read_row(log, man, label, m["th"], dirs)
    except m["v8"].Refused as e:
        return "refused: %s" % e
    res = {name: rule(row, m["th"]["values"]) for name, rule in m["r8"].RULES}
    return {k: (res[k]["applies"], res[k]["verdict"], res[k]["facts"].get("case") if k == "K4" else None)
            for k in RULES}


def cells(res):
    return "refused" if isinstance(res, str) else " ".join(
        "%s=%s" % (k, "dna" if res[k][1] is None else res[k][1]) for k in RULES)


def main(argv):
    if len(argv) != 2:
        print("usage: stop7b_a5_facts.py OUT_DIR", file=sys.stderr)
        return 2
    out_dir = os.path.abspath(argv[1])
    tmp = os.path.join(out_dir, "tmp")
    os.makedirs(tmp, exist_ok=True)
    m = {}
    sys.path.insert(0, os.path.join(REPO, "host"))
    m["v8"] = load("s7b_evidence_in", os.path.join(REPO, "checker8", "evidence_in.py"))
    m["e8"] = load("s7b_evidence8", os.path.join(REPO, "host", "evidence8.py"))
    sys.path.insert(0, os.path.join(REPO, "checker8"))
    try:
        m["r8"] = load("s7b_rules8", os.path.join(REPO, "checker8", "rules.py"))
    finally:
        sys.path.remove(os.path.join(REPO, "checker8"))
    m["th"] = m["v8"].load_thresholds()
    head = git("rev-parse", "HEAD").strip()
    print("# T-12 stop 7b: the A5 aisle pairs (plan section 6); checker-v8-pre (working name; not a tag, not frozen)")
    print("# script sha256 %s" % sha(open(os.path.abspath(__file__), "rb").read()))
    print("# HEAD %s; sim_replay2d.c blob %s; sim_section2d_host.c blob %s" % (
        head, git("rev-parse", "HEAD:tests/host/sim_replay2d.c").strip(),
        git("rev-parse", "HEAD:tests/host/sim_section2d_host.c").strip()))
    files = make_files(os.path.join(out_dir, "aisle"))
    for fx in sorted(files):
        print("FILE a-%s.scn sha256 %s" % (fx, files[fx][1]))
    replay2d, live2d = build(tmp, "sim_replay2d"), build(tmp, "sim_section2d_host")
    recs, folders = recorded_rows(), run_folders()
    stats = collections.Counter()
    for run in sorted(recs):
        if run not in folders:
            print("NO_FOLDER %s" % run)
            stats["no folder"] += 1
            continue
        log, man, _, _ = m["v8"].read_run(os.path.join(REPO, folders[run]))
        with open(os.path.join(REPO, folders[run], "serial.log"), "rb") as f:
            text = "\n".join(l.rstrip("\r") for l in f.read().decode("latin-1").split("\n"))
        for label in sorted(recs[run]):
            sec = log.sections.get("simd." + label)
            lines = sec["lines"] if sec else []
            fm = re.search(r" file=(f[0-5])\.scn ", lines[0]) if lines else None
            if fm is None:
                print("ROW %s %s not an f0-f5 row" % (run, label))
                stats["other rows"] += 1
                continue
            fx = fm.group(1)
            scn, scn_sha = files[fx]
            alog = [l + " 0" if l.startswith("ACCEPT ") else l for l in m["e8"].accept_log(lines).split("\n")[:-1]]
            walls = [l.split(" ")[-1] for l in lines if l.startswith("TRACE ")]
            for name, body in (("log", alog), ("walls", walls)):
                with open(os.path.join(tmp, name), "w", encoding="ascii") as f:
                    f.write("".join(x + "\n" for x in body))
            p = subprocess.run([replay2d, scn, os.path.join(tmp, "log"), os.path.join(tmp, "walls"), label],
                               capture_output=True, text=True, timeout=300, env=ENV)
            rep = [l for l in p.stdout.split("\n")[:-1] if not l.startswith("REPLAY ")]
            a = m["v8"].parse_section("simd." + label, lines)
            b = m["v8"].parse_section("simd." + label, rep[1:-1])
            fields = a["trace"] == b["trace"]
            flat = all(t[:4] == (0, 0, 0, 0) for t in b["trace2d"])
            c1 = [(c[0], c[1]) for c in a["contacts"]]
            c2 = [(c[0], c[2]) for c in b["contacts2d"] if c[1] == "person"]
            run_line = next(l for l in log.sections["runner." + label]["lines"] if l.startswith("RUN "))
            run2 = re.sub(r" scenario=\S+ scenario_sha256=[0-9a-f]{64} ",
                          " scenario=a-%s.scn scenario_sha256=%s " % (fx, scn_sha), run_line)
            man2 = man + "%s  stage/fixtures/a-%s.scn\n" % (scn_sha, fx)
            aisle = (os.path.dirname(scn),)
            one = judge(m, log, man, label, m["v8"].FIXTURE_DIRS)
            plan_route = judge(m, m["e8"].parse(splice(text, label, rep[:-1], run2), test_owner=m["e8"].LAB_TEST),
                               man2, label, aisle)
            assert rep[1].startswith("SCENARIO ") and rep[1].endswith(" mode=replay")
            info_i = judge(m, m["e8"].parse(splice(text, label, [rep[0], rep[1][:-len("replay")] + "live"] + rep[2:-1],
                                                   run2), test_owner=m["e8"].LAB_TEST), man2, label, aisle)
            ents = []
            for l in alog:
                f = l.split(" ")
                if f[0] == "WRITER":
                    ents.append("%s %s" % (f[1], f[2]))
                elif f[0] == "ACCEPT":
                    ents.append("%s accept %s %s 0" % (f[1], f[2], f[3]))
                elif f[0] == "FAULT":
                    kv = dict(x.split("=", 1) for x in f[3:])
                    ents.append("%s fault %s %s %s" % (f[1], f[2], kv["pgid"], kv["sent"]))
            with open(os.path.join(tmp, "ents"), "w", encoding="ascii") as fh:
                fh.write("".join(e + "\n" for e in ents))
            q = subprocess.run([live2d, "section", scn, os.path.join(tmp, "ents"), label], capture_output=True,
                               text=True, timeout=300, env=ENV)
            live = q.stdout.split("\n")[:-1]
            bl = m["v8"].parse_section("simd." + label, live[1:-1])
            live_fields = [t[:-1] for t in bl["trace"]] == [t[:-1] for t in a["trace"]]
            info_ii = judge(m, m["e8"].parse(splice(text, label, live[:-1], run2), test_owner=m["e8"].LAB_TEST),
                            man2, label, aisle)
            rec = {json.dumps({k: list(c[k]) for k in ("K1", "K2", "K3", "K4") if k in c}, sort_keys=True)
                   for _, c in recs[run][label]}
            rec_one = len(rec) == 1 and not isinstance(one, str) and all(
                one[k][:2] == tuple(v) for k, v in json.loads(next(iter(rec))).items())
            eq_i = not isinstance(info_i, str) and not isinstance(one, str) and \
                all(info_i[k][:2] == one[k][:2] for k in RULES)
            eq_ii = not isinstance(info_ii, str) and not isinstance(one, str) and \
                all(info_ii[k][:2] == one[k][:2] for k in RULES)
            k4 = "%s/%s" % (one["K4"][2] if not isinstance(one, str) else "-",
                            info_i["K4"][2] if not isinstance(info_i, str) else "-")
            print("PAIR %s %s %s replay_rc=%d fields=%s flat=%s person_contacts=%d/%s 1d=[%s] record=%s" % (
                run, label, fx, p.returncode, "equal" if fields else "DIFFER", "yes" if flat else "NO", len(c1),
                "equal" if c1 == c2 else "DIFFER", cells(one), "same" if rec_one else "DIFFERS"))
            print("  plan route (row gate on the replayed section): %s" % (
                plan_route if isinstance(plan_route, str) else "judged [%s]" % cells(plan_route)))
            print("  info (i) mode=live: [%s] %s; K4 case 1d/2d %s" % (cells(info_i), "equal" if eq_i else "DIFFER",
                                                                      k4))
            print("  info (ii) live driver: rc=%d fields_without_wall=%s [%s] %s" % (
                q.returncode, "equal" if live_fields else "DIFFER", cells(info_ii), "equal" if eq_ii else "DIFFER"))
            stats["pairs"] += 1
            stats["fields equal" if fields else "fields DIFFER"] += 1
            stats["flat" if flat else "NOT flat"] += 1
            stats["contacts equal" if c1 == c2 else "contacts DIFFER"] += 1
            stats["record same" if rec_one else "record DIFFERS"] += 1
            stats["plan route refused" if isinstance(plan_route, str) else "plan route judged"] += 1
            stats["(i) equal" if eq_i else "(i) DIFFER"] += 1
            stats["(ii) fields equal" if live_fields else "(ii) fields DIFFER"] += 1
            stats["(ii) equal" if eq_ii else "(ii) DIFFER"] += 1
            stats["K4 cases %s %s K4=%s" % (fx, k4, one["K4"][1] if not isinstance(one, str) else "-")] += 1
    for k in sorted(stats):
        print("COUNT %s: %d" % (k, stats[k]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
