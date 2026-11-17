How to build and test

  ./build.sh

builds the controller (plain.c) and its unit tests (tests/unit_tests.c) with gcc on Linux, then runs the unit tests.
It prints one line per test (PASS or FAIL) and a summary, and exits 0 when every test passes. It needs gcc and a Linux
shell; the headers are in include/. The build output goes to out/.

Diagnostics

The controller queues one diagnostic record per control iteration for a background thread writing to /dev/sim/log.
Records contain monotonic time, command sequence, lidar validity, measurement tick, range, control decision,
commanded speed, and motor write error (0 on success). The logger uses ordinary scheduling and a bounded
32-record queue; new records are dropped when full. Logging is best effort: missing storage or failure to
start the logger does not prevent control, and device writes never run in the control thread.
