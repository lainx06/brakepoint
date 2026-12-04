#!/usr/bin/env python3
"""T-16 A5 (R356 items 3 and 5, R357 item 4; plan.md sections 4 and 6.2): every committed simd section at 2ac2596
replays through the branch's C core (tests/host/sim_replay.c, unedited, built against target/include), except the 99
ruled exclusions, each of which must fail in its expected way.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-16/identity.py \
        [--mutant NAME | --mutants | --seed NAME | --seeds]

A copy of docs/evidence/T-15/identity.py (R356 item 5: "may be reused by copy into this card's evidence, its model
replay replaced by the C replay"); its inputs, reader, fixture lookup, A6 set, exclusions and checks are T-15's, and
it imports T-15's listing.py, a2_ruled.py and host/evidence.py read-only. What changed, and nothing else:
  replay   the model's replay is replaced by C's, as docs/evidence/T-16/c_trial.py did it (plan section 4): per section,
           the fixture's bytes (under its SCENARIO file= name), the section's input lines (WRITER plain, ACCEPT, LOG,
           FAULT F2/F3/F8) as the accept log and its own TRACE wall_ns as the walls, through
           `sim_replay FIXTURE LOG WALLS T`; compared on the A6 set below without LAUNCH (sim_replay.c never prints
           it); a T-02-form section's C output loses its FAULT lines and SUMMARY's log= and fault= (T-15's
           model_plant does the same); a refusal is read from sim_replay's exit code and stderr (c_trial.py's rule:
           ETIMEDOUT on an ACCEPT = EXPIRED; EINVAL = VELOCITY when |v| > 2000, else SEQ; EBADF = NOWRITER on an
           ACCEPT, refused:close on a WRITER close; EBUSY = refused:open; a LOG reason = refused:log; else
           refused:other);
  FULL     (R357 item 4, a pass condition) every section SAME on the A6 set is compared again with the timing fields
           put back (TRACE wall_ns, STALL lines, SUMMARY's stall= and max_lateness_ns=); FULL-DIFF when one differs,
           but exactly the two m12 S6 sections (FULL_EXCEPTIONS), whose first difference must be diff:TRACE/STALL
           (the run printed no STALL, C prints one), else FULL-EXCEPTION;
  SCENARIO (R357 item 4, a pass condition) for the committed (T-03b) and T-07 forms SAME on the A6 set, the SCENARIO
           lines without mode= must be equal, else SCENARIO-DIFF;
  mutants  compile-time: each a one-place text change on a copy of target/include under build/t16/mut/<name>/ (its
           anchor checked to occur exactly once), sim_replay built against the copy (plan section 6.2);
  writes   build/t16/identity (the sections' scratch files and sim_replay; a fixed path, emptied first) and
           build/t16/mut/<name>/; nothing else.
Last line: IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99 full=<n> scenario=<n> (R357 item 4).

T-15's text, as it applies here ("the model" below is now the C replay):

Inputs:
  sections   every blob under docs/evidence at 2ac2596 (READ_AT) holding a simd BEGIN marker, but code and document
             files (.py .sh .md .diff .c .patch), read from git's objects, never the working tree (listing.py's rule);
  listing    docs/evidence/T-15/listing.txt at cd4a60b (RULED_AT; R354 item 1): its FILE lines (each file and its
             number of sections) and SECTION keys are what must be found; its PROPOSED-EXCLUSION keys are the ruled
             exclusions (R354 item 3: as listed, nothing excluded later);
  exclusions docs/evidence/T-15/exclusions.txt (working tree; written by exclusions_make.py): one line per section,
             "<path>#<section> mutant=<m> expect=<kind>";
  core       (T-16) target/include from the working tree, each header's sha256 printed, and tests/host/sim_replay.c,
             built once per run (a mutant builds against a changed copy, never the tree).
Per section:
  reader   listing.py's reader (marker pairs, rc, CR removed, an excerpt's "N: " or "N | " prefix removed with its
           numbers checked consecutive) and describe() (one SCENARIO; TRACE 0 .. ticks_total once each; one SUMMARY
           with complete=1 lost=0; no foreign line). For a section not in the T-07 form, host/evidence.py's parse() of
           the same text must give the same lines, rc and end (READER failure: a reader that disagrees fails closed);
  fixture  the scenario file whose sha256 is the SCENARIO line's, among the commit's blobs of that base name or at the
           run's manifest commit (listing.py's rule);
  replay   (T-16) sim_replay's output, reduced as above, against listing.recorded_plant() without LAUNCH: TRACE
           without wall_ns; CONTACT; FAULT; WRITER (witness removed); ACCEPT; LOG; SUMMARY without stall= and
           max_lateness_ns= (R354 item 6). STALL, CYCLE, CLIENT, DENIED and SCENARIO are compared only by FULL and
           SCENARIO above;
  kind     SAME; incomplete:unended (no END), incomplete:rc=<n>, incomplete:other (a check of the reader or the
           fixture with rc 0); diff:TRACE:<fields> (the TRACE fields that differ in the first differing line) or
           diff:<recorded line's kind>/<model line's kind>; refused:accept:<the model's reason: EXPIRED, VELOCITY,
           YAW, SEQ or NOWRITER>, refused:open, refused:close, refused:log (a LOG line against the log rule),
           refused:other.
Checks, each failure printed with its tag first (none stops the others, so a check that refuses early hides none
after it, T-04c):
  NOT-SAME        a section not excluded is not SAME;
  EXCLUDED-SAME   an excluded section replays SAME (its exclusion would be wrong);
  EXCLUDED-KIND   an excluded section's kind is not its expected one (incomplete and refused kinds: equal;
                  diff:TRACE:<field>: the field is among the fields that differ in the first differing line, so a
                  mutant's DIFF counts only from the rule the mutant changes, T-02 S5);
  EXCL-MISSING    an exclusion names a section that is not found; EXCL-NOT-RULED an exclusion that is not a ruled
                  PROPOSED-EXCLUSION, or a ruled one not in the list; EXCL-LINE a malformed or repeated line;
  RULED-MISSING   a SECTION of the ruled listing is not found; UNRULED a section found that the listing does not name;
  FILES           a file's number of sections differs from its FILE line, or a FILE line's file is not found;
  EMPTY           a file the listing names is empty; READER as above; REPEATED a section key found twice;
  TOTALS          files with sections != 142 or sections != 1293 (R354 item 1) or exclusions != 99.
Prints one SECTION line per section (main run only), every failure, then the counts. Last line:
IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99 when no check failed (the card's A6 line), else
IDENTITY=FAIL ... failures=<n>.

--mutant NAME (T-16 plan.md section 6.2; anchors in docs/evidence/T-16/step1/notes.md, MUT_ANCHORS below), a
one-place text change on a copy of target/include: brake (the brake limit + 100 um/s per tick), lease (LEASE_TICKS
11), range (the person beam's ceil rounded down), heading (theta_0 one unit more), yaw (the heading one unit more each
tick), trig (C(t)'s last step one unit lower: cos 0 = 2^30 - 1), each expected to give a NOT-SAME failure; width
(H = 0) expected to give IDENTITY=PASS. --mutants runs the seven, one MUTANT line each, then MUTANTS=PASS when each
came out as expected.
--seed NAME, a change of one input after it is read, expected to be caught by the named check: trace-field (one TRACE
field: NOT-SAME), accept-drop (one ACCEPT line dropped: NOT-SAME), fixture-byte (one fixture byte: NOT-SAME by the
fixture check), excerpt-gap (one excerpt line removed: NOT-SAME by the reader's number check), excl-missing (an
exclusion naming a missing section: EXCL-MISSING), excl-same (an exclusion naming a section that replays SAME:
EXCLUDED-SAME), empty-log (a run's serial log emptied: EMPTY), and, added to plan.md's seven, reader (a BEGIN line
with a trailing space inside a run's section: host/evidence.py's parse() reads it as a marker, listing.py's reader as a
line, so the READER check is seen failing). T-16 adds three, one for each check R357 item 4 made a pass condition, so
each is seen failing once (CLAUDE.md, T-01 M5): full-field (one SUMMARY's max_lateness_ns= one more, a field only FULL
compares: FULL-DIFF), full-exception (a FULL-equal section listed as an exception: FULL-EXCEPTION), scenario-key (one
SCENARIO line's brake_mm_s2= one more in a committed-form or T-07-form section: SCENARIO-DIFF). --seeds runs the
eleven, one SEED line each, then SEEDS=PASS when each was caught by its check.
Exit 0 PASS, 1 FAIL, 2 bad input or an input that could not be read. Writes only the two folders named above.
Refuses while a GIT_* variable is set (R43)."""

