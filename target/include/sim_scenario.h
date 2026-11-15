/*
 * Scenario file parser for simd (T-02). The format and every rule are in docs/scenario-format.md; ruling R32 Q3:
 * every key is required, so nothing is filled in silently, except log_latency_ticks (T-03a, rulings R47 and R50 Q3):
 * absent means 0, and its value is always printed in the SCENARIO line. Portable C (no QNX calls): tests/host/sim_host.c compiles
 * it on the host, and tests/host/test_sim_core.py checks each refusal rule.
 */
#ifndef SIM_SCENARIO_H
#define SIM_SCENARIO_H

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "sim_lidar.h"
#include "sim_log.h"
#include "sim_motor.h"

#define SIM_ROBOT_LENGTH_MM 600            /* constant, not a key */
#define SIM_TICKS_MAX 60000u
#define SIM_POS_MAX_MM 100000u
#define SIM_LATENCY_MAX_TICKS 50u
#define SIM_LIMIT_MIN_MM_S2 10u
#define SIM_LIMIT_MAX_MM_S2 20000u
#define SIM_SCENARIO_MAX_BYTES 4096u
#define SIM_LINE_MAX 120u
#define SIM_APPEAR_NONE UINT32_MAX         /* person_appear_tick=none */
#define SIM_F4_NONE UINT32_MAX             /* f4_at_tick=none (T-03b): no F4 declared */
#define SIM_NAME_MAX 32u

struct sim_scenario {
    char name[SIM_NAME_MAX + 1];
    uint32_t ticks_total;
    uint32_t robot_start_mm;
    uint32_t person_x_mm;
    uint32_t person_appear_tick;           /* SIM_APPEAR_NONE = none */
    uint32_t lidar_latency_ticks;
    uint32_t accel_mm_s2;
    uint32_t brake_mm_s2;
    uint32_t log_latency_ticks;            /* T-03a: optional, 0 when absent (R47) */
    uint32_t f4_at_tick;                   /* T-03b: optional, SIM_F4_NONE when absent; the tick F4 is declared at */
};

/* Decimal "0" or [1-9][0-9]* in s[0 .. n), at most max. Returns 1 and sets *out, or 0. */
static inline int sim_parse_uint(const char *s, size_t n, uint64_t max, uint64_t *out)
{
    uint64_t v = 0;

    if (n == 0 || n > 10 || (s[0] == '0' && n > 1)) {
        return 0;
    }
    for (size_t i = 0; i < n; i++) {
        if (s[i] < '0' || s[i] > '9') {
            return 0;
        }
        v = v * 10u + (uint64_t)(s[i] - '0');
    }
    if (v > max) {
        return 0;
    }
    *out = v;
    return 1;
}

enum sim_key {
    SIM_K_NAME, SIM_K_TICKS, SIM_K_START, SIM_K_PERSON_X, SIM_K_APPEAR, SIM_K_LATENCY, SIM_K_ACCEL, SIM_K_BRAKE,
    SIM_K_LOG_LATENCY, SIM_K_F4, SIM_K_COUNT
};

static const char *const sim_key_names[SIM_K_COUNT] = {
    "name", "ticks_total", "robot_start_mm", "person_x_mm", "person_appear_tick", "lidar_latency_ticks",
    "accel_mm_s2", "brake_mm_s2", "log_latency_ticks", "f4_at_tick"
};

/*
 * Parse buf[0 .. len). Returns 0 and fills *sc; otherwise returns 1 and writes the reason (with the line number when
 * there is one) to err.
 */
