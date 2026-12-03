#!/usr/bin/env python3
"""T-15 A6 (R351 item 5; R354 items 1, 3 and 6; plan.md sections 3.3 and 6.2): every committed simd section at 2ac2596
replays through the 2D model in 1D mode, except the 99 ruled exclusions, each of which must fail in its expected way.

    python3 -I -B docs/evidence/T-15/identity.py [--mutant NAME | --mutants | --seed NAME | --seeds]

Inputs:
  sections   every blob under docs/evidence at 2ac2596 (READ_AT) holding a simd BEGIN marker, but code and document
             files (.py .sh .md .diff .c .patch), read from git's objects, never the working tree (listing.py's rule);
  listing    docs/evidence/T-15/listing.txt at cd4a60b (RULED_AT; R354 item 1): its FILE lines (each file and its
             number of sections) and SECTION keys are what must be found; its PROPOSED-EXCLUSION keys are the ruled
             exclusions (R354 item 3: as listed, nothing excluded later);
  exclusions docs/evidence/T-15/exclusions.txt (working tree; written by exclusions_make.py): one line per section,
             "<path>#<section> mutant=<m> expect=<kind>";
  model      tests/host/sim_model.py from the working tree, loaded afresh for each run (a mutant changes the loaded
             module, never the file).
Per section:
  reader   listing.py's reader (marker pairs, rc, CR removed, an excerpt's "N: " or "N | " prefix removed with its
           numbers checked consecutive) and describe() (one SCENARIO; TRACE 0 .. ticks_total once each; one SUMMARY
           with complete=1 lost=0; no foreign line). For a section not in the T-07 form, host/evidence.py's parse() of
           the same text must give the same lines, rc and end (READER failure: a reader that disagrees fails closed);
  fixture  the scenario file whose sha256 is the SCENARIO line's, among the commit's blobs of that base name or at the
           run's manifest commit (listing.py's rule);
  replay   listing.model_plant() through the model (1D: the fixture's keys only, parse_scenario) against
           listing.recorded_plant(): LAUNCH; TRACE without wall_ns; CONTACT; FAULT; WRITER (witness removed); ACCEPT;
           LOG; SUMMARY without stall= and max_lateness_ns= (R354 item 6). STALL, CYCLE, CLIENT, DENIED and SCENARIO
           are not compared;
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

--mutant NAME (plan.md section 6.2), a change to the loaded model whose code is counted when it runs: brake (dv_brk
+ 100 um/s per tick), lease (LEASE_TICKS 11), range (ranges rounded down: ceil_div floors), heading (theta_0 one unit
more), yaw (the heading one unit more each tick), each expected to give a NOT-SAME failure; width (H = 0) expected to
give IDENTITY=PASS. --mutants runs the six, one MUTANT line each, then MUTANTS=PASS when each came out as expected.
--seed NAME, a change of one input after it is read, expected to be caught by the named check: trace-field (one TRACE
field: NOT-SAME), accept-drop (one ACCEPT line dropped: NOT-SAME), fixture-byte (one fixture byte: NOT-SAME by the
fixture check), excerpt-gap (one excerpt line removed: NOT-SAME by the reader's number check), excl-missing (an
exclusion naming a missing section: EXCL-MISSING), excl-same (an exclusion naming a section that replays SAME:
EXCLUDED-SAME), empty-log (a run's serial log emptied: EMPTY), and, added to plan.md's seven, reader (a BEGIN line
with a trailing space inside a run's section: host/evidence.py's parse() reads it as a marker, listing.py's reader as a
line, so the READER check is seen failing). --seeds runs the eight, one SEED line each, then SEEDS=PASS when each was
caught by its check.
Exit 0 PASS, 1 FAIL, 2 bad input or an input that could not be read. Writes nothing. Refuses while a GIT_* variable
is set (R43)."""

import hashlib
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import a2_ruled  # noqa: E402
import listing  # noqa: E402  (puts host/ and tests/host/ on sys.path)
import evidence  # noqa: E402  (host/evidence.py)

