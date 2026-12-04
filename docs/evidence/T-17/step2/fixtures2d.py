#!/usr/bin/env python3
"""T-17 plan step 2 (plan section 6.6, R362 item 8): writes the four new 2D fixtures into target/tests/fixtures2d/ and
prints what tests/host/sim_model.py computes for each (its accept-or-refuse, its contact records, its goal tick), so
the record shows each fixture does what its comment says. Throwaway evidence code, stdlib and sim_model only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/step2/fixtures2d.py [--write]

Without --write it only prints, and compares each committed or written fixture with the text it makes (SAME or
DIFFERENT); with --write it writes the files first, refusing to overwrite one whose text differs (R361 item 5: new
fixtures are added, never edited). Last line FIXTURES=PASS when every file is SAME and every fact is the expected one.
- d-aisle.scn: docs/scenario-format.md's 2D example, copied from the committed document (between "Example (a 2D
  file):" and the end of its code block): no contact, the goal not reached in its 3000 ticks with no command.
- d-turn.scn with d-turn.accept: a shelf straight ahead; the accept log drives around it on the left, turns back
  and reaches the goal behind it: no contact, the goal reached.
- d-contact.scn: the person (appearing at tick 0) and obstacle 1 both inside the footprint at tick 0, obstacle 2
  far away: two contact records at tick 0 (person, then 1).
- d-max.scn: every key at its widest value, 16 obstacles of 6 vertices with four numbers of 100000 each (the most a
  strictly convex obstacle can have): the longest SCENARIO line (plan section 1).
"""

import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import sim_model as M  # noqa: E402

OUT = os.path.join(REPO, "target", "tests", "fixtures2d")


def example():
    with open(os.path.join(REPO, "docs", "scenario-format.md"), encoding="utf-8") as f:
        t = f.read()
    head = "Example (a 2D file):\n```\n"
    assert t.count(head) == 1, "the 2D example's heading is not there once"
    return t.split(head, 1)[1].split("```\n", 1)[0]


def turn():
    sc = ("# d-turn: a shelf 2 m straight ahead; the accept log drives around it on the left and reaches the goal\n"
          "name=d-turn\nticks_total=900\nrobot_start_mm=10000\nperson_x_mm=0\nperson_appear_tick=none\n"
          "lidar_latency_ticks=1\naccel_mm_s2=1000\nbrake_mm_s2=2000\ncontract_version=5\nrobot_start_y_mm=50000\n"
          "yaw_accel_mrad_s2=2000\nobstacle=12000,49400,13000,49400,13000,50600,12000,50600\n"
          "goal=15000,49500,17000,50500\n")
    # (from tick, v mm/s, w mrad/s): left, straight, right, straight past the shelf, right, left back to the line
    plan = ((1, 1000, 0), (80, 1000, 1000), (160, 1000, 0), (200, 1000, -1000), (280, 1000, 0), (420, 1000, -1000),
            (500, 1000, 0), (540, 1000, 1000), (620, 800, 0), (760, 0, 0))
    log, seq = ["WRITER 0 open"], 0
    for k in range(1, 800, 5):
        v, w = [(v, w) for t, v, w in plan if t <= k][-1]
        seq += 1
        log.append("ACCEPT %d %d %d %d" % (k, seq, v, w))
    log.append("WRITER 800 close")
    return sc, "".join(l + "\n" for l in log)


def contact():
    return ("# d-contact: the person (at tick 0) and obstacle 1 both inside the footprint at tick 0; obstacle 2 far\n"
            "name=d-contact\nticks_total=50\nrobot_start_mm=20000\nperson_x_mm=19800\nperson_appear_tick=0\n"
            "lidar_latency_ticks=1\naccel_mm_s2=1000\nbrake_mm_s2=2000\ncontract_version=5\nrobot_start_y_mm=20000\n"
            "person_y_mm=20100\nperson_radius_mm=100\nobstacle=19500,19800,19700,19800,19700,19900,19500,19900\n"
            "obstacle=30000,30000,31000,30000,31000,31000,30000,31000\ngoal=50000,15000,55000,25000\n")


