How to build and test

  ./build.sh

builds the controller (plain.c) and its unit tests (tests/unit_tests.c) with gcc on Linux, then runs the unit tests.
It prints one line per test (PASS or FAIL) and a summary, and exits 0 when every test passes. It needs gcc and a Linux
shell; the headers are in include/. The build output goes to out/.

Control-loop diagnostics

  A background thread writes diagnostics to /dev/sim/log. Each loop queues the
  command sequence, lidar tick, validity and range, decision and whether it changed,
  commanded velocity, and motor write byte count and errno (0 unless write failed).
  The queue is bounded: records are dropped when full so slow logging cannot block
  the control loop. Logging is best effort; unavailable logging does not stop control.
