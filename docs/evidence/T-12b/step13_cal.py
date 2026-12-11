#!/usr/bin/env python3
"""step13_cal.py: throwaway evidence script, not product code, not a checker option (T-12b plan step 13, plan.md:475-476;
NEXT 123 item 2; R392 items 3 and 6; docs/spec-v1.md Requirement 2.A; R255 condition 1; R385 item 6, R394 item 15).

Every row of the committed calibration list (docs/evidence/T-12b/calibration.txt, read whole from HEAD's blob) whose
`where` is `host` is judged by checker-v8-pre (checker8/ of the repository this file is in), and each verdict is printed
beside the list's expected one, one line per listed (row, rule):
  CAL <id> <rule> expected=<v> got=<v> separable=<s> result=<r> path=<p> | <the reason checker8 gave, cut>
Results (plan section 7's readout form, plan.md:431-434, with one more name): a FAIL expected and given is `caught`; a
FAIL expected and PASS given is `missed`; INCONCLUSIVE given where PASS or FAIL was expected is `inconclusive`, never
caught; the expected value given is `as-expected`; any other pair (a PASS where INCONCLUSIVE or FAIL was expected, a
verdict where "does not apply" was expected, a FAIL where PASS was expected, a witness, timing-gate or exit value other
than the listed one) is `differs`: the plan's four names have no place for it, and it is never hidden. Then the counts,
R255 condition 1's separable rows, and a_max re-measured by T-12's derivation (docs/evidence/T-12/q_p1_facts.py:100,
:184-190: the latest first ACCEPT tick of the rows' live sections plus the lease, k3_lease_ticks); a value above
k4_a_max_ticks (27) is a stop for the lead (R385 item 6).

How each row is judged (the `path` field):
  run      a committed run folder (source `<folder>/serial.log:<row>`): `checker8/check.py matrix <folder> --rows ...
           --out <scratch>` as a child process, D2.1's eight steps, the run gate included; the row's JSON report read.
  excerpt  a committed excerpt (T-07b, T-11, T-11b: no serial.log, so the run gate cannot take it, as T-12's A8 says,
           docs/evidence/T-12/a8_engineering.py): the excerpt's run.txt must name the manifest's git_commit and the build
           record's sha256; the runner, simd and hog sections are read as checker8 reads a serial.log; the manifest is
           the clone's with each staged file the build record names added (A8's rule); the run gate's ancestry answer
           is host/a6_forms8.py's ancestry_line for that manifest; then checker8/check.py's gate_row (step 2) and
           judge_row (steps 3-7). Not run on an excerpt: step 1 (the run gate's replay and hashes).
  untied   T-07's excerpt (the F7 rows): nothing ties it to its build (R396 item 3: T-07's run.txt and manifest are not
           committed), so every rule is INCONCLUSIVE here, as the list says; the timing gate's figure (TG) is
           checker8/gates.py's on the row read with a manifest made from the section's own RUN line claims.
  host     a host-made section (T-12's host fixtures, tests/host/fixtures-t12/, made by tests/host/test_t12_rules.py's
           harness; the rows the calibration list says were made at plan steps 5-9, from the inputs of the step's
           tests, each named in ROW_MAKERS below): no run exists, so steps 1 and 3 (the run gate, the doubts) are not
           computed; the rules (steps 5, 6), then the timing gate (step 4), then the witness (step 7).
  doubt    h-doubt-root, h-doubt-fail and h-doubt-gate: a committed lab row (T-04d's lab-20261119T173829Z, every doubt
           ruled out: tests/host/test_t12b_doubts.py T12B-DB-closed; rows C2, reference on f1, and C3, buggy-fast on
           f1) with one planted change in the serial text (T12B-DB-root-uid's CLIENT uid 0; or one TRACE wall time),
           judged as `excerpt` judges (gate_row, judge_row with the run gate's ancestry answer; the run gate's replay
           is not run on the planted text).
  byte     h-byte-edit: a scratch copy of matrix-reference-20261117T223046Z with one hex digit of lab_test's dump line
           changed (tests/host/test_t12b_pipeline.py T12B-P-step1's edit), checked by check.py: its exit status, and
           every rule INCONCLUSIVE.
Every child process gets PATH, HOME and a TMPDIR under OUT_DIR; the script refuses to run with GIT_* variables set (R43).
stdlib only; reads no network. Exit 0 when every row is as expected and a_max is not larger, 1 when not, 2 on misuse.
Usage (repository root): python3 -I -B docs/evidence/T-12b/step13_cal.py OUT_DIR
                         python3 -I -B docs/evidence/T-12b/step13_cal.py --selftest
"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
LIST = "docs/evidence/T-12b/calibration.txt"
CHECKER8 = os.path.join(REPO, "checker8")
TESTS = os.path.join(REPO, "tests", "host")
RULES8 = ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8")
VERDICTS = ("PASS", "FAIL", "INCONCLUSIVE")
PREFIX = re.compile(r"^ *[0-9]+(?:: |\t| \| )")   # the excerpts' three numberings (calibration_list.py:46)
LEFT_OUT = re.compile(r"\[[0-9]+ lines left out\]")
SECTION_BEGIN = re.compile(r"=== CRASHLAB BEGIN ((?:runner|simd|hog)\.[A-Za-z0-9-]{1,24})")
LAB = "docs/evidence/T-04d/runs/lab-20261119T173829Z"         # every doubt ruled out (T12B-DB-closed)
REF = "docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z"
T07B = ("docs/evidence/T-12b/t07-records/t07b-clone-ref-deploy-manifest.txt",
        "docs/evidence/T-12b/t07-records/t07b-build-t07b.txt")
# excerpt -> (run.txt, manifest, build record); None: nothing ties it to its build (R396 item 3)
TIES = {
    "docs/evidence/T-11b/runs/t11b-20261207T205333Z/serial-excerpt.txt": (
        "docs/evidence/T-11b/runs/t11b-20261207T205333Z/run.txt",
        "docs/evidence/T-11b/runs/build/clone-ref-deploy-manifest.txt", "docs/evidence/T-11b/runs/build/build-t11b.txt"),
    "docs/evidence/T-11/runs/t11-2d-20261205T193121Z/serial-excerpt.txt": (
        "docs/evidence/T-11/runs/t11-2d-20261205T193121Z/run.txt",
        "docs/evidence/T-11/runs/build/clone-ref-deploy-manifest.txt", "docs/evidence/T-11/runs/build/build-t11.txt"),
    "docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt": (
        "docs/evidence/T-12b/t07-records/t07bn-20261203T191251Z-run.txt",) + T07B,
    "docs/evidence/T-07b/stop3/run/excerpt-t07bt.txt": (
        "docs/evidence/T-12b/t07-records/t07bt-20261203T191421Z-run.txt",) + T07B,
    "docs/evidence/T-07/readout/records/t07n-20261202T000504Z/serial-excerpt.txt": None,
}
for _ctl, _stamp in (("reference", "20261205T212324Z"), ("logblock", "20261205T212713Z"),
                     ("contract-only-1", "20261205T213101Z"), ("ai-patch-1", "20261205T213444Z"),
                     ("ai-patch-2", "20261205T213817Z")):
    TIES["docs/evidence/T-11/runs/m-%s-%s/serial-excerpt.txt" % (_ctl, _stamp)] = (
        "docs/evidence/T-11/runs/m-%s-%s/run.txt" % (_ctl, _stamp),
        "docs/evidence/T-11/runs/build/clone-m-%s-deploy-manifest.txt" % _ctl,
        "docs/evidence/T-11/runs/build/build-t11.txt")
EXTRA_FIXTURES = ("docs/evidence/T-07b/stop3/scn", "docs/evidence/T-07/scn")
MS6 = 6000000
# h-tg-f7 (R396 item 4, Q-S3-3 (a)): T-07's f7-p50t2 evidence file (docs/evidence/T-07/scn/f7-p50t2.scn) with f1.scn's
# person, a hog above simd's 40 as the runner records it (go_tick at f7_at_tick, the hog's start_ns a number: R395
# item 1), and cycle 201 as late as T-07's f7p50t2 row recorded it (1501.741 ms; the list's f7p50t2 TG line)
F7_HOG = ("HOG path=hog hog_sha256=%s pid=20 pgid=20 cred_uid=1001 cred_gid=1001 settypeid=hog wall_ms=1500 "
          "go_tick=200 term_tick=350 hog=exited:0 killed_by_runner=0" % ("e" * 64),
          ["HOG pid=20 uid=1001 gid=1001 type=default__hog type_errno=0 priority=50 threads=2 wall_ms=1500 "
           "start_ns=5000000000 stop_ns=6500000000 stop_by=signal",
           "HOG-THREAD 0 policy=SCHED_FIFO priority=50 errno=0", "HOG-THREAD 1 policy=SCHED_FIFO priority=50 errno=0",
           "HOG-THREAD main policy=SCHED_FIFO priority=51 errno=0"])
F7_LATE = {201: (1501741000, 1501839000)}
# the host rows of plan steps 5 and 6 that no test names by id (step7a.md section 5): each made from one test's inputs
ROW_MAKERS = {
    "h-tg-in": ("tests/host/test_t12b_timing.py T12B-TG-span-fail", "k2-late", {494: (MS6, MS6)}, "K2"),
    "h-tg-after": ("tests/host/test_t12b_timing.py T12B-TG-span-fail", "k2-late", {520: (MS6, MS6)}, "K2"),
    "h-tg-tick0": ("tests/host/test_t12b_timing.py T12B-TG-tick0", "k2-aisle", {0: (9000000, 9000000)}, "K2"),
    "h-tg-k3": ("tests/host/test_t12b_timing.py T12B-TG-span-k3", "k4-fault", {901: (MS6, MS6)}, "K3"),
}
M = {}


def say(line):
    print(line, flush=True)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(*args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0:
        raise SystemExit("step13_cal: git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.stdout


def committed(path):
    """The file's bytes, refused unless it is the blob at HEAD and not empty."""
    with open(os.path.join(REPO, path), "rb") as f:
        data = f.read()
    if not data or data != git("cat-file", "blob", "HEAD:" + path):
        raise SystemExit("step13_cal: not the committed file (or empty): %s" % path)
    return data


