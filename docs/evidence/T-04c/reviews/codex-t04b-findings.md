# T-04b test-correctness findings

## F-1 — HIGH — A6 accepts a false matrix controller source hash

- Location: `host/a6_check.py:1341-1346` (`matrix_manifest_problems`).
- Reproducer: Copy `docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z` to `audit-repros/runs/`; replace only `matrix_ctl_src_sha256` in its manifest with 64 zeroes, update `deploy-manifest.sha256` and `env.txt`'s `manifest_sha256` to the new manifest hash, then run `env -u GIT_ASKPASS -u GIT_PAGER python3 -I host/a6_check.py audit-repros/runs --only matrix-reference-20261117T223046Z`.
- Expected: A6 FAIL because 64 zeroes are not the SHA-256 of `target/controllers/reference.c` at the run commit (or its recorded blob).
- Actual: exit 0, `A6 PASS run=matrix-reference-20261117T223046Z` and `A6 PASS (1 run(s) checked, 0 failed)`. The check validates the source hash's shape but never recomputes it or compares it with the named Git blob. This lets a matrix record falsely attest which controller source was built.

## F-2 — HIGH — Freeze check misses a modified tracked lab file marked skip-worktree

- Location: `host/freeze_check.py:104-108` (`changed`).
- Reproducer: In the isolated `audit-repros/freeze-mini` Git repository, commit `Makefile` as the freeze commit; commit `docs/evidence/T-04b/lab-freeze.txt` naming it; run `git update-index --skip-worktree Makefile`; change `Makefile` from `@true` to `@echo changed`; then run `env -u GIT_ASKPASS -u GIT_PAGER python3 -I host/freeze_check.py audit-repros/freeze-mini T-04b` from the main repository.
- Expected: exit 1 and `lab_freeze_changed_files=1`, since the working lab Makefile differs from the freeze commit.
- Actual: exit 0 and `lab_freeze_changed_files=0`. `git diff <freeze> -- <paths>` honors the index's skip-worktree bit, and `git ls-files --others` cannot catch a tracked file. A frozen lab file can change without invalidating a matrix build.

## F-3 — HIGH — Transcript checker ignores bracket-form tool calls and reports VALID

- Location: `docs/evidence/T-04b/tools/transcript_check.py:176-195` (`TOOLS_RE` and `calls_of`).
- Reproducer: `audit-repros/hidden-call.jsonl` contains one `custom_tool_call` named `exec` with `input` `const secret = await tools["exec_command"]({cmd:"cat /etc/passwd",workdir:"/scratch"}); const ok = await tools.exec_command({cmd:"pwd",workdir:"/scratch"}); text(ok.output);`. Run `python3 -I docs/evidence/T-04b/tools/transcript_check.py audit-repros/hidden-call.jsonl /scratch`.
- Expected: INVALID for a read outside `/scratch`, or UNREADABLE because the checker cannot parse a tool call.
- Actual: exit 0, only `CALL ... pwd`, then `transcript check: VALID ... (1 agent call(s) read; 0 reach(es) outside /scratch; 0 unreadable)`. The regex sees only dotted `tools.exec_command(` syntax and accepts the partially parsed `exec` call.

## F-4 — MEDIUM (host test path) — Descriptor sweep passes with an inheritable high descriptor open

- Location: `target/include/lab_fd.h:49-59` (Linux fallback for `lab_fd_next`).
- Reproducer: Compile and run `audit-repros/fd_limit.c` with `cc -I. -o audit-repros/fd_limit audit-repros/fd_limit.c && audit-repros/fd_limit`. It opens `/dev/null`, duplicates it to fd 1000 without `FD_CLOEXEC`, then lowers the soft `RLIMIT_NOFILE` to 64 before calling `lab_fd_cloexec_from(3, &low, 1, &s)`.
- Expected: the sweep finds fd 1000 and marks it close-on-exec, or refuses to spawn. The descriptor is open and inheritable.
- Actual: `high=1000 open=1 cloexec=0 sweep_rc=0 found=1 marked=1` and `exec_child_has_high=1`. The fallback stops at the current `_SC_OPEN_MAX` and never sees an already open descriptor above it. This is a false pass in the host implementation used by `tests/host/fd_chain_host.c`; QNX uses the separate `ConnectServerInfo` path, which this reproducer does not test.

## F-5 — MEDIUM — Handback succeeds while leaving numeric account IDs in the redacted transcript

