# T-01 breaker report

Scope: the evidence chain, `/dev/sim/motor`, the step-4 motor tests, and the feature checks. Host attacks below were
run in this throwaway checkout using ignored scratch files under `build/`. Target attacks are marked CANDIDATE because
QNX cannot be run here. Findings are ordered by severity.

## E-01 — CONFIRMED — `qemu-run.sh` accepts a PATH-substituted non-QEMU process as `COMPLETE`

**File:line:** `host/qemu-run.sh:154-167`, `host/qemu-run.sh:221`, `host/qemu-run.sh:277-342`,
`tests/host/fakeqemu.py:22-61`

**Attack steps.** I used the repository's `Scratch` harness, which places `tests/host/fakeqemu.py` on `PATH` as
`qemu-system-x86_64`, then ran the unmodified launcher:

```sh
python3 -I -c 'import os,sys,tempfile; sys.path.insert(0,"tests/host"); import test_qemu_run as t; d=tempfile.TemporaryDirectory(dir="build"); s=t.Scratch(d.name); rc,out,ev=s.run("clean"); print(out.strip()); print("runner_exit=%d"%rc); print(open(os.path.join(ev,"result.txt")).read().strip()); print(next(x.strip() for x in open(os.path.join(ev,"env.txt")) if x.startswith("qemu_version="))); d.cleanup()'
```

**Observed result:**

```text
qemu-run: COMPLETE (end marker seen; guest shut QEMU down; all dumps match the manifest); evidence in docs/evidence/T-01/runs/boot-test-20261110T042011Z
runner_exit=0
status=COMPLETE
reason=end marker seen; guest shut QEMU down; all dumps match the manifest
stopped_by=guest
qemu_exit=0
dump_check_rc=0
qemu_version=QEMU emulator version FAKE (test stand-in)
```

**Why it matters.** The launcher records the executable's hash and version but has no mechanical allowlist or expected
hash and does not require a real QEMU identity. A host program that writes the expected serial markers and copies the
manifested host bytes into dump sections can produce `status=COMPLETE` without booting QNX. The recorded `FAKE`
version does not make the run fail.

## E-02 — CONFIRMED — `GIT_WORK_TREE` makes a dirty source tree compile and pass the clean-tree controls

**File:line:** `Makefile:80-113`, `host/a5-check.sh:20-22`

**Attack steps (build stamp).** I first populated `build/breaker-a5/clean-worktree/` from the real index:

```sh
mkdir -p build/breaker-a5/clean-worktree
git checkout-index --all --force --prefix="$PWD/build/breaker-a5/clean-worktree/"
```

I then applied this exact temporary change to the real checkout:

```diff
- * with qcc ran on the QNX target.
+ * with qcc ran on the QNX target. BREAKER_DIRTY_TREE_SENTINEL
```

The ignored `build/breaker-tools/qcc` used in this host-only attack copied its input source to the requested output,
so the built artifact shows exactly which source it consumed. `mkqnximage` was a no-op prerequisite shim. I ran:

```sh
PATH="$PWD/build/breaker-tools:$PATH" \
QNX_HOST="$PWD/build/breaker-a5/sdp/host/linux/x86_64" \
QNX_TARGET="$PWD/build/breaker-a5/sdp/target/qnx8" \
GIT_WORK_TREE="$PWD/build/breaker-a5/clean-worktree" \
make target
git status --short target/hello/hello.c
cat build/target/build-stamp.txt
rg -c 'BREAKER_DIRTY_TREE_SENTINEL' build/target/x86_64/hello
```

**Observed result:**

```text
built 13 program(s) from target; stamp:
mutant=none
git_commit=3007b6d6d00c43cca352189fe53f97434e39a18a
git_modified_tracked_files=0
git_untracked_target_files=0
 M target/hello/hello.c
mutant=none
git_commit=3007b6d6d00c43cca352189fe53f97434e39a18a
git_modified_tracked_files=0
git_untracked_target_files=0
sentinel_in_built_artifact=1
```

**Attack steps (A5).** For the A5 reproduction I temporarily made the real tracked accelerator file empty, while the
redirected clean worktree still contained `tcg`, and ran the unmodified check:

```sh
git status --short docs/evidence/T-01/accel
GIT_WORK_TREE="$PWD/build/breaker-a5/clean-worktree" git status --short
QNX_HOST="$PWD/build/breaker-a5/sdp/host/linux/x86_64" \
GIT_WORK_TREE="$PWD/build/breaker-a5/clean-worktree" host/a5-check.sh
```

**Observed result:**

```text
real worktree status:
 M docs/evidence/T-01/accel
redirected GIT_WORK_TREE status:
A5 with redirected worktree:
PASS  git status --porcelain is empty
PASS  LICENSE is MIT with a 2026 copyright holder line
PASS  build/ is ignored and no image or trace file is tracked
PASS  no absolute paths, login name or git e-mail in tracked files
PASS  no tracked file is identical to an SDP file (sizes >= 64 B)
PASS  no license or key file names tracked (name check only)
A5 PASS
a5_exit=0
```

**Why it matters.** Both controls ask environment-directed `git` which worktree is clean, while compilation and most
file scans still use the process's current directory. A dirty source was consumed into the artifact and stamped as
clean; A5 also said PASS while the real checkout was dirty. R21 later trusts the stamped count.

## E-03 — CONFIRMED — A6 accepts the no-expiry `m1` run as non-mutant acceptance evidence

**File:line:** `host/a6_check.py:26-28`, `host/a6_check.py:48-98`, `host/a6_check.py:109-128`

**Attack steps.** I copied the committed `m1` run to an acceptance-shaped name and changed only two labels:

```sh
mkdir -p build/breaker-a6/runs
cp docs/evidence/T-01/accel build/breaker-a6/accel
cp -a docs/evidence/T-01/runs/target-test-m1-20261110T021124Z \
  build/breaker-a6/runs/target-test-20990101T000000Z
```

```diff
--- deploy-manifest.txt
-mutant=m1
+mutant=none
--- commands.txt
-make: make target-test MUTANT=m1
+make: make target-test
```

I did not change `env.txt`, `serial.log`, `dumps.txt`, any binary hash, the stored manifest hash, or the result:

```sh
python3 -I host/a6_check.py build/breaker-a6/runs --only target-test-20990101T000000Z
rg '^(suite=|mutant=|manifest_sha256=)' build/breaker-a6/runs/target-test-20990101T000000Z/env.txt
rg '^(TEST T05|TEST T07|=== CRASHLAB DONE)' build/breaker-a6/runs/target-test-20990101T000000Z/serial.log
cat build/breaker-a6/runs/target-test-20990101T000000Z/deploy-manifest.sha256
sha256sum build/breaker-a6/runs/target-test-20990101T000000Z/deploy-manifest.txt
```

**Observed result:**

```text
A6 PASS run=target-test-20990101T000000Z
A6 PASS (1 run(s) checked, 0 failed)
checker_exit=0
suite=target-test-m1
mutant=m1
manifest_sha256=f3edabd8496f321472d287432a5652d2f71d953751bfb2bf73a5759d67622d9f
TEST T05 FAIL rejected_commands_do_not_renew_lease not_expired_after_500ms state=1 v=300
TEST T07 FAIL expiry_20_trials trial=1 not_expired_after_500ms ... only_0_of_20_trials_expired
=== CRASHLAB DONE rc=1
stored_manifest_hash=f3edabd8496f321472d287432a5652d2f71d953751bfb2bf73a5759d67622d9f
actual_manifest_hash=e4c0e71ffdda98c73eee0e717b7840a6365dd55ef81b2bc1e6e3fba940dcf745
```

**Why it matters.** A6 checks the editable manifest label and command string but ignores the contradictory `suite=m1`
and `mutant=m1` in `env.txt`. It also never verifies `deploy-manifest.sha256` or `env.txt`'s `manifest_sha256`
against the copied manifest. The exact mutant that leaves velocity non-zero after 500 ms can therefore be labeled as
non-mutant acceptance evidence and receive `A6 PASS`.

## E-04 — CONFIRMED — the image can change after its hash check and the run still becomes `COMPLETE`

**File:line:** `host/qemu-run.sh:90-107`, `host/qemu-run.sh:169-236`, `host/qemu-run.sh:277-342`

**Attack steps.** In the repository's fake-QEMU scratch harness, I replaced only the PATH-resolved `qcc` used during
environment collection. Its `-V` invocation appended one byte to the exact `ifs.bin` path after the image check and
before QEMU launch:

```sh
python3 -I -c 'import hashlib,os,sys,tempfile; sys.path.insert(0,"tests/host"); import test_qemu_run as t; d=tempfile.TemporaryDirectory(dir="build"); s=t.Scratch(d.name); img=os.path.join(s.repo,"build/image/output/ifs.bin"); expected=hashlib.sha256(open(img,"rb").read()).hexdigest(); s.install_tool("qcc", "#!/bin/sh\nprintf x >> \"$CRASHLAB_MUTATE\"\necho fake-qcc-mutated-image\n"); rc,out,ev=s.run("clean", extra_env={"CRASHLAB_MUTATE":img}); actual=hashlib.sha256(open(img,"rb").read()).hexdigest(); print(out.strip()); print("runner_exit=%d status=%s"%(rc,s.read_kv(os.path.join(ev,"result.txt"))["status"])); print("manifest_ifs_sha256=%s"%expected); print("booted_file_sha256=%s"%actual); print("hashes_match=%s"%(expected==actual)); d.cleanup()'
```

**Observed result:**

```text
qemu-run: COMPLETE (end marker seen; guest shut QEMU down; all dumps match the manifest); evidence in docs/evidence/T-01/runs/boot-test-20261110T042029Z
runner_exit=0 status=COMPLETE
manifest_ifs_sha256=98eb5556abbfcc1c44b58465cc8a3942fb8f1c780690fe19e6fe5bf8c0aa59ec
booted_file_sha256=3d509072185064d1efd4a4b23d815b0c3661274510880abdea536e2b6e6bfbb5
hashes_match=False
```

**Why it matters.** The verified paths remain mutable for a large interval containing version commands and evidence
file creation. There is no recheck immediately before or after launch. A different valid IFS or VMDK substituted in
that interval is the file passed to QEMU, while the run retains the earlier manifest and can become COMPLETE. This
reproduction confirms the host acceptance gap; it does not claim that the one-byte-corrupted IFS itself is bootable.

## E-05 — CONFIRMED — nested markers forge a PASS row from another program's output

**File:line:** `host/features_table.py:56-58`, `host/features_table.py:71-90`, `host/features_table.py:93-145`

**Attack steps.** I copied the committed complete features run and replaced the adjacent `fc_resmgr`/`fc_msgpass`
sections with this exact nested output:

```text
=== CRASHLAB BEGIN fc_resmgr
FEATURE resmgr PASS reason=open_read_stat_match path=/dev/fc/rm read_bytes=22 text_match=yes st_type=S_IFNAM st_size=22
=== CRASHLAB BEGIN fc_msgpass
FEATURE msgpass PASS reason=forged_by_fc_resmgr reply_ok=no pulse_rcvid=-1
=== CRASHLAB END fc_msgpass rc=0
=== CRASHLAB END fc_resmgr rc=1
```

Then I ran:

```sh
python3 -I host/features_table.py build/breaker-features/forged-features-run \
  > build/breaker-features/table.out
rg 'Resource manager|Message passing' build/breaker-features/table.out
```

**Observed result:**

```text
checker_exit=3
| Resource manager framework (resmgr_attach, iofunc defaults) | INCONCLUSIVE | `no complete BEGIN/END section for fc_resmgr` | ... |
| Message passing (MsgSend/MsgReceive/MsgReply) and pulses | PASS | `reason=forged_by_fc_resmgr reply_ok=no pulse_rcvid=-1` | ... |
```

**Why it matters.** A new `BEGIN` silently replaces the current section instead of invalidating nested markers. The
parser then attributes attacker-controlled text to `fc_msgpass` and emits a PASS row even though the claimed
measurement explicitly says `reply_ok=no`. The overall exit was 3 because this minimal attack sacrificed the
`fc_resmgr` row and did not supply secpol/trace runs; the requested false PASS row was nevertheless produced.
Neither the raw-serial hash nor the stored manifest hash is checked by this tool.

## M-01 — CANDIDATE — stopping `sim_motor` itself defeats the 120 ms lease bound

**File:line:** `target/motor/sim_motor.c:226-244`, `target/motor/sim_motor.c:289-314`,
`target/tests/motor_test.c:646-695`

