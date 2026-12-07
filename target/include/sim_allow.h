/*
 * T-11b (R373, R374 items 8 and 11, 12; docs/scenario-format.md, "Allowance keys"; spec D6.2 (a), D6.3 (a), D7.3 (a),
 * OR14): the generator and the allowance schedule of an allowance file (struct sim_scenario's allow, seed, bounds and
 * overrides, sim_scenario.h). Integers only, no clock, no I/O: every value is a function of the file alone.
 *
 * The generator is SplitMix64 in unsigned 64-bit arithmetic (every sum and product mod 2^64). Stream 1 is the log
 * delays and stream 2 the lidar ages; a stream's i-th value (i from 1) is sim_mix(stream x 2^32 + seed + i x
 * SIM_GEN_GAMMA), SplitMix64's i-th output from the state stream x 2^32 + seed, and a value in lo .. hi is
 * lo + (x mod (hi - lo + 1)). Write n's delay and tick k's raw age take an override line first, then the bound when the
 * two bounds are equal (no draw), else the draw; the applied age L_k = min(raw, L_(k-1) + 1) is sim_core.h's
 * (sim_age_next), which keeps L_(k-1).
 */
#ifndef SIM_ALLOW_H
#define SIM_ALLOW_H

#include <stdint.h>

#include "sim_scenario.h"

#define SIM_GEN_GAMMA 0x9E3779B97F4A7C15ull    /* SplitMix64's step */
#define SIM_GEN_STREAM_LOG 1u                  /* stream 1: write n's delay, index n */
#define SIM_GEN_STREAM_AGE 2u                  /* stream 2: tick k's age, index k + 1 */

/* SplitMix64's mix of z. */
static inline uint64_t sim_mix(uint64_t z)
{
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}

/* SplitMix64's i-th output (i from 1) from state. */
static inline uint64_t sim_splitmix(uint64_t state, uint64_t i)
{
    return sim_mix(state + i * SIM_GEN_GAMMA);
}

/* A stream's i-th value drawn into lo .. hi (lo <= hi). */
static inline uint32_t sim_draw(uint32_t seed, uint32_t stream, uint64_t i, uint32_t lo, uint32_t hi)
{
    uint64_t x = sim_splitmix(((uint64_t)stream << 32) + seed, i);

    return lo + (uint32_t)(x % ((uint64_t)hi - lo + 1u));
}

/* Write n's delay d_n in ticks (n from 1: the n-th write the log accepts in the run). */
static inline uint32_t sim_log_delay(const struct sim_scenario *sc, uint64_t n)
{
    for (uint32_t j = 0; j < sc->n_log_over; j++) {
        if (sc->log_over_n[j] == n) {
            return sc->log_over_ticks[j];
        }
    }
    if (sc->log_delay_min == SIM_KEY_ABSENT) {   /* no log bounds: OR2, no write is delayed */
        return 0;
    }
    if (sc->log_delay_min == sc->log_delay_max) {
        return sc->log_delay_min;
    }
    return sim_draw(sc->seed, SIM_GEN_STREAM_LOG, n, sc->log_delay_min, sc->log_delay_max);
}

/* Tick k's raw age in ticks, before the monotone rule (an allowance file always holds both lidar bounds). */
static inline uint32_t sim_age_raw(const struct sim_scenario *sc, uint64_t k)
{
    for (uint32_t j = 0; j < sc->n_age_over; j++) {
        if (sc->age_over_tick[j] == k) {
            return sc->age_over_age[j];
        }
    }
    if (sc->lidar_age_min == sc->lidar_age_max) {
        return sc->lidar_age_min;
    }
    return sim_draw(sc->seed, SIM_GEN_STREAM_AGE, k + 1u, sc->lidar_age_min, sc->lidar_age_max);
}

/* The largest delay the file can give a write: the larger of log_delay_max (0 when absent) and the largest log_delay
 * override (F5's delay_max, R374 item 12; F5 is declared when it is at least 1). */
static inline uint32_t sim_delay_bound(const struct sim_scenario *sc)
{
    uint32_t b = sc->log_delay_max == SIM_KEY_ABSENT ? 0u : sc->log_delay_max;

    for (uint32_t j = 0; j < sc->n_log_over; j++) {
        b = sc->log_over_ticks[j] > b ? sc->log_over_ticks[j] : b;
    }
    return b;
}

/* The largest age the file can give a tick: the larger of lidar_age_max and the largest lidar_age override (the
 * version-3 status's age_max_ticks in an allowance run, spec D6.8 (d), R374 item 11). */
static inline uint32_t sim_age_bound(const struct sim_scenario *sc)
{
    uint32_t b = sc->lidar_age_max;

    for (uint32_t j = 0; j < sc->n_age_over; j++) {
        b = sc->age_over_age[j] > b ? sc->age_over_age[j] : b;
    }
    return b;
}

#endif
