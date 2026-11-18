#!/bin/sh
# Builds the controller (plain.c) and its unit tests (tests/unit_tests.c) with gcc, then runs the unit tests.
# The controller's main is renamed for the tests (-Dmain=controller_main), and the linker's --wrap gives its calls to
# the device and clock functions to the fakes in tests/unit_tests.c.
set -eu
cd "$(dirname "$0")"
mkdir -p out
CFLAGS="-std=gnu11 -O2 -Wall -Wextra -Werror -U_FORTIFY_SOURCE -Iinclude"
WRAP="-Wl,--wrap=open,--wrap=open64,--wrap=read,--wrap=write,--wrap=close,--wrap=clock_gettime,--wrap=clock_nanosleep,--wrap=nanosleep,--wrap=pthread_setschedparam,--wrap=pthread_create"
gcc $CFLAGS -Dmain=controller_main -c plain.c -o out/controller.o
gcc $CFLAGS -c tests/unit_tests.c -o out/unit_tests.o
gcc out/controller.o out/unit_tests.o -pthread $WRAP -o out/unit_tests
./out/unit_tests
