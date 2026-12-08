"""step4_mutants.py: throwaway (T-12 step 4, NEXT 109 item 2; R385; plan section 4): each seeded change of
checker8/geometry.py, one at a time, in a clone (never the working tree), with tests/host/test_t12_geometry.py run
there after each; a mutant is caught when the run fails on a test that compares with the core or with the committed
rows (the source tests do not count). A mutant listed in EQUIVALENT is expected to survive, for the reason given
there; it is run and reported all the same. Usage, from docs/evidence/T-12/step4_record.sh:
    python3 -I -B docs/evidence/T-12/step4_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m> (equivalent: <e>)`; exit 0 only when every mutant not
listed as equivalent is caught."""

import os
import re
import subprocess
import sys

MUTANTS = (
    ("g-tdiv-floor", "    q = abs(a) // b\n    return -q if a < 0 else q", "    return a // b"),
    ("g-isqrt", "    return math.isqrt(n)", "    return math.isqrt(n + 1)"),
    ("g-taylor", "    h = Q30 - t2 // 72", "    h = Q30 - t2 // 73"),
    ("g-quadrant", "(-s1, -c1), (-c1, s1))[q]", "(-s1, -c1), (-c1, -s1))[q]"),
    ("g-heading-up", "    return (mdeg * TURN) // 360000", "    return (mdeg * TURN + 359999) // 360000"),
    ("g-yawrate-floor", "    return 200 * tdiv(c * TURN_PER_MRAD_Q32, 200)",
     "    return 200 * ((c * TURN_PER_MRAD_Q32) // 200)"),
    ("g-yawstep-up", "    return 200 * ((a * TURN_PER_MRAD_Q32) // 20000)",
     "    return 200 * ceil_div(a * TURN_PER_MRAD_Q32, 20000)"),
    ("g-reverse", "        return max(v - down, max(target, 0))", "        return max(v - down, target)"),
    ("g-pose-start-heading", "    s, c = sin_cos(theta + tdiv(w, 200))", "    s, c = sin_cos(theta)"),
    ("g-frame-floor", "    return tdiv((px - x) * c + (py - y) * s, Q30), ",
     "    return ((px - x) * c + (py - y) * s) >> 30, "),
    ("g-person-strict", "    return ea <= r and eb <= r and ea * ea + eb * eb <= r * r",
     "    return ea <= r and eb <= r and ea * ea + eb * eb < r * r"),
    ("g-polygon-box-only", "        if max(ks) < min(vs) or min(ks) > max(vs):\n            return False",
     "        if False:\n            return False"),
    ("g-meets-ids", "    out += [i for i, p in enumerate(obstacles, 1) if",
     "    out += [i for i, p in enumerate(obstacles) if"),
    ("g-person-range-down", "    return ceil_div(max(pu - g, 0), 1000)", "    return max(pu - g, 0) // 1000"),
    ("g-edge-on-beam", "            rng = ceil_div(max(min(uj, uk), 0), 1000) if max(uj, uk) >= 0 else None",
     "            rng = None"),
    ("g-edge-behind", "            rng = ceil_div(max(min(uj, uk), 0), 1000) if max(uj, uk) >= 0 else None",
     "            rng = ceil_div(max(min(uj, uk), 0), 1000)"),
    ("g-scan-no-zero", "    if meets(x, y, theta, person, obstacles):\n        return 0",
     "    if False:\n        return 0"),
    ("g-goal-edge", "    return x1 * 1000 <= x <= x2 * 1000 and", "    return x1 * 1000 < x <= x2 * 1000 and"),
)
# Added after the first record run (docs/evidence/T-12/step4/mutants-run1.txt: 16 of 17 caught, this one survived).
EQUIVALENT = {
    "g-edge-on-beam": ("an edge on the beam's line shares its nearer vertex V with an adjacent edge that is not "
                       "on the line (the reader refuses collinear vertices); that edge crosses the line at V, where "
                       "N / D = u_V exactly, so it gives the same range ceil(u_V / 1000); the ranges differ only when "
                       "the front centre lies on the edge between its vertices, and then the footprint meets the "
                       "polygon and every beam reads 0"),
}
RESULT = re.compile(r"^(test_\S+) \((\S+)\) \.\.\. (ok|FAIL|ERROR)$")


def main(clone, tmpdir):
    path = os.path.join(clone, "checker8", "geometry.py")
    with open(path, encoding="utf-8") as f:
        orig = f.read()
    bad = [name for name, old, _ in MUTANTS if orig.count(old) != 1]
    if bad:
        print("step4_mutants: not in one place: %s" % " ".join(bad))
        return 1
    caught, missed = 0, 0
    try:
        for name, old, new in MUTANTS:
            with open(path, "w", encoding="utf-8") as f:
                f.write(orig.replace(old, new))
            p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest",
                                "discover", "-t", "tests/host", "-s", "tests/host", "-p", "test_t12_geometry.py", "-v"],
                               cwd=clone, capture_output=True, text=True, timeout=1200,
                               env={"PATH": "/usr/bin:/bin", "TMPDIR": tmpdir})
            failed = []
            for line in p.stderr.split("\n"):
                m = RESULT.match(line)
                if m and m.group(3) != "ok":
                    failed.append("%s.%s:%s" % (m.group(2).split(".")[1], m.group(1), m.group(3)))
            tags = sorted(set(re.findall(r"T12-G-[a-z0-9-]+", p.stderr)))
            hit = p.returncode != 0 and any(not f.startswith("Source.") for f in failed)
            caught += hit
            missed += not hit and name not in EQUIVALENT
            print("MUTANT %s exit=%d caught=%s failed=%s tags=%s" % (name, p.returncode, "YES" if hit else "NO",
                                                                    ",".join(failed) or "-", ",".join(tags) or "-"))
            if name in EQUIVALENT:
                print("  equivalent (expected to survive): %s" % EQUIVALENT[name])
    finally:
        with open(path, "w", encoding="utf-8") as f:
            f.write(orig)
    print("MUTANTS caught=%d of %d (equivalent: %d)" % (caught, len(MUTANTS), len(EQUIVALENT)))
    return 0 if missed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