import hashlib
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
T15 = os.path.join(os.path.dirname(HERE), "T-15")
sys.path.insert(0, T15)
import a2_ruled  # noqa: E402  (T-15's)
import listing  # noqa: E402  (T-15's; puts host/ and tests/host/ on sys.path)
import evidence  # noqa: E402  (host/evidence.py)

READ_AT = "2ac2596612b6e98448ea8f9ab1818f3e82420b40"
RULED_AT = a2_ruled.RULED_AT
LISTING = "docs/evidence/T-15/listing.txt"
EXCL = os.path.join(T15, "exclusions.txt")
REPO = a2_ruled.REPO
INCLUDE = os.path.join(REPO, "target", "include")
REPLAY_C = os.path.join(REPO, "tests", "host", "sim_replay.c")
OUT = os.path.join(REPO, "build", "t16", "identity")
MUT = os.path.join(REPO, "build", "t16", "mut")
CC = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror"]
EXE = [None]
REC = {}
FULL_EXCEPTIONS = {"docs/evidence/T-02/runs/sim-m12-20261112T152906Z/serial.log#simd.S6": "diff:TRACE/STALL",
                   "docs/evidence/T-02/runs/sim-m12-20261112T191031Z/serial.log#simd.S6": "diff:TRACE/STALL"}
