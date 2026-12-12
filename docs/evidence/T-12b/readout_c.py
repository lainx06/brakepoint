#!/usr/bin/env python3
"""readout_c.py: throwaway evidence script, not product code, not a checker option (T-12b plan step 14, plan.md:425-436;
NEXT 125 item 2; R401 item 2; R402 items 2 and 3; card A5; R255 condition 1; R385 item 6).

Block C's readout, per section, from the committed copies only (docs/evidence/T-12b/runs/, made by copy_runs_c.py and
checked by its --check): each copy must be the blob the index holds for it (staged; after the commit, HEAD's) and not
empty. checker-v8-pre (checker8/ of this repository) judges each block C row of the calibration list
(docs/evidence/T-12b/calibration.txt, `where` = target) as docs/evidence/T-12b/step13_cal.py judges an excerpt
(its functions, unchanged): the run is tied to its build (A8's tie, step13_cal.tie: run.txt's repo_head is the
manifest's git_commit, the build record's sha256 is run.txt's build_record_sha256, the staged files the build record
names are added to the manifest), then checker8/check.py's gate_row (step 2) and judge_row (steps 3-7) with
host/a6_forms8.py's ancestry answer. The run gate (D2.1 step 1) is not run: the first line says why (R401 item 2).
Each row is judged on its own text: its runner and simd sections (and a hog section, when the serial log has one) and
the log's DONE line, cut from the serial text by their markers; a section with no END line is kept up to the line
before the next marker (c7-cut's simd section: the block ended simd on purpose, Q-C2 (a)), and that row's gate refuses
it (R401 item 2). target/tests/fixtures-t12b/ is added to the folders gate_row reads fixtures from (its
fixtures_dirs parameter), as step13_cal.py adds T-07's; checker8 is not changed.
Lines: the run gate line; the records' checks (BLOCK); how the two mutants were built, in one line (MUTANTS, R402 item
2); the tie (TIE); `boot c`; per row its calibration lines (R402 item 3), its gate and every rule's verdict (ROW); per
listed (row, rule) `CAL <id> <rule> expected=<v> got=<v> separable=<s> result=<r> line=calibration.txt:<n> | <reason>`
(results as step13_cal.py names them: caught, missed, inconclusive, as-expected, differs); `separable` for the rows the
list marks `readout` is the list's own rule (docs/evidence/T-12b/calibration_list.py's Row.separable, 1D only), else
the list's value; the counts for the target rows, the host rows (step 13's committed readout line, read from its blob)
and both; R255's line; a_max re-measured on block C's live sections (T-12's derivation, step13_cal.py's), with each
row's first ACCEPT tick (A_MAX_ROWS); F7PERSON:
the f7-person row's cycles as simd recorded them (R396 item 4: reported as found); last `A5=PASS|FAIL (<reasons>)`:
PASS when every target cell is as-expected or caught, no qs row PASSes K4 on a separable row, R255's three separable
kinds exist (host and target together) and a_max is not larger than k4_a_max_ticks. Nothing here is published (R187).
Since R403 and R404 (NEXT 127 item 1): only the list's rows whose source is target:block-C are block C's (block C2's
rows are target:block-C2); each CAL line also gives the result under the R404 addendum where the addendum changes the
expected verdict (qs-f2, qs-f3: PASS by case 3), the listed result kept beside it, and the target counts are printed
both ways; the list's two counts follow, labelled (R404 item 2, docs/evidence/T-12b/r404_cal.py's counts()); R255's
host fault kind comes from the R404 host rows' record (docs/evidence/T-12b/r404/host-rows.txt), not from step 13's
R255 line, whose fault rows R404 item 1 re-classified; a_max is printed raw and counted (R403 item 3: a row whose
fixture declares log_delay_min = N > 0 counts its first ACCEPT tick minus N, N read from the fixture); and A5 is not
judged here (R403 item 6: blocks C and C2 together, after C2's readout): the last line says so and states block C's
part under R403 items 1 and 3.
stdlib only; no network; writes only a temporary folder under build/ (the counts' re-derived list), removed at the
end. Exit 0 when the readout ran to its end, 1 when a record of the block does not hold, 2 on misuse.
Usage (repository root): python3 -I -B docs/evidence/T-12b/readout_c.py > docs/evidence/T-12b/readout/readout-c.txt
                         python3 -I -B docs/evidence/T-12b/readout_c.py --selftest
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
RUN = "t12bc-20261211T230743Z"
EXC = E + "/runs/" + RUN + "/serial-excerpt.txt"
RUNTXT = E + "/runs/" + RUN + "/run.txt"
BUILD = E + "/runs/build-c/build-t12b-c.txt"
MAN = E + "/runs/build-c/clone-ref-deploy-manifest.txt"
CONSOLE = E + "/runs/build-c/build-t12b-c-console.txt"
BLK = "903501c554b9361065adcbe0dfd35a629447d3dc390e97f64414b81b0e9ba1b4-20261211T230743Z"
RBLOG = E + "/runs/run-block/" + BLK + ".log"
GUARD = E + "/runs/run-block/" + BLK + "-guard.txt"
LIST = E + "/calibration.txt"
HOSTREC = E + "/step13/readout.txt"
HOSTREC2 = E + "/r404/host-rows.txt"
BLOCK = "target:block-C"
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
        raise SystemExit("readout_c: git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.stdout


def staged(path):
    """The file's bytes, refused unless it is the blob the index holds for it and not empty."""
    with open(os.path.join(REPO, path), "rb") as f:
        data = f.read()
    if not data or data != git("cat-file", "blob", ":" + path):
        raise SystemExit("readout_c: not the staged file (or empty): %s" % path)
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
            if len(f) == 10 and f[6] == "target" and f[8] == BLOCK:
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
    s13 = load("readout_c_step13", E + "/step13_cal.py")
    cl = load("readout_c_callist", E + "/calibration_list.py")
    s13.setup()
    s13.M["dirs"] = s13.M["dirs"] + (os.path.join(REPO, "target", "tests", "fixtures-t12b"),)
    cl.TH = cl.thresholds()
    say("RUNGATE not run (R401 item 2): the run gate (D2.1 step 1, host/a6_check.py) knows sim-, lab- and matrix- runs "
        "only (host/a6_check.py:51-70, :119-173) and block C's run %s is none of them (the runner run directly, no "
        "lab_test), and its row c7-cut's simd section is cut by design (Q-C2 (a)), which the gate refuses for the "
        "whole run; each row is tied, gated and judged on its own sections instead" % RUN)
    say("# T-12b block C readout, checker-v8-pre (working name; not a tag, not frozen); engineering output, not "
        "published (R187)")
    say("# script sha256 %s; HEAD %s; the copies are the index's blobs (staged)" % (
        sha(open(os.path.abspath(__file__), "rb").read()), git("rev-parse", "HEAD").decode().strip()))
    data = {p: staged(p) for p in (EXC, RUNTXT, BUILD, MAN, CONSOLE, RBLOG, GUARD, LIST, HOSTREC, HOSTREC2)}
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
        ("build_ok", build.rstrip("\n").split("\n")[-1] == "build_t12b_c=OK" and "\ntrial=SAME\n" in build),
        ("manifest_is_builds", bool(man_line) and man_line.group(1) == sha(data[MAN])),
        ("console_exit_0", data[CONSOLE].decode("latin-1").rstrip("\n").split("\n")[-1] == "exit=0"),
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
        image = re.search(r"(?m)^file t12bc_staged_bin_%s image-t12bc/stage/bin/%s sha256=([0-9a-f]{64}) " % (b, b),
                          build)
        ok = bool(stamp and built and image and built.group(1) == image.group(1))
        same = same and ok
        parts.append("%s src_blob %s sha256 %s (image t12bc's: %s)" % (
            b, stamp.group(1)[:12] if stamp else "MISSING", built.group(1)[:12] if built else "MISSING",
            "same" if ok else "DIFFERENT"))
    say("MUTANTS built by the lab's own make target in the scratch clone clone-mut on its one commit %s (parent %s, "
        "the step's commit; adds %s, this scratch clone only, never fetched into the repository), its build stamp "
        "checked (git_commit the clone's commit, mutant=none, nothing modified or untracked, src_blob_mismatches=0); "
        "staged only in image t12bc: %s (R402 item 2; build-t12b-c.txt clone_mut_* lines)" % (
            mb.group(2)[:12] if mb else "MISSING", mb.group(1)[:12] if mb else "MISSING",
            mb.group(3) if mb else "MISSING", "; ".join(parts)))

    # the tie and the serial text
    try:
        tied, man = s13.tie(data[RUNTXT].decode("latin-1"), data[MAN].decode("latin-1"), data[BUILD])
    except ValueError as e:
        say("A5=FAIL (the run is not tied to its build: %s)" % e)
        return 1
    added = man.count("\n") - len(data[MAN].decode("latin-1").rstrip("\n").split("\n"))
    say("TIE run=%s repo_head=%s = the manifest's git_commit; build-t12b-c.txt sha256 = run.txt's build_record_sha256; "
        "%d staged files the build record names added to the manifest (A8's rule)" % (tied, run["repo_head"], added))
    text = s13.excerpt_text(data[EXC])
    lines = text.split("\n")
    say("boot c serial=%s (an excerpt of serial.log sha256=%s bytes=%s lines=%s) excerpt_sha256=%s" % (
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

    # the cells
    counts = {"caught": 0, "missed": 0, "inconclusive": 0, "as-expected": 0, "differs": 0}
    counts_add = dict(counts)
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
            raise SystemExit("readout_c: an unknown rule %s on %s" % (rule, rid))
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
    r404 = load("readout_c_r404", E + "/r404_cal.py")
    os.makedirs(os.path.join(REPO, "build"), exist_ok=True)
    with tempfile.TemporaryDirectory(dir=os.path.join(REPO, "build")) as tmp:
        both, _ = r404.counts(data[LIST].decode("utf-8"), tmp)
    for line in both:
        say(line)
    hl = [l for l in data[HOSTREC].decode("utf-8").split("\n") if l.startswith("CAL host caught=")]
    hm = re.fullmatch(r"CAL host caught=(\d+) missed=(\d+) inconclusive=(\d+) as_expected=(\d+) differs=(\d+) "
                      r"rows=(\d+)", hl[0]) if len(hl) == 1 else None
    if hm is None:
        raise SystemExit("readout_c: %s holds no single CAL host line" % HOSTREC)
    host = tuple(int(x) for x in hm.groups())
    say("CAL host caught=%d missed=%d inconclusive=%d as_expected=%d differs=%d rows=%d (%s, step 13)" % (
        host + (HOSTREC,)))
    hr2 = [l for l in data[HOSTREC2].decode("utf-8").split("\n") if re.match(r"CAL h-qs-f[01]f2 K4 ", l)]
    host2 = [l.split(" ")[1] for l in hr2 if " got=FAIL separable=yes result=caught " in l]
    say("CAL both (as listed, block C and step 13) caught=%d missed=%d inconclusive=%d as_expected=%d differs=%d "
        "rows=%d" % tuple(a + b for a, b in zip(target, host)))
    say("CAL both (under the R404 addendum, block C, step 13 and %s's %d rows) caught=%d missed=%d inconclusive=%d "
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

    say("A5 not judged here: blocks C and C2 together, after C2's readout (R403 item 6). Block C under R403 items 1 "
        "and 3: missed_on_separable=%d%s differs=%d inconclusive=%d qs_pass_on_separable=%d a_max_counted=%d (at "
        "most %d: %s) mutants_as_built=%s" % (
            len(missed_sep), (" (%s)" % ",".join(missed_sep)) if missed_sep else "", counts_add["differs"],
            counts_add["inconclusive"], len(qs_pass), cmeasured, rule_amax, "yes" if cmeasured <= rule_amax else "no",
            "yes" if same else "NO"))
    return 0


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
        ("list", list_rows("# c\nr1 K4 FAIL qs f0.scn none target readout target:block-C stated: x y\n"
                           "h1 K1 PASS c f.scn none host - s r\n"),
         [(2, ("r1", "K4", "FAIL", "qs", "f0.scn", "none", "target", "readout", "target:block-C", "stated: x y"))]),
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
        print("readout_c: GIT_* variables are set: refused (R43)")
        return 2
    if argv == ["--selftest"]:
        return selftest()
    if argv:
        print("usage: readout_c.py [--selftest]")
        return 2
    return readout()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
