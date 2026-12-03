#!/usr/bin/env python3
"""T-15 plan, Q-P3 (R351 item 5): the listing of every committed simd section at one commit, with a trial replay of
each through TODAY's 1D model (tests/host/sim_model.py as committed, imported read-only). Host only; no QNX.
Plan evidence, not product code and not the card's identity script (that one comes after the plan ruling).

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-15/listing.py [COMMIT]

COMMIT defaults to HEAD; the script names the 40-hex commit it read. Every input comes from git's objects at that
commit (`git ls-tree`, `git cat-file`), never from the working tree (SP-01 stop 2), except tests/host/sim_model.py,
which is imported from the working tree after its bytes are checked equal to the commit's blob.

What it does:
1. Lists every run folder (docs/evidence/<card>/runs/<run>/) and every other blob under docs/evidence holding a
   "=== CRASHLAB BEGIN simd" marker line (after a serial excerpt's line-number prefix "N: " or "N | " is removed).
2. Reads each simd section: its marker pair and rc, its form (T-02: no log_latency_ticks on SCENARIO; T-03a: that key
   but no f4_at_tick; T-03b: f4_at_tick, no LAUNCH line; T-07: a LAUNCH line), its F6/F7/F8 keys, its TRACE ticks,
   SUMMARY's lost and complete, foreign lines, and, in an excerpt, gaps in the line numbers.
3. Finds the section's scenario fixture by the SCENARIO line's sha256 among the commit's blobs with the same base name,
   and (for a run folder with a manifest git_commit) target/tests/fixtures/<file> at that commit.
4. For a run folder, reads deploy-manifest.txt's mutant= and git_commit=, and the paths a mutant patch touches.
5. Trial: replays each section that passes 2 and 3 through today's model (sim_model.run) from the fixture and the
   section's own accept-log lines, and compares the plant lines: LAUNCH; TRACE without wall_ns; CONTACT; FAULT;
   WRITER (witness removed); ACCEPT; LOG; SUMMARY without stall= and max_lateness_ns= (docs/trace-format.md,
   "Determinism claim"; STALL, CYCLE, CLIENT, DENIED and wall times are not compared). WRITER and ACCEPT come from the
   model's own accepted events; LOG and FAULT F2/F3/F8 lines are inputs the replay re-emits (each LOG line is checked
   against the log rule with sim_model.log_done_ok).
Prints one line per file and per section (and a PROPOSED-EXCLUSION line for each section that fails a check of 2 or 3
or whose trial is not SAME), then the counts. Exit 0 when it ran; 1 when an input could not be read;
2 for bad arguments. Writes nothing. Refuses while any GIT_* variable is set (R43)."""

import hashlib
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import src_stamp  # noqa: E402

MARK_BEGIN = re.compile(r"^=== CRASHLAB BEGIN (\S+)$")
MARK_END = re.compile(r"^=== CRASHLAB END (\S+) rc=(-?[0-9]+)$")
SIMD_NAME = re.compile(r"^simd(?:\.[A-Za-z0-9-]{1,24})?$")
PREFIX = re.compile(r"^ *([0-9]+)(?:: | \| )")
SIMD_KINDS = ("SCENARIO", "REPLAY", "LAUNCH", "STALL", "TRACE", "CYCLE", "CONTACT", "WRITER", "CLIENT", "ACCEPT",
              "LOG", "DENIED", "FAULT", "SUMMARY")
RUN_RE = re.compile(r"^docs/evidence/([^/]+)/runs/([^/]+)/(.+)$")
INPUT_FAULTS = ("F2", "F3", "F8")


class Bad(Exception):
    pass


def git(*args, data=None):
    names = src_stamp.git_env_names(os.environ)
    if names:
        raise Bad("GIT_* variables are set (%s); run it with them removed (R43)" % " ".join(names))
    p = subprocess.run([src_stamp.pinned_git()[0], "--no-replace-objects", "-C", REPO] + list(args), input=data,
                       capture_output=True, env=src_stamp.git_run_env(), timeout=600)
    if p.returncode != 0:
        raise Bad("git %s: %s" % (" ".join(args[:3]), p.stderr.decode("utf-8", "replace").strip()))
    return p.stdout