REFUSE_RE = re.compile(r"replay entry on line (\d+) at tick (\d+) refused \((.*)\)")
LOG_WHY = ("LOG not replied at its due tick", "LOG still waiting at the end", "more than 32 LOG writes waiting")
RULED_FILES, RULED_SECTIONS, RULED_EXCLUDED = 142, 1293, 99
TRACE_FIELDS = ("tick", "x_um", "v_um_s", "cmd_mm_s", "state", "range_true_mm", "range_rep_mm", "rep_tick",
                "rep_valid", "person", "contact")
EXCL_RE = re.compile(r"^(\S+#\S+) mutant=(\S+) expect=(\S+)$")
CODE = (".py", ".sh", ".md", ".diff", ".c", ".patch")
MUTANTS = ("brake", "lease", "range", "heading", "yaw", "trig", "width")
MUT_ANCHORS = {   # name: (file in target/include, the whole line, its replacement)
    "brake": ("sim_core.h", "                                      (int64_t)s->sc.brake_mm_s2 * 10);\n",
              "                                      (int64_t)s->sc.brake_mm_s2 * 10 + 100);\n"),
    "lease": ("sim_motor.h",
              "#define SIM_MOTOR_LEASE_TICKS 10u        /* state OK and tick - accept_tick >= 10 -> EXPIRED */\n",
              "#define SIM_MOTOR_LEASE_TICKS 11u        /* state OK and tick - accept_tick >= 10 -> EXPIRED */\n"),
    "range": ("sim_core.h",
              "                int64_t mm = ((pu - g > 0 ? pu - g : 0) + SIM_LIDAR_MM_UM - 1) / SIM_LIDAR_MM_UM;\n",
              "                int64_t mm = (pu - g > 0 ? pu - g : 0) / SIM_LIDAR_MM_UM;\n"),
    "heading": ("sim_core.h", "    s->theta = sim_heading_from_mdeg(sc->robot_heading_mdeg);\n",
                "    s->theta = sim_heading_from_mdeg(sc->robot_heading_mdeg) + 1u;\n"),
    "yaw": ("sim_core.h", "    s->theta += (uint32_t)(s->w / 100);\n",
            "    s->theta += (uint32_t)(s->w / 100) + 1u;\n"),
    "trig": ("sim_core.h", "    return SIM_Q30 - sim_q30_mul(t2, h) / 2;\n",
             "    return SIM_Q30 - 1 - sim_q30_mul(t2, h) / 2;\n"),
    "width": ("sim_core.h", "                             (int64_t)SIM_ROBOT_WIDTH_MM * 1000 / 2)) {\n",
              "                             0)) {\n"),
}
SEEDS = ("trace-field", "accept-drop", "fixture-byte", "excerpt-gap", "excl-missing", "excl-same", "empty-log",
         "reader", "full-field", "full-exception", "scenario-key")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def build(include, exe):
    """sim_replay.c built against the headers in include; the command line, with the checkout's path left out."""
    cmd = CC + ["-I", include, "-o", exe, REPLAY_C]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0:
        raise listing.Bad("sim_replay does not build against %s: %s" % (include, (p.stderr or p.stdout)[:300]))
    EXE[0] = exe
    return " ".join(c.replace(REPO + os.sep, "") for c in cmd)


def load_inputs():
    commit = listing.git("rev-parse", "--verify", READ_AT + "^{commit}").decode().strip()
    ruled_text = a2_ruled.show(RULED_AT, LISTING).decode("utf-8")
    files, sections, proposed = {}, [], []
    for ln in ruled_text.split("\n"):
        t = ln.split(" ")
        if t[0] == "FILE":
            files[t[1]] = int(dict(x.split("=", 1) for x in t[2:] if "=" in x)["simd_sections"])
        elif t[0] == "SECTION":
            sections.append(t[1])
        elif t[0] == "PROPOSED-EXCLUSION":
            proposed.append(t[1])
    with open(EXCL, "rb") as f:
        excl_bytes = f.read()
    ev = listing.tree(commit, "docs/evidence")
    by_base = {}
    for p, b in listing.tree(commit, "."):
        by_base.setdefault(os.path.basename(p), []).append((p, b))
    cands = [(p, b) for p, b in ev if not p.endswith(CODE)]
    data = listing.blobs([b for _, b in cands])
    holders = [(p, b) for p, b in cands if b"CRASHLAB BEGIN simd" in data[b]]
    manifests = {}
    for d in sorted({"/".join(p.split("/")[:5]) for p, _ in ev if listing.RUN_RE.match(p)}):
        mp = [b for p, b in ev if p == d + "/deploy-manifest.txt"]
        if mp:
            text = listing.blobs([mp[0]])[mp[0]].decode("latin-1")
            manifests[d] = dict(l.split("=", 1) for l in text.split("\n") if "=" in l and " " not in l.split("=", 1)[0])
    return {"commit": commit, "ruled_sha": a2_ruled.sha(ruled_text.encode()), "ruled_files": files,
            "ruled_sections": sections, "ruled_proposed": proposed, "excl_bytes": excl_bytes,
            "excl_lines": [l for l in excl_bytes.decode("utf-8").split("\n") if l and not l.startswith("#")],
            "holders": holders, "data": {p: data[b] for p, b in holders}, "manifests": manifests, "by_base": by_base,
            "fixtures": {}, "body_hook": {}, "revparse": {}}