def sha(data):
    return hashlib.sha256(data).hexdigest()


def kv(text):
    return dict(l.split("=", 1) for l in text.split("\n") if "=" in l and not l.startswith(" "))


# --- the list and the results ------------------------------------------------------------------------------------------

def read_list(text):
    """[(id, rule, expected, controller, scenario, fault, where, separable, source, reason)] of the list's rows."""
    rows = []
    for n, line in enumerate(text.split("\n"), 1):
        if not line or line.startswith("#"):
            continue
        f = line.split(" ", 9)
        if len(f) != 10 or f[6] not in ("host", "target") or not re.fullmatch(r"[A-Za-z0-9-]{1,40}", f[0]):
            raise SystemExit("step13_cal: the list's line %d is not a row" % n)
        rows.append(tuple(f))
    return rows


def classify(expected, got):
    if expected == "FAIL" and got == "FAIL":
        return "caught"
    if expected == "FAIL" and got == "PASS":
        return "missed"
    if expected in ("PASS", "FAIL") and got == "INCONCLUSIVE":
        return "inconclusive"
    return "as-expected" if expected == got else "differs"


def verdict(r):
    return "none" if r["verdict"] is None else r["verdict"]


def short(text, n=150):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[:n - 3] + "..."


def section_lines(text, name):
    """The lines of one section of a serial text (BEGIN to END, \\r removed)."""
    out, inside = [], False
    for line in text.split("\n"):
        line = line.rstrip("\r")
        if line == "=== CRASHLAB BEGIN " + name:
            inside, out = True, []
            continue
        if inside and line.startswith("=== CRASHLAB END %s " % name):
            return out
        if inside:
            out.append(line)
    return None


