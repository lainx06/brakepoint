#!/bin/bash --norc
# suite.sh: throwaway (T-12b): docs/evidence/T-12/suite.sh with T-12b's paths (build/t12b, docs/tasks/T-12b.md);
# before that (T-12), docs/evidence/T-11b/suite.sh with T-12's paths; before that, docs/evidence/T-11/suite.sh with
# T-11b's paths and
# these first lines; nothing else changed. The full suite before a commit, with R311's check before and R305's kernel-log
# check after. Usage (repository root):
#   timeout 3700 bash --norc docs/evidence/T-12b/suite.sh NAME          (NAME: a-z, 0-9 and -, as s1)
# Writes only build/t12b/suite-NAME-{host,hero,times}.txt (refused if one exists); reads the hash list
# build/t12b/NAME-files.sha256 (every file of the commit but the suite's own records) and checks it after the run,
# so the committed files are the ones the suite ran beside. Prints environment variable names only, never values.
set -u
N=${1:-}
[[ $N =~ ^[a-z0-9][a-z0-9-]{0,20}$ ]] || { echo "suite: give the run NAME (a-z, 0-9, -)" >&2; exit 1; }
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "suite: run it from the repository root" >&2; exit 1; }
B=build/t12b
for f in "$B/suite-$N-host.txt" "$B/suite-$N-hero.txt" "$B/suite-$N-times.txt"; do
  [ -e "$f" ] && { echo "suite: exists already: $f" >&2; exit 1; }
done
[ -s "$B/$N-files.sha256" ] || { echo "suite: no hash list" >&2; exit 1; }
q=$(compgen -e | grep -c -E '^(QNX_|PYTHONDONTWRITEBYTECODE|MAKEFLAGS)')
[ "$q" = 0 ] || { echo "suite: $q SDP or make variable name(s) set in this shell (R311): refused" >&2; exit 1; }
host_start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=60 3000 make host-test > "$B/suite-$N-host.txt" 2>&1 < /dev/null
rc=$?
echo "host-test exit=$rc" >> "$B/suite-$N-host.txt"
host_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=30 600 make hero-test > "$B/suite-$N-hero.txt" 2>&1 < /dev/null
rc=$?
echo "hero-test exit=$rc" >> "$B/suite-$N-hero.txt"
hero_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
{
  echo "host_start=$host_start host_end=$host_end hero_end=$hero_end"
  echo "r311: compgen -e | grep -c -E '^(QNX_|PYTHONDONTWRITEBYTECODE|MAKEFLAGS)' before the run: $q"
  echo "make on PATH first: $(type -P make)"
  sha256sum -c "$B/$N-files.sha256"
  echo "check rc=$?"
  k=$(timeout 10 dmesg 2> /dev/null)
  [ -n "$k" ] || echo "r305: dmesg printed nothing (UNVERIFIED: no kernel log read)"
  [ -z "$k" ] || echo "r305: kernel log lines $(printf '%s\n' "$k" | grep -c ''), lines matching traps|segfault|general protection|fatal signal|i/o error|hardware error|mce: $(printf '%s\n' "$k" | grep -c -i -E 'traps|segfault|general protection|fatal signal|i/o error|hardware error|mce')"
} > "$B/suite-$N-times.txt" 2>&1
echo "suite: done; see $B/suite-$N-times.txt"
