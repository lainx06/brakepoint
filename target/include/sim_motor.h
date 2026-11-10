/*
 * /dev/sim/motor device contract (T-01). The prose version, with the rules, is docs/device-contract.md; the two must
 * agree, and tests/host/contract_layout.c checks the sizes and offsets below on the host.
 *
 * All multi-byte fields are little-endian (the target is x86_64; checked at compile time). Structs have no padding.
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
#define SIM_MOTOR_VERSION 1u
#define SIM_MOTOR_VMAX_MM_S 2000         /* |velocity_mm_s| <= 2000 is accepted */
#define SIM_MOTOR_LEASE_NS 100000000ULL  /* 100 ms without an accepted command -> EXPIRED */
#define SIM_MOTOR_EXPIRY_CHECK_NS 5000000ULL   /* R10: the motor checks the lease every 5 ms */
#define SIM_MOTOR_EVENT_RING 64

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
    SIM_MOTOR_EXPIRED = 2,       /* no accepted command for 100 ms; latched until the writer closes (R6) */
    SIM_MOTOR_DISCONNECTED = 3   /* the writer closed or died; v = 0 */
};

enum sim_motor_reason {          /* why the last command was rejected */
    SIM_MOTOR_REASON_NONE = 0,
    SIM_MOTOR_REASON_SIZE = 1,       /* EMSGSIZE */
    SIM_MOTOR_REASON_MAGIC = 2,      /* EPROTO */
    SIM_MOTOR_REASON_VERSION = 3,    /* EPROTO */
    SIM_MOTOR_REASON_VELOCITY = 4,   /* EINVAL */
    SIM_MOTOR_REASON_SEQ = 5,        /* EINVAL */
    SIM_MOTOR_REASON_EXPIRED = 6     /* ETIMEDOUT (R6) */
};

enum sim_motor_event_type {
    SIM_MOTOR_EV_WRITER_OPEN = 1,    /* state -> IDLE */
    SIM_MOTOR_EV_ACCEPT = 2,
    SIM_MOTOR_EV_REJECT = 3,         /* reason set */
    SIM_MOTOR_EV_EXPIRED = 4,        /* state -> EXPIRED, v -> 0 */
    SIM_MOTOR_EV_DISCONNECTED = 5    /* state -> DISCONNECTED, v -> 0 */
};

/* DCMD_SIM_MOTOR_STATUS reply. 72 bytes. Times are CLOCK_MONOTONIC nanoseconds on the target; 0 = never. */
struct sim_motor_status {
    uint32_t struct_version;          /* 1 */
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
};

/* One recorded event. 24 bytes. */
struct sim_motor_event {
    uint64_t t_ns;                    /* CLOCK_MONOTONIC */
    uint32_t type;                    /* enum sim_motor_event_type */
    uint32_t seq;                     /* the command's seq (ACCEPT, REJECT), else 0 */
    int32_t velocity_mm_s;            /* commanded velocity after the event */
    uint32_t reason;                  /* enum sim_motor_reason (REJECT), else 0 */
};

/* DCMD_SIM_MOTOR_EVENTS reply (R4). 1552 bytes. ev[0 .. count-1] are the newest `count` events, oldest first.
 * total counts every event since the motor started; total > count means older events were overwritten. */
struct sim_motor_events {
    uint64_t total;
    uint32_t count;
    uint32_t reserved;
    struct sim_motor_event ev[SIM_MOTOR_EVENT_RING];
};

_Static_assert(sizeof(struct sim_motor_cmd) == 12, "cmd is 12 bytes");
_Static_assert(offsetof(struct sim_motor_cmd, magic) == 0, "magic at 0");
_Static_assert(offsetof(struct sim_motor_cmd, version) == 2, "version at 2");
_Static_assert(offsetof(struct sim_motor_cmd, seq) == 4, "seq at 4");
_Static_assert(offsetof(struct sim_motor_cmd, velocity_mm_s) == 8, "velocity at 8");
_Static_assert(sizeof(struct sim_motor_status) == 72, "status is 72 bytes");
_Static_assert(offsetof(struct sim_motor_status, accepted) == 24, "counters start at 24");
_Static_assert(offsetof(struct sim_motor_status, last_state_change_ns) == 64, "last field at 64");
_Static_assert(sizeof(struct sim_motor_event) == 24, "event is 24 bytes");
_Static_assert(sizeof(struct sim_motor_events) == 16 + 24 * SIM_MOTOR_EVENT_RING, "events reply is 1552 bytes");

#if defined(__QNXNTO__)
#include <devctl.h>
/* Both are read-only (data flows from the motor to the caller) and work on any open fd, read-only or writer. */
#define DCMD_SIM_MOTOR_STATUS __DIOF(_DCMD_MISC, 0x01, struct sim_motor_status)
#define DCMD_SIM_MOTOR_EVENTS __DIOF(_DCMD_MISC, 0x02, struct sim_motor_events)
#endif

#endif /* SIM_MOTOR_H */