static inline int sim_scenario_parse(const char *buf, size_t len, struct sim_scenario *sc, char *err, size_t errlen)
{
    unsigned line_of[SIM_K_COUNT] = { 0 };
    size_t pos = 0;
    unsigned line = 0;

    memset(sc, 0, sizeof *sc);
    sc->f4_at_tick = SIM_F4_NONE;   /* T-03b: default none; the SIM_K_F4 case sets it when the key is present */
    if (len == 0) {
        snprintf(err, errlen, "the file is empty");
        return 1;
    }
    if (len > SIM_SCENARIO_MAX_BYTES) {
        snprintf(err, errlen, "the file is over %u bytes", SIM_SCENARIO_MAX_BYTES);
        return 1;
    }
    if (buf[len - 1] != '\n') {
        snprintf(err, errlen, "the last line does not end with \\n");
        return 1;
    }
    while (pos < len) {
        size_t end = pos;

        line++;
        while (buf[end] != '\n') {   /* ends: the last byte is '\n' (checked above) */
            unsigned char c = (unsigned char)buf[end];

            if (c == '\r') {
                snprintf(err, errlen, "line %u: carriage return (\\r)", line);
                return 1;
            }
            if (c < 0x20 || c > 0x7e) {
                snprintf(err, errlen, "line %u: byte 0x%02x is not printable ASCII", line, c);
                return 1;
            }
            end++;
        }
        size_t n = end - pos;
        const char *l = buf + pos;

        pos = end + 1;
        if (n > SIM_LINE_MAX) {
            snprintf(err, errlen, "line %u: longer than %u characters", line, SIM_LINE_MAX);
            return 1;
        }
        if (n == 0 || l[0] == '#') {   /* empty line or comment */
            continue;
        }
        if (memchr(l, ' ', n) != NULL) {
            snprintf(err, errlen, "line %u: a space (none allowed outside comments)", line);
            return 1;
        }
        const char *eqp = (const char *)memchr(l, '=', n);

        if (eqp == NULL) {
            snprintf(err, errlen, "line %u: not key=value", line);
            return 1;
        }
        size_t klen = (size_t)(eqp - l);
        const char *val = eqp + 1;
        size_t vlen = n - klen - 1;
        int k = -1;

        for (int i = 0; i < SIM_K_COUNT; i++) {
            if (strlen(sim_key_names[i]) == klen && memcmp(sim_key_names[i], l, klen) == 0) {
                k = i;
            }
        }
        if (k < 0) {
            snprintf(err, errlen, "line %u: unknown key '%.*s'", line, (int)(klen < 40 ? klen : 40), l);
            return 1;
        }
        if (line_of[k] != 0) {
            snprintf(err, errlen, "line %u: duplicate key '%s' (first on line %u)", line, sim_key_names[k],
                     line_of[k]);
            return 1;
        }
        line_of[k] = line;
        uint64_t v = 0;
        int ok = 0;

        switch (k) {
        case SIM_K_NAME:
            ok = vlen >= 1 && vlen <= SIM_NAME_MAX;
            for (size_t i = 0; ok && i < vlen; i++) {
                char c = val[i];

                ok = (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '-';
            }
            if (ok) {
                memcpy(sc->name, val, vlen);
                sc->name[vlen] = '\0';
            }
            break;
        case SIM_K_TICKS:
            ok = sim_parse_uint(val, vlen, SIM_TICKS_MAX, &v) && v >= 1;
            sc->ticks_total = (uint32_t)v;
            break;
        case SIM_K_START:
            ok = sim_parse_uint(val, vlen, SIM_POS_MAX_MM, &v);
            sc->robot_start_mm = (uint32_t)v;
            break;
        case SIM_K_PERSON_X:
            ok = sim_parse_uint(val, vlen, SIM_POS_MAX_MM, &v);
            sc->person_x_mm = (uint32_t)v;
            break;
        case SIM_K_APPEAR:
            if (vlen == 4 && memcmp(val, "none", 4) == 0) {
                ok = 1;
                sc->person_appear_tick = SIM_APPEAR_NONE;
            } else {
                ok = sim_parse_uint(val, vlen, SIM_TICKS_MAX, &v);
                sc->person_appear_tick = (uint32_t)v;
            }
            break;
        case SIM_K_LATENCY:
            ok = sim_parse_uint(val, vlen, SIM_LATENCY_MAX_TICKS, &v);
            sc->lidar_latency_ticks = (uint32_t)v;
            break;
        case SIM_K_ACCEL:
        case SIM_K_BRAKE:
            ok = sim_parse_uint(val, vlen, SIM_LIMIT_MAX_MM_S2, &v) && v >= SIM_LIMIT_MIN_MM_S2 && v % 10u == 0;
            if (k == SIM_K_ACCEL) {
                sc->accel_mm_s2 = (uint32_t)v;
            } else {
                sc->brake_mm_s2 = (uint32_t)v;
            }
            break;
        case SIM_K_LOG_LATENCY:
            ok = sim_parse_uint(val, vlen, SIM_LOG_LATENCY_MAX, &v);
            sc->log_latency_ticks = (uint32_t)v;
            break;
        case SIM_K_F4:
            if (vlen == 4 && memcmp(val, "none", 4) == 0) {
                ok = 1;
                sc->f4_at_tick = SIM_F4_NONE;
            } else {
                ok = sim_parse_uint(val, vlen, SIM_TICKS_MAX, &v) && v >= 1;
                sc->f4_at_tick = (uint32_t)v;
            }
            break;
        default:
            break;
        }
        if (!ok) {
            snprintf(err, errlen, "line %u: %s='%.*s' is malformed or out of range (see docs/scenario-format.md)",
                     line, sim_key_names[k], (int)(vlen < 40 ? vlen : 40), val);
            return 1;
        }
    }
    for (int i = 0; i < SIM_K_COUNT; i++) {
        if (line_of[i] == 0 && i != SIM_K_LOG_LATENCY && i != SIM_K_F4) {   /* the two optional keys: none when absent */
            snprintf(err, errlen, "missing key '%s' (every key but log_latency_ticks and f4_at_tick is required)",
                     sim_key_names[i]);
            return 1;
        }
    }
    if (sc->person_appear_tick != SIM_APPEAR_NONE && sc->person_appear_tick > sc->ticks_total) {
        snprintf(err, errlen, "line %u: person_appear_tick=%u is after ticks_total=%u", line_of[SIM_K_APPEAR],
                 sc->person_appear_tick, sc->ticks_total);
        return 1;
    }
    if (sc->f4_at_tick != SIM_F4_NONE && sc->f4_at_tick >= sc->ticks_total) {   /* F4 is injected during the run */
        snprintf(err, errlen, "line %u: f4_at_tick=%u is not before ticks_total=%u", line_of[SIM_K_F4],
                 sc->f4_at_tick, sc->ticks_total);
        return 1;
    }
    return 0;
}

/* The keys as parsed, then the constants, in the SCENARIO line's order (docs/trace-format.md). */
static inline void sim_scenario_format(const struct sim_scenario *sc, char *out, size_t n)
{
    char appear[16];
    char f4[16];

    if (sc->person_appear_tick == SIM_APPEAR_NONE) {
        snprintf(appear, sizeof appear, "none");
    } else {
        snprintf(appear, sizeof appear, "%u", sc->person_appear_tick);
    }
    if (sc->f4_at_tick == SIM_F4_NONE) {   /* T-03b: always printed, so the value used is never silent (as R47 for log) */
        snprintf(f4, sizeof f4, "none");
    } else {
        snprintf(f4, sizeof f4, "%u", sc->f4_at_tick);
    }
    snprintf(out, n,
             "name=%s ticks_total=%u robot_start_mm=%u person_x_mm=%u person_appear_tick=%s lidar_latency_ticks=%u "
             "accel_mm_s2=%u brake_mm_s2=%u log_latency_ticks=%u f4_at_tick=%s robot_length_mm=%d vmax_mm_s=%d "
             "lidar_max_mm=%u tick_ns=%llu lease_ticks=%u",
             sc->name, sc->ticks_total, sc->robot_start_mm, sc->person_x_mm, appear, sc->lidar_latency_ticks,
             sc->accel_mm_s2, sc->brake_mm_s2, sc->log_latency_ticks, f4, SIM_ROBOT_LENGTH_MM, SIM_MOTOR_VMAX_MM_S,
             SIM_LIDAR_MAX_MM, (unsigned long long)SIM_TICK_NS, SIM_MOTOR_LEASE_TICKS);
}

#endif /* SIM_SCENARIO_H */
