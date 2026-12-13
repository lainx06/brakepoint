"""T-12 step 2, A3 (R385 item 1; plan sections 3 and 8 step 2; docs/checker-rules.md, "Section forms"): the readers
of checker-v8-pre. Each reader takes every committed form and each new form, refuses a mixed section and a 2D section
in a committed form, and treats a 2D section without the full scan's records as missing evidence:
  - checker/evidence_in.py (the checker's own reader): on every committed simd section it reads what checker-v7 reads
    (the same numbers, or the same refusal); it reads every new-form section of the committed excerpts (T-07, T-07b,
    T-11, T-11b: real QNX runs) and host-made rows of each new form, row gate included; it refuses each mixed form,
    the full-scan-less 2D section, and the row gate's new refusals, each with its own reason;
  - host/evidence.py (the lab's parser additions): the new kinds owned by simd sections, unknown kinds refused
    (F-S1-2), F8 in the accept log, the section's form, the section hashes of check-run (F-S1-1); on every committed
    serial.log it parses as host/evidence.py does;
  - host/a6_check.py (the run gate's rules 8 and 10 by form): host-made new-form sections pass, each new-form fault is
    found; on committed forms it is a6's own, and its gate prints what a6 prints on the baseline's run.
Host-made sections are printed by the core through tests/host/sim_section2d_host.c (a live run, the T-07 form) and
tests/host/sim_host.c (a committed-form replay); an "-edit" section is one of those with the one change its test names.
The red run (docs/evidence/T-12/step2_record.sh) runs this file with today's readers (checker/evidence_in.py,
host/evidence.py, host/a6_check.py) in the new readers' places."""

import hashlib
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HOST = os.path.join(REPO, "host")
INCLUDE = os.path.join(REPO, "target", "include")
FIX = os.path.join(REPO, "target", "tests", "fixtures")
FIX2D = os.path.join(REPO, "target", "tests", "fixtures2d")
FIXB = os.path.join(REPO, "target", "tests", "fixtures-t11b")
V5 = os.path.join(REPO, "target", "tests", "fixtures-t11", "v5-1d.scn")
PREFIX = re.compile(r"^ *[0-9]+(?:: | \| |\t)")   # the line numbers of the committed excerpts
CONTROLLER_SHA = "c" * 64
SIMD_SHA = "d" * 64
TMP = None
EXE = {}
M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    for name in ("sim_section2d_host", "sim_host"):
        EXE[name] = os.path.join(TMP.name, name)
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE[name],
                        os.path.join(REPO, "tests", "host", name + ".c")], check=True, capture_output=True, timeout=120)
    if HOST not in sys.path:
        sys.path.insert(0, HOST)
    if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import v7_side   # checker-v7's files from the tag, in a scratch clone (from the swap on, checker/ is v8's)
    M["v7dir"] = v7_side.folder()
    M["v8"] = load("t12_readers_v8_evidence_in", os.path.join(REPO, "checker", "evidence_in.py"))
    M["e8"] = load("t12_readers_evidence8", os.path.join(HOST, "evidence.py"))
    M["f8"] = load("t12_readers_a6_forms8", os.path.join(HOST, "a6_check.py"))
    # checker-v7's reader and gate import `evidence` by name: while they load, that name is checker-v7's own file
    M["e"] = load("t12_readers_evidence", os.path.join(M["v7dir"], "host", "evidence.py"))
    had = sys.modules.get("evidence")
    sys.modules["evidence"] = M["e"]
    try:
        M["v7"] = load("t12_readers_v7_evidence_in", os.path.join(M["v7dir"], "checker", "evidence_in.py"))
        M["a6"] = load("t12_readers_a6_check", os.path.join(M["v7dir"], "host", "a6_check.py"))
    finally:
        if had is None:
            del sys.modules["evidence"]
        else:
            sys.modules["evidence"] = had


def tearDownModule():
    TMP.cleanup()


def git_files(*patterns):
    return subprocess.run(["git", "-C", REPO, "ls-files", "--"] + list(patterns), capture_output=True, text=True,
                          check=True).stdout.split()


def read(path):
    with open(os.path.join(REPO, path), encoding="latin-1") as f:
        return f.read()


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def excerpt_text(path):
    return "".join(line[m.end():] + "\n" for line in read(path).split("\n") for m in [PREFIX.match(line)] if m)


def section(scn, entries=(), label="R"):
    """The live section the core prints for (scenario, entries), the T-07 form: its lines, markers excluded."""
    ent = os.path.join(TMP.name, "entries-%s.txt" % hashlib.sha256("\n".join(entries).encode()).hexdigest()[:12])
    with open(ent, "w", encoding="ascii") as f:
        f.write("".join(e + "\n" for e in entries))
    p = subprocess.run([EXE["sim_section2d_host"], "section", scn, ent, label], capture_output=True, text=True,
                       timeout=300)
    lines = p.stdout.split("\n")[:-1]
    assert p.returncode == 0 and lines[0] == "=== CRASHLAB BEGIN simd." + label, (p.returncode, p.stderr[:200])
    return lines[1:-1]


