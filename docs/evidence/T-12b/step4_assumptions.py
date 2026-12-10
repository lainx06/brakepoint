#!/usr/bin/env python3
"""step4_assumptions.py: throwaway, not product code, not a checker (T-12b plan step 4; plan section 2.5, Requirement
4.A, docs/spec-v1.md "Requirement 4.A Every timing statement and its assumptions"): for every committed run folder
checker-v8-pre judges (docs/evidence/*/runs/lab-* and matrix-* with a serial.log, the folders T-12's A4 reads), which
committed record holds each per-run assumption Requirement 4.A names, and its value:

    python3 -I -B docs/evidence/T-12b/step4_assumptions.py

  qemu_version   env.txt `qemu_version=`
  accelerator    env.txt `accelerator=` (else `accel=`), and the QEMU command's `-accel` in commands.txt
  vcpus          the QEMU command's `-smp` in commands.txt (the `qemu:` line)
  host           env.txt `host_os=` and `host_kernel=`
  icount         the QEMU command's `-icount` in commands.txt; "none in the command" when the command has none
  ktrace_rows    ktrace.txt's `ktrace_rows=` (the rows kernel tracing was on for); "not recorded" without ktrace.txt
A value no record holds is printed "not recorded". Reads HEAD's blobs only (git cat-file), each checked non-empty.
One line per folder, then per assumption the number of folders that record it, and last `ASSUMPTIONS folders=<n>`.
Facts only: no verdict. Exit 0, or 1 when a folder's env.txt or commands.txt is missing."""
import re
import subprocess
import sys


def git(*args):
    p = subprocess.run(["git", "--no-replace-objects"] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"})
    return p.returncode, p.stdout


def blob(path):
    rc, data = git("cat-file", "blob", "HEAD:" + path)
    return data.decode("utf-8", "replace") if rc == 0 and data else None


def key(text, name):
    got = [l[len(name) + 1:].rstrip("\r") for l in (text or "").split("\n") if l.startswith(name + "=")]
    return got[0] if len(got) == 1 else None


def main(argv):
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    rc, out = git("ls-files", "-z", "--", "docs/evidence/*/runs/*/serial.log")
    folders = sorted(p[:-len("/serial.log")] for p in out.decode().split("\0")
                     if re.search(r"/(lab-|matrix-)[^/]*/serial\.log$", p))
    counts, problems = {}, []
    for d in folders:
        env, cmd, kt = blob(d + "/env.txt"), blob(d + "/commands.txt"), blob(d + "/ktrace.txt")
        if env is None or cmd is None:
            problems.append("%s: no env.txt or commands.txt" % d)
            continue
        qemu = [l for l in cmd.split("\n") if l.startswith("qemu: ")]
        q = qemu[0] if len(qemu) == 1 else ""
        smp = re.findall(r"(?:^| )-smp ([0-9]+)(?= |$)", q)
        acc = re.findall(r"(?:^| )-accel ([a-z]+)(?= |$)", q)
        icount = re.findall(r"(?:^| )-icount ([^ ]+)", q)
        vals = {
            "qemu_version": key(env, "qemu_version") and "env.txt: " + key(env, "qemu_version"),
            "accelerator": (key(env, "accelerator") or key(env, "accel")) and "env.txt: %s; commands.txt -accel %s" % (
                key(env, "accelerator") or key(env, "accel"), ",".join(acc) or "none"),
            "vcpus": smp and "commands.txt -smp %s" % ",".join(smp),
            "host": key(env, "host_os") and "env.txt: %s; %s" % (key(env, "host_os"), key(env, "host_kernel") or
                                                                 "host_kernel not recorded"),
            "icount": q and ("commands.txt -icount %s" % ",".join(icount) if icount else
                             "commands.txt: none in the command"),
            "ktrace_rows": key(kt, "ktrace_rows") is not None and "ktrace.txt: %s" % (key(kt, "ktrace_rows") or
                                                                                    "(none)"),
        }
        print("RUN %s" % d)
        for name, v in vals.items():
            print("    %-12s %s" % (name, v or "not recorded"))
            counts[name] = counts.get(name, 0) + (1 if v else 0)
    for name in ("qemu_version", "accelerator", "vcpus", "host", "icount", "ktrace_rows"):
        print("RECORDED %s %d of %d" % (name, counts.get(name, 0), len(folders)))
    for p in problems:
        print("PROBLEM %s" % p)
    print("ASSUMPTIONS folders=%d" % len(folders))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
