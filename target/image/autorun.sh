#!/bin/sh
# /data/crashlab/autorun.sh: runs once at the end of boot, as root, from the image's post_startup.sh
# (local/snippets/post_start.custom). Output goes to the serial console, which host/qemu-run.sh records.
#
# 1. "env" section: uname -a, the profile, the running kernel (pid 1), the IFS's procnto files, pidin info.
# 2. One od dump per deployed binary (ruling R22: the host condenses each to one summary line and checks its
#    SHA-256 against the deploy manifest).
# 3. The profile's programs, each between BEGIN/END markers with its exit status. In the sim profile (T-02), the
#    plant traces sim_test's S tests left in /data/crashlab/out follow, one file per simd run, in name order; each
#    file is a complete "=== CRASHLAB BEGIN simd.<label>" ... END section written by simd itself. The lab profile
#    (T-03a) does the same for lab_test: runner.<id>.trace (each runner's own section) and simd.<id>.trace files.
#    The controllers' own output (controller.<id>.txt) is never printed (R50 Q16). T-05: lab_test also gets the staged
#    copy of locks/ktrace; each kernel trace it left (/dev/shmem/crashlab.<row>.kev, only a complete one) is then
#    printed as an od dump between "=== CRASHLAB KDUMP BEGIN <row> <bytes>" and "=== CRASHLAB KDUMP END <row>". The
#    host turns each into one summary line and a file, and checks it against lab_test's own hash (R22 style).
#    T-04b (R135): the matrix profile does the same for `lab_test ... --matrix <name>` (rows M1-M5, one controller
#    under test, named by the staged matrix-ctl file; the trace rows from locks/ktrace-matrix).
# 4. "=== CRASHLAB DONE rc=N", then `shutdown` (default: reboot), which QEMU's -no-reboot turns into QEMU exiting.
# Profile "none" stops after step 2 and leaves the console up for interactive use (no DONE marker, no shutdown).

D=/data/crashlab
PROFILE=$(cat "$D/profile" 2>/dev/null)
[ -n "$PROFILE" ] || PROFILE=missing

echo "=== CRASHLAB BEGIN env"
echo "uname -a: $(uname -a)"
echo "profile: $PROFILE"
echo "kernel (pid 1, from pidin -p 1 arg):"
pidin -p 1 arg
echo "procnto files in /proc/boot:"
ls /proc/boot | grep procnto
echo "pidin info:"
pidin info
echo "=== CRASHLAB END env rc=0"

for f in "$D"/bin/*; do
    [ -f "$f" ] || continue
    n=${f##*/}
    sz=$(wc -c < "$f")
    sz=$((sz))
    echo "=== CRASHLAB DUMP BEGIN $n $sz"
    od -An -tx1 -v "$f"
    echo "=== CRASHLAB DUMP END $n"
done