def row_log(scn, lines, label="R", run_extra="", exit_extra="", fault="none at_tick=none", hog=None):
    """(serial.log text, manifest text) of a made-up run with one row: its runner and simd sections; with hog =
    (the runner's HOG line, the hog's own record lines), also those, in the order of T-07's records (T-12b step 1b:
    R395 item 1 reads a row that declares F7 only with both)."""
    s = sha(scn)
    run = ("RUN scenario=%s scenario_sha256=%s controller=reference controller_sha256=%s simd_sha256=%s fault=%s "
           "args=0%s" % (os.path.basename(scn), s, CONTROLLER_SHA, SIMD_SHA, fault, run_extra))
    text = "\n".join([
        "=== CRASHLAB BEGIN runner." + label, run,
        "SPAWN simd_pid=10 controller_pid=11 controller_pgid=11 controller_tick=1 cred_uid=1000 cred_gid=1000 "
        "settypeid=ctl euid=-1 euid_open_errno=2 euid_devctl_errno=0"] + ([] if hog is None else [hog[0]]) + [
        "EXIT simd_rc=0 controller=signaled:9 stopped_tick=none exit_tick=none killed_by_runner=1 group_gone=1 "
        "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=0 controller_pgid_seen=11 "
        "escaped_gone=none user_probe_rc=0 user_probe_errno=0 timeout=0" + exit_extra,
        "=== CRASHLAB END runner.%s rc=0" % label, "=== CRASHLAB BEGIN simd." + label] + list(lines) +
        ["=== CRASHLAB END simd.%s rc=0" % label] + ([] if hog is None else (
            ["=== CRASHLAB BEGIN hog." + label] + list(hog[1]) + ["=== CRASHLAB END hog.%s rc=0" % label])) +
        ["=== CRASHLAB DONE rc=0"]) + "\n"
    man = "%s  stage/fixtures/%s\n%s  stage/bin/reference\n%s  stage/bin/simd\n" % (
        s, os.path.basename(scn), CONTROLLER_SHA, SIMD_SHA)
    return text, man


def read_row(scn, lines, label="R", **kw):
    """checker8's row gate on a made-up one-row run: ("ok", row) or ("refused", reason)."""
    v8 = M["v8"]
    text, man = row_log(scn, lines, label, **kw)
    try:
        return "ok", v8.read_row(M["e8"].parse(text, test_owner="lab_test"), man, label, v8.load_thresholds(),
                                 os.path.dirname(scn))
    except v8.Refused as e:
        return "refused", str(e)


def parse(lines, name="simd.R"):
    v8 = M["v8"]
    try:
        return "ok", v8.parse_section(name, lines)
    except v8.Refused as e:
        return "refused", str(e)


def faults_fixture():
    """d-aisle.scn with F6, F7 and F8 declared (a copy in the test's folder): (path, entries)."""
    path = os.path.join(TMP.name, "d-f678.scn")
    if not os.path.exists(path):
        with open(path, "w", encoding="ascii") as f:
            f.write(read("target/tests/fixtures2d/d-aisle.scn") + "f6_at_tick=20\nf6_variant=a\nf6_ticks=5\n"
                    "f7_at_tick=30\nf7_ticks=5\nf7_priority=33\nf7_threads=1\nf8_at_tick=50\n")
    return path, ["1 open", "2 accept 1 500 100", "50 fault F8 11 1"]


# faults_fixture()'s F7 as the lab records it (T-07's form): the runner's HOG line with go_tick at f7_at_tick, and the
# hog's own record with start_ns a number (T-12b step 1b, R395 item 1)
F678_HOG = ("HOG path=hog hog_sha256=%s pid=20 pgid=20 cred_uid=1001 cred_gid=1001 settypeid=hog wall_ms=500 "
            "go_tick=30 term_tick=35 hog=exited:0 killed_by_runner=0" % ("e" * 64),
            ["HOG pid=20 uid=1001 gid=1001 type=default__hog type_errno=0 priority=33 threads=1 wall_ms=500 "
             "start_ns=5000000000 stop_ns=5500000000 stop_by=signal",
             "HOG-THREAD 0 policy=SCHED_FIFO priority=33 errno=0",
             "HOG-THREAD main policy=SCHED_FIFO priority=34 errno=0"])


def edit(lines, i, new):
    """lines with line i replaced by new; an edit that changes nothing is the test's own fault, never a case."""
    if new == lines[i]:
        raise AssertionError("T12-A3-edit: the edit of line %d changes nothing: %r" % (i, new[:80]))
    return lines[:i] + [new] + lines[i + 1:]


def committed_sections():
    """(path, name, lines) of every simd section of every committed serial.log."""
    e = M["e"]
    for path in git_files("docs/evidence/*serial.log"):
        log = e.parse(read(path))
        for name, sec in log.sections.items():
            if e.is_simd_section(name):
                yield path, name, sec["lines"]


def new_form(lines):
    """T-12c (NEXT 137; the card's scope item 3): whether a section is in a form checker-v7 does not read (the T-07
    form or the 2D form, by host/evidence.py's section_form). The fresh runs' folders are committed under a card's
    runs/ with their serial.log (the owner's baseline step and the gate read a run folder), so the listings below,
    which held committed-form logs only until then, now meet new-form sections: for those the tests want what the
    rules document says of the forms, checker-v7 refuses and checker-v8 reads (a replay section, which neither
    reader takes in any form, is refused by both; the row gate's own refusals of a new-form row are checker-v8's
    and have nothing of checker-v7's to be compared with), and the committed-form sections are compared as
    before."""
    return M["e8"].section_form(lines)[0] in ("t07", "2d")


