/*
 * Host check of contract version 5's new wire layouts (T-11, spec D6.4 (a), D6.5 (a); docs/device-contract.md, the
 * sections "new in v5"): the motor's command version 2, status version 3 and events version 3
 * (target/include/sim_motor.h) and the scan reading (target/include/sim_scan.h). The headers' _Static_asserts fail
 * the build on a size or offset change; this program also prints every field's offset and size so
 * tests/host/test_contract_v5.py can compare them with the document. tests/host/contract_layout.c (version 4's
 * structs) is unchanged. Output lines: "<struct>.<field> <offset> <size>", "sizeof <struct> <size>" and
 * "const <name> <value>".
 */
#include <stddef.h>
#include <stdio.h>

#include "sim_motor.h"
#include "sim_scan.h"

#define F(s, tag, f) printf("%s.%s %zu %zu\n", tag, #f, offsetof(struct s, f), sizeof(((struct s *)0)->f))

int main(void)
{
    F(sim_motor_cmd2, "cmd2", magic);
    F(sim_motor_cmd2, "cmd2", version);
    F(sim_motor_cmd2, "cmd2", seq);
    F(sim_motor_cmd2, "cmd2", velocity_mm_s);
    F(sim_motor_cmd2, "cmd2", yaw_rate_mrad_s);
    F(sim_motor_status3, "status3", struct_version);
    F(sim_motor_status3, "status3", commanded_velocity_mm_s);
    F(sim_motor_status3, "status3", last_accepted_seq);
    F(sim_motor_status3, "status3", state);
    F(sim_motor_status3, "status3", writer_connected);
    F(sim_motor_status3, "status3", last_reject_reason);
    F(sim_motor_status3, "status3", accepted);
    F(sim_motor_status3, "status3", rejected);
    F(sim_motor_status3, "status3", expired);
    F(sim_motor_status3, "status3", disconnected);
    F(sim_motor_status3, "status3", last_accept_ns);
    F(sim_motor_status3, "status3", last_state_change_ns);
    F(sim_motor_status3, "status3", tick);
    F(sim_motor_status3, "status3", last_accept_tick);
    F(sim_motor_status3, "status3", last_state_change_tick);
    F(sim_motor_status3, "status3", last_write_prio);
    F(sim_motor_status3, "status3", mode);
    F(sim_motor_status3, "status3", cmd_w_mrad_s);
    F(sim_motor_status3, "status3", w);
    F(sim_motor_status3, "status3", heading);
    F(sim_motor_status3, "status3", plant);
    F(sim_motor_status3, "status3", y_um);
    F(sim_motor_status3, "status3", wmax_mrad_s);
    F(sim_motor_status3, "status3", accel_mm_s2);
    F(sim_motor_status3, "status3", brake_mm_s2);
    F(sim_motor_status3, "status3", age_max_ticks);
    F(sim_motor_status3, "status3", yaw_accel_mrad_s2);
    F(sim_motor_status3, "status3", reserved);
    F(sim_motor_event3, "event3", t_ns);
    F(sim_motor_event3, "event3", tick);
    F(sim_motor_event3, "event3", type);
    F(sim_motor_event3, "event3", seq);
    F(sim_motor_event3, "event3", velocity_mm_s);
    F(sim_motor_event3, "event3", reason);
    F(sim_motor_event3, "event3", yaw_rate_mrad_s);
    F(sim_motor_event3, "event3", reserved);
    F(sim_motor_events3, "events3", total);
    F(sim_motor_events3, "events3", count);
    F(sim_motor_events3, "events3", struct_version);
    F(sim_motor_events3, "events3", ev);
    F(sim_scan_reading, "scan", magic);
    F(sim_scan_reading, "scan", version);
    F(sim_scan_reading, "scan", valid);
    F(sim_scan_reading, "scan", measured_tick);
    F(sim_scan_reading, "scan", beams);
    F(sim_scan_reading, "scan", reserved);
    F(sim_scan_reading, "scan", bearing0);
    F(sim_scan_reading, "scan", step);
    F(sim_scan_reading, "scan", range_mm);
    printf("sizeof cmd2 %zu\n", sizeof(struct sim_motor_cmd2));
    printf("sizeof status3 %zu\n", sizeof(struct sim_motor_status3));
    printf("sizeof event3 %zu\n", sizeof(struct sim_motor_event3));
    printf("sizeof events3 %zu\n", sizeof(struct sim_motor_events3));
    printf("sizeof scan %zu\n", sizeof(struct sim_scan_reading));
    printf("const SIM_MOTOR_VERSION2 %u\n", (unsigned)SIM_MOTOR_VERSION2);
    printf("const SIM_MOTOR_STRUCT_VERSION3 %u\n", (unsigned)SIM_MOTOR_STRUCT_VERSION3);
    printf("const SIM_MOTOR_WMAX %d\n", (int)SIM_MOTOR_WMAX);
    printf("const SIM_MOTOR_REASON_YAW %d\n", (int)SIM_MOTOR_REASON_YAW);
    printf("const SIM_SCAN_MAGIC %u\n", (unsigned)SIM_SCAN_MAGIC);
    printf("const SIM_SCAN_VERSION %u\n", (unsigned)SIM_SCAN_VERSION);
    printf("const SIM_SCAN_BEAMS %u\n", (unsigned)SIM_SCAN_BEAMS);
    printf("const SIM_SCAN_BEARING0 %ld\n", (long)SIM_SCAN_BEARING0);
    printf("const SIM_SCAN_STEP %ld\n", (long)SIM_SCAN_STEP);
    return 0;
}
