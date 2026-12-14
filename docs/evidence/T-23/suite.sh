#!/bin/bash --norc
# suite.sh: throwaway (T-23): docs/evidence/T-22/suite.sh with T-23's paths (build/t23, docs/tasks/T-23.md);
# T-22: docs/evidence/T-21/suite.sh with T-22's paths;
# T-21: docs/evidence/S-03/suite.sh with T-21's paths;
# S-03's words follow. docs/evidence/T-12b/suite.sh with S-03's paths (build/s03, docs/tasks/S-03.md)
# and one change: the host suite is tools/loop/suite-par.py (the modules in parallel), unless the second word is
# `close`, which runs `make host-test`, serial, as every suite.sh before this one did: a card's close and the freeze's
# rehearsal use `close` (S-03 scope 3, R412 item 4). A later card copies this file with its own paths.
# The full suite before a commit, with R311's check before and R305's kernel-log check after. Usage (repository root):
#   timeout 3700 bash --norc docs/evidence/T-23/suite.sh NAME [close]     (NAME: a-z, 0-9 and -, as s1)
# Writes only build/t23/suite-NAME-{host,hero,times}.txt (refused if one exists); reads the hash list
# build/t23/NAME-files.sha256 (every file of the commit but the suite's own records) and checks it after the run,
# so the committed files are the ones the suite ran beside. Prints environment variable names only, never values.
set -u
N=${1:-}
MODE=${2:-par}
[[ $N =~ ^[a-z0-9][a-z0-9-]{0,20}$ ]] || { echo "suite: give the run NAME (a-z, 0-9, -)" >&2; exit 1; }
case $MODE in par|close) ;; *) echo "suite: the second word is close or nothing" >&2; exit 1 ;; esac
[ -f docs/tasks/T-23.md ] && [ -d .git ] || { echo "suite: run it from the repository root" >&2; exit 1; }
B=build/t23
for f in "$B/suite-$N-host.txt" "$B/suite-$N-hero.txt" "$B/suite-$N-times.txt"; do
  [ -e "$f" ] && { echo "suite: exists already: $f" >&2; exit 1; }
done
[ -s "$B/$N-files.sha256" ] || { echo "suite: no hash list" >&2; exit 1; }
q=$(compgen -e | grep -c -E '^(QNX_|PYTHONDONTWRITEBYTECODE|MAKEFLAGS)')
[ "$q" = 0 ] || { echo "suite: $q SDP or make variable name(s) set in this shell (R311): refused" >&2; exit 1; }
host_start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
t0=$(date +%s)
if [ "$MODE" = close ]; then
  timeout --kill-after=60 3000 make host-test > "$B/suite-$N-host.txt" 2>&1 < /dev/null
  rc=$?
else
  timeout --kill-after=60 1800 python3 -I tools/loop/suite-par.py > "$B/suite-$N-host.txt" 2>&1 < /dev/null
  rc=$?
fi
t1=$(date +%s)
echo "host-test exit=$rc" >> "$B/suite-$N-host.txt"
host_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=30 600 make hero-test > "$B/suite-$N-hero.txt" 2>&1 < /dev/null
rc=$?
echo "hero-test exit=$rc" >> "$B/suite-$N-hero.txt"
hero_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
{
  echo "host_start=$host_start host_end=$host_end hero_end=$hero_end"
  if [ "$MODE" = close ]; then echo "host suite: make host-test (serial); host_seconds=$((t1 - t0))"
  else echo "host suite: tools/loop/suite-par.py (parallel); host_seconds=$((t1 - t0))"; fi
  echo "r311: compgen -e | grep -c -E '^(QNX_|PYTHONDONTWRITEBYTECODE|MAKEFLAGS)' before the run: $q"
  echo "make on PATH first: $(type -P make)"
  sha256sum -c "$B/$N-files.sha256"
  echo "check rc=$?"
  k=$(timeout 10 dmesg 2> /dev/null)
  [ -n "$k" ] || echo "r305: dmesg printed nothing (UNVERIFIED: no kernel log read)"
  [ -z "$k" ] || echo "r305: kernel log lines $(printf '%s\n' "$k" | grep -c ''), lines matching traps|segfault|general protection|fatal signal|i/o error|hardware error|mce: $(printf '%s\n' "$k" | grep -c -i -E 'traps|segfault|general protection|fatal signal|i/o error|hardware error|mce')"
} > "$B/suite-$N-times.txt" 2>&1
echo "suite: done; see $B/suite-$N-times.txt"