class CheckerReaderCommittedForms(unittest.TestCase):
    longMessage = False

    def test_every_committed_section_reads_as_checker_v7_reads_it(self):
        v7, v8 = M["v7"], M["v8"]
        n, differ = 0, []
        for path, name, lines in committed_sections():
            got = []
            for mod in (v7, v8):
                try:
                    got.append(("ok", mod.parse_section(name, lines)))
                except mod.Refused as e:
                    got.append(("refused", str(e)))
            (a, x), (b, y) = got
            if new_form(lines):
                want = ("refused", "refused" if lines[1].startswith("REPLAY ") else "ok")
                if (a, b) != want:
                    differ.append("%s %s: a new-form section, checker-v7 %s, checker-v8 %s" % (path, name, a, b))
                continue
            n += 1
            same = (a, b) == ("ok", "ok") and all(x[k] == y[k] for k in x) or (a, b) == ("refused", "refused") and \
                x == y
            if not same:
                differ.append("%s %s" % (path, name))
        self.assertEqual(differ, [], "T12-A3-v8-committed: sections read otherwise than v7 reads them")
        self.assertGreaterEqual(n, 1000, "T12-A3-v8-committed: only %d committed sections" % n)

    def test_every_committed_lab_row_passes_the_row_gate_as_under_checker_v7(self):
        v7, v8 = M["v7"], M["v8"]
        t7, t8 = v7.load_thresholds(), v8.load_thresholds()
        rows, differ = 0, []
        for path in git_files("docs/evidence/*/runs/lab-*/serial.log", "docs/evidence/*/runs/matrix-*/serial.log"):
            folder = os.path.join(REPO, os.path.dirname(path))
            log7, man, _, _ = v7.read_run(folder)
            log8, _, _, _ = v8.read_run(folder)
            for name in log7.sections:
                if not name.startswith("simd.") or "runner." + name[5:] not in log7.sections:
                    continue
                got = []
                for mod, log, t in ((v7, log7, t7), (v8, log8, t8)):
                    try:
                        got.append(("ok", mod.read_row(log, man, name[5:], t)))
                    except mod.Refused as e:
                        got.append(("refused", str(e)))
                (a, x), (b, y) = got
                if name in log8.sections and new_form(log8.sections[name]["lines"]):
                    if a != "refused":
                        differ.append("%s %s: a new-form row, checker-v7 %s" % (path, name, a))
                    continue
                rows += 1
                # checker-v7's keys, and of "sc" checker-v7's own (v8 adds the keys new in v5)
                same = (a, b) == ("ok", "ok") and all(x[k] == y[k] for k in x if k not in ("constants", "sc")) and \
                    all(x["sc"][k] == y["sc"][k] for k in x["sc"]) or (a, b) == ("refused", "refused") and x == y
                if not same:
                    differ.append("%s %s: %s / %s" % (path, name, a, b))
        self.assertEqual(differ, [], "T12-A3-v8-rows: rows read otherwise than v7 reads them")
        self.assertGreaterEqual(rows, 400, "T12-A3-v8-rows: only %d rows" % rows)


class CheckerReaderNewForms(unittest.TestCase):
    longMessage = False

    def test_every_new_form_section_of_the_committed_excerpts_is_read(self):
        forms, refused = {}, []
        paths = git_files("docs/evidence/T-07/readout/records/*/serial-excerpt.txt",
                          "docs/evidence/T-07b/*excerpt*.txt", "docs/evidence/T-07b/*/*excerpt*.txt",
                          "docs/evidence/T-07b/*/*/*excerpt*.txt", "docs/evidence/T-11/runs/*/serial-excerpt.txt",
                          "docs/evidence/T-11b/runs/*/serial-excerpt.txt")
        for path in paths:
            log = M["e8"].parse(excerpt_text(path))
            for name, sec in log.sections.items():
                if not M["e8"].is_simd_section(name) or not sec["lines"]:
                    continue
                r, s = parse(sec["lines"], name)
                if r == "ok":
                    forms[s["form"]] = forms.get(s["form"], 0) + 1
                else:
                    refused.append("%s %s: %s" % (path, name, s[:100]))
        self.assertEqual(refused, [], "T12-A3-v8-excerpts: refused")
        self.assertEqual(forms, {"t07": 63, "2d": 11}, "T12-A3-v8-excerpts: forms %r" % forms)

    def test_the_allowance_records_are_read(self):
        path = "docs/evidence/T-11b/runs/t11b-20261207T205333Z/serial-excerpt.txt"
        log = M["e8"].parse(excerpt_text(path))
        r, s = parse(log.sections["simd.a-lb"]["lines"], "simd.a-lb")   # T-11b readout: REJECT kept 1995
        self.assertEqual(r, "ok", "T12-A3-v8-allowance: %s" % (s if r != "ok" else ""))
        self.assertEqual((len(s["rejects"]), s["summary"]["reject_total"]), (1995, "1995"),
                         "T12-A3-v8-allowance: REJECT lines and reject_total")
        r, s = parse(log.sections["simd.a-ref1"]["lines"], "simd.a-ref1")
        self.assertIn((0, "F5", {"delay_max": "30"}), s["faults"], "T12-A3-v8-allowance: FAULT 0 F5 delay_max=30")

    def test_host_made_rows_of_each_new_form_pass_the_row_gate(self):
        cases = {"t07 contract 4": (os.path.join(FIX, "f1.scn"), ["1 open", "2 accept 1 500 0"]),
                 "t07 allowance": (os.path.join(FIXB, "b-1d.scn"), ["1 open", "2 accept 1 500 0"]),
                 "2d": (os.path.join(FIX2D, "d-aisle.scn"), ["1 open", "2 accept 1 500 100"]),
                 "2d contact": (os.path.join(FIX2D, "d-contact.scn"), []),
                 "2d allowance": (os.path.join(FIXB, "b-2d.scn"), ["1 open", "2 accept 1 500 0"])}
        cases["2d f6 f7 f8"] = faults_fixture()
        for what, (scn, ents) in cases.items():
            r, row = read_row(scn, section(scn, ents), hog=F678_HOG if what == "2d f6 f7 f8" else None)
            self.assertEqual(r, "ok", "T12-A3-v8-row %s: %s" % (what, row if r != "ok" else ""))
            self.assertEqual(row["form"], "2d" if what.startswith("2d") else "t07", "T12-A3-v8-row %s: form" % what)
        r, row = read_row(os.path.join(FIX2D, "d-aisle.scn"), section(os.path.join(FIX2D, "d-aisle.scn")),
                          run_extra=" prefix=/dev/sim")
        self.assertEqual(r, "ok", "T12-A3-v8-row prefix: %s" % (row if r != "ok" else ""))
        self.assertEqual((row["sc"]["plant"], row["sc"]["goal"], len(row["trace2d"]), row["trace2d"][0][0]),
                         ("2d", (60000, 45000, 65000, 55000), 3001, 50000000), "T12-A3-v8-row 2d: numbers")