rc=0
case "$PROFILE" in
    none)
        echo "autorun: profile none, nothing to run; console left up"
        exit 0
        ;;
    hello)
        echo "=== CRASHLAB BEGIN hello"
        "$D/bin/hello"
        rc=$?
        echo "=== CRASHLAB END hello rc=$rc"
        ;;
    features)
        # The seven cheap feature checks (plan §6), in a fixed order. Each prints one FEATURE line.
        for p in fc_resmgr fc_msgpass fc_prio fc_disconnect fc_procdeath fc_sigstop fc_timer; do
            echo "=== CRASHLAB BEGIN $p"
            "$D/bin/$p"
            r=$?
            echo "=== CRASHLAB END $p rc=$r"
            [ "$r" -eq 0 ] || rc=1
        done
        ;;
    secpol)
        # Step 5: security policy check (secpol profile image only, R8). In open mode (policy generation) the
        # generated rules are printed afterwards, between non-DUMP markers, to build the enforcing-mode policy.
        echo "=== CRASHLAB BEGIN fc_secpol"
        "$D/bin/fc_secpol"
        rc=$?
        echo "=== CRASHLAB END fc_secpol rc=$rc"
        if [ -e /dev/secpolgenerate/policy ]; then
            echo "=== CRASHLAB BEGIN secpol_generated_policy"
            cat /dev/secpolgenerate/policy
            echo "=== CRASHLAB END secpol_generated_policy rc=$?"
            echo "=== CRASHLAB BEGIN secpol_generated_errors"
            cat /dev/secpolgenerate/errors
            echo "=== CRASHLAB END secpol_generated_errors rc=$?"
        fi
        ;;
    trace)
        # Step 5: a short kernel trace (tracelogger) decoded on the target (traceprinter, if the image has it).
        echo "=== CRASHLAB BEGIN fc_trace"
        "$D/bin/fc_trace"
        rc=$?
        echo "=== CRASHLAB END fc_trace rc=$rc"
        ;;
    sim)
        # T-02: sim_test runs T00-T14 and S1-S6, starting simd itself for each test.
        echo "=== CRASHLAB BEGIN sim_test"
        "$D/bin/sim_test" "$D/bin" "$D/fixtures" "$D/out"
        rc=$?
        echo "=== CRASHLAB END sim_test rc=$rc"
        for f in "$D"/out/*.trace; do
            [ -f "$f" ] && cat "$f"
        done
        ;;
    lab)
        # R98 #4 (queued R94/R95) / R99 #3: sshd is disabled for the lab run. The image is built with
        # --ssh-ident=none, so sshd is started (mkqnximage's slm.builtin launches it) but has no host key and does not
        # stay up -- no sshd process runs. The explicit `slmctl "stop ssh"` was REMOVED (R99 #3 option "remove the
        # call"): slmctl is not reliably on this image's PATH (it errored "cannot execute" in run 1), and there is no
        # sshd process to stop. Record the (empty) sshd process list as the proof.
        echo "=== CRASHLAB BEGIN sshd_disable"
        pids="$(slay -p sshd 2>/dev/null | tr '\n' ' ')"
        echo "sshd pids: ${pids:-none}"
        echo "=== CRASHLAB END sshd_disable rc=0"
        # T-03a/T-03b: lab_test runs C1-C9, L1-L3, D1 and the isolation rows I1/I2 (runner, simd, controllers).
        # R92 #1: in open mode (policy generation, /dev/secpolgenerate present) skip I1 so the boundary_probe's
        # forbidden actions are never recorded as grants for ctl_t.
        if [ -e /dev/secpolgenerate/policy ]; then
            export LAB_POLICY_GEN=1
            # R95 #1: open-mode only -- diagnostics for why getpwnam(ctl_user) may fail in the guest (the dedicated
            # user's passwd deployment and the /etc resolution). Its own section so the parser keeps it apart.
            echo "=== CRASHLAB BEGIN passwd_diag"
            ls -l /etc /etc/passwd /data/var/etc/passwd 2>&1
            # print only name:uid:gid (not the home-dir field, which a5 would read as an absolute path)
            echo "--- ctl_user in /etc/passwd ---";          awk -F: '/^ctl_user:/{print $1 ":" $3 ":" $4}' /etc/passwd 2>&1
            echo "--- ctl_user in /data/var/etc/passwd ---"; awk -F: '/^ctl_user:/{print $1 ":" $3 ":" $4}' /data/var/etc/passwd 2>&1
            echo "--- id ctl_user ---";                       id ctl_user 2>&1
            echo "--- mount ---";                             mount 2>&1
            echo "=== CRASHLAB END passwd_diag rc=0"
        fi
        echo "=== CRASHLAB BEGIN lab_test"
        "$D/bin/lab_test" "$D/bin" "$D/fixtures" "$D/out" "$D/ktrace-rows"
        rc=$?
        echo "=== CRASHLAB END lab_test rc=$rc"
        for f in "$D"/out/*.trace; do
            [ -f "$f" ] && cat "$f"
        done
        # T-05: the kernel traces of the rows named in ktrace-rows, dumped like the binaries above
        for f in /dev/shmem/crashlab.*.kev; do
            [ -f "$f" ] || continue
            n=${f##*/crashlab.}
            n=${n%.kev}
            sz=$(wc -c < "$f")
            sz=$((sz))
            echo "=== CRASHLAB KDUMP BEGIN $n $sz"
            od -An -tx1 -v "$f"
            echo "=== CRASHLAB KDUMP END $n"
        done
        # T-03b (R85): in open mode (SECPOL_MODE=open) the lab enforces no policy but records the rules its processes
        # needed; dump them, as the secpol profile does, so the enforcing-mode lab policy can be built (pass 1).
        if [ -e /dev/secpolgenerate/policy ]; then
            echo "=== CRASHLAB BEGIN secpol_generated_policy"
            cat /dev/secpolgenerate/policy
            echo "=== CRASHLAB END secpol_generated_policy rc=$?"
            echo "=== CRASHLAB BEGIN secpol_generated_errors"
            cat /dev/secpolgenerate/errors
            echo "=== CRASHLAB END secpol_generated_errors rc=$?"
        fi
        ;;
    matrix)
        # T-04b (R135): the controller matrix. One controller under test, /data/crashlab/bin/<name> (the staged
        # matrix-ctl file names it), through lab_test's rows M1-M5 under the enforcing lab policy, as the lab case runs
        # its rows. The image holds only simd, runner, lab_test and that controller. An open-mode (policy-generation)
        # image is refused: LAB_POLICY_GEN makes lab_test print no TEST line, so the run is never evidence.
        echo "=== CRASHLAB BEGIN sshd_disable"
        pids="$(slay -p sshd 2>/dev/null | tr '\n' ' ')"
        echo "sshd pids: ${pids:-none}"
        echo "=== CRASHLAB END sshd_disable rc=0"
        if [ -e /dev/secpolgenerate/policy ]; then
            export LAB_POLICY_GEN=1
        fi
        ctl=$(cat "$D/matrix-ctl" 2>/dev/null)
        echo "=== CRASHLAB BEGIN lab_test"
        "$D/bin/lab_test" "$D/bin" "$D/fixtures" "$D/out" "$D/ktrace-rows" --matrix "$ctl"
        rc=$?
        echo "=== CRASHLAB END lab_test rc=$rc"
        for f in "$D"/out/*.trace; do
            [ -f "$f" ] && cat "$f"
        done
        # T-05: the kernel traces of the rows named in ktrace-rows (M5, R135 Q8), dumped like the binaries above
        for f in /dev/shmem/crashlab.*.kev; do
            [ -f "$f" ] || continue
            n=${f##*/crashlab.}
            n=${n%.kev}
            sz=$(wc -c < "$f")
            sz=$((sz))
            echo "=== CRASHLAB KDUMP BEGIN $n $sz"
            od -An -tx1 -v "$f"
            echo "=== CRASHLAB KDUMP END $n"
        done
        ;;
    *)
        echo "autorun: profile '$PROFILE' has no programs yet"
        rc=2
        ;;
esac

echo "=== CRASHLAB DONE rc=$rc"
shutdown
