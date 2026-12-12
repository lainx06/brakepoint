#!/bin/bash --norc
# a1.sh: throwaway (S-03 A1, A3): on one tree, `make host-test` once (suite.sh's close mode: the commit's own serial
# suite, NEXT 133) and tools/loop/suite-par.py twice, one after the other with nothing beside them, each through
# no_sdp_env.sh (this session's shell had loaded the SDP); then a1_compare.py on the three outputs.
# Usage (repository root), with the hash list build/s03/a1-files.sha256 made and index_check.py run on it first:
#   timeout 3000 bash --norc docs/evidence/S-03/a1.sh > build/s03/a1-run.txt 2>&1
# Writes build/s03/suite-a1-{serial,par1,par2}-{host,hero,times}.txt and build/s03/a1/ (a1_compare.py's files).
set -u
E=docs/evidence/S-03
B=build/s03
[ -s "$B/a1-files.sha256" ] || { echo "a1: no hash list $B/a1-files.sha256" >&2; exit 1; }
[ ! -e "$B/a1" ] || { echo "a1: exists already: $B/a1" >&2; exit 1; }
for n in serial par1 par2; do
  cp -- "$B/a1-files.sha256" "$B/a1-$n-files.sha256" || exit 1
done
echo "a1: start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
bash --norc "$E/no_sdp_env.sh" bash --norc "$E/suite.sh" a1-serial close
echo "a1: suite.sh a1-serial close exit=$?"
bash --norc "$E/no_sdp_env.sh" bash --norc "$E/suite.sh" a1-par1
echo "a1: suite.sh a1-par1 exit=$?"
bash --norc "$E/no_sdp_env.sh" bash --norc "$E/suite.sh" a1-par2
echo "a1: suite.sh a1-par2 exit=$?"
echo "a1: end $(date -u +%Y-%m-%dT%H:%M:%SZ)"
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 python3 -I -B "$E/a1_compare.py" "$B" "$B/a1"
echo "a1: a1_compare.py exit=$?"