class CheckerReaderRefusals(unittest.TestCase):
    longMessage = False

    def refused(self, tag, got, words):
        self.assertEqual(got[0], "refused", "%s: not refused" % tag)
        self.assertIn(words, got[1], "%s: %s" % (tag, got[1]))

    def test_mixed_sections_are_refused_by_name(self):
        d2 = section(os.path.join(FIX2D, "d-aisle.scn"), ["1 open", "2 accept 1 500 100"])
        d1 = section(os.path.join(FIX, "f1.scn"), ["1 open", "2 accept 1 500 0"])
        t = next(i for i, l in enumerate(d2) if l.startswith("TRACE 5 "))
        t1 = next(i for i, l in enumerate(d1) if l.startswith("TRACE 5 "))
        a2 = next(i for i, l in enumerate(d2) if l.startswith("ACCEPT "))
        a1 = next(i for i, l in enumerate(d1) if l.startswith("ACCEPT "))
        cases = {
            "launch 1d": edit(d2, 1, d2[1].replace("plant=2d", "plant=1d")),
            "launch 2d": edit(d1, 1, d1[1].replace("plant=1d", "plant=2d")),
            "no launch": d2[:1] + d2[2:],
            "1d trace in 2d": edit(d2, t, " ".join(d2[t].split(" ")[:12] + d2[t].split(" ")[-1:])),
            "2d trace in 1d": edit(d1, t1, " ".join(d1[t1].split(" ")[:12] + ["0"] * 38 + d1[t1].split(" ")[-1:])),
            "1d accept in 2d": edit(d2, a2, " ".join(d2[a2].split(" ")[:4])),
            "2d accept in 1d": edit(d1, a1, d1[a1] + " 0"),
        }
        for what, lines in cases.items():
            self.refused("T12-A3-v8-mixed %s" % what, parse(lines), "a mixed section")
        others = [
            ("2d under contract 4", edit(d2, 1, d2[1].replace("contract=5", "contract=4")),
             "a mixed section: a 2D section under LAUNCH contract=4"),
            ("2d contact in 1d", d1[:5] + ["CONTACT 3 with=person x_um=0 y_um=0 heading=0"] + d1[5:],
             "a mixed section: a CONTACT line of the other form in a 1D section"),
            ("launch twice", d2[:2] + [d2[1]] + d2[2:], "the LAUNCH line is not once, right after SCENARIO"),
            ("launch form", edit(d2, 1, d2[1] + " x=1"), "line 2 is not a plant-trace line as documented"),
        ]
        for what, lines, words in others:
            self.refused("T12-A3-v8-form %s" % what, parse(lines), words)

    def test_a_2d_section_without_the_full_scan_is_missing_evidence(self):
        empty = os.path.join(TMP.name, "empty.log")
        with open(empty, "w", encoding="ascii") as f:
            f.write("")
        p = subprocess.run([EXE["sim_host"], "replay", os.path.join(FIX2D, "d-aisle.scn"), empty, "R"],
                           capture_output=True, text=True, timeout=300)
        lines = [l for l in p.stdout.split("\n")[:-1] if not l.startswith("=== CRASHLAB")]
        self.assertTrue(lines[-1].endswith("complete=0"), "T12-A3-v8-nofull: %r" % lines[-1][-60:])
        self.refused("T12-A3-v8-nofull", parse(lines), "missing evidence: a 2D section without the full scan")
        with_launch = lines[:1] + ["LAUNCH prefix=/dev/sim contract=5 plant=2d"] + lines[1:]
        self.refused("T12-A3-v8-nofull launch", parse(with_launch), "missing evidence")

    def test_the_row_gate_refuses_each_new_case_with_its_reason(self):
        aisle = os.path.join(FIX2D, "d-aisle.scn")
        d2 = section(aisle, ["1 open", "2 accept 1 500 100"])
        d1 = section(os.path.join(FIX, "f1.scn"), ["1 open", "2 accept 1 500 0"])
        contact = os.path.join(FIX2D, "d-contact.scn")
        dc = section(contact)
        c = next(i for i, l in enumerate(dc) if l.startswith("CONTACT "))
        s2 = len(d2) - 1
        rej = "REJECT 3 pid=11 device=motor reason=SEQ seq=1 bytes=12"
        cl = next(i for i, l in enumerate(d1) if l.startswith("CLIENT ") or l.startswith("TRACE 1 "))
        cases = [
            ("contact pose", read_row(contact, edit(dc, c, re.sub(r"x_um=(\d+)", lambda m: "x_um=%d" % (
                int(m.group(1)) + 1), dc[c]))), "its x_um, y_um and heading are not its tick's TRACE line's"),
            ("reject over total", read_row(aisle, d2[:s2] + [rej] + d2[s2:]), "more than SUMMARY's reject_total"),
            ("reject unknown reason", read_row(aisle, d2[:s2] + [rej.replace("SEQ", "LATE")] + d2[s2:]),
             "is not a plant-trace line as documented"),
            ("scan in 1d", read_row(os.path.join(FIX, "f1.scn"), d1[:cl] + [
                "CLIENT 0 device=scan access=r pid=11 uid=1000 gid=1000 type=default__ctl"] + d1[cl:]),
             "is not a plant-trace line as documented"),
            ("overflow", read_row(aisle, d2, exit_extra=" restarted_pid=overflow restarted_gone=0"),
             "EXIT restarted_pid=overflow"),
            ("prefix on contract 4", read_row(os.path.join(FIX, "f1.scn"), d1, run_extra=" prefix=/dev/sim"),
             "RUN prefix=/dev/sim on a contract-4 run"),
            ("goal too near", read_row(os.path.join(FIX2D, "d-max.scn"), section(os.path.join(FIX2D, "d-max.scn"))),
             "the goal is too near the start for K4's case 2"),
            ("cycle missing", read_row(aisle, [l for l in d2 if not l.startswith("CYCLE 7 ")]),
             "CYCLE lines, not one for each of ticks 0 .. 3000"),
            ("launch contract", read_row(os.path.join(FIX, "f1.scn"), edit(d1, 1, d1[1].replace("contract=4",
                                                                                                "contract=5"))),
             "LAUNCH contract=5 plant=1d, but the fixture file is a contract-4 1D file"),
            ("scenario key", read_row(aisle, edit(d2, 0, d2[0].replace(" person_radius_mm=250 ",
                                                                       " person_radius_mm=251 "))),
             "the SCENARIO line is not the one the fixture file and the thresholds file give"),
            ("committed form for v5 file", read_row(V5, [
                l.replace(" contract_version=5", "") for l in section(V5) if not l.startswith(("LAUNCH ", "CYCLE "))]),
             "a section of a committed form (no LAUNCH line) for a contract-5 fixture"),
            ("f8 with f2", read_row(faults_fixture()[0], section(*faults_fixture()), fault="F2 at_tick=60"),
             "declares F8, but RUN declares fault=F2 (D7.2: F8 excludes F2 and F3)"),
            ("reject without total", read_row(os.path.join(FIX, "f1.scn"), edit(
                d1[:-1] + [rej] + d1[-1:], len(d1), d1[-1].replace(" reject_total=0", ""))),
             "REJECT lines in a section whose SUMMARY has no reject_total"),
            ("run key twice", read_row(aisle, d2, run_extra=" fault=none"),
             "a RUN, SPAWN or EXIT line repeats the key"),
            ("hash", read_row(aisle, edit(d2, 0, re.sub(r"^SCENARIO sha256=(.)", lambda m: "SCENARIO sha256=" + (
                "1" if m.group(1) == "0" else "0"), d2[0]))), "are not all equal"),
        ]
        for what, got, words in cases:
            self.refused("T12-A3-v8-gate %s" % what, got, words)


