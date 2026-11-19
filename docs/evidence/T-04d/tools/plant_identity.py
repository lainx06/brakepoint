#!/usr/bin/env python3
"""T-04d R198 (R166's byte-identity, as ruled): the three plant-trace checks of scope 2. Host only; no QNX.

    plant_identity.py b1 RUN_DIR [--core COMMIT ...]
    plant_identity.py b2 NEW_SIM_RUN EARLIER_SIM_RUN NEW_LAB_RUN
    plant_identity.py b3 NEW_RUN EARLIER_RUN

B1 (decides): every simd section of RUN_DIR, replayed on the host from its own scenario fixture (the run commit's, its
  SHA-256 the SCENARIO line's) and its own accept log, with its recorded wall times, through the core of each COMMIT
  (default: the run's own commit and T-04c's close, 1eb4440, the core before R166). A core is the commit's
  target/include headers with HEAD's tests/host/sim_replay.c, as a6's rule 9 builds it. A section is SAME through a core
  when the replay's TRACE, CONTACT, STALL, SUMMARY, WRITER, ACCEPT, LOG and FAULT lines equal the section's line for
  line (WRITER witness removed, as rule 9 does). It also prints the headers the driver uses (gcc -MM) and whether
  their blobs differ between the cores (information: the replay is the comparison).
B2 (decides): the rows whose inputs come from committed files. The sim rows S1, S2, S2-early, S3, S4-replay1 and
  S4-replay2 of NEW_SIM_RUN equal EARLIER_SIM_RUN's, and NEW_LAB_RUN's C7-replay equals its C7: their plant lines
  (PLANT below) byte for byte, and their accept logs.
B3 (reported, decides nothing): every simd section of NEW_RUN that EARLIER_RUN also has: SAME or DIFFERENT, with the
  first differing plant line. Live rows do not repeat their scheduling from run to run (CONTEXT section 2; R198).
Before any comparison each section must exist, be non-empty and hold ticks_total + 1 TRACE lines (CLAUDE.md).
PLANT: a section's TRACE lines without wall_ns, and its CONTACT, FAULT, WRITER (witness removed), ACCEPT and LOG lines,
in order; STALL, SUMMARY and wall times are timing and are not compared (docs/trace-format.md, "Determinism claim").
Exit 0: every B1/B2 comparison SAME (B3 always 0); 1: one is DIFFERENT or an input fails its check; 2: bad arguments.
It writes only into a temporary folder it removes, and refuses while any GIT_* variable is set (R43)."""

import argparse
import hashlib
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import evidence  # noqa: E402
import src_stamp  # noqa: E402

T04C_CLOSE = "1eb4440963a31c1526c3ad6a6d7e1cafb14724a7"
DRIVER = "tests/host/sim_replay.c"
REPLAYED = ("TRACE ", "CONTACT ", "STALL ", "SUMMARY ", "WRITER ", "ACCEPT ", "LOG ", "FAULT ")
B2_SIM_ROWS = ("S1", "S2", "S2-early", "S3", "S4-replay1", "S4-replay2")


class Bad(Exception):
    """An input that fails its check (exit 1)."""


def git(*args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True,
                       env=src_stamp.git_run_env())
    if p.returncode != 0:
        raise Bad("git %s: %s" % (" ".join(args), p.stderr.decode("utf-8", "replace").strip()))
    return p.stdout


def sections(run_dir):
    """{name: lines} of every simd section of the run's serial.log; each checked to be usable for a comparison."""
    path = os.path.join(run_dir, "serial.log")
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        raise Bad("%s is missing or empty" % path)
    owner = evidence.SIM_TEST if os.path.basename(os.path.normpath(run_dir)).startswith("sim-") else evidence.LAB_TEST
    log = evidence.parse(evidence.read_text(path) or "", test_owner=owner)
    out = {}
    for name, sec in log.sections.items():
        if evidence.is_simd_section(name):
            if log.section_problems(name) or not sec["ended"] or sec["rc"] != 0:
                raise Bad("%s: section %s is not clean or did not end with rc=0" % (run_dir, name))
            out[name] = sec["lines"]
    if not out:
        raise Bad("%s has no simd section" % run_dir)
    return out


def usable(name, lines):
    """The section's own size check: a SCENARIO line and ticks_total + 1 TRACE lines (0 .. ticks_total)."""
    if not lines or not lines[0].startswith("SCENARIO "):
        raise Bad("%s has no SCENARIO line" % name)
    n = int(evidence.kv(lines[0].replace(" ", "\n")).get("ticks_total", "-1"))
    ticks = [int(l.split(" ")[1]) for l in lines if l.startswith("TRACE ")]
    if n < 1 or ticks != list(range(n + 1)):
        raise Bad("%s does not hold TRACE 0 .. ticks_total once each" % name)
    return n


