/*
 * T-16 host driver for the 2D plant in target/include/sim_core.h (docs/scenario-format.md, "The 2D plant (new in
 * v5)"), used by tests/host/test_sim_core2d.py. It sets the 2D inputs as fields of the core's structs (R356 item 2:
 * the scenario parser's rules do not change, so a 2D case's 2D values come from its own PLANT file), runs the core's
 * rules tick by tick with a fake wall clock (tick k at k x 10 ms), and prints what a test compares with
 * tests/host/sim_model.py. It holds no plant rule of its own; it never runs QNX code.
 *
 *   sim_core2d_host run SCENARIO PLANT ENTRIES [beam16]
 *       SCENARIO  a scenario file, read by sim_scenario_parse (unchanged rules)
 *       PLANT     key=value lines: form=1d|2d (default 1d), robot_start_y_mm, robot_heading_mdeg, person_y_mm,
 *                 person_radius_mm, yaw_accel_mrad_s2 (4000 when absent in the 2D form, D1.11's standard value),
 *                 goal=x1,y1,x2,y2 and obstacle=x1,y1,...,xn,yn (one line per obstacle, ids 1, 2, ... in order);
 *                 a value outside the section's ranges, or a polygon that is not strictly convex and
 *                 counter-clockwise, is refused (exit 2)
 *       ENTRIES   lines in tick order, each applied during its tick after that tick's rules (as sim_model.run):
 *                 "K open", "K close", "K accept SEQ V W" (V mm/s, W mrad/s; a v1 command is W = 0) and
 *                 "0 set THETA W DW" (tick 0 only: the state's heading, yaw rate and yaw step, as T-15's C1)
 *       beam16    run without the per-tick 2D records (sim_full_scan not called): the core's NULL path, which
 *                 computes beam 16 only (R357 item 2); prints the R lines only
 *     prints, per tick k: "R k x v cmd state range_true range_rep rep_tick rep_valid person contact" (the 1D record)
 *     and, unless beam16, "T k y theta mid w cmd_w goal t0,..,t32 r0,..,r32" (mid "-" at tick 0); per entry
 *     "E k op result" (OK, BUSY, NOWRITER, EXPIRED, SIZE, MAGIC, VERSION, VELOCITY, YAW, SEQ); per contact record, in
 *     record order, "C k id" (id "person" or the obstacle's number); "G k" (the goal's first tick, or none); last
 *     "X latch" (the first contact's tick, or none).
 *   sim_core2d_host trig FILE      each line THETA -> "THETA sin cos" (sim_sin_cos)
 *   sim_core2d_host meets FILE     each line "A B R H" -> 0 or 1 (sim_person_meets with L = 600000 um)
 *   sim_core2d_host scan FILE      each line "X Y THETA PX PY R PRESENT" -> "mask m0,..,m32": the footprint-meets mask
 *                                  and the 33 true ranges of the core's scan, for a person (no obstacle)
 *   sim_core2d_host fields FILE    the 2D fields of a parsed scenario file (all 0 for every file the parser takes)
 */
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sim_core.h"

#define ENTRY_MAX 200000u

static void die(const char *what)
{
    fprintf(stderr, "sim_core2d_host: %s\n", what);
    exit(2);
}

static char *slurp(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *buf;
    long n;

    if (f == NULL || fseek(f, 0, SEEK_END) != 0 || (n = ftell(f)) < 0 || fseek(f, 0, SEEK_SET) != 0) {
        die("cannot read a file");
    }
    buf = malloc((size_t)n + 1);
    if (buf == NULL || fread(buf, 1, (size_t)n, f) != (size_t)n) {
        die("cannot read a file");
    }
    fclose(f);
    buf[n] = '\0';
    *len = (size_t)n;
    return buf;
}

/* The next line of buf from *pos (without its newline), or NULL at the end. */
static char *next_line(char *buf, size_t len, size_t *pos)
{
    char *l;

    if (*pos >= len) {
        return NULL;
    }
    l = buf + *pos;
    while (*pos < len && buf[*pos] != '\n') {
        (*pos)++;
    }
    if (*pos < len) {
        buf[(*pos)++] = '\0';
    }
    return l;
}