def tree(commit, prefix):
    """[(path, blob)] of every file under prefix at commit."""
    out = []
    for rec in git("ls-tree", "-r", "-z", commit, "--", prefix).split(b"\0"):
        if rec:
            meta, path = rec.split(b"\t", 1)
            if meta.split()[1] == b"blob":
                out.append((path.decode("utf-8", "surrogateescape"), meta.split()[2].decode()))
    return out


def blobs(ids):
    """{blob: bytes} read with one git cat-file --batch."""
    ids = list(dict.fromkeys(ids))
    raw = git("cat-file", "--batch", data="".join(i + "\n" for i in ids).encode())
    out, pos = {}, 0
    for i in ids:
        nl = raw.index(b"\n", pos)
        head = raw[pos:nl].split()
        if len(head) != 3 or head[0].decode() != i:
            raise Bad("cat-file: unexpected header %r" % raw[pos:nl][:80])
        size = int(head[2])
        out[i] = raw[nl + 1:nl + 1 + size]
        pos = nl + 1 + size + 1
    return out


def file_lines(data):
    """(lines, prefixed, numbers): CR removed; an excerpt's line-number prefix removed (numbers keeps them)."""
    lines = [l[:-1] if l.endswith("\r") else l for l in data.decode("latin-1").split("\n")]
    first = next((l for l in lines if "CRASHLAB BEGIN simd" in l), "")
    prefixed = bool(PREFIX.match(first))
    nums = []
    if prefixed:
        out = []
        for l in lines:
            m = PREFIX.match(l)
            nums.append(int(m.group(1)) if m else None)
            out.append(l[m.end():] if m else l)
        lines = out
    return lines, prefixed, nums


def simd_sections(lines, nums):
    """[(name, body, rc|None, problems)] in file order."""
    out, cur = [], None
    for i, l in enumerate(lines):
        mb, me = MARK_BEGIN.match(l), MARK_END.match(l)
        if mb:
            if cur is not None:
                cur[3].append("nested BEGIN %s" % mb.group(1))
                out.append(cur)
                cur = None
            if SIMD_NAME.match(mb.group(1)):
                cur = [mb.group(1), [], None, [], i]
        elif me and cur is not None:
            if me.group(1) != cur[0]:
                cur[3].append("END names %s" % me.group(1))
            cur[2] = int(me.group(2))
            if nums:
                got = [n for n in nums[cur[4]:i + 1]]
                if None in got or got != list(range(got[0], got[0] + len(got))):
                    cur[3].append("gap in the excerpt's line numbers")
            out.append(cur)
            cur = None
        elif cur is not None:
            cur[1].append(l)
    if cur is not None:
        cur[3].append("no END marker")
        out.append(cur)
    names = [s[0] for s in out]
    for s in out:
        if names.count(s[0]) > 1:
            s[3].append("section name repeated in the file")
    return [(s[0], s[1], s[2], s[3]) for s in out]


def kv(line):
    return dict(t.split("=", 1) for t in line.split(" ")[1:] if "=" in t)


