"""T-11b step 4's source checks (docs/evidence/T-11b/plan.md sections 4 and 6, "Source"; R374 item 2): simd's REJECT
wrappers and the core's REJECT functions, read as text (target/sim/simd.c cannot be built on the host).
S-tables: every resource-manager table assignment in simd.c equals its text at BEFORE (git show), but the four that now
set the wrappers (the motor's and the log's write, the lidar's and the scan's read). S-wrappers: each wrapper calls its
handler once and then its note (sim_reject_note_motor with the rejected count taken before the call; sim_reject_note_log
and sim_reject_note_read with the handler's status, the read's device SIM_DEV_LIDAR or SIM_DEV_SCAN), and nothing else
but the size macro. S-noio: the wrappers do no I/O (tests/host/test_simd_source.py's IO_CALL, the HANDLERS rule).
S-handlers: every function simd.c had at BEFORE but main has the same text now (stricter than test_simd_source.py), and
main's lines are BEFORE's with the four table lines replaced and lines added only. S-buffer: main allocates
SIM_REJECT_CAP records and hands them in with sim_reject_buffer after sim_new_form. S-wallfree: the core's REJECT
functions have no wall-time token (test_simd_source.py's WALL_TOKEN). Each failure message starts with its tag."""
import difflib
import os
import re
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import test_simd_source as T  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SIMD = os.path.join(REPO, "target", "sim", "simd.c")
CORE = os.path.join(REPO, "target", "include", "sim_core.h")
BEFORE = "481be7ff81b5712f45710280608a606246419a49"   # the commit T-11b's card started from (R375's triage)
WRAPPED = {("motor", "write"): "motor_write_rec", ("lidar", "read"): "lidar_read_rec",
           ("log", "write"): "log_write_rec", ("scan", "read"): "scan_read_rec"}
NOTES = {"motor_write_rec": ("motor_write", "sim_reject_note_motor"),
         "log_write_rec": ("log_write", "sim_reject_note_log"),
         "lidar_read_rec": ("lidar_read", "sim_reject_note_read"),
         "scan_read_rec": ("scan_read", "sim_reject_note_read")}
CORE_FUNCS = ("sim_reject_buffer", "sim_rule_reject_note", "sim_reject_bytes", "sim_reject_note_motor",
              "sim_reject_note_log", "sim_reject_note_read", "sim_reject_device_name", "sim_reject_reason_name",
              "sim_print_rejects")
TABLE = re.compile(r"(?m)^\s*(\w+)_io_funcs\.(\w+) = (\w+);")


