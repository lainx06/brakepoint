"""T-12b plan step 6 (NEXT 117 item 2; plan sections 2.6 and 8 step 6): checker8/doubts.py, checker-v8-pre's doubts
(docs/checker-rules-v8.md, "The doubts"; docs/spec-v1.md D5.1, D5.2 and D5.4, each ruled (a) by R255; R394 items 8 and
9; R397 item 2; D2.1's step 3), the run gate's ancestry answer (host/a6_forms8.py --ancestry) and what checker8's reader
keeps for them (checker8/evidence_in.py: the answer, the image's --secpol mode, whether the run holds row I1, the
policy list checker8/policies.json). The cases:
  - the ancestry answers of every committed lab and matrix run folder against D5.4's table (R394 item 8), and planted
    manifests under other names (the answer comes from the commit, never from the run's name);
  - committed rows read by checker8's row gate, each doubt ruled out by its record, then opened by one planted change
    to the serial log, the manifest, the gate's answer or the policy list;
  - T-07b's four F8 rows (R397 item 2), from the committed excerpts, and planted holders of the motor;
  - D5.2 on made-up results; D4.7's four rows and D5.4's runs after both gates.
Every test fails on checker8 and host/a6_forms8.py as they were before this step (docs/evidence/T-12b/step6/red.txt);
each mutant of docs/evidence/T-12b/step6_mutants.py is caught by the test it names (step6/mutants.txt)."""
import contextlib
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SPEC = os.path.join(REPO, "docs", "spec-v1.md")
DOUBTS = os.path.join(REPO, "checker8", "doubts.py")
M = {}
LAB = "docs/evidence/T-04d/runs/lab-20261119T173829Z"        # a lab run after d5aceed: CLIENT lines, row I1
MATRIX = "docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z"
T03B = "docs/evidence/T-03b/runs/lab-20261115T211523Z"       # after e61bfbd, before d5aceed: no CLIENT line
T03C = "docs/evidence/T-03c/runs/lab-20261116T212748Z"       # in D5.4's table
F8 = (("docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt", ("f8a", "f8b", "f8c")),
      ("docs/evidence/T-07b/stop3/run/excerpt-t07bt.txt", ("f8t",)))
PREFIX = re.compile(r"^ *[0-9]+(?:: |\t| \| )")
GIT = ["git", "--no-replace-objects", "-C", REPO]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setUpModule():
    sys.path.insert(0, os.path.join(REPO, "host"))
    M["forms"] = load("t12b_doubts_forms", "host/a6_forms8.py")
    M["v8"] = load("t12b_doubts_evidence_in", "checker8/evidence_in.py")
    sys.path.insert(0, os.path.join(REPO, "checker8"))
    M["rules"] = load("t12b_doubts_rules", "checker8/rules.py")
    sys.path.remove(os.path.join(REPO, "checker8"))
    M["gates"] = load("t12b_doubts_gates", "checker8/gates.py")
    M["th"] = M["v8"].load_thresholds()
    if os.path.exists(DOUBTS):
        M["doubts"] = load("t12b_doubts_doubts", "checker8/doubts.py")


@contextlib.contextmanager
def no_git_env():
    """The process environment without GIT_* variables, as checker8 starts the run gate (R43)."""
    saved = {k: os.environ.pop(k) for k in list(os.environ) if k.startswith("GIT_")}
    try:
        yield
    finally:
        os.environ.update(saved)


def has(tag, *names):
    """[] when this step's names exist, else a failure message with the tag first."""
    missing = [n for n in names if not hasattr(M.get(n.split(".")[0]), n.split(".")[1])] if "doubts" in M else names
    return [] if not missing else ["%s: this step's %s not there" % (tag, ", ".join(missing))]


def run_dirs():
    return sorted(os.path.dirname(p) for p in glob.glob(os.path.join(REPO, "docs", "evidence", "*", "runs", "*",
                                                                     "serial.log"))
                  if re.match(r"(lab|matrix)-", os.path.basename(os.path.dirname(p))))


