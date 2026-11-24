#!/usr/bin/env python3
"""T-01c R265 (P01c-W1 diagnosis, plan 5): run the one test P01c-W1 failed in, once, keeping its folders.

Usage: python3 -I -B one.py --repo REPO --base DIR

REPO is the checkout whose tests run (loop.sh's clone at the card's commit). DIR must be new; TMPDIR is DIR/tmp for
this process and its children, so the test's scratch tree and the gate's `baseline-gate-*` folders are made under it.
Exit: 0 the test passed (and the gate ran twice through gate_keep.py); 1 it failed or erred (DIR/failure.txt written,
DIR kept); 2 this harness could not run it as it should.

Differences from the suite's run of this test (the loop's limits, plan 5):
- one test alone (`RealTree.test_a_file_in_a_run_subfolder_is_hashed_and_guarded`, with RealTree's setUpClass), in a
  fresh process, not the whole suite;
- the test module's `shutil.rmtree` records the path in DIR/rmtree-record.txt instead of removing it (loop.sh
  removes DIR after a pass);
- the test's two calls of its gate copy run through gate_keep.py, which keeps the gate's own folder the same way and
  then runs the gate's file unchanged;
- T01C_W1_RECORD (the record file) is added to the environment; TMPDIR is DIR/tmp.

failure.txt holds what plan 5 lists: the failure text; git processes; for the scratch tree, `git fsck --full`,
`count-objects -v`, gc.pid and gc.log, the pack listing, each named object's type, size and path; the kept gate
folders; the gate's clone re-run 3 times on the kept tree (exit status and stderr); and the limits at that moment.
Paths are written as <repo>, <dir> and ~.
"""

import argparse
import os
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP = os.path.join(HERE, "gate_keep.py")
MODULE = "test_checker_baseline_gate"
TEST = MODULE + ".RealTree.test_a_file_in_a_run_subfolder_is_hashed_and_guarded"
REAL_RMTREE = shutil.rmtree
REAL_SUBPROCESS = subprocess


class KeepShutil:
    """The test module's shutil: rmtree records the path instead of removing it; everything else is shutil's."""

    def __init__(self, record):
        self.record = record

    def rmtree(self, path, *args, **kwargs):
        with open(self.record, "a", encoding="utf-8") as f:
            f.write("test rmtree %s\n" % path)

    def __getattr__(self, name):
        return getattr(shutil, name)


class GateViaKeep:
    """The test module's subprocess: a call of the gate copy in the test's `outside` folder runs through
    gate_keep.py; every other call (the checker, git) is subprocess's own, unchanged."""

    def __init__(self):
        self.calls = 0

    def run(self, args, *rest, **kwargs):
        if (isinstance(args, list) and len(args) >= 3 and args[1] == "-I"
                and os.path.basename(args[2]) == "baseline_gate.py"
                and os.path.basename(os.path.dirname(args[2])) == "outside"):
            self.calls += 1
            args = [args[0], "-I", KEEP] + list(args[2:])
        return REAL_SUBPROCESS.run(args, *rest, **kwargs)

    def __getattr__(self, name):
        return getattr(REAL_SUBPROCESS, name)


class Paths:
    def __init__(self, repo, base):
        self.pairs = [(base, "<dir>"), (repo, "<repo>")]
        home = os.environ.get("HOME", "")
        if home and home != "/":
            self.pairs.append((home, "~"))

    def __call__(self, text):
        for path, name in self.pairs:
            text = text.replace(path, name)
        return text


def git_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return env


