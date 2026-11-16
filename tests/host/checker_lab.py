"""Made-up lab runs for the checker's tests (T-04a). Not a test module.

Every simd section here is printed by the real core on the host (tests/host/sim_host.c, script mode), through the
builders of tests/host/test_a6_lab.py. The tests may use the simulator to make inputs; the checker may not (ruling
R53). No recorded lab run is read here.

test_a6_lab.py is loaded as a private copy (its own globals), so its temporary folder and sim_host binary are ours
and unittest's own run of that module cannot remove them."""

import atexit
import hashlib
import importlib.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FIX = os.path.join(REPO, "target", "tests", "fixtures")
for _p in (HERE, os.path.join(REPO, "host"), os.path.join(REPO, "checker")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import evidence  # noqa: E402

RUN = "lab-20261114T000000Z"
RAW = "4" * 64
IMAGES = {"output/ifs.bin": "5" * 64, "output/disk-qemu.vmdk": "a" * 64, "output/disk-qemu": "b" * 64}
_STATE = {}


def lab():
    """The private copy of test_a6_lab, set up once per process."""
    if "lab" not in _STATE:
        spec = importlib.util.spec_from_file_location("checker_lab_private_a6lab", os.path.join(HERE, "test_a6_lab.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.setUpModule()
        atexit.register(mod.tearDownModule)
        _STATE["lab"] = mod
        _STATE["tmp"] = tempfile.TemporaryDirectory()
        atexit.register(_STATE["tmp"].cleanup)
    return _STATE["lab"]


def tmp():
    lab()
    return _STATE["tmp"].name


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def fixture_text(name):
    with open(os.path.join(FIX, name), encoding="ascii") as f:
        return f.read()


def write_fixture(folder, name, text):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    with open(path, "w", encoding="ascii", newline="") as f:
        f.write(text)
    return path


def section(label, fixture_path, cmd_at, extra=None):
    """A live simd.<label> section of the fixture at fixture_path (absolute), as the core prints it. cmd_at(k) is the
    velocity commanded during tick k (None: no command); extra maps a tick to sim_host script operations."""
    text = lab().section(label, fixture_path, cmd_at, extra)
    return text.replace(" file=%s " % fixture_path, " file=%s " % os.path.basename(fixture_path), 1)


def brake_at(t, speed=2000):
    """Command `speed` every tick, then 0 from tick t on: the plant first slows at tick t + 1."""
    return lambda k: speed if k < t else 0


def bin_sha(name):
    return hashlib.sha256(name.encode()).hexdigest()


def runner(label, fixture_path, controller, fault=None, at=None, pgid=1234, pid=None, args=0):
    with open(fixture_path, "rb") as f:
        scenario_sha = sha_bytes(f.read())
    lines = ["RUN scenario=%s scenario_sha256=%s controller=%s controller_sha256=%s simd_sha256=%s fault=%s at_tick=%s "
             "args=%d" % (os.path.basename(fixture_path), scenario_sha, controller, bin_sha(controller),
                          bin_sha("simd"), fault or "none", at if at is not None else "none", args),
             "SPAWN simd_pid=9 controller_pid=%d controller_pgid=%d controller_tick=3 cred_uid=1000 cred_gid=1000 "
             "settypeid=ctl euid=1000" % (pgid if pid is None else pid, pgid)]   # R94 #2
    if fault in ("F2", "F3"):   # F4 is not armed through /dev/sim/ctl, so its row has no ARM line (as the runner)
        lines.append("ARM fault=%s at_tick=%d pgid=%d result=OK" % (fault, at, pgid))
    lines.append("EXIT simd_rc=0 controller=signaled:9 stopped_tick=none exit_tick=none killed_by_runner=1 "
                 "group_gone=1 timeout=0")
    return "=== CRASHLAB BEGIN runner.%s\n%s\n=== CRASHLAB END runner.%s rc=0\n" % (label, "\n".join(lines), label)


def manifest(fixture_paths, controllers=("reference", "buggy-fast", "logblock")):
    lines = ["%s  stage/bin/%s" % (bin_sha(n), n) for n in ("simd",) + tuple(controllers)]
    for path in fixture_paths:
        with open(path, "rb") as f:
            lines.append("%s  stage/fixtures/%s" % (sha_bytes(f.read()), os.path.basename(path)))
    return "\n".join(lines) + "\n"


def one_row(label, fixture_path, cmd_at, extra=None, controller="reference", fault=None, at=None, pgid=1234):
    """(serial log text, manifest text) of a log with one row: its runner section, its simd section and DONE."""
    text = runner(label, fixture_path, controller, fault, at, pgid) + section(label, fixture_path, cmd_at, extra) + \
        "=== CRASHLAB DONE rc=0\n"
    return text, manifest([fixture_path])


def parse(text):
    return evidence.parse(text, test_owner=evidence.LAB_TEST)


# --- F4 rows (T-03b, checker-v2's K5): the motor opened at a chosen tick, as simd records it ------------------------

CTL = "1000 1000 default__ctl"          # simd's witness of the controller (R96 #1): uid, gid, type
SECOND = "default__unapproved"         # the second process's type (R85)
EPERM = 1                              # the errno sim_rule_denied records for a policy refusal (Linux and QNX: 1)


def script_section(label, fixture_path, ops, cmd_at):
    """A live simd.<label> section printed by the real core in script mode, with no motor open before tick 0 (unlike
    test_a6_lab.section): ops maps a tick to sim_host operations ("open_as <uid> <gid> <type>", "close",
    "denied <pid> <type> <errno> <writer_held>"), run at the start of that tick; cmd_at(k) is the velocity commanded
    during tick k (None: no command)."""
    mod = lab()
    with open(fixture_path, encoding="ascii") as f:
        sc = mod.sim_model.parse_scenario(f.read())
    script, seq = [], 0
    for k in range(sc["ticks_total"]):
        script += ops.get(k, [])
        v = cmd_at(k)
        if v is not None:
            seq += 1
            script.append("cmd %d %d" % (seq, v))
        script.append("tick")
    script.append("trace")
    out = mod.subprocess.run([mod.SIM_HOST, "script", fixture_path, mod.write("".join(o + "\n" for o in script))],
                             capture_output=True, text=True, timeout=120).stdout.splitlines()
    keys = mod.subprocess.run([mod.SIM_HOST, "scenario", fixture_path], capture_output=True,
                              text=True).stdout[3:].strip()
    first = next(i for i, l in enumerate(out) if l.startswith(("TRACE ", "STALL ")))
    body = "\n".join(out[first:]).replace("simd.script", "simd." + label)
    with open(fixture_path, "rb") as f:
        sha = sha_bytes(f.read())
    return "=== CRASHLAB BEGIN simd.%s\nSCENARIO sha256=%s file=%s %s mode=live\n%s\n" % (
        label, sha, os.path.basename(fixture_path), keys, body)


def f4_ops(free=range(3, 13), held=range(41, 52), opened=14, second_opens=(), opener=CTL, pid_free=1777,
           pid_held=1778, free_says=0, held_says=1, result=EPERM):
    """The F4 row of the enforcing run (lab-20261115T211523Z, C9) by default: one refused open of the second process at
    each tick of `free` (no writer held) and of `held` (the controller holding the motor from tick `opened`);
    `second_opens` are ticks at which the second process is given the motor and closes it again (mutant m22's shape).
    free_says / held_says are the writer_held values the DENIED lines print (the core prints what it is given)."""
    ops = {}
    for k in free:
        ops.setdefault(k, []).append("denied %d %s %d %d" % (pid_free, SECOND, result, free_says))
    for k in second_opens:
        ops.setdefault(k, []).extend(["open_as 1000 1000 %s" % SECOND, "close"])
    if opened is not None:
        ops.setdefault(opened, []).append("open_as " + opener)
    for k in held:
        ops.setdefault(k, []).append("denied %d %s %d %d" % (pid_held, SECOND, result, held_says))
    return ops


def lab_counts(section_text):
    """lab_test's denied/held0/held1 facts for a section, as lj_judge_c9 counts them (T-03c, R117): the motor refusal
    lines (device=motor, or every line in the T-03b form), and of them the EPERM ones with writer_held 0 and 1."""
    motor = [l for l in section_text.split("\n") if l.startswith("DENIED ") and " device=ctl " not in l]
    return {"denied": len(motor), "held0": len([l for l in motor if " result=EPERM " in l and l.endswith("=0")]),
            "held1": len([l for l in motor if " result=EPERM " in l and l.endswith("=1")])}


def f4_row(label, fixture_path, ops, cmd_at, fault="F4", at=40, pgid=1234, runner_edits=(), counts="lab_test"):
    """(serial log text, manifest text) of one F4 row: lab_test's TEST line of the row, its runner section (RUN
    fault=F4, no ARM) and its section. T-03c (R118; stated reason: checker-v3's K5 cross-checks lab_test's counts):
    `counts` "lab_test" gives the TEST line the counts lab_test makes from the section, a dict gives those, None no
    TEST line at all."""
    head = runner(label, fixture_path, "reference", fault, at, pgid)
    for old, new in runner_edits:
        assert head.count(old) == 1, old
        head = head.replace(old, new)
    sec = script_section(label, fixture_path, ops, cmd_at)
    test = ""
    if counts is not None:
        c = lab_counts(sec) if counts == "lab_test" else counts
        test = "=== CRASHLAB BEGIN lab_test\nTEST %s PASS row denied=%d held0=%d held1=%d\n=== CRASHLAB END lab_test " \
               "rc=0\n" % (label, c["denied"], c["held0"], c["held1"])
    text = test + head + sec + "=== CRASHLAB DONE rc=0\n"
    return text, manifest([fixture_path])


# --- a whole run folder that the lab's own evidence check accepts (for the run gate) ---------------------------------

def lab_run_files(run=RUN, sections=None):
    """The files of a made-up lab acceptance run: test_a6_lab's twelve sections (C1-C8, L1-L3, C7-replay), which a6
    accepts with rules 1-11, in a folder whose records agree with the repository's own locks."""
    mod = lab()
    sections = sections or mod.made_up_sections()
    locks = evidence.read_locks(evidence.DEFAULT_LOCKS)
    man = "profile=lab\nmutant=none\n" + mod.manifest() + "git_modified_tracked_files=0\n" \
          "git_untracked_target_files=0\nsrc_blob_files=1\nsrc_blob_mismatches=0\nstage_blob_mismatches=0\n" + \
          "".join("%s  %s\n" % (h, f) for f, h in sorted(IMAGES.items()))
    man_sha = hashlib.sha256(man.encode("latin-1")).hexdigest()
    images = "".join("%s  %s\n" % (h, f) for f, h in sorted(IMAGES.items()))
    dumps = "".join("dump /data/crashlab/bin/%s: 100 B, sha256 %s, matches manifest: yes\n" % (b, h)
                    for b, h in sorted(mod.BIN.items()))
    return {
        "deploy-manifest.txt": man,
        "deploy-manifest.sha256": man_sha + "\n",
        "dumps.txt": "raw_serial_log_sha256=%s\nmanifest_binaries=%d\n%soverall=OK\n" % (
            RAW, len(mod.BIN), "".join("dump %s: yes\n" % b for b in sorted(mod.BIN))),
        "serial-raw.sha256": "%s  raw serial log\n" % RAW,
        "env.txt": "run_id=%s\nsuite=lab\nmode=headless\nprofile=lab\nmutant=none\naccelerator=%s\nhost_os=Test OS\n"
                   "qemu_version=%s\nqemu_identity=PINNED sha256=%s version=%s\nsdp_version_owner=8.0 (test)\n"
                   "sdp_version_packages=test\nsdp_version_tree=test\nmanifest_sha256=%s\nqcc_V:\n  cc: test\n"
                   % (run, locks["accel"], locks["qemu"][1], locks["qemu"][0], locks["qemu"][1], man_sha),
        "commands.txt": "make: make lab\nqemu-run: host/qemu-run.sh --mode headless --accel tcg --runs-dir runs "
                        "--suite lab --timeout 1200\nqemu: timeout --kill-after=10 1200 qemu-system-x86_64 -smp 2 "
                        "-nic none\n",
        "serial.log": dumps + mod.serial(sections),
        "result.txt": "status=COMPLETE\nreason=x\nstopped_by=guest\nqemu_exit=0\ndump_check_rc=0\n"
                      "qemu_binary_after=OK\nimage_check_before=OK\nimage_check_after=OK\n",
        "image-check.txt": "before launch:\n%safter the run:\n%s" % (images, images),
    }


def write_run(runs_dir, files, run=RUN):
    folder = os.path.join(runs_dir, run)
    os.makedirs(folder)
    for name, text in files.items():
        with open(os.path.join(folder, name), "w", encoding="latin-1", newline="") as f:
            f.write(text)
    return folder


def new_runs_dir():
    return tempfile.mkdtemp(dir=tmp())