def d54():
    """D5.4's table (docs/spec-v1.md, ruled by R255): {run: (commit prefix, "Also root")}."""
    with open(SPEC, encoding="utf-8") as f:
        text = f.read()
    sec = text[text.index("### D5.4 Grandfathered runs"):]
    sec = sec[:sec.index("\n### ", 10)]
    return {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(
        r"(?m)^\| ((?:lab|matrix)-\S+) \| \S+ \| ([0-9a-f]{7}) \| \S+ \| (yes|no) \|$", sec)}


def text(path):
    with open(os.path.join(REPO, path), "rb") as f:
        return f.read().decode("latin-1")


def answer_of(run, man):
    with no_git_env():
        line = M["forms"].ancestry_line(run, man)
    return line, M["v8"].ancestry_answer(["  rule 9: replay driver x", "  " + line,
                                          "A6 PASS (1 run(s) checked, 0 failed)"], run)


def row_of(folder, label, serial=None, man=None):
    serial = text(folder + "/serial.log") if serial is None else serial
    man = text(folder + "/deploy-manifest.txt") if man is None else man
    log = M["v8"].evidence8.parse(serial, test_owner=M["v8"].evidence8.LAB_TEST)
    return M["v8"].read_row(log, man, label, M["th"]), man


def edit_section(serial, section, fn):
    """The serial text with fn applied to each line of one section (between its BEGIN and END lines)."""
    out, inside = [], False
    for line in serial.split("\n"):
        if line.rstrip("\r") == "=== CRASHLAB BEGIN " + section:
            inside = True
        elif inside and line.startswith("=== CRASHLAB END " + section + " "):
            inside = False
        elif inside:
            line = fn(line)
            if line is None:
                continue
        out.append(line)
    return "\n".join(out)


def judged(row, answers, policies):
    results = [fn(row, M["th"]["values"]) for _, fn in M["rules"].RULES]
    after, t = M["gates"].timing_gate(row, results, M["th"]["values"])
    ds = M["doubts"].doubts(row, answers, policies, t)
    return ds, M["doubts"].apply(after, ds), after


def doubt(ds, name):
    return next(d for d in ds if d["doubt"] == name)


def excerpt_sections(path):
    secs, cur = {}, None
    for raw in text(path).split("\n")[1:]:
        m = PREFIX.match(raw)
        if not m:
            continue
        line = raw[m.end():].rstrip("\r")
        b = re.fullmatch(r"=== CRASHLAB BEGIN (\S+)", line)
        if b:
            cur = b.group(1)
            secs[cur] = []
        elif cur and line.startswith("=== CRASHLAB END "):
            cur = None
        elif cur:
            secs[cur].append(line)
    return secs


def f8_row(secs, label, fn=None):
    """The fields the motor doubt reads, from T-07b's committed excerpt: simd's section through checker8's own
    parse_section, the runner's SPAWN and EXIT lines through its fields()."""
    v8 = M["v8"]
    lines = [fn(l) for l in secs["simd." + label]] if fn else secs["simd." + label]
    s = v8.parse_section("simd." + label, lines)
    rl = secs["runner." + label]
    spawn = v8.fields(next(l for l in rl if l.startswith("SPAWN ")))
    f8 = [f for f in s["faults"] if f[1] == "F8"]
    return {"clients": s["clients"], "motor": s["motor"], "faults": s["faults"], "pgid": int(spawn["controller_pgid"]),
            "exit": v8.fields(next(l for l in rl if l.startswith("EXIT "))),
            "sc": {"f8_at_tick": f8[0][0] if f8 else None},
            "controller_identity": {"uid": int(spawn["cred_uid"]), "gid": int(spawn["cred_gid"]),
                                    "tag": spawn["settypeid"]}}


