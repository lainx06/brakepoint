#!/usr/bin/env python3
"""docs/evidence/P-01/mutants.py (run from the repository root): P-01's mutants of tools/loop/.

Each mutant is applied to a fresh copy (build/p01-mut/<id>/: tools/loop, docs/evidence/P-01/tools, host/a5-check.sh),
then the loop tests run there (tests/host/run.py, python3 -I -B). A mutant counts as caught only if the run fails AND
the test named for it is among the failures (CLAUDE.md, T-04c: a mutant counts only if its named test runs).
The real tree is never changed. Output: one line per mutant, then a summary; exit 1 if any mutant is not caught.
"""

import os
import re
import shutil
import subprocess
import sys

ROOT = os.getcwd()
OUT = os.path.join(ROOT, "build", "p01-mut")

M = [
    # id, file, old, new, the test that must fail
    ("m01-sync-wipes-handoff", "tools/loop/lead-sync.sh", "! -name _handoff ! -name \"$tarname\"",
     "! -name \"$tarname\"", "test_a2_keeps_lead_and_handoff_and_writes_head"),
    ("m02-sync-no-commit-file", "tools/loop/lead-sync.sh",
     "git -C \"$LOOP_ROOT\" log -1 --format='%H %s' \"$head\" > \"$M/MIRROR_COMMIT.txt\"", "true",
     "test_a2_keeps_lead_and_handoff_and_writes_head"),
    ("m03-no-mirror-guard", "tools/loop/common.sh", "if [ -n \"$(ls -A -- \"$m\")\" ] && [ ! -f \"$m/MIRROR_COMMIT.txt\" ]; then",
     "if false; then", "test_a2_refuses_a_folder_that_is_not_a_mirror"),
    ("m04-git-vars-kept", "tools/loop/common.sh", "case $v in GIT_*) unset \"$v\" ;; esac", ":",
     "test_a2_git_variables_do_not_redirect_it"),
    ("m05-hook-fails", "tools/loop/post-commit", "\nexit 0\n", "\nexit 1\n",
     "test_a2_hook_exits_0_when_the_mirror_is_missing"),
    ("m06-hook-no-sync", "tools/loop/post-commit", "timeout --kill-after=30 900 bash \"$1\" </dev/null",
     "false", "test_a2_hook_syncs_after_a_commit"),
    ("m07-next-accepts-repeat", "tools/loop/next.sh", "[ \"$n\" -gt \"$last\" ]", "[ \"$n\" -ge \"$last\" ]",
     "test_a3_prints_a_new_next_and_refuses_repeat_and_lower"),
    ("m08-next-string-compare", "tools/loop/next.sh", "[ \"$n\" -gt \"$last\" ]", "[[ \"$n\" > \"$last\" ]]",
     "test_a3_numbers_compare_as_numbers"),
    ("m09-next-prints-before-record", "tools/loop/next.sh",
     "sha=$(sha256sum \"$f\" | cut -d' ' -f1)\n", "sha=$(sha256sum \"$f\" | cut -d' ' -f1)\ncat -- \"$f\"\n",
     "test_a3_refuses_when_state_cannot_be_written"),
    ("m10-handoff-no-header", "tools/loop/handoff.sh", "{ printf '# handoff: card=", "{ : printf '# handoff: card=",
     "test_a3_copies_with_header_and_syncs"),
    ("m11-handoff-home-ok", "tools/loop/handoff.sh", "if grep -qF -- \"$HOME\" \"$abs\"; then", "if false; then",
     "test_a3_refuses_a_file_with_the_home_path"),
    ("m12-handoff-no-sync", "tools/loop/handoff.sh", "if [ \"$sync\" = yes ]; then", "if false; then",
     "test_a3_copies_with_header_and_syncs"),
]
if os.path.exists(os.path.join(ROOT, "tools", "loop", "review.sh")):
    M += [
        ("m13-review-flag-unchecked", "tools/loop/review.sh",
         "  if [ -z \"$line\" ]; then owner+=(", "  if false; then owner+=(",
         "test_a4_a_flag_missing_from_help_is_an_owner_step"),
        ("m14-review-keeps-remote", "tools/loop/review.sh", "git -C \"$clone\" remote remove origin", "true",
         "test_a4_a_round_with_the_fake_codex"),
        ("m15-review-branch-ok", "tools/loop/review.sh", "[[ $commit =~ ^[0-9a-f]{7,40}$ ]] ||", "true ||",
         "test_a4_refusals"),
        ("m16-review-no-scrub", "tools/loop/review.sh", "  sed -i -e \"s#${HOME}#~#g\" -- \"$f\"", "  :",
         "test_a4_a_round_with_the_fake_codex"),
    ]
if os.path.exists(os.path.join(ROOT, "tools", "loop", "run-block.sh")):
    M += [
        ("m17-block-unlisted-ok", "tools/loop/blockcheck.py", "    if digest in listed:", "    if True:",
         "test_a5_refuses_an_unlisted_block"),
        ("m18-block-sleep-ok", "tools/loop/blockcheck.py", "            if SLEEP.search(l):", "            if False:",
         "test_a5_refuses_a_sleep_option"),
        ("m19-block-icount-any", "tools/loop/blockcheck.py", "        if k != var and va != vb:", "        if False:",
         "test_a5_refuses_icount_changed_outside_the_variable"),
        ("m20-block-passthrough-free", "tools/loop/blockcheck.py", "                if assigns:", "                if True:",
         "test_a5_pass_through_needs_a_checked_assignment"),
        ("m21-block-uses-unhashed", "tools/loop/blockcheck.py", "        if got != m.group(2):", "        if False:",
         "test_a5_icount_without_a_reference_and_bad_headers"),
        ("m22-block-no-timeout", "tools/loop/run-block.sh", "timeout --kill-after=60 \"$tmo\" bash \"$copy\"",
         "bash \"$copy\"", "test_a5_a_failing_block_and_the_timeout"),
        ("m23-block-runs-original", "tools/loop/run-block.sh", "bash \"$copy\" </dev/null )",
         "bash \"$blk\" </dev/null )", "test_a5_runs_a_listed_harmless_block"),
        ("m24-block-stdin-open", "tools/loop/run-block.sh", "bash \"$copy\" </dev/null )", "bash \"$copy\" )",
         "test_a5_runs_a_listed_harmless_block"),
    ]