def fixture_for(inp, path, sc_line, man):
    """(label, bytes) of the fixture whose sha256 is the SCENARIO line's, or (None, None)."""
    fname, want = sc_line.get("file", ""), sc_line.get("sha256", "")
    cands = list(inp["by_base"].get(fname, []))
    if man.get("git_commit"):
        spec = "%s:target/tests/fixtures/%s" % (man["git_commit"], fname)
        if spec not in inp["revparse"]:
            try:
                inp["revparse"][spec] = listing.git("rev-parse", spec).decode().strip()
            except listing.Bad:
                inp["revparse"][spec] = None
        if inp["revparse"][spec]:
            cands.append(("target/tests/fixtures/%s@%s" % (fname, man["git_commit"][:12]), inp["revparse"][spec]))
    for label, cb in cands:
        if cb not in inp["fixtures"]:
            inp["fixtures"][cb] = listing.blobs([cb])[cb]
        if hashlib.sha256(inp["fixtures"][cb]).hexdigest() == want:
            return label, inp["fixtures"][cb]
    return None, None


def refusal(rc, err, inputs):
    """Which entry C refuses, and why, from sim_replay's exit code and stderr (c_trial.py's rule)."""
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


def c_lines(stdout, form, full):
    """C's output reduced as T-15's listing.model_plant reduces the model's (c_trial.py's rule); full keeps TRACE's
    wall_ns, STALL and SUMMARY's stall= and max_lateness_ns=."""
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
    """The recorded side: T-15's A6 set without LAUNCH (sim_replay.c never prints it), or with the timing fields."""
    if not full:
        return [l for l in listing.recorded_plant(body) if not l.startswith("LAUNCH ")]
    keep = ("TRACE", "STALL", "CONTACT", "FAULT", "ACCEPT", "LOG", "SUMMARY", "WRITER")
    return [listing.writer_plain(l) for l in body if l.split(" ", 1)[0] in keep]


def mode_less(lines):
    return [" ".join(t for t in x.split(" ") if not t.startswith("mode=")) for x in lines]


def diff_kind(want, got):
    for i in range(max(len(want), len(got))):
        a = want[i] if i < len(want) else None
        b = got[i] if i < len(got) else None
        if a == b:
            continue
        ka = a.split(" ", 1)[0] if a else "(none)"
        kb = b.split(" ", 1)[0] if b else "(none)"
        detail = "line %d: recorded %r, C %r" % (i + 1, (a or "(none)")[:100], (b or "(none)")[:100])
        if ka == kb == "TRACE":
            fa, fb = a.split(" ")[1:], b.split(" ")[1:]
            fields = [TRACE_FIELDS[j] if j < len(TRACE_FIELDS) else "field%d" % j for j in range(min(len(fa), len(fb)))
                      if fa[j] != fb[j]]
            if len(fa) != len(fb):
                fields.append("length")
            return "diff:TRACE:" + ",".join(fields), detail
        return "diff:%s/%s" % (ka, kb), detail
    return "SAME", ""


def matches(expect, kind):
    if expect.startswith("diff:TRACE:") and kind.startswith("diff:TRACE:"):
        return expect.split(":", 2)[2] in kind.split(":", 2)[2].split(",")
    return expect == kind


def section_kind(inp, sm, path, name, body, rc, probs, man):
    """T-15's section_kind with the model's replay replaced by sim_replay's (same reader and fixture checks first);
    for a section SAME on the A6 set, its FULL and SCENARIO comparisons go to REC."""
    d = listing.describe(body)
    probs = list(probs) + d["problems"]
    if rc != 0:
        probs.append("rc=%s" % rc)
    fx = None
    if "sc" in d:
        label, fx = fixture_for(inp, path, d["sc"], man)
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
    p = subprocess.run([EXE[0], fpath, lpath, wpath, "T"], capture_output=True, text=True, timeout=300,
                       stdin=subprocess.DEVNULL)
    os.remove(fpath)
    if p.returncode != 0:
        return refusal(p.returncode, p.stderr, inputs), "rc=%d %s" % (p.returncode, p.stderr.strip()[:100]), d
    kind, detail = diff_kind(recorded(body, False), c_lines(p.stdout, d["form"], False))
    if kind == "SAME":
        fk, fdetail = diff_kind(recorded(body, True), c_lines(p.stdout, d["form"], True))
        scen = None
        if d["form"] in ("T-03b", "T-07"):
            want = [l for l in body if l.startswith("SCENARIO ")]
            got = [l for l in p.stdout.split("\n") if l.startswith("SCENARIO ")]
            scen = (mode_less(want) == mode_less(got), "recorded %r, C %r" % (want[:1], got[:1]))
        REC["%s#%s" % (path, name)] = (d["form"], fk, fdetail, scen)
    return kind, detail, d


