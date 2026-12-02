# T-07b stop 1a: block A's build, block and read-stop tool (NEXT 66, R332 Q-L3, R334)

Builder: Opus 5.5 / xhigh, a fresh session after the previous one's second automatic compaction (NEXT 65 step 2
committed f132f8f; its step 3 drafts were left in its scratch folder). This session: compaction none at the time of
writing. Nothing here has booted: every statement about the target is UNVERIFIED until block A runs. Block A is
learning data for the read stop, never an E3 row, and does not spend R328 item 2's one re-run (R332 Q-L3).

## 1. The owner's command (R317 item 2), once the lead lists the block
In the Ubuntu terminal app, from the repository root, at the commit that holds this file, with the SDP loaded
(`. ~/qnx800/qnxsdp-env.sh`), `unset MAKEFLAGS`, Docker Desktop quit:
```
bash docs/evidence/T-07b/build-e3a.sh HEAD && tools/loop/run-block.sh docs/evidence/T-07b/block-e3a.sh
```
The block's SHA-256 for `_lead/APPROVED.txt`: `161a896153fc9ac1e419da9aebdb88ef8096e3019a5857b0cb9027e28f92bb36`
(`block-e3a.sh`); its one `uses` file is `e3a-run.sh` (`0e245f66…`, named in the block). Scratch goes under
`~/t07b-scratch/e3a/` (refused if it exists). Both outputs go to the lead.

## 1a. `next-66.txt` is not byte for byte (the owner's choice in this session)
NEXT 66's step 1 names the previous session's scratch folder by its absolute path, which holds the login name; CLAUDE.md
forbids committing either, A5 item 4 searches tracked files for both, and `host/a5-exemptions.txt` has no T-07b line.
Asked in this session, the owner chose a marked placeholder: `next-66.txt` is NEXT 66 with that one path (line 12)
replaced by `<previous session's scratchpad>/draft/`, by a `python3 -I` string replacement that asserted exactly one
occurrence. The text as next.sh printed it hashed to `da469acd2318c70292b8868829b42b22c0bac79f67844774813a1d5d77e8f171`
(equal to next.sh's printed sha256; the terminal had shown `<step>` as `&lt;step&gt;`, and only the `<step>` form
gives that hash); the committed copy hashes to `347b044f82b543a7ea058c1122523bf611f376714baac1825f558260a5600b06`. No
other byte differs. Separately, for the lead: the owner's committed `ham-install-20261201.txt` (e7654e7) has 52 lines
that name the login name (`grep -c -w`), and `host/a5-exemptions.txt` has no line for it; A5 was not run (UNVERIFIED
whether it fails there).

## 2. Where the files came from (NEXT 66 step 1)
- The previous session's drafts existed at the path NEXT 66 names. Copied unchanged: `build-e3a.sh`, `block-e3a.sh`,
  `e3a-run.sh` (into `docs/evidence/T-07b/`) and `e3_rows.c`, `e3_launch.c`, `e3_autorun.sh`, `e3-ham.conf`,
  `e3-type-a.txt`, `rows-e3l.txt`, `rows-e3.txt` (into `e3/`). Not copied: that folder's `part-*.sh` (6 files) and
  `run-body.sh`, the pieces `build-e3a.sh` and `e3a-run.sh` were assembled from (no order of the six parts concatenates
  to `build-e3a.sh`; the assembled files are the drafts used).
- `build-e3a.sh`'s trial block: its lines 272-448 equal `docs/evidence/S-02/q4b/build-q4b.sh` lines 269-445 and
  `docs/evidence/T-07/build-t07.sh` lines 237-413, sha256
  `f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451` (found by content, one copy: `e3/try-e3a.txt`
  part 1).
- Each file was read in full before use but the trial block, which is checked by that hash; `e3a-run.sh` was read as
  its diff against `docs/evidence/T-07/t07-run.sh` (only names, the build record's checks and the dropped kernel-trace
  step differ) and its changed middle lines.