def run(cmd, timeout=600):
    try:
        p = REAL_SUBPROCESS.run(cmd, capture_output=True, text=True, errors="replace", env=git_env(), timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except (OSError, REAL_SUBPROCESS.SubprocessError) as e:
        return None, "", "%s: %s" % (type(e).__name__, e)


def limits(base):
    out = []
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            mem = {l.split(":")[0]: int(l.split()[1]) for l in f if ":" in l}
        out.append("mem_avail_mb=%d swap_free_mb=%d" % (mem.get("MemAvailable", 0) // 1024,
                                                       mem.get("SwapFree", 0) // 1024))
    except (OSError, ValueError, IndexError) as e:
        out.append("meminfo unreadable (%s)" % type(e).__name__)
    out.append("rlimit_nofile=%s rlimit_nproc=%s" % (resource.getrlimit(resource.RLIMIT_NOFILE),
                                                     resource.getrlimit(resource.RLIMIT_NPROC)))
    try:
        with open("/proc/sys/fs/file-nr", encoding="utf-8") as f:
            out.append("file_nr=%s" % " ".join(f.read().split()))
    except OSError:
        out.append("file_nr unreadable")
    out.append("visible_procs=%d" % sum(1 for p in os.listdir("/proc") if p.isdigit()))
    out.append("own_open_fds=%d" % len(os.listdir("/proc/self/fd")))
    st = os.statvfs(base)
    out.append("disk_avail_mb=%d" % (st.f_bavail * st.f_frsize // (1 << 20)))
    return out


def git_processes():
    lines = []
    for p in sorted((p for p in os.listdir("/proc") if p.isdigit()), key=int):
        try:
            with open("/proc/%s/cmdline" % p, "rb") as f:
                argv = [a.decode("utf-8", "replace") for a in f.read().split(b"\0") if a]
        except OSError:
            continue
        if argv and os.path.basename(argv[0]).startswith("git"):
            lines.append("pid %s: %s" % (p, " ".join(argv)))
    return lines or ["(none)"]


def ls(path):
    try:
        names = sorted(os.listdir(path))
    except OSError as e:
        return ["%s: not listable (%s)" % (path, type(e).__name__)]
    out = []
    for n in names:
        p = os.path.join(path, n)
        try:
            st = os.lstat(p)
            out.append("  %s %s %d" % ("d" if os.path.isdir(p) and not os.path.islink(p) else "f", n, st.st_size))
        except OSError:
            out.append("  ? %s" % n)
    return out


def du_kib(path):
    total = 0
    for d, _, files in os.walk(path):
        for n in files:
            try:
                total += os.lstat(os.path.join(d, n)).st_size
            except OSError:
                pass
    return total // 1024


def failure_record(base, repo, result, secs, via, m, record):
    clean = Paths(repo, base)
    out = ["# T-01c W1 failure record (one.py), %s" % time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "## test %s; seconds %.1f; tests_run %d; failures %d; errors %d; gate calls through gate_keep %d" % (
               TEST, secs, result.testsRun, len(result.failures), len(result.errors), via.calls),
           "## git on PATH: %s" % shutil.which("git")]
    texts = []
    for kind, items in (("FAIL", result.failures), ("ERROR", result.errors)):
        for test, text in items:
            texts.append(text)
            out += ["## %s %s" % (kind, test), text.rstrip()]
    out += ["## git processes now"] + git_processes()
    out += ["## limits now"] + limits(base)
    alltext = "\n".join(texts)
    ids = sorted(set(re.findall(r"\b[0-9a-f]{40}\b", alltext)))
    tree = getattr(m.RealTree, "tree", None)
    out.append("## scratch tree: %s" % (tree and clean(tree)))
    if tree and os.path.isdir(os.path.join(tree, ".git")):
        g = os.path.join(tree, ".git")
        rc, so, se = run(["git", "-C", tree, "fsck", "--full"], timeout=900)
        lines = (so + se).splitlines()
        out += ["## git fsck --full: exit %s, %d lines (first 100)" % (rc, len(lines))] + lines[:100]
        rc, so, se = run(["git", "-C", tree, "count-objects", "-v"])
        out += ["## git count-objects -v: exit %s" % rc] + (so + se).splitlines()
        for name in ("gc.pid", "gc.log"):
            p = os.path.join(g, name)
            if os.path.exists(p):
                with open(p, encoding="utf-8", errors="replace") as f:
                    out += ["## %s present:" % name] + f.read().splitlines()[:50]
            else:
                out.append("## %s absent" % name)
        out += ["## .git/objects/pack:"] + ls(os.path.join(g, "objects", "pack"))
        rc, so, se = run(["git", "-C", tree, "rev-list", "--objects", "--all"], timeout=900)
        paths = {}
        for line in so.splitlines():
            parts = line.split(" ", 1)
            if parts[0] in ids:
                paths[parts[0]] = parts[1] if len(parts) > 1 else ""
        for oid in ids[:10]:
            _, t, _ = run(["git", "-C", tree, "cat-file", "-t", oid])
            _, s, _ = run(["git", "-C", tree, "cat-file", "-s", oid])
            p = paths.get(oid)
            shown = "(not in rev-list --objects --all)" if p is None else (p or "(none: rev-list names no path)")
            out.append("## object %s named in the failure text: type %s, size %s, path %s" % (
                oid, t.strip() or "?", s.strip() or "?", shown))
        for k in (1, 2, 3):
            dest = os.path.join(base, "reclone-%d" % k)
            rc, so, se = run(["git", "--no-replace-objects", "-C", tree, "clone", "-q", "--bare", "--no-local", tree,
                              dest], timeout=900)
            out += ["## the gate's clone re-run %d on the kept tree: git --no-replace-objects -C <tree> clone -q --bare "
                    "--no-local <tree> <dir>/reclone-%d: exit %s" % (k, k, rc), "stderr: " + se.strip()]
            if rc == 0:
                REAL_RMTREE(dest, ignore_errors=True)
                out.append("  (passed; removed)")
            else:
                out.append("  (kept)")
    with open(record, encoding="utf-8") as f:
        kept = f.read().splitlines()
    out += ["## cleanups recorded instead of run (%d)" % len(kept)] + kept
    for line in kept:
        if line.startswith("gate rmtree "):
            p = line[len("gate rmtree "):]
            out += ["## kept gate folder %s: %d KiB" % (p, du_kib(p))] + ls(p)
            out += ["  snapshot/.git:"] + ls(os.path.join(p, "snapshot", ".git"))
            out += ["  snapshot/.git/objects/pack:"] + ls(os.path.join(p, "snapshot", ".git", "objects", "pack"))
    out.append("## limits at the end of this record")
    out += limits(base)
    with open(os.path.join(base, "failure.txt"), "w", encoding="utf-8") as f:
        f.write(clean("\n".join(out)) + "\n")


def main(argv):
    ap = argparse.ArgumentParser(description="T-01c W1: run the P01c-W1 test once, keeping its folders.",
                                 allow_abbrev=False)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--base", required=True)
    a = ap.parse_args(argv)
    repo, base = os.path.realpath(a.repo), os.path.abspath(a.base)
    tests = os.path.join(repo, "tests", "host")
    if not os.path.isfile(os.path.join(tests, MODULE + ".py")) or not os.path.isfile(KEEP):
        print("one: refusing: no tests/host/%s.py in --repo, or no gate_keep.py beside one.py" % MODULE)
        return 2
    if os.path.lexists(base):
        print("one: refusing: --base must be a new folder")
        return 2
    tmp = os.path.join(base, "tmp")
    os.makedirs(tmp)
    os.environ["TMPDIR"] = tmp
    tempfile.tempdir = None
    record = os.path.join(base, "rmtree-record.txt")
    open(record, "w", encoding="utf-8").close()
    os.environ["T01C_W1_RECORD"] = record
    sys.path.insert(0, tests)
    import unittest
    m = __import__(MODULE)
    if os.path.realpath(os.path.dirname(m.__file__)) != tests:
        print("one: refusing: %s was imported from outside --repo" % MODULE)
        return 2
    m.shutil = KeepShutil(record)
    via = GateViaKeep()
    m.subprocess = via
    suite = unittest.defaultTestLoader.loadTestsFromName(TEST)
    t0 = time.time()
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
    secs = time.time() - t0
    print("one: seconds=%.1f tests_run=%d failures=%d errors=%d gate_calls_via_keep=%d" % (
        secs, result.testsRun, len(result.failures), len(result.errors), via.calls))
    if result.wasSuccessful():
        if result.testsRun == 1 and via.calls == 2:
            print("one: PASS")
            return 0
        print("one: refusing: the harness did not run what it should (expected 1 test and 2 gate calls)")
        return 2
    failure_record(base, repo, result, secs, via, m, record)
    print("one: FAIL (failure.txt written; the folder is kept)")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
