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
# T-01f (scope 3, R286 B1): the home folder becomes ~ as data (python3 reads HOME from its environment), never as sed
# program text; unlogin() writes the login name as <login> with bash's own replacement (a quoted pattern is literal)
scrub() {
  python3 -I -c '
import os, sys
home = os.environ.get("HOME", "").rstrip("/")
data = sys.stdin.buffer.read()
sys.stdout.buffer.write(data.replace(os.fsencode(home), b"~") if home.startswith("/") else data)
'
}
unlogin() { local t=$1; printf '%s' "${t//"$login"/<login>}"; }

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

# 4. no absolute paths, login name or e-mail (this script's own pattern list is excluded)
#    T-04c R155 (b): host/a5-exemptions.txt, when it exists, lists exact exemptions, one per line:
#    `<item> <kind> <count> <path> <reason>` (item 4: kinds abs_path, home, login, email; item 4b: home, login). For a
#    listed file, that one search must match exactly <count> lines; more or fewer fails. Every other search, and every
#    unlisted file, is as before. A malformed or repeated line, an unknown item or kind, a count that is not a positive
#    number, a path that is not one tracked file, or an empty reason fails items 3, 4 and 4b. No wildcard, no folder, no
#    blanket skip. T-12b (R394 item 13): item 3 has the kind `trace`, count 1: one tracked trace file outside a run's
#    ktrace folder that item 3 accepts by its exact path; a line for a trace item 3 already accepts fails. Counts
#    come from grep -c over whole files; a hit is printed as its file and line count, never its text (so a committed
#    copy of this output cannot quote the patterns).
login=$(id -un)
email=$(git config user.email || true)
exlist=host/a5-exemptions.txt
counts() {   # counts KIND GREP-OPTIONS...: "C<TAB>KIND<TAB>path<TAB>n" for each tracked file but this one with n > 0
    local kind=$1; shift
    git ls-files -z -- . ':!host/a5-check.sh' | xargs -0 grep -c "$@" -- 2>/dev/null \
        | sed -n "s/^\(.*\):\([1-9][0-9]*\)\$/C	$kind	\1	\2/p"
    return 0   # grep -c finds nothing in most files: its status says nothing here (pipefail)
}
exempt() {   # exempt ITEM, reading "T<TAB>path" (tracked files) and the counts lines: the findings, exit 1 if any
    python3 -I -c '
import re, sys
exfile, item = sys.argv[1], sys.argv[2]
kinds = {"3": ("trace",), "4": ("abs_path", "home", "login", "email"), "4b": ("home", "login")}
tracked, counts = set(), {}
for line in sys.stdin.read().split("\n"):
    f = line.split("\t")
    if f[0] == "T" and len(f) == 2:
        tracked.add(f[1])
    elif f[0] == "C" and len(f) == 4:
        counts[(f[1], f[2])] = int(f[3])
ex, bad = {}, []
try:
    with open(exfile, encoding="utf-8") as fh:
        rows = fh.read().split("\n")
except FileNotFoundError:
    rows = []
for i, row in enumerate(rows, 1):
    if not row.strip() or row.startswith("#"):
        continue
    f = row.split(None, 4)
    why = None
    if len(f) < 5 or not f[4].strip():
        why = "needs item, kind, count, path and a reason"
    elif f[0] not in kinds:
        why = "item %r is not 3, 4 or 4b" % f[0]
    elif f[1] not in kinds[f[0]]:
        why = "kind %r is not one of item %s (%s)" % (f[1], f[0], ", ".join(kinds[f[0]]))
    elif not re.fullmatch(r"[1-9][0-9]*", f[2]):
        why = "count %r is not a positive number" % f[2]
    elif f[3] not in tracked or any(c in f[3] for c in "*?["):
        why = "%s is not one tracked file" % f[3]
    elif (f[0], f[1], f[3]) in ex:
        why = "repeats %s %s %s" % (f[0], f[1], f[3])
    if why:
        bad.append("host/a5-exemptions.txt line %d: %s" % (i, why))
    else:
        ex[(f[0], f[1], f[3])] = int(f[2])
out = []
paths = sorted({p for _k, p in counts} | {p for (it, _k, p) in ex if it == item})
for p in paths:
    if item == "4b":
        h, l = counts.get(("home", p), 0), counts.get(("login", p), 0)
        if any(counts.get((k, p), 0) and ("4b", k, p) not in ex for k in kinds["4b"]):
            out.append("%s: home folder on %d line(s), login name on %d line(s)" % (p, h, l))
    elif item == "3":
        if counts.get(("trace", p), 0) and ("3", "trace", p) not in ex:
            out.append("%s: a trace file outside a run\x27s ktrace folder" % p)
    else:
        for k in kinds["4"]:
            if counts.get((k, p), 0) and ("4", k, p) not in ex:
                out.append("%s: %s on %d line(s)" % (p, k, counts[(k, p)]))
    for k in kinds[item]:
        want = ex.get((item, k, p))
        if want is not None and want != counts.get((k, p), 0):
            out.append("%s: listed %d, found %d (exemption %s %s)" % (p, want, counts.get((k, p), 0), item, k))
out += bad
print("\n".join(out))
sys.exit(1 if out else 0)
' "$exlist" "$1"
}
tracked=$(git ls-files -z | tr '\0' '\n' | sed 's/^/T	/')

