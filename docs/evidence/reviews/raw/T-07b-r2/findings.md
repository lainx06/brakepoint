# Running T-07b-r2 findings

Commit: `806a35b7694bd2526579f69f98041ae9c46bcd3c`

| ID | Target | Status | Effect | File:line |
|---|---|---|---|---|
| B1 | Scenario readers | CONFIRMED | missed refusal | `target/include/run_faults.h:152` |
| B2 | Scenario readers | CONFIRMED | missed refusal | `target/include/run_faults.h:152` |
| B3 | Scenario readers | CONFIRMED | missed refusal | `target/include/run_faults.h:152` |
| B4 | Scenario readers | CONFIRMED | missed refusal | `target/include/run_faults.h:165` |
| A1 | Launcher path swap | CONFIRMED | wrong run | `target/runner/ham_launch.c:228` |

Build: `gcc -std=c11 -O2 -I target/include -o .breaker/probes/sim_host tests/host/sim_host.c` and `gcc -std=c11 -O2 -I target/include -o .breaker/probes/run_faults_host tests/host/run_faults_host.c` from `.breaker/scratch`. Run: `python3 -I -B .breaker/probes/probe_b.py`. The script and its generated inputs are under `.breaker/scratch/.breaker/probes/`.

- B1, embedded NUL: `nul_after_f8 simd rc=2 ERR line 11: byte 0x00 is not printable ASCII`; `nul_after_f8 runner rc=0 F8 declared=1 contract=5 at=300`. With NUL before F8, simd refuses and runner reports `F8 declared=0`. The runner must refuse the same bytes before starting anything. Fix: pass the byte length into `rf_read_f8`, validate NUL and all bytes, and stop using `strchr`/`strlen` as a file boundary.
- B2, byte cap: `over_4096 simd rc=2 ERR the file is over 4096 bytes`; `over_4096 runner rc=0 F8 declared=1 contract=5 at=300`. The runner must refuse a file simd cannot accept. Fix: check the byte limit in the runner's reader before interpreting F8.
- B3, missing final newline: `no_final_newline simd rc=2 ERR the last line does not end with \\n`; `no_final_newline runner rc=0 F8 declared=1 contract=5 at=300`. Fix: require the same final newline in the runner's reader.
- B4, F8 range: `f8_zero simd rc=2 ERR ... f8_at_tick='0'`; `f8_zero runner rc=0 F8 declared=1 contract=5 at=0`; `f8_at_end simd rc=2 ERR ... not before ticks_total=600`; `f8_at_end runner rc=0 ... at=600`. Fix: validate `1 <= f8_at_tick < ticks_total` before the runner starts a row.

- A1, path swap: compiled the unedited `target/runner/ham_launch.c` with the host wrappers in `.breaker/scratch/.breaker/probes/launch_wrap.c` and the honest secpol stub in `honest_secpol.c` (build command in the final report). Wrote a valid scratch configuration with `restart_line=/x/reference`; the stub maps that path to `reference.image`. Ran `PROBE_CONF=.breaker/probes/launch.conf PROBE_DIR=.breaker/probes/records PROBE_EXEC_FILE=.breaker/probes/reference.image LD_LIBRARY_PATH=.breaker/probes/honest PROBE_SWAP=1 .breaker/probes/ham_launch /x/reference`. The controlled `getuid` call after config and argv checks swaps the mapped image. Output: `SWAP configured path now holds unconfigured_controller`; `EXEC requested=/x/reference file_content=unconfigured_controller actual_type=default__ctl uid=1000 gid=1000`. The record says `result=exec`. It should execute the configured controller image. Fix: pin the controller executable's identity with an opened descriptor and execute that descriptor, or detect replacement against the runner's expected hash immediately before execution using an atomic handoff.