def judge(inp, sm, verbose):
    """T-15's judge (judge_a6), then R357 item 4's FULL and SCENARIO checks on the sections it found SAME."""
    REC.clear()
    fails, line, found = judge_a6(inp, sm, verbose)
    excl = {l.split(" ", 1)[0] for l in inp["excl_lines"]}
    nfull = nscen = 0
    for key in sorted(REC):
        if key in excl:
            continue
        form, fk, fdetail, scen = REC[key]
        want = inp.get("full_exceptions", FULL_EXCEPTIONS).get(key)
        if want is None and fk == "SAME":
            nfull += 1
        elif want is None:
            fails.append("FULL-DIFF %s form=%s %s (%s)" % (key, form, fk, fdetail))
        elif fk != want:
            fails.append("FULL-EXCEPTION %s is %s, expected %s (%s)" % (key, fk, want, fdetail))
        elif verbose:
            print("FULL-EXCEPTION-AS-EXPECTED %s %s (%s)" % (key, fk, fdetail))
        if scen is not None and scen[0]:
            nscen += 1
        elif scen is not None:
            fails.append("SCENARIO-DIFF %s form=%s (%s)" % (key, form, scen[1][:200]))
    for key in sorted(inp.get("full_exceptions", FULL_EXCEPTIONS)):
        if key not in REC or key in excl:
            fails.append("FULL-EXCEPTION %s is not a section SAME on the A6 set" % key)
    m = re.match(r"^IDENTITY=(PASS|FAIL) (folders=\d+ sections=\d+ same=\d+ excluded=\d+)", line)
    line = "IDENTITY=%s %s full=%d scenario=%d" % ("FAIL" if fails else "PASS", m.group(2), nfull, nscen)
    if fails:
        line += " failures=%d" % len(fails)
    if verbose:
        print("FULL: %d sections SAME on the A6 set equal with the timing fields too, %d listed exceptions; "
              "SCENARIO: %d committed-form and T-07-form sections equal without mode=" % (
                  nfull, len(FULL_EXCEPTIONS), nscen))
    return fails, line, found