- Location: `docs/evidence/T-04b/tools/agent_handback.py:46-49` (`account_values`).
- Reproducer: `audit-repros/handback/session.jsonl` contains `{"type":"session_meta","payload":{"creator_account_id":123456789,"creator_user_id":987654321}}`. With one regular file in `audit-repros/handback/output/`, run `python3 -I docs/evidence/T-04b/tools/agent_handback.py audit-repros/handback --transcript audit-repros/handback/session.jsonl`, then inspect `audit-repros/handback/transcript.redacted.jsonl`.
- Expected: both account values are redacted, or the handback refuses, per its rule to replace every value of those JSON keys before writing.
- Actual: exit 0 and a handback SHA-256 are printed, while the redacted transcript still contains both numbers unchanged. `account_values` collects only nonempty strings, so numeric JSON values bypass both redaction and the final leftover check.

## F-6 — HIGH — Agent preflight overlooks session files behind a `.codex` symlink

- Location: `docs/evidence/T-04b/tools/agent_preflight.py:131-146` (the `.codex` search).
- Reproducer: Run `python3 audit-repros/preflight_link_repro.py`. Its fixture has `agent-home/.codex` symlinked to readable `archive/` containing `sessions/old.jsonl`. The script sets the synthetic repo, mirror and owner-home to mode 000, invokes preflight with `--runas ''`, then restores their modes.
- Expected: FAIL because the agent can read `agent-home/.codex/sessions/old.jsonl`, an earlier Codex session file forbidden by check 7.
- Actual: the file is readable through the link, but preflight exits 0 with `CHECK PASS no earlier Codex session file ... (0 found)` and `every CHECK passed`. GNU `find` does not descend through a command-line symlink without a follow-links option.

## F-7 — LOW — Package check accepts an extra forbidden directory

- Location: `docs/evidence/T-04b/tools/listing.py:21-34` and `docs/evidence/T-04b/tools/package_check.py:116-124`.
- Reproducer: Copy `docs/evidence/T-04b/packages/ai-scene/` and its adjacent `ai-scene.sha256` to `audit-repros/package/`, add an empty `audit-repros/package/ai-scene/checker/`, then run `python3 -I docs/evidence/T-04b/tools/package_check.py ai-scene audit-repros/package/ai-scene`.
- Expected: exit 1 because the package has an extra entry named `checker`, while R107 and the package check's own rule allow only the listed package contents and forbid the checker.
- Actual: exit 0 and `package check (ai-scene): every CHECK passed`. `listing.make` lists regular files only; an empty directory contributes no entry to the allowed-name or committed-listing comparisons. This lets an agent-visible extra directory or its name escape the package inventory.

## F-8 — HIGH — A6 accepts nonexistent lab and checker freezes in a matrix manifest

- Location: `host/a6_check.py:1347-1354` (`matrix_manifest_problems`).
- Reproducer: Copy `docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z` to `audit-repros/freeze-runs/`; change `lab_freeze` and `checker_v5` in its manifest to 40 zeroes while leaving their `*_changed_files=0` lines; update `deploy-manifest.sha256` and `env.txt`'s `manifest_sha256`; run `env -u GIT_ASKPASS -u GIT_PAGER python3 -I host/a6_check.py audit-repros/freeze-runs --only matrix-reference-20261117T223046Z`.
- Expected: A6 FAIL because neither all-zero value names a commit, so the claim that lab and checker files were unchanged since their freezes is false.
- Actual: exit 0 and `A6 PASS (1 run(s) checked, 0 failed)`. A6 checks only that each field looks like a 40-hex commit and pairs with a zero changed-file count; it does not validate the commit or compare the run's lab and checker blobs with it. A matrix record can therefore claim a clean frozen lab or checker without a valid freeze.

## Checked boundary and limits

- A direct missing-row attack was refused. After removing `TEST M5` from a copied matrix `serial.log`, A6 exited 1 and reported `0 TEST lines for M5`, a summary count mismatch, and no M5 TEST verdict. I did not find a missing-row false PASS.
- `python3 -I docs/evidence/T-04b/tools/test_tools.py` passed: 42 tests, 0 failures.
- QNX `qcc` is unavailable in this environment. I did not build or execute the target runner, boundary probe, or matrix in QNX, so I cannot say whether a controller starts with an unintended descriptor on the target. F-4 proves the Linux fallback can pass with one; its QNX path remains untested.
- I did not run a live agent attempt or verify the owner's recordings, account values, or external scratch isolation. The tool findings use local synthetic inputs. I did not run the full host-test, lab, or sim suites.

