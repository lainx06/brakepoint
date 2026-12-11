#!/usr/bin/env python3
"""throwaway, not product code (T-12b plan step 10b; R400 item 1, Requirement 5.A): before rule 9's second comparison
(the replay under a perfect 10 ms clock) compares exactly the claim's kinds, run that comparison on every committed
section rule 9 replays and list any section where it would report a difference; R400 item 1: a FAULT line (or any line
of the claim's kinds) not identical under the perfect clock is a stop, for the lead to rule.

Today the second comparison is host/a6_check.py's plant() (TRACE without wall_ns, and CONTACT), for both forms
(host/a6_forms8.py's replay_new calls A6.plant too). The claim's kinds (docs/spec-v1.md Requirement 5.A;
docs/trace-format.md's A2 claim, the same kinds, for the committed forms): every TRACE field but wall_ns, every CONTACT
and FAULT line, and the WRITER (in its plain form), ACCEPT and LOG lines, which with FAULT F2/F3 are the accept log's.
claim() below keeps exactly those, as plant() keeps its own. This script runs host/a6_forms8.py's rule 9 twice on each
case, with A6.plant as it is and with A6.plant set to claim() (in this process only; no file changes), and compares the
problems: the second run's added or changed lines are the sections the claim's comparison would refuse.

Cases: every committed runs folder of git's tree at HEAD (the gate's command line, as `host/a6_forms8.py <folder>`),
and every new-form section of the committed excerpt files, built as tests/host/test_t12_rule9.py's
test_every_new_form_section_of_the_committed_excerpts_replays_to_equality builds them (its globs, its fixture folders,
the manifest's git_commit HEAD and stage_blob lines). Reads git's tree and blobs at HEAD for the listings and the
excerpts; the gate reads the run folders as it always does (each runs folder is clean at HEAD, ignored files
included, checked first); runs git with PATH, HOME and LC_ALL only; writes only under TMPDIR (rule 9's drivers).
Two controls show that the patch reaches both forms' replay: in one committed-form section (T-03a's
lab-20261113T155416Z, the first simd section holding a FAULT F1 line) and in one new-form section (the first excerpt
section holding a FAULT F1 or F5 line), that FAULT line's tick is raised by one in memory; such a line is recomputed
from the scenario, not read from the accept log, so the claim's comparison must add a perfect-clock line that plant()
does not.
Usage (repository root):
  python3 -I -B docs/evidence/T-12b/step10b_prescan.py
Last lines: CONTROLS seen=<n> of 2, the counts (runs rule 9 replayed, excerpt sections and their FAULT lines by
kind), and PRESCAN10B differs=<n> (0: the claim's comparison refuses no committed
section).
"""
import contextlib
import fnmatch
import hashlib
import io
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import a6_forms8 as F  # noqa: E402

CLAIM = ("TRACE ", "CONTACT ", "FAULT ", "WRITER ", "ACCEPT ", "LOG ")
PREFIX = re.compile(r"^ *[0-9]+(?:: | \| |\t)")   # tests/host/test_t12_rule9.py's PREFIX
GLOBS = ("docs/evidence/T-07/readout/records/*/serial-excerpt.txt", "docs/evidence/T-07b/*excerpt*.txt",
         "docs/evidence/T-07b/*/*excerpt*.txt", "docs/evidence/T-07b/*/*/*excerpt*.txt",
         "docs/evidence/T-11/runs/*/serial-excerpt.txt", "docs/evidence/T-11b/runs/*/serial-excerpt.txt")
FOLDERS = ("target/tests/fixtures", "target/tests/fixtures2d", "target/tests/fixtures-t11",
           "target/tests/fixtures-t11b", "docs/evidence/T-07/scn", "docs/evidence/T-07b/stop3/scn")


def shown(text):
    """text with this repository's path written <repo> (before a line is cut, so no part of the path is left)."""
    return text.replace(REPO, "<repo>")