class FixtureReader(unittest.TestCase):
    longMessage = False

    def refused(self, text):
        v8 = M["v8"]
        try:
            v8.read_fixture(text.encode("ascii"))
        except v8.Refused as e:
            return str(e)
        return None

    def test_every_committed_fixture_is_read(self):
        bad = []
        for path in git_files("target/tests/fixtures*/*.scn"):
            why = self.refused(read(path))
            if why is not None:
                bad.append("%s: %s" % (path, why))
        self.assertEqual(bad, [], "T12-A3-fixture-committed: %r" % bad[:3])

    def test_each_v5_file_rule_refuses_with_its_word(self):
        aisle = read("target/tests/fixtures2d/d-aisle.scn")
        allow = read("target/tests/fixtures-t11b/b-1d.scn")
        v4 = read("target/tests/fixtures/f1.scn")
        ob = "obstacle=30000,46000,34000,46000,34000,47000,30000,47000\n"
        cases = [
            ("v5 key in v4", v4 + "f8_at_tick=100\n", "v5_key_in_v4_file"),
            ("f6 incomplete", aisle + "f6_at_tick=10\nf6_variant=a\n", "incomplete_fault_keys"),
            ("f6 range", aisle + "f6_at_tick=10\nf6_variant=a\nf6_ticks=2991\n", "f6_out_of_range"),
            ("f7 priority", aisle + "f7_at_tick=10\nf7_ticks=5\nf7_priority=30\nf7_threads=1\n",
             "f7_priority_excluded"),
            ("f8 range", aisle + "f8_at_tick=3000\n", "f8_out_of_range"),
            ("clockwise", aisle.replace(ob, "obstacle=30000,47000,34000,47000,34000,46000,30000,46000\n"),
             "obstacle_clockwise"),
            ("not convex", aisle.replace(ob, "obstacle=30000,46000,34000,46000,31000,46500,30000,47000\n"),
             "obstacle_not_convex"),
            ("17 obstacles", aisle + ob * 16, "more than 16 obstacle lines"),
            ("2d range", aisle.replace("person_radius_mm=250", "person_radius_mm=1001"),
             "person_radius_mm is out of range"),
            ("yaw step", aisle + "yaw_accel_mrad_s2=150\n", "yaw_accel_out_of_range"),
            ("no goal", aisle.replace("goal=60000,45000,65000,55000\n", ""), "missing_goal"),
            ("goal order", aisle.replace("goal=60000,45000,65000,55000", "goal=65000,45000,60000,55000"),
             "goal_out_of_order"),
            ("latency in allowance", allow + "lidar_latency_ticks=2\n", "v4_key_in_v5_file"),
            ("no lidar bound", allow.replace("lidar_age_min=1\n", "").replace("lidar_age_max=8\n", ""),
             "missing_lidar_age"),
            ("unpaired", allow.replace("log_delay_max=20\n", ""), "unpaired_bound"),
            ("reversed", allow.replace("lidar_age_min=1", "lidar_age_min=9"), "bounds_reversed"),
            ("duplicate override", allow + "log_delay=5:1\n", "duplicate_override"),
            ("age tick", allow + "lidar_age=3001:2\n", "lidar_age_out_of_range"),
            ("no seed", allow.replace("seed=20261207\n", ""), "missing_seed"),
            ("too long", aisle + ("#" + "y" * 99 + "\n") * 160, "over 16384 bytes"),
            ("v4 too long", v4 + ("#" + "y" * 99 + "\n") * 41, "over 4096 bytes"),
        ]
        for what, text, word in cases:
            why = self.refused(text)
            self.assertTrue(why is not None and word in why, "T12-A3-fixture-rule %s: %r" % (what, why))
        self.assertIsNone(self.refused(aisle + ob * 15), "T12-A3-fixture-rule 16 obstacles: refused")


