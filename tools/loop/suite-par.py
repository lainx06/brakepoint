#!/usr/bin/env python3
"""tools/loop/suite-par.py (S-03; R405 item 6, R412): the host suite's test modules, each in its own process,
several at a time. Process tooling for the builder's per-commit runs, not lab code and not the gate: a card's close
and the freeze's rehearsal run `make host-test`, serial, as before.

Usage (repository root; the file run must be this tree's tools/loop/suite-par.py):
  python3 -I tools/loop/suite-par.py [--jobs N] [--timeout S] [--failfast] [--only MODULE...]
  python3 -I tools/loop/suite-par.py --show-pins        (prints the two hashes of "What it mirrors"; runs nothing)

What it mirrors (the Makefile's host-test recipe and tests/host/run.py, both read at S-03):
- the recipe's first step: build/host/contract_layout is compiled and run when tests/host/contract_layout.c exists;
- the test folders: tests/host, then each docs/evidence/*/tools folder;
- in each folder, run.py's discovery: `discover(<folder>, pattern="test_*.py", top_level_dir=<folder>)`.
It refuses to start (exit 2) when tests/host/run.py or the recipe's text is not the one it was compared with (PINS):
a new step in the recipe would otherwise be left out without a word. After such a change: compare again (S-03 A1),
then change the pin.

How a module runs: one `python3 -I` process per test module, the caller's environment unchanged, stdin /dev/null. The
process loads the whole folder as run.py does (every test module imported, in the loader's order), then runs only
the tests that module's file gave the loader, in the loader's order, with run.py's runner (verbosity 2). The whole
folder is loaded because a module may need what a sibling's import did (S-03 probe run 1: two modules of
docs/evidence/P-01b/tools import a helper whose folder a sibling puts on the path). No test inside a module is left
out, filtered or re-ordered. What a module's tests did at run time in the serial run (a setUpModule that is never
undone, a changed global) is not there for the next module here: S-03 A1 compares the results, test by test.
Up to --jobs modules run at a time (default: the usable cores less 2, at least 1); then the modules named in
tools/loop/serial-modules.txt run one at a time. Each module has --timeout seconds (default 900); past it the
module's process group is killed and the module FAILs. What a module leaves running in its process group is killed
when the module ends.

Result (fail closed): a module passes only if its process ends with exit 0, left its result record, ran at least
one test and every test it was given, and unittest calls the run successful. A folder passes only if all its modules
pass and its processes agree on the folder's number of tests and together ran each of them.
Stricter than run.py, each case planted in docs/evidence/S-03/tools/test_s03_suite_par.py with run.py's own answer:
a module file that gives no tests (run.py refuses only a whole folder without tests); a module none of whose tests
ran (a module or class set-up that skips them all); a run stopped before its last test; a process that ends with
exit 0 without a result, or with exit 0 after a failed test (run.py's process then ends with 0 too); tests in a
package below the folder (run.py runs them; here they belong to no module file and the folder FAILs).
With --only the given modules run (R405 item 4's fast set) and no line of the output starts with `host-test`; with
--failfast nothing new starts after the first module that fails, and the modules still running are killed.

It refuses to start (exit 2) while a QEMU runs (S-03 Don't; R318), found in three ways, any one refuses:
- `pgrep -x qemu-system-x86` finds a process (pgrep's exit 0; any exit but 0 and 1, or no pgrep, refuses too);
- build/run/active.pid is there and not empty (host/qemu-run.sh's mark of a run in progress);
- a build/run-block/<sha256>-<UTC>.log has no `run-block: block exit=` line and its block's time limit (the
  `# timeout:` line of build/run-block/<sha256>.sh, plus 180 s; 86400 s when that line cannot be read) has not
  passed since <UTC> (tools/loop/run-block.sh's log of a block in progress).
Limit, measured 2026-12-12: inside the builder's sandbox a command sees only its own processes, so pgrep cannot see
the owner's QEMU from there; the two files are what the sandbox can see. A QEMU started another way than by those
two scripts is not seen from the sandbox. A mark left by a killed run refuses until its file is removed or its
time has passed.

Output: one `suite-par: done` line as each module ends; then, per folder, each module's line (exit, counts, seconds,
phase) and its output as it was written; one `host-test (<folder>): PASS (<n> tests, <s> skipped)` or `... FAIL
(...)` line per folder; the times; last, as run.py prints it but with <n> the total of all folders,
`host-test: PASS (<n> tests, <s> skipped)` or `host-test: FAIL (<f> failures, <e> errors; <reasons>)`.
Exit: 0 = PASS; 1 = FAIL; 2 = refused to start or usage. On SIGTERM, SIGINT or SIGHUP it kills its modules and FAILs;
a SIGKILL leaves them running, so give `timeout` a --kill-after.
stdlib only; no network; writes build/host/contract_layout and its own records in a temporary folder it removes.
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

ME = "tools/loop/suite-par.py"
SERIAL_LIST = "tools/loop/serial-modules.txt"
RUN_PY = "tests/host/run.py"
PINS = {
    "run.py": "3dbe54fef4ea492c4957e21db605995d8d09648388d8313f1b209757609a9732",
    "recipe": "11d0dbd87babec34d0d77a39c0e3743a05365ef449aeb96cafbc027adc71c7fe",
}
QEMU_NAME = "qemu-system-x86"      # the kernel's 15-character name of qemu-system-x86_64
ACTIVE_PID = "build/run/active.pid"
BLOCK_DIR = "build/run-block"
BLOCK_LOG = re.compile(r"^([0-9a-f]{64})-([0-9]{8}T[0-9]{6}Z)\.log$")
BLOCK_END = b"run-block: block exit="
BLOCK_TIMEOUT = re.compile(r"^#[ \t]*timeout:[ \t]*([0-9]+)[ \t]*$", re.M)
BLOCK_GRACE = 180
DEFAULT_TIMEOUT = 900
LAYOUT_C = "tests/host/contract_layout.c"
LAYOUT_CMD = ["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-Itarget/include", "-o", "build/host/contract_layout",
              LAYOUT_C]


def say(text):
    sys.stdout.write(text + "\n")
    sys.stdout.flush()


def flat(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from flat(t)
        else:
            yield t


class TagLoader(unittest.TestLoader):
    """run.py's loader, which also remembers the module each test was loaded for (a class imported into a test
    module belongs to that module's tests, as in the serial run, whatever module defines it)."""

    def __init__(self):
        super().__init__()
        self.owner = {}

    def loadTestsFromModule(self, module, *args, **kws):
        tests = super().loadTestsFromModule(module, *args, **kws)
        for t in flat(tests):
            self.owner[id(t)] = module.__name__
        return tests

    def owner_of(self, t):
        if id(t) in self.owner:
            return self.owner[id(t)]
        if type(t).__module__ == "unittest.loader":     # a module that failed to load, or skipped itself
            parts = t.id().split(".", 3)                # unittest.loader.<class>.<module name>
            return parts[3] if len(parts) == 4 else None
        return None