def describe(body):
    """The section's facts: form, keys, problems."""
    d = {"problems": []}
    kinds = [l.split(" ", 1)[0] for l in body if l]
    foreign = [l for l in body if l and l.split(" ", 1)[0] not in SIMD_KINDS]
    if foreign:
        d["problems"].append("%d foreign line(s), first %r" % (len(foreign), foreign[0][:60]))
    scen = [l for l in body if l.startswith("SCENARIO ")]
    if len(scen) != 1:
        d["problems"].append("%d SCENARIO lines" % len(scen))
        return d
    sc = kv(scen[0])
    d["sc"] = sc
    d["form"] = ("T-07" if "LAUNCH" in kinds else "T-03b" if "f4_at_tick" in sc else "T-03a" if "log_latency_ticks" in sc
                 else "T-02")
    d["mode"] = sc.get("mode", "?")
    d["contract"] = sc.get("contract_version", "-")
    d["faults_declared"] = [f for f, k in (("F6", "f6_at_tick"), ("F7", "f7_at_tick"), ("F8", "f8_at_tick")) if k in sc]
    d["fault_lines"] = sorted({l.split()[2] for l in body if l.startswith("FAULT ") and len(l.split()) > 2})
    try:
        n = int(sc.get("ticks_total", "-1"))
    except ValueError:
        n = -1
    ticks = [l.split(" ")[1] for l in body if l.startswith("TRACE ")]
    if n < 1 or ticks != [str(k) for k in range(n + 1)]:
        d["problems"].append("TRACE is not 0 .. ticks_total once each")
    summ = [l for l in body if l.startswith("SUMMARY ")]
    if len(summ) != 1:
        d["problems"].append("%d SUMMARY lines" % len(summ))
    else:
        s = kv(summ[0])
        if s.get("complete") != "1" or s.get("lost") != "0":
            d["problems"].append("SUMMARY complete=%s lost=%s" % (s.get("complete"), s.get("lost")))
        d["contact"] = s.get("contact")
    d["inputs"] = sum(1 for l in body if is_input(l))
    return d


def is_input(l):
    return l.startswith(("WRITER ", "ACCEPT ", "LOG ")) or (l.startswith("FAULT ") and l.split()[2] in INPUT_FAULTS)


def writer_plain(l):
    t = l.split(" ")
    return " ".join(t[:3]) if t[0] == "WRITER" and t[2] == "open" else l


def summary_cmp(l):
    return " ".join(t for t in l.split(" ") if not t.startswith(("stall=", "max_lateness_ns=")))


def recorded_plant(body):
    out = []
    for l in body:
        k = l.split(" ", 1)[0]
        if k == "TRACE":
            out.append(l.rsplit(" ", 1)[0])
        elif k in ("LAUNCH", "CONTACT", "FAULT", "ACCEPT", "LOG"):
            out.append(l)
        elif k == "WRITER":
            out.append(writer_plain(l))
        elif k == "SUMMARY":
            out.append(summary_cmp(l))
    return out


def model_plant(sim_model, sc, form, body):
    """The plant lines today's model gives for this section (same order as the recorded ones)."""
    inputs = [writer_plain(l) for l in body if is_input(l)]
    entries = []
    for l in inputs:
        t = l.split(" ")
        if t[0] == "WRITER":
            entries.append((int(t[1]), t[2]))
        elif t[0] == "ACCEPT":
            entries.append((int(t[1]), "accept", int(t[2]), int(t[3])))
        elif t[0] == "LOG" and not sim_model.log_done_ok(sc, int(t[1]), t[3], None if t[4] == "none" else int(t[4])):
            raise Bad("LOG line breaks the log rule: %s" % l)
    r = sim_model.run(sc, entries)
    ev = iter(sim_model.log_text(r.events).splitlines())
    faults = {}
    if form != "T-02":
        for k, line in sim_model.scenario_faults(sc):
            faults.setdefault(k, []).append(line)
    by_tick = {}
    for l in inputs:
        by_tick.setdefault(int(l.split(" ")[1]), []).append(next(ev) if l.startswith(("WRITER ", "ACCEPT ")) else l)
    out = [sim_model.launch_line(sc)] if form == "T-07" else []
    for row in r.rows:
        k = row[0]
        out.append("TRACE " + " ".join(str(f) for f in row))
        if r.contact == k:
            out.append("CONTACT %d %d %d" % (k, row[1], sc["person_x_mm"] * 1000))
        out += faults.get(k, []) + by_tick.get(k, [])
    n_acc = sum(1 for l in inputs if l.startswith("ACCEPT "))
    n_wr = sum(1 for l in inputs if l.startswith("WRITER "))
    n_log = sum(1 for l in inputs if l.startswith("LOG "))
    n_fault = sum(len(v) for v in faults.values()) + sum(1 for l in inputs if l.startswith("FAULT "))
    c = "none" if r.contact is None else str(r.contact)
    t = sc["ticks_total"]
    if form == "T-02":
        out.append("SUMMARY ticks=%d trace=%d accept=%d writer=%d contact=%s lost=0 complete=1" % (t, t + 1, n_acc,
                                                                                                n_wr, c))
    else:
        out.append("SUMMARY ticks=%d trace=%d accept=%d writer=%d log=%d fault=%d contact=%s lost=0 complete=1" % (
            t, t + 1, n_acc, n_wr, n_log, n_fault, c))
    return out


