/*
 * /dev/sim/scan device contract (contract version 5, T-11; spec D6.5 (a), D1.3 (b); docs/device-contract.md, "Scan:
 * `/dev/sim/scan`", new in v5). tests/host/contract_layout5.c and tests/host/test_contract_v5.py check the layout and
 * constants below against the document.
 *
 * Attached only in a contract-5 run of the 2D form (R366 item 2). read() returns one struct sim_scan_reading: the scan
 * reported during the current tick, taken lidar_latency_ticks ticks earlier (docs/scenario-format.md, "The scan").
 * Beam i's bearing from the heading is SIM_SCAN_BEARING0 + i x SIM_SCAN_STEP, binary-angle units (2^32 per turn,
 * counter-clockwise); beam 16 is bearing 0 and equals /dev/sim/lidar's reading of the same tick. Little-endian, no
 * padding.
 */
#ifndef SIM_SCAN_H
#define SIM_SCAN_H

#include <stddef.h>
#include <stdint.h>

#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "the sim_scan contract is little-endian"
#endif

#define SIM_SCAN_PATH "/dev/sim/scan"
#define SIM_SCAN_MAGIC 0x5353u           /* "SS" read as a little-endian uint16 (R366 item 10) */
#define SIM_SCAN_VERSION 1u              /* the reading's layout version */
#define SIM_SCAN_BEAMS 33u               /* beams 0 .. 32 */
#define SIM_SCAN_BEARING0 (-536870912)   /* beam 0's bearing: -16 x 2^25, 45 degrees right of the heading */
#define SIM_SCAN_STEP 33554432           /* 2^25, a 128th of a turn, counter-clockwise between beams */
#define SIM_SCAN_MAX_MM 10000u           /* a beam's range when nothing is within 10 m (as SIM_LIDAR_MAX_MM) */

/* One scan. 160 bytes. An invalid scan (before tick lidar_latency_ticks) has valid 0, measured_tick 0 and every range
 * SIM_SCAN_MAX_MM; a reader must check `valid`. */
struct sim_scan_reading {
    uint16_t magic;                   /* SIM_SCAN_MAGIC */
    uint16_t version;                 /* SIM_SCAN_VERSION */
    uint32_t valid;                   /* 1 = a measurement, 0 = none yet */
    uint64_t measured_tick;           /* the tick the scan was taken at; 0 when valid is 0 */
    uint16_t beams;                   /* SIM_SCAN_BEAMS */
    uint16_t reserved;                /* 0 */
    int32_t bearing0;                 /* SIM_SCAN_BEARING0 */
    int32_t step;                     /* SIM_SCAN_STEP */
    uint32_t range_mm[SIM_SCAN_BEAMS];  /* beam i's range, 0 .. SIM_SCAN_MAX_MM */
};

_Static_assert(sizeof(struct sim_scan_reading) == 160, "scan reading is 160 bytes");
_Static_assert(offsetof(struct sim_scan_reading, version) == 2, "version at 2");
_Static_assert(offsetof(struct sim_scan_reading, valid) == 4, "valid at 4");
_Static_assert(offsetof(struct sim_scan_reading, measured_tick) == 8, "measured_tick at 8");
_Static_assert(offsetof(struct sim_scan_reading, beams) == 16, "beams at 16");
_Static_assert(offsetof(struct sim_scan_reading, reserved) == 18, "reserved at 18");
_Static_assert(offsetof(struct sim_scan_reading, bearing0) == 20, "bearing0 at 20");
_Static_assert(offsetof(struct sim_scan_reading, step) == 24, "step at 24");
_Static_assert(offsetof(struct sim_scan_reading, range_mm) == 28, "range_mm at 28");
_Static_assert(SIM_SCAN_BEARING0 == -16 * SIM_SCAN_STEP, "beam 16 is bearing 0");

#endif /* SIM_SCAN_H */
