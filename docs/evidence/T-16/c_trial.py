#!/usr/bin/env python3
"""T-16 plan, Q-P4 (R356 item 5): a trial of the C half of the identity on TODAY's core, before any core code.
Plan evidence, not the card's identity script (that one comes after the plan ruling, as a copy of T-15's).

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-16/c_trial.py

It runs T-15's identity check (docs/evidence/T-15/identity.py, imported read-only: its inputs, its reader, its
ruled listing and exclusions, its judge and its counts) with one function replaced: section_kind's model replay
becomes a replay through tests/host/sim_replay.c (unedited), built with gcc from target/include in the working tree,
which must equal 2ac2596's (checked: git diff --quiet 2ac2596 -- target/include tests/host/sim_replay.c).
Per section, after T-15's reader and fixture checks:
  inputs   the fixture's bytes (written under its SCENARIO file= name) and the section's input lines (WRITER plain,
           ACCEPT, LOG, FAULT F2/F3/F8: listing.is_input, listing.writer_plain), in file order, as the accept log;
  run      sim_replay FIXTURE LOG WALLS T, WALLS the section's own TRACE wall_ns (one per tick);
  compare  (the A6 set, T-15's) listing.recorded_plant(body) without LAUNCH (sim_replay.c never prints it:
           sim_core.h:1007-1008) against the same reduction of C's output; a T-02-form section's C output loses its
           FAULT lines and SUMMARY's log= and fault= (the T-02 form has neither: T-15 listing.model_plant);
  kind     as T-15's, the refusals read from sim_replay's exit code and stderr ("replay entry on line N at tick T
           refused (WHY)"): ETIMEDOUT on an ACCEPT = refused:accept:EXPIRED; EINVAL on an ACCEPT = VELOCITY when
           |v| > 2000, else SEQ; EBADF on an ACCEPT = refused:accept:NOWRITER, on a WRITER close = refused:close;
           EBUSY = refused:open; a LOG reason = refused:log; exit 2 (bad input) = refused:other.
Also, for every section whose A6 kind is SAME (information for the plan, not a check): FULL, the comparison with the
timing fields put back (TRACE's wall_ns, STALL lines, SUMMARY's stall= and max_lateness_ns=), and SCENARIO without
mode= for the committed and T-07 forms (the C printer's key set is theirs; T-02 and T-03a print fewer keys).
Writes only under build/t16/trial (a fixed path, emptied first). Exit 0 when it ran (whatever it found), 2 when an
input could not be read. Refuses while a GIT_* variable is set (R43, through T-15's listing.git)."""

import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
T15 = os.path.join(os.path.dirname(HERE), "T-15")
sys.path.insert(0, T15)
import identity  # noqa: E402  (T-15's; puts listing, a2_ruled and host/evidence.py on the path)
import listing  # noqa: E402

REPO = listing.REPO
OUT = os.path.join(REPO, "build", "t16", "trial")
EXE = os.path.join(OUT, "sim_replay")
REFUSE_RE = re.compile(r"replay entry on line (\d+) at tick (\d+) refused \((.*)\)")
LOG_WHY = ("LOG not replied at its due tick", "LOG still waiting at the end", "more than 32 LOG writes waiting")
FULL = {"same": 0, "diff": [], "scenario_same": 0, "scenario_diff": []}


def build():
    p = subprocess.run(["git", "-C", REPO, "diff", "--quiet", "2ac2596", "--", "target/include",
                        "tests/host/sim_replay.c"], capture_output=True, timeout=60, env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0:
        raise listing.Bad("target/include or sim_replay.c differs from 2ac2596 (rc=%d)" % p.returncode)
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))
    cmd = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", os.path.join(REPO, "target", "include"),
           "-o", EXE, os.path.join(REPO, "tests", "host", "sim_replay.c")]
    subprocess.run(cmd, check=True, capture_output=True, timeout=120)
    return cmd


def c_lines(stdout, form, full):
    out = []
    for l in stdout.split("\n"):
        k = l.split(" ", 1)[0]
        if k == "TRACE":
            out.append(l if full else l.rsplit(" ", 1)[0])
        elif k == "STALL" and full:
            out.append(l)
        elif k == "FAULT" and form != "T-02":
            out.append(l)
        elif k in ("CONTACT", "ACCEPT", "LOG"):
            out.append(l)
        elif k == "WRITER":
            out.append(listing.writer_plain(l))
        elif k == "SUMMARY":
            t = l.split(" ")
            if form == "T-02":
                t = [x for x in t if not x.startswith(("log=", "fault="))]
            l = " ".join(t)
            out.append(l if full else listing.summary_cmp(l))
    return out


def recorded(body, full):
    if not full:
        return [l for l in listing.recorded_plant(body) if not l.startswith("LAUNCH ")]
    keep = ("TRACE", "STALL", "CONTACT", "FAULT", "ACCEPT", "LOG", "SUMMARY")
    return [listing.writer_plain(l) for l in body if l.split(" ", 1)[0] in keep + ("WRITER",)]


