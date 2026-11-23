# P-01c stop 2: scope 10 (R260) green; O1, O2 and T1 again for the lead to approve

Builder: Opus 5.5 / xhigh, the same session as stop 1 (NEXT 12; R259, R260). Compaction: none.
**Stop (NEXT 12 step 4): the lead reads blockcheck.py's scope 10 change and approves O1, O2 and T1 with the SHA-256
values below; the Q7 counts are taken then (R260). T2 is out of this card (R260).**

## 1. The change (commit 38c7053; blockcheck.py only)
- **P01c-L1 `coproc`:** `coproc` is read as a prefix word, like `time`: the command after it, simple or compound, is
  read as a command. A NAME is skipped only where bash(1) "Coprocesses" allows one, before a compound command (`{`,
  `(`, `[[`, while, until, if, for, select, case). So `coproc "$c" ...` gets R8, `coproc . f` and `coproc N { . f; }`
  the source rule, `coproc eval ...` the eval refusal.
- **P01c-L2 an unquoted here-document's body:** when the delimiter has no quote or backslash, the body is read for `$( )`,
  backticks and `$(( ))` (with `${ }` around them) as a double-quoted string is (bash(1) REDIRECTION, Here Documents);
  the commands those run are checked like any other; a backslash before `$` or a backtick keeps it text. A quoted
  delimiter's body stays data. A body that the reader can't read (for example an unclosed `$(`) is refused.
- **The table of R260 (c):** `s10-table.md` (made by `scripts/s10_table.py` from `tools/p01c_s10_rows.py`): 61 rows
  from bash(1) "RESERVED WORDS" (every reserved word: `!`, case (word, pattern, body), coproc (simple, NAME { }, { },
  NAME ( ), NAME while, a computed word, eval), while/do, until, if, then, elif, else, for (list, body, `(( ))`),
  select (list, body), function, `NAME ( ) ( )`, `{ }`, time, time -p, `[[ ]]` (one and several lines), `(( ))`),
  "EXPANSION" (brace; parameter `:-`, `:=`, `:+`, `:?`, `/pattern/`, `:offset`, a subscript; command substitution in
  `$( )`, `"$( )"`, backticks, nested; arithmetic; process substitution `<( )`, `>( )`; assignment values, prefix
  assignments, arrays, local, export; a trap action) and "REDIRECTION" (targets `>`, `<`, `>>`; here-documents with an
  unquoted delimiter: `$( )`, backticks, `$(( ))`, `<<-`, `${x:-$( )}`, a later line; a here string), each with
  `. attack/x.sh` there; 6 controls (three quoted delimiters, an unquoted body with no code, harmless coproc, harmless
  command substitution). Tilde expansion, word splitting, pathname expansion and quote removal run no command: no row.

## 2. Results
- **Red** (`red-s10.txt`): `test_p01c_s10_table.py` on 1887d2d's loop files: 18 failed rows (coproc R5-R11, the
  here-documents D4-D9, and R20, R29, R30, E13, E21, which scopes 1 and 7 fixed); on 63dc40d's: 13 (exactly coproc
  R5-R11 and here-documents D4-D9). Controls passed on both. In the table, R8 (`coproc N ( )`) shows the old readers
  refusing it as unreadable (fail closed, not a pass).
- **Green** (`green-s10.txt`): `P-01c s10: PASS (31 tests, 0 skipped)` (the 29 of stop 1 and the two of scope 10);
  the scope 10 test files' SHA-256 equal to red-s10's.
- **deferred.md:** re-made by `scripts/deferred_table.py`: no row changes (`diff` empty).
- **Q4:** `scripts/q4_scan.py` (now committed; the list named its old place under `build/`, corrected) on 63dc40d's
  reader against this one: 0 committed scripts newly refused by scope 10 (84 read); noted in `q4-newly-refused.txt`.
  The stop-1 list re-made against the final reader is unchanged but for its count line (82 scripts then, 84 now: the
  two owner scripts of stop 1, neither refused).
- **Suite** (`suite-s10.txt`): `make host-test` exit 0 (lab 1368, P-01 56, P-01b 35, P-01c 31, SP-01 62, T-04b 42, T-04d 7, 0 skipped); `make hero-test` exit 0 (56).

**Loop files, SHA-256 now:** `blockcheck.py db77a724e5b95304407f9cce24aeb5cc53de51aab6b46b09f9ca9cdc4c02d18b` (stop 1:
64d10a7e). Unchanged since stop 1: handoff.sh 697a5c4a, next.sh 9ec54659, execguard.py 96bc55bc; common.sh 0feefff5,
lead-sync.sh 2662f91b, review.sh 3423a4c8, run-block.sh d864ebc6, post-commit 3942511a.

