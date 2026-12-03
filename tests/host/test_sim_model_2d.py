"""T-15 (R351, R354): the 2D plant's rules in tests/host/sim_model.py, as docs/scenario-format.md's section "The 2D
plant (new in v5)" states them (plan.md section 6.1).

A3 (exactness, E1-E6): the study's points 1-5 (docs/evidence/S-01/plant-2d.md section 7) and D1.1's half step;
    E3b: the full 33-beam scan leaves a 1D run's rows unchanged, and its beam 16 is the reported range.
A4 (trig, T1-T3): exact at 0 and every quarter turn; within 5 Q30 units (R354 item 7) of math.sin/math.cos on the 24
    octant-boundary angles and 100 000 seeded angles. Floating point is used only here and in C9 (R351 item 4).
A5 (2D cases, C1-C9): a full turn; a straight path at y > 0 and at a quarter-turn heading; a polygon contact with its
    id; scans; YAW in a 1D-form run and the check order; the goal's first entry; the yaw rule; a turn's drift
    (computed, not asserted; info() prints it).
R1-R3: the integer helpers (isqrt, tdiv, ceil_div, the heading conversion).
Every check's failure message starts with its tag (CLAUDE.md, T-04c); a missing model function is a FAIL for that
reason. Test inputs use integer randomness only (random.Random's randint, choice, randrange)."""

import math
import random
import unittest

import sim_model as M

Q30 = 1 << 30
TURN = 1 << 32
BOUND = 5          # R354 item 7: A4's bound, Q30 units
FAR_GOAL = (99000, 99000, 100000, 100000)


def need(test, tag, *names):
    missing = [n for n in names if not hasattr(M, n)]
    test.assertEqual(missing, [], "%s: sim_model has no %s" % (tag, ", ".join(missing)))


def sc2d(**kw):
    """A 2D scenario dict (spec D7.1's keys); the 1D keys as in a fixture."""
    sc = {"name": "t15", "ticks_total": 100, "robot_start_mm": 1000, "person_x_mm": 0, "person_appear_tick": None,
          "lidar_latency_ticks": 0, "accel_mm_s2": 1000, "brake_mm_s2": 2000, "robot_start_y_mm": 0,
          "robot_heading_mdeg": 0, "person_y_mm": 0, "person_radius_mm": 0, "yaw_accel_mrad_s2": 4000,
          "obstacle": [], "goal": FAR_GOAL}
    sc.update(kw)
    return sc


def drive_log(ticks, v=1000, w=0, every=5, first=0):
    """open at tick `first`, then a command (seq 1, 2, ...) every `every` ticks: the lease never runs out."""
    log, seq = [(first, "open")], 0
    for k in range(first, ticks, every):
        seq += 1
        log.append((k, "accept", seq, v) if w == 0 else (k, "accept", seq, v, w))
    return log


def x_closed(k, accel=1000, x0_um=1000000):
    """The front's x after k ticks from rest at heading 0, accel mm/s^2, while v is below cmd 1000 mm/s:
    v_i = 10 accel i um/s, so x_k = x0 + sum v_i / 100 = x0 + accel k (k + 1) / 20."""
    assert 10 * accel * k <= 1000000 and accel * k * (k + 1) % 20 == 0, (accel, k)
    return x0_um + accel * k * (k + 1) // 20


def err_q30(theta):
    s, c = M.sin_cos(theta)
    a = theta * 2 * math.pi / TURN
    return max(abs(s - math.sin(a) * Q30), abs(c - math.cos(a) * Q30))


def worst_trig(angles):
    """(the largest error in Q30 units, the angle where it is) over angles."""
    worst = max(angles, key=err_q30)
    return err_q30(worst), worst


def t2_angles():
    """The 8 octant boundaries and 1 unit either side: 24 angles."""
    return [(k * (1 << 29) + d) % TURN for k in range(8) for d in (-1, 0, 1)]


