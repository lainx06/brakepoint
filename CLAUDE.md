# Crash-Test Lab (working name): builder rules

## Scope
- docs/CONTEXT.md decides scope. docs/WORKFLOW.md is the process. Work only on the task card you are given.
- Post a plan before writing code and wait for the lead's OK (the owner relays it).
- One card per session.

## Honesty
- Verdicts: PASS / FAIL / INCONCLUSIVE only, each with its scope and assumptions. A test never proves anything:
  never write PROVEN or verified. Never write safe, secure, guaranteed, certified or real-time in code, output or
  docs (on an RTOS, be strictest about "real-time").
- Timing results are "in emulation, under these assumptions", followed by the assumption list.
- The checker judges the simulated plant's own records only: the robot's motion, and (from checker-v2, R100) the
  plant devices' records of which process was given or refused the motor; never the controller's own messages.
  Missing or incomplete evidence is INCONCLUSIVE, never PASS. The checker contains no AI and no network calls.
- Every claim in a report comes with the command that produced it and its output. Mark anything not run or not
  verified as UNVERIFIED. Say "none known in what has been tested", never "no bugs".
- Never change an expected output to match an observed one without a stated reason.
- An unrequested change may only make checks stricter, and comes with tests.
- Show every fix red first (the bug reproduced), then green, both from clean builds.
- Never edit fixtures, scenarios or thresholds that define correct behaviour to make a check pass. Never edit
  tests/baseline/ (owner only).

## Safety of the machine
- Never use sudo or install anything: print the command and ask the user. Never read .env files, ~/.ssh, QNX license
  files or credentials. Never put keys, passwords or license keys anywhere.
- No network except what the card names.
- Never read stdin in a shell command (no bare `cat`, no unterminated heredocs). Put `timeout` on every background
  command, including QEMU.
- Stop jobs by PID, never `pkill -f`. Shut QEMU down cleanly at the end of every run.
- Check free disk and memory before heavy steps; stay under 20 GB of new scratch and 20 GB of memory (QEMU included).
- If QEMU can't start inside the sandbox (for example no access to /dev/kvm), stop and give the owner the exact
  command to run outside it. A block the lead has listed in `_lead/APPROVED.txt` may instead be run as one
  unsandboxed `tools/loop/run-block.sh <block>` command through the permission prompt (R219); nothing else runs
  unsandboxed that way.

## Evidence
- Evidence goes in docs/evidence/<card>/, never only /tmp.
- Record the SHA-256 of every input and of the binary that produced each result, plus the QNX SDP version, QEMU
  version, compiler version and exact command lines.
- Before any "identical / no differences" check, assert both inputs exist, are non-empty and have the expected size.
- Force a clean rebuild before red/green and mutation runs; a reused build makes the result invalid.

## Git
- Run the full test suite before every commit, with no exceptions.
- Commit locally at milestones. Never push. The owner approves every push, publication and spend.
- Never rewrite history. Never commit secrets, third-party code, absolute paths or user names.
- Copy no code from QNX samples, tutorials, wikis or the RING3 repo. Reading docs and samples is fine; cite them.

## After a pause
- Write a resume note in the home folder (`~/crashlab-resume.md`, not the repo, not /tmp) before stopping; the next
  session starts from it.

