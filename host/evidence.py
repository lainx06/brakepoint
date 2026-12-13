#!/usr/bin/env python3
"""Shared evidence readers for host/a6_check.py, host/features_table.py and host/serial_dump.py (T-01b; part of the
evidence chain, R26). Keeping one parser means the checkers can't disagree about what a log says.

Marker parser (T-01b scope 3, finding E-05). The guest's autorun.sh prints, on the serial console:
    === CRASHLAB BEGIN <name>          a program's output starts
    === CRASHLAB END <name> rc=<n>     ... and ends, with its exit status
    === CRASHLAB DONE rc=<n>           every program has run (printed once, then the guest shuts down)
Result lines are FEATURE <id> ... (feature checks), TEST / TESTS / TRIAL / EXPIRY_TRIALS ... (the suite's test
program: motor_test, or sim_test since T-02) and simd's plant-trace lines SCENARIO / REPLAY / STALL / TRACE / CONTACT
/ WRITER / ACCEPT / SUMMARY (T-02, docs/trace-format.md), which belong in a section named simd or simd.<label>.
A later controller under test shares this console, so a program can print marker-shaped lines. The rules:
  - lines are split on "\\n" only (one trailing "\\r" dropped), never on the other characters str.splitlines()
    treats as line breaks, so every parser sees the same lines;
  - a section is CORRUPT when: a BEGIN arrives while it (or another section) is open (both are corrupt); an END
    doesn't match the open section (both); an END arrives with nothing open; a second section has its name; it is
    still open at the end of the log; DONE arrives while it is open; a marker or result line for it comes after DONE;
  - a result line outside its own section corrupts its owner (the program for that FEATURE id, or the test
    program) and the section it appeared in, if any;
  - (T-02) a plant-trace line outside every simd section is a problem for the whole run (its owner can't be told),
    and it also corrupts the section it appeared in, if any;
  - (T-03a) LOG and FAULT are plant-trace lines too; RUN, SPAWN, ARM and EXIT belong in a runner section
    (runner.<label>) and are treated the same way (outside every runner section: a run problem, and the section they
    appeared in is corrupt); LAB lines belong to the test program (lab_test), like TEST;
  - any other line starting with "=== CRASHLAB" is a malformed marker: it corrupts the open section, or is a
    problem for the whole run if no section is open;
  - a log must have exactly one DONE line, outside any section; otherwise that is a problem for the whole run.
A corrupt section, or any run problem, means its results can't be attributed: callers report them INCONCLUSIVE (or
fail A6), never PASS.

Run cross-checks (T-01b scope 2, finding E-03), run_problems(run_dir, locks_dir). The evidence files of one run must
agree with each other and with the folder name <suite>-<YYYYmmddTHHMMSSZ>:
  - every evidence file is present and non-empty;
  - deploy-manifest.sha256 and env.txt manifest_sha256 both equal the SHA-256 of deploy-manifest.txt;
  - env.txt run_id is the folder name; env.txt suite/profile/mutant, the manifest's profile/mutant (exactly one
    mutant= line), commands.txt's make line and its qemu-run --suite all agree with the folder's suite;
  - env.txt accelerator equals the accel lock in locks_dir;
  - result.txt: status=COMPLETE, stopped_by=guest, qemu_exit=0, dump_check_rc=0; dumps.txt: overall=OK, and its
    raw_serial_log_sha256 equals serial-raw.sha256;
  - the manifest lists at least one stage/bin binary, and each has exactly one condensed "dump ..." line in
    serial.log that says "matches manifest: yes" with the manifest's SHA-256; no dump line names another file;
  - the manifest's build stamp shows a clean tree (R21): git_modified_tracked_files=0, git_untracked_target_files=0,
    src_blob_mismatches=0, stage_blob_mismatches=0 and src_blob_files of at least 1 (T-01b scope 1);
  - (T-01b scope 4, finding E-01) env.txt qemu_identity is "PINNED sha256=<h> version=<v>" with h and v equal to the
    qemu-system-x86_64 line of locks_dir/host-tools.lock, qemu_version is v, and result.txt qemu_binary_after=OK.
    A run made with a fake QEMU, even one pinned in some other lock, therefore can't count against the repo's lock;
  - (T-01b scope 5, finding E-04) result.txt image_check_before=OK and image_check_after=OK, and image-check.txt
    lists, both "before launch:" and "after the run:", exactly the manifest's output/ image files with the
    manifest's hashes (the manifest must list at least one).
Any problem means the run is not evidence: A6 FAIL, or INCONCLUSIVE for every features row taken from it.

CLI: evidence.py check-run RUN_DIR [--locks DIR]   (prints the problems; for a boot-test run also the A1 conditions:
a clean hello section with "hello from crashlab: QNX" and END hello rc=0). Exit 0 = no problem, 1 = problems.
     evidence.py trace-hashes RUN_DIR   (T-02, A2: for every simd section, its TRACE line count and the SHA-256 of
(a) its TRACE lines without wall_ns, (b) its accept log (WRITER, ACCEPT, LOG and FAULT F2/F3 lines; T-02 sections have
only the first two), (c) the whole section, markers included; each line ends with "\n"). Exit 0 if there is at least
one simd section and none is corrupt.
"""