def one_module(start, name, result_path):
    """The child: load the whole folder as run.py does, run the tests of the module file `name`."""
    mod = name[:-3]
    rec = {"start": start, "module": name, "ok": False}

    def leave(code):
        tmp = result_path + ".part"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(rec, f, sort_keys=True)
        os.replace(tmp, result_path)
        return code

    loader = TagLoader()
    try:
        whole = loader.discover(start, pattern="test_*.py", top_level_dir=start)
    except ImportError as e:
        print("suite-par: FAIL, cannot load tests from %s: %s" % (start, e))
        rec["why"] = "cannot load the folder"
        return leave(1)
    tests = list(flat(whole))
    names = set(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(start, "test_*.py")))
    owners = [loader.owner_of(t) for t in tests]
    own = [t for t, o in zip(tests, owners) if o == mod]
    rec.update(folder_total=len(tests), own=len(own), orphans=sum(1 for o in owners if o not in names))
    if not own:
        print("suite-par: FAIL, no tests found in %s/%s (an empty test set never passes)" % (start, name))
        rec["why"] = "no tests"
        return leave(1)
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(own))
    ok = result.testsRun > 0 and result.wasSuccessful()
    rec.update(ran=result.testsRun, failures=len(result.failures), errors=len(result.errors),
               skipped=len(result.skipped), unexpected=len(result.unexpectedSuccesses), ok=ok)
    return leave(0 if ok else 1)


