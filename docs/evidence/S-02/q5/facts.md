# Stop Q5 facts (E8's policy-generation stop). Each with its source. No QEMU, no SDP tool run. Drafted by a fork of
# this session; F-Q5-6 and F-Q5-7 were read again by this session in the two help pages (stop-q5.md section 2).

Help pages are under `~/qnx800/target/qnx/usr/help/eclipse/plugins/` (written `<help>/` below), read as text.

## How QNX 8.0 does policy generation
- **F-Q5-1 mkqnximage's `--secpol=open` is policy generation.** "`open`: The system is being run with policy
  generation. In this mode, by default, all processes are unconstrained." With `--policy=<file>` in open mode the
  policy is the base: "you have the choice of using a policy or not, depending on whether you want to generate a policy
  from scratch or from an existing one." (`<help>/com.qnx.doc.security.system/topic/manual/mkqnximage_secpol.html`.)
  No separate "generate" option is named there.
- **F-Q5-2 What open mode adds** (same page): secpolgenerate is started before secpolpush; `libsecpol-gen.so.1` is
  used in place of `libsecpol.so.1` (a process-manager symlink); its config and the binary base policy go in
  `/data/var/secpol`.
- **F-Q5-3 Where the output goes and its form.** `/dev/secpolgenerate/` holds `policy`, `unused` and `errors`. With a
  base policy, `policy` shows "only new rules that are needed that weren't in the initial policy" (same page).
  Committed example of exactly that form: `docs/evidence/T-03b/runs/lab-20261115T183132Z/serial.log` lines
  14256-14311 (open mode over the lab policy: a header comment with the policy id, `# === Rules for type <t> ===`
  comments, `allow ... { ... };` statements, `# mount_point ... <path>;` comment lines; the errors file one line per
  error with pid, uid and type). The lab already printed these from its autorun (`target/image/autorun.sh` 75-81,
  147-153).
- **F-Q5-4 secpolgenerate's own options** (`<help>/com.qnx.doc.neutrino.utilities/topic/s/secpolgenerate.html`):
  "To allow changes from an existing policy in the generated policy, you must use either the -u or -t option." Which
  options mkqnximage's open image passes is UNVERIFIED (not read; T-03b's two open runs did record new rules over a
  base policy, so it works in the lab's image).
- **F-Q5-5 Do not apply the output blindly** (mkqnximage_secpol.html): "you shouldn't apply changes indicated by
  secpolgenerate blindly". Basis for a read stop between the learning run and the enforced build.

## The clash this stop must face (a reading of docs, UNVERIFIED until a run)
- **F-Q5-6 secpolgenerate itself attaches `/dev/name/local/_tracelog`,** the name E8's monitor failed to attach (F-E8-2).
  The page "System monitoring using secpolgenerate"
  (`<help>/com.qnx.doc.security.system/topic/manual/using_secpolgenerate_secure_system.html`) gives the minimum rules
  for secpolgenerate's own type: abilities `nonroot pathspace mem_phys prot_exec interrupt:2147418112 io trace
  map_fixed public_channel`, `allow_attach secpolgen_t /dev/secpolgenerate/...;` and
  `allow_attach secpolgen_t /dev/name/local/_tracelog;`.
- **F-Q5-7 A second trace monitor fails beside a running secpolgenerate.** mkqnximage_secpol.html: running
  `secpolgenerate -c /data/var/secpol/config -N` on an open image prints "secpolgenerate: tracelog_monitor likely
  failed ..." and "failed to run trace_monitor", "because another instance of secpolgenerate was already running".
- **F-Q5-8 name_attach of a taken name fails.** `name_attach()` errors include "EEXIST The specified path already
  exists" (`<help>/com.qnx.doc.neutrino.lib_ref/topic/n/name_attach.html`). F-Q3-4: libsecpolev imports `name_attach`
  and holds the string "failed to attach to /dev/name/local/_tracelog: %s".
- **Reading (UNVERIFIED):** in the open-mode learning image secpolgenerate holds `_tracelog` from early boot, so the
  monitor's `secpolev_init()` is expected to fail there (EEXIST or EBUSY), before it uses the trace abilities. Then
  the learning run records at most what the monitor tried before that, and the enforced copy would lack the rest
  (see design Q-Q5-1). This is the clash F-Q3-4 named, with secpolgenerate in tracelogger's place.

## Types and how a process gets one
- **F-Q5-9 `default` is type ID 0.** "The type name default is reserved, must be declared only if it is referenced, and
  is associated with type ID 0. QNX strongly recommends that you don't use default as the type for any process."
  (`<help>/com.qnx.doc.security.system/topic/manual/secpol_language.html`.) The lab policy declares and uses it
  (`target/secpol/lab-policy.txt` 20, 79-103).
- **F-Q5-10 `on -T type`** "Runs the command as a given type ... The procmgr ability PROCMGR_AID_SETTYPEID controls the
  ability of a process to specify a type ID when creating a new process from itself."
  (`<help>/com.qnx.doc.neutrino.utilities/topic/o/on.html`.) mkqnximage starts services this way
  (mkqnximage_secpol.html: `on -T slogger_t -u 21:21 slogger2 ...`).
- **F-Q5-11 settypeid and gain_priv.** "Types with the settypeid ability can switch to the types specified by that
  ability"; a non-root process that gains privileges by switching needs `gain_priv` (secpol_language.html). The lab
  policy grants `settypeid:devb_t__run` to devb_t (lab-policy.txt 152) and no settypeid to `default`.
- **F-Q5-12 Whether `on` keeps its pid for the command** is not stated: "The on command does not survive the launch of
  the process"; "The on utility exits with the exit status of command" (on.html). UNVERIFIED; the Q5 autorun signals
  the pid the monitor prints of itself (`E8MON start pid=`), so it does not depend on it.
- **F-Q5-13 How the monitor runs today** (`docs/evidence/S-02/scratch/e8_autorun.sh` 50): `LD_LIBRARY_PATH=$D/lib
  "$D/bin/e8_monitor" 64 100 ... &`, started by the autorun, which post_startup runs as root
  (`target/image/post_start.custom`). Its type is taken as `default` (R311 Q-Q3-3); no run printed it.
- **F-Q5-14 The lab images print `e8 secpolgenerate: absent`** (E8's two runs, `e8/e8.md` section 4): the enforcing image (`--secpol=secure`)
  has no secpolgenerate, so a learning run needs an open image.
- **F-E8-2 (accepted as a lead, R314):** the lab policy's one `allow_attach` rule for `default` names only
  `/dev/sim/motor`, `/dev/sim/lidar`, `/dev/sim/log`, `/dev/sim/ctl` (lab-policy.txt 80-85).
- **F-Q5-15 No local page names secpolev** (F-Q3-3, unchanged): the monitor's needed abilities can't be read from a
  libsecpolev page. The nearest documented set is F-Q5-6's (a program that also attaches `_tracelog` and reads the
  kernel trace).