def t3_angles():
    rng = random.Random(351)
    return [rng.randrange(TURN) for _ in range(100000)]


C9_TICKS = 600


def c9_run():
    """A turn: W(1000) and 1000 mm/s, accel 20000 mm/s^2 and yaw accel 20000 mrad/s^2, for C9_TICKS ticks."""
    return M.run(sc2d(ticks_total=C9_TICKS, robot_start_mm=50000, robot_start_y_mm=50000, accel_mm_s2=20000,
                      yaw_accel_mrad_s2=20000), drive_log(C9_TICKS, v=1000, w=1000))


def c9_drift(r):
    """Floating point, for information only (R351 item 4): the largest distance in um between the model's path and
    the same turn computed in floating point (each tick's v and w from the model's rows, the step at the half-step
    heading)."""
    x, y, th = 50000000.0, 50000000.0, 0.0
    worst = 0.0
    for k in range(1, C9_TICKS + 1):
        v, w = r.rows[k][2] / 1e6, r.rows2d[k][2] * 2 * math.pi / TURN
        th_mid = th + w * 0.005
        x += v * 0.01 * math.cos(th_mid) * 1e6
        y += v * 0.01 * math.sin(th_mid) * 1e6
        th += w * 0.01
        worst = max(worst, math.hypot(x - r.rows[k][1], y - r.rows2d[k][0]))
    return worst


def info():
    """The measured values the tests do not print (a print inside a test splits unittest's result lines):
    docs/evidence/T-15/model_tests.py prints them into the step's records."""
    e, a = worst_trig(t2_angles())
    print("information T2: largest error on the 24 octant-boundary angles: %.3f Q30 units at %d" % (e, a))
    e, a = worst_trig(t3_angles())
    print("information T3: largest error on 100000 seeded angles (Random(351)): %.3f Q30 units at %d" % (e, a))
    print("information C9: a turn at W(1000) and 1000 mm/s for %d ticks: largest distance from the same turn in "
          "floating point %.1f um (not asserted)" % (C9_TICKS, c9_drift(c9_run())))


