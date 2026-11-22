#!/bin/bash
# docs/evidence/P-01/audit.sh (run from build/p01/): P-01 item 1, the setup audit's commands, run in the builder's sandbox from the repository root. Read only, except
# four write probes (each a new empty file; every one is expected to fail). Output: stdout (copied to evidence).
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 1
scrub() { sed -e "s#${HOME}#~#g" -e 's#/mnt/c/[^/ "]*/[^/ "]*/crashlab-mirror#<windows-profile>/crashlab-mirror#g'; }
MIRROR=$(ls -d /mnt/c/U*/*/crashlab-mirror 2>/dev/null | head -n 1)   # the mirror, found without spelling its path
run() { echo "\$ $*" | scrub; ( eval "$*" ) 2>&1 </dev/null | scrub; echo "[exit ${PIPESTATUS[0]}]"; echo; }
echo "# P-01 setup audit commands, $(date -u +%Y-%m-%dT%H:%M:%SZ), HEAD $(git rev-parse --short HEAD)"
echo
echo "## Sandbox and permission settings (read, never edited)"
run 'cat .claude/settings.json'
run 'cat .claude/settings.local.json'
run 'cat ~/.claude/settings.json'
run 'ls -a ~/.claude/ | grep -c "^settings" ; ls ~/.claude/settings*.json'
run 'claude --version'
echo "## Unix socket and write probes (inside the sandbox)"
run "python3 -c 'import socket; s=socket.socket(socket.AF_UNIX); print(\"AF_UNIX ok\")'"
run "python3 -c 'import socket,os; s=socket.socket(socket.AF_UNIX); s.bind(os.environ[\"TMPDIR\"]+\"/p01.sock\")'"
for p in "$MIRROR/.p01-probe" "$HOME/.crashlab-loop-probe" "$HOME/s01-scratch/.p01-probe" \
         "$HOME/breaker/.p01-probe" "build/p01/.probe"; do
  run ": > '$p' && echo created && rm -f -- '$p'"
done
run 'ls -l /dev/kvm'
run 'nproc; free -g | head -2; df -h --output=avail . | tail -1'
echo "## Review CLIs"
run 'command -v codex; codex --version'
run 'codex login status'
run 'command -v gemini || echo "gemini: not on PATH"; ls -d ~/.gemini'
run "grep -E '^(model|model_reasoning_effort|daybreak) *=' ~/.codex/config.toml"
run "grep -c '^\[projects\.' ~/.codex/config.toml"
echo "## Item 2 path check: does any freeze, A5 or src-stamp check cover tools/loop/?"
run 'sed -n 46,49p host/freeze_check.py'
run "grep -n 'src_stamp.py tree\|stamp tree' Makefile host/*.sh | head"
run "grep -rn 'tools/' host/*.py host/*.sh checker/*.py Makefile verify.sh | grep -v 'host-tools\|evidence/<card>/tools\|evidence/\*/tools'"
run "sed -n 60,61p host/a5-check.sh"
run "git ls-tree --name-only HEAD | tr '\n' ' '"
echo "## A5 item 4's absolute-path pattern at HEAD (counts only)"
PAT=$(sed -n "s/.*counts abs_path -IE -e '\([^']*\)'.*/\1/p" host/a5-check.sh)   # A5's own pattern, not spelled here
run 'git ls-files -z | xargs -0 /usr/bin/grep -c -IE -e "$PAT" -- | /usr/bin/grep -v ":0\$"'
echo "## Who ran QEMU (committed evidence)"
run 'sed -n 93p docs/evidence/T-04b/plan.md'
run 'sed -n 96,97p docs/evidence/T-04b/report.md'
run 'sed -n 113p docs/evidence/T-04b/report.md'
run 'sed -n 3p docs/evidence/T-04c/lab-sim-prerun.md'
run 'sed -n 4,5p docs/evidence/T-04c/report.md'
run 'sed -n 7p docs/evidence/T-04d/prerun-scope2.md; sed -n 12,14p docs/evidence/T-04d/report.md'
run 'sed -n 613,615p docs/evidence/T-05/plan.md; sed -n 7,8p docs/evidence/T-05/stop-u1.md; sed -n 117p docs/evidence/T-05/report.md'
run 'sed -n 625p docs/evidence/T-05/plan.md'
run "grep -rln 'dangerouslyDisableSandbox' docs/ || echo 'no file names it'"
