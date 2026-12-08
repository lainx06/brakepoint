"""step5_replay_fact.py: throwaway (T-12 step 5; plan section 6, "How they are made"): why step 5's host fixtures are
made with tests/host/sim_section2d_host.c and not tests/host/sim_replay2d.c. It replays the committed 2D file
target/tests/fixtures2d/d-turn.scn with its accept log through sim_replay2d, puts the section in a made-up live run
as tests/host/test_t12_rules.py does, and prints checker8's row gate answer, with the REPLAY line kept and removed.
Usage (repository root; TMPDIR a scratch folder):
    python3 -I -B docs/evidence/T-12/step5_replay_fact.py"""

import os
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import test_t12_rules as t  # noqa: E402  (its compile step and made-up run)


def main():
    t.setUpModule()
    try:
        exe = os.path.join(t.TMP.name, "sim_replay2d")
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", t.INCLUDE, "-o", exe,
                        os.path.join(REPO, "tests", "host", "sim_replay2d.c")], check=True, capture_output=True,
                       timeout=120)
        scn = os.path.join(REPO, "target", "tests", "fixtures2d", "d-turn.scn")
        log = os.path.join(REPO, "target", "tests", "fixtures2d", "d-turn.accept")
        p = subprocess.run([exe, scn, log, "-", "R"], capture_output=True, text=True, timeout=300)
        lines = p.stdout.split("\n")[:-1][1:-1]
        print("sim_replay2d target/tests/fixtures2d/d-turn.scn target/tests/fixtures2d/d-turn.accept - R: rc=%d, "
              "%d lines" % (p.returncode, len(lines)))
        head = next((l for l in lines if l.startswith("SCENARIO ")), "")
        print("SCENARIO line: %s" % " ".join(w for w in head.split(" ") if w.startswith("mode=")))
        for drop in (False, True):
            kept = [l for l in lines if not (drop and l.startswith("REPLAY "))]
            try:
                t.row_of(scn, kept, "none at_tick=none")
                answer = "accepted"
            except t.M["v8"].Refused as e:
                answer = "refused: %s" % e
            print("REPLAY line %s: the row gate %s" % ("removed" if drop else "kept", answer))
    finally:
        t.tearDownModule()
    return 0


if __name__ == "__main__":
    sys.exit(main())
