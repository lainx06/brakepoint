/*
 * /dev/sim/motor device contract, version 2 (T-02). The prose version, with the rules, is docs/device-contract.md;
 * the two must agree, and tests/host/contract_layout.c plus tests/host/test_contract_doc.py check the sizes, offsets
 * and constants below on the host.
 *
 * All multi-byte fields are little-endian (the target is x86_64; checked at compile time). Structs have no padding.
 * Version numbers count each struct's own layout (ruling R32 Q16): the command is unchanged since version 1; the
 * status and events replies are at layout version 2.
 *
 * Contract version 5 (T-11; spec D6.4 (a); docs/device-contract.md, the sections "new in v5") adds, for a contract-5
 * run only: the command version 2 (16 bytes, a yaw rate at 12), the status version 3 (152 bytes) and the events
 * version 3 (2576 bytes) with their two DCMDs, and the YAW reason with the yaw limit SIM_MOTOR_WMAX, both moved here
 * from sim_core.h with their text (R365 item 2, R357 item 3). Version 4's structs above are unchanged;
 * tests/host/contract_layout5.c and tests/host/test_contract_v5.py check the new ones against the document.
 */
#ifndef SIM_MOTOR_H
#define SIM_MOTOR_H

#include <stddef.h>
#include <stdint.h>

#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "the sim_motor contract is little-endian"
#endif

#define SIM_MOTOR_PATH "/dev/sim/motor"
#define SIM_MOTOR_MAGIC 0x4D53u          /* "SM" read as a little-endian uint16 */
#define SIM_MOTOR_VERSION 1u             /* the command's layout version (unchanged in contract version 2) */
#define SIM_MOTOR_STRUCT_VERSION 2u      /* status and events reply layout version */
#define SIM_MOTOR_VMAX_MM_S 2000         /* |velocity_mm_s| <= 2000 is accepted */
#define SIM_TICK_NS 10000000ULL          /* R31a: one simulation tick is nominally 10 ms of wall time */
#define SIM_MOTOR_LEASE_TICKS 10u        /* state OK and tick - accept_tick >= 10 -> EXPIRED */
#define SIM_MOTOR_EVENT_RING 64
#define SIM_MOTOR_VERSION2 2u            /* T-11: the command version 2's layout version (16 bytes, new in v5) */
#define SIM_MOTOR_STRUCT_VERSION3 3u     /* T-11: the status and events version 3 replies' layout version */
#define SIM_MOTOR_WMAX 2000              /* 2D form's yaw-rate limit, mrad/s (1D form's: 0; R357 item 3) */

/* The one command, written with write(fd, &cmd, sizeof cmd). 12 bytes. */
struct sim_motor_cmd {
    uint16_t magic;           /* SIM_MOTOR_MAGIC */
    uint16_t version;         /* SIM_MOTOR_VERSION */
    uint32_t seq;             /* strictly greater than the last accepted seq on this connection; first >= 1 */
    int32_t velocity_mm_s;    /* -2000 .. 2000 */
};

enum sim_motor_state {
    SIM_MOTOR_IDLE = 0,          /* R5: start state, and after a new writer opens; v = 0, no lease */
    SIM_MOTOR_OK = 1,            /* an accepted command holds the lease */
    SIM_MOTOR_EXPIRED = 2,       /* no accepted command for 10 ticks; latched until the writer closes (R6) */
    SIM_MOTOR_DISCONNECTED = 3   /* the writer closed or died; v = 0 */
};

enum sim_motor_reason {          /* why the last command was rejected */
    SIM_MOTOR_REASON_NONE = 0,
    SIM_MOTOR_REASON_SIZE = 1,       /* EMSGSIZE */
    SIM_MOTOR_REASON_MAGIC = 2,      /* EPROTO */
    SIM_MOTOR_REASON_VERSION = 3,    /* EPROTO */
    SIM_MOTOR_REASON_VELOCITY = 4,   /* EINVAL */
    SIM_MOTOR_REASON_SEQ = 5,        /* EINVAL */
    SIM_MOTOR_REASON_EXPIRED = 6,    /* ETIMEDOUT (R6) */
    SIM_MOTOR_REASON_YAW = 7         /* "Yaw": a command's yaw rate above the run's limit (R357 item 3); EINVAL */
};