def judge_a6(inp, sm, verbose):
    fails = []
    excl, excl_mut = {}, {}
    for ln in inp["excl_lines"]:
        m = EXCL_RE.match(ln)
        if not m or m.group(1) in excl:
            fails.append("EXCL-LINE %r: malformed or repeated" % ln[:100])
            continue
        excl[m.group(1)], excl_mut[m.group(1)] = m.group(3), m.group(2)
    found, counts, crossed = {}, {}, 0
    for path, _ in inp["holders"]:
        raw = inp["data"][path]
        if not raw:
            fails.append("EMPTY %s is empty at %s" % (path, READ_AT[:12]))
        lines, prefixed, nums = listing.file_lines(raw)
        secs = listing.simd_sections(lines, nums if prefixed else [])
        counts[path] = len(secs)
        plog = evidence.parse("\n".join(lines) + "\n")
        rm = listing.RUN_RE.match(path)
        man = inp["manifests"].get("/".join(path.split("/")[:5]), {}) if rm else {}
        for name, body, rc, probs in secs:
            key = "%s#%s" % (path, name)
            hook = inp["body_hook"].get(key)
            if hook:
                body = hook(body)
            if key in found:
                fails.append("REPEATED %s found twice" % key)
            kind, detail, d = section_kind(inp, sm, path, name, body, rc, probs, man)
            if d.get("form") != "T-07" and not hook:
                crossed += 1
                ps = plog.sections.get(name)
                if ps is None or ps["lines"] != body or ps["rc"] != rc or ps["ended"] != (rc is not None):
                    fails.append("READER %s: host/evidence.py's parse() gives %s" % (
                        key, "no such section" if ps is None else "lines=%d rc=%s ended=%s, this reader lines=%d rc=%s"
                        % (len(ps["lines"]), ps["rc"], ps["ended"], len(body), rc)))
            found[key] = (kind, detail)
            exp = excl.get(key)
            if exp is None:
                verdict = "SAME" if kind == "SAME" else "FAIL"
                if kind != "SAME":
                    fails.append("NOT-SAME %s %s (%s)" % (key, kind, detail))
            elif kind == "SAME":
                verdict = "FAIL"
                fails.append("EXCLUDED-SAME %s replays SAME (expected %s)" % (key, exp))
            elif not matches(exp, kind):
                verdict = "FAIL"
                fails.append("EXCLUDED-KIND %s is %s, expected %s (%s)" % (key, kind, exp, detail))
            else:
                verdict = "EXCLUDED-AS-EXPECTED"
            if verbose:
                print("SECTION %s form=%s kind=%s expect=%s result=%s%s" % (
                    key, d.get("form", "?"), kind, exp or "SAME", verdict, (" (%s)" % detail) if detail else ""))
    ruled_files, ruled = inp["ruled_files"], set(inp["ruled_sections"])
    for p in sorted(set(ruled_files) | set(counts)):
        if ruled_files.get(p) != counts.get(p):
            fails.append("FILES %s: %s sections found, the listing's FILE line says %s" % (
                p, counts.get(p, "no file:"), ruled_files.get(p, "no FILE line")))
    for k in inp["ruled_sections"]:
        if k not in found:
            fails.append("RULED-MISSING %s" % k)
    for k in found:
        if k not in ruled:
            fails.append("UNRULED %s" % k)
    for k in excl:
        if k not in found:
            fails.append("EXCL-MISSING %s names a section that is not found" % k)
    proposed = set(inp["ruled_proposed"])
    for k in sorted(set(excl) ^ proposed):
        fails.append("EXCL-NOT-RULED %s %s" % (k, "is not a ruled exclusion" if k in excl else "is ruled, not listed"))
    if verbose:
        print("reader cross-check: %d sections (every one not in the T-07 form) compared with host/evidence.py's "
              "parse()" % crossed)
    nfiles = sum(1 for n in counts.values() if n > 0)
    same = sum(1 for k, (kind, _) in found.items() if k not in excl and kind == "SAME")
    nexcl = sum(1 for k, (kind, _) in found.items() if k in excl and kind != "SAME" and matches(excl[k], kind))
    if (nfiles, len(found), len(excl)) != (RULED_FILES, RULED_SECTIONS, RULED_EXCLUDED):
        fails.append("TOTALS files with sections %d, sections %d, exclusions %d; ruled %d, %d, %d" % (
            nfiles, len(found), len(excl), RULED_FILES, RULED_SECTIONS, RULED_EXCLUDED))
    line = "IDENTITY=%s folders=%d sections=%d same=%d excluded=%d" % (
        "PASS" if not fails else "FAIL", nfiles, len(found), same, nexcl)
    if fails:
        line += " failures=%d" % len(fails)
    return fails, line, found


def mutate(name):
    """One compile-time mutant: a copy of target/include under build/t16/mut/<name>/include with the anchor's one
    line replaced, and sim_replay built against it (EXE); returns (file, the build command)."""
    fname, a, b = MUT_ANCHORS[name]
    root = os.path.join(MUT, name)
    if os.path.lexists(root):
        shutil.rmtree(root)
    inc = os.path.join(root, "include")
    shutil.copytree(INCLUDE, inc)
    path = os.path.join(inc, fname)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if text.count(a) != 1:
        raise listing.Bad("mutant %s: its anchor is in %s %d times, not once" % (name, fname, text.count(a)))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.replace(a, b))
    return fname, build(inc, os.path.join(root, "sim_replay"))


def first_key(inp, sm, want, skip=()):
    """The first section of the ruled listing that is not excluded and passes want(key, body), in listing order."""
    excl = {l.split(" ", 1)[0] for l in inp["excl_lines"]}
    bodies = {}
    for path, _ in inp["holders"]:
        lines, prefixed, nums = listing.file_lines(inp["data"][path])
        for name, body, rc, probs in listing.simd_sections(lines, nums if prefixed else []):
            bodies["%s#%s" % (path, name)] = body
    for k in inp["ruled_sections"]:
        if k not in excl and k in bodies and k not in skip and want(k, bodies[k]):
            return k, bodies[k]
    raise listing.Bad("no section for the seed")