import argparse
import hashlib
import os
import re
import shlex
import sys

MARKER = "=== CRASHLAB"
BEGIN_RE = re.compile(r"^=== CRASHLAB BEGIN (\S+)\s*$")
END_RE = re.compile(r"^=== CRASHLAB END (\S+) rc=(-?\d+)\s*$")
DONE_RE = re.compile(r"^=== CRASHLAB DONE rc=(-?\d+)\s*$")
# The whole line, field by field: "reason=<word>" then only " key=value" fields (Codex round 2, R2-03, ruling R42).
FEATURE_RE = re.compile(r"^FEATURE (\S+) (PASS|FAIL|NOT_AVAILABLE) reason=(\S+)((?: \S+=\S*)*)$")
SIMD_KINDS = ("SCENARIO", "REPLAY", "STALL", "TRACE", "CONTACT", "WRITER", "ACCEPT", "LOG", "FAULT", "DENIED",
              "CLIENT", "SUMMARY")   # DENIED: T-03b, a refused F4 open; CLIENT: T-03c, a granted open (docs/trace-format.md)
RUNNER_KINDS = ("RUN", "SPAWN", "ARM", "EXIT")   # T-03a: a runner section's lines (docs/trace-format.md)
RESULT_RE = re.compile(r"^(FEATURE|TEST|TESTS|TRIAL|EXPIRY_TRIALS|LAB|%s|%s)(?: |$)" % ("|".join(SIMD_KINDS),
                                                                                       "|".join(RUNNER_KINDS)))
MOTOR_TEST = "motor_test"
SIM_TEST = "sim_test"
LAB_TEST = "lab_test"
SIMD_OWNER = "<a simd section>"
RUNNER_OWNER = "<a runner section>"
SIMD_SECTION_RE = re.compile(r"^simd(?:\.[A-Za-z0-9-]{1,24})?$")
RUNNER_SECTION_RE = re.compile(r"^runner\.[A-Za-z0-9-]{1,24}$")


def is_simd_section(name):
    return bool(name) and SIMD_SECTION_RE.match(name) is not None


def is_runner_section(name):
    return bool(name) and RUNNER_SECTION_RE.match(name) is not None


def lines_of(text):
    """Split on "\\n" only and drop one trailing "\\r" per line (see the module docstring)."""
    parts = text.split("\n")
    if parts and parts[-1] == "":
        parts.pop()
    return [p[:-1] if p.endswith("\r") else p for p in parts]


class Log:
    """The parsed log: sections, corrupt sections with their reasons, and run-level problems."""

    def __init__(self):
        self.sections = {}   # name -> {"lines": [...], "rc": int or None, "ended": bool}
        self.corrupt = {}    # name -> [reason, ...]
        self.problems = []   # reasons that affect the whole run
        self.done = []       # the rc of every DONE line, in order

    def mark(self, name, why):
        reasons = self.corrupt.setdefault(name, [])
        if why not in reasons:
            reasons.append(why)

    def section_problems(self, name):
        """Reasons why `name`'s results can't be used: run problems first, then the section's own."""
        return list(self.problems) + list(self.corrupt.get(name, []))


def result_owner(line, feature_owner, test_owner=MOTOR_TEST):
    """None if `line` is not a result line; else the section that owns it ("" if no known owner, SIMD_OWNER for a
    plant-trace line, which any simd section may hold)."""
    m = RESULT_RE.match(line)
    if not m:
        return None
    if m.group(1) == "FEATURE":
        parts = line.split()
        return feature_owner.get(parts[1], "") if len(parts) > 1 else ""
    if m.group(1) in SIMD_KINDS:
        return SIMD_OWNER
    if m.group(1) in RUNNER_KINDS:
        return RUNNER_OWNER
    return test_owner


