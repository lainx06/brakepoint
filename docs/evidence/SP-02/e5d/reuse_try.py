#!/usr/bin/env python3
"""SP-02 stop 1: seed tries of docs/evidence/SP-02/e5d/reuse_check.py (a new read check, R317 item 4). Every line it
prints is a try, never a record.

Each case plants a copy of the scratch folder's five files under build/sp02/reuse-try/<case>/ (a fixed path that must
not exist; the large image files are symbolic links to the real ones unless the case changes them, so nothing under
~/s02-scratch is written) and runs reuse_check.py on it with --scratch (and --head or --tree where the case says), one
change per case. A case is ok when reuse_check's last line and its set of failed checks are exactly the expected ones.
Usage (repository root): python3 -I -B docs/evidence/SP-02/e5d/reuse_try.py
Last line: reuse_try=PASS (N cases) only if every case is ok.
"""

import os
import re
import shutil
import subprocess
import sys

CHECK = "docs/evidence/SP-02/e5d/reuse_check.py"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))))
WORK = os.path.join(ROOT, "build", "sp02", "reuse-try")
REAL = os.path.join(os.path.expanduser("~"), "s02-scratch", "q4c")
FILES = ["records/build-q4c.txt", "records/clone-deploy-manifest.txt", "image-e5c/output/ifs.bin",
         "image-e5c/output/disk-qemu.vmdk", "image-e5c/output/disk-qemu"]
TREE_FILES = ["docs/evidence/S-02/q4c/e5-run-q4c.sh", "docs/evidence/S-02/scratch/e5c_gate.py",
              "docs/evidence/S-02/scratch/e5_gate.py"]
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": os.path.expanduser("~")}


def plant(case, change=None):
    d = os.path.join(WORK, case)
    for rel in FILES:
        os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
        if change and rel in change:
            data = change[rel]
            if data is not None:
                with open(os.path.join(d, rel), "xb") as f:
                    f.write(data)
        else:
            os.symlink(os.path.join(REAL, rel), os.path.join(d, rel))
    return d


def plant_tree(case, path, data):
    t = os.path.join(WORK, case, "tree")
    for rel in TREE_FILES:
        os.makedirs(os.path.dirname(os.path.join(t, rel)), exist_ok=True)
        with open(os.path.join(ROOT, rel), "rb") as f:
            b = f.read()
        with open(os.path.join(t, rel), "xb") as f:
            f.write(data if rel == path else b)
    return t


def real(rel):
    with open(os.path.join(REAL, rel), "rb") as f:
        return f.read()


def run(args):
    p = subprocess.run([sys.executable, "-I", "-B", CHECK] + args, cwd=ROOT, stdin=subprocess.DEVNULL,
                       capture_output=True, env=ENV, timeout=600)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace").split("\n")


def main():
    if os.path.lexists(WORK):
        print("reuse_try=STOPPED %s exists (remove it first)" % WORK.replace(ROOT + "/", ""))
        return 2
    os.makedirs(WORK)
    rec = real("records/build-q4c.txt")
    man = real("records/clone-deploy-manifest.txt")
    e5 = open(os.path.join(ROOT, TREE_FILES[2]), "rb").read()
    cases = [
        ("s0_planted_copy", {}, [], set(), []),
        ("s1_record_byte_added", {"records/build-q4c.txt": rec + b"# planted\n"}, [], {"record"},
         [r"sha256 WRONG", r"last_line WRONG", r"trial ok", r"ktrace_rows ok", r"commit ok"]),
        ("s2_record_two_trial_lines", {"records/build-q4c.txt": rec.replace(b"trial=SAME\n", b"trial=SAME\ntrial=SAME\n")},
         [], {"record"}, [r"sha256 WRONG", r"last_line ok", r"trial WRONG \['trial=SAME', 'trial=SAME'\]"]),
        ("s3_record_rows_M5", {"records/build-q4c.txt": rec.replace(b"e5c_ktrace_rows=none", b"e5c_ktrace_rows=M5")},
         [], {"record"}, [r"ktrace_rows WRONG \['e5c_ktrace_rows=M5'\]", r"trial ok"]),
        ("s4_ifs_other_bytes", {"image-e5c/output/ifs.bin": b"not the image\n"}, [], {"image"},
         [r"e5c_ifs WRONG", r"e5c_vmdk ok", r"e5c_disk ok", r"clone_manifest ok"]),
        ("s5_disk_missing", {"image-e5c/output/disk-qemu": None}, [], {"image"},
         [r"e5c_disk WRONG \S+ sha256=no file", r"e5c_ifs ok"]),
        ("s6_manifest_byte_changed", {"records/clone-deploy-manifest.txt": man[:-2] + b"X\n"}, [], {"image"},
         [r"clone_manifest WRONG", r"e5c_disk ok"]),
        ("s7_head_before_the_build", {}, ["--head", "4ca846a"], {"since", "scripts"},
         [r"reuse\.since=FAIL .*outside them 4 \['Makefile', 'host/build_tools\.py'", r"e5c_gate\.py WRONG .*at head absent"]),
        ("s8_tree_e5_gate_changed", {}, "TREE", {"scripts"},
         [r"e5_gate\.py WRONG at 0c8112a 77b52010d0b25bbb, at head 77b52010d0b25bbb, tree (?!77b52010)", r"e5c_gate\.py ok"]),
        ("s9_record_commit_unknown", {"records/build-q4c.txt": rec.replace(b"commit=5d4586bd8e0d65c645b3f63ff2a1a4e5810f1d1d",
                                                                          b"commit=" + b"0" * 40)},
         [], {"record", "since"}, [r"commit WRONG \['commit=0{40}'\]", r"reuse\.since=FAIL \$ git diff --name-only 0{40} HEAD \(exit 128\)"]),
    ]
    print("reuse_try: %s sha256 via reuse_check's own first line; planted under build/sp02/reuse-try/ (TRY: not a "
          "record)" % CHECK)
    ok = []
    for name, change, extra, want, must in cases:
        d = plant(name, change)
        args = ["--scratch", os.path.relpath(d, ROOT)]
        if extra == "TREE":
            args += ["--tree", os.path.relpath(plant_tree(name, TREE_FILES[2], e5 + b"# planted\n"), ROOT)]
        else:
            args += extra
        rc, lines = run(args)
        last = [l for l in lines if l][-1] if any(lines) else ""
        failed = {m.group(1) for l in lines for m in [re.match(r"^reuse\.(\w+)=FAIL ", l)] if m}
        want_last = "reuse=YES" if not want else "reuse=NO " + " ".join(n for n in ("record", "image", "since",
                                                                                    "scripts") if n in want)
        missing = [p for p in must if not any(re.search(p, l) for l in lines)]
        good = (failed == want and last.startswith(want_last + " ") and rc == (0 if not want else 1) and not missing
                and all("(TRY: not a record)" in l for l in lines if l))
        ok.append(good)
        print("case %s: want failed=%s last=%r and %d named parts; got failed=%s rc=%d last=%r%s -> %s (TRY: not a "
              "record)" % (name, sorted(want), want_last, len(must), sorted(failed), rc, last[:60],
                           "" if not missing else " missing %s" % missing, "ok" if good else "WRONG"))
        for l in lines:
            if re.match(r"^reuse\.\w+=FAIL ", l):
                print("    %s" % l)
    shutil.rmtree(WORK)
    v = "PASS" if ok and all(ok) else "FAIL"
    print("reuse_try=%s (%d cases) (TRY: not a record)" % (v, len(ok)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
