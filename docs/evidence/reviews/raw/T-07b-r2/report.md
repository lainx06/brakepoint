# T-07b-r2 report
Commit: 806a35b7694bd2526579f69f98041ae9c46bcd3c

| ID | Target | Status (CONFIRMED / SUSPICION) | Effect (wrong run / wrong record / missed refusal / hardening) | File:line |
|---|---|---|---|---|
| A1 | A, launcher path swap | CONFIRMED | wrong run | `target/runner/ham_launch.c:228` |
| B1 | B, embedded NUL | CONFIRMED | missed refusal | `target/include/run_faults.h:152` |
| B2 | B, file over 4096 bytes | CONFIRMED | missed refusal | `target/include/run_faults.h:152` |
| B3 | B, missing final newline | CONFIRMED | missed refusal | `target/include/run_faults.h:152` |
| B4 | B, F8 tick outside scenario | CONFIRMED | missed refusal | `target/include/run_faults.h:165` |
| E1 | E, capped restart record scan | CONFIRMED | wrong run / wrong record | `target/runner/runner.c:640` |

Targets C, D and F were closed before this turn. The supplied `.breaker/findings.md` records no findings for them, and they were not reopened.

## A1

The recorded host run used the unedited `ham_launch.c`, `.breaker/probes/launch_wrap.c` and `.breaker/probes/honest_secpol.c` in the scratch clone. The exact build command was not retained in `findings.md`; this is the recorded execution command, from `.breaker/scratch`:

```sh
PROBE_CONF=.breaker/probes/launch.conf PROBE_DIR=.breaker/probes/records PROBE_EXEC_FILE=.breaker/probes/reference.image LD_LIBRARY_PATH=.breaker/probes/honest PROBE_SWAP=1 .breaker/probes/ham_launch /x/reference
```

Output: `SWAP configured path now holds unconfigured_controller`; `EXEC requested=/x/reference file_content=unconfigured_controller actual_type=default__ctl uid=1000 gid=1000`. The launcher record said `result=exec`. After the configuration check, the file at the configured path was replaced before `execv`; the launcher then ran the replacement. It should run the configured controller image. Pin the executable identity across checking and execution, for example by opening it and executing that descriptor.

## B1–B4

The recorded commands, from `.breaker/scratch`, were:

```sh
gcc -std=c11 -O2 -I target/include -o .breaker/probes/sim_host tests/host/sim_host.c
gcc -std=c11 -O2 -I target/include -o .breaker/probes/run_faults_host tests/host/run_faults_host.c
python3 -I -B .breaker/probes/probe_b.py
```

- **B1:** `nul_after_f8 simd rc=2 ERR line 11: byte 0x00 is not printable ASCII`; `runner rc=0 F8 declared=1 contract=5 at=300`. The runner should refuse the embedded NUL. Pass the byte length to `rf_read_f8` and validate all bytes instead of treating NUL as the end of the file.
- **B2:** `over_4096 simd rc=2 ERR the file is over 4096 bytes`; `runner rc=0 F8 declared=1 contract=5 at=300`. The runner should refuse a scenario simd cannot accept. Enforce the same 4096 byte limit before interpreting F8.
- **B3:** `no_final_newline simd rc=2 ERR the last line does not end with \\n`; `runner rc=0 F8 declared=1 contract=5 at=300`. The runner should refuse it. Require a final newline in the runner reader.
- **B4:** `f8_zero simd rc=2` while `runner rc=0 ... at=0`; `f8_at_end simd rc=2 ... not before ticks_total=600` while `runner rc=0 ... at=600`. The runner should refuse both. Validate `1 <= f8_at_tick < ticks_total` before starting the row.

## E1

I ran this command from `.breaker/scratch`:

```sh
python3 -I -B .breaker/probes/probe_e.py
```

The script extracts the unedited runner's `launch_list`, `launch_pid_of`, `reap_user`, F8 record comparison, PID kill, gone check and EXIT fields into a host harness and compiles it with `gcc`. A live controller stand-in runs in its own session, as a HAM restarted controller does. The harness injects `pipe()` failure (`EMFILE`) into the source `reap_user` function, so the fallback user-wide signal fails. It adds the new launcher record after the runner's baseline scan.

```text
CASE old=63 ... SCAN count=64 selected=1 kill_sent=1 helper_ok=0 | EXIT restarted_pid=18 restarted_gone=0 alive_after_runner=0 runner_rc=0
CASE old=1024 ... SCAN count=1025 selected=0 kill_sent=0 helper_ok=0 | EXIT restarted_pid=none restarted_gone=none alive_after_runner=1 runner_rc=0
```

The script then killed and reaped the surviving stand-in. `launch_list` counts every matching record but stores only the first 64; the caller silently compares only those stored entries. The new PID can be omitted, leaving a controller in HAM's process group after runner exit when `reap_user` fails. The EXIT line also says no restart PID was found, although that controller is running. This path does **not** show `restarted_gone=1` while it is running. The host reproduction establishes the source cleanup path; QNX and HAM execution of this edge case was not run.

The runner should handle all restart records, or explicitly refuse an overflowing or failed scan and report an incomplete cleanup. It should not exit as a complete run until it has identified and ended every restarted PID or recorded that cleanup failed.

## What found nothing

The E control with 63 prior launcher records selected the new PID and sent SIGKILL; the stand-in was no longer running after the harness exited. The supplied findings record no confirmed result for C, D or F. Those closed targets were not tested again in this turn. No QNX image or QEMU run was available; E1 is a host source extraction and fault injection result.