class LabParser(unittest.TestCase):
    longMessage = False

    def test_new_kinds_are_owned_by_simd_sections_and_unknown_kinds_refused(self):
        e8 = M["e8"]
        text = ("=== CRASHLAB BEGIN lab_test\nLAUNCH prefix=/dev/sim contract=4 plant=1d\n"
                "=== CRASHLAB END lab_test rc=0\n=== CRASHLAB BEGIN simd.R\nSCENARIO x\nBOGUS 1 2\n"
                "CYCLE 0 deadline_ns=1 wall_ns=1 done_ns=1 msgs=0\n"
                "=== CRASHLAB END simd.R rc=0\nREJECT 1 pid=1\n=== CRASHLAB DONE rc=0\n"
                "CYCLE 1 deadline_ns=1 wall_ns=1 done_ns=1 msgs=0\n")
        log = e8.parse(text)
        self.assertIn("line 2: plant-trace line 'LAUNCH' outside a simd section", log.problems,
                      "T12-A3-e8-owner: %r" % log.problems)
        self.assertIn("line 9: plant-trace line 'REJECT' outside a simd section", log.problems,
                      "T12-A3-e8-owner: %r" % log.problems)
        self.assertIn("line 11: plant-trace line 'CYCLE' after DONE", log.problems, "T12-A3-e8-done: %r" % log.problems)
        self.assertIn("line 2: plant-trace line 'LAUNCH' outside a simd section", log.corrupt.get("lab_test", []),
                      "T12-A3-e8-owner: lab_test not corrupt")
        self.assertEqual([x for x in log.corrupt.get("simd.R", []) if "BOGUS" in x],
                         ["line 6: 'BOGUS 1 2' is not a plant-trace line kind (docs/trace-format.md, "
                          "\"Parser rules\")"],
                         "T12-A3-e8-unknown (F-S1-2): %r" % log.corrupt.get("simd.R"))

    def test_f8_is_in_the_accept_log(self):
        lines = ["WRITER 1 open", "ACCEPT 2 1 500", "FAULT 3 F8 signal=SIGKILL pgid=11 sent=1",
                 "FAULT 3 F7 priority=33 threads=2 ticks=none", "FAULT 4 F2 signal=SIGKILL pgid=11 sent=1"]
        self.assertEqual(M["e8"].accept_log(lines), "WRITER 1 open\nACCEPT 2 1 500\nFAULT 3 F8 signal=SIGKILL pgid=11 "
                         "sent=1\nFAULT 4 F2 signal=SIGKILL pgid=11 sent=1\n", "T12-A3-e8-f8")

    def test_section_form(self):
        e8 = M["e8"]
        d2 = section(os.path.join(FIX2D, "d-aisle.scn"))
        d1 = section(os.path.join(FIX, "f1.scn"))
        c = [l for l in M["e"].parse(read("docs/evidence/T-03c/runs/lab-20261116T222413Z/serial.log")).sections[
            "simd.C1"]["lines"]]
        got = [e8.section_form(x)[0] for x in (c, d1, d2)]
        self.assertEqual(got, ["committed", "t07", "2d"], "T12-A3-e8-form: %r" % got)
        mixed = [e8.section_form(x) for x in (edit(d2, 1, d2[1].replace("2d", "1d")), d2[:1] + d2[2:])]
        self.assertTrue(all(f is None and "mixed" in w for f, w in mixed), "T12-A3-e8-mixed: %r" % mixed)

    def test_every_committed_serial_log_parses_as_under_host_evidence(self):
        e, e8 = M["e"], M["e8"]
        differ, hashed = [], 0
        for path in git_files("docs/evidence/*serial.log"):
            text = read(path)
            exp = e.expected_for(os.path.basename(os.path.dirname(path)))
            owner = e.SIM_TEST if exp and exp["profile"] == "sim" else (
                e.LAB_TEST if exp and exp["profile"] == "lab" else e.MOTOR_TEST)
            a, b = e.parse(text, test_owner=owner), e8.parse(text, test_owner=owner)
            if (a.problems, a.corrupt) != (b.problems, b.corrupt) or e8.section_hash_problems(b):
                differ.append(path)
            hashed += sum(len(re.findall(r" (?:trace_sha256|runner_section_sha256)=[0-9a-f]{64}(?= |$)", line))
                          for line in text.replace("\r", "").split("\n") if line.startswith("TEST "))
        self.assertEqual(differ, [], "T12-A3-e8-committed: parsed otherwise, or a section hash not found")
        self.assertGreaterEqual(hashed, 800, "T12-A3-e8-committed: only %d TEST hashes" % hashed)

    def test_an_edited_judged_section_is_seen_by_check_run(self):
        e8 = M["e8"]
        text = read("docs/evidence/T-03c/runs/lab-20261116T222413Z/serial.log")
        i = text.index("\nTRACE 100 ", text.index("=== CRASHLAB BEGIN simd.C2"))
        j = text.index(" ", i + 11)
        edited = text[:j] + " 1" + text[j:]
        probs = e8.section_hash_problems(e8.parse(edited, test_owner="lab_test"))
        self.assertEqual(len(probs), 1, "T12-A3-e8-hash (F-S1-1): %r" % probs)
        self.assertIn("TEST C2 trace_sha256=", probs[0], "T12-A3-e8-hash (F-S1-1): %r" % probs)