def seed(inp, sm, name):
    """Apply one seed to the inputs; returns (expected failure tag, the key or path it must name, a text it must hold:
    the named check's own words)."""
    if name == "trace-field":
        key, _ = first_key(inp, sm, lambda k, b: sum(1 for l in b if l.startswith("TRACE ")) > 1)

        def hook(body):
            out, done = [], False
            for l in body:
                if not done and l.startswith("TRACE 1 "):
                    t = l.split(" ")
                    t[2] = str(int(t[2]) + 1)
                    l, done = " ".join(t), True
                out.append(l)
            return out
        inp["body_hook"][key] = hook
        return "NOT-SAME", key, " diff:TRACE:x_um "
    if name == "accept-drop":
        key, _ = first_key(inp, sm, lambda k, b: any(l.startswith("ACCEPT ") for l in b))

        def hook(body):
            i = next(j for j, l in enumerate(body) if l.startswith("ACCEPT "))
            return body[:i] + body[i + 1:]
        inp["body_hook"][key] = hook
        return "NOT-SAME", key, " diff:"
    if name == "fixture-byte":
        key, body = first_key(inp, sm, lambda k, b: True)
        path = key.split("#", 1)[0]
        man = inp["manifests"].get("/".join(path.split("/")[:5]), {}) if listing.RUN_RE.match(path) else {}
        sc_line = listing.kv(next(l for l in body if l.startswith("SCENARIO ")))
        label, fx = fixture_for(inp, path, sc_line, man)
        for cb, data in list(inp["fixtures"].items()):
            if data is fx:
                inp["fixtures"][cb] = data[:-1] + bytes([data[-1] ^ 1])
        return "NOT-SAME", key, "not found"
    if name == "excerpt-gap":
        key, body = first_key(inp, sm, lambda k, b: not listing.RUN_RE.match(k.split("#", 1)[0]) and len(b) > 4
                              and listing.file_lines(inp["data"][k.split("#", 1)[0]])[1])
        path, sec = key.split("#", 1)
        raw = inp["data"][path].split(b"\n")
        at = next(i for i, l in enumerate(raw) if l.rstrip(b"\r").endswith(b"=== CRASHLAB BEGIN " + sec.encode()))
        inp["data"][path] = b"\n".join(raw[:at + 3] + raw[at + 4:])
        return "NOT-SAME", key, "gap in the excerpt's line numbers"
    if name == "excl-missing":
        key = "docs/evidence/T-02/runs/no-such-run/serial.log#simd"
        inp["excl_lines"] = inp["excl_lines"] + ["%s mutant=none expect=incomplete:unended" % key]
        return "EXCL-MISSING", key, "names a section that is not found"
    if name == "excl-same":
        key, _ = first_key(inp, sm, lambda k, b: True)
        inp["excl_lines"] = inp["excl_lines"] + ["%s mutant=none expect=incomplete:unended" % key]
        return "EXCLUDED-SAME", key, "replays SAME"
    if name == "reader":
        key, body = first_key(inp, sm, lambda k, b: listing.RUN_RE.match(k.split("#", 1)[0])
                              and not any(l.startswith("LAUNCH ") for l in b) and len(b) > 4)
        path, sec = key.split("#", 1)
        raw = inp["data"][path].split(b"\n")
        at = next(i for i, l in enumerate(raw) if l.rstrip(b"\r") == b"=== CRASHLAB BEGIN " + sec.encode())
        inp["data"][path] = b"\n".join(raw[:at + 3] + [b"=== CRASHLAB BEGIN simd.T15seed "] + raw[at + 3:])
        return "READER", key, "host/evidence.py's parse() gives"
    if name == "full-field":   # T-16 (R357 item 4): a field only FULL compares
        key, _ = first_key(inp, sm, lambda k, b: k not in FULL_EXCEPTIONS and any(
            l.startswith("SUMMARY ") and re.search(r" max_lateness_ns=\d+( |$)", l) for l in b))

        def hook(body):
            return [" ".join(("max_lateness_ns=%d" % (int(t.split("=", 1)[1]) + 1)) if t.startswith("max_lateness_ns=")
                             else t for t in l.split(" ")) if l.startswith("SUMMARY ") else l for l in body]
        inp["body_hook"][key] = hook
        return "FULL-DIFF", key, " diff:SUMMARY/SUMMARY "
    if name == "full-exception":   # T-16 (R357 item 4): a listed exception that is not one
        key, _ = first_key(inp, sm, lambda k, b: k not in FULL_EXCEPTIONS)
        inp["full_exceptions"] = dict(FULL_EXCEPTIONS)
        inp["full_exceptions"][key] = "diff:TRACE/STALL"
        return "FULL-EXCEPTION", key, "is SAME, expected diff:TRACE/STALL"
    if name == "scenario-key":   # T-16 (R357 item 4): a SCENARIO value only SCENARIO compares
        key, _ = first_key(inp, sm, lambda k, b: listing.describe(b).get("form") in ("T-03b", "T-07")
                           and any(l.startswith("SCENARIO ") and " brake_mm_s2=" in l for l in b))

        def hook(body):
            return [" ".join(("brake_mm_s2=%d" % (int(t.split("=", 1)[1]) + 1)) if t.startswith("brake_mm_s2=")
                             else t for t in l.split(" ")) if l.startswith("SCENARIO ") else l for l in body]
        inp["body_hook"][key] = hook
        return "SCENARIO-DIFF", key, " (recorded ["
    if name == "empty-log":
        excl = {l.split(" ", 1)[0].split("#", 1)[0] for l in inp["excl_lines"]}
        path = next(p for p, _ in inp["holders"] if listing.RUN_RE.match(p) and p not in excl)
        inp["data"][path] = b""
        return "EMPTY", path, "is empty"
    raise listing.Bad("unknown seed %s" % name)