## Lessons (the owner adds rulings here; never edited by the builder)
- 2026-11-09 (R11): LICENSE carries "Copyright (c) 2026 Adnan Hossain". It is the only personal name allowed in committed files.
- 2026-11-09 (R14): notes outside the repo (resume note, memory) are convenience copies; committed files win.
- 2026-11-09: the lead reviews committed files only. Commit what you want reviewed, by explicit path.
- 2026-11-09 (T-01 M1): check that an accelerator actually works (CPU flag, /proc/misc, or a QEMU probe), not only that its device file is readable.
- 2026-11-09 (T-01 M1): hash every file an image refers to; a VMDK descriptor points at a separate data file.
- 2026-11-10 (T-01 M2): a channel that another process must connect to cannot be _NTO_CHF_PRIVATE.
- 2026-11-10 (T-01 M4): binaries built from a different path differ (debug info, build ID). To check a rebuild is unchanged, compare stripped code sections, not whole-file hashes.
- 2026-11-10 (T-01 M5): every condition a check claims to test (in comments or docs) must be in its PASS expression; show that condition failing once.
- 2026-11-10 (T-01 M5): in enforcing mode, secpol_get_type_name() returned NULL with a NULL handle; secpol_open(NULL, SECPOL_USE_AS_DEFAULT) first.
- 2026-11-10 (T-01b): serial logs keep CRLF line ends; strip the trailing \r before matching lines.
- 2026-11-10 (T-01b): acceptance scripts must check the runs the card names, not count every folder; the owner adds a card-close run.
- A test that checks a field is reset must first make the old value nonzero (T-02 m13/m14).
- A timing FAIL in a mutant run is a catch only if it comes from what the mutant changed; in emulation one late tick can exceed a limit (T-02 S5).
- Counts in a report come from a listing made for that report (ls | wc -l), never from memory.
- A script that hunts weak tests must recognise every assertion form; check its count against the test runner's total (T-02 R41).
- Never edit a tracked file between a build and its run; run notes go under build/ (T-03a U1).
- A reader's capacity limit is reported as such, never as malformed (T-03a F-1, F-2).
- Owner-close scripts must run in a plain shell: no reliance on sandbox-only variables like TMPDIR (T-03a close).
- A rule that compares two records says in the plan what happens after the run's last tick; both sides keep working there for a moment (T-05).
- A tool that must end before its output is read is ended explicitly and judged by its exit status, never assumed to end by itself (T-05).
- When a page cannot be seen on the build machine, turn the drawing into data (a display list) and test the data; the look stays UNVERIFIED until someone has seen it (T-05).
- A red/green script runs its harness on the old code before it is trusted: an old page can fail for the harness's reasons (T-05).
- Try an acceptance script once before committing it; its own faults look like findings (T-05).
- The rule against editing tracked files while a build or QEMU run is in progress covers evidence scripts too; draft under build/ and apply after the run (T-03c run 1).
- Run the suite, read its result, then commit in a separate step; never chain them in one command or write a test count before it is printed (T-03c).
- A record of every open a device grants needs a value for each kind of open it can grant, including a connect with neither read nor write (a stat); test that case on the host before the run (T-03c).
- Never `make -n` a target whose recipe calls $(MAKE): GNU make runs those lines even under -n (with .ONESHELL, the whole recipe). Read the recipe, or try it in a scratch repository with fake tools (T-04b R136).
- A "same code" check compares what uses the code, not the header alone; seed one change to show the check sees it (T-04b).
- A file that goes into an agent's package is checked for what it names (the card, rulings, lab files) before the lab freezes, not only by its file name (T-04b F-1).
- A child inherits every descriptor not opened close-on-exec, and dup2 keeps the original: open with O_CLOEXEC and close the original after dup2 (T-04b F-3).
- Archive each agent attempt's folder and the agent's session files before the next attempt, and have the read check refuse anything left; an attempt can read whatever its user can read (T-04b F-4).
- Hand-backs redact the agent vendor's account ids (creator_account_id, creator_user_id) as well as paths and names; a tool that prints ids leaves those fields out (T-04b R146).
- A transcript check that cannot parse a call reports it UNREADABLE and fails closed; the lead reads it. Never loosen the check to make an attempt pass (T-04b R144, R146).
- In the sandbox, a chmod 000 folder that exists when a sandboxed command starts is masked by a tmpfs: make and remove such test folders within one command (T-04b R145).
- Record the model per agent attempt: an agent's default model can change between attempts without anyone choosing it (T-04b ai-patch-3).
- A checker cell whose applies is null is INCONCLUSIVE: decide "does not apply" by the verdict being null, as the checker does, never by a falsy applies (T-04c).
- A script that must write nothing checks its children too: a child started with sys.executable -I but no -B writes bytecode into the tree; the test hashes the whole checkout, .git included (T-04c).
- Put a test's tag first in its failure message: a harness that truncates failure texts cuts it off otherwise (T-04c).
- A mutant counts only if its named test runs: code that refuses earlier hides the test it was meant for (T-04c).
- A comparison that uses .get(key, default) with the compared value as the default compares nothing: compare against the record's own key (T-04c).

## Lessons from T-04d
- Acceptance scripts are records of their card's close commit; a later card may legitimately break them (R201).
- Before a freeze, run a labelled trial on the real target whenever a feature depends on a tool's printed output: traceprinter's real format differed from its documentation (R199, R206).
- Owner steps run in the Ubuntu terminal app, not VS Code's terminal: VS Code sets GIT_* variables, which the lab's guards refuse (R43).
- QNX System Profiler's timeline only opens trace files inside a workspace project; copy the .kev into a project first.
- Before reading values from a trace in the IDE, check the open file's name and SHA-256: an old trace with the same name was read by mistake once.

