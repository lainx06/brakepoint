#!/bin/bash --norc
# suite-stop1bfix.sh: throwaway (T-07b NEXT 75 step 4): the full suite before the stop 1b fix's commit. It is
# docs/evidence/T-07b/suite-stop1b.sh with this stop's names (stop1b -> stop1bfix, and these first three lines;
# nothing else changed), with R311's check
# before and R305's kernel-log check after. Usage (repository root):
#   timeout 3700 bash --norc docs/evidence/T-07b/suite-stop1bfix.sh
# Writes only build/t07b/suite-stop1bfix-{host,hero,times}.txt (refused if one exists); reads the hash list
# build/t07b/stop1bfix-files.sha256 (every file of the commit but the suite's own records) and checks it after the run,
# so the committed files are the ones the suite ran beside. Prints environment variable names only, never values.
set -u
[ -f docs/tasks/T-07b.md ] && [ -d .git ] || { echo "suite-stop1bfix: run it from the repository root" >&2; exit 1; }
B=build/t07b
for f in "$B/suite-stop1bfix-host.txt" "$B/suite-stop1bfix-hero.txt" "$B/suite-stop1bfix-times.txt"; do
  [ -e "$f" ] && { echo "suite-stop1bfix: exists already: $f" >&2; exit 1; }
done
[ -s "$B/stop1bfix-files.sha256" ] || { echo "suite-stop1bfix: no hash list" >&2; exit 1; }
q=$(compgen -e | grep -c -E '^(QNX_|PYTHONDONTWRITEBYTECODE|MAKEFLAGS)')
[ "$q" = 0 ] || { echo "suite-stop1bfix: $q SDP or make variable name(s) set in this shell (R311): refused" >&2; exit 1; }
host_start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=60 3000 make host-test > "$B/suite-stop1bfix-host.txt" 2>&1 < /dev/null
rc=$?
echo "host-test exit=$rc" >> "$B/suite-stop1bfix-host.txt"
host_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=30 600 make hero-test > "$B/suite-stop1bfix-hero.txt" 2>&1 < /dev/null
rc=$?
echo "hero-test exit=$rc" >> "$B/suite-stop1bfix-hero.txt"
hero_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
{
  echo "host_start=$host_start host_end=$host_end hero_end=$hero_end"
  echo "r311: compgen -e | grep -c -E '^(QNX_|PYTHONDONTWRITEBYTECODE|MAKEFLAGS)' before the run: $q"
  echo "make on PATH first: $(type -P make)"
  sha256sum -c "$B/stop1bfix-files.sha256"
  echo "check rc=$?"
  k=$(timeout 10 dmesg 2> /dev/null)
  [ -n "$k" ] || echo "r305: dmesg printed nothing (UNVERIFIED: no kernel log read)"
  [ -z "$k" ] || echo "r305: kernel log lines $(printf '%s\n' "$k" | grep -c ''), lines matching traps|segfault|general protection|fatal signal|i/o error|hardware error|mce: $(printf '%s\n' "$k" | grep -c -i -E 'traps|segfault|general protection|fatal signal|i/o error|hardware error|mce')"
} > "$B/suite-stop1bfix-times.txt" 2>&1
echo "suite-stop1bfix: done; see $B/suite-stop1bfix-times.txt"
