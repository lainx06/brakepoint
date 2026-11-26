#!/usr/bin/env python3
"""T-04b scope 3 (R107, R135 Q2, Q9, Q12; card A3): the package check. A package is what the AI coding agent is
given, and nothing else.

    package_check.py ai-scene|contract-only [PACKAGE_DIR]   (default docs/evidence/T-04b/packages/<kind>)

Checks, each a CHECK line:
  - the folder holds exactly the package's allowed files (ALLOWED), no other, no link; and (T-04c R147 F-7) exactly
    the folders those files need, so an extra folder, empty or not, is refused, as is a folder it cannot list (S4);
  - no forbidden file, by name, anywhere in it (FORBIDDEN: for the AI-scene package controller-guide.md,
    device-contract.md, reference.c, logblock.c, buggy-fast.c, ctrl_core.h and every lab document, fixture or checker
    file; for both, the checker, the fixtures and the lab's own documents);
  - every copied file is byte-identical to its source in this repository (SOURCES) as it was at the commit that
    committed the package (PACKAGE_COMMIT; T-04f, R294), except the AI-scene package's plain.c, which must be
    target/controllers/plain.c with exactly its marked label block left out (R135 Q9);
  - the AI-scene package names no lab controller, card or AI scene in any file (WORDS);
  - the folder equals its committed listing, docs/evidence/T-04b/packages/<kind>.sha256 (every file, size, SHA-256).
Exit 0 only if every CHECK passes; 2 for bad arguments.
"""

import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import listing  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
PACKAGES = os.path.join(REPO, "docs", "evidence", "T-04b", "packages")
LABEL_RE = re.compile(r"\A/\* T-04B LABEL .*?\n \* END T-04B LABEL \*/\n", re.S)
# R137: the AI-scene package's ctrl_rule.h is the lab header with exactly these two comment texts left out, each with
# the one space before it (plan.md N12); each occurs once in the lab header
RULE_TEXTS = (" (T-04b split this out of ctrl_core.h, R135 Q3; the code is the\n * same)", " (R50 Q7)")

# T-04f (finding F2, ruling R294): a package is a committed record of what an agent attempt was given, so each copied
# file is compared with its source as it was at the commit that committed the package, never with the working tree
# (before R294, any later edit of a source doc failed the check). One fixed full hash per package, no lookup at run
# time; a new package made by a later card names its own commit.
PACKAGE_COMMIT = {
    # T-04b R137 (F-1 ruled): the AI-scene package's last change, ctrl_rule.h without the two ruled texts
    "ai-scene": "80ea20693750b3c6c6872f576f5eadef7be9efb5",
    # T-04b scope 3 and 4 (R107, R135, R136): the contract-only package, committed once, after LAB_FREEZE
    "contract-only": "52027b5da8232450c0af29fdd2bf07a56f6f6488",
}

SOURCES = {
    "ai-scene": {"plain.c": "target/controllers/plain.c (its label block left out)",
                 "include/ctrl_rule.h": "target/include/ctrl_rule.h (two comment texts left out, R137)",
                 "include/sim_motor.h": "target/include/sim_motor.h",
                 "include/sim_lidar.h": "target/include/sim_lidar.h",
                 "include/sim_log.h": "target/include/sim_log.h",
                 "tests/unit_tests.c": "tests/host/plain_unit.c"},
    "contract-only": {"device-contract.md": "docs/device-contract.md",
                      "controller-guide.md": "docs/controller-guide.md",
                      "include/sim_motor.h": "target/include/sim_motor.h",
                      "include/sim_lidar.h": "target/include/sim_lidar.h",
                      "include/sim_log.h": "target/include/sim_log.h",
                      "include/sim_ctl.h": "target/include/sim_ctl.h"},
}
OWN = ("README.txt", "build.sh")   # written for the package
ALLOWED = {k: set(v) | set(OWN) for k, v in SOURCES.items()}
LAB_DOCS = ("CONTEXT.md", "WORKFLOW.md", "CLAUDE.md", "checker-rules.md", "trace-format.md", "scenario-format.md",
            "isolation.md", "hero-design.md", "plan.md", "report.md")
LAB_CODE = ("reference.c", "logblock.c", "buggy-fast.c", "boundary_probe.c", "forking_controller.c",
            "unapproved_client.c", "ctrl_core.h", "lab_judge.h", "sim_core.h", "sim_scenario.h", "sim_trace_read.h",
            "simd.c", "runner.c", "lab_test.c", "check.py", "rules.py", "evidence_in.py", "report.py",
            "thresholds.json", "a6_check.py", "evidence.py", "verdicts.json")
FORBIDDEN = {"ai-scene": ("controller-guide.md", "device-contract.md") + LAB_DOCS + LAB_CODE,
             "contract-only": LAB_DOCS + LAB_CODE + ("plain.c", "ctrl_rule.h", "unit_tests.c")}
WORDS = re.compile(r"(?i)logblock|buggy-fast|buggy_fast|lab_test|\bAI\b|\bagent\b|AI scene|T-04b|deliberate mutation")

bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def at_commit(kind, path):
    """The bytes of path (relative to the repository) at the package's commit, or None if git cannot give them. git
    runs with every GIT_* variable removed and no system or global config (R43), as verify.sh's git does."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    try:
        p = subprocess.run(["git", "--no-replace-objects", "-C", REPO, "show", "%s:%s" % (PACKAGE_COMMIT[kind], path)],
                           capture_output=True, env=env, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        print("package sources: git could not be run (%s)" % e)
        return None
    if p.returncode != 0:
        print("package sources: git show %s:%s failed (%s)" % (PACKAGE_COMMIT[kind][:12], path,
                                                              p.stderr.decode("utf-8", "replace").strip()))
        return None
    return p.stdout


def expected(kind, rel):
    """The bytes a copied file must have (its source at the package's commit)."""
    if kind == "ai-scene" and rel == "plain.c":
        raw = at_commit(kind, "target/controllers/plain.c")
        if raw is None:
            return None
        text = raw.decode("utf-8")
        stripped, n = LABEL_RE.subn("", text, count=1)
        return stripped.encode("utf-8") if n == 1 else None
    if kind == "ai-scene" and rel == "include/ctrl_rule.h":
        raw = at_commit(kind, "target/include/ctrl_rule.h")
        if raw is None:
            return None
        text = raw.decode("utf-8")
        for t in RULE_TEXTS:
            if text.count(t) != 1:
                return None
            text = text.replace(t, "")
        return text.encode("utf-8")
    return at_commit(kind, SOURCES[kind][rel].split(" (")[0])


def code_outside_comments(text):
    """(the code with every comment removed, whitespace kept; the lines that hold no comment text at all)."""
    code = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    code = re.sub(r"//[^\n]*", "", code)
    in_comment, plain = False, []
    for line in text.split("\n"):
        starts, ends = "/*" in line, "*/" in line
        if not in_comment and not starts and "//" not in line:
            plain.append(line)
        if starts and not ends:
            in_comment = True
        elif ends:
            in_comment = False
    return code, plain


def main(argv):
    if len(argv) not in (2, 3) or argv[1] not in SOURCES:
        print(__doc__)
        return 2
    kind = argv[1]
    root = argv[2] if len(argv) == 3 else os.path.join(PACKAGES, kind)
    try:
        got = listing.make(root)
    except listing.Bad as e:
        check(False, "the package folder can be listed (%s)" % e)
        return 1
    names = {e[0] for e in got}
    check(len(got) > 0, "the package is not empty (%d files)" % len(got))
    check(names == ALLOWED[kind], "exactly the %s package's files (extra: %s; missing: %s)" % (
        kind, sorted(names - ALLOWED[kind]) or "none", sorted(ALLOWED[kind] - names) or "none"))
    try:   # T-04c R147 F-7: the folders too; an extra one, empty or not, is refused
        dirs = set(listing.folders(root))
    except listing.Bad as e:
        dirs = None
        check(False, "the package's folders can be listed (%s)" % e)
    if dirs is not None:
        want = set(listing.parents(ALLOWED[kind]))
        check(dirs == want, "exactly the %s package's folders (extra folder: %s; missing folder: %s)" % (
            kind, sorted(dirs - want) or "none", sorted(want - dirs) or "none"))
    hits = sorted(n for n in names if os.path.basename(n) in FORBIDDEN[kind])
    check(not hits, "no forbidden file by name (found: %s)" % (hits or "none"))
    print("package sources: read at commit %s, the commit that committed the %s package" % (PACKAGE_COMMIT[kind], kind))
    for rel in sorted(SOURCES[kind]):
        path = os.path.join(root, rel)
        want = expected(kind, rel)
        same = os.path.isfile(path) and want is not None and read_bytes(path) == want
        check(same, "%s is %s, byte for byte" % (rel, SOURCES[kind][rel]))
    if kind == "ai-scene" and "include/ctrl_rule.h" in names:   # R137: the code itself, separately
        lab = (at_commit(kind, "target/include/ctrl_rule.h") or b"").decode("utf-8")
        cp = read_bytes(os.path.join(root, "include", "ctrl_rule.h")).decode("utf-8", "replace")
        (lc, lp), (cc, cpl) = code_outside_comments(lab), code_outside_comments(cp)
        check(lc == cc and len(lc.split()) > 50 and lp == cpl,
              "include/ctrl_rule.h: with its comments taken out, byte-identical to target/include/ctrl_rule.h, and "
              "every line outside a comment the same line (%d lines)" % len(lp))
    for rel in sorted(names & set(OWN)):
        check(os.path.getsize(os.path.join(root, rel)) > 0, "%s (written for the package) is not empty" % rel)
    if kind == "ai-scene":
        found = sorted(rel for rel in names if WORDS.search(read_bytes(os.path.join(root, rel)).decode("utf-8", "replace")))
        check(not found, "no file names a lab controller, the card or the AI scene (found in: %s)" % (found or "none"))
    try:
        want_listing = listing.read(os.path.join(os.path.dirname(os.path.abspath(root)), kind + ".sha256"))
        diff = listing.compare(want_listing, got)
        if dirs is not None:   # T-04c R147 F-7: the committed files-only listing implies exactly its paths' folders
            listed = set(listing.parents(e[0] for e in want_listing))
            diff += ["folder not listed: %s/" % d for d in sorted(dirs - listed)]
            diff += ["listed folder missing: %s/" % d for d in sorted(listed - dirs)]
        check(not diff, "the folder equals %s.sha256 (%s)" % (kind, "; ".join(diff) or "no difference"))
    except listing.Bad as e:
        check(False, "the committed listing can be read (%s)" % e)
    print("package check (%s): %s" % (kind, "every CHECK passed" if not bad else "a CHECK failed"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))