def parse(text, feature_owner=None, test_owner=MOTOR_TEST):
    """Parse a condensed serial log. feature_owner maps a FEATURE id to the program whose section must hold it;
    test_owner is the section that owns TEST/TESTS/TRIAL/EXPIRY_TRIALS lines (motor_test, or sim_test)."""
    feature_owner = feature_owner or {}
    log = Log()
    current = None
    after_done = False
    for n, line in enumerate(lines_of(text), 1):
        if line.startswith(MARKER):
            b, e, d = BEGIN_RE.match(line), END_RE.match(line), DONE_RE.match(line)
            if b:
                name = b.group(1)
                if after_done:
                    log.mark(name, "line %d: BEGIN %s after DONE" % (n, name))
                if current is not None:
                    why = "line %d: BEGIN %s inside open section %s" % (n, name, current)
                    log.mark(current, why)
                    log.mark(name, why)
                if name in log.sections:
                    log.mark(name, "line %d: a second section named %s" % (n, name))
                log.sections.setdefault(name, {"lines": [], "rc": None, "ended": False})
                current = name
            elif e:
                name = e.group(1)
                if after_done:
                    log.mark(name, "line %d: END %s after DONE" % (n, name))
                if current is None:
                    log.mark(name, "line %d: END %s with no section open" % (n, name))
                elif current != name:
                    why = "line %d: END %s does not match open section %s" % (n, name, current)
                    log.mark(current, why)
                    log.mark(name, why)
                    current = None
                else:
                    log.sections[name]["rc"] = int(e.group(2))
                    log.sections[name]["ended"] = True
                    current = None
            elif d:
                log.done.append(int(d.group(1)))
                if current is not None:
                    log.mark(current, "line %d: DONE inside open section %s" % (n, current))
                after_done = True
            else:
                why = "line %d: malformed marker %r" % (n, line[:80])
                if current is not None:
                    log.mark(current, why)
                else:
                    log.problems.append(why)
            continue
        owner = result_owner(line, feature_owner, test_owner)
        if owner in (SIMD_OWNER, RUNNER_OWNER):
            label = line.split(" ", 1)[0]
            kind, inside = ("plant-trace", is_simd_section) if owner == SIMD_OWNER else ("runner", is_runner_section)
            if after_done:
                log.problems.append("line %d: %s line %r after DONE" % (n, kind, label))
            if not inside(current):
                why = "line %d: %s line %r outside a %s section" % (n, kind, label,
                                                                  "simd" if owner == SIMD_OWNER else "runner")
                log.problems.append(why)
                if current is not None:
                    log.mark(current, why)
        elif owner is not None:
            what = line.split(" ", 2)[:2]
            label = " ".join(what)
            if after_done:
                target = owner or current
                why = "line %d: result line %r after DONE" % (n, label)
                if target:
                    log.mark(target, why)
                else:
                    log.problems.append(why)
            if current is None:
                why = "line %d: result line %r outside any section" % (n, label)
                if owner:
                    log.mark(owner, why)
                else:
                    log.problems.append(why)
            elif owner and owner != current:
                why = "line %d: result line %r for %s inside section %s" % (n, label, owner, current)
                log.mark(owner, why)
                log.mark(current, why)
        if current is not None:
            log.sections[current]["lines"].append(line)
    if current is not None:
        log.mark(current, "section %s never ended" % current)
    if len(log.done) != 1:
        log.problems.append("%d '=== CRASHLAB DONE' lines (exactly 1 expected)" % len(log.done))
    return log


# --- run cross-checks (T-01b scope 2) ------------------------------------------------------------------------------

# The lab's lock files (accel, host-tools.lock), independent of any card since T-02 (scope 9, ruling R32 Q9).
DEFAULT_LOCKS = os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "locks")
RUN_DIR_RE = re.compile(r"^(?P<suite>[a-z0-9-]+?)-(?P<ts>\d{8}T\d{6}Z)$")
SUITE_PROFILE = {"boot-test": "hello", "features": "features", "trace": "trace", "secpol": "secpol"}
# T-04b (R135): a controller-matrix run, `matrix-<NAME>-<UTC>`: one controller binary, built by `make matrix` from one
# committed source file (its repository path, MATRIX_SRC_RE), run through the matrix rows (host/a6_check.py)
MATRIX_SUITE_RE = re.compile(r"^matrix-([a-z][a-z0-9-]{0,23})$")
MATRIX_SRC_RE = re.compile(r"^(?!.*(?:^|/)\.\.?(?:/|$))(?!.*//)[A-Za-z0-9_][A-Za-z0-9_./-]{0,199}\.c$")
EVIDENCE_FILES = ("deploy-manifest.txt", "deploy-manifest.sha256", "env.txt", "commands.txt", "result.txt",
                  "dumps.txt", "serial.log", "serial-raw.sha256", "image-check.txt")
MANIFEST_BIN_RE = re.compile(r"^([0-9a-f]{64})  stage/bin/(\S+)$")
MANIFEST_IMAGE_RE = re.compile(r"^([0-9a-f]{64})  (output/\S+)$")
IMAGE_CHECK_SECTIONS = ("before launch:", "after the run:")
DUMP_LINE_RE = re.compile(r"^dump /data/crashlab/bin/(\S+): (\d+) B, sha256 ([0-9a-f]{64}), matches manifest: (yes|no)$")


def read_text(path):
    try:
        with open(path, "rb") as f:
            return f.read().decode("latin-1")
    except OSError:
        return None


def kv(text):
    """key=value lines (first occurrence wins); lines starting with '#' or a space are skipped."""
    out = {}
    for line in lines_of(text or ""):
        if "=" in line and not line.startswith(("#", " ")):
            k, v = line.split("=", 1)
            out.setdefault(k, v)
    return out


def expected_for(folder):
    """What the folder name says the run is: suite, profile, mutant and make line; None if it isn't a run name."""
    m = RUN_DIR_RE.match(folder)
    if not m:
        return None
    suite = m.group("suite")
    s = re.match(r"^(sim|lab)(?:-(m[0-9]+))?$", suite)
    if s:
        mutant = s.group(2)
        return {"suite": suite, "profile": s.group(1), "mutant": mutant or "none",
                "make": "make %s" % s.group(1) + (" MUTANT=%s" % mutant if mutant else "")}
    t = re.match(r"^target-test(?:-(m[0-9]+))?$", suite)
    if t:
        mutant = t.group(1)
        return {"suite": suite, "profile": "tests", "mutant": mutant or "none",
                "make": "make target-test" + (" MUTANT=%s" % mutant if mutant else "")}
    x = MATRIX_SUITE_RE.match(suite)
    if x:   # T-04b (R135, the controller matrix): the make line names the source, so run_problems completes it
        return {"suite": suite, "profile": "matrix", "mutant": "none", "matrix_name": x.group(1),
                "make": "make matrix CTRL=<the manifest's matrix_ctl_src> NAME=%s" % x.group(1)}
    if suite in SUITE_PROFILE:
        return {"suite": suite, "profile": SUITE_PROFILE[suite], "mutant": "none", "make": "make " + suite}
    return None


