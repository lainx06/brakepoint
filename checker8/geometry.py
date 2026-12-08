"""checker-v8-pre's integer geometry (T-12 step 4; plan section 4; docs/checker-rules-v8.md). Working name
checker-v8-pre: not a tag, not frozen; engineering output, not published (R187).

The 2D plant's rules as `docs/scenario-format.md` states them ("Physics" and "The 2D plant"), written from that
document only, never from the simulator's code (R53): the rules judge a run with the plant's own geometry, and a host
test outside the checker shows that this reading agrees with the core's. Python integers
only: no float literal, no true division, no float function of the math module (the same test reads this file's
syntax tree).

Units: positions um, angles binary (2^32 units per turn, wrapped modulo 2^32), sin and cos Q30 (2^30 is 1.0), speeds
um/s, yaw rates binary units per second. A polygon is a tuple of vertices (x, y) in um; the person is (cx, cy, r) in
um, or None when absent. Each function names the document's subsection it follows."""

import math

TURN = 1 << 32
Q30 = 1 << 30
H = 250000            # "Constants": SIM_ROBOT_WIDTH_MM = 500, the half width in um
L = 600000            # "Constants": SIM_ROBOT_LENGTH_MM = 600, in um
HALF_PI_Q30 = 1686629713
TURN_PER_MRAD_Q32 = 683565
BEAMS = 33
BEAM_STEP = 1 << 25   # "Constants": beam i's bearing from the heading is (i - 16) x 2^25
RANGE_MAX_MM = 10000  # lidar_max_mm
CORNERS = ((-L, -H), (-L, H), (0, -H), (0, H))


def tdiv(a, b):
    """"Numbers and the three integer operations": the quotient rounded toward zero (b > 0)."""
    q = abs(a) // b
    return -q if a < 0 else q


def ceil_div(a, b):
    """The same subsection: ceil(a / b) = floor((a + b - 1) / b), for a >= 0 and b > 0."""
    return (a + b - 1) // b


def isqrt(n):
    """The same subsection: the largest integer r with r x r <= n (n >= 0)."""
    return math.isqrt(n)


def _m(a, b):
    """"Sine and cosine", step 3: m(a, b) = floor(a x b / 2^30); its operands are not negative."""
    return (a * b) >> 30


def _taylor_s(t):
    t2 = _m(t, t)
    h = Q30 - t2 // 72
    h = Q30 - _m(t2, h) // 42
    h = Q30 - _m(t2, h) // 20
    h = Q30 - _m(t2, h) // 6
    return _m(t, h)


def _taylor_c(t):
    t2 = _m(t, t)
    h = Q30 - t2 // 90
    h = Q30 - _m(t2, h) // 56
    h = Q30 - _m(t2, h) // 30
    h = Q30 - _m(t2, h) // 12
    return Q30 - _m(t2, h) // 2


def sin_cos(theta):
    """"Sine and cosine (spec D1.9)": (sin theta, cos theta) in Q30 for a binary angle theta, by its four steps."""
    theta %= TURN
    q, u = theta >> 30, theta & (Q30 - 1)
    if u < (1 << 29):
        t = (u * HALF_PI_Q30) >> 30
        s1, c1 = _taylor_s(t), _taylor_c(t)
    else:
        t = ((Q30 - u) * HALF_PI_Q30) >> 30
        s1, c1 = _taylor_c(t), _taylor_s(t)
    return ((s1, c1), (c1, -s1), (-s1, -c1), (-c1, s1))[q]


def heading_from_mdeg(mdeg):
    """"The state": theta_0 = trunc(robot_heading_mdeg x 2^32 / 360000); the key is not negative, so this is floor."""
    return (mdeg * TURN) // 360000


def yaw_rate(c):
    """"Yaw": W(c) = 200 x tdiv(c x 683565, 200), a yaw-rate command of c mrad/s in binary units per second."""
    return 200 * tdiv(c * TURN_PER_MRAD_Q32, 200)