/* A whole decimal integer in [lo, hi], or exit 2. */
static long long num(const char *s, long long lo, long long hi)
{
    char *end;
    long long v;

    errno = 0;
    v = strtoll(s, &end, 10);
    if (errno != 0 || end == s || *end != '\0' || v < lo || v > hi) {
        die("a number is malformed or out of range");
    }
    return v;
}

/* Split s at sep into at most max fields; returns the count. */
static int split(char *s, char sep, char **out, int max)
{
    int n = 0;

    out[n++] = s;
    for (char *p = s; *p != '\0'; p++) {
        if (*p == sep) {
            if (n == max) {
                die("too many fields");
            }
            *p = '\0';
            out[n++] = p + 1;
        }
    }
    return n;
}

/* Strictly convex and counter-clockwise: every other vertex strictly left of every edge. */
static int convex_ccw(const struct sim_obstacle *o)
{
    uint32_t n = o->n_vertices;

    for (uint32_t j = 0; j < n; j++) {
        uint32_t k = (j + 1) % n;
        int64_t ex = (int64_t)o->x_mm[k] - o->x_mm[j], ey = (int64_t)o->y_mm[k] - o->y_mm[j];

        for (uint32_t i = 0; i < n; i++) {
            if (i != j && i != k &&
                ex * ((int64_t)o->y_mm[i] - o->y_mm[j]) - ey * ((int64_t)o->x_mm[i] - o->x_mm[j]) <= 0) {
                return 0;
            }
        }
    }
    return 1;
}

static void read_plant(const char *path, struct sim_scenario *sc)
{
    size_t len, pos = 0;
    char *buf = slurp(path, &len), *l;
    int yaw_given = 0;

    while ((l = next_line(buf, len, &pos)) != NULL) {
        char *eq = strchr(l, '='), *f[2 * SIM_POLY_VERTICES_MAX + 1];
        int n;

        if (*l == '\0') {
            continue;
        }
        if (eq == NULL) {
            die("a PLANT line is not key=value");
        }
        *eq = '\0';
        if (strcmp(l, "form") == 0) {
            if (strcmp(eq + 1, "1d") != 0 && strcmp(eq + 1, "2d") != 0) {
                die("form is not 1d or 2d");
            }
            sc->plant_2d = strcmp(eq + 1, "2d") == 0;
        } else if (strcmp(l, "robot_start_y_mm") == 0) {
            sc->robot_start_y_mm = (uint32_t)num(eq + 1, 0, SIM_POS_MAX_MM);
        } else if (strcmp(l, "robot_heading_mdeg") == 0) {
            sc->robot_heading_mdeg = (uint32_t)num(eq + 1, 0, 359999);
        } else if (strcmp(l, "person_y_mm") == 0) {
            sc->person_y_mm = (uint32_t)num(eq + 1, 0, SIM_POS_MAX_MM);
        } else if (strcmp(l, "person_radius_mm") == 0) {
            sc->person_radius_mm = (uint32_t)num(eq + 1, 0, SIM_PERSON_RADIUS_MAX_MM);
        } else if (strcmp(l, "yaw_accel_mrad_s2") == 0) {
            sc->yaw_accel_mrad_s2 = (uint32_t)num(eq + 1, 100, 20000);
            yaw_given = 1;
        } else if (strcmp(l, "goal") == 0) {
            if (split(eq + 1, ',', f, 4) != 4) {
                die("goal is not x1,y1,x2,y2");
            }
            sc->goal_x1_mm = (uint32_t)num(f[0], 0, SIM_POS_MAX_MM);
            sc->goal_y1_mm = (uint32_t)num(f[1], 0, SIM_POS_MAX_MM);
            sc->goal_x2_mm = (uint32_t)num(f[2], 0, SIM_POS_MAX_MM);
            sc->goal_y2_mm = (uint32_t)num(f[3], 0, SIM_POS_MAX_MM);
            if (sc->goal_x1_mm >= sc->goal_x2_mm || sc->goal_y1_mm >= sc->goal_y2_mm) {
                die("goal needs x1 < x2 and y1 < y2");
            }
            sc->has_goal = 1;
        } else if (strcmp(l, "obstacle") == 0) {
            struct sim_obstacle *o;

            if (sc->n_obstacles >= SIM_OBSTACLES_MAX) {
                die("more than 16 obstacles");
            }
            n = split(eq + 1, ',', f, 2 * SIM_POLY_VERTICES_MAX);
            if (n % 2 != 0 || n < 6) {
                die("an obstacle needs 3 to 6 vertices");
            }
            o = &sc->obstacle[sc->n_obstacles];
            o->n_vertices = (uint32_t)(n / 2);
            for (int j = 0; j < n / 2; j++) {
                o->x_mm[j] = (uint32_t)num(f[2 * j], 0, SIM_POS_MAX_MM);
                o->y_mm[j] = (uint32_t)num(f[2 * j + 1], 0, SIM_POS_MAX_MM);
            }
            if (!convex_ccw(o)) {
                die("an obstacle is not strictly convex and counter-clockwise");
            }
            sc->n_obstacles++;
        } else {
            die("unknown PLANT key");
        }
    }
    if (sc->plant_2d && !yaw_given) {
        sc->yaw_accel_mrad_s2 = 4000;
    }
    free(buf);
}

