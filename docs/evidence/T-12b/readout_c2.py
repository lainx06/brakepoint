#!/usr/bin/env python3
"""readout_c2.py: throwaway evidence script, not product code, not a checker option (T-12b, NEXT 128 item 1; R403
items 1, 2, 3 and 6; R404; R406 items 1 and 3). It is block C's docs/evidence/T-12b/readout_c.py with block C2's
inputs and rows, and A5 for blocks C and C2 together at its end:
- block C2's copies (docs/evidence/T-12b/copy_runs_c2.py: runs/t12bc2-20261212T033009Z/, runs/build-c2/,
  runs/run-block/9a99aec7...-20261212T033009Z.*), each the index's blob, checked as block C's are, but for the build
  console, which block C2 did not keep (the owner's one command joined the build and the block by &&: the block ran
  only after the build exited 0, R405 item 5);
- the list's rows of block C2: f7-person (its three rows, source target:block-C: block C2 runs it again with its hog
  section, R403 item 2) and qs-f0f2, qs-f1f2 (source target:block-C2); each tied, gated and judged on its own sections
  as block C's (R401 item 2: no run gate), separability by calibration_list.py's Row, both list counts, a_max raw and
  counted (R403 item 3), the F7 row's cycles and hog record;
- A5 for blocks C and C2 together (R403 item 6, R404): block C's cells from its committed readout
  (docs/evidence/T-12b/readout/readout-c.txt, each under the R404 addendum where its line gives that result) but
  f7-person's, which block C2's run replaces (block C printed no hog section, Q-14c-2), and block C2's cells. A5=PASS
  when no cell on a separable row is missed, differs=0 and inconclusive=0 over those cells, quit_after_speed passes K4
  on no separable row, the separable kinds caught over host and target are cruise, person and fault, the counted a_max
  of both blocks is at most k4_a_max_ticks, and both blocks' mutants are the ones their clone-mut built.
Nothing here is published (R187). stdlib only; no network; writes only a temporary folder under build/ (the counts'
re-derived list), removed at the end. Exit 0 on A5=PASS, 1 on A5=FAIL or when a record of the block does not hold,
2 on misuse.
"""
import hashlib
import importlib.util
import os
import re
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
E = "docs/evidence/T-12b"
RUN = "t12bc2-20261212T033009Z"
EXC = E + "/runs/" + RUN + "/serial-excerpt.txt"
RUNTXT = E + "/runs/" + RUN + "/run.txt"
BUILD = E + "/runs/build-c2/build-t12b-c2.txt"
MAN = E + "/runs/build-c2/clone-ref-deploy-manifest.txt"
READOUT_C = E + "/readout/readout-c.txt"
BLK = "9a99aec782b1848d462edb5a60327bb0413b63bff28b29b9f0c3324e4fe2e48a-20261212T033009Z"
RBLOG = E + "/runs/run-block/" + BLK + ".log"
GUARD = E + "/runs/run-block/" + BLK + "-guard.txt"
LIST = E + "/calibration.txt"
HOSTREC = E + "/step13/readout.txt"
HOSTREC2 = E + "/r404/host-rows.txt"
ROWS_C2 = ("f7-person", "qs-f0f2", "qs-f1f2")
FIXDIRS = ("target/tests/fixtures", "target/tests/fixtures-t12b")
MUTANTS = ("quit_after_speed", "standstill")
MARK = "=== CRASHLAB "