def refusal(rc, err, inputs):
    if rc == 2:
        return "refused:other"
    m = REFUSE_RE.search(err)
    if rc != 4 or not m:
        return "refused:other"
    why, n = m.group(3), int(m.group(1))
    if any(w in why for w in LOG_WHY):
        return "refused:log"
    e = inputs[n - 1].split(" ") if 0 < n <= len(inputs) else ["?"]
    if e[0] == "ACCEPT":
        if why == "ETIMEDOUT":
            return "refused:accept:EXPIRED"
        if why == "EINVAL":
            return "refused:accept:" + ("VELOCITY" if abs(int(e[3])) > 2000 else "SEQ")
        if why == "EBADF":
            return "refused:accept:NOWRITER"
    if e[0] == "WRITER" and why == "EBADF":
        return "refused:close"
    if e[0] == "WRITER" and why == "EBUSY":
        return "refused:open"
    return "refused:other"


def c_section_kind(inp, sm, path, name, body, rc, probs, man):
    """T-15's section_kind with the model replay replaced by sim_replay (same reader and fixture checks first)."""
    d = listing.describe(body)
    probs = list(probs) + d["problems"]
    if rc != 0:
        probs.append("rc=%s" % rc)
    fx = None
    if "sc" in d:
        label, fx = identity.fixture_for(inp, path, d["sc"], man)
        if fx is None:
            probs.append("fixture %s sha256 %s not found" % (d["sc"].get("file", ""), d["sc"].get("sha256", "")[:12]))
    if probs:
        if rc is None:
            return "incomplete:unended", "; ".join(probs), d
        if rc != 0:
            return "incomplete:rc=%d" % rc, "; ".join(probs), d
        return "incomplete:other", "; ".join(probs), d
    fname = d["sc"]["file"]
    if not re.match(r"^[A-Za-z0-9._-]{1,80}$", fname):
        return "refused:other", "fixture name %r" % fname[:40], d
    fpath, lpath, wpath = os.path.join(OUT, fname), os.path.join(OUT, "accept.log"), os.path.join(OUT, "walls.txt")
    with open(fpath, "wb") as f:
        f.write(fx)
    inputs = [listing.writer_plain(l) for l in body if listing.is_input(l)]
    with open(lpath, "w", encoding="ascii") as f:
        f.write("".join(l + "\n" for l in inputs))
    walls = [l.rsplit(" ", 1)[1] for l in body if l.startswith("TRACE ")]
    with open(wpath, "w", encoding="ascii") as f:
        f.write("".join(w + "\n" for w in walls))
    p = subprocess.run([EXE, fpath, lpath, wpath, "T"], capture_output=True, text=True, timeout=120)
    os.remove(fpath)
    if p.returncode != 0:
        return refusal(p.returncode, p.stderr, inputs), "rc=%d %s" % (p.returncode, p.stderr.strip()[:100]), d
    kind, detail = identity.diff_kind(recorded(body, False), c_lines(p.stdout, d["form"], False))
    if kind == "SAME":
        fk, fdetail = identity.diff_kind(recorded(body, True), c_lines(p.stdout, d["form"], True))
        if fk == "SAME":
            FULL["same"] += 1
        else:
            FULL["diff"].append("%s#%s form=%s %s (%s)" % (path, name, d["form"], fk, fdetail))
        if d["form"] in ("T-03b", "T-07"):
            want = [l for l in body if l.startswith("SCENARIO ")]
            got = [l for l in p.stdout.split("\n") if l.startswith("SCENARIO ")]
            strip_mode = (lambda ls: [" ".join(t for t in x.split(" ") if not t.startswith("mode=")) for x in ls])
            if strip_mode(want) == strip_mode(got):
                FULL["scenario_same"] += 1
            else:
                FULL["scenario_diff"].append("%s#%s %r / %r" % (path, name, want[:1], got[:1]))
    return kind, detail, d


def main():
    try:
        cmd = build()
        inp = identity.load_inputs()
    except (listing.Bad, OSError, subprocess.CalledProcessError, KeyError, ValueError) as e:
        print("c_trial: refusing: %s" % e)
        return 2
    print("c_trial: sim_replay built from target/include and tests/host/sim_replay.c (both equal to 2ac2596): %s"
          % " ".join(os.path.relpath(c, REPO) if c.startswith(REPO) else c for c in cmd))
    print("c_trial: sections read at %s; ruled listing at %s (sha256 %s); %d files hold a simd BEGIN marker" % (
        inp["commit"], identity.RULED_AT[:12], inp["ruled_sha"], len(inp["holders"])))
    identity.section_kind = c_section_kind
    fails, line, found = identity.judge(inp, None, True)
    for f in fails:
        print(f)
    print("FULL (information): of the sections SAME on the A6 set, %d SAME with TRACE wall_ns, STALL and SUMMARY's "
          "stall= and max_lateness_ns= compared too; %d not" % (FULL["same"], len(FULL["diff"])))
    for x in FULL["diff"]:
        print("FULL-DIFF %s" % x[:300])
    print("SCENARIO (information): committed and T-07 forms SAME on the A6 set: %d SCENARIO lines equal without mode=; "
          "%d not" % (FULL["scenario_same"], len(FULL["scenario_diff"])))
    for x in FULL["scenario_diff"]:
        print("SCENARIO-DIFF %s" % x[:300])
    print("C-" + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