## Lessons from S-01 and P-01
- Change one variable per experiment. A QEMU option believed to be the default is still a variable: part 1b added `sleep=off` and every run it touched was confounded (R216). run-block.sh now refuses it mechanically.
- A check that searches text for a forbidden pattern must not spell the pattern itself; build it from the guard's own source or at run time (P-01, R220).
- In bash, take `rc=$?` on the line right after the command; a later `$(...)` resets `$?` (P-01 hook).
- A text guard over scripts also sees messages and format strings: try it on the real files before the block is committed (P-01 trial).
- A summary prints the verdict line, never a grep's first match: `grep -m1` showed `H0 PASS` and hid the H1/H2 FAILs (R220).
- Never rewrite a path in evidence into something it wasn't: a trial's HOME is `<trial-home>`, not `~` (R220).
- Before a repeat run with one variable changed, show the word diff of the two command lines (`git diff --no-index --word-diff a.txt b.txt`) and check it changes only that variable (S-01 report, R223).
- Before proposing a trial in the builder's sandbox, check its known limits: no AF_UNIX sockets (QEMU's `-monitor unix:` needs them) and no SDP licence check. Those runs go to the owner or to run-block.sh (S-01 report, R223).

## Lessons from P-01b
- A guard that lets a program run unchecked recognises it by its hash, never by its name: a name-only rule let a QEMU-named stand-in run untraced (R239).
- Before a shell-text reader is trusted, run it over every committed script: two reader faults were found that way (P-01b).
- `make host-test` stops at the first failing evidence folder; during a red phase, run the later folders directly so the suite record covers them (P-01b).
- A Python program that starts others passes down an ignored SIGPIPE: reset SIGPIPE and SIGXFSZ to their defaults before exec (P-01b T10).
- `next.sh` and `handoff.sh` can't run inside the builder's sandbox: ask the owner to type `! tools/loop/next.sh` or `! tools/loop/handoff.sh <file>`, and never work around the print-once rule or the mirror (R238).

