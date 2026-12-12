#!/bin/bash --norc
# guard_demo.sh: throwaway, not product code (T-12b stop 14h; R407 item 1, R405 item 1). The facts behind stop 14h: the
# lab's own host/qemu-run.sh cannot run inside a block under tools/loop/run-block.sh, declared or not. Usage (repository
# root): bash --norc docs/evidence/T-12b/step14h/guard_demo.sh > docs/evidence/T-12b/step14h/guard-demo.txt 2>&1
# Part 1: tools/loop/run-block.sh --check-only on docs/evidence/T-12b/block-t12b-l1.sh as committed (host/qemu-run.sh a
#   declared uses file): blockcheck's lines but its `ok` lines.
# Part 2: the same on a copy of that block under build/t12b/l/guard-demo/ with the `# uses: host/qemu-run.sh` line left
#   out (the only change, shown by diff): what the static check leaves to run time.
# Part 3: tools/loop/execguard.py (the run-time guard run-block.sh runs every block under) on a two-line stand-in block
#   under build/t12b/l/guard-demo/ that starts `/bin/bash --norc -p <script>` on an undeclared one-line script, as
#   docs/evidence/T-12b/t12b-l-run.sh starts host/qemu-run.sh: wanted, a refusal at that exec (B01) and exit 125.
# Nothing under tools/loop/ is changed; nothing is booted; scratch only under build/t12b/l/guard-demo (removed first).
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "guard_demo: run me from the repository root"; exit 1; }
D=build/t12b/l/guard-demo
H=$HOME
scrub() { python3 -I -c 'import sys
sys.stdout.write(sys.stdin.read().replace(sys.argv[1].rstrip("/"), "~"))' "$H"; }
echo "guard_demo: HEAD=$(git rev-parse HEAD); script sha256 $(sha256sum docs/evidence/T-12b/step14h/guard_demo.sh | cut -d' ' -f1)"
for f in tools/loop/run-block.sh tools/loop/blockcheck.py tools/loop/execguard.py host/qemu-run.sh \
         docs/evidence/T-12b/block-t12b-l1.sh; do
  echo "   $(sha256sum "$f")   (HEAD blob $(git rev-parse --verify -q "HEAD:$f" || echo none))"
done
mkdir -p -- "$D"
rm -f -- "${D:?}"/*
echo "== part 1: run-block.sh --check-only docs/evidence/T-12b/block-t12b-l1.sh (host/qemu-run.sh declared)"
env -i HOME="$H" PATH=/usr/bin:/bin timeout 60 tools/loop/run-block.sh --check-only docs/evidence/T-12b/block-t12b-l1.sh \
  < /dev/null > "$D/part1.txt" 2>&1
echo "   rc=$?"
grep -v '^\s*ok ' "$D/part1.txt" | scrub | sed 's/^/   /'
echo "   refusals naming host/qemu-run.sh: $(grep -c '^REFUSED: host/qemu-run.sh ' "$D/part1.txt")"
echo "== part 2: the same block without its host/qemu-run.sh uses line"
grep -v '^# uses: host/qemu-run.sh ' docs/evidence/T-12b/block-t12b-l1.sh > "$D/block-undeclared.sh"
diff docs/evidence/T-12b/block-t12b-l1.sh "$D/block-undeclared.sh" | sed 's/^/   /'
env -i HOME="$H" PATH=/usr/bin:/bin timeout 60 tools/loop/run-block.sh --check-only "$D/block-undeclared.sh" \
  < /dev/null > "$D/part2.txt" 2>&1
echo "   rc=$?"
grep -v '^\s*ok ' "$D/part2.txt" | scrub | sed 's/^/   /'
echo "== part 3: execguard.py on a stand-in block that starts an undeclared script as t12b-l-run.sh starts qemu-run.sh"
printf '#!/bin/bash\necho inner-ran\n' > "$D/inner.sh"
printf '#!/bin/bash\n# block: guard demo stand-in (T-12b stop 14h)\n# timeout: 60\nset -u\n%s\necho "inner rc=$?"\n' \
  "env -i PATH=/usr/bin:/bin /bin/bash --norc -p $D/inner.sh" > "$D/block.sh"
sed 's/^/   | /' "$D/block.sh"
env -i HOME="$H" PATH=/usr/bin:/bin LANG=C.UTF-8 timeout 60 python3 -I tools/loop/execguard.py --block "$D/block.sh" \
  -- /bin/bash --norc "$D/block.sh" < /dev/null > "$D/part3.txt" 2>&1
rc=$?
scrub < "$D/part3.txt" | sed 's/^/   /'
echo "   rc=$rc; inner-ran printed: $(grep -c '^inner-ran$' "$D/part3.txt")"
p1=$(grep -c '^REFUSED: host/qemu-run.sh ' "$D/part1.txt")
p3=$(grep -c '^execguard: REFUSED at run time: .*script build/t12b/l/guard-demo/inner.sh' "$D/part3.txt")
if [ "$p1" -ge 1 ] && [ "$p3" = 1 ] && [ "$rc" = 125 ] && ! grep -q '^inner-ran$' "$D/part3.txt"; then
  echo "GUARD_DEMO=REFUSED_BOTH_WAYS (declared: $p1 static refusals in host/qemu-run.sh; undeclared: refused at exec, rc 125)"
else
  echo "GUARD_DEMO=OTHER (p1=$p1 p3=$p3 rc=$rc)"
fi