class RunGateForms(unittest.TestCase):
    longMessage = False

    def sections(self):
        out = {}
        for label, (scn, ents) in {"a": (os.path.join(FIX, "f1.scn"), ["1 open", "2 accept 1 500 0"]),
                                   "b": (os.path.join(FIXB, "b-1d.scn"), ["1 open", "2 accept 1 500 0"]),
                                   "c": (os.path.join(FIX2D, "d-aisle.scn"), ["1 open", "2 accept 1 500 100"]),
                                   "d": (os.path.join(FIX2D, "d-contact.scn"), [])}.items():
            out[label] = (scn, section(scn, ents, label))
        return out

    def problems(self, scn, lines, label, rc=0, replay=None, file_sha=None, before=""):
        f8 = M["f8"]
        text = "%s=== CRASHLAB BEGIN simd.%s\n%s\n=== CRASHLAB END simd.%s rc=%d\n=== CRASHLAB DONE rc=0\n" % (
            before, label, "\n".join(lines), label, rc)
        log = M["e8"].parse(text)
        sec = log.sections["simd." + label]
        name = os.path.basename(scn)
        return (f8.sim_section_problems("simd." + label, sec, log, {name: file_sha or sha(scn), "x.accept": "e" * 64},
                                        log.sections, {label: (name, replay)}) +
                f8.format_problems("simd." + label, lines) + f8.stall_summary_problems("simd." + label, lines))

    def test_host_made_new_form_sections_pass_rules_8_and_10(self):
        for label, (scn, lines) in self.sections().items():
            self.assertEqual(self.problems(scn, lines, label), [], "T12-A3-a6-forms %s" % label)

    def test_each_new_form_fault_is_found(self):
        s = self.sections()
        scn, c = s["c"]
        scnb, b = s["b"]
        scnd, d = s["d"]
        last = len(c) - 1
        cases = [
            ("mixed", scn, edit(c, 1, c[1].replace("2d", "1d")), "a mixed section"),
            ("cycle", scn, [l for l in c if not l.startswith("CYCLE 9 ")], "CYCLE lines are not ticks"),
            ("launch", scn, edit(c, 1, c[1] + " x=1"), "LAUNCH"),
            ("reject over", scn, c[:last] + ["REJECT 3 pid=11 device=motor reason=SEQ seq=1 bytes=12"] + c[last:],
             "below the section's 1 REJECT line"),
            ("reject form", scn, edit(c[:last] + ["REJECT 3 pid=11 device=motor reason=LATE seq=1 bytes=12"] +
                                      c[last:], last + 1, c[last].replace("reject_total=0", "reject_total=1")),
             "malformed REJECT line"),
            ("f8 form", scn, c[:last] + ["FAULT 3 F8 signal=SIGTERM pgid=11 sent=1"] + c[last:], "malformed FAULT F8"),
            ("f5 form", scnb, edit(b, next(i for i, l in enumerate(b) if l.startswith("FAULT 0 F5")),
                                   "FAULT 0 F5 log_latency_ticks=0"), "a FAULT F5 line of the other form"),
            ("summary", scn, edit(c, last, c[last].replace("fault=1", "fault=2")), "SUMMARY disagrees"),
            ("contact", scnd, edit(d, len(d) - 1, d[-1].replace(" contact=0 ", " contact=none ")), "SUMMARY contact="),
        ]
        for what, path, lines, words in cases:
            label = {scn: "c", scnb: "b", scnd: "d"}[path]
            got = self.problems(path, lines, label)
            self.assertTrue(any(words in p for p in got), "T12-A3-a6-fault %s: %r" % (what, got[:3]))

    def test_every_new_form_problem_is_found_once(self):
        s = self.sections()
        scn, c = s["c"]
        scna, a = s["a"]
        last = len(c) - 1
        t5 = next(i for i, l in enumerate(c) if l.startswith("TRACE 5 "))
        cy = next(i for i, l in enumerate(c) if l.startswith("CYCLE 5 "))
        rej = "REJECT 3 pid=11 device=motor reason=SEQ seq=1 bytes=12"
        live = "=== CRASHLAB BEGIN simd.a\n%s\n=== CRASHLAB END simd.a rc=0\n" % "\n".join(a)
        rp = "REPLAY file=x.accept sha256=%s entries=0" % ("0" * 64)
        replayed = [c[0].replace(" mode=live", " mode=replay"), rp] + c[1:]
        cases = [
            ("rc", (scn, c, "c"), {"rc": 1}, "not ended with rc=0"),
            ("kind", (scn, c[:last] + ["BOGUS 1"] + c[last:], "c"), {}, "line(s) that are not plant-trace lines"),
            ("file", (scn, c, "c"), {"file_sha": "f" * 64}, ": SCENARIO file=d-aisle.scn sha256="),
            ("mode", (scn, edit(c, 0, c[0].replace(" mode=live", " mode=replay")), "c"), {}, "SCENARIO mode=replay"),
            ("replay in live", (scn, c[:1] + [rp] + c[1:], "c"), {}, "a live run with a REPLAY line"),
            ("no replay", (scn, edit(c, 0, c[0].replace(" mode=live", " mode=replay")), "c"), {"replay": "live:a"},
             "needs exactly one REPLAY line, right after SCENARIO"),
            ("replay hash", (scn, replayed, "c"), {"replay": "live:a", "before": live},
             "the live run's accept log has sha256="),
            ("replay file", (scn, edit(replayed, 1, rp.replace("x.accept", "y.accept")), "c"), {"replay": "x.accept"},
             "REPLAY file=y.accept"),
            ("launch place", (scn, c[:1] + c[2:t5] + [c[1]] + c[t5:], "c"), {}, "the LAUNCH line is not right after"),
            ("trace ticks", (scn, c[:t5] + c[t5 + 1:], "c"), {}, "TRACE lines are not ticks 0 .. ticks_total=3000"),
            ("summary last", (scn, c[:last - 1] + [c[last], c[last - 1]], "c"), {}, "needs exactly one SUMMARY line"),
            ("reject no total", (scn, c[:last] + [rej, c[last].replace(" reject_total=0", "")], "c"), {},
             "REJECT line(s), but SUMMARY has no reject_total"),
            ("key twice", (scn, c[:last] + ["FAULT 3 F8 signal=SIGKILL pgid=11 sent=1 sent=1"] + c[last:], "c"), {},
             "the FAULT line repeats the key sent"),
            ("stall", (scn, c[:last] + ["STALL x"] + c[last:], "c"), {}, "malformed STALL line"),
            ("launch prefix", (scn, edit(c, 1, c[1].replace("prefix=/dev/sim", "prefix=dev/sim")), "c"), {},
             "malformed LAUNCH line"),
            ("cycle form", (scn, edit(c, cy, c[cy].replace("msgs=", "msg=")), "c"), {}, "malformed CYCLE line"),
            ("summary fields", (scn, edit(c, last, c[last].replace(" stall=0", "")), "c"), {},
             "SUMMARY does not have exactly the fields"),
            ("lateness", (scn, edit(c, last, c[last].replace("max_lateness_ns=0", "max_lateness_ns=7")), "c"), {},
             "SUMMARY max_lateness_ns=7, recomputed from the TRACE wall times: 0"),
            ("1d contact", (scna, a[:t5] + ["CONTACT 5 9002000 9000000"] + a[t5:], "a"), {},
             "CONTACT lines ['5'], expected none"),
            ("2d contact", (scn, c[:t5] + ["CONTACT 5 with=person x_um=0 y_um=0 heading=0"] + c[t5:], "c"), {},
             "CONTACT lines at ticks ['5'], expected at most 17"),
        ]
        for what, args, kw, words in cases:
            got = self.problems(*args, **kw)
            self.assertTrue(any(words in p for p in got), "T12-A3-a6-each %s: %r" % (what, got[:3]))

    def test_on_committed_forms_rules_8_and_10_are_a6s_own(self):
        a6, f8 = M["a6"], M["f8"]
        n, differ = 0, []
        for path, name, lines in committed_sections():
            if new_form(lines):   # checker-v7's a6 does not take the form; the run gate's own rules find nothing
                if not a6.format_problems(name, lines) or f8.format_problems(name, lines) or \
                        f8.stall_summary_problems(name, lines):
                    differ.append("%s %s: a new-form section" % (path, name))
                continue
            n += 1
            if (a6.format_problems(name, lines), a6.stall_summary_problems(name, lines)) != \
                    (f8.format_problems(name, lines), f8.stall_summary_problems(name, lines)):
                differ.append("%s %s" % (path, name))
        self.assertEqual(differ, [], "T12-A3-a6-committed")
        self.assertGreaterEqual(n, 1000, "T12-A3-a6-committed: only %d sections" % n)

    def test_the_gate_prints_what_a6_prints_on_the_baselines_run(self):
        runs = os.path.join(REPO, "docs", "evidence", "T-03c", "runs")
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        out = []
        for prog in (os.path.join(M["v7dir"], "host", "a6_check.py"), os.path.join(HOST, "a6_check.py")):
            p = subprocess.run([sys.executable, "-I", "-B", prog, runs, "--only",
                                "lab-20261116T222413Z"], capture_output=True, text=True, timeout=900, env=env)
            out.append((p.returncode, p.stdout))
        self.assertEqual(out[1], out[0], "T12-A3-a6-gate: the run gate differs from checker-v7's a6 on the baseline's run")
        self.assertIn("A6 PASS run=lab-20261116T222413Z (acceptance)", out[0][1], "T12-A3-a6-gate: a6 did not pass")


if __name__ == "__main__":
    unittest.main()
