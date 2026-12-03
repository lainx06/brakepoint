/*
 * /dev/sim/ctl device contract (contract version 3, T-03a; docs/device-contract.md, "Control"). tests/host/contract_layout.c
 * and tests/host/test_contract_doc.py check the layout and constants below against the doc.
 *
 * The runner's fault arm (ruling R50, amending R48): faults F2 and F3 are armed by the runner and delivered by simd at
 * the stated tick. The runner opens this device before it starts the controller (the first open with write access
 * wins for the life of simd) and writes one struct sim_ctl_arm; at the start of tick at_tick simd sends SIGKILL (F2)
 * or SIGSTOP (F3) to the process group pgid and records a FAULT line. Little-endian, no padding.
 * T-07b (R328 item 3; docs/device-contract.md, "Faults new in v5"): fault 8 (F8) is a SIGKILL as F2's, accepted
 * only for the scenario's declared F8 at its f8_at_tick, so HAM restarts the controller; the layout is unchanged.
 */
#ifndef SIM_CTL_H
#define SIM_CTL_H

#include <stddef.h>
#include <stdint.h>

#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "the sim_ctl contract is little-endian"
#endif

#define SIM_CTL_PATH "/dev/sim/ctl"
#define SIM_CTL_MAGIC 0x4353u            /* "SC" read as a little-endian uint16 */
#define SIM_CTL_VERSION 1u               /* the arm command's layout version */

enum sim_fault {
    SIM_FAULT_F2 = 2,                    /* controller crash: SIGKILL to the controller's process group */
    SIM_FAULT_F3 = 3,                    /* controller freeze: SIGSTOP to the group, never resumed */
    SIM_FAULT_F8 = 8                     /* T-07b: controller killed for HAM to restart: SIGKILL to the group */
};

/* The arm command, written with write(fd, &arm, sizeof arm). 24 bytes. */
struct sim_ctl_arm {
    uint16_t magic;           /* SIM_CTL_MAGIC */
    uint16_t version;         /* SIM_CTL_VERSION */
    uint32_t fault;           /* enum sim_fault */
    uint64_t at_tick;         /* the tick at whose start simd sends the signal: current tick < at_tick < ticks_total */
    int32_t pgid;             /* the controller's process group (> 1, not simd's own) */
    uint32_t reserved;        /* 0 */
};

_Static_assert(sizeof(struct sim_ctl_arm) == 24, "arm is 24 bytes");
_Static_assert(offsetof(struct sim_ctl_arm, fault) == 4, "fault at 4");
_Static_assert(offsetof(struct sim_ctl_arm, at_tick) == 8, "at_tick at 8");
_Static_assert(offsetof(struct sim_ctl_arm, pgid) == 16, "pgid at 16");
_Static_assert(offsetof(struct sim_ctl_arm, reserved) == 20, "reserved at 20");

#endif /* SIM_CTL_H */