class Exactness(unittest.TestCase):
    """A3: the study's exactness points 1-5 and D1.1's half step."""
    longMessage = False

    def test_e1_sin_0_cos_0(self):
        need(self, "E1", "sin_cos")
        self.assertEqual(M.sin_cos(0), (0, Q30), "E1: sin_cos(0) is %r, not (0, 2^30)" % (M.sin_cos(0),))

    def test_e2_step_at_heading_0_is_v_over_100(self):
        need(self, "E2", "move")
        bad = [v for v in range(-2000000, 2000001, 100) if M.move(123456, 0, 0, v) != (123456 + v // 100, 0)]
        self.assertEqual(bad, [], "E2: the step at heading 0 is not v / 100 for v = %r" % bad[:5])

    def test_e3_1d_cases_keep_w_heading_y_zero(self):
        need(self, "E3", "Run")
        for seed in range(200):
            sc, log = M.random_case(M.rng_for(seed), contact_prone=bool(seed % 2))
            r = M.run(sc, log)
            self.assertTrue(hasattr(r, "rows2d"), "E3: Run has no rows2d")
            bad = [(k, row[:4]) for k, row in enumerate(r.rows2d) if row[:4] != (0, 0, 0, 0)]
            self.assertEqual(bad, [], "E3: seed %d: y, heading, w or cmd_w not 0 at %r" % (seed, bad[:3]))
            self.assertEqual(len(r.rows2d), len(r.rows), "E3: seed %d: rows2d and rows differ in length" % seed)

    def test_e3b_full_scan_gives_the_same_1d_rows(self):
        need(self, "E3b", "Run", "true_scan")
        for seed in range(30):
            sc, log = M.random_case(M.rng_for(1000 + seed), contact_prone=bool(seed % 2))
            a = M.run(sc, log)
            b = M.Run(sc, full_scan=True)
            i = 0
            while True:
                while i < len(log) and log[i][0] == b.tick:
                    self.assertTrue(b.apply(log[i][1:]), "E3b: seed %d: entry refused" % seed)
                    i += 1
                if b.tick == sc["ticks_total"]:
                    break
                b.step()
            self.assertEqual(b.rows, a.rows, "E3b: seed %d: the full scan changed a 1D row" % seed)
            self.assertEqual([r[5][M.CENTRE_BEAM] for r in b.rows2d], [row[6] for row in a.rows],
                             "E3b: seed %d: beam 16 of the reported scan is not the reported range" % seed)

    OFFSETS = (-600001, -600000, -599999, -300000, -1, 0, 1, 999, 1000, 1001, 9999000, 9999001, 10000000, 10000001)

    def offsets(self):
        rng = random.Random(3511)
        return list(self.OFFSETS) + [rng.randint(-12000000, 12000000) for _ in range(2000)]

    def test_e4_centre_beam_is_todays_range_for_a_point_person_at_y_0(self):
        need(self, "E4", "true_scan", "CENTRE_BEAM")
        for x in (0, 1000000, 77777777):
            for d in self.offsets():
                p = x + d
                for present in (True, False):
                    got = M.true_scan(x, 0, 0, (p, 0, 0) if present else None, [], (M.CENTRE_BEAM,))[M.CENTRE_BEAM]
                    want = M.true_range_mm(present, x, p)
                    self.assertEqual(got, want, "E4: x=%d p=%d present=%s: beam 16 %r, today's range %r" % (
                        x, p, present, got, want))

    def test_e5_footprint_is_todays_contact_rule_for_any_width(self):
        # Half widths H = 0, 1, 250000, 1000000 um (widths 0, 2, 500000, 2000000 um): the model takes H in whole um,
        # so plan.md's width 1 um (H = 0.5 um) is not expressible; 2 um is the smallest nonzero width.
        need(self, "E5", "person_meets", "frame", "footprint_meets")
        for half in (0, 1, 250000, 1000000):
            for d in self.offsets():
                want = M.in_footprint(5000000, 5000000 + d)
                a, b = M.frame(5000000 + d, 0, 5000000, 0, 0, Q30)
                self.assertEqual((a, b), (d, 0), "E5: the frame at heading 0 moved the point: %r" % ((a, b),))
                self.assertEqual(M.person_meets(a, b, 0, half), want, "E5: half width %d, offset %d: %s, not %s" % (
                    half, d, not want, want))
        for d in self.offsets():
            self.assertEqual(M.footprint_meets(5000000, 0, 0, (5000000 + d, 0, 0), []) == ["person"],
                             M.in_footprint(5000000, 5000000 + d), "E5: footprint_meets at offset %d" % d)

    def test_e6_half_step_heading(self):
        need(self, "E6", "Run", "KEYS2D")
        rng = random.Random(3516)
        for case in range(40):
            ticks = rng.randint(20, 200)
            sc = sc2d(ticks_total=ticks, robot_heading_mdeg=rng.randint(0, 359999),
                      yaw_accel_mrad_s2=rng.choice([100, 4000, 20000, rng.randint(1, 200) * 100]))
            log, seq = [(0, "open")], 0
            for k in range(0, ticks, rng.randint(1, 9)):
                seq += 1
                log.append((k, "accept", seq, rng.randint(-2000, 2000), rng.choice([0, 0, 2000, -2000,
                                                                                    rng.randint(-2000, 2000)])))
            r = M.run(sc, log)
            for k in range(1, ticks + 1):
                t0, t1, w = r.rows2d[k - 1][1], r.rows2d[k][1], r.rows2d[k][2]
                phi = r.mid[k]
                self.assertEqual(w % 200, 0, "E6: case %d tick %d: w %d is not a multiple of 200" % (case, k, w))
                if w == 0:
                    self.assertEqual(phi, t0, "E6: case %d tick %d: w = 0 but the half step moved" % (case, k))
                self.assertEqual((t1 - t0) % TURN, (2 * (phi - t0)) % TURN,
                                 "E6: case %d tick %d: the step is not twice the half step" % (case, k))


class Trig(unittest.TestCase):
    """A4: the integer sine and cosine."""
    longMessage = False

    def test_t1_exact_at_0_and_every_quarter_turn(self):
        need(self, "T1", "sin_cos")
        want = {0: (0, Q30), Q30: (Q30, 0), 2 * Q30: (0, -Q30), 3 * Q30: (-Q30, 0)}
        for theta, sc in want.items():
            self.assertEqual(M.sin_cos(theta), sc, "T1: sin_cos(%d) is %r, not %r" % (theta, M.sin_cos(theta), sc))
            self.assertEqual(M.sin_cos(theta + TURN), sc, "T1: sin_cos(%d + 2^32) differs" % theta)

    def test_t2_octant_boundaries_within_the_bound(self):
        need(self, "T2", "sin_cos")
        e, a = worst_trig(t2_angles())
        self.assertLessEqual(e, BOUND, "T2: error %.3f Q30 units at %d" % (e, a))

    def test_t3_100000_seeded_angles_within_the_bound(self):
        need(self, "T3", "sin_cos")
        e, a = worst_trig(t3_angles())
        self.assertLessEqual(e, BOUND, "T3: error %.3f Q30 units at %d" % (e, a))


class Rules(unittest.TestCase):
    """The integer helpers the section names."""
    longMessage = False

    def test_r1_isqrt_is_the_largest_root(self):
        need(self, "R1", "isqrt")
        rng = random.Random(3517)
        ns = list(range(0, 5000)) + [rng.randint(0, 10 ** 12) for _ in range(5000)] + [10 ** 12, 2 ** 62 - 1]
        ns += [k * k + e for k in (999999, 1000000, 3037000499) for e in (-1, 0, 1)]
        for n in ns:
            r = M.isqrt(n)
            self.assertTrue(r * r <= n < (r + 1) * (r + 1), "R1: isqrt(%d) = %d" % (n, r))

    def test_r2_tdiv_and_ceil_div(self):
        need(self, "R2", "tdiv", "ceil_div")
        for a, b, t in ((7, 2, 3), (-7, 2, -3), (6, 3, 2), (-6, 3, -2), (0, 5, 0), (-1, Q30, 0), (1, Q30, 0)):
            self.assertEqual(M.tdiv(a, b), t, "R2: tdiv(%d, %d) = %d, not %d" % (a, b, M.tdiv(a, b), t))
        for a, b, c in ((0, 1000, 0), (1, 1000, 1), (999, 1000, 1), (1000, 1000, 1), (1001, 1000, 2)):
            self.assertEqual(M.ceil_div(a, b), c, "R2: ceil_div(%d, %d) = %d, not %d" % (a, b, M.ceil_div(a, b), c))

    def test_r3_heading_conversion(self):
        need(self, "R3", "heading_from_mdeg")
        for mdeg, want in ((0, 0), (90000, 1 << 30), (180000, 1 << 31), (270000, 3 << 30), (1, 11930),
                           (359999, 4294955365)):
            self.assertEqual(M.heading_from_mdeg(mdeg), want, "R3: %d mdeg gives %d, not %d" % (
                mdeg, M.heading_from_mdeg(mdeg), want))


class Cases2D(unittest.TestCase):
    """A5: the 2D cases of plan.md section 6.1."""
    longMessage = False

    def test_c1_full_turn_returns_exactly(self):
        need(self, "C1", "Run", "yaw_units", "yaw_step")
        w = 838860800                                  # per tick 2^23 units: 512 ticks are one turn
        for theta0 in (0, 12345, (1 << 31) + 5):
            r = M.Run(sc2d(ticks_total=600))
            r.theta, r.w, r.dw = theta0, w, 0   # w set on the state (R354 item 5); dw = 0 holds it (target 0)
            for _ in range(512):
                r.step()
            self.assertEqual(r.theta, theta0, "C1: 512 ticks at 2^23 per tick from %d end at %d" % (theta0, r.theta))
            self.assertEqual(r.w, w, "C1: w changed from %d to %d" % (w, r.w))
        # through commands: W(2000), the yaw step ramps it; theta is the closed sum of w_k / 100
        ticks = 300
        sc = sc2d(ticks_total=ticks, robot_heading_mdeg=0, yaw_accel_mrad_s2=4000)
        r = M.run(sc, drive_log(ticks, v=0, w=2000))
        big, dw = M.yaw_units(2000), M.yaw_step(4000)
        ws = [min(k * dw, big) for k in range(ticks + 1)]
        self.assertEqual([row[2] for row in r.rows2d], ws, "C1: the yaw rate does not ramp by dw to W(2000)")
        thetas = [sum(ws[1:k + 1]) // 100 % TURN for k in range(ticks + 1)]
        self.assertEqual([row[1] for row in r.rows2d], thetas, "C1: the heading is not the closed sum of w / 100")

    def test_c2_straight_path_at_y_above_0_moves_as_the_1d_run(self):
        need(self, "C2", "Run", "KEYS2D")
        for seed in range(50):
            sc, log = M.random_case(M.rng_for(2000 + seed), contact_prone=bool(seed % 2))
            one = M.run(sc, log)
            two = M.run(dict(sc, robot_start_y_mm=50000, person_y_mm=50000, goal=FAR_GOAL), log)
            self.assertEqual(two.rows, one.rows, "C2: seed %d: the rows at y = 50 m differ from the 1D rows" % seed)
            self.assertEqual({row[0] for row in two.rows2d}, {50000000}, "C2: seed %d: y moved" % seed)
            self.assertEqual(two.contacts, [] if one.contact is None else [(one.contact, "person")],
                             "C2: seed %d: contacts %r" % (seed, two.contacts))

    def test_c3_quarter_turn_heading_moves_along_y_as_the_1d_run_along_x(self):
        need(self, "C3", "Run", "KEYS2D")
        for seed in range(50):
            sc, log = M.random_case(M.rng_for(3000 + seed), contact_prone=bool(seed % 2))
            one = M.run(sc, log)
            turned = dict(sc, robot_heading_mdeg=90000, robot_start_mm=40000, robot_start_y_mm=sc["robot_start_mm"],
                          person_x_mm=40000, person_y_mm=sc["person_x_mm"], goal=FAR_GOAL)
            two = M.run(turned, log)
            self.assertEqual([row[0] for row in two.rows2d], [row[1] for row in one.rows],
                             "C3: seed %d: y does not follow the 1D x" % seed)
            self.assertEqual({row[1] for row in two.rows}, {40000000}, "C3: seed %d: x moved" % seed)
            self.assertEqual([row[:1] + row[2:] for row in two.rows], [row[:1] + row[2:] for row in one.rows],
                             "C3: seed %d: a field other than x differs from the 1D row" % seed)

    BOX = [(1020, -300), (1520, -300), (1520, 300), (1020, 300)]   # counter-clockwise, near face 20 mm ahead
    AWAY = [(0, 5000), (100, 5000), (100, 5100), (0, 5100)]
    FAR = [(2471, -300), (2971, -300), (2971, 300), (2471, 300)]   # near face 1471 mm ahead of the start

    def test_c4_polygon_contact_at_its_first_tick_with_its_id(self):
        need(self, "C4", "Run", "KEYS2D")
        # accel 190 mm/s^2: x_393 = x0 + 1470999 um, 1 um short of FAR's face; x_394 = x0 + 1478485 um
        self.assertEqual((x_closed(393, 190), x_closed(394, 190)), (2470999, 2478485), "C4: the closed form changed")
        r = M.run(sc2d(ticks_total=420, accel_mm_s2=190, obstacle=[self.AWAY, self.FAR]), drive_log(420))
        self.assertEqual(r.rows[393][1], 2470999, "C4: x at tick 393 is %d" % r.rows[393][1])
        self.assertEqual(r.contacts, [(394, 2)], "C4: contacts %r, not [(394, 2)]" % (r.contacts,))
        self.assertEqual(r.contact, 394, "C4: the latch is at %r" % (r.contact,))
        self.assertEqual([row[2] for row in r.rows[395:]], [0] * 26, "C4: v is not 0 after the contact tick")
        self.assertEqual({row[1] for row in r.rows[394:]}, {2478485}, "C4: x moved after the contact tick")
        short = M.run(sc2d(ticks_total=393, accel_mm_s2=190, obstacle=[self.AWAY, self.FAR]), drive_log(393))
        self.assertEqual((short.rows[393][1], short.contacts), (2470999, []),
                         "C4: a run that ends 1 um short records %r" % (short.contacts,))
        beside = [(1020, 251), (1520, 251), (1520, 800), (1020, 800)]   # 1 mm beyond the half width
        r = M.run(sc2d(ticks_total=100, obstacle=[beside]), drive_log(100))
        self.assertEqual(r.contacts, [], "C4: a shelf 1 mm beside the path records %r" % (r.contacts,))
        touching = [(1020, 250), (1520, 250), (1520, 800), (1020, 800)]
        r = M.run(sc2d(ticks_total=100, obstacle=[touching]), drive_log(100))
        self.assertEqual(r.contacts, [(20, 1)], "C4: a shelf touching the side records %r" % (r.contacts,))
        r = M.run(sc2d(ticks_total=40, obstacle=[self.BOX], person_x_mm=1010, person_appear_tick=30), drive_log(40))
        self.assertEqual(r.contacts, [(20, 1), (30, "person")],
                         "C4: the person appearing inside a latched robot: %r" % (r.contacts,))

    def scan0(self, **kw):
        r = M.Run(sc2d(ticks_total=1, **kw))
        return r.scans[0], r.rows2d[0][5]

    def test_c5_scans(self):
        need(self, "C5", "Run", "true_scan")
        true, rep = self.scan0(person_x_mm=4000, person_radius_mm=250, person_appear_tick=0)
        self.assertEqual(true[16], 2750, "C5: a 250 mm person 3 m ahead: beam 16 reads %r" % true[16])
        self.assertEqual((true[0], true[32]), (10000, 10000), "C5: the person shows on beam 0 or 32: %r" % (true,))
        self.assertEqual(rep, true, "C5: latency 0 but the reported scan is not the true one")
        wall = [(5000, -5000), (5100, -5000), (5100, 5000), (5000, 5000)]
        true, _ = self.scan0(obstacle=[wall])
        self.assertEqual(true[16], 4000, "C5: a wall 4 m ahead: beam 16 reads %r" % true[16])
        self.assertEqual([true[16 - j] for j in range(1, 16)], [true[16 + j] for j in range(1, 16)],
                         "C5: the wall's scan is not symmetric: %r" % (true,))
        self.assertTrue(all(true[16 + j] < true[17 + j] for j in range(15)), "C5: the wall's ranges do not grow")
        true, _ = self.scan0(person_x_mm=1000, person_y_mm=3000, person_appear_tick=0)
        self.assertEqual(set(true), {10000}, "C5: a person 3 m to the left shows on a beam: %r" % (true,))
        true, _ = self.scan0(robot_start_mm=3000, person_x_mm=1000, person_appear_tick=0)
        self.assertEqual(set(true), {10000}, "C5: a person 2 m behind shows on a beam: %r" % (true,))
        true, _ = self.scan0(obstacle=[[(700, -100), (900, -100), (900, 100), (700, 100)]])
        self.assertEqual(set(true), {0}, "C5: an obstacle inside the footprint: %r" % (true,))
        r = M.run(sc2d(ticks_total=40, obstacle=[wall], lidar_latency_ticks=3), drive_log(40))
        for k in range(41):
            want = (r.scans[k - 3], k - 3, 1) if k >= 3 else ((10000,) * 33, 0, 0)
            self.assertEqual(r.reported[k], want, "C5: latency 3, tick %d: %r" % (k, r.reported[k][1:]))
            self.assertEqual(r.rows2d[k][5], want[0], "C5: latency 3, tick %d: TRACE's beams" % k)
        r = M.run(sc2d(ticks_total=40, obstacle=[wall], lidar_latency_ticks=1, contract_version=5, f6_at_tick=10,
                       f6_variant="a", f6_ticks=5), drive_log(40))
        for k in range(10, 15):
            self.assertEqual(r.reported[k], r.reported[9], "C5: F6 at tick %d does not repeat tick 9's scan" % k)
        self.assertEqual(r.reported[15], (r.scans[14], 14, 1), "C5: F6 did not end at tick 15")
        self.assertNotEqual(r.scans[12], r.scans[9], "C5: the robot did not move, so F6 shows nothing")

    def test_c6_yaw_refused_in_a_1d_form_run_and_the_check_order(self):
        need(self, "C6", "Run", "SIM_MOTOR_WMAX")
        one = {"name": "t15", "ticks_total": 50, "robot_start_mm": 1000, "person_x_mm": 0,
               "person_appear_tick": None, "lidar_latency_ticks": 0, "accel_mm_s2": 1000, "brake_mm_s2": 2000}
        r = M.Run(one)
        self.assertTrue(r.apply(("open",)), "C6: open refused")
        self.assertFalse(r.apply(("accept", 1, 0, 1)), "C6: a yaw of 1 mrad/s accepted in a 1D-form run")
        self.assertEqual(r.m.reason(1, 0, 1), "YAW", "C6: reason %r, not YAW" % r.m.reason(1, 0, 1))
        self.assertEqual((r.m.seq, r.m.cmd, r.m.cmd_w, r.m.state, len(r.events)), (0, 0, 0, "IDLE", 1),
                         "C6: the refused command changed the motor")
        self.assertEqual(r.m.reason(1, 2001, 1), "VELOCITY", "C6: VELOCITY is not checked before YAW")
        self.assertEqual(r.m.reason(0, 0, 1), "YAW", "C6: SEQ is checked before YAW")
        self.assertTrue(r.apply(("accept", 1, 500)), "C6: a v1 command refused")
        self.assertEqual(r.m.reason(1, 0, 0), "SEQ", "C6: an old seq is not SEQ")
        for _ in range(10):
            r.step()
        self.assertEqual((r.m.state, r.m.reason(5, 2001, 1)), ("EXPIRED", "EXPIRED"), "C6: EXPIRED is not first")
        two = M.Run(sc2d())
        two.apply(("open",))
        self.assertTrue(two.apply(("accept", 1, 0, 2000)), "C6: 2000 mrad/s refused in a 2D-form run")
        self.assertTrue(two.apply(("accept", 2, 0, -2000)), "C6: -2000 mrad/s refused in a 2D-form run")
        self.assertFalse(two.apply(("accept", 3, 0, 2001)), "C6: 2001 mrad/s accepted")
        self.assertEqual(two.m.reason(3, 0, -2001), "YAW", "C6: -2001 mrad/s is not YAW")

    def test_c7_goal_first_entry(self):
        need(self, "C7", "Run", "KEYS2D")
        r = M.run(sc2d(ticks_total=40, goal=(1019, 0, 2000, 100)), drive_log(40))
        first = min(k for k in range(41) if x_closed(k) >= 1019000)
        self.assertEqual((first, x_closed(first)), (19, 1019000), "C7: the closed form changed")
        self.assertEqual(r.goal_tick, 19, "C7: the goal's first tick is %r, not 19 (edge x1 and y1 included)" % (
            r.goal_tick,))
        self.assertEqual([row[4] for row in r.rows2d], [0] * 19 + [1] * 22, "C7: the goal field is not 1 from 19")
        r = M.run(sc2d(ticks_total=10, goal=(900, 0, 1100, 100)), drive_log(10, v=0))
        self.assertEqual(r.goal_tick, 0, "C7: a robot starting inside the goal: %r" % (r.goal_tick,))
        r = M.run(sc2d(ticks_total=40, goal=(3000, -100, 4000, 100)), drive_log(40))
        self.assertIsNone(r.goal_tick, "C7: a goal never reached has a tick %r" % (r.goal_tick,))

    def test_c8_yaw_rule(self):
        need(self, "C8", "yaw_units", "yaw_step", "Run")
        for c, want in ((0, 0), (1, 683400), (-1, -683400), (2000, 1367130000), (-2000, -1367130000)):
            self.assertEqual(M.yaw_units(c), want, "C8: W(%d) = %d, not %d" % (c, M.yaw_units(c), want))
        for a, want in ((100, 683400), (4000, 27342600), (20000, 136713000)):
            self.assertEqual(M.yaw_step(a), want, "C8: dw(%d) = %d, not %d" % (a, M.yaw_step(a), want))
        big, dw = M.yaw_units(1999), M.yaw_step(4000)        # W(1999) is not a whole number of steps
        self.assertEqual((big, big % dw != 0), (1366446400, True), "C8: W(1999) = %d" % big)
        log, seq = [(0, "open")], 0
        for k in range(0, 126, 5):                           # 1999 mrad/s to tick 55, -1999 from 60 to 125
            seq += 1
            log.append((k, "accept", seq, 0, 1999 if k < 60 else -1999))
        r = M.run(sc2d(ticks_total=170), log)
        ws = [row[2] for row in r.rows2d]
        want = [min(k * dw, big) for k in range(61)]                     # speeding up, by dw, to W
        want += [max(big - (k - 60) * dw, 0) for k in range(61, 111)]   # slowing: by dw, never past 0
        want += [-(k - 110) * dw for k in range(111, 135)]              # the other way, from 0, by dw
        want += [min(-(24 - (k - 134)) * dw, 0) for k in range(135, 171)]   # lease out at 135: back to 0
        self.assertEqual(ws, want, "C8: the yaw rate differs from the rule at ticks %r" % [
            k for k in range(171) if ws[k] != want[k]][:5])
        self.assertEqual((ws[109] > 0, ws[110], ws[111]), (True, 0, -dw), "C8: the reversal does not stop at 0")
        self.assertEqual((r.rows[134][4], r.rows[135][4]), ("OK", "EXPIRED"), "C8: the lease did not run out at 135")
        person = dict(person_x_mm=1000, person_appear_tick=30)        # appears at the front centre at tick 30
        r = M.run(sc2d(ticks_total=50, **person), drive_log(50, v=0, w=2000))
        self.assertEqual((r.contact, r.rows2d[30][2] != 0), (30, True), "C8: no contact while turning at 30")
        self.assertEqual({row[2] for row in r.rows2d[31:]}, {0}, "C8: w is not 0 after the contact tick")
        self.assertEqual({row[1] for row in r.rows2d[30:]}, {r.rows2d[30][1]}, "C8: the heading moved after contact")

    def test_c9_a_turns_drift_computed(self):
        need(self, "C9", "Run", "KEYS2D")
        r = c9_run()
        self.assertEqual(len(r.rows2d), C9_TICKS + 1, "C9: %d rows" % len(r.rows2d))
        self.assertNotEqual(r.rows2d[-1][1], 0, "C9: the robot did not turn")
        c9_drift(r)                     # the value is information (info()), not asserted


if __name__ == "__main__":
    unittest.main()
