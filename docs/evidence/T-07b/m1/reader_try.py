"""reader_try.py (T-07b M1, NEXT 79 step 2: "every reader is tried on its committed inputs"). M1 changes two readers
in the core headers: the scenario parser (target/include/sim_scenario.h) and the accept-log reader
(target/include/sim_core.h). This builds tests/host/sim_host.c twice, against the base commit's headers and sim_host.c
(git show) and against the working tree's, and runs both on every committed input of the two readers:
- every tracked .scn file, by `sim_host scenario <file>`;
- every tracked .accept file with the .scn of the same name in its folder, by `sim_host replay` and by
  `sim_host replay-new` (mode T);
- every distinct FAULT F2/F3 line of a tracked serial.log (the accept log's fault input), each as a one-line accept log
  against a carrier scenario (the base keys, ticks_total one past the line's tick; the carrier is this script's, not a
  committed input).
Each pair of outputs (exit code, stdout, stderr) must be byte for byte the same: none of these inputs declares or
holds F8. A seed (a version-5 file with f8_at_tick, and a FAULT F8 line) must differ, so the comparison sees a change.
Every input is checked to exist and be non-empty before it is used. Writes only under build/t07b/m1/reader-try (a fixed
path; its two programs and the seed files are replaced each run); prints the record on stdout.
Usage (repository root): python3 -I docs/evidence/T-07b/m1/reader_try.py BASE_COMMIT > RECORD
"""

import hashlib
import os
import subprocess
import sys

BASE_KEYS = ("name=r\nrobot_start_mm=0\nperson_x_mm=9000\nperson_appear_tick=0\nlidar_latency_ticks=2\n"
             "accel_mm_s2=1000\nbrake_mm_s2=2000\n")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def env():
    e = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}
    if os.environ.get("TMPDIR"):
        e["TMPDIR"] = os.environ["TMPDIR"]
    return e


def run(argv, timeout=120):
    r = subprocess.run(argv, capture_output=True, timeout=timeout, env=env(), stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout, r.stderr


def git(*args):
    return subprocess.run(["git"] + list(args), check=True, capture_output=True, env=env(),
                          stdin=subprocess.DEVNULL).stdout


def build(out, base):
    """sim_host from base's tree (base given) or the working tree's (base None), into out/sim_host."""
    inc = os.path.join(out, "include")
    os.makedirs(inc, exist_ok=True)
    for name in os.listdir(inc):
        os.remove(os.path.join(inc, name))
    if base:
        for name in git("ls-tree", "--name-only", base, "target/include/").decode().split():
            with open(os.path.join(inc, os.path.basename(name)), "wb") as f:
                f.write(git("show", "%s:%s" % (base, name)))
        src = os.path.join(out, "sim_host.c")
        with open(src, "wb") as f:
            f.write(git("show", "%s:tests/host/sim_host.c" % base))
    else:
        inc, src = "target/include", "tests/host/sim_host.c"
    exe = os.path.join(out, "sim_host")
    if os.path.exists(exe):
        os.remove(exe)
    rc, so, se = run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", inc, "-o", exe, src])
    if rc != 0:
        sys.exit("reader-try: build failed (%s): %s" % (base or "working tree", (so + se).decode(errors="replace")))
    return exe


def tracked(suffix):
    return sorted(p for p in git("ls-files").decode().split("\n") if p.endswith(suffix))


def nonempty(path):
    if not (os.path.isfile(path) and os.path.getsize(path) > 0):
        sys.exit("reader-try: input %s is missing or empty" % path)


def main():
    if len(sys.argv) != 2 or not os.path.isfile("docs/tasks/T-07b.md"):
        sys.exit("reader-try: usage (repository root): reader_try.py BASE_COMMIT")
    base = git("rev-parse", "--verify", sys.argv[1] + "^{commit}").decode().strip()
    top = "build/t07b/m1/reader-try"
    old = build(os.path.join(top, "old"), base)
    new = build(os.path.join(top, "new"), None)
    print("# reader-try: base %s (old: its target/include and tests/host/sim_host.c) against the working tree (new)"
          % base)
    print("# gcc: %s" % run(["gcc", "--version"])[1].decode().splitlines()[0])
    print("# old sim_host sha256=%s; new sim_host sha256=%s" % (sha(old), sha(new)))
    counts, differ = {}, []

    def compare(kind, label, args):
        a, b = run([old] + args), run([new] + args)
        same = a == b
        counts.setdefault(kind, [0, 0])
        counts[kind][0] += 1
        counts[kind][1] += same
        print("%s %s %s exit=%d/%d" % ("SAME" if same else "DIFFERS", kind, label, a[0], b[0]))
        if not same:
            differ.append(label)

    for p in tracked(".scn"):
        nonempty(p)
        compare("scenario", "%s sha256=%s" % (p, sha(p)), ["scenario", p])
    for p in tracked(".accept"):
        scn = p[:-len(".accept")] + ".scn"
        nonempty(p)
        nonempty(scn)
        for mode in ("replay", "replay-new"):
            compare(mode, "%s sha256=%s with %s" % (p, sha(p), os.path.basename(scn)), [mode, scn, p, "T"])
    lines = set()
    for p in tracked("serial.log"):
        nonempty(p)
        with open(p, "rb") as f:
            for raw in f.read().split(b"\n"):
                t = raw.rstrip(b"\r").decode("ascii", errors="replace")
                w = t.split()
                if len(w) >= 3 and w[0] == "FAULT" and w[2] in ("F2", "F3") and w[1].isdigit():
                    lines.add(t)
    os.makedirs(os.path.join(top, "lines"), exist_ok=True)
    for i, t in enumerate(sorted(lines)):
        scn = os.path.join(top, "lines", "c%d.scn" % i)
        acc = os.path.join(top, "lines", "c%d.accept" % i)
        with open(scn, "w", encoding="ascii") as f:
            f.write(BASE_KEYS + "ticks_total=%d\n" % (int(t.split()[1]) + 1))
        with open(acc, "w", encoding="ascii") as f:
            f.write(t + "\n")
        compare("fault-line", repr(t), ["replay-new", scn, acc, "T"])
    seed_scn = os.path.join(top, "seed.scn")
    seed_acc = os.path.join(top, "seed.accept")
    with open(seed_scn, "w", encoding="ascii") as f:
        f.write(BASE_KEYS + "ticks_total=20\ncontract_version=5\nf8_at_tick=7\n")
    with open(seed_acc, "w", encoding="ascii") as f:
        f.write("FAULT 7 F8 signal=SIGKILL pgid=4321 sent=1\n")
    differ_before = len(differ)
    compare("seed", "seed.scn (f8_at_tick=7)", ["scenario", seed_scn])
    compare("seed", "seed.accept (FAULT 7 F8) with seed.scn", ["replay-new", seed_scn, seed_acc, "T"])
    seeds_seen = len(differ) - differ_before == 2
    real = {k: v for k, v in counts.items() if k != "seed"}
    all_same = all(n == s for n, s in real.values())
    print("reader-try: %s; seeds differ %d of 2; overall=%s" % (
        "; ".join("%s %d of %d same" % (k, s, n) for k, (n, s) in sorted(real.items())),
        len(differ) - differ_before, "all-same-and-seeds-seen" if all_same and seeds_seen else "NOT-as-expected"))
    return 0 if all_same and seeds_seen else 1


if __name__ == "__main__":
    sys.exit(main())