enum sim_motor_event_type {
    SIM_MOTOR_EV_WRITER_OPEN = 1,    /* state -> IDLE */
    SIM_MOTOR_EV_ACCEPT = 2,
    SIM_MOTOR_EV_REJECT = 3,         /* reason set */
    SIM_MOTOR_EV_EXPIRED = 4,        /* state -> EXPIRED, v -> 0 */
    SIM_MOTOR_EV_DISCONNECTED = 5    /* state -> DISCONNECTED, v -> 0 */
};

enum sim_mode {
    SIM_MODE_LIVE = 0,               /* commands come from a live writer */
    SIM_MODE_REPLAY = 1              /* commands come from an accept log (simd --replay); live writers get EBUSY */
};

/*
 * DCMD_SIM_MOTOR_STATUS reply. 104 bytes. Times are CLOCK_MONOTONIC nanoseconds on the target; a time of 0 = never,
 * and the tick next to it is then 0 too. The first 72 bytes keep their version 1 offsets.
 */
struct sim_motor_status {
    uint32_t struct_version;          /* SIM_MOTOR_STRUCT_VERSION (2) */
    int32_t commanded_velocity_mm_s;
    uint32_t last_accepted_seq;
    uint32_t state;                   /* enum sim_motor_state */
    uint32_t writer_connected;        /* 0 or 1 */
    uint32_t last_reject_reason;      /* enum sim_motor_reason */
    uint64_t accepted;
    uint64_t rejected;
    uint64_t expired;
    uint64_t disconnected;
    uint64_t last_accept_ns;          /* 0 after a new writer's open (L3, ruling R32 Q1) */
    uint64_t last_state_change_ns;
    uint64_t tick;                    /* the current tick when the reply was made */
    uint64_t last_accept_tick;        /* the tick during which the last command was accepted (0 after an open) */
    uint64_t last_state_change_tick;
    uint32_t last_write_prio;         /* simd's running priority inside the last write's handler; 0 = no write */
    uint32_t mode;                    /* enum sim_mode */
};

/* One recorded event. 32 bytes. */
struct sim_motor_event {
    uint64_t t_ns;                    /* CLOCK_MONOTONIC */
    uint64_t tick;                    /* the tick during (or at the start of) which it happened */
    uint32_t type;                    /* enum sim_motor_event_type */
    uint32_t seq;                     /* ACCEPT: the command's; REJECT: the command's, or 0 if rejected before the
                                         payload was read (EXPIRED, SIZE; F5); else 0 */
    int32_t velocity_mm_s;            /* commanded velocity after the event */
    uint32_t reason;                  /* enum sim_motor_reason (REJECT), else 0 */
};

/* DCMD_SIM_MOTOR_EVENTS reply (R4). 2064 bytes. ev[0 .. count-1] are the newest `count` events, oldest first.
 * total counts every event since simd started; total > count means older events were overwritten. */
struct sim_motor_events {
    uint64_t total;
    uint32_t count;
    uint32_t struct_version;          /* SIM_MOTOR_STRUCT_VERSION (2); was reserved (0) in version 1 */
    struct sim_motor_event ev[SIM_MOTOR_EVENT_RING];
};

_Static_assert(sizeof(struct sim_motor_cmd) == 12, "cmd is 12 bytes");
_Static_assert(offsetof(struct sim_motor_cmd, magic) == 0, "magic at 0");
_Static_assert(offsetof(struct sim_motor_cmd, version) == 2, "version at 2");
_Static_assert(offsetof(struct sim_motor_cmd, seq) == 4, "seq at 4");
_Static_assert(offsetof(struct sim_motor_cmd, velocity_mm_s) == 8, "velocity at 8");
_Static_assert(sizeof(struct sim_motor_status) == 104, "status is 104 bytes");
_Static_assert(offsetof(struct sim_motor_status, accepted) == 24, "counters start at 24");
_Static_assert(offsetof(struct sim_motor_status, last_state_change_ns) == 64, "v1 last field at 64");
_Static_assert(offsetof(struct sim_motor_status, tick) == 72, "v2 fields start at 72");
_Static_assert(offsetof(struct sim_motor_status, mode) == 100, "last field at 100");
_Static_assert(sizeof(struct sim_motor_event) == 32, "event is 32 bytes");
_Static_assert(offsetof(struct sim_motor_event, type) == 16, "type at 16");
_Static_assert(sizeof(struct sim_motor_events) == 16 + 32 * SIM_MOTOR_EVENT_RING, "events reply is 2064 bytes");

