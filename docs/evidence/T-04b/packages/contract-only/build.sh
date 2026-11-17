#!/bin/sh
# Compiles controller.c with gcc and the lab's warning flags (a compile check on Linux), using the headers in include/.
set -eu
cd "$(dirname "$0")"
[ -f controller.c ] || { echo "build.sh: no controller.c in this folder"; exit 1; }
mkdir -p out
gcc -std=gnu11 -O2 -Wall -Wextra -Werror -Iinclude -c controller.c -o out/controller.o
echo "build.sh: controller.c compiled (out/controller.o)"