def recipe_text(makefile):
    lines = makefile.split("\n")
    at = [i for i, line in enumerate(lines) if line.startswith("host-test:")]
    if len(at) != 1:
        return None
    out = [lines[at[0]]]
    for line in lines[at[0] + 1:]:
        if not line.startswith("\t"):
            break
        out.append(line)
    return "\n".join(out) + "\n"


def current_pins():
    pins = {}
    try:
        with open(RUN_PY, "rb") as f:
            pins["run.py"] = hashlib.sha256(f.read()).hexdigest()
    except OSError:
        pins["run.py"] = "unreadable"
    try:
        with open("Makefile", encoding="utf-8") as f:
            text = recipe_text(f.read())
        pins["recipe"] = hashlib.sha256(text.encode("utf-8")).hexdigest() if text else "not found"
    except (OSError, UnicodeDecodeError):
        pins["recipe"] = "unreadable"
    return pins


def qemu_reasons(now):
    """Why a QEMU counts as running; an empty list when none is seen."""
    why = []
    try:
        p = subprocess.run(["pgrep", "-x", QEMU_NAME], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=30)
        if p.returncode == 0:
            why.append("pgrep -x %s finds %d process(es)" % (QEMU_NAME, len(p.stdout.split())))
        elif p.returncode != 1:
            why.append("pgrep -x %s ended with exit %d: whether a QEMU runs is not known" % (QEMU_NAME, p.returncode))
    except (OSError, subprocess.TimeoutExpired) as e:
        why.append("pgrep could not be run (%s): whether a QEMU runs is not known" % type(e).__name__)
    try:
        if os.path.getsize(ACTIVE_PID) > 0:
            why.append("%s is there and not empty (host/qemu-run.sh's mark of a run in progress)" % ACTIVE_PID)
    except OSError:
        pass
    try:
        logs = sorted(os.listdir(BLOCK_DIR))
    except OSError:
        logs = []
    for name in logs:
        m = BLOCK_LOG.match(name)
        if not m:
            continue
        path = os.path.join(BLOCK_DIR, name)
        try:
            with open(path, "rb") as f:
                ended = any(line.startswith(BLOCK_END) for line in f)
        except OSError:
            ended = False
        if ended:
            continue
        limit = 86400
        try:
            with open(os.path.join(BLOCK_DIR, m.group(1) + ".sh"), encoding="utf-8", errors="replace") as f:
                found = BLOCK_TIMEOUT.findall(f.read())
            if len(found) == 1 and 1 <= int(found[0]) <= 86400:
                limit = int(found[0])
        except OSError:
            pass
        began = datetime.datetime.strptime(m.group(2), "%Y%m%dT%H%M%SZ").replace(tzinfo=datetime.timezone.utc)
        if now < began.timestamp() + limit + BLOCK_GRACE:
            why.append("%s has no `run-block: block exit=` line and its block's %d s (+%d s) have not passed"
                       % (path, limit, BLOCK_GRACE))
    return why


def find_modules():
    """[(folder, [module file names])], in the recipe's order of folders."""
    starts = ["tests/host"] + sorted(d for d in glob.glob("docs/evidence/*/tools") if os.path.isdir(d))
    return [(s, sorted(os.path.basename(p) for p in glob.glob(os.path.join(s, "test_*.py")) if os.path.isfile(p)))
            for s in starts]