## Lessons from SP-01
- A hand-off says whether an automatic compaction happened; the lead can't see the stop marker (SP-01 R254).
- A check that a file must equal its committed copy (`--final`'s `spec_at_rev=same`) can pass only after the commit: plan the close as two commits, with the suite before each (SP-01 close).
- A ruling applied "word for word" is copied by script from the committed file and checked by a diff that allows only the ruled lines, shown red on a planted copy (SP-01 stops 2, 3 and the close).
- A listing of committed records reads git's tree and blobs, never the working tree: an untracked folder sat under a `runs` folder (SP-01 stop 2).
- Before planning a test on a committed record, list that the record is committed (SP-01 stop 3: S-01's R1 serial log is not).

## Lessons from P-01c
- A marker a guard test checks for must not appear in the attack's own text: a refusal that prints the argv shows it (P-01c stop 1).
- In a sandboxed command, `a && b && ( c ) &` backgrounds the whole chain and the sandbox kills it when the command returns: start long runs with the tool's background option, never with `&` after a chain (P-01c stop 1).
- A check that a test file is the one a red run used compares it with the red run that held that file, not an older one (P-01c stop 2).
- A text check over a language is listed from the manual's grammar (every reserved word and expansion place), not from attacks: two holes (coproc, here-document bodies) were past seven review findings and a 20-form probe (P-01c R260).

## Lessons from T-01c
- A trial of an owner script covers each branch the owner's run takes: the owner builds with the SDP's make, the sandbox has only the system's (R270).
- A script that reads step commands from files reads them before changing directory and refuses an empty command: `bash -c ""` exits 0 and looks like a passed step (T-01c baseline rehearsal, run 1).
- A text scan for the login name matches whole words: a substring scan flags `porcelain` (T-01c stop 3).
- Owner steps that change the repository are one command each; a `cp && git add && git commit` chain is split (R271).

## Lessons from T-04g
- bash's `read` drops a NUL byte without a message and `mapfile` cuts the line at it: a list read by either is refused when it holds one (T-04g F3).
- A test that must win a race against the code under test can be made deterministic with a program the test puts first on PATH, where that code finds the program there (T-04g G2, G4-G7).
- Never point `TMPDIR` into the repository for a test try: a test that looks for its scratch path in a record fails for that reason alone (T-04g, T-01c T14).
- A listing made for evidence prints no git author: the author is the login name (T-04g).
- In bash, `GROUPS=x make` changes nothing, because bash's own `GROUPS` array ignores the assignment: set such a variable for a test from Python or with `env` (t01c-r1 triage, R273).

## Lessons from T-01d
- A make variable given on the command line is make text: it runs when first expanded. Fix every assignment with `override` and read an input with `$(value NAME)` before using it; a variable's origin is readable only before the Makefile's own assignment (T-01d M1, M7).
- A check in a prerequisite can be skipped with `make -o NAME` or `-W NAME`, and neither shows in MAKEFLAGS: a check that must hold runs inside the recipe (T-01d P1).
- A parse-time `$(shell ...)` has the caller's PATH even when the recipes have a fixed one: name its programs by full path (T-01d, T-01c T16).
- Try a make behaviour on both makes, the system's 4.3 and the SDP's 4.4.1, before relying on it: 4.4.1 reads a MAKEFLAGS `-f` file from the environment instead of the Makefile (T-01d A5 trial).
- Before planning a change to a file, check whether the owner's baseline guards it; if it does, the plan includes the owner's baseline steps (T-01d A7).
- With Python 3.12, `unittest -v` prints a test with subTests as a bare line and the subTests under it, and an assert's message follows unittest's own text unless `longMessage = False`: parsers read both, and tests set it so the tag comes first (T-01d).
- A ruling that a NEXT cites is committed before that NEXT is printed: the builder reads the repository, not the mirror's drafts (R278).

## Lessons from T-01e
- Every probe and test that runs make, env or a tool runs with an environment built for it (`env -i` plus the named variables it needs), never the session's own; no command is used whose output can include the environment's values (list names with `compgen -e`). `env` given options but no command prints the whole environment: a probe that pastes text into a command keeps the command whole (T-01e plan section 10, R282 condition 3).
- An environment variable's *name* is text too: make's `$(.VARIABLES)` lists a name holding `$(...)`, and a recipe that pastes names runs it. Check names against a plain pattern before any line pastes them (T-01e D1g).
- A value substituted into a program's text (`sed "s#$HOME#~#g"`) is program text for that program: replace it as data (`python3 -I`, `str.replace`) (T-01e D1h, R282 Q5).
- bash runs `/etc/bash.bashrc` and `~/.bashrc` for a `-c` command when SHLVL is unset or 0 and stdin is a socket, or when SSH_CLIENT is set; `-p` does not stop it. Recipes use `--norc`, and bash takes long options only before the single-letter ones (T-01e R283 Q3).
- A fact measured at two values is stated as those values, not as a range between them (T-01e, stop-fix.md's SHLVL).
- When a new check refuses earlier than an old test's step, the old test stops reaching the later check: keep that check exercised by a test of its own, and show the test failing on a mutant (T-01e R283 Q1, B2s).

## Lessons from T-01f
- A mutant's search text is tried against the source before the run: plan text that quotes a fragment of a string literal with the literal's own quote marks matches nothing (T-01f M2; the script's one-place check caught it).
- A committed document that spells a guard's search pattern trips the guard as a script would: describe the pattern in words (T-01f stop-a5.md; A5 item 4 searches every tracked file but host/a5-check.sh, host/a5-check.sh 84 and 148, read, not run on such a file).
- A diff of a file that holds a guard's pattern is made with GNU `diff -U0`, not `git diff`: git's hunk header quotes the nearest "function" line, which can be the pattern line (T-01f fix-proposal.diff).
- A parser of `unittest -v` result lines runs the tests with `-W ignore::ResourceWarning`: a warning printed between a test's name and its result splits the line (T-01f stop-fix.md).
- When a new check that runs first makes an old test case unreachable for the older check, the stop gives the proof that no input reaches it; the case then expects the new check's exact line, shown red on the old code, and the older check stays exercised by another case that a mutant passes (T-01f R289, E2u).
- GNU make: `$(foreach)` joins empty results with spaces, so `$(strip)` a list before `ifneq ($(list),)`; both 4.3 and 4.4.1 keep `--eval` in the raw MAKEFLAGS as the reference ` $(-*-eval-flags-*-)`, not its text; `-p` prints the database, the environment's values included, even when a parse-time `$(error)` stops make (T-01f plan, block trials).

## Lessons from T-04f
- A plan's command order is checked against every recorded fact about the environment each command needs: T-01d had recorded that the suite's scratch builds refuse the real SDP's make, and the README ran the suite after loading it (T-04f A7 run 1, R295).
- A trial that can't reproduce a step's environment (the sandbox has no SDP) names that step UNVERIFIED with the reason, not only the steps it skipped (T-04f A7 run 1).
- Before planning a doc edit, search tools, packages and their checks for the doc's file name too, not only tests: a committed package's check pinned two docs byte for byte through a table of paths (T-04f F2).
- A check run as an inline script leaves no record of its code: commit the script and make the record from it (T-04f stop a7b).

## Machine-fault rule (R305)
- On the owner's machine (EXPO on): `git fsck --full` before each push and each card close; a suite run that crashes or reports a corruption (segmentation or protection fault, zlib or pack error, a hash that does not match its record) is rerun once, both runs recorded, and the commit waits for a clean run; a second such fault on another day means EXPO off before more heavy runs (R305).

## Lessons from T-01g
- A new refusal is tried against every documented use of what it checks before it is committed: T-01d's duplicate-name
  check refused the calibration build that `host/matrix_input.py` names as allowed, and no test built that case (T-01g).
- A builder session starts in a shell that has not loaded the SDP; before a suite the builder checks `compgen -e` for
  QNX_ names (R311, T-01g).
- While a timing block runs (S-02 E5), nothing else loads the machine: the builder may read and write, but runs no
  suite, build or test until the block ends (R318).

## Lessons from S-02
- A pass condition names the runs it covers (for example `mutant=none`) before it runs, or deliberate mutation runs
  decide it (R300).
- An exclusion is written from a real output of the tool, never its documentation's example, and leaves lines out by
  their exact form, never by a prefix (R307).
- A compile check cannot catch an API-order fault: compare a scratch resource manager's call order with simd's before
  it boots (`dispatch_context_alloc()` before `resmgr_attach()` gave EINVAL, R308).
- A plan's "X lacks Y" cites a search of the whole file; a plan to trace a row checks that the row calls the tracing
  hooks (F7, F-Q3-1).
- A learning (open-mode) run cannot show a need its own mode serves another way, and names a library reports in one
  mode are tried in the verdict's mode before a reading matches on them (R322, F-Q5b-1).
- Kernel-log times map to UTC from the journal's boot list, not the clock minus `/proc/uptime`: the WSL clock moves.
- Timing runs need a quiet machine: other WSL distributions (Docker Desktop) stopped, no suite or build beside them
  (R318, R319).

## Lessons from T-07
- A source-guard mutation test that replaces the first occurrence of a text moves onto new code that repeats that
  line: write the new line differently, or anchor the mutant on unique text (T-07 M2, M3).
- A new program staged in an image needs its source in every build-chain test's scratch tree (T-07 M3).
- A committed mutant patch applied with `--fuzz=0` pins its context lines: new code goes outside them (T-07 M2).

## After a compaction (R339)
- If your context was compacted, re-read the current NEXT (its copy in the card's evidence folder), the card's rulings
  and `~/crashlab-resume.md` before the next step. State facts (hashes, rulings, results) from the files, never from
  the summary. Say "compaction: auto at <step>" in the hand-off line.


## Lessons from T-07b
- A file only the mirror holds (`_lead/APPROVED.txt`) is not in git: a read check confirms it through the committed
  ruling that names its line, never through `git show` (T-07b NEXT 82).
- Count a session's compactions from its transcript, never from memory (F-S3b-2).
- When a pinned host tool's hash stops matching, read apt's history first: an unattended upgrade can replace it between
  two runs (R347).
- QNX's policy compiler refuses a type switch by ability that would gain a right the switching type lacks: every type in
  a launcher chain that ends in the controller's type must already hold the controller's rights (R342).
- A child a QNX service spawns starts in the service's derived `run` type, not the service's own: take the types a
  policy names from a learning run (T-07b read stop S1).
- A check a target program makes on its input is tried on the committed inputs the block will give it, and a line
  another script matches whole (`grep -qx`) is tried with that script, before the owner's run (T-07b stop 1a).

## Lessons from T-15 (R355)
- A test method in tests/host has no docstring and prints nothing: `unittest -v` writes a docstring's first line, and
  a print lands, between the test's name and its result, which splits the result line the suite's parsers read; a
  measured value goes to a function the record's script calls (T-15 step 2).
- A plan written before a ruling can expect a red run the ruling removes (A7 on today's file): restate the red runs
  from the ruling before step 1.
- A card id must match `locks/card`'s pattern (`T-[0-9]{2}[a-z]?`, checker/check.py and the tests) before the card's
  first suite: a lead-chosen working title is not an id (R353).

## Lessons from T-16 (R360)
- A pass condition for "a catch moved" compares the catching check's result on both sides, not whether the inputs
  reach the changed line (T-16 mutant_moves run 1).
- Run every later step's check on a file before the commit that freezes it: the rules map, a step-2 check, found an
  uncited subsection before `target/` froze (T-16 step 1).
- A close script is written from the plan's section for it, not from the previous card's script (T-16 paths_check).
- In a builder session, WORKFLOW's baseline gate command is refused by the removal guard (`rm -rf` in `bash -c`) and
  the gate refuses a copy inside the tree: put the copy in a fixed folder under TMPDIR, without the removal, and check
  its sha256 against the committed file (T-16, R360).
- List a header's anchored test literals by script before planning a change to that header (T-16 stop 1, R358).

## Lessons from T-17 (R364)
- A seed whose path a broader rule also refuses shows nothing about its own rule: check the rule's own reason among
  those printed, and plant the rule's removal once (T-17 paths_check).
- A record names its script's sha256: rewrap or reformat an evidence script before its recorded run, never after
  (T-17 close).
- A record maker writes every environment value it is given as its name, TMPDIR's as well as HOME's: TMPDIR holds a
  temporary path (T-17 close).
- When a NEXT describes a committed mutant in other words than its definition, keep the definition and run the
  described change once as information; report both (T-17 m-p4).
- A record must never state a value that was not kept: print no line rather than a placeholder value (R363).

## Lessons from T-11 (R365-R372)
- Before planning a change to a printed line, a header, a folder or a file's tail, list by script every test and
  ruling that pins it (exact texts, folder listings, tails, line counts, byte-for-byte rulings such as R346 Q-D3), and
  plan around each (T-11 stops 3, 3c and 4; R358's lesson widened).
- No block runs `make`: images are built in the owner's command before `run-block.sh`, outside the guard, and the block
  only boots them (R370).
- Two block commands pasted together run back to back: the second starts the moment the first ends, before anyone has
  read its result. The owner is given one block command at a time (R372).
- A copy of a run's serial log for the readout can keep what the readout reads and leave out what it does not (program
  dumps), if each excerpt names its log's sha256 and a check remakes it from the original.
- Before choosing the layout of copies under a card's `runs/`, list the tests and tools that walk every card's `runs/`
  and the names they key on (`ktrace/`, `serial.log`, `deploy-manifest.txt`, `lab-` and `matrix-` folders) (T-11).
- A device's error rules are checked on the target by a probe program in the block, not left to source tests (R366
  item 7: contract_probe).

## Every NEXT (R405; the owner's addition)
Do these for every NEXT without being told; a NEXT names only what differs.
- First: `git branch --show-current` is plant-2d, master is the card's master commit, HEAD is the commit the NEXT names.
- In your next commit: the NEXT copied verbatim to `docs/evidence/<card>/next-<N>.txt` (R317 item 3).
- After a compaction: re-read the NEXT's copy, the card's rulings and the resume note's `NOW` section before the next
  step; state facts from files, never from the summary; count each compaction in the hand-off line (R339).
- Before staging: the lists search on the step's files, and read every listing it names (R388 item 2). Stage by path;
  record `index_matches_tree=YES`.
- Tests: the fast set first, stopping at the first failure, then the full suite once (R405 item 4). One commit per
  item unless the NEXT says otherwise.
- A difference from the plan or a ruling: a stop only in R405 item 1's cases; otherwise a note in the step's record
  under `Notes for the lead`, and go on.
- At a stop or the end of the NEXT: commit, `stop-<step>.md` or the step's record, hand off, wait. If the context nears
  full or the 23:40 warning comes, stop at the next committed point and hand off the last committed file (R218, R336).
- Keep the resume note's `NOW` section at most 60 lines, rewritten at each commit; older lines go to the archive.