def first_diff(a, b):
    for i in range(max(len(a), len(b))):
        x = a[i] if i < len(a) else "(none)"
        y = b[i] if i < len(b) else "(none)"
        if x != y:
            return "line %d: recorded %r, model %r" % (i + 1, x[:90], y[:90])
    return ""


def main(argv):
    if len(argv) > 1:
        print("usage: listing.py [COMMIT]")
        return 2
    try:
        commit = git("rev-parse", "--verify", (argv[0] if argv else "HEAD") + "^{commit}").decode().strip()
        model_blob = git("rev-parse", "%s:tests/host/sim_model.py" % commit).decode().strip()
        with open(os.path.join(REPO, "tests", "host", "sim_model.py"), "rb") as f:
            wt = f.read()
        if hashlib.sha1(b"blob %d\0" % len(wt) + wt).hexdigest() != model_blob:
            raise Bad("tests/host/sim_model.py in the working tree differs from %s's blob" % commit[:12])
        import sim_model  # noqa: E402
        ev = tree(commit, "docs/evidence")
        allfiles = tree(commit, ".")
        by_base = {}
        for p, b in allfiles:
            by_base.setdefault(os.path.basename(p), []).append((p, b))
        run_dirs = sorted({"/".join(p.split("/")[:5]) for p, _ in ev if RUN_RE.match(p)})
        candidates = [(p, b) for p, b in ev if not p.endswith((".py", ".sh", ".md", ".diff", ".c", ".patch"))]
        data = blobs([b for _, b in candidates])
        holders = [(p, b) for p, b in candidates if b"CRASHLAB BEGIN simd" in data[b]]
        code = [(p, b) for p, b in ev if p.endswith((".py", ".sh", ".md", ".diff", ".c", ".patch"))]
        code_data = blobs([b for _, b in code])
        code_holders = [p for p, b in code if b"CRASHLAB BEGIN simd" in code_data[b]]
        manifests = {}
        for d in run_dirs:
            mp = [(p, b) for p, b in ev if p == d + "/deploy-manifest.txt"]
            if mp:
                text = blobs([mp[0][1]])[mp[0][1]].decode("latin-1")
                m = dict(l.split("=", 1) for l in text.split("\n") if "=" in l and " " not in l.split("=", 1)[0])
                manifests[d] = m
    except (Bad, src_stamp.Refused) as e:
        print("listing: %s" % e)
        return 1
    print("listing: commit %s" % commit)
    print("listing: run folders (docs/evidence/*/runs/*/, from git's tree): %d" % len(run_dirs))
    print("listing: blobs under docs/evidence holding a simd BEGIN marker: %d data files, %d code or document files "
          "(not records, not read: %s)" % (len(holders), len(code_holders), ", ".join(code_holders)))
    fixture_sha = {}
    totals, per_card, per_form, results = {}, {}, {}, {}
    for d in run_dirs:
        has = [p for p, _ in holders if p.startswith(d + "/")]
        m = manifests.get(d, {})
        touched = "-"
        if m.get("mutant_patch_blob", "none") not in ("none", ""):
            try:
                patch = blobs([m["mutant_patch_blob"]])[m["mutant_patch_blob"]].decode("latin-1")
                touched = ",".join(sorted(set(re.findall(r"(?m)^\+\+\+ b/(\S+)", patch)))) or "(no +++ line)"
            except Bad as e:
                touched = "(patch blob not readable: %s)" % str(e)[:60]
        print("RUNDIR %s simd_files=%d mutant=%s patch_touches=%s git_commit=%s" % (
            d, len(has), m.get("mutant", "(no manifest)"), touched, m.get("git_commit", "-")[:12]))
    for path, blob in holders:
        lines, prefixed, nums = file_lines(data[blob])
        rm = RUN_RE.match(path)
        kind = "run" if rm else "record"
        rundir = "/".join(path.split("/")[:5]) if rm else os.path.dirname(path)
        card = path.split("/")[2]
        man = manifests.get(rundir, {})
        secs = simd_sections(lines, nums if prefixed else [])
        print("FILE %s kind=%s excerpt=%s simd_sections=%d mutant=%s" % (path, kind, "yes" if prefixed else "no",
                                                                        len(secs), man.get("mutant", "-")))
        for name, body, rc, probs in secs:
            d = describe(body)
            probs = probs + d["problems"]
            if rc != 0:
                probs.append("rc=%s" % rc)
            fx = "-"
            if "sc" in d:
                fname, want = d["sc"].get("file", ""), d["sc"].get("sha256", "")
                cands = list(by_base.get(fname, []))
                if man.get("git_commit"):
                    try:
                        cb = git("rev-parse", "%s:target/tests/fixtures/%s" % (man["git_commit"], fname)).decode().strip()
                        cands.append(("%s@%s" % ("target/tests/fixtures/" + fname, man["git_commit"][:12]), cb))
                    except Bad:
                        pass
                hit = None
                for cp, cb in cands:
                    if cb not in fixture_sha:
                        fixture_sha[cb] = blobs([cb])[cb]
                    if hashlib.sha256(fixture_sha[cb]).hexdigest() == want:
                        hit = (cp, cb)
                        break
                fx = hit[0] if hit else "NOT-FOUND"
                if not hit:
                    probs.append("fixture %s sha256 %s not found" % (fname, want[:12]))
            trial = "not-run"
            if not probs:
                try:
                    sc = sim_model.parse_scenario(fixture_sha[hit[1]].decode("ascii"))
                    got = model_plant(sim_model, sc, d["form"], body)
                    want_l = recorded_plant(body)
                    trial = "SAME" if got == want_l else "DIFF (%s)" % first_diff(want_l, got)
                except (Bad, AssertionError, KeyError, ValueError) as e:
                    trial = "MODEL-REFUSED (%s: %s)" % (type(e).__name__, str(e)[:100])
            key = "%s#%s" % (path, name)
            results[key] = trial
            form = d.get("form", "?")
            tag = "%s%s" % (form, "".join("+" + f for f in d.get("faults_declared", [])))
            print("SECTION %s form=%s mode=%s contract=%s mutant=%s fault_lines=%s inputs=%s contact=%s fixture=%s "
                  "problems=%s trial=%s" % (key, form, d.get("mode", "?"), d.get("contract", "?"), man.get("mutant", "-"),
                                ",".join(d.get("fault_lines", [])) or "none", d.get("inputs", "?"), d.get("contact", "?"),
                                fx, "; ".join(probs) or "none", trial))
            if probs or not trial.startswith("SAME"):
                print("PROPOSED-EXCLUSION %s mutant=%s reason=%s" % (
                    key, man.get("mutant", "-"), "; ".join(probs) if probs else trial))
            group = "runs" if kind == "run" else "records"
            totals[group] = totals.get(group, 0) + 1
            per_card[(group, card)] = per_card.get((group, card), 0) + 1
            per_form[(group, tag)] = per_form.get((group, tag), 0) + 1
            res = trial.split(" ", 1)[0] if not probs else "STATIC-EXCLUDED"
            mut = "mutant" if man.get("mutant", "none") not in ("none", "") else "no-mutant"
            per_form[(group, "result:" + res)] = per_form.get((group, "result:" + res), 0) + 1
            per_form[(group, "result:%s:%s" % (mut, res))] = per_form.get((group, "result:%s:%s" % (mut, res)), 0) + 1
    for g in ("runs", "records"):
        print("COUNT %s sections=%d" % (g, totals.get(g, 0)))
        for (gg, c), n in sorted(per_card.items()):
            if gg == g:
                print("COUNT %s card=%s sections=%d" % (g, c, n))
        for (gg, f), n in sorted(per_form.items()):
            if gg == g:
                print("COUNT %s %s=%d" % (g, f if f.startswith("result:") else "form " + f, n))
    print("listing: done")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