def old_simd():
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
    r = subprocess.run(["git", "-C", REPO, "show", BEFORE + ":target/sim/simd.c"], capture_output=True, text=True,
                       env=env, timeout=60, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise AssertionError("S-git: git show %s:target/sim/simd.c exit %d" % (BEFORE[:7], r.returncode))
    return r.stdout


def table_problems(old, new):
    o = {(a, b): c for a, b, c in TABLE.findall(T.strip(old))}
    n = {(a, b): c for a, b, c in TABLE.findall(T.strip(new))}
    want = dict(o)
    want.update(WRAPPED)
    return ["S-tables: %s_io_funcs.%s = %s, expected %s" % (k[0], k[1], n.get(k), want.get(k))
            for k in sorted(set(o) | set(n)) if n.get(k) != want.get(k)]


def wrapper_problems(new):
    fns, p = T.functions(T.strip(new)), []
    for w, (handler, note) in sorted(NOTES.items()):
        body = fns.get(w)
        if body is None:
            p.append("S-wrappers: no %s" % w)
            continue
        calls = [c for c in re.findall(r"\b(\w+)\s*\(", body) if c not in T.C_KEYWORDS]
        size = "_IO_WRITE_GET_NBYTES" if w.endswith("write_rec") else "_IO_READ_GET_NBYTES"
        if sorted(calls) != sorted([size, handler, note]):
            p.append("S-wrappers: %s calls %s, expected %s" % (w, calls, [size, handler, note]))
        h = re.search(r"\b%s\s*\(" % handler, body)
        n = re.search(r"\b%s\s*\(([^;]*)\);" % note, body)
        if h is None or n is None or n.start() < h.start():
            p.append("S-wrappers: %s does not call %s and then %s" % (w, handler, note))
            continue
        args = [a.strip() for a in n.group(1).split(",")]
        if w == "motor_write_rec":
            before = re.search(r"uint64_t (\w+) = S\.st\.rejected;", body)
            ok = before is not None and before.start() < h.start() and args[:2] == ["&S", before.group(1)]
        elif w == "log_write_rec":
            ok = args[:2] == ["&S", "status"]
        else:
            ok = args[:3] == ["&S", "SIM_DEV_LIDAR" if w == "lidar_read_rec" else "SIM_DEV_SCAN", "status"]
        if not ok or "(int32_t)ctp->info.pid" not in args or not re.search(r"\bstatus = %s\(ctp, msg, ocb\);" % handler,
                                                                            body):
            p.append("S-wrappers: %s's note has the arguments %s" % (w, args))
        if T.IO_CALL.search(body):
            p.append("S-noio: I/O in %s" % w)
    return p


def handler_problems(old, new):
    o, n, p = T.functions(old), T.functions(new), []
    for name in sorted(o):
        if name != "main" and n.get(name) != o[name]:
            p.append("S-handlers: %s differs from its text at %s" % (name, BEFORE[:7]))
    old_main = [l for l in o.get("main", "").split("\n") if not TABLE.match(l) or tuple(TABLE.match(l).groups()[:2])
                not in WRAPPED]
    new_main = [l for l in n.get("main", "").split("\n") if not TABLE.match(l) or tuple(TABLE.match(l).groups()[:2])
                not in WRAPPED]
    for op in difflib.SequenceMatcher(None, old_main, new_main, autojunk=False).get_opcodes():
        if op[0] in ("replace", "delete"):
            p.append("S-handlers: main's line %r changed" % old_main[op[1]])
    return p


def buffer_problems(new):
    main = T.functions(T.strip(new)).get("main", "")
    p = []
    a = re.search(r"\b(\w+) = calloc\(SIM_REJECT_CAP, sizeof \*\1\);", main)
    nf = main.find("sim_new_form(&S, cyc);")
    h = re.search(r"sim_reject_buffer\(&S, (\w+), SIM_REJECT_CAP\);", main)
    if a is None or h is None or h.group(1) != a.group(1) or not (a.start() < nf < h.start()):
        p.append("S-buffer: main does not allocate SIM_REJECT_CAP records and hand them in after sim_new_form")
    return p


def wall_problems(core):
    defs, p = T.definitions(T.strip(core)), []
    for name in CORE_FUNCS:
        if name not in defs:
            p.append("S-wallfree: no %s" % name)
            continue
        for where, text in (("parameters", defs[name][0]), ("body", defs[name][1])):
            m = T.WALL_TOKEN.search(text)
            if m:
                p.append("S-wallfree: %s has wall time in its %s: %r" % (name, where, m.group(0)))
    return p


class TestRejectSource(unittest.TestCase):
    longMessage = False

    @classmethod
    def setUpClass(cls):
        with open(SIMD, encoding="utf-8") as f:
            cls.new = f.read()
        with open(CORE, encoding="utf-8") as f:
            cls.core = f.read()

    def test_tables(self):
        p = table_problems(old_simd(), self.new)
        self.assertEqual(p, [], "; ".join(p))

    def test_wrappers(self):
        p = wrapper_problems(self.new)
        self.assertEqual(p, [], "; ".join(p))

    def test_handlers(self):
        p = handler_problems(old_simd(), self.new)
        self.assertEqual(p, [], "; ".join(p))

    def test_buffer(self):
        p = buffer_problems(self.new)
        self.assertEqual(p, [], "; ".join(p))

    def test_wall_free(self):
        p = wall_problems(self.core)
        self.assertEqual(p, [], "; ".join(p))


if __name__ == "__main__":
    unittest.main()