def read_serial_list(known):
    """{module path: reason}; SystemExit(2) on a line that names no module of the tree or gives no reason."""
    try:
        with open(SERIAL_LIST, encoding="utf-8") as f:
            lines = f.read().split("\n")
    except (OSError, UnicodeDecodeError) as e:
        refuse("%s cannot be read (%s)" % (SERIAL_LIST, type(e).__name__))
    serial = {}
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2 or not parts[1].strip():
            refuse("%s line %d: needs `<folder>/<module file> <reason>`" % (SERIAL_LIST, n))
        if parts[0] not in known:
            refuse("%s line %d names %s, which is not a test module of this tree" % (SERIAL_LIST, n, parts[0]))
        if parts[0] in serial:
            refuse("%s line %d names %s a second time" % (SERIAL_LIST, n, parts[0]))
        serial[parts[0]] = parts[1].strip()
    return serial


def refuse(text):
    say("suite-par: REFUSED, %s; nothing was run" % text)
    raise SystemExit(2)


class Job:
    def __init__(self, start, name, phase):
        self.start, self.name, self.phase = start, name, phase
        self.path = start + "/" + name
        self.proc = None
        self.t0 = self.secs = 0.0
        self.rc = None
        self.rec = {}
        self.why = "not run"        # "" = passed
        self.out_path = self.res_path = None