static const char *reason_name(uint32_t r)
{
    switch (r) {
    case SIM_MOTOR_REASON_SIZE:
        return "SIZE";
    case SIM_MOTOR_REASON_MAGIC:
        return "MAGIC";
    case SIM_MOTOR_REASON_VERSION:
        return "VERSION";
    case SIM_MOTOR_REASON_VELOCITY:
        return "VELOCITY";
    case SIM_MOTOR_REASON_SEQ:
        return "SEQ";
    case SIM_MOTOR_REASON_EXPIRED:
        return "EXPIRED";
    case SIM_MOTOR_REASON_YAW:
        return "YAW";
    default:
        return "?";
    }
}

struct entry {
    uint64_t tick;
    int op;            /* 0 open, 1 close, 2 accept, 3 set */
    uint32_t seq;
    int32_t v;
    int32_t w;
    uint32_t theta;
    int64_t sw, sdw;
};

static struct entry entries[ENTRY_MAX];

static uint32_t read_entries(const char *path, uint32_t ticks_total)
{
    size_t len, pos = 0;
    char *buf = slurp(path, &len), *l;
    uint32_t n = 0;
    uint64_t last = 0;

    while ((l = next_line(buf, len, &pos)) != NULL) {
        char *f[6];
        int nf;
        struct entry *e;

        if (*l == '\0') {
            continue;
        }
        if (n >= ENTRY_MAX) {
            die("too many entries");
        }
        nf = split(l, ' ', f, 6);
        e = &entries[n];
        memset(e, 0, sizeof *e);
        e->tick = (uint64_t)num(f[0], 0, ticks_total);
        if (e->tick < last) {
            die("entries out of tick order");
        }
        last = e->tick;
        if (nf == 2 && strcmp(f[1], "open") == 0) {
            e->op = 0;
        } else if (nf == 2 && strcmp(f[1], "close") == 0) {
            e->op = 1;
        } else if (nf == 5 && strcmp(f[1], "accept") == 0) {
            e->op = 2;
            e->seq = (uint32_t)num(f[2], 0, UINT32_MAX);
            e->v = (int32_t)num(f[3], INT32_MIN, INT32_MAX);
            e->w = (int32_t)num(f[4], INT32_MIN, INT32_MAX);
        } else if (nf == 5 && strcmp(f[1], "set") == 0 && e->tick == 0) {
            e->op = 3;
            e->theta = (uint32_t)num(f[2], 0, UINT32_MAX);
            e->sw = num(f[3], -2000000000LL, 2000000000LL);
            e->sdw = num(f[4], 0, 2000000000LL);
        } else {
            die("an entry is malformed");
        }
        n++;
    }
    free(buf);
    return n;
}

static void apply(struct sim *s, const struct entry *e)
{
    const char *res = "OK";
    int r;

    switch (e->op) {
    case 0:
        r = sim_writer_can_open(s, 0);
        if (r == 0) {
            sim_rule_writer_opened(s);
        } else {
            res = "BUSY";
        }
        printf("E %" PRIu64 " open %s\n", e->tick, res);
        return;
    case 1:
        if (s->st.writer_connected) {
            sim_rule_writer_closed(s);
        } else {
            res = "NOWRITER";
        }
        printf("E %" PRIu64 " close %s\n", e->tick, res);
        return;
    case 2:
        if (!s->st.writer_connected) {
            res = "NOWRITER";
        } else {
            struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, e->seq, e->v };

            r = sim_rule_cmd_precheck(s, sizeof c);
            if (r == 0) {
                r = sim_rule_cmd_apply_yaw(s, &c, e->w);
            }
            if (r != 0) {
                res = reason_name(s->st.last_reject_reason);
            }
        }
        printf("E %" PRIu64 " accept %s\n", e->tick, res);
        return;
    default:
        s->theta = e->theta;
        s->w = e->sw;
        s->dw = e->sdw;
        printf("E %" PRIu64 " set OK\n", e->tick);
        return;
    }
}