def claim(lines):
    """Requirement 5.A's kinds of rule 9's compared lines: TRACE without its last field (wall_ns), the rest whole."""
    return [(" ".join(l.split()[:-1]) if l.startswith("TRACE ") else l) for l in lines if l.startswith(CLAIM)]


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"), "LC_ALL": "C"}
    r = subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, timeout=300, env=env,
                       stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise SystemExit("git %s: %s" % (" ".join(args), r.stderr.decode("utf-8", "replace").strip()))
    return r.stdout.decode("latin-1")


def twice(run):
    """(output with plant(), output with claim()) of run(), A6.plant restored after."""
    own = F.A6.plant
    try:
        first = run()
        F.A6.plant = claim
        second = run()
    finally:
        F.A6.plant = own
    return first, second


def folder_run(folder):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = F.gate().main([os.path.join(REPO, folder)])
    return "exit=%s\n%s" % (rc, out.getvalue())


def excerpt_run(text, man, table):
    g = F.gate()
    log = g.evidence.parse(text + "=== CRASHLAB DONE rc=0\n")
    secs = {n: s for n, s in log.sections.items() if n.startswith("simd.")}
    return "\n".join(g.replay_problems("run", secs, man, table))


def bumped(text, kinds):
    """text with the first FAULT line of one of kinds given a tick one higher, and that line; (None, None) if none."""
    m = re.search(r"(?m)^FAULT (\d+) (%s) .*$" % "|".join(kinds), text)
    if m is None:
        return None, None
    line = m.group(0)
    return text[:m.start()] + line.replace("FAULT %s " % m.group(1), "FAULT %d " % (int(m.group(1)) + 1), 1) + \
        text[m.end():], line


def control(name, run):
    """One control line: SEEN when the claim's run adds a perfect-clock line that the plant run lacks."""
    a, b = twice(run)
    added = sorted(set(b.split("\n")) - set(a.split("\n")))
    seen = any("perfect 10 ms clock" in x for x in added)
    print("CONTROL %s %s: %s" % (name, "SEEN" if seen else "NOT_SEEN", shown((added or ["no line added"])[0])[:200]))
    return seen


