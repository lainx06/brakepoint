#!/usr/bin/env python3
"""a8_engineering.py: throwaway, not product code, not a checker option (T-12 step 7, A8; plan Q-A8 (a) = R385 item 3):
checker-v8-pre over the committed 2D runs, which exist only as excerpts (`serial-excerpt.txt`: every line numbered,
program dumps left out; no serial.log, result.txt or env.txt), so a6 and the run gate cannot take them.

For each of T-11's block run (t11-2d-20261205T193121Z) and T-11b's (t11b-20261207T205333Z):
1. The run's `run.txt` names `repo_head` and `build_record_sha256`; the committed build manifest
   (`runs/build/clone-ref-deploy-manifest.txt`) must name that commit as `git_commit`, and the committed build record
   must have that sha256. Every input must be the committed blob (HEAD).
2. The excerpt's line numbers are stripped (`N: ` or `N<tab>`), and the text is parsed as checker-v8-pre parses a
   serial.log (host/evidence8.py, the lab-test owner, as checker8/evidence_in.py's read_run).
3. Each simd section's fixture is taken from git objects at the run's commit (the manifest's `stage_blob` line, else
   `<commit>:target/tests/fixtures/<file>`; host/a6_forms8.py's fixture_text) and its sha256 checked against
   SCENARIO's; each section is replayed with rule 9's method at that commit (host/a6_forms8.py's replay_problems:
   tests/host/sim_replay2d.c at HEAD built against the commit's core, the recorded and the perfect clock). This replay
   stands in for the run gate: a run with any problem has every row INCONCLUSIVE, as a refused run gate gives.
4. Then checker-v8-pre's row gate and rules (checker8/evidence_in.py read_row, checker8/rules.py; steps 2, 5 and 6)
   on every row, read from the runner and simd sections only (and the DONE line: the boot text and the program dumps,
   whose lines the excerpt left out, are not read), the fixture folder being the one step 3 wrote, and the manifest
   the clone's, with each staged file it lacks added as the committed build record lists it. Printed per row: its
   plant, then each rule's applies, verdict and margin, with the reason of each INCONCLUSIVE.
Every line printed after the header carries the marking R385 item 3 rules. stdlib only.
Usage (repository root): python3 -I -B docs/evidence/T-12/a8_engineering.py OUT_DIR [--excerpt-root DIR]
  --excerpt-root DIR: read each run's serial-excerpt.txt from the same repository-relative path under DIR (step 7's
  planted red); every other input stays this repository's committed file.
"""
import hashlib
import importlib.util
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
MARK = ("engineering output, not published (R187): run gate replaced by an excerpt replay; the excerpt's own sha256 "
        "claim cannot be checked here (the original log is not committed)")
WORKING = "checker-v8-pre (working name; not a tag, not frozen)"
RUNS = (("docs/evidence/T-11/runs/t11-2d-20261205T193121Z",
         "docs/evidence/T-11/runs/build/clone-ref-deploy-manifest.txt", "docs/evidence/T-11/runs/build/build-t11.txt"),
        ("docs/evidence/T-11b/runs/t11b-20261207T205333Z",
         "docs/evidence/T-11b/runs/build/clone-ref-deploy-manifest.txt",
         "docs/evidence/T-11b/runs/build/build-t11b.txt"))
PREFIX = re.compile(r"^ *[0-9]+(?:: |\t)")
LEFT_OUT = re.compile(r"\[[0-9]+ lines left out\]")   # the line both excerpts put where dump lines were left out
RULE_ORDER = ("K1", "K2", "K3", "K4", "K5", "K7")
SECTION_BEGIN = re.compile(r"=== CRASHLAB BEGIN ((?:runner|simd)\.[A-Za-z0-9-]{1,24})")


