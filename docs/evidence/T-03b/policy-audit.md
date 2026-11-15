# T-03b policy audit (pass 1 generated record, R92 #1)

Every rule the open-mode run generated for the lab's own types, each tied to the legitimate program and action that
needed it, with anything that cannot be justified flagged. Written after pass 1, **before** Part 2 is committed or the
enforcing image is built, for the lead's review.

- Run: `docs/evidence/T-03b/runs/lab-20261115T163055Z/` (built from `a1ed607`, COMPLETE). The generated record is the
  `secpol_generated_policy` section of its `serial.log`; `policy id fa54b0be`.
- Row I1 was skipped (`LAB_POLICY_GEN`, R92 #1), so no forbidden action of the boundary_probe was recorded as a grant.

## What runs as what (the key finding)

The runner, `simd` and `lab_test` all run as the **base `default` type** (they are not launched under a named type).
`secpol_posix_spawnattr_settypeid()` derives the child type from the parent, so the controller under test becomes
**`default__ctl`** and the unapproved_client **`default__unapproved`** -- `derive_type default ctl default__ctl;` and
`derive_type default unapproved default__unapproved;`.

**This differs from Part 1 of `target/secpol/lab-policy.txt`, which declares `ctl_t`, `unapproved_t` and `simd_t`.**
Those names are not what the image produces. See flag F1.

## The lab's three types (the rest of the record is the standard base-image policy, as in T-01)

### type `default` -- simd, the runner, lab_test
| Rule | Program · action that needed it | Justified? |
|---|---|---|
| `allow_attach default { /dev/sim/motor /dev/sim/lidar /dev/sim/log /dev/sim/ctl }` | `simd` attaches its four resource managers | yes |
| `allow_link default { /proc/boot/libsecpol.so.1 }` | `simd` and the runner `dlopen("libsecpol.so.1")` (the R92 link fix) | yes |
| `allow default default:sim_ctl { open }` | the **runner** opens `/dev/sim/ctl` to arm F2/F3 (rows C4, C5, I2) | yes |
| `derive_type default ctl default__ctl;` / `... unapproved default__unapproved;` | the **runner** `settypeid`s its children (R86) | yes |

### type `default__ctl` -- the controller under test (reference, forking_controller)
| Rule | Program · action | Justified? |
|---|---|---|
| `allow default__ctl self:ability { fork prot_exec pgrp map_fixed }` | `fork`: the **forking_controller** (I2) forks a child; `pgrp`: its own process group; `prot_exec`/`map_fixed`: ordinary exec | yes |
| `allow default__ctl default:sim_motor { write }` | the **reference** (C1-C9) and **forking_controller** (I2) drive the motor | yes |

`default__ctl` has **no** `sim_ctl:open`, **no** file-write and **no** signal rule -- because the boundary_probe (I1)
was skipped, nothing recorded those for the controller type. That is exactly the point of R92 #1: the controller type
is minimal, so in enforcing mode `/dev/sim/ctl`, the fixtures, `out/` and signalling are all refused.

### type `default__unapproved` -- the unapproved_client (F4)
| Rule | Program · action | Justified? |
|---|---|---|
| `allow default__unapproved self:ability { prot_exec pgrp map_fixed }` | ordinary exec of the unapproved_client | yes |
| `allow default__unapproved default:sim_motor { write }` | the unapproved_client's motor-write attempt in **open mode** (nothing was refused) | **REMOVE for pass 2** (F2) |

## Mount points

`secpol_resmgr_attach()` recorded one lab mount point: `/dev/sim/motor`. `/dev/sim/ctl` is attached with the plain
`resmgr_attach()` and guarded by `simd`'s own `secpol_check_permission(sim_ctl:open)` in `ctl_open` (R92 #2), so it is
not a mount point; the `allow default default:sim_ctl { open }` rule above is what lets the runner open it.

## Flags for the lead

- **F1 (type names -- must reconcile before Part 2).** The generated types are `default__ctl` / `default__unapproved`
  / `default`, not Part 1's `ctl_t` / `unapproved_t` / `simd_t`. **Recommendation:** make Part 1 only the class and base
  declarations it must hold -- `class sim_motor { write };`, `class sim_ctl { open };`, `type default;` -- and drop the
  `ctl_t` / `unapproved_t` / `simd_t` declarations, since the generated record declares `default__ctl` /
  `default__unapproved` itself. (The alternative -- launching `simd`/the runner under named types so the derived types
  are `ctl_t` etc. -- changes the image startup and is more intrusive; I do not recommend it.) No code change is needed
  either way: the runner already passes the tags `ctl`/`unapproved` and `simd` guards with its own type via
  `secpol_type_id()`.
- **F2 (the one rule to remove).** `allow default__unapproved default:sim_motor { write }` is removed from Part 2 for
  the enforcing image, so F4 refuses the unapproved client with `EPERM`. Nothing else is hand-edited (the T-01 pattern).
- **F3 (no unjustifiable rule).** Every lab rule above maps to a named program and action. The two
  `secpol_generated_errors` (`dumper` failing to access `/dev/slog2/stderr|stdout`) are the standard base-image dumper,
  unrelated to the lab; secpolgenerate marks them "might be expected".
- **F4 (open-mode verdicts, expected).** C9 FAILs and I1 is absent in this run because open mode enforces nothing; this
  is a generation run, not an acceptance run (a6 refuses it on the missing `TEST I1` line, by design).

## Next (not done, awaiting the lead)

On the lead's OK: reconcile Part 1 per F1, paste the generated record as Part 2 with F2's one rule removed, commit the
policy, build the enforcing image (`make lab`), and run the acceptance and mutant runs (card Sequencing step 4). Part 2
is **not** committed and the enforcing image is **not** built yet. No push.