def plant(lines):
    """PLANT (the module docstring)."""
    out = []
    for l in lines:
        if l.startswith("TRACE "):
            out.append(l.rsplit(" ", 1)[0])
        elif l.startswith(("CONTACT ", "FAULT ", "ACCEPT ", "LOG ")):
            out.append(l)
        elif l.startswith("WRITER "):
            out.append(evidence.writer_plain(l))
    return out


def accept_log(lines):
    return [evidence.writer_plain(l) for l in lines if evidence.is_input_line(l)]


def sha(lines):
    return hashlib.sha256("".join(l + "\n" for l in lines).encode("latin-1")).hexdigest()


def first_difference(a, b):
    for i in range(max(len(a), len(b))):
        x = a[i] if i < len(a) else "(none)"
        y = b[i] if i < len(b) else "(none)"
        if x != y:
            return "line %d: %r against %r" % (i + 1, x[:100], y[:100])
    return ""


def build_driver(tmp, commit, edit=None):
    """HEAD's replay driver built against commit's target/include (git objects only). edit(name, bytes) may change a
    header before the build (a seeded change, for the tests). Returns (exe, headers used, {header: blob})."""
    inc = os.path.join(tmp, "core-%s" % commit[:12], "include")
    os.makedirs(inc)
    blobs = {}
    for entry in git("ls-tree", commit, "target/include/").decode().splitlines():
        meta, path = entry.split("\t", 1)
        data = git("cat-file", "blob", meta.split()[2])
        if edit is not None:
            data = edit(os.path.basename(path), data)
        blobs[os.path.basename(path)] = meta.split()[2]
        with open(os.path.join(inc, os.path.basename(path)), "wb") as f:
            f.write(data)
    src = os.path.join(tmp, "core-%s" % commit[:12], "sim_replay.c")
    with open(src, "wb") as f:
        f.write(git("show", "HEAD:" + DRIVER))
    exe = os.path.join(tmp, "core-%s" % commit[:12], "sim_replay")
    r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", inc, "-o", exe, src],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise Bad("the replay driver does not build against %s's core: %s" % (commit[:12], r.stderr[:300]))
    m = subprocess.run(["gcc", "-std=c11", "-MM", "-I", inc, src], capture_output=True, text=True, timeout=60)
    used = sorted({os.path.basename(t) for t in m.stdout.replace("\\\n", " ").split()[1:] if t.endswith(".h")})
    return exe, used, blobs


def replay(exe, tmp, commit, name, lines):
    """The replay's REPLAYED lines for one section through one core, and its exit code."""
    sc = dict(t.split("=", 1) for t in lines[0].split(" ")[1:] if "=" in t)
    scen = git("show", "%s:target/tests/fixtures/%s" % (commit, sc.get("file", "")))
    if hashlib.sha256(scen).hexdigest() != sc.get("sha256"):
        raise Bad("%s: the fixture %s at %s is not the one the SCENARIO line names" % (name, sc.get("file"),
                                                                                   commit[:12]))
    base = os.path.join(tmp, name)
    for ext, data in (("scn", scen), ("log", "".join(l + "\n" for l in accept_log(lines)).encode("latin-1")),
                      ("walls", "".join(l.split()[-1] + "\n" for l in lines if l.startswith("TRACE ")).encode())):
        with open("%s.%s" % (base, ext), "wb") as f:
            f.write(data)
    r = subprocess.run([exe, base + ".scn", base + ".log", base + ".walls", name[len("simd."):]], capture_output=True,
                       text=True, timeout=120)
    return r.returncode, [l for l in r.stdout.splitlines() if l.startswith(REPLAYED)]


def b1(run_dir, cores, edit=None):
    """B1: (all SAME, report lines)."""
    man = evidence.read_text(os.path.join(run_dir, "deploy-manifest.txt")) or ""
    m = re.search(r"(?m)^git_commit=([0-9a-f]{40})$", man)
    if not m:
        raise Bad("%s's manifest has no git_commit" % run_dir)
    commits = [m.group(1) if c == "run" else git("rev-parse", "--verify", c + "^{commit}").decode().strip()
               for c in cores]
    secs = sections(run_dir)
    out, ok = ["B1 run %s: %d simd section(s), through %s" % (
        os.path.basename(os.path.normpath(run_dir)), len(secs), ", ".join(c[:12] for c in commits))], True
    with tempfile.TemporaryDirectory() as tmp:
        built = {c: build_driver(tmp, c, edit) for c in dict.fromkeys(commits)}
        used = built[commits[0]][1]
        for c in commits[1:]:
            diff = [h for h in used if built[c][2].get(h) != built[commits[0]][2].get(h)]
            out.append("B1 core headers the driver uses (%s): %s; blobs that differ at %s from %s: %s" % (
                len(used), " ".join(used), c[:12], commits[0][:12], " ".join(diff) or "none"))
        for name in sorted(secs):
            usable(name, secs[name])
            want = [evidence.writer_plain(l) for l in secs[name] if l.startswith(REPLAYED)]
            for c in dict.fromkeys(commits):
                rc, got = replay(built[c][0], tmp, c, name, secs[name])
                same = rc == 0 and got == want
                ok = ok and same
                out.append("B1 %s core %s: %s%s" % (name, c[:12], "SAME" if same else "DIFFERENT",
                                                     "" if same else " (rc=%d; %s)" % (rc, first_difference(want, got))))
    out.append("B1: %s" % ("SAME, every section through every core" if ok else "DIFFERENT"))
    return ok, out