def fresh(inp):
    out = dict(inp)
    out["data"], out["fixtures"], out["body_hook"] = dict(inp["data"]), dict(inp["fixtures"]), {}
    out.pop("full_exceptions", None)
    out["excl_lines"] = list(inp["excl_lines"])
    return out


def main(argv):
    mode, arg = "main", None
    if len(argv) == 2 and argv[0] in ("--mutant", "--seed"):
        mode, arg = argv[0][2:], argv[1]
        if arg not in (MUTANTS if mode == "mutant" else SEEDS):
            print(__doc__, file=sys.stderr)
            return 2
    elif len(argv) == 1 and argv[0] in ("--mutants", "--seeds"):
        mode = argv[0][2:]
    elif argv:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        if any(k.startswith("GIT_") for k in os.environ):
            raise listing.Bad("a GIT_* variable is set (R43)")
        inp = load_inputs()
        if os.path.lexists(OUT):
            shutil.rmtree(OUT)
        os.makedirs(OUT)
        cmd = build(INCLUDE, os.path.join(OUT, "sim_replay"))
    except (listing.Bad, a2_ruled.Bad, OSError, UnicodeDecodeError, KeyError, ValueError) as e:
        print("identity: refusing: %s" % e)
        return 2
    print("identity: sections read at %s from git's objects; ruled listing %s at %s (sha256 %s)" % (
        inp["commit"], LISTING, RULED_AT[:12], inp["ruled_sha"]))
    print("identity: exclusions docs/evidence/T-15/exclusions.txt (working tree), %d bytes, sha256 %s, %d lines" % (
        len(inp["excl_bytes"]), hashlib.sha256(inp["excl_bytes"]).hexdigest(), len(inp["excl_lines"])))
    for name in sorted(os.listdir(INCLUDE)):
        print("identity: target/include/%s (working tree) sha256 %s" % (name, sha(os.path.join(INCLUDE, name))))
    print("identity: tests/host/sim_replay.c (working tree) sha256 %s" % sha(REPLAY_C))
    print("identity: sim_replay built: %s" % cmd)
    print("identity: %d files hold a simd BEGIN marker" % len(inp["holders"]))
    if mode == "main":
        fails, line, _ = judge(inp, None, True)
        for f in fails:
            print(f)
        print(line)
        return 0 if not fails else 1
    if mode in ("mutant", "mutants"):
        allok = True
        for name in ([arg] if mode == "mutant" else MUTANTS):
            try:
                fname, mcmd = mutate(name)
            except (listing.Bad, OSError) as e:
                print("MUTANT %s: could not be made: %s; UNEXPECTED" % (name, e))
                allok = False
                continue
            s = fresh(inp)
            s["fixtures"] = inp["fixtures"]   # a mutant changes no input: the fixture cache is shared
            fails, line, _ = judge(s, None, False)
            tags = {}
            for f in fails:
                tags[f.split(" ", 1)[0]] = tags.get(f.split(" ", 1)[0], 0) + 1
            want_pass = name == "width"
            ok = (not fails) if want_pass else tags.get("NOT-SAME", 0) > 0
            allok = allok and ok
            print("MUTANT %s: anchor once in %s, replaced; %s; expected %s; got %s, failures by tag %s; %s" % (
                name, fname, mcmd, "IDENTITY=PASS" if want_pass else "a NOT-SAME failure", line.split(" ", 1)[0],
                tags or "{}", "AS-EXPECTED" if ok else "UNEXPECTED"))
            for f in [f for f in fails if f.startswith("NOT-SAME")][:2]:
                print("    first: %s" % f[:200])
            print("    %s" % line)
        if mode == "mutants":
            print("MUTANTS=%s mutants=%d" % ("PASS" if allok else "FAIL", len(MUTANTS)))
        return 0 if allok else 1
    allok = True
    for name in ([arg] if mode == "seed" else SEEDS):
        sm = None
        s = fresh(inp)
        try:
            tag, target, must = seed(s, sm, name)
        except (listing.Bad, StopIteration) as e:
            print("SEED %s: could not be applied: %s; UNEXPECTED" % (name, e))
            allok = False
            continue
        fails, line, _ = judge(s, sm, False)
        hit = [f for f in fails if f.startswith(tag + " ") and target in f and must in f]
        ok = bool(hit) and line.startswith("IDENTITY=FAIL")
        allok = allok and ok
        print("SEED %s: target %s; expected a %s failure naming it and holding %r; %d failure(s), %d of them; %s" % (
            name, target, tag, must.strip(), len(fails), len(hit), "AS-EXPECTED" if ok else "UNEXPECTED"))
        for f in (hit or fails)[:2]:
            print("    %s" % f[:220])
        print("    %s" % line)
    if mode == "seeds":
        print("SEEDS=%s seeds=%d" % ("PASS" if allok else "FAIL", len(SEEDS)))
    return 0 if allok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