def widest():
    hexes = []
    for i in range(16):
        v = [(95000, 90000 + 100 * i), (100000, 92000), (100000, 98000), (98000, 100000), (92000, 100000),
             (90000 + 100 * i, 95000)]
        assert M.turn_test(v) is None and sum(n == 100000 for p in v for n in p) == 4, v
        hexes.append("obstacle=" + ",".join("%d,%d" % p for p in v) + "\n")
    return ("name=d-max-every-field-at-its-widest2\nticks_total=60000\nrobot_start_mm=100000\nperson_x_mm=100000\n"
            "person_appear_tick=60000\nlidar_latency_ticks=50\naccel_mm_s2=20000\nbrake_mm_s2=20000\n"
            "log_latency_ticks=100\nf4_at_tick=59999\ncontract_version=5\nf6_at_tick=59999\nf6_variant=b\n"
            "f6_ticks=1\nf7_at_tick=59999\nf7_ticks=1\nf7_priority=63\nf7_threads=2\nf8_at_tick=59999\n"
            "robot_start_y_mm=100000\nrobot_heading_mdeg=359999\nperson_y_mm=100000\nperson_radius_mm=1000\n"
            "yaw_accel_mrad_s2=20000\n" + "".join(hexes) + "goal=99999,99999,100000,100000\n")


def accept_entries(text):
    """An accept log's WRITER and 2D ACCEPT lines as sim_model entries."""
    out = []
    for l in text.split("\n")[:-1]:
        t = l.split()
        out.append((int(t[1]), t[2]) if t[0] == "WRITER" else (int(t[1]), "accept", int(t[2]), int(t[3]), int(t[4])))
    return out


def facts(sc_text, ents):
    sc = M.parse_scenario(sc_text)
    r = M.section_lines(sc, ents, "-", "-")[1]
    return "contacts=%s goal_tick=%s latch=%s" % (r.contacts, r.goal_tick, r.contact)


def main(argv):
    write = argv == ["--write"]
    if argv not in ([], ["--write"]):
        print(__doc__, file=sys.stderr)
        return 2
    t_sc, t_log = turn()
    files = (("d-aisle.scn", example(), []), ("d-turn.scn", t_sc, accept_entries(t_log)), ("d-turn.accept", t_log, None),
             ("d-contact.scn", contact(), []), ("d-max.scn", widest(), None))
    want = {"d-aisle.scn": "contacts=[] goal_tick=None latch=None",
            "d-turn.scn": None,   # checked below: no contact, the goal reached
            "d-contact.scn": "contacts=[(0, 'person'), (0, 1)] goal_tick=None latch=0"}
    ok = True
    if write:
        os.makedirs(OUT, exist_ok=True)
    for name, text, ents in files:
        path = os.path.join(OUT, name)
        if write and not os.path.exists(path):
            with open(path, "w", encoding="ascii", newline="") as f:
                f.write(text)
        have = open(path, encoding="ascii", newline="").read() if os.path.exists(path) else None
        same = have == text
        ok = ok and same
        line = "%s: %s, %d bytes, %d lines" % (name, "SAME" if same else "DIFFERENT" if have else "MISSING",
                                               len(text), text.count("\n"))
        if name.endswith(".scn"):
            chk = M.scenario_check(text)
            ok = ok and chk is None
            line += ", scenario_check %s" % (chk or "accepts")
            if ents is not None:
                got = facts(text, ents)
                line += ", " + got
                if name == "d-turn.scn":
                    good = got.startswith("contacts=[] goal_tick=") and "goal_tick=None" not in got
                else:
                    good = got == want[name]
                ok = ok and good
                line += " (%s)" % ("as expected" if good else "NOT as expected")
            else:
                keys = M.keys_text(M.parse_scenario(text))
                line += ", SCENARIO keys %d characters" % len(keys)
        print(line)
    print("FIXTURES=%s" % ("PASS" if ok else "FAIL"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