static void print_ranges(const uint32_t *r)
{
    for (int i = 0; i < SIM_BEAMS; i++) {
        printf("%s%" PRIu32, i == 0 ? "" : ",", r[i]);
    }
}

static int cmd_run(int argc, char **argv)
{
    static struct sim s;
    struct sim_scenario sc;
    char err[160];
    size_t len;
    char *buf = slurp(argv[2], &len);
    int full = !(argc == 6 && strcmp(argv[5], "beam16") == 0);
    struct sim_tick_rec *rec;
    struct sim_tick2d_rec *rec2d;
    struct sim_trev *trev;
    struct sim_stall *stalls;
    uint32_t n, i = 0;

    if (argc != 5 && !(argc == 6 && !full)) {
        die("usage: run SCENARIO PLANT ENTRIES [beam16]");
    }
    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        fprintf(stderr, "sim_core2d_host: scenario refused: %s\n", err);
        return 2;
    }
    read_plant(argv[3], &sc);
    n = read_entries(argv[4], sc.ticks_total);
    rec = calloc((size_t)sc.ticks_total + 1, sizeof *rec);
    rec2d = calloc((size_t)sc.ticks_total + 1, sizeof *rec2d);
    trev = calloc(SIM_TREV_CAP, sizeof *trev);
    stalls = calloc(SIM_STALL_CAP, sizeof *stalls);
    if (rec == NULL || rec2d == NULL || trev == NULL || stalls == NULL) {
        die("out of memory");
    }
    sim_init(&s, &sc, SIM_MODE_LIVE, rec, trev, SIM_TREV_CAP, stalls, SIM_STALL_CAP, NULL, 0);
    if (full) {
        sim_full_scan(&s, rec2d);
    }
    sim_start(&s, 0);
    for (;;) {
        while (i < n && entries[i].tick == s.tick) {
            apply(&s, &entries[i++]);
        }
        if (s.tick >= sc.ticks_total) {
            break;
        }
        sim_tick(&s, (s.tick + 1) * SIM_TICK_NS);
    }
    if (i != n) {
        die("entries after the last tick");
    }
    for (uint64_t k = 0; k <= sc.ticks_total; k++) {
        const struct sim_tick_rec *r = &rec[k];

        printf("R %" PRIu64 " %" PRId64 " %" PRId64 " %" PRId32 " %s %" PRIu32 " %" PRIu32 " %" PRIu64 " %u %u %u\n",
               k, r->x_um, r->v_um_s, r->cmd_mm_s, sim_state_name(r->state), r->range_true_mm, r->range_rep_mm,
               r->rep_tick, (unsigned)r->rep_valid, (unsigned)r->person, (unsigned)r->contact);
        if (full) {
            const struct sim_tick2d_rec *t = &rec2d[k];

            printf("T %" PRIu64 " %" PRId64 " %" PRIu32 " ", k, t->y_um, t->theta);
            if (k == 0) {
                printf("-");
            } else {
                printf("%" PRIu32, t->mid);
            }
            printf(" %" PRId64 " %" PRId32 " %" PRIu32 " ", t->w, t->cmd_w_mrad_s, t->goal);
            print_ranges(t->true_mm);
            printf(" ");
            print_ranges(t->rep_mm);
            printf("\n");
        }
    }
    for (uint64_t k = 0; k <= sc.ticks_total; k++) {
        for (uint32_t id = 0; id <= sc.n_obstacles; id++) {
            if ((s.met >> id & 1u) && s.met_tick[id] == k) {
                if (id == 0) {
                    printf("C %" PRIu64 " person\n", k);
                } else {
                    printf("C %" PRIu64 " %" PRIu32 "\n", k, id);
                }
            }
        }
    }
    if (s.goal_reached) {
        printf("G %" PRIu64 "\n", s.goal_tick);
    } else {
        printf("G none\n");
    }
    if (s.contact) {
        printf("X %" PRIu64 "\n", s.contact_tick);
    } else {
        printf("X none\n");
    }
    free(buf);
    free(rec);
    free(rec2d);
    free(trev);
    free(stalls);
    return 0;
}

