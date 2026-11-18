/*
 * /dev/sim/motor device contract, version 2 (T-02). The prose version, with the rules, is docs/device-contract.md;
 * the two must agree, and tests/host/contract_layout.c plus tests/host/test_contract_doc.py check the sizes, offsets
 * and constants below on the host.
 *
 * All multi-byte fields are little-endian (the target is x86_64; checked at compile time). Structs have no padding.
 * Version numbers count each struct's own layout (ruling R32 Q16): the command is unchanged since version 1; the
 * status and events replies are at layout version 2.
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
    SIM_MOTOR_REASON_EXPIRED = 6     /* ETIMEDOUT (R6) */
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

#if defined(__QNX__)   /* QNX 8.0 Manifests page marks __QNXNTO__ deprecated in favour of __QNX__ (T-03a scope 8) */
#include <devctl.h>
/* Both are read-only (data flows from simd to the caller) and work on any open fd, read-only or writer. */
#define DCMD_SIM_MOTOR_STATUS __DIOF(_DCMD_MISC, 0x01, struct sim_motor_status)
#define DCMD_SIM_MOTOR_EVENTS __DIOF(_DCMD_MISC, 0x02, struct sim_motor_events)
#endif

#endif /* SIM_MOTOR_H */