def first_token(text):
    parts = (text or "").split()
    return parts[0] if parts else ""


LOCK_QEMU_RE = re.compile(r"^qemu-system-x86_64 sha256=([0-9a-f]{64}) version=(.+)$")


def read_locks(locks_dir):
    qemu = [LOCK_QEMU_RE.match(l) for l in lines_of(read_text(os.path.join(locks_dir, "host-tools.lock")) or "")
            if l.startswith("qemu-system-x86_64 ")]
    return {"accel": (read_text(os.path.join(locks_dir, "accel")) or "").strip(),
            "qemu": qemu[0].groups() if len(qemu) == 1 and qemu[0] else None,
            "host_tools_lock": os.path.join(locks_dir, "host-tools.lock")}


def run_problems(run_dir, locks_dir=DEFAULT_LOCKS):
    name = os.path.basename(os.path.normpath(run_dir))
    exp = expected_for(name)
    if exp is None:
        return ["folder name %s is not <suite>-<YYYYmmddTHHMMSSZ> for a known suite" % name]
    files = {f: read_text(os.path.join(run_dir, f)) for f in EVIDENCE_FILES}
    p = ["%s missing or empty" % f for f, t in files.items() if not t]
    man_text, env_text = files["deploy-manifest.txt"] or "", files["env.txt"] or ""
    man, env = kv(man_text), kv(env_text)
    if exp["profile"] == "matrix":   # T-04b (R135): the make line is `make matrix CTRL=<source> NAME=<the folder's>`
        src = man.get("matrix_ctl_src", "")
        if not MATRIX_SRC_RE.match(src):
            p.append("deploy-manifest.txt matrix_ctl_src=%r is not a repository path of one .c file (T-04b)" % src[:80])
        exp = dict(exp, make="make matrix CTRL=%s NAME=%s" % (src, exp["matrix_name"]))
    result, dumps = kv(files["result.txt"]), kv(files["dumps.txt"])
    locks = read_locks(locks_dir)

    actual = hashlib.sha256(man_text.encode("latin-1")).hexdigest()
    stored = first_token(files["deploy-manifest.sha256"])
    if stored != actual:
        p.append("deploy-manifest.sha256 says %s, deploy-manifest.txt hashes to %s" % (stored or "nothing", actual))
    if env.get("manifest_sha256") != actual:
        p.append("env.txt manifest_sha256=%s, deploy-manifest.txt hashes to %s" % (env.get("manifest_sha256"), actual))

    if env.get("run_id") != name:
        p.append("env.txt run_id=%s, folder is %s" % (env.get("run_id"), name))
    for key in ("suite", "profile", "mutant"):
        if env.get(key) != exp[key]:
            p.append("env.txt %s=%s, folder %s says %s" % (key, env.get(key), name, exp[key]))
    if man.get("profile") != exp["profile"]:
        p.append("deploy-manifest.txt profile=%s, folder %s says %s" % (man.get("profile"), name, exp["profile"]))
    mutant_lines = [l for l in lines_of(man_text) if l.startswith("mutant=")]
    if len(mutant_lines) != 1:
        p.append("deploy-manifest.txt has %d mutant= lines (R20: exactly 1)" % len(mutant_lines))
    elif man.get("mutant") != exp["mutant"]:
        p.append("deploy-manifest.txt mutant=%s, folder %s says %s" % (man.get("mutant"), name, exp["mutant"]))

    cmd_lines = lines_of(files["commands.txt"] or "")
    makes = [l[len("make: "):] for l in cmd_lines if l.startswith("make: ")]
    if makes != [exp["make"]]:
        p.append("commands.txt make line(s) %s, folder %s says %r" % (makes, name, exp["make"]))
    runs = [l for l in cmd_lines if l.startswith("qemu-run:")]
    suites = []
    for l in runs:
        try:
            toks = shlex.split(l[len("qemu-run:"):])
        except ValueError:
            toks = []
        suites += [toks[i + 1] for i, t in enumerate(toks[:-1]) if t == "--suite"]
    if suites != [exp["suite"]]:
        p.append("commands.txt qemu-run --suite %s, folder %s says %s" % (suites, name, exp["suite"]))

    if env.get("accelerator") != locks["accel"]:
        p.append("env.txt accelerator=%s, card lock says %s" % (env.get("accelerator"), locks["accel"]))
    if locks["qemu"] is None:
        p.append("%s has no single well-formed qemu-system-x86_64 line" % locks["host_tools_lock"])
    else:
        want = "PINNED sha256=%s version=%s" % locks["qemu"]
        if env.get("qemu_identity") != want:
            p.append("env.txt qemu_identity=%s, the lock pins sha256=%s version=%s (T-01b scope 4)"
                     % ((env.get("qemu_identity"),) + locks["qemu"]))
        if env.get("qemu_version") != locks["qemu"][1]:
            p.append("env.txt qemu_version=%s, the lock pins %s" % (env.get("qemu_version"), locks["qemu"][1]))
    for key in ("image_check_before", "image_check_after"):
        if result.get(key) != "OK":
            p.append("result.txt %s=%s (OK needed: QEMU must boot unchanged copies of the checked image, T-01b scope 5)"
                     % (key, result.get(key)))
    images = {}
    for l in lines_of(man_text):
        m = MANIFEST_IMAGE_RE.match(l)
        if m:
            images[m.group(2)] = m.group(1)
    if not images:
        p.append("deploy-manifest.txt lists no output/ image file")
    listed, current = {}, None
    for l in lines_of(files["image-check.txt"] or ""):
        if l in IMAGE_CHECK_SECTIONS:
            current = listed.setdefault(l, {})
        elif current is not None:
            parts = l.split("  ", 1)
            if len(parts) == 2:
                current[parts[1]] = parts[0]
    for section in IMAGE_CHECK_SECTIONS:
        if listed.get(section) != images:
            p.append("image-check.txt '%s' does not list the manifest's image files with their hashes" % section)
    if result.get("qemu_binary_after") != "OK":
        p.append("result.txt qemu_binary_after=%s (OK needed: the QEMU that ran must still be the pinned one)"
                 % result.get("qemu_binary_after"))

    if result.get("status") != "COMPLETE":
        p.append("result.txt status=%s (not COMPLETE)" % result.get("status"))
    for key, want in (("stopped_by", "guest"), ("qemu_exit", "0"), ("dump_check_rc", "0")):
        if result.get(key) != want:
            p.append("result.txt %s=%s (%s needed)" % (key, result.get(key), want))
    if dumps.get("overall") != "OK":
        p.append("dumps.txt overall=%s (OK needed)" % dumps.get("overall"))
    if dumps.get("raw_serial_log_sha256") != first_token(files["serial-raw.sha256"]):
        p.append("dumps.txt raw_serial_log_sha256=%s, serial-raw.sha256 says %s"
                 % (dumps.get("raw_serial_log_sha256"), first_token(files["serial-raw.sha256"]) or "nothing"))

    bins = {}
    for l in lines_of(man_text):
        m = MANIFEST_BIN_RE.match(l)
        if m:
            bins[m.group(2)] = m.group(1)
    if not bins:
        p.append("deploy-manifest.txt lists no stage/bin binary")
    seen = {}
    for l in lines_of(files["serial.log"] or ""):
        m = DUMP_LINE_RE.match(l)
        if m:
            seen.setdefault(m.group(1), []).append((m.group(3), m.group(4)))
    for b, sha in sorted(bins.items()):
        got = seen.get(b, [])
        if len(got) != 1:
            p.append("serial.log has %d dump lines for %s (exactly 1 needed)" % (len(got), b))
        elif got[0] != (sha, "yes"):
            p.append("serial.log dump line for %s says sha256 %s, matches manifest: %s; manifest says %s"
                     % (b, got[0][0], got[0][1], sha))
    for b in sorted(set(seen) - set(bins)):
        p.append("serial.log has a dump line for %s, which the manifest doesn't list" % b)

    if man.get("git_modified_tracked_files") != "0":
        p.append("built from a tree with modified tracked files (%s) (R21)" % man.get("git_modified_tracked_files"))
    if man.get("git_untracked_target_files") != "0":
        p.append("built with untracked files in target/ (%s)" % man.get("git_untracked_target_files"))
    for key in ("src_blob_mismatches", "stage_blob_mismatches"):
        if man.get(key) != "0":
            p.append("deploy-manifest.txt %s=%s (T-01b scope 1: 0 needed)" % (key, man.get(key)))
    if not (man.get("src_blob_files") or "").isdigit() or int(man["src_blob_files"]) < 1:
        p.append("deploy-manifest.txt src_blob_files=%s (T-01b scope 1: at least 1 needed)" % man.get("src_blob_files"))
    return p