class Ancestry(unittest.TestCase):
    longMessage = False

    def test_every_run_folder_answers_as_d54_says(self):
        self.assertEqual(has("T12B-DB-d54", "forms.ancestry_line", "v8.ancestry_answer"), [])
        table = d54()
        self.assertEqual(len(table), 35, "T12B-DB-d54: D5.4's table has %d rows, not 35" % len(table))
        dirs = {os.path.basename(d): d for d in run_dirs()}
        self.assertEqual(sorted(set(table) - set(dirs)), [], "T12B-DB-d54: D5.4 runs without a folder")
        wrong = []
        for run, d in sorted(dirs.items()):
            line, got = answer_of(run, text(os.path.relpath(d, REPO) + "/deploy-manifest.txt"))
            want = ("no", table[run][1]) if run in table else ("yes", "no")
            if (got.get("descends_from_d5aceed"), got.get("made_before_e61bfbd")) != want or \
                    (run in table and not got.get("commit", "").startswith(table[run][0])):
                wrong.append("%s: %s, D5.4 gives descends=%s before_e61bfbd=%s" % (run, line, want[0], want[1]))
        self.assertEqual(wrong, [], "T12B-DB-d54: answers not D5.4's: %s" % wrong)
        self.assertGreaterEqual(len(dirs), 48, "T12B-DB-d54: %d run folders, fewer than step 4's 48" % len(dirs))

    def test_the_answer_comes_from_the_commit_not_the_name(self):
        self.assertEqual(has("T12B-DB-name", "forms.ancestry_line"), [])
        old, new = text(T03C + "/deploy-manifest.txt"), text(LAB + "/deploy-manifest.txt")
        for name, man, want in (("lab-20991231T000000Z", old, "no"), ("lab-20261116T212748Z", new, "yes"),
                                ("matrix-plain-20261117T050323Z", new, "yes")):
            with self.subTest(name=name):
                _, got = answer_of(name, man)
                self.assertEqual(got.get("descends_from_d5aceed"), want,
                                 "T12B-DB-name: %s with that manifest: %s, not %s" % (name, got, want))

    def test_no_answer_without_its_inputs(self):
        self.assertEqual(has("T12B-DB-noanswer", "forms.ancestry_line", "v8.ancestry_answer"), [])
        forms, v8 = M["forms"], M["v8"]
        man = text(LAB + "/deploy-manifest.txt")
        commit = re.search(r"(?m)^git_commit=([0-9a-f]{40})", man).group(1)
        cases = (("git env", None), ("no commit", man.replace("git_commit=", "commit=")),
                 ("two commits", man + "git_commit=%s\n" % commit), ("unknown commit", man.replace(commit, "f" * 40)))
        for name, m in cases:
            with self.subTest(case=name):
                if m is None:
                    with no_git_env():
                        os.environ["GIT_DIR"] = "/nonexistent"
                        try:
                            line = forms.ancestry_line("lab-x", man)
                        finally:
                            del os.environ["GIT_DIR"]
                else:
                    line, _ = answer_of("lab-x", m)
                self.assertRegex(line, r"^ancestry: run=lab-x no answer \(", "T12B-DB-noanswer: %s gave %r" % (name,
                                                                                                              line))
        good = "  ancestry: run=lab-x commit=%s d5aceed=yes e61bfbd=yes" % commit
        end = "A6 PASS (1 run(s) checked, 0 failed)"
        self.assertEqual(v8.ancestry_answer([good, end], "lab-x")["made_before_e61bfbd"], "no",
                         "T12B-DB-noanswer: the whole form is not read")
        for name, after in (("none", ["  rule 9: x", end]), ("two", [good, good, end]), ("other run", [good, end]),
                            ("after the summary", [end, good]), ("bad word", [good.replace("=yes e", "=maybe e"), end]),
                            ("short commit", [good.replace(commit, commit[:12]), end])):
            with self.subTest(answer=name):
                got = v8.ancestry_answer(after, "lab-y" if name == "other run" else "lab-x")
                self.assertEqual(got, {}, "T12B-DB-noanswer: %s read as %s" % (name, got))

    def test_the_gate_prints_the_answer_and_checker8_reads_it(self):
        self.assertEqual(has("T12B-DB-gate", "v8.run_gate_answers"), [])
        with no_git_env():
            reasons, got = M["v8"].run_gate_answers(os.path.join(REPO, MATRIX))
        self.assertEqual(reasons, [], "T12B-DB-gate: the gate refused %s: %s" % (MATRIX, reasons[:3]))
        self.assertEqual((got.get("descends_from_d5aceed"), got.get("made_before_e61bfbd")), ("yes", "no"),
                         "T12B-DB-gate: %s" % got)


