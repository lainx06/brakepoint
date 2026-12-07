"""T-11b stop 4 (information for the lead): T-17's core_same (docs/evidence/T-17/core_same.py, run unchanged) with its
new include set to a scratch copy of target/include whose sim_core.h is step 4's (wip.patch applied to HEAD by
make_wip.sh, build/t11b/s4/applycheck/), and every pair it compares also compared once more after taking
" reject_total=0" out of each side's SUMMARY lines (the field the new form's SUMMARY carries from step 4, spec D8.6 (a);
taken out only where a SUMMARY line holds " reject_total=0 lost=" once). Prints core_same's own lines, then one line
per differing pair saying whether that removal makes the pair the same, then
REJECT_ONLY=PASS|FAIL differing=<n> same_without_reject_total=<n> other=<n>. PASS: core_same's counts are its
committed ones (sections 1293, t07 33, cases 6000, scenario 7293, replay2d 7293), and every differing pair is the same
without reject_total. Run from the repository root with the tree at HEAD:
  timeout 3700 env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/step4/core_same_reject.py
Writes only build/t11b/s4/wipinc/ (emptied first) and core_same's own build/t17/same/. With --seed, the extra
comparison alone on six made pairs (SEED=PASS|FAIL); nothing built or run."""
import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "docs", "evidence", "T-17"))
import core_same  # noqa: E402

WIP_CORE = os.path.join(REPO, "build", "t11b", "s4", "applycheck", "target", "include", "sim_core.h")
WIP_CORE_SHA = "d8743c350c45cbce0d41588412f72f57b6a541b2bd98006416e61e2eb8ea7932"   # step4/pins-check.txt's
SCRATCH = os.path.join(REPO, "build", "t11b", "s4", "wipinc")
ONLY = []    # (what, same without reject_total)
ORIGINAL = core_same.compare


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def strip(out):
    lines = out.split(b"\n")
    for i, l in enumerate(lines):
        if l.startswith(b"SUMMARY ") and l.count(b" reject_total=0 lost=") == 1:
            lines[i] = l.replace(b" reject_total=0 lost=", b" lost=")
    return b"\n".join(lines)


def compare(a, b, what, names=None):
    n = len(core_same.DIFF)
    ORIGINAL(a, b, what, names)
    if len(core_same.DIFF) > n:
        ea, eb = ((a.stderr, b.stderr) if names is None else
                  (core_same.unnamed(a.stderr, names[0]), core_same.unnamed(b.stderr, names[1])))
        ONLY.append((what, (a.returncode, strip(a.stdout), ea) == (b.returncode, strip(b.stdout), eb)))


def main():
    st = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--", "target/include"], capture_output=True,
                        text=True, timeout=60, env={"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")})
    if st.returncode != 0 or st.stdout:
        print("core_same_reject: refusing: target/include is not HEAD's: %r" % st.stdout)
        return 2
    if not os.path.isfile(WIP_CORE) or sha(WIP_CORE) != WIP_CORE_SHA:
        print("core_same_reject: refusing: run make_wip.sh first (step 4's sim_core.h, sha256 %s)" % WIP_CORE_SHA)
        return 2
    if os.path.lexists(SCRATCH):
        shutil.rmtree(SCRATCH)
    shutil.copytree(os.path.join(REPO, "target", "include"), SCRATCH)
    shutil.copyfile(WIP_CORE, os.path.join(SCRATCH, "sim_core.h"))
    for name in sorted(os.listdir(SCRATCH)):
        print("core_same_reject: new include %s sha256 %s" % (name, sha(os.path.join(SCRATCH, name))))
    print("core_same_reject: core_same's new include is build/t11b/s4/wipinc (target/include at HEAD, sim_core.h "
          "step 4's); its line \"new include: target/include in the working tree\" below is not true of this run")
    core_same.REPO_INC = SCRATCH
    core_same.compare = compare
    rc = core_same.main([])
    for what, same in ONLY:
        print("%s %s" % ("SAME-WITHOUT-REJECT_TOTAL" if same else "OTHER", what[:160]))
    c = core_same.COUNT
    counts = (c["replayed"] + c["noinput"] == 1293 and c["replayed"] == 1293 and c["t07"] == 33 and
              c["cases"] == 6000 and c["scenario"] == 7293 and c["replay2d"] == 7293)
    good = sum(1 for _, s in ONLY if s)
    ok = counts and len(ONLY) == len(core_same.DIFF) and good == len(ONLY)
    print("REJECT_ONLY=%s differing=%d same_without_reject_total=%d other=%d (core_same exit %d)" % (
        "PASS" if ok else "FAIL", len(ONLY), good, len(ONLY) - good, rc))
    return 0 if ok else 1


def seed():
    """--seed: compare() on made pairs, against core_same's own DIFF; no build, no run."""
    def cp(out):
        return subprocess.CompletedProcess([], 0, out, b"")
    old = cp(b"X\nSUMMARY a=1 max_lateness_ns=0 lost=0 complete=1\n")
    cases = (
        ("equal", old, None),
        ("reject_total=0 only", cp(b"X\nSUMMARY a=1 max_lateness_ns=0 reject_total=0 lost=0 complete=1\n"), True),
        ("reject_total=0 and a=2", cp(b"X\nSUMMARY a=2 max_lateness_ns=0 reject_total=0 lost=0 complete=1\n"), False),
        ("reject_total=1", cp(b"X\nSUMMARY a=1 max_lateness_ns=0 reject_total=1 lost=0 complete=1\n"), False),
        ("reject_total=0 twice", cp(b"X\nSUMMARY a=1 reject_total=0 lost=0 reject_total=0 lost=0 complete=1\n"), False),
        ("reject_total=0 on a TRACE line",
         cp(b"X reject_total=0 lost=\nSUMMARY a=1 max_lateness_ns=0 lost=0 complete=1\n"), False),
    )
    bad = 0
    for what, new, want in cases:
        n = len(ONLY)
        compare(old, new, what)
        got = ONLY[-1][1] if len(ONLY) > n else None
        print("seed %-32s expected %-5s got %s" % (what, want, got))
        bad += got != want
    print("SEED=%s cases=%d wrong=%d" % ("PASS" if not bad else "FAIL", len(cases), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--seed"]:
        sys.exit(seed())
    sys.exit(main())