# --- simd sections (T-02, docs/trace-format.md) ---------------------------------------------------------------

def plant_text(lines):
    """The TRACE lines without their last field (wall_ns), each with "\n": what A2 compares."""
    return "".join(l.rsplit(" ", 1)[0] + "\n" for l in lines if l.startswith("TRACE "))


INPUT_FAULT_RE = re.compile(r"^FAULT \d+ F[23] ")


def is_input_line(line):
    """A line of the accept log (docs/trace-format.md): WRITER, ACCEPT, LOG, FAULT F2/F3 (not F1/F5: computed)."""
    return line.startswith(("WRITER ", "ACCEPT ", "LOG ")) or INPUT_FAULT_RE.match(line) is not None


def writer_plain(line):
    """A live WRITER open carries the client's uid/gid/type (R96 #1), read from the kernel's client info. That witness
    is observed evidence, not a replay input -- the core cannot recompute it -- so the accept log reduces the line to
    the plain 'WRITER <tick> open'. The witness itself is checked by the WRITER-witness rule, never by replay."""
    return " ".join(line.split()[:3]) if line.startswith("WRITER ") and " open uid=" in line else line


def accept_log(lines):
    """The accept log a replay takes, each line with "\n": WRITER, ACCEPT, LOG and FAULT F2/F3 lines (T-03a); a T-02
    section has only WRITER and ACCEPT lines, so its accept log is unchanged. A T-03b WRITER open's witness (uid/gid/
    type) is dropped here (writer_plain): it is kernel evidence, not a replay input."""
    return "".join(writer_plain(l) + "\n" for l in lines if is_input_line(l))