## 3. The owner steps again (each one command; the lead approves each before it runs)
In the Ubuntu terminal app, from the repository root, outside the sandbox.

**Q7's two counts first (names only, R258), in the shell O1 and T1 run in (for T1, after the SDP environment is
loaded):** `env | grep -c '^BASH_FUNC_'` and `env | grep -cE '^(PY|QEMU|QEMU_IMG|tp|conv|cmpd|cmps|rawc|img_create|S)='`.
A count above 0 stops the card for a ruling.

- **O1, the guard tests where ptrace works (A3):**
  `timeout 1500 python3 -I -B tests/host/run.py docs/evidence/P-01c/tools "P-01c owner" 2>&1 | sed -e "s#$HOME#~#g" > docs/evidence/P-01c/guard-owner.txt; echo "exit=${PIPESTATUS[0]}" >> docs/evidence/P-01c/guard-owner.txt`
  PASS: `P-01c owner: PASS (31 tests, 0 skipped)` and `exit=0`. Runs (SHA-256), all in `docs/evidence/P-01c/tools/`:
  p01ckit.py 514be2b8, p01c_s10_rows.py 8303b0c2, test_p01c_s10_table.py bd0940ce, test_p01c_s1_guard.py ef8278f6, test_p01c_s1_text.py a7c2fc67, test_p01c_s2_startup.py 28ad5453, test_p01c_s3_qemu.py d92e75db, test_p01c_s45_handoff.py 31804409, test_p01c_s6_next.py bef6d7d2, test_p01c_s7_test.py c4598bc7, test_p01c_s9_cards.py a87f0617; P-01b's p01bkit ff8d3149 and P-01's loopkit; copies of the loop files above. About 15 seconds.
- **O2, scope 5 on the real mirror (A4):** unchanged from stop 1:
  `bash docs/evidence/P-01c/scripts/mirror_trial.sh 2>&1 | tee docs/evidence/P-01c/mirror-owner.txt`
  mirror_trial.sh 9de6233b17e07a83f0c43fe52c5115a9692eddef315e4e617d32baa0f991cf37, running handoff.sh 697a5c4a. PASS:
  `O2: 4 PASS, 0 FAIL`.
- **T1, the replay trial (R258 Q3).** First `. ~/qnx800/qnxsdp-env.sh` (R237 Q3). Then, before 22:00 New York time:
  `timeout --kill-after=60 5400 python3 -I tools/loop/execguard.py --block docs/evidence/P-01c/trial/block-t1.sh --verdict build/p01c/t1-guard.txt -- bash docs/evidence/P-01c/trial/block-t1.sh </dev/null 2>&1 | sed -e "s#$HOME#~#g" | tee docs/evidence/P-01c/trial/t1-console.txt`
  Runs (SHA-256): block-t1.sh 9113d75c16a7d138fd7dd134bbbae1147a64cba247e4875e51c4b397a1394b2b (unchanged), execguard.py
  96bc55bc193870b825bbc4f603875cca7792177d16a90d959b8ae2430e6bb0f1, which imports blockcheck.py
  db77a724e5b95304407f9cce24aeb5cc53de51aab6b46b09f9ca9cdc4c02d18b (changed: the guard reads a shell's `-c` code with
  it); the declared s01-rr-1d.sh b990699c, s01-1b.py 2958bd0a, host/serial_dump.py 8f19ed36; QEMU
  `/usr/bin/qemu-system-x86_64` (the lock's 8a35ccba, QEMU 8.2.2), traced. PASS as stop 1 section 4 and plan section 3.

## 4. The hand-off
`! tools/loop/handoff.sh docs/evidence/P-01c/stop-2.md` (handoff.sh unchanged since stop 1, which published on the
real mirror). If it refuses, R250's route carries this note.

## 5. UNVERIFIED
As stop 1 section 7: O1 outside the sandbox, O2 on the real mirror, T1 (QEMU traced), the Q7 counts; T2 out of this
card ("QEMU traced keeps normal-mode timing" UNVERIFIED until the first lab card's labelled trial, R260). Shell text
can't be fully known from the text: the table covers bash(1)'s reserved words and expansion places for a literal
source; code built from a variable's value at run time stays plan 1a's stated limit.

## 6. Mistakes this round
- The green record's helper compared scope 10's test files with the first red run, which predates them, and printed
  "DIFFERS"; corrected in `green-s10.txt` to the comparison with `red-s10.txt` (checked: equal).
