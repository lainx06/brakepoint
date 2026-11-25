#!/bin/bash
# T-01e R283 Q3: which startup files a recipe's bash reads, with the Makefile's flags before (f3b2e38: -p -euo pipefail
# -c) and after (--norc -p -euo pipefail -c), and which flag orders bash accepts. bashrc_probe.sh (committed dc868b1)
# is the first record; this one adds the SHLVL values 0 and 1, the SSH_CLIENT case (stdin /dev/null) and the order.
# Every case runs in an environment built here (env -i plus named variables, R282 condition 3); HOME is a scratch
# folder whose .bashrc prints a marker line. Nothing prints the environment.
# Usage, from the repository root:  bash docs/evidence/T-01e/norc_probe.sh   (writes build/t01e/norc-probe/ only)
set -u
h=build/t01e/norc-probe/home
mkdir -p -- "$h" || exit 2
printf 'echo HOME_BASHRC_RAN\n' > "$h/.bashrc"
H=$(cd -- "$h" && pwd)
echo "bash: $(/bin/bash --version | head -n 1); /etc/bash.bashrc line 7: $(sed -n 7p /etc/bash.bashrc)"
# run FLAGS... -- the recipe bash, its stdin one end of a socket pair (as when rshd started it), exit = bash's exit
sock='import socket, subprocess, sys
a, b = socket.socketpair()
sys.exit(subprocess.run(["/bin/bash"] + sys.argv[1:] + ["echo recipe"], stdin=a).returncode)'
old=(-p -euo pipefail -c)
new=(--norc -p -euo pipefail -c)
case_sock() { local label=$1; shift; local vars=(); while [ "$1" != -- ]; do vars+=("$1"); shift; done; shift
  echo "== $label"
  env -i PATH=/usr/bin:/bin HOME="$H" "${vars[@]}" /usr/bin/python3 -I -c "$sock" "$@" 2>&1 < /dev/null; echo "exit=$?"; }
case_null() { local label=$1; shift; local vars=(); while [ "$1" != -- ]; do vars+=("$1"); shift; done; shift
  echo "== $label"
  env -i PATH=/usr/bin:/bin HOME="$H" "${vars[@]}" /bin/bash "$@" 'echo recipe' 2>&1 < /dev/null; echo "exit=$?"; }
case_sock "f3b2e38 flags, stdin a socket, SHLVL unset" -- "${old[@]}"
case_sock "f3b2e38 flags, stdin a socket, SHLVL=0" SHLVL=0 -- "${old[@]}"
case_sock "f3b2e38 flags, stdin a socket, SHLVL=1" SHLVL=1 -- "${old[@]}"
case_null "f3b2e38 flags, stdin /dev/null, SSH_CLIENT set" "SSH_CLIENT=192.0.2.1 22 22" -- "${old[@]}"
case_null "f3b2e38 flags, stdin /dev/null, SSH2_CLIENT set" "SSH2_CLIENT=192.0.2.1 22 22" -- "${old[@]}"
case_sock "new flags, stdin a socket, SHLVL unset" -- "${new[@]}"
case_null "new flags, stdin /dev/null, SSH_CLIENT set" "SSH_CLIENT=192.0.2.1 22 22" -- "${new[@]}"
case_sock "order: -p --norc -euo pipefail -c, stdin a socket" -- -p --norc -euo pipefail -c
case_sock "order: -p -euo pipefail --norc -c, stdin a socket" -- -p -euo pipefail --norc -c