/* T-11, contract version 5 (new in v5): the command version 2, written with write(fd, &cmd, sizeof cmd) in a
 * contract-5 run. 16 bytes: version 1's four fields at their offsets, then the yaw rate. */
struct sim_motor_cmd2 {
    uint16_t magic;           /* SIM_MOTOR_MAGIC */
    uint16_t version;         /* SIM_MOTOR_VERSION2 */
    uint32_t seq;             /* as in version 1 */
    int32_t velocity_mm_s;    /* -2000 .. 2000 */
    int32_t yaw_rate_mrad_s;  /* mrad/s, counter-clockwise positive; |w| <= the run's limit (SIM_MOTOR_WMAX or 0) */
};

/* T-11: DCMD_SIM_MOTOR_STATUS3 reply. 152 bytes. Bytes 0-103 are struct sim_motor_status's fields at their offsets
 * (each repeated by name, so each offset is checked), with struct_version 3; then the 2D fields and the limits. */
struct sim_motor_status3 {
    uint32_t struct_version;          /* SIM_MOTOR_STRUCT_VERSION3 (3) */
    int32_t commanded_velocity_mm_s;
    uint32_t last_accepted_seq;
    uint32_t state;                   /* enum sim_motor_state */
    uint32_t writer_connected;        /* 0 or 1 */
    uint32_t last_reject_reason;      /* enum sim_motor_reason */
    uint64_t accepted;
    uint64_t rejected;
    uint64_t expired;
    uint64_t disconnected;
    uint64_t last_accept_ns;
    uint64_t last_state_change_ns;
    uint64_t tick;
    uint64_t last_accept_tick;
    uint64_t last_state_change_tick;
    uint32_t last_write_prio;
    uint32_t mode;                    /* enum sim_mode */
    int32_t cmd_w_mrad_s;             /* the commanded yaw rate after the tick's lease check */
    int32_t w;                        /* the plant's yaw rate, binary-angle units per second (TRACE's w) */
    uint32_t heading;                 /* the plant's heading, a binary angle (2^32 units per turn, counter-clockwise) */
    uint32_t plant;                   /* 0 the 1D form, 1 the 2D form */
    int64_t y_um;                     /* the front centre's y (TRACE's y_um) */
    int32_t wmax_mrad_s;              /* the run's yaw limit: SIM_MOTOR_WMAX in the 2D form, 0 in the 1D form */
    uint32_t accel_mm_s2;             /* the scenario's */
    uint32_t brake_mm_s2;             /* the scenario's */
    uint32_t age_max_ticks;           /* the largest age (tick - measured_tick) a valid reading can have in the run */
    uint32_t yaw_accel_mrad_s2;       /* the scenario's; 0 in the 1D form (R366 item 9) */
    uint32_t reserved;                /* 0 */
};

/* T-11: one recorded event, version 3. 40 bytes: version 2's six fields at their offsets, then the yaw rate. */
struct sim_motor_event3 {
    uint64_t t_ns;
    uint64_t tick;
    uint32_t type;                    /* enum sim_motor_event_type */
    uint32_t seq;
    int32_t velocity_mm_s;            /* commanded velocity after the event */
    uint32_t reason;                  /* enum sim_motor_reason (REJECT), else 0 */
    int32_t yaw_rate_mrad_s;          /* commanded yaw rate after the event (an ACCEPT's: the command's; 0 for v1) */
    uint32_t reserved;                /* 0 */
};

/* T-11: DCMD_SIM_MOTOR_EVENTS3 reply. 2576 bytes: version 2's header, struct_version 3, then 64 version-3 events of
 * the same ring as version 2's (the newest `count`, oldest first). */
struct sim_motor_events3 {
    uint64_t total;
    uint32_t count;
    uint32_t struct_version;          /* SIM_MOTOR_STRUCT_VERSION3 (3) */
    struct sim_motor_event3 ev[SIM_MOTOR_EVENT_RING];
};

