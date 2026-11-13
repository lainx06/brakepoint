/*
 * Host check of the device contract's wire layout (target/include/sim_motor.h, sim_lidar.h, and since contract
 * version 3 (T-03a) sim_ctl.h and sim_log.h). The
 * headers' _Static_asserts already fail the build on a size or offset change; this program also prints every
 * field's offset and size so tests/host/test_contract_doc.py can compare them with docs/device-contract.md.
 * Output lines: "<struct>.<field> <offset> <size>" and "sizeof <struct> <size>".
 */
#include <stddef.h>
#include <stdio.h>

#include "sim_ctl.h"
#include "sim_lidar.h"
#include "sim_log.h"
#include "sim_motor.h"

#define F(s, tag, f) printf("%s.%s %zu %zu\n", tag, #f, offsetof(struct s, f), sizeof(((struct s *)0)->f))

int main(void)
{
    F(sim_motor_cmd, "cmd", magic);
    F(sim_motor_cmd, "cmd", version);
    F(sim_motor_cmd, "cmd", seq);
    F(sim_motor_cmd, "cmd", velocity_mm_s);
    F(sim_motor_status, "status", struct_version);
    F(sim_motor_status, "status", commanded_velocity_mm_s);
    F(sim_motor_status, "status", last_accepted_seq);
    F(sim_motor_status, "status", state);
    F(sim_motor_status, "status", writer_connected);
    F(sim_motor_status, "status", last_reject_reason);
    F(sim_motor_status, "status", accepted);
    F(sim_motor_status, "status", rejected);
    F(sim_motor_status, "status", expired);
    F(sim_motor_status, "status", disconnected);
    F(sim_motor_status, "status", last_accept_ns);
    F(sim_motor_status, "status", last_state_change_ns);
    F(sim_motor_status, "status", tick);
    F(sim_motor_status, "status", last_accept_tick);
    F(sim_motor_status, "status", last_state_change_tick);
    F(sim_motor_status, "status", last_write_prio);
    F(sim_motor_status, "status", mode);
    F(sim_motor_event, "event", t_ns);
    F(sim_motor_event, "event", tick);
    F(sim_motor_event, "event", type);
    F(sim_motor_event, "event", seq);
    F(sim_motor_event, "event", velocity_mm_s);
    F(sim_motor_event, "event", reason);
    F(sim_motor_events, "events", total);
    F(sim_motor_events, "events", count);
    F(sim_motor_events, "events", struct_version);
    F(sim_motor_events, "events", ev);
    F(sim_lidar_reading, "lidar", magic);
    F(sim_lidar_reading, "lidar", version);
    F(sim_lidar_reading, "lidar", valid);
    F(sim_lidar_reading, "lidar", measured_tick);
    F(sim_lidar_reading, "lidar", range_mm);
    F(sim_lidar_reading, "lidar", reserved);
    F(sim_ctl_arm, "arm", magic);
    F(sim_ctl_arm, "arm", version);
    F(sim_ctl_arm, "arm", fault);
    F(sim_ctl_arm, "arm", at_tick);
    F(sim_ctl_arm, "arm", pgid);
    F(sim_ctl_arm, "arm", reserved);
    printf("sizeof cmd %zu\n", sizeof(struct sim_motor_cmd));
    printf("sizeof status %zu\n", sizeof(struct sim_motor_status));
    printf("sizeof event %zu\n", sizeof(struct sim_motor_event));
    printf("sizeof events %zu\n", sizeof(struct sim_motor_events));
    printf("sizeof lidar %zu\n", sizeof(struct sim_lidar_reading));
    printf("sizeof arm %zu\n", sizeof(struct sim_ctl_arm));
    printf("const log_max_bytes %u\n", SIM_LOG_MAX_BYTES);
    printf("const log_pending_max %u\n", SIM_LOG_PENDING_MAX);
    printf("const log_latency_max %u\n", SIM_LOG_LATENCY_MAX);
    return 0;
}