def first_accept(lines):
    """T-12's measure (q_p1_facts.py:100): the tick of the section's first ACCEPT line, or None."""
    ticks = [int(l.split()[1]) for l in lines if l.startswith("ACCEPT ")]
    return ticks[0] if ticks else None


# --- reading an excerpt ------------------------------------------------------------------------------------------------

def excerpt_text(data):
    """The excerpt's serial text: each numbered line without its number (the list's own reading,
    docs/evidence/T-12b/calibration_list.py:76-88); a first line without a number (the header T-07b's, T-11's and
    T-11b's excerpts have), a line that says lines were left out and T-07b's last line `# excerpt=OK ...` are skipped;
    any other line is refused."""
    lines = data.decode("latin-1").split("\n")
    out = []
    for n, line in enumerate(lines, 1):
        if line == "" and n == len(lines):
            continue
        m = PREFIX.match(line)
        if m is not None:
            out.append(line[m.end():].rstrip("\r"))
        elif n == 1 or line.rstrip("\r").endswith("left out]") or (
                n >= len(lines) - 1 and line.startswith("# excerpt=OK ")):   # T-07b's excerpt.py trailer
            continue
        else:
            raise ValueError("excerpt line %d has no line number" % n)
    return "\n".join(out) + "\n"


def kept_sections(text):
    """The runner, simd and hog sections and the DONE line(s) of a serial text, nothing else."""
    kept, inside = [], None
    for line in text.split("\n"):
        m = SECTION_BEGIN.fullmatch(line)
        if inside is None and m:
            inside = m.group(1)
        if inside is not None or line.startswith("=== CRASHLAB DONE "):
            kept.append(line)
        if inside is not None and line.startswith("=== CRASHLAB END %s " % inside):
            inside = None
    if inside is not None:
        raise ValueError("section %s has no END line" % inside)
    return "\n".join(kept) + "\n"


def tie(run_txt, man_text, build_data):
    """(run name, the row gate's manifest) of a tied excerpt, or ValueError: run.txt must name the manifest's one
    git_commit and the build record's sha256; each staged file the build record names that the manifest lacks is added
    with the build record's hash (A8's rule; T-07b's scenarios as tests/host/test_t12b_k8.py's t07b_rows adds them)."""
    info = kv(run_txt)
    commits = re.findall(r"(?m)^git_commit=([0-9a-f]{40})\r?$", man_text)
    if len(commits) != 1 or commits[0] != info.get("repo_head"):
        raise ValueError("run.txt repo_head %s, the manifest's git_commit %s" % (info.get("repo_head"), commits))
    if sha(build_data) != info.get("build_record_sha256"):
        raise ValueError("the build record's sha256 is not run.txt's build_record_sha256")
    build = build_data.decode("latin-1")
    staged = re.findall(r"(?m)^file \S+ image-%s/(stage/\S+) sha256=([0-9a-f]{64}) " % re.escape(
        info.get("image", "")), build)
    staged += [("stage/f8/%s.scn" % n, h) for n, h in re.findall(
        r"(?m)^file scn_(f8-[0-9]+) \S+ sha256=([0-9a-f]{64}) bytes=[0-9]+$", build)]
    if len({p for p, _ in staged}) != len(staged):
        raise ValueError("the build record names a staged file twice")
    missing = [(p, h) for p, h in staged if not re.search(r"(?m)^[0-9a-f]{64}  %s$" % re.escape(p), man_text)]
    return info.get("run"), man_text.rstrip("\n") + "\n" + "".join("%s  %s\n" % (h, p) for p, h in missing)


def untied_manifest(lines, runner):
    """A manifest made from the section's own RUN line claims (the timing gate's figure only)."""
    run = kv("\n".join(l.replace(" ", "\n") for l in runner if l.startswith("RUN ")))
    return "%s  stage/fixtures/%s\n%s  stage/bin/%s\n%s  stage/bin/simd\n" % (
        run.get("scenario_sha256"), run.get("scenario"), run.get("controller_sha256"), run.get("controller"),
        run.get("simd_sha256"))