if os.path.exists(os.path.join(ROOT, "tools", "loop", "hooks", "time-guard.sh")):
    M += [
        ("m25-guard-window-late", "tools/loop/hooks/time-guard.sh", "in_stop = minutes >= 23 * 60 + 40",
         "in_stop = minutes >= 23 * 60 + 50", "test_a9_blocks_from_2340_to_0600_with_exit_2"),
        ("m26-guard-utc", "tools/loop/hooks/time-guard.sh", "ny = datetime.fromtimestamp(now, ZoneInfo(\"America/New_York\"))",
         "ny = datetime.fromtimestamp(now, ZoneInfo(\"UTC\"))", "test_a9_new_york_time_not_utc"),
        ("m27-guard-handoff-chain", "tools/loop/hooks/time-guard.sh", "(\\s+[A-Za-z0-9_./=+:@%,-]+)*\\s*$",
         "(\\s+.*)?$", "test_a9_handoff_is_the_one_exception"),
        ("m28-guard-no-marker", "tools/loop/hooks/time-guard.sh", "if not (in_stop or marker):", "if not in_stop:",
         "test_a9_stop_marker_blocks_in_daytime"),
        ("m29-guard-exit-1", "tools/loop/hooks/time-guard.sh", "sys.stderr.write(\"%s (New York time %s). Only tools/loop/handoff.sh may run now.\\n\" % (reason, ny.strftime(\"%H:%M\")))\nsys.exit(2)",
         "sys.stderr.write(\"%s (New York time %s). Only tools/loop/handoff.sh may run now.\\n\" % (reason, ny.strftime(\"%H:%M\")))\nsys.exit(3)",
         "test_a9_blocks_from_2340_to_0600_with_exit_2"),
        ("m30-guard-no-warning", "tools/loop/hooks/time-guard.sh", "    if in_warn:", "    if False:",
         "test_a9_warning_from_2330"),
        ("m31-compact-manual-too", "tools/loop/hooks/compact-stop.sh", "if trigger == \"manual\":", "if False:",
         "test_a9_manual_compaction_writes_nothing"),
        ("m32-next-no-cap", "tools/loop/next.sh", "NEXT_DAILY_CAP=12", "NEXT_DAILY_CAP=13",
         "test_a9_twelve_a_day_then_refused_then_a_new_day"),
        ("m33-next-cap-utc-day", "tools/loop/next.sh", "day=$(TZ=America/New_York date -d \"@$now\" +%F)",
         "day=$(date -u -d \"@$now\" +%F)", "test_a9_day_is_new_york_not_utc"),
        ("m34-block-no-deadline", "tools/loop/run-block.sh", "if [ \"$tmo\" -gt \"$left\" ]; then", "if false; then",
         "test_a9_refuses_a_block_that_would_pass_2340"),
        ("m35-block-night-ok", "tools/loop/run-block.sh", "if [ \"$hm\" -ge 2340 ] || [ \"$hm\" -lt 0600 ]; then",
         "if false; then", "test_a9_refuses_inside_the_stop_window"),
    ]


def copy_tree(dst):
    if os.path.lexists(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(ROOT, "tools", "loop"), os.path.join(dst, "tools", "loop"))
    shutil.copytree(os.path.join(ROOT, "docs", "evidence", "P-01", "tools"),
                    os.path.join(dst, "docs", "evidence", "P-01", "tools"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    os.makedirs(os.path.join(dst, "host"))
    shutil.copy2(os.path.join(ROOT, "host", "a5-check.sh"), os.path.join(dst, "host"))
    shutil.copy2(os.path.join(ROOT, "docs", "evidence", "P-01", "plan.md"),
                 os.path.join(dst, "docs", "evidence", "P-01", "plan.md"))


def main():
    os.makedirs(OUT, exist_ok=True)
    missed = 0
    for mid, rel, old, new, test in M:
        dst = os.path.join(OUT, mid)
        copy_tree(dst)
        p = os.path.join(dst, rel)
        with open(p, encoding="utf-8") as f:
            text = f.read()
        if text.count(old) != 1:
            print("%s: NOT APPLIED (the text occurs %d times in %s)" % (mid, text.count(old), rel))
            missed += 1
            continue
        with open(p, "w", encoding="utf-8") as f:
            f.write(text.replace(old, new))
        r = subprocess.run([sys.executable, "-I", "-B", os.path.join(ROOT, "tests", "host", "run.py"),
                            "docs/evidence/P-01/tools", mid], cwd=dst, capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=900)
        failed = set(re.findall(r"^(?:FAIL|ERROR): (\S+) ", r.stdout + r.stderr, re.M))
        caught = r.returncode != 0 and test in failed
        print("%s: %s (exit %d; named test %s %s; failing: %s)" % (
            mid, "CAUGHT" if caught else "NOT CAUGHT", r.returncode, test,
            "failed" if test in failed else "did not fail", ", ".join(sorted(failed)) or "none"))
        missed += 0 if caught else 1
    print("mutants: %d, caught: %d, not caught: %d" % (len(M), len(M) - missed, missed))
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