def main():
    head = git("rev-parse", "HEAD").strip()
    tree = git("ls-tree", "-r", "--name-only", "HEAD").splitlines()
    folders = sorted(git("ls-tree", "-r", "-d", "--name-only", "HEAD", "--", "docs/evidence").split())
    folders = [d for d in folders if d.endswith("/runs")]
    if git("status", "--porcelain", "--ignored", "--", *folders).strip():
        raise SystemExit("step10b_prescan: a runs folder differs from HEAD; the gate reads the run folders")
    print("# HEAD %s; %d committed runs folders" % (head, len(folders)))
    differs = runs_replayed = 0
    kinds = {}
    for d in folders:
        a, b = twice(lambda: folder_run(d))
        same = a == b
        differs += not same
        replayed = a.count("rule 9: replay driver ")
        runs_replayed += replayed
        print("RUNS %s %s replayed_runs=%d: %s" % (d, "SAME" if same else "DIFFERS", replayed,
                                                   shown(a.strip().split("\n")[-1])[:100]))
        if not same:
            for line in sorted(set(b.split("\n")) - set(a.split("\n"))):
                print("  ADDED %s" % shown(line)[:300])
    by_sha = {}
    for path in tree:
        if path.endswith(".scn") and os.path.dirname(path) in FOLDERS:
            by_sha[hashlib.sha256(git("cat-file", "blob", "HEAD:" + path).encode("latin-1")).hexdigest()] = path

    def staged(path):
        return "stage_blob %s %s stage/fixtures/%s ok\n" % (git("rev-parse", "HEAD:" + path).strip(), path,
                                                             os.path.basename(path))
    paths = sorted(p for p in tree if any(fnmatch.fnmatchcase(p, g) and p.count("/") == g.count("/") for g in GLOBS))
    n = files = 0
    for path in paths:
        raw = git("cat-file", "blob", "HEAD:" + path)
        text = "".join(l[m.end():] + "\n" for l in raw.split("\n") for m in [PREFIX.match(l)] if m)
        labels = re.findall(r"(?m)^=== CRASHLAB BEGIN simd\.(\S+)$", text)
        if not labels:
            continue
        scenarios = re.findall(r"(?m)^SCENARIO sha256=([0-9a-f]{64}) file=(\S+) ", text)
        if [s for s, _ in scenarios if s not in by_sha]:
            print("EXCERPT %s NO_FIXTURE" % path)
            differs += 1
            continue
        man = "git_commit=%s\n" % head + "".join(sorted({staged(by_sha[s]) for s, _ in scenarios}))
        table = {label: (f, None) for label, (_, f) in zip(labels, scenarios)}
        a, b = twice(lambda: excerpt_run(text, man, table))
        files += 1
        n += len(labels)
        for k in re.findall(r"(?m)^FAULT \d+ (F\d) ", text):
            kinds[k] = kinds.get(k, 0) + 1
        same = a == b
        differs += not same
        print("EXCERPT %s sections=%d %s%s" % (path, len(labels), "SAME" if same else "DIFFERS",
                                               "" if not a else " (problems before: %d)" % len(a.split("\n"))))
        if not same:
            for line in sorted(set(b.split("\n")) - set(a.split("\n"))):
                print("  ADDED %s" % shown(line)[:300])
    seen = 0
    run = "docs/evidence/T-03a/runs/lab-20261113T155416Z/"
    log = F.evidence8.parse(git("cat-file", "blob", "HEAD:" + run + "serial.log"))
    man_text = git("cat-file", "blob", "HEAD:" + run + "deploy-manifest.txt")
    name = next(k for k, v in sorted(log.sections.items()) if k.startswith("simd.") and
                any(re.match(r"FAULT \d+ F1 ", l) for l in v["lines"]))
    lines = log.sections[name]["lines"]
    i = next(j for j, l in enumerate(lines) if re.match(r"FAULT \d+ F1 ", l))
    tick = lines[i].split()[1]
    secs = {name: dict(log.sections[name], lines=lines[:i] + [lines[i].replace("FAULT %s " % tick, "FAULT %d " % (
        int(tick) + 1), 1)] + lines[i + 1:])}

    def committed_run():
        return "\n".join(F.gate().replay_problems("lab-20261113T155416Z", secs, man_text))
    seen += control("committed %s%s (%s)" % (run, name, lines[i]), committed_run)
    for path in paths:
        raw = git("cat-file", "blob", "HEAD:" + path)
        text = "".join(l[m.end():] + "\n" for l in raw.split("\n") for m in [PREFIX.match(l)] if m)
        for label in re.findall(r"(?m)^=== CRASHLAB BEGIN simd\.(\S+)$", text):
            sec = re.search(r"(?ms)^=== CRASHLAB BEGIN simd\.%s\n.*?^=== CRASHLAB END[^\n]*\n" % re.escape(label), text)
            one, line = bumped(sec.group(0), ("F1", "F5"))
            if one is None:
                continue
            sc = re.search(r"(?m)^SCENARIO sha256=([0-9a-f]{64}) file=(\S+) ", one)
            man = "git_commit=%s\n%s" % (head, staged(by_sha[sc.group(1)]))
            seen += control("new form %s simd.%s (%s)" % (path, label, line),
                            lambda: excerpt_run(one, man, {label: (sc.group(2), None)}))
            break
        else:
            continue
        break
    print("CONTROLS seen=%d of 2" % seen)
    print("PRESCAN10B runs_folders=%d replayed_runs=%d (a6's rule 9 replays a folder's acceptance runs only)" % (
        len(folders), runs_replayed))
    print("PRESCAN10B excerpt_files=%d excerpt_sections=%d excerpt_fault_lines %s" % (
        files, n, " ".join("%s=%d" % kv for kv in sorted(kinds.items()))))
    print("PRESCAN10B differs=%d" % differs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