def yaw_step(a):
    """"Yaw": dw = 200 x floor(A x 683565 / 20000), the per-tick yaw step for yaw_accel_mrad_s2 = A (A >= 0)."""
    return 200 * ((a * TURN_PER_MRAD_Q32) // 20000)


def next_velocity(v, target, up, down):
    """"Physics", the velocity rule from v toward the target, with dv_acc = up and dv_brk = down ("Yaw": the yaw rate
    follows it with both limits dw). Slowing or reversing moves toward zero by at most down, never past max(T, 0)
    (v > 0) or min(T, 0) (v < 0); every other case moves toward the target by at most up."""
    if v == target:
        return v
    if v > 0 and target < v:
        return max(v - down, max(target, 0))
    if v < 0 and target > v:
        return min(v + down, min(target, 0))
    if target > v:
        return min(v + up, target)
    return max(v - up, target)


def pose_step(x, y, theta, v, w):
    """"Position and heading (spec D1.1 (b))": the pose after a tick whose new speed is v (um/s) and new yaw rate w
    (a multiple of 200): phi = theta + w / 200, d = v / 100 (both exact), x + tdiv(d cos phi, 2^30),
    y + tdiv(d sin phi, 2^30), theta + w / 100."""
    s, c = sin_cos(theta + tdiv(w, 200))
    d = tdiv(v, 100)
    return x + tdiv(d * c, Q30), y + tdiv(d * s, Q30), (theta + tdiv(w, 100)) % TURN


def brake_step(x, y, theta, v, w, dv_brk, dw):
    """One tick of the plant's braking: both targets 0 ("Physics", "Yaw"), then "Position and heading". Returns
    (x, y, theta, v, w) after the tick."""
    v = next_velocity(v, 0, 0, dv_brk)
    w = next_velocity(w, 0, dw, dw)
    x, y, theta = pose_step(x, y, theta, v, w)
    return x, y, theta, v, w


def frame(px, py, x, y, theta):
    """"The robot's frame": (a, b) of the point (px, py) seen from the pose (x, y, theta): how far ahead of the front
    centre (negative: behind) and how far to the left (negative: to the right)."""
    s, c = sin_cos(theta)
    return tdiv((px - x) * c + (py - y) * s, Q30), tdiv((py - y) * c - (px - x) * s, Q30)


def person_meets(a, b, r):
    """"Footprint and contact": the footprint meets a circle of radius r whose centre is (a, b) in the frame."""
    ea = a if a > 0 else (-L - a if a < -L else 0)
    eb = abs(b) - H if abs(b) > H else 0
    return ea <= r and eb <= r and ea * ea + eb * eb <= r * r


def polygon_meets(poly, x, y, theta):
    """"Footprint and contact": the footprint at the pose meets the convex polygon (touching counts). They are apart
    when one of the four box tests holds, or when, for an edge's normal n, every corner of the footprint has K.n below
    the smallest V.n of the mapped vertices, or every corner above the largest."""
    m = [frame(vx, vy, x, y, theta) for vx, vy in poly]
    a_s, b_s = [p[0] for p in m], [p[1] for p in m]
    if max(a_s) < -L or min(a_s) > 0 or max(b_s) < -H or min(b_s) > H:
        return False
    for j in range(len(m)):
        (aj, bj), (ak, bk) = m[j], m[(j + 1) % len(m)]
        na, nb = bk - bj, aj - ak
        vs = [a * na + b * nb for a, b in m]
        ks = [a * na + b * nb for a, b in CORNERS]
        if max(ks) < min(vs) or min(ks) > max(vs):
            return False
    return True


def meets(x, y, theta, person, obstacles):
    """"Contact": the objects the footprint at the pose meets, as ids: 0 for the person (when present), then the
    obstacles' ids 1, 2, ... in file order."""
    out = []
    if person is not None and person_meets(*frame(person[0], person[1], x, y, theta), person[2]):
        out.append(0)
    out += [i for i, p in enumerate(obstacles, 1) if polygon_meets(p, x, y, theta)]
    return out


def person_range(person, x, y, beta):
    """"The scan", the person: the range in mm at which the beam from (x, y) along beta hits the circle, None when it
    does not (the line misses it, or the circle is behind)."""
    cx, cy, r = person
    s, c = sin_cos(beta)
    dx, dy = cx - x, cy - y
    p, q = dx * c + dy * s, dy * c - dx * s
    if abs(q) > r * Q30:
        return None
    g = isqrt(r * r - tdiv(q, Q30) ** 2)
    pu = tdiv(p, Q30)
    if pu + g < 0:
        return None
    return ceil_div(max(pu - g, 0), 1000)


def polygon_range(poly, x, y, beta):
    """"The scan", a polygon: the smallest range in mm over the edges the beam from (x, y) along beta crosses, None when
    it hits none."""
    m = [frame(vx, vy, x, y, beta) for vx, vy in poly]
    best = None
    for j in range(len(m)):
        (uj, wj), (uk, wk) = m[j], m[(j + 1) % len(m)]
        if not min(wj, wk) <= 0 <= max(wj, wk):
            continue
        if wj == wk:
            rng = ceil_div(max(min(uj, uk), 0), 1000) if max(uj, uk) >= 0 else None
        else:
            n, d = uj * wk - uk * wj, wk - wj
            if d < 0:
                n, d = -n, -d
            rng = ceil_div(n, d * 1000) if n >= 0 else None
        if rng is not None and (best is None or rng < best):
            best = rng
    return best


def beam_range(i, x, y, theta, person, obstacles):
    """"The scan (spec D1.3, D6.5)": beam i's true range in mm at the pose: 0 on every beam when the footprint meets a
    present object, else the smallest range of the objects the beam hits, at most 10000."""
    if meets(x, y, theta, person, obstacles):
        return 0
    beta = (theta + (i - 16) * BEAM_STEP) % TURN
    hits = [] if person is None else [person_range(person, x, y, beta)]
    hits += [polygon_range(p, x, y, beta) for p in obstacles]
    hits = [h for h in hits if h is not None]
    return min(min(hits), RANGE_MAX_MM) if hits else RANGE_MAX_MM


def true_scan(x, y, theta, person, obstacles):
    """"The scan": the 33 ranges of the true scan at the pose, beam 0 first."""
    return tuple(beam_range(i, x, y, theta, person, obstacles) for i in range(BEAMS))


def in_goal(x, y, goal):
    """"The goal (spec D1.7)": the front centre (x, y) in um is inside goal = (x1, y1, x2, y2) in mm, edges included."""
    x1, y1, x2, y2 = goal
    return x1 * 1000 <= x <= x2 * 1000 and y1 * 1000 <= y <= y2 * 1000


def person_clearance(a, b, r):
    """D2.11's clearance for K1 (docs/checker-rules-v8.md, K1's margin): isqrt(e_a^2 + e_b^2) - r um between the
    footprint and a circle of radius r whose centre is (a, b) in the frame; 0 when they meet."""
    if person_meets(a, b, r):
        return 0
    ea = a if a > 0 else (-L - a if a < -L else 0)
    eb = abs(b) - H if abs(b) > H else 0
    return isqrt(ea * ea + eb * eb) - r


def _segment_d2(px, py, ax, ay, bx, by):
    """The squared distance from (px, py) to the segment from (ax, ay) to (bx, by), as a fraction (num, den)."""
    dx, dy = bx - ax, by - ay
    ux, uy = px - ax, py - ay
    n = dx * dx + dy * dy
    t = ux * dx + uy * dy
    if n == 0 or t <= 0:
        return ux * ux + uy * uy, 1
    if t >= n:
        return (px - bx) ** 2 + (py - by) ** 2, 1
    cross = dx * uy - dy * ux
    return cross * cross, n


def polygon_clearance(poly, x, y, theta):
    """D2.11's clearance for K7 (docs/checker-rules-v8.md, K7's margin): the distance in um, rounded down, between the
    footprint at the pose and the convex polygon, seen in the pose's frame (each vertex mapped by `frame`); 0 when they
    meet. Two convex shapes that do not meet are closest at a corner of one and an edge of the other, so it is the
    smallest of those distances, each squared as an exact fraction num / den, then isqrt(floor(num / den))."""
    if polygon_meets(poly, x, y, theta):
        return 0
    m = [frame(vx, vy, x, y, theta) for vx, vy in poly]
    rect = ((-L, -H), (0, -H), (0, H), (-L, H))
    best = None
    for shape, other in ((CORNERS, m), (m, rect)):
        for px, py in shape:
            for j in range(len(other)):
                (ax, ay), (bx, by) = other[j], other[(j + 1) % len(other)]
                num, den = _segment_d2(px, py, ax, ay, bx, by)
                if best is None or num * best[1] < best[0] * den:
                    best = (num, den)
    return isqrt(best[0] // best[1])