READ_AT = "2ac2596612b6e98448ea8f9ab1818f3e82420b40"
RULED_AT = a2_ruled.RULED_AT
LISTING = "docs/evidence/T-15/listing.txt"
EXCL = os.path.join(HERE, "exclusions.txt")
MODEL = os.path.join(a2_ruled.REPO, "tests", "host", "sim_model.py")
RULED_FILES, RULED_SECTIONS, RULED_EXCLUDED = 142, 1293, 99
TRACE_FIELDS = ("tick", "x_um", "v_um_s", "cmd_mm_s", "state", "range_true_mm", "range_rep_mm", "rep_tick",
                "rep_valid", "person", "contact")
EXCL_RE = re.compile(r"^(\S+#\S+) mutant=(\S+) expect=(\S+)$")
CODE = (".py", ".sh", ".md", ".diff", ".c", ".patch")
MUTANTS = ("brake", "lease", "range", "heading", "yaw", "width")
SEEDS = ("trace-field", "accept-drop", "fixture-byte", "excerpt-gap", "excl-missing", "excl-same", "empty-log",
         "reader")


def load_model():
    spec = importlib.util.spec_from_file_location("sim_model", MODEL)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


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


def refused_kind(sm, sc, body):
    """Which entry the model refuses, and why: replays the section's WRITER and ACCEPT lines as sim_model.run does."""
    entries = []
    for l in body:
        if not listing.is_input(l):
            continue
        t = listing.writer_plain(l).split(" ")
        if t[0] == "WRITER":
            entries.append((int(t[1]), t[2]))
        elif t[0] == "ACCEPT":
            entries.append((int(t[1]), "accept", int(t[2]), int(t[3])))
    r, i = sm.Run(sc), 0
    while True:
        while i < len(entries) and entries[i][0] == r.tick:
            e = entries[i][1:]
            if not r.apply(e):
                return ("refused:accept:" + r.m.reason(*e[1:])) if e[0] == "accept" else "refused:" + e[0]
            i += 1
        if r.tick == sc["ticks_total"]:
            break
        r.step()
    return "refused:other"


def diff_kind(want, got):
    for i in range(max(len(want), len(got))):
        a = want[i] if i < len(want) else None
        b = got[i] if i < len(got) else None
        if a == b:
            continue
        ka = a.split(" ", 1)[0] if a else "(none)"
        kb = b.split(" ", 1)[0] if b else "(none)"
        detail = "line %d: recorded %r, model %r" % (i + 1, (a or "(none)")[:100], (b or "(none)")[:100])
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
    sc = sm.parse_scenario(fx.decode("ascii"))
    try:
        got = listing.model_plant(sm, sc, d["form"], body)
    except AssertionError as e:
        return refused_kind(sm, sc, body), "%s: %s" % (type(e).__name__, str(e)[:100]), d
    except listing.Bad as e:
        return ("refused:log" if "LOG line breaks the log rule" in str(e) else "refused:other"), str(e)[:100], d
    except (KeyError, ValueError) as e:
        return "refused:other", "%s: %s" % (type(e).__name__, str(e)[:100]), d
    kind, detail = diff_kind(listing.recorded_plant(body), got)
    return kind, detail, d


def judge(inp, sm, verbose):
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


