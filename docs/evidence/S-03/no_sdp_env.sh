#!/bin/bash --norc
# no_sdp_env.sh: throwaway (S-03): run one command in this shell's environment without the SDP's part of it.
# S-03's session started in a shell that had loaded the SDP (R311's check found QNX_ names), and the suite's scratch
# builds refuse the SDP's make (T-04f R295). This removes what R311's check looks for (every QNX_ name,
# PYTHONDONTWRITEBYTECODE, MAKEFLAGS, MAKELEVEL, MFLAGS) and every PATH part that holds "qnx" in any letter case, then
# runs the command; it prints the names removed and the number of PATH parts left out, never a value.
# Usage: bash --norc docs/evidence/S-03/no_sdp_env.sh COMMAND [ARG...]   (COMMAND: no `=` in it, not an option)
set -u
case ${1:-} in ''|-*|*=*) echo "no_sdp_env: give a command (not an option, no = in its first word)" >&2; exit 2 ;; esac
args=() names=''
for v in $(compgen -e); do
  [[ $v =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || continue
  case $v in QNX_*|PYTHONDONTWRITEBYTECODE|MAKEFLAGS|MAKELEVEL|MFLAGS) args+=(-u "$v"); names="$names $v" ;; esac
done
IFS=: read -r -a parts <<< "$PATH"
keep=() cut=0
for p in "${parts[@]}"; do
  case $p in *[qQ][nN][xX]*) cut=$((cut + 1)) ;; *) keep+=("$p") ;; esac
done
path=$(IFS=:; printf '%s' "${keep[*]}")
echo "no_sdp_env: names removed:${names:- none}; PATH parts left out: $cut"
exec env "${args[@]}" PATH="$path" "$@"
