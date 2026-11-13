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
             "SPAWN simd_pid=9 controller_pid=%d controller_pgid=%d controller_tick=3" % (pgid if pid is None else pid,
                                                                                         pgid)]
    if fault:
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