static int cmd_lines(const char *mode, const char *path)
{
    size_t len, pos = 0;
    char *buf = slurp(path, &len), *l;
    static struct sim s;

    while ((l = next_line(buf, len, &pos)) != NULL) {
        char *f[7];
        int nf;

        if (*l == '\0') {
            continue;
        }
        nf = split(l, ' ', f, 7);
        if (strcmp(mode, "trig") == 0 && nf == 1) {
            uint32_t th = (uint32_t)num(f[0], 0, UINT32_MAX);
            int64_t sn, cs;

            sim_sin_cos(th, &sn, &cs);
            printf("%" PRIu32 " %" PRId64 " %" PRId64 "\n", th, sn, cs);
        } else if (strcmp(mode, "meets") == 0 && nf == 4) {
            int64_t a = num(f[0], -4000000000LL, 4000000000LL), b = num(f[1], -4000000000LL, 4000000000LL);
            int64_t r = num(f[2], 0, 1000000), h = num(f[3], 0, 4000000000LL);

            printf("%d\n", sim_person_meets(a, b, r, (int64_t)SIM_ROBOT_LENGTH_MM * 1000, h));
        } else if (strcmp(mode, "scan") == 0 && nf == 7) {
            uint32_t mask, out[SIM_BEAMS];
            int present;

            memset(&s, 0, sizeof s);
            s.x_um = num(f[0], -1300000000LL, 1300000000LL);
            s.y_um = num(f[1], -1300000000LL, 1300000000LL);
            s.theta = (uint32_t)num(f[2], 0, UINT32_MAX);
            s.person_um = num(f[3], -1300000000LL, 1300000000LL);
            s.person_y_um = num(f[4], -1300000000LL, 1300000000LL);
            s.person_r_um = num(f[5], 0, 1000000);
            present = (int)num(f[6], 0, 1);
            mask = sim_meets_mask(&s, present);
            for (uint32_t i = 0; i < SIM_BEAMS; i++) {
                out[i] = sim_beam_range(&s, present, mask, i);
            }
            printf("%" PRIu32 " ", mask);
            print_ranges(out);
            printf("\n");
        } else {
            die("a line is malformed for this mode");
        }
    }
    free(buf);
    return 0;
}

static int cmd_fields(const char *path)
{
    struct sim_scenario sc;
    char err[160];
    size_t len;
    char *buf = slurp(path, &len);

    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        fprintf(stderr, "sim_core2d_host: scenario refused: %s\n", err);
        return 2;
    }
    printf("plant_2d=%" PRIu32 " robot_start_y_mm=%" PRIu32 " robot_heading_mdeg=%" PRIu32 " person_y_mm=%" PRIu32
           " person_radius_mm=%" PRIu32 " yaw_accel_mrad_s2=%" PRIu32 " n_obstacles=%" PRIu32 " has_goal=%" PRIu32
           " goal=%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 "\n", sc.plant_2d, sc.robot_start_y_mm,
           sc.robot_heading_mdeg, sc.person_y_mm, sc.person_radius_mm, sc.yaw_accel_mrad_s2, sc.n_obstacles,
           sc.has_goal, sc.goal_x1_mm, sc.goal_y1_mm, sc.goal_x2_mm, sc.goal_y2_mm);
    free(buf);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc >= 5 && strcmp(argv[1], "run") == 0) {
        return cmd_run(argc, argv);
    }
    if (argc == 3 && (strcmp(argv[1], "trig") == 0 || strcmp(argv[1], "meets") == 0 ||
                      strcmp(argv[1], "scan") == 0)) {
        return cmd_lines(argv[1], argv[2]);
    }
    if (argc == 3 && strcmp(argv[1], "fields") == 0) {
        return cmd_fields(argv[2]);
    }
    fprintf(stderr, "usage: sim_core2d_host run|trig|meets|scan|fields ...\n");
    return 2;
}