# 3. build output not tracked; a trace file only in a run's ktrace folder, or listed by its exact path (item 3, kind
#    trace, in host/a5-exemptions.txt: T-12b, R394 item 13)
git check-ignore -q build/anything; ign=$?
tracked_build=$(git ls-files build/ | head -5)
images=$(git ls-files | grep -E '(^|/)ifs\.bin$|\.ifs$|\.vmdk$|\.img$|(^|/)disk-qemu$' | head -5)
kev_ok='^docs/evidence/T-[0-9]{2}[a-z]?/runs/[a-z0-9-]+-[0-9]{8}T[0-9]{6}Z/ktrace/[A-Za-z0-9-]{1,24}\.kev$'
kev_lines=$(git ls-files | grep -E '\.kev$' | grep -vE "$kev_ok" | sed 's/^/C\ttrace\t/; s/$/\t1/')
f3=$( { printf '%s\n' "$tracked"; printf '%s\n' "$kev_lines"; } | exempt 3); f3_rc=$?
report "build/ is ignored, no image file is tracked, and a trace file only in a run's ktrace folder" \
    "$([ "$ign" = 0 ] && [ -z "$tracked_build" ] && [ -z "$images" ] && [ "$f3_rc" = 0 ] && echo 0 || echo 1)" \
    "$(printf '%s\n' "$tracked_build" "$images" "$f3" | grep . | head -20)"

f4=$( { printf '%s\n' "$tracked"; counts abs_path -IE -e '/home/|/Users/|C:\\Users'; counts home -IF -e "$HOME";
        counts login -IwF -e "$login"; [ -z "$email" ] || counts email -IF -e "$email"; } | exempt 4); f4_rc=$?
report "no absolute paths, login name or git e-mail in tracked files" "$f4_rc" \
    "$(unlogin "$(printf '%s\n' "$f4" | grep . | head -20 | scrub)")"

# 4b. T-05: the same for tracked kernel traces, read as bytes (item 4's grep -I skips binary files)
kev_counts=$(git ls-files -z -- '*.kev' | while IFS= read -r -d '' f; do
    n_home=$(grep -a -c -F -- "$HOME" "$f" 2>/dev/null || true)
    n_login=$(grep -a -c -w -F -- "$login" "$f" 2>/dev/null || true)   # T-01f (R288 Q5): the login as a fixed string
    [ "${n_home:-0}" = 0 ] || printf 'C\thome\t%s\t%s\n' "$f" "$n_home"
    [ "${n_login:-0}" = 0 ] || printf 'C\tlogin\t%s\t%s\n' "$f" "$n_login"
done)
f4b=$( { printf '%s\n' "$tracked"; printf '%s\n' "$kev_counts"; } | exempt 4b); f4b_rc=$?
report "no home folder or login name in tracked trace files (read as bytes)" "$f4b_rc" \
    "$(unlogin "$(printf '%s\n' "$f4b" | grep . | head -20 | scrub)")"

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
