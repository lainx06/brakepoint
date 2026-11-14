#!/bin/bash
# host/a5-check.sh: T-01 acceptance A5 (plan §11). Prints one PASS/FAIL line per item and "A5 PASS" or "A5 FAIL".
#
# Items: git status clean; every tracked file's content equals HEAD's blob (T-01b, R28: checked without git status);
# MIT LICENSE with a holder line; build/ ignored and no image files tracked; no absolute paths, login name or git
# e-mail in tracked files; no tracked file identical to an SDP file; no license or key file names tracked.
# T-05 (ruling R70 Q4): a kernel trace (.kev) may be tracked only as a run's evidence, at
# docs/evidence/T-<card>/runs/<run>/ktrace/<row>.kev; anywhere else it fails item 3. A5's text search skips binary
# files, so every tracked .kev is also read as bytes for the home folder and the login name (item 4b).
# The login name, home folder and e-mail are read at run time and never written anywhere.
# Run it OUTSIDE the sandbox: inside it, the sandbox's placeholder files make `git status` look dirty.
# Usage: host/a5-check.sh   (from make a5-check, which writes the report to build/a5/a5.txt, T-01b scope 7).
# Exit 0 = A5 PASS, 1 = FAIL. T-01b scope 1 (E-02): it refuses (exit 1) when a variable redirects git
# (host/src_stamp.py check-caller-env), and every git call names this repository explicitly (git -C "$root").

set -uo pipefail
cd "$(dirname "$0")/.."
root=$(pwd -P)
python3 -I host/src_stamp.py check-caller-env || { echo "A5 FAIL (refused: see the git environment message above)"; exit 1; }
# R42/R43 (Codex round 2): src_stamp.py runs git only with every GIT_* variable removed (check-caller-env above printed
# their names); every src_stamp.py call goes through this function, which removes them.
stamp() { env $(compgen -e | grep '^GIT_' | sed 's/^/-u /') python3 -I host/src_stamp.py "$@"; }
stamp check-env "$root" || { echo "A5 FAIL (refused: see the git environment message above)"; exit 1; }
# Every git call below goes through this function, so each one names this repository explicitly (T-01b scope 1).
git() { command git -C "$root" "$@"; }
fail=0
report() {   # report NAME OK DETAIL
    if [ "$2" = 0 ]; then echo "PASS  $1"; else echo "FAIL  $1"; fail=1; fi
    [ -n "${3:-}" ] && printf '%s\n' "$3" | sed 's/^/      /'
    return 0
}
scrub() { sed -e "s#${HOME}#~#g"; }

# 1. clean tree
st=$(git status --porcelain)
report "git status --porcelain is empty" "$([ -z "$st" ] && echo 0 || echo 1)" "$(printf '%s' "$st" | head -20 | scrub)"

# 1b. content of every tracked file equals HEAD's blob, hashed by host/src_stamp.py (an assume-unchanged or
#     skip-worktree bit, or an fsmonitor, can hide a change from git status)
tb=$(stamp tracked "$root" 2>&1); tb_rc=$?
report "every tracked file's content equals HEAD's blob (not via git status)" \
    "$([ "$tb_rc" = 0 ] && printf '%s\n' "$tb" | grep -qx 'tracked_blob_mismatches=0' && echo 0 || echo 1)" \
    "$(printf '%s\n' "$tb" | grep -v '^tracked_blob_mismatches=0$' | head -20 | scrub)"

# 2. license (holder name not repeated here: LICENSE is the only file allowed to carry it, R11)
l1=$(head -1 LICENSE 2>/dev/null)
holder=$(grep -cE '^Copyright \(c\) 2026 [^ ].*$' LICENSE 2>/dev/null)
report "LICENSE is MIT with a 2026 copyright holder line" "$([ "$l1" = "MIT License" ] && [ "$holder" = 1 ] && echo 0 || echo 1)" \
    "first line: $l1; holder lines: $holder"