def kill_group(job):
    for _ in range(2):
        try:
            os.killpg(job.proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            job.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            pass


def judge(job):
    """Set job.rec and job.why from the ended process: the pass expression of one module."""
    try:
        with open(job.res_path, encoding="utf-8") as f:
            rec = json.load(f)
    except (OSError, ValueError):
        rec = None
    if not isinstance(rec, dict):
        job.why = "its process ended with exit %s and left no result record" % job.rc
        return
    job.rec = rec
    if rec.get("why"):
        job.why = rec["why"]
    elif job.rc != 0:
        job.why = "exit %s (%s failures, %s errors, %s unexpected successes)" % (
            job.rc, rec.get("failures", "?"), rec.get("errors", "?"), rec.get("unexpected", "?"))
    elif rec.get("ok") is not True:
        job.why = "exit 0 but its record does not say ok"
    elif not isinstance(rec.get("ran"), int) or rec["ran"] < 1 or rec["ran"] != rec.get("own"):
        job.why = "it ran %s of its %s tests" % (rec.get("ran"), rec.get("own"))
    elif rec.get("orphans") != 0:
        job.why = "%s tests of its folder belong to no test module file" % rec.get("orphans")
    else:
        job.why = ""


def run_phase(jobs, limit, opts, state, work):
    pending, running = list(jobs), []
    while pending or running:
        if state["stop"]:
            for j in running:
                kill_group(j)
                j.secs = time.monotonic() - j.t0
                j.why = "stopped (%s)" % state["stop"]
            return
        while pending and len(running) < limit:
            j = pending.pop(0)
            n = state["started"] = state["started"] + 1
            j.out_path = os.path.join(work, "%04d.out" % n)
            j.res_path = os.path.join(work, "%04d.json" % n)
            with open(j.out_path, "wb") as out:
                j.proc = subprocess.Popen([sys.executable, "-I", ME, "--one", j.start, j.name, j.res_path],
                                          stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                          start_new_session=True)
            j.t0 = time.monotonic()
            running.append(j)
        time.sleep(0.05)
        for j in running[:]:
            rc = j.proc.poll()
            late = time.monotonic() - j.t0 > opts.timeout
            if rc is None and not late:
                continue
            if rc is None:
                kill_group(j)
                j.rc = j.proc.returncode
                j.why = "TIMEOUT: still running after %d s, killed" % opts.timeout
            else:
                j.rc = rc
                kill_group(j)       # what the module left behind in its process group
                judge(j)
            j.secs = time.monotonic() - j.t0
            running.remove(j)
            state["done"] += 1
            say("suite-par: done %d of %d: %s %s (%.1f s)" % (state["done"], state["total"], "ok  " if not j.why
                                                               else "FAIL", j.path, j.secs))
            if j.why and opts.failfast and not state["stop"]:
                state["stop"] = "--failfast: %s failed" % j.path


def main(argv):
    if len(argv) == 5 and argv[1] == "--one":
        return one_module(argv[2], argv[3], argv[4])
    ap = argparse.ArgumentParser(prog="suite-par.py", allow_abbrev=False, add_help=False)
    ap.add_argument("--jobs", type=int, default=max(1, len(os.sched_getaffinity(0)) - 2))
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    ap.add_argument("--failfast", action="store_true")
    ap.add_argument("--only", nargs="+", default=None)
    ap.add_argument("--show-pins", action="store_true")
    try:
        opts = ap.parse_args(argv[1:])
    except SystemExit:
        say("suite-par: usage: python3 -I %s [--jobs N] [--timeout S] [--failfast] [--only MODULE...]" % ME)
        return 2
    if not (1 <= opts.jobs <= 64) or not (1 <= opts.timeout <= 86400):
        say("suite-par: usage: --jobs is 1 to 64, --timeout 1 to 86400 seconds")
        return 2
    try:
        here = os.path.samefile(os.path.abspath(__file__), ME)
    except OSError:
        here = False
    if not here:
        say("suite-par: usage: run this tree's %s from its repository root" % ME)
        return 2
    now_pins = current_pins()
    if opts.show_pins:
        for k in sorted(now_pins):
            say("%s %s%s" % (k, now_pins[k], "" if now_pins[k] == PINS[k] else "   (the pin: %s)" % PINS[k]))
        return 0
    try:
        for k in sorted(PINS):
            if now_pins[k] != PINS[k]:
                refuse("%s is not the text suite-par.py was compared with (sha256 %s, pin %s): compare again as S-03 "
                       "A1 did, then change the pin" % ("tests/host/run.py" if k == "run.py" else "the Makefile's "
                                                        "host-test recipe", now_pins[k], PINS[k]))
        why = qemu_reasons(time.time())
        if why:
            refuse("a QEMU run is in progress (no suite beside a QNX block; S-03, R318): " + "; ".join(why))
        folders = find_modules()
        every = [s + "/" + n for s, names in folders for n in names]
        serial = read_serial_list(set(every))
        chosen = None
        if opts.only is not None:
            chosen = []
            for want in opts.only:
                base = want if want.endswith(".py") else want + ".py"
                hits = [p for p in every if p == base or ("/" not in base and p.endswith("/" + base))]
                if len(hits) != 1:
                    refuse("--only %s names %d test modules of this tree (give <folder>/<file> when a name is in "
                           "two folders)" % (want, len(hits)))
                if hits[0] not in chosen:
                    chosen.append(hits[0])
    except SystemExit as e:
        return e.code
    full = chosen is None

    state = {"stop": "", "started": 0, "done": 0, "total": 0}

    def on_signal(num, _frame):
        if not state["stop"]:
            state["stop"] = "signal %d" % num

    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(s, on_signal)

    t_all = time.monotonic()
    say("suite-par: jobs=%d timeout=%d s failfast=%s %s" % (opts.jobs, opts.timeout, "yes" if opts.failfast else "no",
                                                           "the full suite" if full else "--only, NOT the full suite"))
    troubles = []
    # the recipe's first step
    os.makedirs("build/host", exist_ok=True)
    if os.path.exists(LAYOUT_C):
        for cmd in (LAYOUT_CMD, ["build/host/contract_layout"]):
            try:
                p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                out, rc = p.stdout, p.returncode
            except OSError as e:
                out, rc = b"", type(e).__name__
            sys.stdout.buffer.write(out)
            sys.stdout.flush()
            if rc != 0:
                troubles.append("contract_layout: `%s` ended with exit %s" % (" ".join(cmd[:1]), rc))
                break

    jobs = []
    for s, names in folders:
        for n in names:
            if full or s + "/" + n in chosen:
                jobs.append(Job(s, n, "serial" if s + "/" + n in serial else "parallel"))
    state["total"] = len(jobs)
    work = tempfile.mkdtemp(prefix="suite-par-")
    try:
        if not troubles:
            run_phase([j for j in jobs if j.phase == "parallel"], opts.jobs, opts, state, work)
            run_phase([j for j in jobs if j.phase == "serial"], 1, opts, state, work)
        wall = time.monotonic() - t_all

        label = "host-test" if full else "only"
        tot = {"ran": 0, "skipped": 0, "failures": 0, "errors": 0}
        failed = []
        for s, names in folders:
            mine = [j for j in jobs if j.start == s]
            if not full and not mine:
                continue
            f_tot = {"ran": 0, "skipped": 0, "failures": 0, "errors": 0}
            f_why = []
            for j in mine:
                say("suite-par: module %s: exit=%s ran=%s failures=%s errors=%s skipped=%s seconds=%.2f phase=%s%s"
                    % (j.path, j.rc, j.rec.get("ran", "-"), j.rec.get("failures", "-"), j.rec.get("errors", "-"),
                       j.rec.get("skipped", "-"), j.secs, j.phase, "" if not j.why else " FAIL: " + j.why))
                if j.out_path and os.path.exists(j.out_path):
                    with open(j.out_path, "rb") as f:
                        data = f.read()
                    sys.stdout.buffer.write(data if data.endswith(b"\n") or not data else data + b"\n")
                    sys.stdout.flush()
                for k in f_tot:
                    if isinstance(j.rec.get(k), int):
                        f_tot[k] += j.rec[k]
                if j.why:
                    f_why.append(j.name)
                    failed.append(j.path)
            totals = set(j.rec.get("folder_total") for j in mine if j.rec)
            if not names:
                f_why.append("no test module in the folder (an empty test set never passes)")
            elif len(totals) > 1:
                f_why.append("its processes do not agree on the folder's number of tests (%s)"
                             % ", ".join(str(t) for t in sorted(totals, key=str)))
            elif full and not f_why and sum(j.rec["own"] for j in mine) != mine[0].rec["folder_total"]:
                f_why.append("the modules' tests are %d of the folder's %d" % (sum(j.rec["own"] for j in mine),
                                                                              mine[0].rec["folder_total"]))
            for k in tot:
                tot[k] += f_tot[k]
            if f_why:
                troubles.append("%s: %s" % (s, ", ".join(f_why)))
                say("%s (%s): FAIL (%d failures, %d errors; %s)" % (label, s, f_tot["failures"], f_tot["errors"],
                                                                    ", ".join(f_why)))
            else:
                say("%s (%s): PASS (%d tests, %d skipped)" % (label, s, f_tot["ran"], f_tot["skipped"]))
        if state["stop"]:
            troubles.append("stopped (%s), %d modules not run or not ended" % (
                state["stop"], sum(1 for j in jobs if j.why.startswith(("not run", "stopped")))))
        if tot["ran"] == 0 and not troubles:
            troubles.append("no tests ran (an empty test set never passes)")
        say("suite-par: wall_seconds=%.2f jobs=%d modules=%d parallel=%d serial=%d sum_module_seconds=%.2f" % (
            wall, opts.jobs, len(jobs), sum(1 for j in jobs if j.phase == "parallel"),
            sum(1 for j in jobs if j.phase == "serial"), sum(j.secs for j in jobs)))
        for j in sorted(jobs, key=lambda j: -j.secs)[:5]:
            say("suite-par: slowest: %8.2f s %s" % (j.secs, j.path))
        for p in failed:
            say("suite-par: FAIL %s" % p)
        note = "" if full else ": %d of %d modules, NOT the full suite" % (len(jobs), len(every))
        if troubles:
            say("%s: FAIL (%d failures, %d errors; %s)%s" % (label, tot["failures"], tot["errors"],
                                                              "; ".join(troubles), note))
            return 1
        say("%s: PASS (%d tests, %d skipped)%s" % (label, tot["ran"], tot["skipped"], note))
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