## 3. Changes made to the drafts in this session
1. **`e3/e3_launch.c`, R334's order.** In the pid HAM spawned (root, `default__ham`): read the restart line and open
   the record (unchanged); dlopen libsecpol and open the policy handle (`secpol_open(NULL, SECPOL_USE_AS_DEFAULT)`),
   recording the type it started with as `type0` (data only); `getpwnam("ctl_user")`, then `setgid`, then `setuid`;
   then `secpol_transition_type(NULL, "ctl", 0)`; then the read-back (type name, uid, euid, gid, egid), refusing
   unless the type is `default__ctl`, all four ids are `ctl_user`'s and the uid is not 0; the E3LAUNCH record line
   in that same order (`secpol_open_errno type0 getpwnam_errno want_uid want_gid setgid_rc setgid_errno setuid_rc
   setuid_errno transition_rc transition_errno type type_errno uid euid gid egid pgid sid result`); then `execv` in
   the same pid. The policy handle is opened before the ids change, while the pid still runs as HAM started it, and
   is kept for the read-back, so the read-back after the switch asks `default__ctl` for nothing (R334: its rules do
   not change). A refused step still execs nothing.
2. **`e3/e3_launch.c`, the restart line's length.** A `restart_line=` value too long for the launcher's buffer is
   refused (`conf_restart_line`), never cut short (the compile try's run 1 flagged the possible cut).
3. **`e3/e3_rows.c`, the controller's pid.** `find_ctl` counts distinct pids: the local pidin page does not say
   whether a format of process codes only (`-f aen`) prints one line per process or one per thread, and `reference`
   has threads (`target/controllers/reference.c` calls `pthread_create`); counting lines could have read one
   controller as "more than one" and left the row unarmed.
4. **`e3/e3_rows.c`, `%.24s`.** The label is printed into paths with `%.24s` (`%.8s%.24s` for the entity name), as
   T-07's `t07_rows.c` does, so the lab's `-Werror` build has no format-truncation error (compile try run 1).
5. **New:** `e3/learned.py` (section 4), `try-e3a.sh` (section 5), `suite-stop1a.sh` (section 7).

## 4. The read stop's tool, `e3/learned.py`
S-02's `docs/evidence/S-02/q5/learned.py` in form, with E3's type, run and record: `--rev <commit> --run <e3l folder>`
checks itself against its blob at the commit, `serial.log` and the build record against `run.txt`, the record's
`build_e3a=OK`, one `trial=SAME`, one `a2_sdp=PASS` and one `e3l_secpol=open`, and one env line `secpolgenerate:
present`; then from the `secpol_generated_policy` section it keeps, verbatim: part A, statements whose subject is
`default__ham` (but the three `e3-type-a.txt` declares, left out and named); part B, other statements naming
`default__ham` (for the lead, never taken without a ruling; R332 Q-L2 (c)'s one connect rule would appear here);
part C, statements naming `default__ctl` (never taken, R334; listed so the lead sees a need block B's enforcing policy
would refuse). Printed as data, read by no rule: the errors section, the driver's and launcher's lines (CONF, HAM,
FIND, HAMCALL, ARMED, ROWEND, HAMSTOP, E3LAUNCH, ...) and HAM's log, from which the read stop fixes block B's log
patterns (R332 Q-L4). `--out` writes a candidate only. The read stop's command, in the sandbox after the block:
`python3 -I -B docs/evidence/T-07b/e3/learned.py --rev <this commit> --run ~/t07b-scratch/e3a/runs/e3l-<UTC> --out
<file>`.

## 5. Tries (each with its command and output in the file named)
- **Compile** (`e3/compile-try-run1.txt`, `e3/compile-try.txt`): T-07's committed `docs/evidence/T-07/compile-try.sh`,
  unchanged (R329: a subshell under `env -i` with the SDP's variables; `ntox86_64-gcc`, which needs no licence; the
  lab's `-std=gnu11 -O2 -g -Wall -Wextra -Werror`; compile only). Run 1: `overall=FAIL`, every error
  `-Werror=format-truncation` (changes 2 and 4). Run 2 after them: `overall=OK`, both files exit 0.
- **Link** (`e3/link-try.txt`): the driver linked with `-lham` by the SDP's `ntox86_64-gcc`: exit 0, `NEEDED
  libham.so.2` and `libc.so.6`. `ham` needs only `libsecpol.so.1`, `libc.so.6`, `libgcc_s.so.1` (so `e3_rows` may
  unset `LD_LIBRARY_PATH` before it spawns ham); `hamctrl` needs `libham.so.2` (it gets `LD_LIBRARY_PATH` from
  `e3_rows`). The owner's build links with qcc; this try is not that build.
- **Scripts up to their first refusal** (`bash --norc docs/evidence/T-07b/try-e3a.sh >
  docs/evidence/T-07b/e3/try-e3a.txt 2>&1`; last line `19 of 19 tries gave the line they should`): `build-e3a.sh`
  with no argument (usage) and with HEAD under `env -i` (refused: the repository has changes), `~/t07b-scratch/e3a`
  absent before and after; `e3a-run.sh` with a wrong image (usage) and with `e3l` (refused: no build record);
  `block-e3a.sh`'s `uses` hash equal to `e3a-run.sh`'s; `tools/loop/run-block.sh --check-only` refused only for the
  block not being in `_lead/APPROVED.txt` (its 6 run forms ok, 0 deferred); `learned.py` with no arguments (usage),
  with `--rev HEAD` (refused: not its blob at HEAD, the drafts being uncommitted), and `--trial` on T-03b's committed
  open-mode record (run `lab-20261115T183132Z`) and planted copies: as committed REFUSED (no env line); env line added
  EMPTY; planted statements OK `kept_a=2 kept_b=2 listed_c=1 left_out=4`; the policy END removed, a `};` removed,
  the errors section ended rc=1, `secpolgenerate: absent`: each REFUSED.
- Two faults of the try script itself, fixed before the recorded run: a `:` separator that two descriptions contain
  (2 false "match=no"), and the record's header listing the record's own hash while it was being written.

## 6. UNVERIFIED (not run, not checked)
- Everything on the target: whether HAM, `hamctrl` and `libham.so.2` run on this SDP's kernel and libc (R327); whether
  `libham.so.2` loads from `/data/crashlab/lib` by `LD_LIBRARY_PATH`; pidin's `-P <pid> -f aen` output (one line per
  process or per thread; the path field's form); HAM's `-s` launch as the plan read it (F-4) and which log lines HAM
  prints at `-V 4`; HAM's view of a process it attached but did not start; the launcher's steps (each step's result is
  what block A records); what secpolgenerate records for `default__ham`.
- Whether a non-root process may make the derived transition under the enforcing policy (R334): block A runs in open
  mode and cannot show a refusal (R322's lesson); block B shows it.
- `build-e3a.sh`'s and `e3a-run.sh`'s main paths: the SDP's qcc, mkqnximage and dumpifs need its licence, and QEMU's
  monitor socket needs AF_UNIX, neither available in the builder's sandbox; only their early refusals were tried.
- The previous session's suite run before f132f8f: its HEAD, R311's check and R305's check were not recorded
  (`suite-plan.txt`).

## 7. The suites
- **f132f8f's** (the previous session's, before the plan commit): copied from `build/t07b/` unchanged, summary in
  `suite-plan.txt` (host-test PASS 1628 and every tools folder, hero-test PASS 56, exits 0; the four files' hashes
  equal their f132f8f blobs).
- **This commit's**: `timeout 3700 bash --norc docs/evidence/T-07b/suite-stop1a.sh` (R311's check inside, refusing a
  shell with SDP or make variable names; `make host-test`, `make hero-test`; the hash list of this stop's files
  checked after; R305's kernel-log check). Run 1 ran beside the byte-for-byte `next-66.txt` and passed (host-test
  PASS 1628 and every tools folder, hero-test PASS 56, exits 0, 25 of 25 hashes OK after, 0 of 498 kernel-log lines
  matching R305's faults); its records are kept as `suite-stop1a-run1-*.txt` and `suite-stop1a-run1-files.sha256`.
  Section 1a's change came after it, so run 2 runs beside the files listed below; run 2's records
  (`suite-stop1a-host.txt`, `-hero.txt`, `-times.txt`, `suite-stop1a-files.sha256`) and the summary of both runs,
  `suite-stop1a.txt`, are written after this file and are not in the list below.

## 8. Files of this stop (SHA-256), but this file and run 2's suite records (section 7)
    347b044f82b543a7ea058c1122523bf611f376714baac1825f558260a5600b06  docs/evidence/T-07b/next-66.txt
    1002f82eb0589f6cb4e401601c043d9deb2cadc56f831d0b601c0f1e84d8e85b  docs/evidence/T-07b/build-e3a.sh
    161a896153fc9ac1e419da9aebdb88ef8096e3019a5857b0cb9027e28f92bb36  docs/evidence/T-07b/block-e3a.sh
    0e245f66001123f00ab8ae1415ec09cb7f73ae74ef0916986d7052d06cb2a5f8  docs/evidence/T-07b/e3a-run.sh
    367d2a982cbc2fdf39cb6d1f9f3efbed2c3b672a4800df7d03b9ba42a32f62c9  docs/evidence/T-07b/try-e3a.sh
    34636eea935a170e55a39729cebf6fe13cf90a183868d22854d5a2738f5becb1  docs/evidence/T-07b/suite-stop1a.sh
    c9cdd1488fd8e3c8ccd916437d247f2eb015e9d2837c0e15fe2c8d54a5c37e9f  docs/evidence/T-07b/e3/e3_rows.c
    eab5c3af0bb9924500f67718f1b77fc4b00318c7368b2d99e638c8f8552887bd  docs/evidence/T-07b/e3/e3_launch.c
    5b424bc321ec013d4c86b619d333ba453fab63c97d8e44047a2c68912c8acb70  docs/evidence/T-07b/e3/e3_autorun.sh
    7b747f7881a3a1765aeca6afc4d9fd572f522719ce08654f01d28a69a67259e6  docs/evidence/T-07b/e3/e3-ham.conf
    767fe484d3fa7d459120d5fd1a0c6713815e176dc1b5ac8c6848045217d6ea2f  docs/evidence/T-07b/e3/e3-type-a.txt
    4ccf7f4562162cb76e9542aeb529f21177eaf8389d24e866c11a7685b76df9a6  docs/evidence/T-07b/e3/rows-e3l.txt
    51a8c091a40cc1aaeae9819a1360a0208196342509f3a6ac9d44f6e1a1011580  docs/evidence/T-07b/e3/rows-e3.txt
    81524d74970b8ace2bbc4eda1cec9f3c8b115c3f7f850a16bb9d638d8ab69535  docs/evidence/T-07b/e3/learned.py
    eae27d50660a5e5b26cbbf4482508108124ba47379844191911a3c30022af5f9  docs/evidence/T-07b/e3/compile-try-run1.txt
    8208c8dcbb1eefacfbea70db109cbb136eb63e5299d76f0e1536dab4f0c386f7  docs/evidence/T-07b/e3/compile-try.txt
    9c13d88151941b1984ebb28d9307185bcc749341d08c318a802c1fb113df9a24  docs/evidence/T-07b/e3/link-try.txt
    cce583f56347d8eef3f6bd923f26b281c8d98be60aade4c60ac15abdf90071c0  docs/evidence/T-07b/e3/try-e3a.txt
    940ef9e3e607c2c771ed66498bd6e0bbbc87f14293e0aa0f766948dfc4206f30  docs/evidence/T-07b/suite-plan.txt
    469c761479fb0c4b534a33bd50db3c962f0e8edc809090549865ec1264039715  docs/evidence/T-07b/suite-plan-host.txt
    7202f3d102aab04303d1cdf43be24b0163d48304fafee925f83e375bbb451ed1  docs/evidence/T-07b/suite-plan-hero.txt
    b36dcc6d6042a0eddcfc9eda902ae5d0988fdce1cd02b47163ac351736087ed0  docs/evidence/T-07b/suite-plan-times.txt
    c8444ab12ffd650a5275912aa273a5b9244ceb93d58ef9605ceacee7d1465cc3  docs/evidence/T-07b/suite-plan.sh
    23b8d469d95ca7649a7b1e3995854f741137742615a31090dc7b3f295835075f  docs/evidence/T-07b/suite-plan-files.sha256
    0bbbdd68fcaac991c1235073b256eb7aeea1cb8d7718090ffc53dc4891409088  docs/evidence/T-07b/suite-stop1a-run1-host.txt
    29fee417d02bf846ecc4820af43bc170e453ae1deb57dd44d7d37324bafa3cf0  docs/evidence/T-07b/suite-stop1a-run1-hero.txt
    d09c813ad4432e5ec359b6fd15e49118c6f19065435194cbfcba0d62560e256b  docs/evidence/T-07b/suite-stop1a-run1-times.txt
    a2e6854c94747d9fc0da640ee670440812e6436e1521356fc9b9ec606e815764  docs/evidence/T-07b/suite-stop1a-run1-files.sha256
`e3/rows-e3.txt` is block B's row list (stop 1b); block A's build does not read it.