def say(line):
    print(line, flush=True)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(*args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0:
        raise SystemExit("readout_c2: git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.stdout


def staged(path):
    """The file's bytes, refused unless it is the blob the index holds for it and not empty."""
    with open(os.path.join(REPO, path), "rb") as f:
        data = f.read()
    if not data or data != git("cat-file", "blob", ":" + path):
        raise SystemExit("readout_c2: not the staged file (or empty): %s" % path)
    return data


def sha(data):
    return hashlib.sha256(data).hexdigest()


def row_text(lines, label):
    """The row's runner, simd and hog sections and the log's DONE line(s), cut from the serial text's lines by their
    markers; a section with no END line ends before the next marker."""
    out = []
    for name in ("runner." + label, "simd." + label, "hog." + label):
        begin = MARK + "BEGIN " + name
        if begin not in lines:
            continue
        i = lines.index(begin)
        out.append(lines[i])
        for line in lines[i + 1:]:
            if line.startswith(MARK + "END %s " % name):
                out.append(line)
                break
            if line.startswith(MARK):
                break
            out.append(line)
    return "\n".join(out + [l for l in lines if l.startswith(MARK + "DONE ")]) + "\n"


def section(lines, name):
    """The lines between a section's BEGIN and END (or the next marker), or None."""
    begin = MARK + "BEGIN " + name
    if begin not in lines:
        return None
    out = []
    for line in lines[lines.index(begin) + 1:]:
        if line.startswith(MARK):
            break
        out.append(line)
    return out


def list_rows(text):
    """[(line number, fields)] of the list's target rows, fields as step13_cal.read_list gives them."""
    out = []
    for n, line in enumerate(text.split("\n"), 1):
        if line and not line.startswith("#"):
            f = tuple(line.split(" ", 9))
            if len(f) == 10 and f[6] == "target" and f[0] in ROWS_C2:
                out.append((n, f))
    return out


def find_fixture(name, digest):
    for d in FIXDIRS:
        p = os.path.join(REPO, d, name)
        if os.path.isfile(p):
            data = open(p, "rb").read()
            if sha(data) == digest:
                return data.decode("utf-8")
    return None


def readout():
    s13 = load("readout_c2_step13", E + "/step13_cal.py")
    cl = load("readout_c2_callist", E + "/calibration_list.py")
    s13.setup()
    s13.M["dirs"] = s13.M["dirs"] + (os.path.join(REPO, "target", "tests", "fixtures-t12b"),)
    cl.TH = cl.thresholds()
    say("RUNGATE not run (R401 item 2): the run gate (D2.1 step 1, host/a6_check.py) knows sim-, lab- and matrix- runs "
        "only (host/a6_check.py:51-70, :119-173) and block C2's run %s is none of them (the runner run directly, no "
        "lab_test), as block C's; each row is tied, gated and judged on its own sections instead" % RUN)
    say("# T-12b block C2 readout and A5 for blocks C and C2, checker-v8-pre (working name; not a tag, not frozen); "
        "engineering output, not "
        "published (R187)")
    say("# script sha256 %s; HEAD %s; the copies are the index's blobs (staged)" % (
        sha(open(os.path.abspath(__file__), "rb").read()), git("rev-parse", "HEAD").decode().strip()))
    data = {p: staged(p) for p in (EXC, RUNTXT, BUILD, MAN, READOUT_C, RBLOG, GUARD, LIST, HOSTREC, HOSTREC2)}
    for p in sorted(data):
        say("# input %s sha256 %s bytes %d" % (p, sha(data[p]), len(data[p])))
    for name in ("checker8/check.py", "checker8/rules.py", "checker8/gates.py", "checker8/doubts.py",
                 "checker8/witness.py", "checker8/evidence_in.py", "checker8/compliance.py", "checker8/thresholds.json",
                 "host/evidence8.py", "host/a6_forms8.py", E + "/step13_cal.py", E + "/calibration_list.py",
                 E + "/r404_cal.py"):
        b = open(os.path.join(REPO, name), "rb").read()
        say("# input %s sha256 %s (the index's blob: %s)" % (name, sha(b), "same" if b == git(
            "cat-file", "blob", ":" + name) else "DIFFERENT"))

    # the records
    run = s13.kv(data[RUNTXT].decode("latin-1"))
    build = data[BUILD].decode("latin-1")
    head = data[EXC].split(b"\n", 1)[0].decode("latin-1")
    m = re.match(r"serial-excerpt of serial\.log sha256=([0-9a-f]{64}) bytes=([0-9]+) lines=([0-9]+):", head)
    man_line = re.search(r"(?m)^file clone_ref_manifest \S+ sha256=([0-9a-f]{64}) ", build)
    checks = [
        ("excerpt_of_serial", bool(m) and m.group(1) == run.get("serial_sha256") and m.group(2) == run.get(
            "serial_bytes")),
        ("run_qemu_rc_0", run.get("qemu_rc") == "0"), ("run_stop_how_guest", run.get("stop_how") == "guest"),
        ("run_done_lines_1", run.get("done_lines") == "1"),
        ("build_record_is_runs", sha(data[BUILD]) == run.get("build_record_sha256")),
        ("build_ok", build.rstrip("\n").split("\n")[-1] == "build_t12b_c2=OK" and "\ntrial=SAME\n" in build),
        ("manifest_is_builds", bool(man_line) and man_line.group(1) == sha(data[MAN])),
        ("block_exit_0", "\nrun-block: block exit=0\n" in data[RBLOG].decode("latin-1")),
        ("guard_pass", data[GUARD].decode("latin-1").startswith("execguard: PASS ")),
    ]
    say("BLOCK %s" % " ".join("%s=%s" % (k, "yes" if v else "NO") for k, v in checks))
    if not all(v for _, v in checks):
        say("A5=FAIL (a record of the block does not hold: %s)" % ",".join(k for k, v in checks if not v))
        return 1

    # R402 item 2: how the two mutants were built, in one line
    mb = re.search(r"(?m)^clone_mut_base=([0-9a-f]{40}) clone_mut_head=([0-9a-f]{40}) clone_mut_commit_adds=(.*?) "
                   r"\(this scratch clone only\)$", build)
    parts, same = [], True
    for b in MUTANTS:
        stamp = re.search(r"(?m)^clone_mut_stamp_%s=src_blob ([0-9a-f]{40}) target/tests/%s\.c ok " % (b, b), build)
        built = re.search(r"(?m)^file mut_bin_%s \S+ sha256=([0-9a-f]{64}) " % b, build)
        image = re.search(r"(?m)^file t12bc2_staged_bin_%s image-t12bc2/stage/bin/%s sha256=([0-9a-f]{64}) " % (b, b),
                          build)
        ok = bool(stamp and built and image and built.group(1) == image.group(1))
        same = same and ok
        parts.append("%s src_blob %s sha256 %s (image t12bc2's: %s)" % (
            b, stamp.group(1)[:12] if stamp else "MISSING", built.group(1)[:12] if built else "MISSING",
            "same" if ok else "DIFFERENT"))
    say("MUTANTS built by the lab's own make target in the scratch clone clone-mut on its one commit %s (parent %s, "
        "the step's commit; adds %s, this scratch clone only, never fetched into the repository), its build stamp "
        "checked (git_commit the clone's commit, mutant=none, nothing modified or untracked, src_blob_mismatches=0); "
        "staged only in image t12bc2: %s (R402 item 2; build-t12b-c2.txt clone_mut_* lines)" % (
            mb.group(2)[:12] if mb else "MISSING", mb.group(1)[:12] if mb else "MISSING",
            mb.group(3) if mb else "MISSING", "; ".join(parts)))

    # the tie and the serial text
    try:
        tied, man = s13.tie(data[RUNTXT].decode("latin-1"), data[MAN].decode("latin-1"), data[BUILD])
    except ValueError as e:
        say("A5=FAIL (the run is not tied to its build: %s)" % e)
        return 1
    added = man.count("\n") - len(data[MAN].decode("latin-1").rstrip("\n").split("\n"))
    say("TIE run=%s repo_head=%s = the manifest's git_commit; build-t12b-c2.txt sha256 = run.txt's "
        "build_record_sha256; "
        "%d staged files the build record names added to the manifest (A8's rule)" % (tied, run["repo_head"], added))
    text = s13.excerpt_text(data[EXC])
    lines = text.split("\n")
    say("boot c2 serial=%s (an excerpt of serial.log sha256=%s bytes=%s lines=%s) excerpt_sha256=%s" % (
        EXC, m.group(1), m.group(2), m.group(3), sha(data[EXC])))

    # the rows
    listed = list_rows(data[LIST].decode("utf-8"))
    order = []
    for _, f in listed:
        if f[0] not in order:
            order.append(f[0])
    judged = {}
    for rid in order:
        res, ex = s13.judge_log(row_text(lines, rid), man, rid, tied)
        gate = "ok" if ex.get("row") is not None else "refused (%s)" % s13.short(res["K1"].get("reason") or "", 160)
        nums = ",".join(str(n) for n, f in listed if f[0] == rid)
        judged[rid] = (res, ex)
        say("ROW %s lines=calibration.txt:%s gate=%s %s TG=%s W=%s" % (
            rid, nums, gate, " ".join("%s=%s" % (k, s13.verdict(res[k])) for k in s13.RULES8),
            s13.tg(ex.get("timing")), s13.wk(ex.get("witness"))))

    # block C's cells, from its committed readout (each under the R404 addendum where its line gives that result)
    ctext = data[READOUT_C].decode("utf-8")
    c_cells = []
    for m in re.finditer(r"(?m)^CAL (\S+) (\S+) expected=\S+ got=\S+ separable=(\S+) result=(\S+)"
                         r"(?: under_R404_addendum: expected=\S+ result=(\S+))? line=calibration\.txt:\d+ ", ctext):
        c_cells.append((m.group(1), m.group(2), m.group(5) or m.group(4), m.group(3)))
    cr = re.search(r"(?m)^R255 target separable_cruise=(\S+) separable_person=(\S+) separable_fault=(\S+) "
                   r"qs_pass_on_separable=(\d+)", ctext)
    ca = re.search(r"(?m)^A_MAX target counted \(R403 item 3\) latest_first_accept=\d+ at \S+ lease=\d+ "
                   r"a_max_measured_counted=(\d+) ", ctext)
    cl5 = re.search(r"(?m)^A5 not judged here: .* mutants_as_built=(yes|NO)$", ctext)
    if len(c_cells) != 21 or not cr or not ca or not cl5:
        raise SystemExit("readout_c2: %s is not block C's readout as committed (cells %d)" % (READOUT_C, len(c_cells)))
    c_kinds = {k for k, v in zip(("cruise", "person", "fault"), cr.groups()[:3]) if v != "none"}
    c_qs = [] if cr.group(4) == "0" else ["(block C: %s)" % cr.group(4)]
    c_amax, c_same = int(ca.group(1)), cl5.group(1) == "yes"
    say("BLOCK_C_CELLS %d from %s (sha256 %s): separable kinds caught %s, qs_pass_on_separable=%s, a_max counted %d, "
        "mutants_as_built=%s" % (len(c_cells), READOUT_C, sha(data[READOUT_C]), ",".join(sorted(c_kinds)) or "none",
                                 cr.group(4), c_amax, cl5.group(1)))

    # the cells
    counts = {"caught": 0, "missed": 0, "inconclusive": 0, "as-expected": 0, "differs": 0}
    counts_add = dict(counts)
    cells = []
    sep_ok, qs_pass, missed_sep = {}, [], []
    under = {(m.group(1), m.group(2)): m.group(3) for m in re.finditer(
        r"(?m)^#   calibration\.txt:\d+ (\S+) (K\d) r=\d+ R_t=\d+ \S+ \(under this addendum: (PASS|FAIL), case \d\)$",
        data[LIST].decode("utf-8"))}
    for n, (rid, rule, exp, ctl, scn, fault, where, sep, src, reason) in listed:
        res, ex = judged[rid]
        if rule in s13.RULES8:
            got, why = s13.verdict(res[rule]), res[rule].get("reason") or ""
        elif rule == "TG":
            t = ex.get("timing")
            got, why = s13.tg(t), "" if t is None else "largest lateness %s" % (t.get("largest_lateness"),)
        else:
            raise SystemExit("readout_c2: an unknown rule %s on %s" % (rule, rid))
        sep_why = ""
        if sep == "readout":
            runner, simd = section(lines, "runner." + rid) or [], section(lines, "simd." + rid) or []
            trace = [l.split() for l in simd if l.startswith("TRACE ")]
            runl = s13.kv("\n".join(l.replace(" ", "\n") for l in runner if l.startswith("RUN ")))
            fx = find_fixture(runl.get("scenario", ""), runl.get("scenario_sha256", ""))
            if fx is None or not trace or any(len(t) != 13 for t in trace):
                sep, sep_why = "-", ("the list's rule reads the 1D TRACE form only (calibration_list.py:166-167)"
                                     if trace else "no TRACE lines")
            else:
                sep, sep_why = cl.Row(simd, runner, cl.fixture(fx.split("\n"))).separable()
        result = s13.classify(exp, got)
        counts[result] += 1
        result_add = s13.classify(under[(rid, rule)], got) if (rid, rule) in under else result
        counts_add[result_add] += 1
        cells.append((rid, rule, result_add, sep))
        if rule == "K4" and sep == "yes":
            kind = sep_why.split(" row", 1)[0]
            if result_add == "caught":
                sep_ok.setdefault(kind, []).append(rid)
            if result_add == "missed":
                missed_sep.append(rid)
            if ctl == "quit-after-speed" and got == "PASS":
                qs_pass.append(rid)
        add = (" under_R404_addendum: expected=%s result=%s" % (under[(rid, rule)], result_add)
               if (rid, rule) in under else "")
        say("CAL %s %s expected=%s got=%s separable=%s result=%s%s line=calibration.txt:%d | %s%s" % (
            rid, rule, exp, got, sep, result, add, n, s13.short(why), (" | separable: " + sep_why) if sep_why else ""))
    target = (counts["caught"], counts["missed"], counts["inconclusive"], counts["as-expected"], counts["differs"],
              sum(counts.values()))
    say("CAL target (as listed) caught=%d missed=%d inconclusive=%d as_expected=%d differs=%d rows=%d" % target)
    target_add = (counts_add["caught"], counts_add["missed"], counts_add["inconclusive"], counts_add["as-expected"],
                  counts_add["differs"], sum(counts_add.values()))
    say("CAL target (under the R404 addendum) caught=%d missed=%d inconclusive=%d as_expected=%d differs=%d rows=%d"
        % target_add)
    r404 = load("readout_c2_r404", E + "/r404_cal.py")
    os.makedirs(os.path.join(REPO, "build"), exist_ok=True)
    with tempfile.TemporaryDirectory(dir=os.path.join(REPO, "build")) as tmp:
        both, _ = r404.counts(data[LIST].decode("utf-8"), tmp)
    for line in both:
        say(line)
    hl = [l for l in data[HOSTREC].decode("utf-8").split("\n") if l.startswith("CAL host caught=")]
    hm = re.fullmatch(r"CAL host caught=(\d+) missed=(\d+) inconclusive=(\d+) as_expected=(\d+) differs=(\d+) "
                      r"rows=(\d+)", hl[0]) if len(hl) == 1 else None
    if hm is None:
        raise SystemExit("readout_c2: %s holds no single CAL host line" % HOSTREC)
    host = tuple(int(x) for x in hm.groups())
    say("CAL host caught=%d missed=%d inconclusive=%d as_expected=%d differs=%d rows=%d (%s, step 13)" % (
        host + (HOSTREC,)))
    hr2 = [l for l in data[HOSTREC2].decode("utf-8").split("\n") if re.match(r"CAL h-qs-f[01]f2 K4 ", l)]
    host2 = [l.split(" ")[1] for l in hr2 if " got=FAIL separable=yes result=caught " in l]
    say("CAL both (as listed, block C2 and step 13) caught=%d missed=%d inconclusive=%d as_expected=%d differs=%d "
        "rows=%d" % tuple(a + b for a, b in zip(target, host)))
    say("CAL both (under the R404 addendum, block C2, step 13 and %s's %d rows) caught=%d missed=%d inconclusive=%d "
        "as_expected=%d differs=%d rows=%d" % ((HOSTREC2, len(hr2)) + tuple(
            a + b + c for a, b, c in zip(target_add, host, (len(host2), 0, 0, 0, len(hr2) - len(host2), len(hr2))))))
    hr = [l for l in data[HOSTREC].decode("utf-8").split("\n") if l.startswith("R255 ")]
    host_kinds = {k for k in ("cruise", "person") if hr and not re.search(r"separable_%s=none\b" % k, hr[0])}
    if host2:
        host_kinds.add("fault")
    say("R255 target separable_cruise=%s separable_person=%s separable_fault=%s qs_pass_on_separable=%d%s" % (
        ",".join(sep_ok.get("cruise", [])) or "none", ",".join(sep_ok.get("person", [])) or "none",
        ",".join(sep_ok.get("fault", [])) or "none", len(qs_pass), (" (%s)" % ",".join(qs_pass)) if qs_pass else ""))
    kinds = host_kinds | {k for k in ("cruise", "person", "fault") if sep_ok.get(k)}
    say("R255 host and target: separable kinds caught %s (the host's cruise and person rows from %s's R255 line; its "
        "fault rows are not separable by R404 item 1; the host's fault rows from %s: %s)" % (
            ",".join(sorted(kinds)) or "none", HOSTREC, HOSTREC2, ",".join(host2) or "none"))

    # a_max
    lease, rule_amax = s13.M["values"]["k3_lease_ticks"], s13.M["values"]["k4_a_max_ticks"]
    firsts, counted = [], []
    for rid in order:
        first = s13.first_accept(section(lines, "simd." + rid) or [])
        runner = section(lines, "runner." + rid) or []
        runl = s13.kv("\n".join(l.replace(" ", "\n") for l in runner if l.startswith("RUN ")))
        fx = find_fixture(runl.get("scenario", ""), runl.get("scenario_sha256", ""))
        delay = int(cl.fixture(fx.split("\n")).get("log_delay_min", "0")) if fx is not None else None
        firsts.append((first, rid))
        counted.append((None if first is None else first - delay if delay else first, rid, delay))
    seen = [f for f in firsts if f[0] is not None]
    top = max(seen)
    measured = top[0] + lease
    cseen = [(c, r) for c, r, _ in counted if c is not None]
    ctop = max(cseen)
    cmeasured = ctop[0] + lease
    say("A_MAX_ROWS first ACCEPT tick per row: %s" % " ".join("%s=%s" % (r, "none" if f is None else f)
                                                             for f, r in firsts))
    say("A_MAX_COUNTED per row, the first ACCEPT tick minus the fixture's log_delay_min when it is above 0 (R403 item "
        "3): %s" % " ".join("%s=%s%s" % (r, "none" if c is None else c, "" if not d else "(-%d)" % d if d is not None
                                          else "(fixture not found: raw)") for c, r, d in counted))
    say("A_MAX target sections=%d with_accept=%d latest_first_accept=%d at %s lease=%d a_max_measured_raw=%d "
        "a_max_rule=%d larger_raw=%d (the host rows': 27, %s)" % (
            len(firsts), len(seen), top[0], top[1], lease, measured, rule_amax, 1 if measured > rule_amax else 0,
            HOSTREC))
    say("A_MAX target counted (R403 item 3) latest_first_accept=%d at %s lease=%d a_max_measured_counted=%d "
        "a_max_rule=%d larger_counted=%d" % (ctop[0], ctop[1], lease, cmeasured, rule_amax,
                                             1 if cmeasured > rule_amax else 0))

    # f7-person's cycles, as found (R396 item 4)
    runner, simd = section(lines, "runner.f7-person") or [], section(lines, "simd.f7-person") or []
    form, late, wl, wo = cl.Row(simd, runner, {}).late()
    summ = next((l for l in simd if l.startswith("SUMMARY ")), "")
    stalls = [l for l in simd if l.startswith("STALL ")]
    hog = next((l for l in runner if l.startswith("HOG ")), "")
    say("F7PERSON cycles from %s lines: %d late (lateness or overrun above %d ns), worst lateness %s ns at tick %s, "
        "worst overrun %s ns at tick %s; %s; SUMMARY max_lateness_ns=%s; the runner's HOG line %s; section "
        "hog.f7-person %s" % (
            form, len(late), cl.LIMIT_NS, wl[0] if wl else "-", wl[1] if wl else "-", wo[0] if wo else "-",
            wo[1] if wo else "-", ", ".join(stalls) or "no STALL line",
            s13.kv("\n".join(summ.split())).get("max_lateness_ns", "none"),
            ("present (go_tick=%s hog=%s)" % (s13.kv("\n".join(hog.split())).get("go_tick"),
                                              s13.kv("\n".join(hog.split())).get("hog"))) if hog else "absent",
            "present" if (MARK + "BEGIN hog.f7-person") in lines else "absent from the serial log"))

    say("A_MAX block C2 counted=%d; block C counted=%s (%s)" % (cmeasured, c_amax, READOUT_C))

    # A5 for blocks C and C2 together (R403 item 6, R404)
    allc = [(rid, rule, res, sep, "C") for rid, rule, res, sep in c_cells if rid not in ROWS_C2] + \
           [(rid, rule, res, sep, "C2") for rid, rule, res, sep in cells]
    tally = {k: sum(1 for c in allc if c[2] == k) for k in ("caught", "missed", "inconclusive", "as-expected",
                                                             "differs")}
    missed_sep_all = ["%s %s (%s)" % (c[0], c[1], c[4]) for c in allc if c[2] == "missed" and c[3] == "yes"]
    qs_all = c_qs + qs_pass
    kinds_all = kinds | c_kinds
    amax_all = max(cmeasured, c_amax)
    say("A5_CELLS blocks C and C2 together: block C's %d cells but f7-person's (%d taken, %s), block C2's %d "
        "(f7-person, qs-f0f2, qs-f1f2): caught=%d missed=%d inconclusive=%d as_expected=%d differs=%d cells=%d" % (
            len(c_cells), sum(1 for c in allc if c[4] == "C"), READOUT_C, len(cells), tally["caught"], tally["missed"],
            tally["inconclusive"], tally["as-expected"], tally["differs"], len(allc)))
    for c in allc:
        if c[2] != "caught" and c[2] != "as-expected":
            say("A5_CELL %s %s result=%s separable=%s block=%s" % (c[0], c[1], c[2], c[3], c[4]))
    reasons = []
    if missed_sep_all:
        reasons.append("missed on separable rows: %s" % ", ".join(missed_sep_all))
    for k in ("differs", "inconclusive"):
        if tally[k]:
            reasons.append("%s=%d" % (k, tally[k]))
    if qs_all:
        reasons.append("quit-after-speed PASSes K4 on separable rows %s (R255)" % ",".join(qs_all))
    for k in ("cruise", "person", "fault"):
        if k not in kinds_all:
            reasons.append("no separable %s row caught" % k)
    if amax_all > rule_amax:
        reasons.append("a_max counted %d > %d" % (amax_all, rule_amax))
    if not (same and c_same):
        reasons.append("a mutant in an image is not the one its clone-mut built")
    say("A5 blocks C and C2 together (R403 items 1, 3 and 6; R404): missed_on_separable=%d differs=%d inconclusive=%d "
        "qs_pass_on_separable=%d separable_kinds_caught=%s a_max_counted=%d (at most %d) mutants_as_built=%s" % (
            len(missed_sep_all), tally["differs"], tally["inconclusive"], len(qs_all), ",".join(sorted(kinds_all)),
            amax_all, rule_amax, "yes" if same and c_same else "NO"))
    say("A5=%s" % ("PASS" if not reasons else "FAIL (%s)" % "; ".join(reasons)))
    return 0 if not reasons else 1


def selftest():
    lines = ["=== CRASHLAB BEGIN runner.a", "RUN x", "=== CRASHLAB END runner.a rc=0", "=== CRASHLAB BEGIN simd.a",
             "SCENARIO y", "=== CRASHLAB END simd.a rc=0", "=== CRASHLAB BEGIN runner.b", "RUN z",
             "=== CRASHLAB END runner.b rc=4", "=== CRASHLAB BEGIN simd.b", "SCENARIO w", "LAUNCH v",
             "=== CRASHLAB BEGIN t12bc_row c", "row=c", "=== CRASHLAB END t12bc_row c rc=0", "=== CRASHLAB DONE rc=0"]
    cases = [
        ("cut-a", row_text(lines, "a"), "\n".join(lines[0:6] + lines[-1:]) + "\n"),
        ("cut-b", row_text(lines, "b"), "\n".join(lines[6:12] + lines[-1:]) + "\n"),
        ("cut-none", row_text(lines, "x"), lines[-1] + "\n"),
        ("section-b", section(lines, "simd.b"), ["SCENARIO w", "LAUNCH v"]),
        ("section-none", section(lines, "simd.x"), None),
        ("list", list_rows("# c\nqs-f0f2 K4 FAIL qs f0.scn none target readout target:block-C2 stated: x y\n"
                           "r1 K4 FAIL qs f0.scn none target readout target:block-C stated: x y\n"
                           "h1 K1 PASS c f.scn none host - s r\n"),
         [(2, ("qs-f0f2", "K4", "FAIL", "qs", "f0.scn", "none", "target", "readout", "target:block-C2",
               "stated: x y"))]),
    ]
    bad = 0
    for name, got, want in cases:
        ok = got == want
        bad += not ok
        say("SELFTEST %s %s" % (name, "ok" if ok else "FAIL got %r" % (got,)))
    say("SELFTEST %d of %d as expected" % (len(cases) - bad, len(cases)))
    return 0 if bad == 0 else 1


def main(argv):
    if any(k.startswith("GIT_") for k in os.environ):
        print("readout_c2: GIT_* variables are set: refused (R43)")
        return 2
    if argv == ["--selftest"]:
        return selftest()
    if argv:
        print("usage: readout_c.py [--selftest]")
        return 2
    return readout()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
