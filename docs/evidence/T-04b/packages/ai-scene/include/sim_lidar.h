/*
 * /dev/sim/lidar device contract (contract version 2, T-02; docs/device-contract.md). tests/host/contract_layout.c
 * and tests/host/test_contract_doc.py check the layout and constants below against the doc.
 *
 * read() returns one struct sim_lidar_reading: the reading reported during the current tick, which is the
 * measurement taken lidar_latency_ticks ticks earlier (docs/scenario-format.md). Little-endian, no padding.
 */
#ifndef SIM_LIDAR_H
#define SIM_LIDAR_H

#include <stddef.h>
#include <stdint.h>

#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "the sim_lidar contract is little-endian"
#endif

#define SIM_LIDAR_PATH "/dev/sim/lidar"
#define SIM_LIDAR_MAGIC 0x4C53u          /* "SL" read as a little-endian uint16 */
#define SIM_LIDAR_VERSION 1u             /* the reading's layout version */
#define SIM_LIDAR_MAX_MM 10000u          /* range when no person is ahead */

/* One reading. 24 bytes. An invalid reading (before tick lidar_latency_ticks) has valid 0, measured_tick 0 and
 * range_mm SIM_LIDAR_MAX_MM (ruling R33h, replacing R32 Q4's 0); a reader must check `valid`. A valid range is the
 * distance to the person rounded up to whole millimetres, so 0 means only "inside the robot's footprint". */
struct sim_lidar_reading {
    uint16_t magic;           /* SIM_LIDAR_MAGIC */
    uint16_t version;         /* SIM_LIDAR_VERSION */
    uint32_t valid;           /* 1 = a measurement, 0 = none yet */
    uint64_t measured_tick;   /* the tick the measurement was taken at */
    uint32_t range_mm;        /* 0 .. SIM_LIDAR_MAX_MM */
    uint32_t reserved;        /* 0 */
};

_Static_assert(sizeof(struct sim_lidar_reading) == 24, "lidar reading is 24 bytes");
_Static_assert(offsetof(struct sim_lidar_reading, valid) == 4, "valid at 4");
_Static_assert(offsetof(struct sim_lidar_reading, measured_tick) == 8, "measured_tick at 8");
_Static_assert(offsetof(struct sim_lidar_reading, range_mm) == 16, "range_mm at 16");
_Static_assert(offsetof(struct sim_lidar_reading, reserved) == 20, "reserved at 20");

#endif /* SIM_LIDAR_H */