def say(line):
    print("%s | %s" % (MARK, line))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(*args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0:
        raise SystemExit("a8_engineering: git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.stdout


def committed(path, root=REPO):
    """The file's bytes; for a file of this repository, refused unless it is the blob at HEAD."""
    with open(os.path.join(root, path), "rb") as f:
        data = f.read()
    if not data:
        raise SystemExit("a8_engineering: empty: %s" % path)
    if root == REPO and data != git("cat-file", "blob", "HEAD:" + path):
        raise SystemExit("a8_engineering: not the committed file: %s" % path)
    return data


def kv(text):
    return dict(l.split("=", 1) for l in text.split("\n") if "=" in l and not l.startswith(" "))


def excerpt_text(data):
    """(the header line, the serial text, the gaps): each numbered line without its number; a line in the form T-11's
    copy_runs.py gives a gap of left-out dump lines is a gap; any other unnumbered line is refused."""
    lines = data.decode("latin-1").split("\n")
    out, gaps = [], 0
    for n, line in enumerate(lines[1:], 2):
        if line == "" and n == len(lines):
            continue
        if LEFT_OUT.fullmatch(line.rstrip("\r")):
            gaps += 1
            continue
        m = PREFIX.match(line)
        if m is None:
            raise SystemExit("a8_engineering: excerpt line %d has no line number" % n)
        out.append(line[m.end():].rstrip("\r"))
    return lines[0], "\n".join(out) + "\n", gaps


def cell(r):
    if r["verdict"] is None:
        return "%s does not apply" % r["rule"]
    margin = "" if r.get("margin") is None else " margin=%s" % r["margin"]
    applies = "unknown" if r["applies"] is None else ("yes" if r["applies"] else "no")
    return "%s %s (applies=%s%s)" % (r["rule"], r["verdict"], applies, margin)


def main(argv):
    if len(argv) not in (2, 4) or (len(argv) == 4 and argv[2] != "--excerpt-root"):
        print(__doc__.split("Usage")[1].strip(), file=sys.stderr)
        return 2
    out_dir = os.path.abspath(argv[1])
    excerpt_root = os.path.abspath(argv[3]) if len(argv) == 4 else REPO
    if any(n.startswith("GIT_") for n in os.environ):
        print("a8_engineering: GIT_* variables are set; run it with them removed (R43)", file=sys.stderr)
        return 2
    sys.path.insert(0, os.path.join(REPO, "host"))
    v8 = load("a8_evidence_in", os.path.join(REPO, "checker8", "evidence_in.py"))
    e8 = load("a8_evidence8", os.path.join(REPO, "host", "evidence8.py"))
    forms = load("a8_a6_forms8", os.path.join(REPO, "host", "a6_forms8.py"))
    sys.path.insert(0, os.path.join(REPO, "checker8"))
    try:
        rules = load("a8_rules8", os.path.join(REPO, "checker8", "rules.py"))
    finally:
        sys.path.remove(os.path.join(REPO, "checker8"))
    th = v8.load_thresholds()
    head = git("rev-parse", "HEAD").decode().strip()
    print("# T-12 A8: %s over the committed 2D runs' excerpts (plan Q-A8 (a), R385 item 3)" % WORKING)
    print("# every line below starts with the marking: %s" % MARK)
    print("# script sha256 %s; HEAD %s; excerpts from %s" % (
        hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest(), head,
        "this repository" if excerpt_root == REPO else "--excerpt-root (a planted copy)"))
    for name in ("checker8/evidence_in.py", "checker8/rules.py", "checker8/geometry.py", "checker8/thresholds.json",
                 "host/evidence8.py", "host/a6_forms8.py", "tests/host/sim_replay2d.c"):
        say("input %s sha256 %s" % (name, hashlib.sha256(committed(name)).hexdigest()))
    totals = {"rows": 0, "judged": 0, "refused": 0, "blocked": 0}
    for folder, man_path, build_path in RUNS:
        run = os.path.basename(folder)
        info = kv(committed(folder + "/run.txt").decode("latin-1"))
        man = committed(man_path).decode("latin-1")
        build_sha = hashlib.sha256(committed(build_path)).hexdigest()
        commit = kv(man).get("git_commit", "")
        say("RUN %s repo_head=%s manifest git_commit=%s (%s) build record sha256=%s (run.txt %s: %s)" % (
            run, info.get("repo_head"), commit, "equal" if commit == info.get("repo_head") else "DIFFERENT",
            build_sha[:16], info.get("build_record_sha256", "")[:16],
            "equal" if build_sha == info.get("build_record_sha256") else "DIFFERENT"))
        if commit != info.get("repo_head") or build_sha != info.get("build_record_sha256"):
            raise SystemExit("a8_engineering: %s is not tied to its build manifest" % run)
        # the row gate's manifest: the clone's, with the image's staged files as the committed build record lists
        # them (the block image stages folders the clone's manifest does not name, such as stage/fixtures2d/)
        staged = re.findall(r"(?m)^file \S+ image-%s/(stage/\S+) sha256=([0-9a-f]{64}) " % re.escape(
            info.get("image", "")), committed(build_path).decode("latin-1"))
        paths = {path for path, _ in staged}
        if len(paths) != len(staged):
            raise SystemExit("a8_engineering: %s: the build record names a staged file twice" % run)
        # the clone's manifest lines are kept as they are; a staged path it lacks is added with the build record's hash
        missing = [(path, h) for path, h in staged if not re.search(r"(?m)^[0-9a-f]{64}  %s$" % re.escape(path), man)]
        differ = sorted(path for path, h in staged if re.search(r"(?m)^[0-9a-f]{64}  %s$" % re.escape(path), man)
                        and not re.search(r"(?m)^%s  %s$" % (h, re.escape(path)), man))
        row_man = man.rstrip("\n") + "\n" + "".join("%s  %s\n" % (h, path) for path, h in missing)
        say("RUN %s image %s: %d staged files in the build record; %d not in the clone's manifest, added for the row "
            "gate: %s; the manifest's own line kept where the build record's hash differs: %s" % (
                run, info.get("image"), len(staged), len(missing), " ".join(path for path, _ in missing),
                " ".join(differ) or "none"))
        data = committed(folder + "/serial-excerpt.txt", excerpt_root)
        header, text, gaps = excerpt_text(data)
        say("RUN %s excerpt sha256=%s, %d gap lines; its header: %s" % (run, hashlib.sha256(data).hexdigest(), gaps,
                                                                       header[:160]))
        # Q-A8 (a): only the runner and simd sections are read (BEGIN to END), and the DONE line; the boot text and the
        # program dumps, whose lines the excerpt left out, are not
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
            raise SystemExit("a8_engineering: %s: section %s has no END line" % (run, inside))
        say("RUN %s: %d lines of runner and simd sections read, %d DONE line(s)" % (
            run, len(kept), sum(1 for l in kept if l.startswith("=== CRASHLAB DONE "))))
        log = e8.parse("\n".join(kept) + "\n", test_owner=e8.LAB_TEST)
        simd = sorted(n for n in log.sections if e8.is_simd_section(n))
        fixdir = os.path.join(out_dir, "fixtures", commit)
        os.makedirs(fixdir, exist_ok=True)
        problems = []
        for name in simd:
            lines = log.sections[name]["lines"]
            sc = forms.tokens_kv(lines[0]) if lines and lines[0].startswith("SCENARIO ") else {}
            # the fixture from git objects at the run's commit: the manifest's one src_blob line of that file name
            blobs = re.findall(r"(?m)^src_blob ([0-9a-f]{40}) (target/tests/fixtures[A-Za-z0-9_-]*/%s) ok$" % re.escape(
                sc.get("file", "")), man)
            fx = git("cat-file", "blob", blobs[0][0]).decode("latin-1") if len(blobs) == 1 else None
            fsha = forms.evidence8.sha_text(fx) if fx is not None else None
            say("FIXTURE %s %s %s: src_blob lines %d%s; sha256=%s, SCENARIO's %s: %s" % (
                run, name, sc.get("file"), len(blobs), " (%s %s)" % (blobs[0][1], blobs[0][0][:12]) if blobs else "",
                fsha, sc.get("sha256"), "equal" if fx is not None and fsha == sc.get("sha256") else "NOT EQUAL"))
            replay_man = man
            if fx is not None:
                with open(os.path.join(fixdir, sc["file"]), "w", encoding="latin-1") as f:
                    f.write(fx)
                if forms.fixture_text(commit, man, sc["file"]) is None:
                    # rule 9's method reads a fixture from a stage_blob line (or target/tests/fixtures/): the src_blob
                    # line's blob is given to it in that form, a line made here, not the manifest's
                    replay_man = man + "stage_blob %s %s stage/fixtures/%s ok\n" % (blobs[0][0], blobs[0][1],
                                                                                    sc["file"])
                    say("  rule 9 given the made line: stage_blob %s %s stage/fixtures/%s ok" % (
                        blobs[0][0], blobs[0][1], sc["file"]))
            gate_info = {}
            p = forms.replay_problems(run, {name: log.sections[name]}, replay_man, None, gate_info)
            say("REPLAY %s %s: %s" % (run, name, "equal (%s)" % gate_info.get(run, "no driver line") if not p
                                      else "%d problem(s)" % len(p)))
            for line in p:
                say("  %s" % line)
            problems += p
        reason = None
        if problems:
            reason = "the excerpt replay found %d problem(s) in run %s (in place of the run gate); first: %s" % (
                len(problems), run, problems[0])
        for name in simd:
            label = name[len("simd."):]
            totals["rows"] += 1
            if reason is not None:
                totals["blocked"] += 1
                say("ROW %s %s: every rule INCONCLUSIVE (applies=unknown): %s" % (run, label, reason))
                continue
            try:
                row = v8.read_row(log, row_man, label, th, (fixdir,))
            except v8.Refused as e:
                totals["refused"] += 1
                say("ROW %s %s: refused by the row gate, every rule INCONCLUSIVE (applies=unknown): %s" % (
                    run, label, e))
                continue
            totals["judged"] += 1
            res = {name_: rule(row, th["values"]) for name_, rule in rules.RULES}
            plant = "2d" if row.get("two_d") or (row.get("sc") or {}).get("plant") == "2d" else \
                ("2d" if " plant=2d " in log.sections[name]["lines"][0] + " " else "1d")
            say("ROW %s %s plant=%s: %s" % (run, label, plant, "; ".join(cell(res[k]) for k in RULE_ORDER)))
            for k in RULE_ORDER:
                if res[k]["verdict"] == "INCONCLUSIVE":
                    say("  %s %s %s INCONCLUSIVE: %s" % (run, label, k, res[k]["reason"]))
                if k == "K4" and res[k]["verdict"] is not None:
                    say("  %s %s K4 case=%s" % (run, label, res[k]["facts"].get("case")))
    say("A8 rows=%d judged=%d refused_by_row_gate=%d blocked_by_replay=%d" % (
        totals["rows"], totals["judged"], totals["refused"], totals["blocked"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
