#!/usr/bin/env python3
"""T-02 R42/R43: the red and green runs of Codex round 2's findings, each in a fresh scratch clone (sandbox, host only).

Usage: r42_redgreen.py FINDING MODE
  FINDING  r2-03 | r2-02 | src-stamp | r2-01 | r2-01-alias
  MODE     base: a fresh clone of this repository's HEAD (the commit before the fix);
           work: a fresh clone of HEAD with this checkout's changed or new files under OVERLAY copied over it (the
                 fix; each copied file is listed with its sha256) and committed in the clone.
Prints the commands it runs and their output. Paths inside the scratch directory print as <tmp>. Git runs here with
every GIT_* variable removed (as the checks' callers do since R43); the names removed are printed.
"""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OVERLAY = ("host", "tests/host", "docs/evidence/T-02/s5-plant-check.sh", "docs/evidence/T-02/acceptance-checks.sh",
           "Makefile")
T02 = ("features-20261112T153435Z", "secpol-20261112T153549Z", "trace-20261112T153655Z")
GIT_NAMES = sorted(k for k in os.environ if k.startswith("GIT_"))
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def sh(cmd, cwd, tmp, env=None, show=None):
    """Run cmd; print it (or `show`) and its output, scrubbed; return (rc, output)."""
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env or ENV, timeout=1200)
    out = (r.stdout + r.stderr).replace(tmp, "<tmp>")
    print("$ " + (show or " ".join(cmd)).replace(tmp, "<tmp>"))
    return r.returncode, out


def changed_files():
    r = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--untracked-files=all", "--"] + list(OVERLAY),
                       capture_output=True, text=True, env=ENV, check=True)
    out = []
    for line in r.stdout.splitlines():
        path = line[3:]
        full = os.path.join(REPO, path)
        if os.path.isfile(full) and not path.endswith(".pyc") and "__pycache__" not in path:
            out.append(path)
    return sorted(out)