_Static_assert(sizeof(struct sim_motor_cmd2) == 16, "cmd2 is 16 bytes");
_Static_assert(offsetof(struct sim_motor_cmd2, magic) == 0, "cmd2 magic at 0");
_Static_assert(offsetof(struct sim_motor_cmd2, version) == 2, "cmd2 version at 2");
_Static_assert(offsetof(struct sim_motor_cmd2, seq) == 4, "cmd2 seq at 4");
_Static_assert(offsetof(struct sim_motor_cmd2, velocity_mm_s) == 8, "cmd2 velocity at 8");
_Static_assert(offsetof(struct sim_motor_cmd2, yaw_rate_mrad_s) == 12, "cmd2 yaw rate at 12");
#define SIM_STATUS3_SAME(f) \
    _Static_assert(offsetof(struct sim_motor_status3, f) == offsetof(struct sim_motor_status, f), "status3 " #f)
SIM_STATUS3_SAME(struct_version);
SIM_STATUS3_SAME(commanded_velocity_mm_s);
SIM_STATUS3_SAME(last_accepted_seq);
SIM_STATUS3_SAME(state);
SIM_STATUS3_SAME(writer_connected);
SIM_STATUS3_SAME(last_reject_reason);
SIM_STATUS3_SAME(accepted);
SIM_STATUS3_SAME(rejected);
SIM_STATUS3_SAME(expired);
SIM_STATUS3_SAME(disconnected);
SIM_STATUS3_SAME(last_accept_ns);
SIM_STATUS3_SAME(last_state_change_ns);
SIM_STATUS3_SAME(tick);
SIM_STATUS3_SAME(last_accept_tick);
SIM_STATUS3_SAME(last_state_change_tick);
SIM_STATUS3_SAME(last_write_prio);
SIM_STATUS3_SAME(mode);
#undef SIM_STATUS3_SAME
_Static_assert(offsetof(struct sim_motor_status3, cmd_w_mrad_s) == 104, "status3 cmd_w at 104");
_Static_assert(offsetof(struct sim_motor_status3, w) == 108, "status3 w at 108");
_Static_assert(offsetof(struct sim_motor_status3, heading) == 112, "status3 heading at 112");
_Static_assert(offsetof(struct sim_motor_status3, plant) == 116, "status3 plant at 116");
_Static_assert(offsetof(struct sim_motor_status3, y_um) == 120, "status3 y_um at 120");
_Static_assert(offsetof(struct sim_motor_status3, wmax_mrad_s) == 128, "status3 wmax at 128");
_Static_assert(offsetof(struct sim_motor_status3, accel_mm_s2) == 132, "status3 accel at 132");
_Static_assert(offsetof(struct sim_motor_status3, brake_mm_s2) == 136, "status3 brake at 136");
_Static_assert(offsetof(struct sim_motor_status3, age_max_ticks) == 140, "status3 age_max_ticks at 140");
_Static_assert(offsetof(struct sim_motor_status3, yaw_accel_mrad_s2) == 144, "status3 yaw_accel at 144");
_Static_assert(offsetof(struct sim_motor_status3, reserved) == 148, "status3 reserved at 148");
_Static_assert(sizeof(struct sim_motor_status3) == 152, "status3 is 152 bytes");
_Static_assert(sizeof(struct sim_motor_event3) == 40, "event3 is 40 bytes");
_Static_assert(offsetof(struct sim_motor_event3, type) == 16, "event3 type at 16");
_Static_assert(offsetof(struct sim_motor_event3, reason) == 28, "event3 reason at 28");
_Static_assert(offsetof(struct sim_motor_event3, yaw_rate_mrad_s) == 32, "event3 yaw rate at 32");
_Static_assert(offsetof(struct sim_motor_event3, reserved) == 36, "event3 reserved at 36");
_Static_assert(offsetof(struct sim_motor_events3, ev) == 16, "events3 ev at 16");
_Static_assert(sizeof(struct sim_motor_events3) == 16 + 40 * SIM_MOTOR_EVENT_RING, "events3 reply is 2576 bytes");

#if defined(__QNX__)   /* QNX 8.0 Manifests page marks __QNXNTO__ deprecated in favour of __QNX__ (T-03a scope 8) */
#include <devctl.h>
/* Both are read-only (data flows from simd to the caller) and work on any open fd, read-only or writer. */
#define DCMD_SIM_MOTOR_STATUS __DIOF(_DCMD_MISC, 0x01, struct sim_motor_status)
#define DCMD_SIM_MOTOR_EVENTS __DIOF(_DCMD_MISC, 0x02, struct sim_motor_events)
/* T-11 (new in v5): answered in a contract-5 run only; a contract-4 run answers ENOTTY, as for any unknown devctl. */
#define DCMD_SIM_MOTOR_STATUS3 __DIOF(_DCMD_MISC, 0x03, struct sim_motor_status3)
#define DCMD_SIM_MOTOR_EVENTS3 __DIOF(_DCMD_MISC, 0x04, struct sim_motor_events3)
#endif

#endif /* SIM_MOTOR_H */