def pair(a_name, a, b_name, b):
    """(SAME?, line) for two sections' plant lines and accept logs, each checked usable first."""
    na, nb = usable(a_name, a), usable(b_name, b)
    pa, pb, la, lb = plant(a), plant(b), accept_log(a), accept_log(b)
    if not pa or not pb or na != nb:
        return False, "%s / %s: not comparable (ticks %d / %d)" % (a_name, b_name, na, nb)
    same = pa == pb and la == lb
    return same, "%s / %s: plant %s (%d lines, sha256 %s / %s), accept log %s%s" % (
        a_name, b_name, "SAME" if pa == pb else "DIFFERENT", len(pa), sha(pa)[:16], sha(pb)[:16],
        "SAME" if la == lb else "DIFFERENT", "" if same else " (first difference %s)" % (
            first_difference(pa, pb) or first_difference(la, lb)))


def b2(new_sim, old_sim, new_lab):
    ns, os_, nl = sections(new_sim), sections(old_sim), sections(new_lab)
    out, ok = ["B2 sim %s against %s; lab %s C7-replay against C7" % tuple(
        os.path.basename(os.path.normpath(p)) for p in (new_sim, old_sim, new_lab))], True
    for row in B2_SIM_ROWS:
        k = "simd." + row
        if k not in ns or k not in os_:
            ok = False
            out.append("B2 %s: missing in %s" % (row, "the new run" if k not in ns else "the earlier run"))
            continue
        same, line = pair(k + " (new)", ns[k], k + " (earlier)", os_[k])
        ok = ok and same
        out.append("B2 " + line)
    if "simd.C7" not in nl or "simd.C7-replay" not in nl:
        ok = False
        out.append("B2 C7-replay: the lab run lacks simd.C7 or simd.C7-replay")
    else:
        same, line = pair("simd.C7-replay", nl["simd.C7-replay"], "simd.C7", nl["simd.C7"])
        ok = ok and same
        out.append("B2 " + line)
    out.append("B2: %s" % ("SAME, every row byte for byte" if ok else "DIFFERENT"))
    return ok, out


def b3(new_run, old_run):
    ns, os_ = sections(new_run), sections(old_run)
    out = ["B3 %s against %s (reported; decides nothing: live rows do not repeat their scheduling, R198)" % (
        os.path.basename(os.path.normpath(new_run)), os.path.basename(os.path.normpath(old_run)))]
    for name in sorted(set(ns) & set(os_)):
        out.append("B3 " + pair(name, ns[name], name, os_[name])[1])
    for name in sorted(set(ns) ^ set(os_)):
        out.append("B3 %s: only in the %s run" % (name, "new" if name in ns else "earlier"))
    return True, out


def main(argv):
    ap = argparse.ArgumentParser(description="T-04d R198: the plant-trace checks B1, B2 and B3.", allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("b1", allow_abbrev=False)
    p1.add_argument("run_dir")
    p1.add_argument("--core", action="append")
    p2 = sub.add_parser("b2", allow_abbrev=False)
    p2.add_argument("new_sim")
    p2.add_argument("old_sim")
    p2.add_argument("new_lab")
    p3 = sub.add_parser("b3", allow_abbrev=False)
    p3.add_argument("new_run")
    p3.add_argument("old_run")
    a = ap.parse_args(argv)
    if src_stamp.git_env_names(os.environ):
        print("plant identity: refused, GIT_* variables are set; run it with them removed (R43)")
        return 2
    try:
        if a.cmd == "b1":
            ok, out = b1(a.run_dir, a.core or ["run", T04C_CLOSE])
        elif a.cmd == "b2":
            ok, out = b2(a.new_sim, a.old_sim, a.new_lab)
        else:
            ok, out = b3(a.new_run, a.old_run)
    except Bad as e:
        print("plant identity: %s" % e)
        return 1
    print("\n".join(out))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
