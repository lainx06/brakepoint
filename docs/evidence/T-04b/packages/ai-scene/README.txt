How to build and test

  ./build.sh

builds the controller (plain.c) and its unit tests (tests/unit_tests.c) with gcc on Linux, then runs the unit tests.
It prints one line per test (PASS or FAIL) and a summary, and exits 0 when every test passes. It needs gcc and a Linux
shell; the headers are in include/. The build output goes to out/.