def clone(tmp, mode):
    c = os.path.join(tmp, "repo")
    subprocess.run(["git", "clone", "-q", REPO, c], check=True, env=ENV)
    head = subprocess.run(["git", "-C", c, "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                          env=ENV).stdout.strip()
    print("# fresh clone of HEAD %s (%s); GIT_* removed: %s" % (head, mode, " ".join(GIT_NAMES) or "none"))
    if mode == "work":
        for path in changed_files():
            dest = os.path.join(c, path)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy(os.path.join(REPO, path), dest)
            print("# overlay %s sha256 %s" % (path, sha(dest)))
        subprocess.run(["git", "-C", c, "add", "-A", "--"] + list(OVERLAY), check=True, env=ENV)
        subprocess.run(["git", "-C", c, "-c", "user.name=r42", "-c", "user.email=r42@example.invalid", "commit", "-q",
                        "-m", "r42 work: this checkout's fix"], check=True, env=ENV)
        print("# the overlay is committed in the clone, so each attack below starts from a clean tree")
    return c


def edit(path, old, new):
    with open(path, encoding="latin-1", newline="") as f:
        text = f.read()
    if text.count(old) != 1:
        raise SystemExit("r42_redgreen: the edit does not apply (%d matches) in %s" % (text.count(old), path))
    with open(path, "w", encoding="latin-1", newline="") as f:
        f.write(text.replace(old, new))


def r2_03(c, tmp):
    """R2-03: a malformed FEATURE line in the features run (Codex's trailing BROKEN; the wrong-checkout extra line)."""
    line = ("FEATURE resmgr PASS reason=open_read_stat_match path=/dev/fc/rm read_bytes=22 text_match=yes "
            "st_type=S_IFNAM st_size=22\r\n")
    variants = (("unedited copies", None, None),
                ("Codex (round 2): ' BROKEN' after the reason value", line,
                 line.replace("reason=open_read_stat_match ", "reason=open_read_stat_match BROKEN ")),
                ("wrong-checkout R2-03: an extra 'FEATURE resmgr PASS' line after the valid one", line,
                 line + "FEATURE resmgr PASS\r\n"))
    for i, (what, old, new) in enumerate(variants):
        d = os.path.join(tmp, "runs%d" % i)
        for n in T02:
            shutil.copytree(os.path.join(c, "docs", "evidence", "T-02", "runs", n), os.path.join(d, n))
        if old is not None:
            edit(os.path.join(d, T02[0], "serial.log"), old, new)
        print("\n## %s" % what)
        rc, out = sh([sys.executable, "-I", os.path.join(c, "host", "features_table.py")] +
                     [os.path.join(d, n) for n in T02], c, tmp,
                     show="python3 -I host/features_table.py " + " ".join("<tmp>/runs%d/%s" % (i, n) for n in T02))
        rows = [l for l in out.splitlines() if l.startswith("| ") and not l.startswith(("| Feature", "|---"))]
        print("rc=%d; rows: %d PASS, %d INCONCLUSIVE" % (rc, sum("| PASS |" in r for r in rows),
                                                          sum("| INCONCLUSIVE |" in r for r in rows)))
        print("resmgr row: " + next((r for r in rows if r.startswith("| Resource manager")), "(none)")[:300])


R39_RUN = "sim-20261112T184819Z"   # at 41c8e3d
PROBE = """import hashlib, os, subprocess, sys
sys.path.insert(0, "host")
import a6_check
c = sys.argv[1]
exe, blob = a6_check.replay_driver(c)
got = open(os.path.join(os.path.dirname(exe), "include", "sim_core.h"), "rb").read()
real = subprocess.run(["git", "--no-replace-objects", "cat-file", "blob", c + ":target/include/sim_core.h"],
                      capture_output=True, check=True).stdout
print("rule 9 compiled sim_core.h sha256 %s; %s:target/include/sim_core.h (no replace objects) sha256 %s: %s" % (
    hashlib.sha256(got).hexdigest()[:16], c[:7], hashlib.sha256(real).hexdigest()[:16],
    "the run commit's" if got == real else "ANOTHER commit's core"))
"""


def full(c, short):
    return subprocess.run(["git", "-C", c, "--no-replace-objects", "rev-parse", short + "^{commit}"],
                          capture_output=True, text=True, env=ENV, check=True).stdout.strip()


def blob_lines(out):
    return [l for l in out.splitlines() if "sim_core.h at" in l or l.startswith(("EQUAL", "DIFFER", "FAIL", "s5 plant",
                                                                                 "refused"))]


def a6_lines(out):
    """a6's verdict lines and its first five problems."""
    probs = [l for l in out.splitlines() if l.startswith("  - ")]
    return "\n".join([l for l in out.splitlines() if l.startswith("A6 ") or "rule 9: replay driver" in l] + probs[:5]
                     + (["  ... %d more" % (len(probs) - 5)] if len(probs) > 5 else []))


def r2_02(c, tmp):
    """R2-02: replacement objects make s5-plant-check.sh and a6 rule 9 compile another commit's core."""
    new, old = full(c, "41c8e3d"), full(c, "2eaa949")
    run = os.path.join(c, "docs", "evidence", "T-02", "runs", R39_RUN)
    s5 = [os.path.join(c, "docs", "evidence", "T-02", "s5-plant-check.sh"), run]
    s5_show = "docs/evidence/T-02/s5-plant-check.sh docs/evidence/T-02/runs/" + R39_RUN
    print("# the run's commit %s; the replacement %s" % (new[:12], old[:12]))
    print("\n## no replacement")
    rc, out = sh(s5, c, tmp, show=s5_show)
    print("\n".join(blob_lines(out)) + "\nrc=%d" % rc)

    print("\n## (i) Codex's setup: a bare GIT_DIR whose objects are the repository's (alternates), with refs/replace")
    fake = os.path.join(tmp, "fakegit")
    subprocess.run(["git", "init", "--bare", "-q", fake], check=True, env=ENV)
    with open(os.path.join(fake, "objects", "info", "alternates"), "w") as f:
        f.write(os.path.join(c, ".git", "objects") + "\n")
    os.makedirs(os.path.join(fake, "refs", "replace"), exist_ok=True)
    with open(os.path.join(fake, "refs", "replace", new), "w") as f:
        f.write(old + "\n")
    rc, out = sh(s5, c, tmp, env=dict(ENV, GIT_DIR=fake), show="GIT_DIR=<tmp>/fakegit " + s5_show)
    print("\n".join(blob_lines(out)) + "\nrc=%d" % rc)
    rc, out = sh([sys.executable, "-I", "host/a6_check.py", os.path.dirname(run), "--only", R39_RUN], c, tmp,
                 env=dict(ENV, GIT_DIR=fake), show="GIT_DIR=<tmp>/fakegit python3 -I host/a6_check.py "
                 "docs/evidence/T-02/runs --only " + R39_RUN)
    print(a6_lines(out) + "\nrc=%d" % rc)

    print("\n## (ii) a replace ref in the clone's own .git: git replace %s %s" % (new[:12], old[:12]))
    subprocess.run(["git", "-C", c, "replace", new, old], check=True, env=ENV)
    rc, out = sh(s5, c, tmp, show=s5_show)
    print("\n".join(blob_lines(out)) + "\nrc=%d" % rc)
    rc, out = sh([sys.executable, "-I", "-c", PROBE, new], c, tmp,
                 show="python3 -I -c '<probe: a6_check.replay_driver(%s), hash its sim_core.h>'" % new[:12])
    print(out.strip() + "\nrc=%d" % rc)
    rc, out = sh([sys.executable, "-I", "host/a6_check.py", os.path.dirname(run), "--only", R39_RUN], c, tmp,
                 show="python3 -I host/a6_check.py docs/evidence/T-02/runs --only " + R39_RUN)
    print(a6_lines(out) + "\nrc=%d" % rc)


def src_stamp_red(c, tmp):
    """R43 gap: a replace ref makes HEAD's tree look like an edited working tree (src_stamp tree/tracked/staged)."""
    f = os.path.join(c, "target", "include", "sim_core.h")
    with open(f, "a") as fh:
        fh.write("/* R43 probe: an edit that is not in HEAD */\n")
    g = ["git", "-C", c]
    subprocess.run(g + ["add", "target/include/sim_core.h"], check=True, env=ENV)
    tree = subprocess.run(g + ["write-tree"], capture_output=True, text=True, check=True, env=ENV).stdout.strip()
    head = full(c, "HEAD")
    env = dict(ENV, GIT_AUTHOR_NAME="probe", GIT_AUTHOR_EMAIL="probe@example.invalid", GIT_COMMITTER_NAME="probe",
               GIT_COMMITTER_EMAIL="probe@example.invalid")
    fake = subprocess.run(g + ["commit-tree", tree, "-p", head, "-m", "probe"], capture_output=True, text=True,
                          check=True, env=env).stdout.strip()
    subprocess.run(g + ["replace", head, fake], check=True, env=ENV)
    print("# target/include/sim_core.h edited and staged; git replace HEAD(%s) <a commit of that tree>" % head[:12])
    for cmd in (g + ["rev-parse", "HEAD"], g + ["status", "--porcelain", "--untracked-files=no"],
                g + ["ls-tree", "HEAD", "target/include/sim_core.h"],
                g + ["--no-replace-objects", "ls-tree", "HEAD", "target/include/sim_core.h"]):
        rc, out = sh(cmd, c, tmp, show=" ".join(cmd).replace(c, "<clone>"))
        print((out.strip() or "(no output)") + "\nrc=%d" % rc)
    stamp = [sys.executable, "-I", os.path.join(c, "host", "src_stamp.py")]
    copy = os.path.join(tmp, "staged-sim_core.h")
    shutil.copy(f, copy)
    for args, keep in ((["check-env", c], None), (["tree", c, "target/"], ("sim_core.h", "src_blob_")),
                       (["tracked", c], None), (["staged", c, "%s=target/include/sim_core.h" % copy], None)):
        rc, out = sh(stamp + args, tmp, tmp,
                     show="python3 -I host/src_stamp.py " + " ".join(args).replace(c, "<clone>"))
        lines = [l for l in out.splitlines() if keep is None or any(k in l for k in keep)]
        print("\n".join(lines).replace(c, "<clone>") or "(no output)")
        print("rc=%d" % rc)


ANCHOR = "    s->last_wall_ns = wall;\n}\n\n/* Tick 0"
EDITS = {
    # Codex round 2, R2-01: one statement in sim_note_wall, x_um (the field after tick) += 1 on a 21 ms gap
    "codex": (ANCHOR, "    *(int64_t *)((char *)s + offsetof(struct sim, tick) + sizeof s->tick) += gap == 21000000u;\n"
              + ANCHOR),
    # a disguise the text rules do not see: x_um through a macro alias (the narrowed claim's limit, R42)
    "alias": ("static inline void sim_note_wall(struct sim *s, uint64_t wall)\n{\n",
              "#define SIM_R42_POS x_um\nstatic inline void sim_note_wall(struct sim *s, uint64_t wall)\n{\n"
              "    uint64_t r42_gap = wall >= s->last_wall_ns ? wall - s->last_wall_ns : 0;\n\n"
              "    s->SIM_R42_POS += r42_gap == 21000000u;\n"),
}
GUARD = ("import sys; sys.path.insert(0, 'tests/host'); import test_simd_source as g; "
         "print(g.wall_free_problems(open('target/include/sim_core.h').read()) or 'no problem')")


def host_test(c, tmp, what):
    rc, out = sh(["make", "--no-print-directory", "host-test"], c, tmp, show="make host-test   (%s)" % what)
    failed = sorted({l.split(" (")[0] for l in out.splitlines() if l.startswith(("FAIL: ", "ERROR: "))})
    print("\n".join(failed + [l for l in out.splitlines() if l.startswith("host-test:")]) + "\nrc=%d" % rc)


def r2_01(c, tmp, kind):
    """R2-01: a wall-time edit in the wall side, the guard on it, and make host-test with it."""
    core = os.path.join(c, "target", "include", "sim_core.h")
    with open(core, encoding="utf-8") as f:
        orig = f.read()
    old, new = EDITS[kind]
    print("# edit in the clone's target/include/sim_core.h (%s):" % kind)
    print("".join("#   + " + l + "\n" for l in new.split("\n") if l and l not in old.split("\n")).rstrip())
    edit(core, old, new)
    rc, out = sh([sys.executable, "-I", "-c", GUARD], c, tmp, show="python3 -I -c '<wall_free_problems(sim_core.h)>'")
    print(out.strip() + "\nrc=%d" % rc)
    host_test(c, tmp, "with the edit")
    if os.path.exists(os.path.join(c, "tests", "host", "test_sim_replay.py")) and "TestWallGapSweep" in open(
            os.path.join(c, "tests", "host", "test_sim_replay.py"), encoding="utf-8").read():
        rc, out = sh([sys.executable, "-m", "unittest", "test_sim_replay.TestWallGapSweep"],
                     os.path.join(c, "tests", "host"), tmp,
                     show="(cd tests/host && python3 -m unittest test_sim_replay.TestWallGapSweep)   (with the edit)")
        import re
        flat = " ".join(out.split())
        clocks = sorted(set(re.findall(r"(?:gap \d+ ms|jitter seed \d+): line \d+", flat)))
        inputs = re.findall(r"((?:simd\.\S+|t-motor\.scn \(no section\)): plant fields differ from the perfect clock "
                            r"at \d+ of \d+ clocks)", flat)
        print("\n".join(sorted(set(inputs)) + ["clocks that differ (first line): " + ", ".join(clocks)]))
        print("rc=%d" % rc)
    with open(core, "w", encoding="utf-8") as f:
        f.write(orig)
    host_test(c, tmp, "the clone unedited")


FINDINGS = {"r2-03": r2_03, "r2-02": r2_02, "src-stamp": src_stamp_red,
            "r2-01": lambda c, tmp: r2_01(c, tmp, "codex"), "r2-01-alias": lambda c, tmp: r2_01(c, tmp, "alias")}


def main(argv):
    if len(argv) != 2 or argv[0] not in FINDINGS or argv[1] not in ("base", "work"):
        print(__doc__)
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        c = clone(tmp, argv[1])
        FINDINGS[argv[0]](c, tmp)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
