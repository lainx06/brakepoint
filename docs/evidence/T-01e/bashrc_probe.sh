#!/bin/bash
# T-01e builder finding (stop-a5.md section 5): does a recipe's bash (-p -euo pipefail -c, the Makefile's .SHELLFLAGS)
# read startup files? Bash reads /etc/bash.bashrc, then ~/.bashrc, when it thinks rshd started it: stdin a socket and
# SHLVL below 2 (bash's run_startup_files; Debian builds it with SYS_BASHRC). Four cases, each in an environment built
# here (env -i, R282 condition 3), HOME a scratch folder whose .bashrc prints a marker line:
#   stdin /dev/null; stdin a socket; stdin a socket with SHLVL=2; stdin a socket with PS1 set; and (a candidate fix,
#   not applied) stdin a socket with bash started as --norc -p -euo pipefail -c
# Usage, from the repository root:  bash docs/evidence/T-01e/bashrc_probe.sh   (writes build/t01e/bashrc-probe/ only)
set -u
h=build/t01e/bashrc-probe/home
mkdir -p -- "$h" || exit 2
printf 'echo HOME_BASHRC_RAN\n' > "$h/.bashrc"
H=$(cd -- "$h" && pwd)
echo "bash: $(/bin/bash --version | head -n 1); /etc/bash.bashrc line 7: $(sed -n 7p /etc/bash.bashrc)"
sock='import socket, subprocess, sys
a, b = socket.socketpair()
sys.exit(subprocess.run(["/bin/bash", "-p", "-euo", "pipefail", "-c", "echo recipe"], stdin=a).returncode)'
echo "== stdin /dev/null"; env -i PATH=/usr/bin:/bin HOME="$H" /bin/bash -p -euo pipefail -c 'echo recipe' < /dev/null 2>&1; echo "exit=$?"
echo "== stdin a socket"; env -i PATH=/usr/bin:/bin HOME="$H" /usr/bin/python3 -I -c "$sock" 2>&1 < /dev/null; echo "exit=$?"
echo "== stdin a socket, SHLVL=2"; env -i PATH=/usr/bin:/bin HOME="$H" SHLVL=2 /usr/bin/python3 -I -c "$sock" 2>&1 < /dev/null; echo "exit=$?"
echo "== stdin a socket, PS1 set"; env -i PATH=/usr/bin:/bin HOME="$H" PS1=x /usr/bin/python3 -I -c "$sock" 2>&1 < /dev/null; echo "exit=$?"
norc='import socket, subprocess, sys
a, b = socket.socketpair()
sys.exit(subprocess.run(["/bin/bash", "--norc", "-p", "-euo", "pipefail", "-c", "echo recipe"], stdin=a).returncode)'
echo "== stdin a socket, bash --norc"; env -i PATH=/usr/bin:/bin HOME="$H" /usr/bin/python3 -I -c "$norc" 2>&1 < /dev/null; echo "exit=$?"