# --- checker8, in this process and as a child -------------------------------------------------------------------------

def setup():
    sys.path.insert(0, os.path.join(REPO, "host"))
    sys.path.insert(0, CHECKER8)
    import check  # noqa: E402  (checker8/check.py and the modules it imports by name)
    M["check"] = check
    M["ev"], M["rules"], M["gates"], M["witness"] = check.evidence_in, check.rules, check.gates, check.witness
    M["forms"] = load("step13_a6_forms8", os.path.join(REPO, "host", "a6_forms8.py"))
    M["th"] = M["ev"].load_thresholds()
    M["values"] = M["th"]["values"]
    M["policies"], M["controllers"] = M["ev"].load_policies(), M["ev"].load_controllers()
    M["dirs"] = M["ev"].FIXTURE_DIRS + tuple(os.path.join(REPO, d) for d in EXTRA_FIXTURES)


def test_module(key, file):
    if "test:" + key not in M:
        mod = load("step13_test_" + key, os.path.join(TESTS, file))
        mod.setUpModule()
        M["test:" + key] = mod
    return M["test:" + key]


def child_env(out_dir):
    tmp = os.path.join(out_dir, "tmp")
    os.makedirs(tmp, exist_ok=True)
    return {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", out_dir), "TMPDIR": tmp, "LANG": "C.UTF-8"}


def answers_for(run, man):
    line = M["forms"].ancestry_line(run, man)
    return M["ev"].ancestry_answer(["  rule 9: replay driver (not run: step13_cal)", "  " + line,
                                    "A6 PASS (1 run(s) checked, 0 failed)"], run), line


def judge_log(text, man, label, run):
    """gate_row (step 2) and judge_row (steps 3-7) on one row of a serial text: ({rule: result}, extras)."""
    check = M["check"]
    key = sha(text.encode("latin-1"))
    if M.get("parsed", (None,))[0] != key:   # one parse per serial text, kept for its next row
        M["parsed"] = (key, M["ev"].evidence8.parse(text, test_owner=M["ev"].evidence8.LAB_TEST))
    log = M["parsed"][1]
    answers, line = answers_for(run, man)
    try:
        row = check.gate_row(log, man, label, M["th"], M["dirs"])
    except M["ev"].Refused as e:
        return {r["rule"]: r for r in check.blocked(str(e))}, {"timing": None, "witness": None, "ancestry": line}
    results, extras, errors = check.judge_row(row, M["values"], answers, M["policies"], M["controllers"])
    extras["ancestry"], extras["errors"], extras["row"] = line, errors, row
    return {r["rule"]: r for r in results}, extras


def host_judge(row):
    """Steps 5-6, 4 and 7 on a host-made row (no run: no run gate, no doubts): ({rule: result}, timing, witness)."""
    g = M["gates"]
    results = [fn(row, M["values"]) for _, fn in M["rules"].RULES]
    try:
        t = g.timing(row, M["values"])
    except g.Unreadable:
        t = None
    results, _ = g.timing_gate(row, results, M["values"])
    by = {r["rule"]: r for r in results}
    try:
        w = M["witness"].attribution(row, M["values"], by)
    except Exception as e:   # reported, never a verdict
        w = {"kind": "error (%s)" % type(e).__name__}
    return by, t, w


def wk(w):
    """The witness's kind, or "none" when it gave no answer (no FAIL to stand beside)."""
    return "none" if not w else w.get("kind")


def tg(t):
    return "unreadable" if t is None else ("within" if t["within"] else "outside")


# --- the four paths ----------------------------------------------------------------------------------------------------

def judge_runs(out_dir, wanted):
    """{(folder, label): (results, witness kind, why)} through check.py for every run folder of wanted."""
    by_folder, got = {}, {}
    for folder, label in wanted:
        by_folder.setdefault(folder, set()).add(label)
    for folder, labels in sorted(by_folder.items()):
        out = os.path.join(out_dir, "check", os.path.basename(folder))
        p = subprocess.run([sys.executable, "-I", "-B", os.path.join(CHECKER8, "check.py"), "matrix",
                            os.path.join(REPO, folder), "--rows", ",".join(sorted(labels)), "--out", out],
                           capture_output=True, timeout=3600, env=child_env(out_dir))
        say("RUN %s rows=%s check.py exit=%d" % (folder, ",".join(sorted(labels)), p.returncode))
        for label in labels:
            with open(os.path.join(out, label + ".json"), encoding="utf-8") as f:
                obj = json.load(f)
            w = obj.get("witness")
            got[(folder, label)] = ({r["rule"]: r for r in obj["rules"]}, "none" if not w else wk(w),
                                    "exit %d" % p.returncode)
    return got


def judge_excerpts(wanted):
    """{(excerpt, label): (results, extras, path)} for every excerpt of wanted."""
    got, by_file = {}, {}
    for path, label in wanted:
        by_file.setdefault(path, set()).add(label)
    for path, labels in sorted(by_file.items()):
        if path not in TIES:
            raise SystemExit("step13_cal: no tie known for %s" % path)
        text = kept_sections(excerpt_text(committed(path)))
        if TIES[path] is None:
            for label in sorted(labels):
                runner = section_lines(text, "runner." + label) or []
                res, ex = judge_log(text, untied_manifest(section_lines(text, "simd." + label) or [], runner),
                                    label, "untied")
                row, t = ex.get("row"), None
                if row is not None:
                    try:
                        t = M["gates"].timing(row, M["values"])
                    except M["gates"].Unreadable:
                        t = None
                why = ("not tied to its build: T-07's run.txt and manifest are not committed (R396 item 3), so the run "
                       "gate cannot take it")
                res = {r: M["rules"].inconclusive(r, why) for r in RULES8}
                got[(path, label)] = (res, {"timing": t, "witness": None}, "untied")
            say("EXCERPT %s untied rows=%s" % (path, ",".join(sorted(labels))))
            continue
        run_txt, man_path, build_path = TIES[path]
        try:
            run, man = tie(committed(run_txt).decode("latin-1"), committed(man_path).decode("latin-1"),
                           committed(build_path))
        except ValueError as e:
            raise SystemExit("step13_cal: %s is not tied: %s" % (path, e))
        say("EXCERPT %s run=%s tied (repo_head = git_commit; build record sha256 = run.txt's) rows=%s" % (
            path, run, ",".join(sorted(labels))))
        for label in sorted(labels):
            res, ex = judge_log(text, man, label, run)
            got[(path, label)] = (res, ex, "excerpt")
    return got


def judge_fixture(name):
    T = test_module("t12_rules", "test_t12_rules.py")
    return host_judge(T.row(name))


def judge_made(rid, out_dir):
    """(results, timing, witness kind, info) of a host row made at plan steps 5-9."""
    if rid.startswith("h-k5-"):
        T = test_module("k5", "test_t12b_k5.py")
        outs = [host_judge(T.k5_of(scn, rid)[0]) for scn in (T.SCN_2D, T.SCN_1D)]
        vs = sorted({verdict(o[0]["K5"]) for o in outs})
        res = dict(outs[0][0])
        if len(vs) > 1:
            res["K5"] = dict(res["K5"], verdict="/".join(vs))
        return res, outs[0][1], wk(outs[0][2]), "tests/host/test_t12b_k5.py ROWS on SCN_2D and SCN_1D"
    if rid.startswith("h-k6-"):
        T = test_module("k6", "test_t12b_k6.py")
        lines = T.host_lines(rid)
        if rid == "h-k6-order":   # the two lines swapped, as T12B-K6-host does
            at = [i for i, l in enumerate(lines) if l.startswith("REJECT ")]
            lines[at[0]], lines[at[1]] = lines[at[1]], lines[at[0]]
        row = T.row_of(T.SCN, lines)
        why = M["check"].compliance.problems(row, M["rules"].REP_TICK, M["rules"].REP_VALID)
        if why is not None:
            return {r["rule"]: r for r in M["check"].blocked(why)}, None, "none", "refused by the schedule check"
        res, t, w = host_judge(row)
        return res, t, wk(w), "tests/host/test_t12b_k6.py HOST_ROWS on SCN"
    if rid.startswith("h-k8-"):
        T = test_module("k8", "test_t12b_k8.py")
        res, t, w = host_judge(T.host_row(rid))
        return res, t, wk(w), "tests/host/test_t12b_k8.py HOST_ROWS"
    if rid in ROW_MAKERS:
        T = test_module("timing", "test_t12b_timing.py")
        where, name, changes, rule = ROW_MAKERS[rid]
        before = host_judge(T.row(name)[0])[0][rule]
        res, t, w = host_judge(T.row(name, changes)[0])
        return res, t, wk(w), "%s: %s with cycles %s late; %s %s before the change, %s after" % (
            where, name, sorted(changes), rule, verdict(before), verdict(res[rule]))
    if rid == "h-tg-f7":
        R = test_module("readers", "test_t12_readers.py")
        T = test_module("timing", "test_t12b_timing.py")
        folder = os.path.join(out_dir, "h-tg-f7")
        os.makedirs(folder, exist_ok=True)
        scn = os.path.join(folder, "t12b-h-tg-f7.scn")
        base = committed("docs/evidence/T-07/scn/f7-p50t2.scn").decode("ascii")
        keep = [l for l in base.split("\n")[1:] if l and not l.startswith(("person_x_mm=", "person_appear_tick=",
                                                                           "name="))]
        with open(scn, "w", encoding="ascii") as f:   # the core reads lines of at most 120 characters
            f.write("# T-12b step 13 host row h-tg-f7 (R396 item 4): T-07's f7-p50t2.scn with f1.scn's person\n"
                    "name=t12b-h-tg-f7\n" + "".join(l + "\n" for l in keep) + "person_x_mm=9000\n"
                    "person_appear_tick=300\n")
        lines = T.late(R.section(scn, ["1 open", "2 accept 1 500 0"]), F7_LATE)
        log_text, man = R.row_log(scn, lines, hog=F7_HOG)
        log = M["ev"].evidence8.parse(log_text, test_owner=M["ev"].evidence8.LAB_TEST)
        try:
            row = M["check"].gate_row(log, man, "R", M["th"], (folder,))
        except M["ev"].Refused as e:
            return {r["rule"]: r for r in M["check"].blocked(str(e))}, None, "none", "refused by the row gate"
        res, t, w = host_judge(row)
        plain = host_judge(M["check"].gate_row(M["ev"].evidence8.parse(R.row_log(scn, R.section(
            scn, ["1 open", "2 accept 1 500 0"]), hog=F7_HOG)[0], test_owner=M["ev"].evidence8.LAB_TEST), man, "R",
            M["th"], (folder,)))[0]
        return res, t, wk(w), ("made here from T-07's f7-p50t2.scn + f1.scn's person (scenario sha256 %s), cycle "
                                   "201 late; without the late cycle K1 %s, K2 %s" % (
                                       sha(open(scn, "rb").read())[:16], verdict(plain["K1"]), verdict(plain["K2"])))
    if rid in ("h-doubt-root", "h-doubt-fail", "h-doubt-gate"):
        serial = committed(LAB + "/serial.log").decode("latin-1")
        man = committed(LAB + "/deploy-manifest.txt").decode("latin-1")
        run = os.path.basename(LAB)
        label = "C3" if rid == "h-doubt-fail" else "C2"   # C3 buggy-fast f1 (K1 FAIL); C2 reference f1 (PASS)
        before, ex0 = judge_log(serial, man, label, run)
        open0 = [d["doubt"] for d in ex0.get("doubts") or [] if d["open"]]
        pgid = ex0["row"]["pgid"]
        if rid == "h-doubt-gate":
            hits = [0]

            def plant(l):   # one TRACE line's wall_ns 6 ms later (the committed 1D form's last field)
                if l.startswith("TRACE 100 "):
                    hits[0] += 1
                    f = l.rstrip("\r").split(" ")
                    return " ".join(f[:-1] + [str(int(f[-1]) + MS6)]) + ("\r" if l.endswith("\r") else "")
                return l
        else:
            hits = [0]

            def plant(l):   # T12B-DB-root-uid's planting: the controller's CLIENT line as uid 0
                if l.startswith("CLIENT ") and " pid=%d " % pgid in l and " uid=1000 " in l:
                    hits[0] += 1
                    return l.replace(" uid=1000 ", " uid=0 ")
                return l
        planted = edit_section(serial, "simd." + label, plant)
        if hits[0] == 0:
            raise SystemExit("step13_cal: %s's planting changed nothing" % rid)
        res, ex = judge_log(planted, man, label, run)
        opened = [d["doubt"] for d in ex.get("doubts") or [] if d["open"]]
        k1 = res["K1"]
        return res, ex.get("timing"), (ex.get("witness") or {}).get("kind", "none"), (
            "%s %s, %d line(s) planted; K1 %s before (open doubts %s), after: open doubts %s, could_be_wrong %s" % (
                run, label, hits[0], verdict(before["K1"]), open0 or "none", opened or "none",
                k1.get("could_be_wrong")))
    if rid in ("h-w-nostop", "h-w-offline"):
        T = test_module("witness", "test_t12b_witness.py")
        row = T.cached("w-nostop") if rid == "h-w-nostop" else T.cached("w-offline", v=500)
        res, t, w = host_judge(row)
        return res, t, wk(w), "tests/host/test_t12b_witness.py T12B-W-%s's row" % rid
    if rid == "h-byte-edit":
        root = os.path.join(out_dir, "byte-edit")
        copy = os.path.join(root, "runs", os.path.basename(REF))
        if os.path.exists(copy):
            raise SystemExit("step13_cal: %s exists; give a fresh OUT_DIR" % copy)
        shutil.copytree(os.path.join(REPO, REF), copy)
        path = os.path.join(copy, "serial.log")
        with open(path, "rb") as f:
            data = bytearray(f.read())
        m = re.search(rb"\ndump /data/crashlab/bin/lab_test: [0-9]+ B, sha256 ([0-9a-f]{64}), matches manifest: yes",
                      bytes(data))
        i = m.start(1)
        data[i] = ord("0") if data[i] != ord("0") else ord("1")
        with open(path, "wb") as f:
            f.write(bytes(data))
        rows = ("M1", "M2", "M3", "M4", "M5")
        p = subprocess.run([sys.executable, "-I", "-B", os.path.join(CHECKER8, "check.py"), "matrix", copy, "--rows",
                            ",".join(rows), "--out", os.path.join(root, "out")], capture_output=True, timeout=3600,
                           env=child_env(out_dir))
        cells = []
        for r in rows:
            with open(os.path.join(root, "out", r + ".json"), encoding="utf-8") as f:
                cells += [c["verdict"] for c in json.load(f)["rules"]]
        every = all(c == "INCONCLUSIVE" for c in cells)
        return {"EXIT": str(p.returncode) if every else "%d(not every rule INCONCLUSIVE)" % p.returncode}, None, \
            "none", "%s, byte %d of serial.log changed; %d cells, every one INCONCLUSIVE: %s" % (
                REF, i, len(cells), "yes" if every else "no")
    raise SystemExit("step13_cal: no maker for host row %s" % rid)


def edit_section(serial, section, fn):
    out, inside = [], False
    for line in serial.split("\n"):
        if line.rstrip("\r") == "=== CRASHLAB BEGIN " + section:
            inside = True
        elif inside and line.startswith("=== CRASHLAB END " + section + " "):
            inside = False
        elif inside:
            line = fn(line)
        out.append(line)
    return "\n".join(out)


# --- the readout -------------------------------------------------------------------------------------------------------

def readout(out_dir):
    setup()
    data = committed(LIST)
    rows = read_list(data.decode("utf-8"))
    host = [r for r in rows if r[6] == "host"]
    head = git("rev-parse", "HEAD").decode().strip()
    say("# T-12b step 13: the host calibration rows, %s (working name; not a tag, not frozen); engineering output, not "
        "published (R187)" % "checker-v8-pre")
    say("# list %s sha256 %s: %d rows, %d host, %d target (the target rows run in block C, plan step 14)" % (
        LIST, sha(data), len(rows), len(host), len(rows) - len(host)))
    say("# script sha256 %s; HEAD %s" % (sha(open(os.path.abspath(__file__), "rb").read()), head))
    for name in ("checker8/check.py", "checker8/rules.py", "checker8/gates.py", "checker8/doubts.py",
                 "checker8/witness.py", "checker8/evidence_in.py", "checker8/compliance.py", "checker8/thresholds.json",
                 "host/evidence8.py", "host/a6_forms8.py"):
        with open(os.path.join(REPO, name), "rb") as f:
            data_in = f.read()
        say("# input %s sha256 %s (HEAD's blob: %s)" % (name, sha(data_in), "same" if data_in == git(
            "cat-file", "blob", "HEAD:" + name) else "DIFFERENT, a planted copy"))
    runs, excerpts = set(), set()
    for r in host:
        src = r[8]
        if src.startswith(("tests/host/fixtures-t12/", "planned:")):
            continue
        path, label = src.rsplit(":", 1)
        if path.endswith("/serial.log"):
            runs.add((os.path.dirname(path), label))
        else:
            excerpts.add((path, label))
    got_runs = judge_runs(out_dir, runs)
    got_exc = judge_excerpts(excerpts)
    counts = {"caught": 0, "missed": 0, "inconclusive": 0, "as-expected": 0, "differs": 0}
    given = {}
    made, fixt, sep_ok = {}, {}, {}
    for rid, rule, exp, ctl, scn, fault, where, sep, src, reason in host:
        info = ""
        if src.startswith("planned:"):
            if rid not in made:
                made[rid] = judge_made(rid, out_dir)
            res, t, wkind, info = made[rid]
            path = "doubt" if rid.startswith("h-doubt-") else ("byte" if rid == "h-byte-edit" else "host")
        elif src.startswith("tests/host/fixtures-t12/"):
            name = src.split("/")[-1]
            if name not in fixt:
                fixt[name] = judge_fixture(name)
            res, t, w = fixt[name]
            wkind, path = wk(w), "host"
        else:
            p, label = src.rsplit(":", 1)
            if p.endswith("/serial.log"):
                res, wkind, info = got_runs[(os.path.dirname(p), label)]
                t, path = None, "run"
            else:
                res, ex, path = got_exc[(p, label)]
                t, wkind = ex.get("timing"), (ex.get("witness") or {}).get("kind", "none")
        if rule in RULES8:
            got, why = verdict(res[rule]), res[rule].get("reason") or ""
        elif rule == "W":
            got, why = wkind, "the witness"
        elif rule == "TG":
            got, why = tg(t), "" if t is None else "largest lateness %s" % (t.get("largest_lateness"),)
        elif rule == "EXIT":
            got, why = res["EXIT"], ""
        else:
            raise SystemExit("step13_cal: an unknown rule %s on %s" % (rule, rid))
        result = classify(exp, got)
        counts[result] += 1
        given[got if got in VERDICTS + ("none",) else "other"] = given.get(
            got if got in VERDICTS + ("none",) else "other", 0) + 1
        if rule == "K4" and sep == "yes" and result == "as-expected":
            kind = re.search(r"separable: (cruise|person|fault) row", reason)
            if kind:
                sep_ok.setdefault(kind.group(1), []).append(rid)
        say("CAL %s %s expected=%s got=%s separable=%s result=%s path=%s | %s%s" % (
            rid, rule, exp, got, sep, result, path, short(why), (" | " + short(info, 260)) if info else ""))
    say("CAL host caught=%d missed=%d inconclusive=%d as_expected=%d differs=%d rows=%d" % (
        counts["caught"], counts["missed"], counts["inconclusive"], counts["as-expected"], counts["differs"],
        sum(counts.values())))
    say("CAL host given PASS=%d FAIL=%d INCONCLUSIVE=%d none=%d other=%d (other: a witness, timing-gate or exit "
        "value)" % tuple(given.get(k, 0) for k in VERDICTS + ("none", "other")))
    say("R255 separable_cruise=%s separable_person=%s separable_fault=%s qs_pass_on_separable=- (the quit-after-speed "
        "rows are target rows: block C)" % tuple(",".join(sep_ok.get(k, [])) or "none"
                                                  for k in ("cruise", "person", "fault")))
    lease, rule_amax = M["values"]["k3_lease_ticks"], M["values"]["k4_a_max_ticks"]
    firsts = []
    for folder, label in sorted(runs):
        lines = section_lines(committed(folder + "/serial.log").decode("latin-1"), "simd." + label)
        firsts.append((first_accept(lines or []), "%s:%s" % (folder, label)))
    for path, label in sorted(excerpts):
        lines = section_lines(excerpt_text(committed(path)), "simd." + label)
        firsts.append((first_accept(lines or []), "%s:%s" % (path, label)))
    seen = [f for f in firsts if f[0] is not None]
    top = max(seen)
    measured = top[0] + lease
    say("A_MAX sections=%d with_accept=%d latest_first_accept=%d at %s lease=%d a_max_measured=%d a_max_rule=%d "
        "larger=%d" % (len(firsts), len(seen), top[0], top[1], lease, measured, rule_amax,
                       1 if measured > rule_amax else 0))
    bad = counts["missed"] + counts["inconclusive"] + counts["differs"]
    say("STEP13 %s (missed, inconclusive and differs together %d; a_max larger %d)" % (
        "PASS" if bad == 0 and measured <= rule_amax else "STOP", bad, 1 if measured > rule_amax else 0))
    return 0 if bad == 0 and measured <= rule_amax else 1


# --- the self-test -----------------------------------------------------------------------------------------------------

def selftest():
    cases = []
    for exp, got, want in (("FAIL", "FAIL", "caught"), ("FAIL", "PASS", "missed"), ("FAIL", "INCONCLUSIVE",
                           "inconclusive"), ("PASS", "INCONCLUSIVE", "inconclusive"), ("PASS", "PASS", "as-expected"),
                           ("INCONCLUSIVE", "INCONCLUSIVE", "as-expected"), ("none", "none", "as-expected"),
                           ("PASS", "FAIL", "differs"), ("INCONCLUSIVE", "PASS", "differs"),
                           ("INCONCLUSIVE", "FAIL", "differs"), ("none", "PASS", "differs"),
                           ("PASS", "none", "differs"), ("FAIL", "none", "differs"),
                           ("outside", "within", "differs"), ("attributed", "attributed", "as-expected"),
                           ("3", "0", "differs")):
        cases.append(("classify %s/%s" % (exp, got), classify(exp, got) == want))
    sec = ["SCENARIO x", "TRACE 0 a", "ACCEPT 17 1 2000 0", "ACCEPT 30 2 2000 0"]
    cases.append(("first accept 17", first_accept(sec) == 17))
    cases.append(("no accept", first_accept(["TRACE 0 a"]) is None))
    text = "=== CRASHLAB BEGIN simd.A\r\nACCEPT 4 1 1 0\r\n=== CRASHLAB END simd.A rc=0\r\n"
    cases.append(("section CRLF", section_lines(text, "simd.A") == ["ACCEPT 4 1 1 0"]))
    try:
        excerpt_text(b"header\n1: a\nno number\n")
        cases.append(("excerpt refuses an unnumbered line", False))
    except ValueError:
        cases.append(("excerpt refuses an unnumbered line", True))
    cases.append(("excerpt gap", excerpt_text(b"h\n1: a\n[5 lines left out]\n7\tb\n") == "a\nb\n"))
    cases.append(("excerpt T-07b form", excerpt_text(b"# h\n   45 | a\n      | [3 lines left out]\n   49 | b\n")
                  == "a\nb\n"))
    cases.append(("excerpt T-07 form", excerpt_text(b"     1: \n     2: a\n   3-9: [the od dump, left out]\n"
                                                     b"    10: b\n") == "\na\nb\n"))
    man = "git_commit=%s\n%s  stage/bin/simd\n" % ("a" * 40, "b" * 64)
    build = ("file x image-im/stage/f/s.scn sha256=%s bytes=1\n" % ("c" * 64)).encode()
    run_txt = "run=r1\nimage=im\nrepo_head=%s\nbuild_record_sha256=%s\n" % ("a" * 40, sha(build))
    name, got_man = tie(run_txt, man, build)
    cases.append(("tie adds a staged file", name == "r1" and ("%s  stage/f/s.scn" % ("c" * 64)) in got_man))
    for what, rt in (("tie refuses another repo_head", run_txt.replace("a" * 40, "d" * 40)),
                     ("tie refuses another build record", run_txt.replace(sha(build), "e" * 64))):
        try:
            tie(rt, man, build)
            cases.append((what, False))
        except ValueError:
            cases.append((what, True))
    try:
        read_list("r1 K1 PASS c s f nowhere - src reason\n")
        cases.append(("list refuses a bad where", False))
    except SystemExit:
        cases.append(("list refuses a bad where", True))
    for what, ok in cases:
        say("SELFTEST %s %s" % (what, "as expected" if ok else "NOT AS EXPECTED"))
    n = sum(1 for _, ok in cases if ok)
    say("SELFTEST %d of %d as expected" % (n, len(cases)))
    return 0 if n == len(cases) else 1


def main(argv):
    if any(n.startswith("GIT_") for n in os.environ):
        print("step13_cal: GIT_* variables are set; run it with them removed (R43)", file=sys.stderr)
        return 2
    if argv == ["--selftest"]:
        return selftest()
    if len(argv) != 1 or argv[0].startswith("-"):
        print(__doc__.split("Usage")[1].strip(), file=sys.stderr)
        return 2
    out_dir = os.path.abspath(argv[0])
    if os.path.exists(out_dir) and os.listdir(out_dir):
        print("step13_cal: %s is not empty" % out_dir, file=sys.stderr)
        return 2
    os.makedirs(out_dir, exist_ok=True)
    return readout(out_dir)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