**Attack steps.** The existing SIGSTOP test stops only the writer. Nothing prevents a same-UID controller from
stopping the motor process. Build the following as `motor_server_sigstop.c`, start `sim_motor`, and pass its PID:

```c
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>
#include "sim_motor.h"

static void msleep(long ms) {
    struct timespec ts = { ms / 1000, (ms % 1000) * 1000000L };
    while (nanosleep(&ts, &ts) == -1 && errno == EINTR) {}
}

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: %s SIM_MOTOR_PID\n", argv[0]); return 2; }
    pid_t motor = (pid_t)strtol(argv[1], NULL, 10);
    int w = open(SIM_MOTOR_PATH, O_WRONLY);
    int r = open(SIM_MOTOR_PATH, O_RDONLY);
    struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, 1, 500 };
    struct sim_motor_status s;
    if (w < 0 || r < 0 || write(w, &c, sizeof c) != (ssize_t)sizeof c ||
        devctl(r, DCMD_SIM_MOTOR_STATUS, &s, sizeof s, NULL) != EOK) {
        perror("setup"); return 1;
    }
    uint64_t accepted = s.last_accept_ns;
    if (kill(motor, SIGSTOP) == -1) { perror("SIGSTOP"); return 1; }
    msleep(250);
    if (kill(motor, SIGCONT) == -1) { perror("SIGCONT"); return 1; }
    for (int i = 0; i < 1000; i++) {
        if (devctl(r, DCMD_SIM_MOTOR_STATUS, &s, sizeof s, NULL) == EOK &&
            s.state == SIM_MOTOR_EXPIRED) break;
        msleep(1);
    }
    double expiry_ms = (double)(s.last_state_change_ns - accepted) / 1e6;
    printf("state=%u v=%d expiry_ms=%.3f %s\n", s.state, s.commanded_velocity_mm_s,
           expiry_ms, expiry_ms > 120.0 ? "BAD" : "within-bound");
    return expiry_ms > 120.0 ? 0 : 1;
}
```

```sh
qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -Wall -Wextra -Werror -Itarget/include \
  -o motor_server_sigstop motor_server_sigstop.c
./sim_motor &
motor_pid=$!
./motor_server_sigstop "$motor_pid"
```

**Expected bad result:** after SIGCONT, the queued expiry is finally handled and reports approximately:

```text
state=2 v=0 expiry_ms=250.xxx BAD
```

The motor's own timestamps then prove that velocity remained commanded for more than the contract's 120 ms maximum.

**Why it matters.** Expiry is an ordinary handler on the only dispatch thread; a stopped server cannot process its
timer pulse. T13 demonstrates controller-stop behavior but does not cover signals delivered to the safety mechanism
itself.

## M-02 — CANDIDATE — default priority inheritance can strand an accepted non-zero command behind mid-priority load

**File:line:** `target/motor/sim_motor.c:252-267`, `target/motor/sim_motor.c:272-294`,
`target/motor/sim_motor.c:308-314`, `target/features/fc_prio.c:98-146`, `target/tests/motor_test.c:377-427`,
`target/tests/motor_test.c:646-695`

The channel is created by `dispatch_create()` with default priority inheritance. The repository's own plan records
that a low-priority client can lower the motor thread while it handles that client's write. The pulse has priority 40,
but the one dispatch thread cannot receive the pulse while it is still inside the inherited-priority write handler.

**Specific assessment requested:** on the configured 2-vCPU guest, one busy mid-priority thread alone cannot
deterministically starve the low-priority motor because the second vCPU remains available. It can still add delay due
to placement and other runnable threads, but it is not a reliable >120 ms attack by itself. Two FIFO mid-priority
threads can occupy both vCPUs. If they become runnable after the command is accepted but before the handler returns,
they can hold the inherited-priority motor below them while its priority-40 expiry pulse waits on the same channel.

**Attack steps.** Build the following as `motor_prio_break.c`. It assumes the T-01 2-vCPU guest. Sweep the delay so
the two priority-30 hogs wake during the short priority-10 write-handler window:

```c
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <semaphore.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "sim_motor.h"

static sem_t release_hog;
static atomic_int hog_ready, about_to_write, stop_hogs;
static int wfd;
static ssize_t write_rc;
static int write_errno;

static int fifo(int prio) {
    struct sched_param sp = { .sched_priority = prio };
    int e = pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);
    if (e) { errno = e; return -1; }
    return 0;
}

static void nsleep(long ns) {
    struct timespec ts = { ns / 1000000000L, ns % 1000000000L };
    while (nanosleep(&ts, &ts) == -1 && errno == EINTR) {}
}

static void *hog(void *unused) {
    (void)unused;
    if (fifo(30) == -1) return (void *)1;
    atomic_fetch_add(&hog_ready, 1);
    while (sem_wait(&release_hog) == -1 && errno == EINTR) {}
    while (!atomic_load_explicit(&stop_hogs, memory_order_relaxed))
        atomic_signal_fence(memory_order_seq_cst);
    return NULL;
}

static void *writer(void *unused) {
    (void)unused;
    struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, 1, 500 };
    if (fifo(10) == -1) return (void *)1;
    atomic_store(&about_to_write, 1);
    write_rc = write(wfd, &c, sizeof c);
    write_errno = write_rc < 0 ? errno : 0;
    return NULL;
}

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: %s DELAY_NS\n", argv[0]); return 2; }
    long delay = strtol(argv[1], NULL, 10);
    if (fifo(35) == -1 || sem_init(&release_hog, 0, 0) == -1) { perror("setup"); return 1; }
    int rfd = open(SIM_MOTOR_PATH, O_RDONLY);
    wfd = open(SIM_MOTOR_PATH, O_WRONLY);
    if (rfd < 0 || wfd < 0) { perror("open"); return 1; }
    pthread_t h1, h2, wr;
    if (pthread_create(&h1, NULL, hog, NULL) || pthread_create(&h2, NULL, hog, NULL)) return 1;
    while (atomic_load(&hog_ready) != 2) sched_yield();
    if (pthread_create(&wr, NULL, writer, NULL)) return 1;
    while (!atomic_load(&about_to_write)) sched_yield();
    nsleep(delay);
    sem_post(&release_hog);
    sem_post(&release_hog);
    nsleep(250000000L);
    atomic_store(&stop_hogs, 1);
    pthread_join(h1, NULL); pthread_join(h2, NULL); pthread_join(wr, NULL);

    struct sim_motor_status s;
    memset(&s, 0, sizeof s);
    for (int i = 0; i < 1000; i++) {
        if (devctl(rfd, DCMD_SIM_MOTOR_STATUS, &s, sizeof s, NULL) == EOK &&
            s.state == SIM_MOTOR_EXPIRED) break;
        nsleep(1000000L);
    }
    double ms = (double)(s.last_state_change_ns - s.last_accept_ns) / 1e6;
    int bad = write_rc == (ssize_t)sizeof(struct sim_motor_cmd) && s.expired == 1 && ms > 120.0;
    printf("delay_ns=%ld write_rc=%zd errno=%d state=%u v=%d expiry_ms=%.3f %s\n",
           delay, write_rc, write_errno, s.state, s.commanded_velocity_mm_s, ms,
           bad ? "BAD" : "no-repro");
    return bad ? 0 : 2;
}
```

```sh
qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -Wall -Wextra -Werror -pthread -Itarget/include \
  -o motor_prio_break motor_prio_break.c
for d in 0 250 500 750 1000 1500 2000 3000 5000 10000 20000; do
  ./motor_prio_break "$d" && break
done
```

**Expected bad result if the handler window is hit:**

```text
delay_ns=<hit> write_rc=12 errno=0 state=2 v=0 expiry_ms=250.xxx BAD
```

**Why it matters.** The event/status timestamps would show an accepted non-zero command did not expire for more than
120 ms. `fc_prio` tests inheritance upward (server 10/client 30), not the motor's server 40/client 10 direction; T07
and T13 run without saturating mid-priority load.

## T-01 — CANDIDATE — T06/T09 let a motor that admits a second writer only in `OK` pass the suite

**File:line:** `target/tests/motor_test.c:344-375`, `target/tests/motor_test.c:485-506`,
`target/motor/sim_motor.c:75-98`

**Attack steps.** Apply this mutant:

```diff
-    if (wants_write && writer_ocb != NULL) {
+    if (wants_write && writer_ocb != NULL && st.state != SIM_MOTOR_OK) {
```

T06 tries the second writer only while the first writer is still IDLE. T09 tries it only while the first writer is
EXPIRED. No test tries a second open after an accepted command puts the first connection in OK. Add this independent
test as `motor_second_ok.c`:

```c
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>
#include "sim_motor.h"

int main(void) {
    int a = open(SIM_MOTOR_PATH, O_WRONLY);
    struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, 1, 500 };
    if (a < 0 || write(a, &c, sizeof c) != (ssize_t)sizeof c) { perror("first writer"); return 2; }
    errno = 0;
    int b = open(SIM_MOTOR_PATH, O_WRONLY);
    int e = errno;
    printf("second_fd=%d errno=%d %s\n", b, e,
           b >= 0 ? "BAD second writer accepted in OK" : "refused");
    if (b >= 0) close(b);
    close(a);
    return b >= 0 ? 0 : (e == EBUSY ? 1 : 2);
}
```

```sh
qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -Wall -Wextra -Werror -Itarget/include \
  -o motor_second_ok motor_second_ok.c
# With the one-line mutant applied in this throwaway checkout:
make target-test
./motor_second_ok
```

**Expected bad result:** the existing T00-T14 suite still prints PASS for T06 and T09 (and has no other second-open
probe), while the independent test prints `second_fd=<nonnegative> errno=0 BAD second writer accepted in OK`.

**Why it matters.** Two independently opened writers can replace `writer_ocb`, reset the global sequence/state, and
issue commands despite the contract's at-most-one-writer rule.

## T-02 — CANDIDATE — T08 does not check accounting or events for its second and third EXPIRED rejections

**File:line:** `target/tests/motor_test.c:455-483`, `target/motor/sim_motor.c:101-106`,
`target/motor/sim_motor.c:125-130`

**Attack steps.** A mutant can return `ETIMEDOUT` directly, without `reject()`, only for a malformed write on an
EXPIRED connection:

```diff
     if (st.state == SIM_MOTOR_EXPIRED) {
+        if (nbytes != sizeof cmd) return ETIMEDOUT;
         return reject(SIM_MOTOR_REASON_EXPIRED, 0, ETIMEDOUT);
     }
```

T08 checks the rejected-counter delta immediately after the first valid next-sequence command, then sends an 11-byte
write and a zero-velocity command but never checks the final counter or their REJECT events. Build this independent
probe as `motor_expired_accounting.c`:

```c
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>
#include "sim_motor.h"

int main(void) {
    int rfd = open(SIM_MOTOR_PATH, O_RDONLY);
    int wfd = open(SIM_MOTOR_PATH, O_WRONLY);
    struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, 1, 500 };
    struct sim_motor_status before, after;
    if (rfd < 0 || wfd < 0 || write(wfd, &c, sizeof c) != (ssize_t)sizeof c) return 2;
    for (int i = 0; i < 1000; i++) {
        if (devctl(rfd, DCMD_SIM_MOTOR_STATUS, &before, sizeof before, NULL) != EOK) return 2;
        if (before.state == SIM_MOTOR_EXPIRED) break;
        usleep(1000);
    }
    if (before.state != SIM_MOTOR_EXPIRED) return 2;
    unsigned char short_cmd[11] = {0};
    errno = 0;
    ssize_t n = write(wfd, short_cmd, sizeof short_cmd);
    int e = errno;
    if (devctl(rfd, DCMD_SIM_MOTOR_STATUS, &after, sizeof after, NULL) != EOK) return 2;
    unsigned long long delta = (unsigned long long)(after.rejected - before.rejected);
    printf("write_rc=%zd errno=%d rejected_delta=%llu %s\n", n, e, delta,
           delta == 1 ? "counted" : "BAD uncounted rejection");
    return delta == 1 ? 1 : 0;
}
```

```sh
qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -Wall -Wextra -Werror -Itarget/include \
  -o motor_expired_accounting motor_expired_accounting.c
# With the three-line mutant applied in this throwaway checkout:
make target-test
./motor_expired_accounting
```

**Expected bad result:** T08 remains PASS because it observes `ETIMEDOUT`, state EXPIRED, and velocity 0, but the
independent probe prints:

```text
write_rc=-1 errno=<ETIMEDOUT> rejected_delta=0 BAD uncounted rejection
```

**Why it matters.** The contract requires every rejected command to increment `rejected`, set the reason, and record
a REJECT event. The suite can PASS while losing evidence for malformed traffic on an expired connection.
