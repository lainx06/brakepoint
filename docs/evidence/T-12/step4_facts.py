"""step4_facts.py: throwaway (T-12 step 4, NEXT 109 item 2): what the committed 2D rows' beam comparison covers.
Of the recorded beams of every valid tick of every committed 2D section (the sections of
tests/host/test_t12_geometry.py's committed_2d_sections), how many read a hit (above 0, below 10000), and how many of
those equal checker8/geometry.py's cast to the person and to an obstacle at the measured tick. Reads only. Usage
(repository root), with a scratch TMPDIR under build/:
    env -i PATH=/usr/bin:/bin TMPDIR=<repo>/build/t12/step4-tmp python3 -I -B docs/evidence/T-12/step4_facts.py
"""

import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import test_t12_geometry as t   # noqa: E402


def main():
    t.setUpModule()
    try:
        hit = person = obst = 0
        for path, name, sec, fixture, sc in t.committed_2d_sections():
            o = [t.um(p) for p in sc["obstacles"]]
            centre = (sc["person_x_mm"] * 1000, sc["person_y_mm"] * 1000, sc["person_radius_mm"] * 1000)
            tr, t2 = sec["trace"], sec["trace2d"]
            for r, d in zip(tr, t2):
                if r[8] != 1:
                    continue
                k = r[7]
                x, y, theta = tr[k][1], t2[k][0], t2[k][1]
                for i, b in enumerate(d[5]):
                    if not 0 < b < 10000:
                        continue
                    hit += 1
                    beta = (theta + (i - 16) * t.G.BEAM_STEP) % t.G.TURN
                    if tr[k][9] and t.G.person_range(centre, x, y, beta) == b:
                        person += 1
                    if any(t.G.polygon_range(p, x, y, beta) == b for p in o):
                        obst += 1
        print("STEP4_FACTS recorded beams above 0 and below 10000: %d; equal to the person's cast: %d; equal to an "
              "obstacle's cast: %d" % (hit, person, obst))
    finally:
        t.tearDownModule()
    return 0


if __name__ == "__main__":
    sys.exit(main())