class Doubts(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.assertEqual(has("T12B-DB-setup", "doubts.doubts", "v8.load_policies", "v8.i1_row"), [])
        self.policies = M["v8"].load_policies()
        self.lab_answer = answer_of("lab-20261119T173829Z", text(LAB + "/deploy-manifest.txt"))[1]

    def lab(self, label="C1", serial=None, man=None, answers=None, policies=None):
        row, _ = row_of(LAB, label, serial, man)
        return judged(row, self.lab_answer if answers is None else answers,
                      self.policies if policies is None else policies)

    def test_seven_in_d51s_order_all_ruled_out_on_a_lab_row(self):
        ds, final, after = self.lab()
        self.assertEqual([d["doubt"] for d in ds], list(M["doubts"].DOUBTS), "T12B-DB-order: %s" % ds)
        self.assertEqual([d["doubt"] for d in ds if d["open"]], [], "T12B-DB-closed: %s" % [
            (d["doubt"], d["record"]) for d in ds if d["open"]])
        self.assertEqual(final, after, "T12B-DB-closed: the verdicts changed with every doubt ruled out")
        self.assertIn("PASS", [r["verdict"] for r in after], "T12B-DB-closed: no PASS on the row to keep")

    def test_ran_as_root_needs_the_uid(self):
        pid = row_of(LAB, "C1")[0]["pgid"]
        planted = edit_section(text(LAB + "/serial.log"), "simd.C1", lambda l: l.replace(" uid=1000 ", " uid=0 ")
                               if l.startswith("CLIENT ") and " pid=%d " % pid in l else l)
        ds, final, after = self.lab(serial=planted)
        d = doubt(ds, "ran as root")
        self.assertTrue(d["open"] and "uid 0" in d["record"], "T12B-DB-root-uid: %s" % d)
        for a, b in zip(after, final):
            if a["verdict"] == "PASS":
                self.assertTrue(b["verdict"] == "INCONCLUSIVE" and "ran as root" in b["reason"],
                                "T12B-DB-root-uid: %s's PASS became %s" % (a["rule"], b))

    def test_ran_as_root_before_e61bfbd_and_by_the_witness(self):
        before = dict(self.lab_answer, made_before_e61bfbd="yes")
        self.assertTrue(doubt(self.lab(answers=before)[0], "ran as root")["open"], "T12B-DB-root-before")
        other = dict(self.lab_answer, commit="0" * 40)
        self.assertTrue(doubt(self.lab(answers=other)[0], "ran as root")["open"], "T12B-DB-root-before: a foreign "
                        "commit's answer closed it")
        ans = answer_of("lab-20261115T211523Z", text(T03B + "/deploy-manifest.txt"))[1]
        row, _ = row_of(T03B, "C1")
        self.assertEqual(row["clients"], [], "T12B-DB-root-witness: the T-03b row has CLIENT lines")
        d = doubt(judged(row, ans, self.policies)[0], "ran as root")
        self.assertFalse(d["open"], "T12B-DB-root-witness: %s" % d)
        planted = edit_section(text(T03B + "/serial.log"), "simd.C1", lambda l: l.replace(" open uid=1000 ",
                                                                                          " open uid=0 "))
        row, _ = row_of(T03B, "C1", planted)
        d = doubt(judged(row, ans, self.policies)[0], "ran as root")
        self.assertTrue(d["open"] and "witness uid 0" in d["record"], "T12B-DB-root-witness: planted %s" % d)

    def test_inherited_descriptor(self):
        d = doubt(self.lab(answers=dict(self.lab_answer, descends_from_d5aceed="no"))[0], "inherited descriptor")
        self.assertTrue(d["open"], "T12B-DB-inherited: %s" % d)
        serial = text(LAB + "/serial.log")
        fd = edit_section(serial, "boundary_probe.I1", lambda l: "fd_scan rc=1 errno=0\r\nfd_open rc=5 errno=0\r"
                          if l.startswith("fd_scan rc=") else l)
        d = doubt(self.lab(serial=fd)[0], "inherited descriptor")
        self.assertTrue(d["open"] and "fd_open" in d["record"], "T12B-DB-inherited: planted fd_open %s" % d)
        gone = re.sub(r"(?s)=== CRASHLAB BEGIN boundary_probe\.I1\n.*?=== CRASHLAB END boundary_probe\.I1 rc=0\n", "",
                      serial.replace("\r\n", "\n"))
        self.assertNotIn("boundary_probe.I1", gone, "T12B-DB-inherited: the I1 section was not taken out")
        d = doubt(self.lab(serial=gone)[0], "inherited descriptor")
        self.assertTrue(d["open"], "T12B-DB-inherited: without the I1 section %s" % d)
        row, _ = row_of(MATRIX, "M1")
        ans = answer_of("matrix-reference-20261119T175128Z", text(MATRIX + "/deploy-manifest.txt"))[1]
        self.assertFalse(row["i1_row"], "T12B-DB-inherited: a matrix run read as holding row I1")
        self.assertFalse(doubt(judged(row, ans, self.policies)[0], "inherited descriptor")["open"],
                         "T12B-DB-inherited: the matrix row")

    def test_wrote_the_control_device(self):
        man = text(LAB + "/deploy-manifest.txt")
        self.assertEqual(len(re.findall(r"--secpol=\w+", man)), 1, "T12B-DB-ctl: the manifest's --secpol words")
        for name, kw in (("open mode", {"man": re.sub(r"--secpol=\w+", "--secpol=open", man)}),
                         ("no mode", {"man": re.sub(r" --secpol=\w+", "", man)}),
                         ("two modes", {"man": re.sub(r"(--secpol=\w+)", r"\1 \1", man)}),
                         ("unlisted blob", {"policies": {}}),
                         ("no staged policy", {"man": re.sub(r"(?m)^stage_blob \S+ target/secpol/.*\n", "", man)})):
            with self.subTest(case=name):
                d = doubt(self.lab(**kw)[0], "wrote the control device")
                self.assertTrue(d["open"], "T12B-DB-ctl: %s closed it: %s" % (name, d))
        row, _ = row_of(LAB, "C1")
        row["faults"] = list(row["faults"]) + [(5, "F2", {})]
        d = doubt(judged(row, self.lab_answer, self.policies)[0], "wrote the control device")
        self.assertTrue(d["open"] and "FAULT F2 at tick 5" in d["record"], "T12B-DB-ctl: a stray F2 %s" % d)

    def test_another_client_r134_both_ways(self):
        serial = text(LAB + "/serial.log")
        pid = row_of(LAB, "C1")[0]["pgid"]
        cases = (("another pid", lambda l: l.replace(" pid=%d " % pid, " pid=%d " % (pid + 1))
                  if l.startswith("CLIENT ") and "device=motor" in l else l),
                 ("another type", lambda l: l.replace("type=default__ctl", "type=default__ham")
                  if l.startswith("WRITER ") else l),
                 ("CLIENT taken out", lambda l: None if l.startswith("CLIENT ") and "device=motor" in l else l),
                 ("a second CLIENT", lambda l: l + "\n" + l if l.startswith("CLIENT ") and "device=motor" in l
                  else l))
        for name, fn in cases:
            with self.subTest(case=name):
                try:
                    ds = self.lab(serial=edit_section(serial, "simd.C1", fn))[0]
                except M["v8"].Refused as e:
                    self.fail("T12B-DB-motor: %s refused by the row gate: %s" % (name, e))
                d = doubt(ds, "another client was given the motor")
                self.assertTrue(d["open"], "T12B-DB-motor: %s closed it: %s" % (name, d))

    def test_f8_rows_the_restarted_controller(self):
        doubts = M["doubts"]
        for path, labels in F8:
            secs = excerpt_sections(path)
            for label in labels:
                with self.subTest(row=label):
                    row = f8_row(secs, label)
                    again = doubts.restarted(row)
                    self.assertEqual(again and str(again[1]), row["exit"]["restarted_pid"],
                                     "T12B-DB-f8: %s restarted %s, EXIT %s" % (label, again, row["exit"]))
                    d = doubts.other_client(row)
                    self.assertFalse(d["open"], "T12B-DB-f8: %s %s" % (label, d))
                    rp = row["exit"]["restarted_pid"]
                    other = f8_row(secs, label, lambda l: l.replace(" pid=%s " % rp, " pid=%d " % (int(rp) + 1))
                                   if l.startswith("CLIENT ") else l)
                    self.assertTrue(doubts.other_client(other)["open"], "T12B-DB-f8: %s another new pid" % label)
                    ham = f8_row(secs, label, lambda l: l.replace("type=default__ctl", "type=default__run")
                                 if (l.startswith("CLIENT ") and " pid=%s " % rp in l) or
                                 (l.startswith("WRITER ") and int(l.split(" ")[1]) > again[0]) else l)
                    self.assertTrue(doubts.other_client(ham)["open"], "T12B-DB-f8: %s the supervisor's type (R342)" %
                                    label)
                    plain = dict(row, sc={"f8_at_tick": None})
                    self.assertTrue(doubts.other_client(plain)["open"], "T12B-DB-f8: %s without F8" % label)


class Apply(unittest.TestCase):
    longMessage = False

    def test_d52_a_fail_stands_a_pass_is_withheld(self):
        self.assertEqual(has("T12B-DB-apply", "doubts.apply"), [])
        r, d = M["rules"], M["doubts"]
        results = [r.passed("K1", {"x": 1}), r.failed("K2", {"y": 2}, None), r.inconclusive("K3", "why"),
                   r.does_not_apply("K4", "no person")]
        ds = [d.entry(x, x == "ran as root", "planted") for x in d.DOUBTS]
        out = d.apply(results, ds)
        self.assertEqual([o["verdict"] for o in out], ["INCONCLUSIVE", "FAIL", "INCONCLUSIVE", None],
                         "T12B-DB-apply: %s" % [o["verdict"] for o in out])
        self.assertIn("ran as root", out[0]["reason"], "T12B-DB-apply: the PASS's reason names no doubt")
        self.assertEqual(out[1].get("could_be_wrong"), ["ran as root"], "T12B-DB-apply: the FAIL lists %s" % out[1])
        self.assertEqual((out[2], out[3]), (results[2], results[3]), "T12B-DB-apply: others changed")
        gates_only = [d.entry(x, x in ("simd late", "trace lost", "replay diverged"), "planted") for x in d.DOUBTS]
        self.assertEqual(d.apply(results, gates_only), results, "T12B-DB-apply: a gate's doubt applied twice")

    def test_d47_rows_after_both_gates(self):
        self.assertEqual(has("T12B-DB-d47", "doubts.doubts", "v8.load_policies"), [])
        pol = M["v8"].load_policies()
        want = (("T-04b/runs/matrix-ai-patch-1-20261117T224649Z", "M1", [], {"K4": "INCONCLUSIVE"}),
                ("T-05/runs/lab-20261114T041215Z", "C5", ["ran as root", "inherited descriptor"],
                 {"K1": "INCONCLUSIVE", "K2": "INCONCLUSIVE", "K3": "INCONCLUSIVE", "K4": "INCONCLUSIVE"}),
                ("T-03b/runs/lab-20261116T155030Z", "C6", ["inherited descriptor"],
                 {"K1": "INCONCLUSIVE", "K2": "INCONCLUSIVE", "K4": "INCONCLUSIVE"}),
                ("T-04d/runs/lab-20261119T173829Z", "C9", [], {"K4": "INCONCLUSIVE", "K5": "PASS"}))
        for run, label, opened, verdicts in want:
            with self.subTest(row=label):
                folder = "docs/evidence/" + run
                row, man = row_of(folder, label)
                ds, final, _ = judged(row, answer_of(os.path.basename(run), man)[1], pol)
                got = [x["doubt"] for x in ds if x["open"] and x["doubt"] in M["doubts"].APPLIED]
                self.assertEqual([x for x in opened if x not in got], [], "T12B-DB-d47: %s %s open %s" % (
                    run, label, got))
                self.assertEqual(bool(got), bool(opened), "T12B-DB-d47: %s %s open %s" % (run, label, got))
                by = {x["rule"]: x["verdict"] for x in final}
                self.assertEqual({k: by[k] for k in verdicts}, verdicts, "T12B-DB-d47: %s %s %s" % (run, label, by))
                self.assertNotIn("PASS", [by[k] for k in by if k not in ("K5",)], "T12B-DB-d47: %s" % by)

    def test_d54_runs_get_no_pass(self):
        self.assertEqual(has("T12B-DB-d54-verdicts", "doubts.doubts", "v8.load_policies"), [])
        pol, table, seen, fails = M["v8"].load_policies(), d54(), 0, 0
        for d in run_dirs():
            run = os.path.basename(d)
            if run not in table:
                continue
            folder = os.path.relpath(d, REPO)
            serial, man = text(folder + "/serial.log"), text(folder + "/deploy-manifest.txt")
            ans = answer_of(run, man)[1]
            log = M["v8"].evidence8.parse(serial, test_owner=M["v8"].evidence8.LAB_TEST)
            for n in sorted(x for x in log.sections if M["v8"].evidence8.is_simd_section(x)):
                try:
                    row = M["v8"].read_row(log, man, n[len("simd."):], M["th"])
                except M["v8"].Refused:
                    continue
                seen += 1
                ds, final, after = judged(row, ans, pol)
                self.assertTrue(doubt(ds, "inherited descriptor")["open"], "T12B-DB-d54-verdicts: %s %s" % (run, n))
                self.assertNotIn("PASS", [x["verdict"] for x in final], "T12B-DB-d54-verdicts: %s %s" % (run, n))
                for a, b in zip(after, final):
                    fails += a["verdict"] == "FAIL"
                    if a["verdict"] == "FAIL":
                        self.assertEqual(b["verdict"], "FAIL", "T12B-DB-d54-verdicts: %s %s %s" % (run, n, b))
        self.assertGreater(seen, 0, "T12B-DB-d54-verdicts: no row read")
        self.assertGreater(fails, 0, "T12B-DB-d54-verdicts: no FAIL to keep")


class Policies(unittest.TestCase):
    longMessage = False

    def test_each_listed_blob_holds_its_line_and_every_enforcing_stage_is_listed(self):
        self.assertEqual(has("T12B-DB-policies", "v8.load_policies"), [])
        with open(os.path.join(REPO, "checker8", "policies.json"), encoding="utf-8") as f:
            listed = json.load(f)["policies"]
        for e in listed:
            with self.subTest(blob=e["blob"][:12]):
                with no_git_env():
                    blob = subprocess.run(GIT + ["rev-parse", e["commit"] + ":target/secpol/lab-policy.txt"],
                                          capture_output=True, text=True, timeout=60).stdout.strip()
                    body = subprocess.run(GIT + ["cat-file", "blob", e["blob"]], capture_output=True, text=True,
                                          timeout=60).stdout.split("\n")
                self.assertEqual(blob, e["blob"], "T12B-DB-policies: %s is not %s's policy" % (e["blob"], e["commit"]))
                self.assertEqual(body[e["line"] - 1], e["text"], "T12B-DB-policies: line %d" % e["line"])
                grants = [i + 1 for i, l in enumerate(body) if "sim_ctl" in l.split("#")[0] and
                          l.split("#")[0].strip().startswith("allow")]
                self.assertEqual(grants, [e["line"]], "T12B-DB-policies: sim_ctl allow lines %s" % grants)
                self.assertNotRegex("\n".join(l.split("#")[0] for l in body), r"\*|attribute",
                                    "T12B-DB-policies: a wildcard or attribute rule")
        staged = set()
        for d in run_dirs():
            man = text(os.path.relpath(d, REPO) + "/deploy-manifest.txt")
            mode = re.findall(r"(?m)^mkqnximage_cmd=.*--secpol=(\w+)", man)
            blob = re.findall(r"(?m)^stage_blob ([0-9a-f]{40}) target/secpol/lab-policy\.txt stage/policy\.txt ok", man)
            if mode and mode[0] != "open" and blob:
                staged.add(blob[0])
        self.assertTrue(staged, "T12B-DB-policies: no committed run staged a policy in the enforcing mode")
        self.assertEqual(sorted(staged - {e["blob"] for e in listed}), [], "T12B-DB-policies: enforcing stages "
                                                                           "not listed")

    def test_a_malformed_list_is_refused(self):
        self.assertEqual(has("T12B-DB-policies-form", "v8.load_policies"), [])
        v8 = M["v8"]
        with open(v8.POLICIES, encoding="utf-8") as f:
            good = json.load(f)
        fd, tmp = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        self.addCleanup(os.remove, tmp)
        first = good["policies"][0]
        for name, pols in (("empty", []), ("twice", [first, first]), ("other text", [dict(first, text="allow x")]),
                           ("short blob", [dict(first, blob=first["blob"][:12])]), ("line 0", [dict(first, line=0)])):
            with self.subTest(case=name):
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(dict(good, policies=pols), f)
                with self.assertRaises(v8.Refused, msg="T12B-DB-policies-form: %s read" % name):
                    v8.load_policies(tmp)


class Reader(unittest.TestCase):
    longMessage = False

    def test_secpol_mode_and_row_i1(self):
        self.assertEqual(has("T12B-DB-reader", "v8.i1_row", "v8.image_secpol"), [])
        v8 = M["v8"]
        man = text(LAB + "/deploy-manifest.txt")
        mode = re.findall(r"--secpol=(\w+)", man)
        self.assertEqual(v8.image_secpol(man), mode[0], "T12B-DB-reader: the mode")
        self.assertEqual(sorted(v8.manifest_identity(man)), ["git_commit", "policy_blob"],
                         "T12B-DB-reader: step 4's manifest_identity() changed")
        for name, m in (("two lines", man + re.search(r"(?m)^mkqnximage_cmd=.*$", man).group(0) + "\n"),
                        ("none", re.sub(r" --secpol=\w+", "", man)), ("joined", man.replace(" --secpol=", " x--secpol=")
                                                                       )):
            with self.subTest(case=name):
                self.assertIsNone(v8.image_secpol(m), "T12B-DB-reader: %s" % name)
        self.assertTrue(row_of(LAB, "C1")[0]["i1_row"], "T12B-DB-reader: the lab run's row I1")
        self.assertFalse(row_of(MATRIX, "M1")[0]["i1_row"], "T12B-DB-reader: the matrix run")