def section_text(name, sec):
    end = "=== CRASHLAB END %s rc=%s\n" % (name, sec["rc"]) if sec["ended"] else ""
    return "=== CRASHLAB BEGIN %s\n" % name + "".join(l + "\n" for l in sec["lines"]) + end


def sha_text(text):
    return hashlib.sha256(text.encode("latin-1")).hexdigest()


def trace_hashes(log):
    """[(section name, TRACE line count, plant sha, accept-log sha, section sha, problems)] for every simd section."""
    out = []
    for name, sec in log.sections.items():
        if is_simd_section(name):
            out.append((name, sum(1 for l in sec["lines"] if l.startswith("TRACE ")), sha_text(plant_text(sec["lines"])),
                        sha_text(accept_log(sec["lines"])), sha_text(section_text(name, sec)),
                        log.section_problems(name)))
    return out


def boot_test_problems(log):
    """A1 conditions (T-01 lead review of ff6036e) on a parsed boot-test log."""
    p = log.section_problems("hello")
    sec = log.sections.get("hello")
    if sec is None or not sec["ended"]:
        p.append("no complete hello section")
    else:
        if sec["rc"] != 0:
            p.append("END hello rc=%s (0 needed)" % sec["rc"])
        if not any(l.startswith("hello from crashlab: QNX") for l in sec["lines"]):
            p.append("no 'hello from crashlab: QNX' line in the hello section")
    return p


def main(argv):
    ap = argparse.ArgumentParser(description="T-01b run cross-checks for one run folder; T-02 trace hashes")
    ap.add_argument("command", choices=["check-run", "trace-hashes"])
    ap.add_argument("run_dir")
    ap.add_argument("--locks", default=DEFAULT_LOCKS)
    a = ap.parse_args(argv)
    if not os.path.isdir(a.run_dir):
        print("evidence: no such folder %s" % a.run_dir)
        return 1
    if a.command == "trace-hashes":
        exp = expected_for(os.path.basename(os.path.normpath(a.run_dir)))
        owner = SIM_TEST if exp and exp["profile"] == "sim" else MOTOR_TEST
        rows = trace_hashes(parse(read_text(os.path.join(a.run_dir, "serial.log")) or "", test_owner=owner))
        for name, n, plant, alog, whole, probs in rows:
            print("%s trace_lines=%d plant_sha256=%s accept_log_sha256=%s section_sha256=%s%s"
                  % (name, n, plant, alog, whole, "" if not probs else " PROBLEMS: " + "; ".join(probs)))
        bad = not rows or any(r[5] for r in rows)
        # B-T02-08 (R39): it checks the markers only, so it says so (a6's rules 9 and 10 check the content)
        print("trace-hashes: %d simd section(s), %s" % (len(rows), "problems" if bad else "markers clean"))
        return 1 if bad else 0
    problems = run_problems(a.run_dir, a.locks)
    exp = expected_for(os.path.basename(os.path.normpath(a.run_dir)))
    if exp and exp["suite"] == "boot-test":
        problems += boot_test_problems(parse(read_text(os.path.join(a.run_dir, "serial.log")) or ""))
    name = os.path.basename(os.path.normpath(a.run_dir))
    for prob in problems:
        print("  - %s" % prob)
    print("%s run=%s (%d problem(s))" % ("PASS" if not problems else "FAIL", name, len(problems)))
    return 1 if problems else 0


# ===== the new forms (T-12, T-12b; host/evidence8.py's names, taken at the swap) =====
# Everything above this line is the committed-form reader as it was beside host/evidence8.py; CORE below is a private
# copy of exactly those lines (core_copy), which the code below calls `evidence`, as host/evidence8.py did. Names
# defined below replace the ones above in this module: what callers of host/evidence.py read from the swap on.
# What this file adds, each against docs/trace-format.md:
#   - the line kinds of the T-07 form and the allowance records, LAUNCH, CYCLE and REJECT, are plant-trace lines owned
#     by a simd section ("Parser rules"; T-17 list item 2, T-11b list item 1): one outside every simd section is a
#     problem for the whole run and corrupts the section it is in, as for the committed kinds;
#   - a line inside a simd section whose kind is not a plant-trace kind corrupts that section (F-S1-2, R330: the parser
#     rules say the parser refuses unknown kinds; host/evidence.py passes them through);
#   - FAULT F8 is accept-log input, as F2 and F3 are ("Accept log and replay", T-07b): the accept log and its hash keep
#     it (host/evidence.py drops it);
#   - the form of a simd section: a committed form, the T-07 form or the 2D form, and a section that mixes forms named as
#     such (R384 item 5; T-17 list item 1);
#   - check-run compares every section hash a TEST line records (trace_sha256, runner_section_sha256) with a printed
#     section of the same log (F-S1-1, R330: check-run printed PASS on a copy whose serial.log had lines added; only
#     a6's Q12 saw it).
#
# The marker rules (sections, BEGIN/END/DONE) are host/evidence.py's parse, called unchanged: this file only adds
# problems to its result, so the lab and the checker cannot disagree about what a section is (R58 Q9).