def mutate(sm, name):
    """Apply one mutant to the loaded model; returns a list whose length counts the runs of the changed code."""
    ran = []
    if name == "brake":
        assert hasattr(sm, "next_velocity")
        f = sm.next_velocity

        def g(v, t, a, b):
            ran.append(1)
            return f(v, t, a, b + 100)
        sm.next_velocity = g
    elif name == "lease":
        assert hasattr(sm, "LEASE_TICKS") and hasattr(sm.Motor, "lease")
        sm.LEASE_TICKS = 11
        f = sm.Motor.lease

        def g(self, tick):
            ran.append(1)
            return f(self, tick)
        sm.Motor.lease = g
    elif name == "range":
        assert hasattr(sm, "ceil_div")

        def g(a, b):
            ran.append(1)
            return a // b
        sm.ceil_div = g
    elif name == "heading":
        assert hasattr(sm, "heading_from_mdeg")
        f = sm.heading_from_mdeg

        def g(mdeg):
            ran.append(1)
            return (f(mdeg) + 1) % sm.TURN
        sm.heading_from_mdeg = g
    elif name == "yaw":
        assert hasattr(sm, "next_heading")
        f = sm.next_heading

        def g(theta, w):
            ran.append(1)
            return (f(theta, w) + 1) % sm.TURN
        sm.next_heading = g
    elif name == "width":
        assert hasattr(sm, "ROBOT_HALF_UM") and hasattr(sm, "person_meets")
        sm.ROBOT_HALF_UM = 0
        f = sm.person_meets

        def g(a, b, r, half=None):
            ran.append(1)
            return f(a, b, r, half)
        sm.person_meets = g
    return ran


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
    if name == "empty-log":
        excl = {l.split(" ", 1)[0].split("#", 1)[0] for l in inp["excl_lines"]}
        path = next(p for p, _ in inp["holders"] if listing.RUN_RE.match(p) and p not in excl)
        inp["data"][path] = b""
        return "EMPTY", path, "is empty"
    raise listing.Bad("unknown seed %s" % name)


def fresh(inp):
    out = dict(inp)
    out["data"], out["fixtures"], out["body_hook"] = dict(inp["data"]), dict(inp["fixtures"]), {}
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
        inp = load_inputs()
        with open(MODEL, "rb") as f:
            model_bytes = f.read()
    except (listing.Bad, a2_ruled.Bad, OSError, UnicodeDecodeError, KeyError, ValueError) as e:
        print("identity: refusing: %s" % e)
        return 2
    print("identity: sections read at %s from git's objects; ruled listing %s at %s (sha256 %s)" % (
        inp["commit"], LISTING, RULED_AT[:12], inp["ruled_sha"]))
    print("identity: exclusions docs/evidence/T-15/exclusions.txt (working tree), %d bytes, sha256 %s, %d lines" % (
        len(inp["excl_bytes"]), hashlib.sha256(inp["excl_bytes"]).hexdigest(), len(inp["excl_lines"])))
    print("identity: model tests/host/sim_model.py (working tree), %d bytes, sha256 %s" % (
        len(model_bytes), hashlib.sha256(model_bytes).hexdigest()))
    print("identity: %d files hold a simd BEGIN marker" % len(inp["holders"]))
    if mode == "main":
        fails, line, _ = judge(inp, load_model(), True)
        for f in fails:
            print(f)
        print(line)
        return 0 if not fails else 1
    if mode in ("mutant", "mutants"):
        allok = True
        for name in ([arg] if mode == "mutant" else MUTANTS):
            sm = load_model()
            ran = mutate(sm, name)
            s = fresh(inp)
            s["fixtures"] = inp["fixtures"]   # a mutant changes no input: the fixture cache is shared
            fails, line, _ = judge(s, sm, False)
            tags = {}
            for f in fails:
                tags[f.split(" ", 1)[0]] = tags.get(f.split(" ", 1)[0], 0) + 1
            want_pass = name == "width"
            ok = len(ran) > 0 and ((not fails) if want_pass else tags.get("NOT-SAME", 0) > 0)
            allok = allok and ok
            print("MUTANT %s: changed code ran %d times; expected %s; got %s, failures by tag %s; %s" % (
                name, len(ran), "IDENTITY=PASS" if want_pass else "a NOT-SAME failure", line.split(" ", 1)[0],
                tags or "{}", "AS-EXPECTED" if ok else "UNEXPECTED"))
            for f in [f for f in fails if f.startswith("NOT-SAME")][:2]:
                print("    first: %s" % f[:200])
            print("    %s" % line)
        if mode == "mutants":
            print("MUTANTS=%s mutants=%d" % ("PASS" if allok else "FAIL", len(MUTANTS)))
        return 0 if allok else 1
    allok = True
    for name in ([arg] if mode == "seed" else SEEDS):
        sm = load_model()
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