# 3. build output not tracked
git check-ignore -q build/anything; ign=$?
tracked_build=$(git ls-files build/ | head -5)
images=$(git ls-files | grep -E '(^|/)ifs\.bin$|\.ifs$|\.vmdk$|\.img$|(^|/)disk-qemu$' | head -5)
kev_ok='^docs/evidence/T-[0-9]{2}[a-z]?/runs/[a-z0-9-]+-[0-9]{8}T[0-9]{6}Z/ktrace/[A-Za-z0-9-]{1,24}\.kev$'
kevs=$(git ls-files | grep -E '\.kev$' | grep -vE "$kev_ok" | head -5)
report "build/ is ignored, no image file is tracked, and a trace file only in a run's ktrace folder" \
    "$([ "$ign" = 0 ] && [ -z "$tracked_build" ] && [ -z "$images" ] && [ -z "$kevs" ] && echo 0 || echo 1)" \
    "$tracked_build$images$kevs"

# 4. no absolute paths, login name or e-mail (this script's own pattern list is excluded)
login=$(id -un)
email=$(git config user.email || true)
hits=$(git ls-files -z -- . ':!host/a5-check.sh' | xargs -0 grep -nIE '/home/|/Users/|C:\\Users' -- 2>/dev/null | head -10)
hits_home=$(git ls-files -z -- . ':!host/a5-check.sh' | xargs -0 grep -nIF "$HOME" -- 2>/dev/null | head -5)
hits_login=$(git ls-files -z -- . ':!host/a5-check.sh' | xargs -0 grep -nIw -- "$login" 2>/dev/null | head -5)
hits_mail=''
[ -n "$email" ] && hits_mail=$(git ls-files -z -- . ':!host/a5-check.sh' | xargs -0 grep -nIF -- "$email" 2>/dev/null | head -5)
report "no absolute paths, login name or git e-mail in tracked files" \
    "$([ -z "$hits$hits_home$hits_login$hits_mail" ] && echo 0 || echo 1)" \
    "$(printf '%s\n%s\n%s\n%s' "$hits" "$hits_home" "$hits_login" "$hits_mail" | grep . | scrub | sed "s/$login/<login>/g")"

# 4b. T-05: the same for tracked kernel traces, read as bytes (item 4's grep -I skips binary files)
kev_hits=$(git ls-files -z -- '*.kev' | while IFS= read -r -d '' f; do
    n_home=$(grep -a -c -F -- "$HOME" "$f" 2>/dev/null || true)
    n_login=$(grep -a -c -w -- "$login" "$f" 2>/dev/null || true)
    [ "${n_home:-0}" = 0 ] && [ "${n_login:-0}" = 0 ] || echo "$f: home folder on $n_home line(s), login name on $n_login line(s)"
done | head -5)
report "no home folder or login name in tracked trace files (read as bytes)" "$([ -z "$kev_hits" ] && echo 0 || echo 1)" \
    "$kev_hits"

# 5. no SDP file committed (byte-identical by SHA-256, files of 64 bytes or more)
if [ -n "${QNX_HOST:-}" ] && [ -d "$QNX_HOST" ]; then
    sdp_root=$(cd "$QNX_HOST/../../.." && pwd -P)
    same=$(git ls-files -z | python3 -I -c '
import hashlib, os, sys
root = sys.argv[1]
tracked = [p for p in sys.stdin.read().split("\0") if p and os.path.isfile(p) and os.path.getsize(p) >= 64]
by_size = {}
for p in tracked:
    by_size.setdefault(os.path.getsize(p), []).append(p)
h = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
mine = {}
for d, _, files in os.walk(root):
    for n in files:
        f = os.path.join(d, n)
        try:
            s = os.path.getsize(f)
        except OSError:
            continue
        if s in by_size and not os.path.islink(f):
            for p in by_size[s]:
                mine.setdefault(p, h(p))
                if h(f) == mine[p]:
                    print("%s == <sdp>/%s" % (p, os.path.relpath(f, root)))
' "$sdp_root")
    report "no tracked file is identical to an SDP file (sizes >= 64 B)" "$([ -z "$same" ] && echo 0 || echo 1)" "$same"
else
    report "no tracked file is identical to an SDP file" 1 "QNX_HOST not set: source qnxsdp-env.sh and re-run"
fi

# 6. no license or key files (by name; ~/.qnx itself is never read, so this is a name check only)
keys=$(git ls-files | grep -iE '\.lic$|\.key$|\.pem$|(^|/)[^/]*licen[cs]e[^/]*$' | grep -v '^LICENSE$' | head -5)
report "no license or key file names tracked (name check only)" "$([ -z "$keys" ] && echo 0 || echo 1)" "$keys"

echo "A5 $([ "$fail" = 0 ] && echo PASS || echo FAIL)"
exit "$fail"