import types  # noqa: E402

MARK = "# " + "=" * 5 + " the new forms"   # the marker line's start (built here so this line is not the marker)


def core_copy(name):
    """A private copy of the committed-form reader: this file's text up to its marker line, run as module `name`."""
    path = os.path.realpath(__file__)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    mod = types.ModuleType(name)
    mod.__file__ = path
    exec(compile(text[:text.index("\n" + MARK) + 1], path, "exec"), mod.__dict__)
    return mod


import argparse
import os
import re
import sys

CORE = core_copy("evidence_core")   # the committed-form reader above, as a module of its own
evidence = CORE   # the name the code below calls it by
for _name in ("BEGIN_RE", "DEFAULT_LOCKS", "DONE_RE", "END_RE", "LAB_TEST", "MARKER", "MOTOR_TEST", "RUNNER_KINDS", "SIM_TEST", "boot_test_problems", "expected_for", "is_runner_section", "is_simd_section", "kv", "lines_of", "plant_text", "read_text", "section_text", "sha_text", "writer_plain"):   # re-exported from CORE, unchanged
    globals()[_name] = getattr(CORE, _name)

NEW_SIMD_KINDS = ("LAUNCH", "CYCLE", "REJECT")   # docs/trace-format.md, "The T-07 form" and "REJECT and the allowance
#                                                   records"
SIMD_KINDS = evidence.SIMD_KINDS + NEW_SIMD_KINDS
INPUT_FAULT_RE = re.compile(r"^FAULT \d+ F[238] ")   # "Accept log and replay": F8 joins F2 and F3 (T-07b)
TEST_SHA_RE = re.compile(r"^TEST \S+ .* (trace_sha256|runner_section_sha256)=([0-9a-f]{64})(?: |$)")
FORMS = ("committed", "t07", "2d")


def kind(line):
    return line.split(" ", 1)[0]


def parse(text, feature_owner=None, test_owner=MOTOR_TEST):
    """host/evidence.py's parse, then the new kinds' ownership and the unknown-kind rule (F-S1-2) added to its result.
    The walk below follows parse's own section tracking: BEGIN opens, any END closes, DONE is after the sections."""
    log = evidence.parse(text, feature_owner, test_owner)
    current = None
    after_done = False
    for n, line in enumerate(lines_of(text), 1):
        if line.startswith(MARKER):
            b, e, d = BEGIN_RE.match(line), END_RE.match(line), DONE_RE.match(line)
            if b:
                current = b.group(1)
            elif e:
                current = None
            elif d:
                after_done = True
            continue
        k = kind(line)
        if k in NEW_SIMD_KINDS:
            # as host/evidence.py treats a committed plant-trace kind (its parse, "owner == SIMD_OWNER")
            if after_done:
                log.problems.append("line %d: plant-trace line %r after DONE" % (n, k))
            if not is_simd_section(current):
                why = "line %d: plant-trace line %r outside a simd section" % (n, k)
                log.problems.append(why)
                if current is not None:
                    log.mark(current, why)
        elif is_simd_section(current) and k not in SIMD_KINDS and \
                evidence.result_owner(line, feature_owner or {}, test_owner) is None:
            log.mark(current, "line %d: %r is not a plant-trace line kind (docs/trace-format.md, \"Parser rules\")"
                     % (n, line[:40]))
    return log


def is_input_line(line):
    """A line of the accept log: WRITER, ACCEPT, LOG, FAULT F2/F3/F8 (not F1/F4-F7: made from the scenario)."""
    return line.startswith(("WRITER ", "ACCEPT ", "LOG ")) or INPUT_FAULT_RE.match(line) is not None


def accept_log(lines):
    """The accept log a replay takes, each line with "\\n" (host/evidence.py's, with FAULT F8 kept)."""
    return "".join(writer_plain(l) + "\n" for l in lines if is_input_line(l))


def trace_hashes(log):
    """host/evidence.py's trace_hashes with this file's accept log."""
    out = []
    for name, sec in log.sections.items():
        if is_simd_section(name):
            lines = sec["lines"]
            out.append((name, sum(1 for l in lines if l.startswith("TRACE ")), sha_text(plant_text(lines)),
                        sha_text(accept_log(lines)), sha_text(section_text(name, sec)), log.section_problems(name)))
    return out


def section_form(lines):
    """(form, None) with form one of FORMS, or (None, reason) for a section that mixes forms or has no SCENARIO line.
    A section is 2D only when its SCENARIO line (" plant=2d ") and its LAUNCH line ("plant=2d") both say so
    (docs/trace-format.md, "The 2D form"); a committed form has no LAUNCH, CYCLE or REJECT line."""
    if not lines or not lines[0].startswith("SCENARIO "):
        return None, "the first line is not SCENARIO"
    scen2d = " plant=2d " in lines[0]
    launches = [l for l in lines if l.startswith("LAUNCH ")]
    if not launches:
        if scen2d:
            return None, "a mixed section: a 2D SCENARIO line in a section of a committed form (no LAUNCH line)"
        new = next((l for l in lines if kind(l) in ("CYCLE", "REJECT")), None)
        if new is not None:
            return None, "a mixed section: a %s line in a section of a committed form (no LAUNCH line)" % kind(new)
        return "committed", None
    if len(launches) != 1:
        return None, "%d LAUNCH lines (exactly one)" % len(launches)
    m = re.fullmatch(r"LAUNCH prefix=\S+ contract=([45]) plant=(1d|2d)", launches[0])
    if m is None:
        return None, "the LAUNCH line is not in its form: %r" % launches[0][:60]
    if (m.group(2) == "2d") != scen2d:
        return None, "a mixed section: SCENARIO %s, LAUNCH plant=%s" % ("plant=2d" if scen2d else "1D", m.group(2))
    form = "2d" if scen2d else "t07"
    width = 51 if scen2d else 13
    for line in lines:
        f = line.split(" ")
        if f[0] == "TRACE" and len(f) != width:
            return None, "a mixed section: a TRACE line of %d fields in a %s section" % (len(f) - 1, form)
        if f[0] == "CONTACT" and (len(f) == 6 and f[2].startswith("with=")) != scen2d:
            return None, "a mixed section: a CONTACT line of the other form in a %s section" % form
        if f[0] == "ACCEPT" and len(f) != (5 if scen2d else 4):
            return None, "a mixed section: an ACCEPT line of %d fields in a %s section" % (len(f) - 1, form)
    return form, None


def section_hash_problems(log):
    """F-S1-1: every section hash a TEST line records must be the SHA-256 of a printed section of the same log, of the
    kind it names (trace_sha256: a simd section; runner_section_sha256: a runner section). a6's Q12 also checks which
    section; this only checks that the log was not changed after the rows hashed it."""
    simd = {sha_text(section_text(n, s)) for n, s in log.sections.items() if is_simd_section(n)}
    runner = {sha_text(section_text(n, s)) for n, s in log.sections.items() if is_runner_section(n)}
    p = []
    for sec in log.sections.values():
        for line in sec["lines"]:
            for key, sha in re.findall(r" (trace_sha256|runner_section_sha256)=([0-9a-f]{64})(?= |$)", line) \
                    if line.startswith("TEST ") else ():
                if sha not in (simd if key == "trace_sha256" else runner):
                    p.append("serial.log: %s %s=%s... is not the hash of any printed %s section" % (
                        " ".join(line.split(" ")[:2]), key, sha[:16], "simd" if key == "trace_sha256" else "runner"))
    return p


def run_problems(run_dir, locks_dir=DEFAULT_LOCKS):
    """host/evidence.py's run cross-checks, then the section hashes of F-S1-1."""
    p = evidence.run_problems(run_dir, locks_dir)
    exp = expected_for(os.path.basename(os.path.normpath(run_dir)))
    profile = exp["profile"] if exp else None
    owner = SIM_TEST if profile == "sim" else (LAB_TEST if profile == "lab" else MOTOR_TEST)
    return p + section_hash_problems(parse(read_text(os.path.join(run_dir, "serial.log")) or "", test_owner=owner))


def main(argv):
    ap = argparse.ArgumentParser(description="checker-v8-pre (working name; not a tag, not frozen): host/evidence.py's "
                                             "check-run and trace-hashes with the forms of T-12")
    ap.add_argument("command", choices=["check-run", "trace-hashes"])
    ap.add_argument("run_dir")
    ap.add_argument("--locks", default=DEFAULT_LOCKS)
    a = ap.parse_args(argv)
    if not os.path.isdir(a.run_dir):
        print("evidence8: no such folder %s" % a.run_dir)
        return 1
    exp = expected_for(os.path.basename(os.path.normpath(a.run_dir)))
    if a.command == "trace-hashes":
        owner = SIM_TEST if exp and exp["profile"] == "sim" else MOTOR_TEST
        rows = trace_hashes(parse(read_text(os.path.join(a.run_dir, "serial.log")) or "", test_owner=owner))
        for name, n, plant, alog, whole, probs in rows:
            print("%s trace_lines=%d plant_sha256=%s accept_log_sha256=%s section_sha256=%s%s"
                  % (name, n, plant, alog, whole, "" if not probs else " PROBLEMS: " + "; ".join(probs)))
        bad = not rows or any(r[5] for r in rows)
        print("trace-hashes: %d simd section(s), %s" % (len(rows), "problems" if bad else "markers clean"))
        return 1 if bad else 0
    problems = run_problems(a.run_dir, a.locks)
    if exp and exp["suite"] == "boot-test":
        problems += boot_test_problems(parse(read_text(os.path.join(a.run_dir, "serial.log")) or ""))
    name = os.path.basename(os.path.normpath(a.run_dir))
    for prob in problems:
        print("  - %s" % prob)
    print("%s run=%s (%d problem(s))" % ("PASS" if not problems else "FAIL", name, len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
