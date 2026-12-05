#!/usr/bin/python3 -I
"""sdp_stand_in.py: throwaway, not product code (T-11 step 4). Stands in for the SDP programs that
docs/evidence/T-11/build-t11.sh calls by full path (make, qcc, ntox86_64-gcc, dumpifs, mkqnximage), so that the build
script itself runs in the builder's sandbox, where the SDP's licence check fails, and its own `rec` calls write a build
record. docs/evidence/T-11/try-t11.sh copies this file to each of the five names; the name it runs under picks the
program. It is T-07b's docs/evidence/T-07b/stop3/sdp_stand_in.py with the lab image as the Makefile makes it at this
commit (`make image PROFILE=lab`), and the matrix image (`make matrix-ctl CTRL=<c> NAME=<n>` writes the controller's
name and source into a stand-in stamp file; `make image PROFILE=matrix` reads them; the manifest's
matrix_ctl_src_blob is `git rev-parse HEAD:<c>` in the clone, as the build stamp records it): for lab, stage/bin holds
one stand-in file for every program of the build (every target/<group>/*.c of the Makefile's groups hello, features,
sim, tests, runner and controllers); for matrix, simd, runner, lab_test, hog, ham_setup, ham_launch and <n>;
stage/ham/ holds three stand-in files (no T-11 check reads them, so no SDP file is copied); stage/ham.conf is
target/image/ham.conf; stage/profile (lab), stage/policy.txt (target/secpol/lab-policy.txt), stage/fixtures/,
stage/ktrace-rows (locks/ktrace) and local/snippets/post_start.custom are there as the Makefile stages them; the
data_files lines are the Makefile's for the lab profile, in its order; the manifest has the Makefile's lines in its
order. Nothing here is a QNX program or a copy of one: every output is made-up data in the shape build-t11.sh checks
(a manifest's lines, an image folder, an image listing and its extracted files, a VMDK text descriptor), and the image
files are not images. No home path is written. Exit 0 on the calls build-t11.sh makes; anything else 2.
"""

import base64
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import zlib

ME = "stand-in (T-11 step 4 try, not the SDP's)"
# the lab image's mkqnximage words (the Makefile's MKQNXIMAGE_ARGS, the same for lab and matrix), as T-07b's block A
# build record (sha256 2aa13f65...) lists them on its mkqnximage_args_ref line; stand-in data, checked here only for
# build-t11.sh's own rules
MKQ_ARGS = ["--noprompt", "--force", "--type=qemu", "--arch=x86_64", "--ssh-ident=none", "--graphics=no", "--cpu=2",
            "--ram=1G", "--secpol=secure", "--policy=stage/policy.txt", "--users=ctl_user"]
QCC_FLAGS = "-Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror -ffile-prefix-map=<repo>=."
GROUPS = ["hello", "features", "sim", "tests", "runner", "controllers"]   # the Makefile's GROUPS for lab
HAM = [("ham", "sbin/ham"), ("hamctrl", "sbin/hamctrl"), ("libham", "lib/libham.so.2")]   # the Makefile's specs
HAM_PACKAGE = "com.qnx.qnx800.target.os_services.ham 0.0.2.02005T202411230033L"


def die(msg):
    sys.stderr.write("%s %s: %s\n" % (os.path.basename(sys.argv[0]), ME, msg))
    sys.exit(2)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def write(path, data, mode=0o644):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, mode)


def now_line():
    t = time.localtime()
    z = time.strftime("%z", t)
    return time.strftime("%Y-%m-%dT%H:%M:%S", t) + z[:3] + ":" + z[3:] + "\n"


def make(args):
    if args == ["--version"]:
        print("GNU Make 4.4.1 (%s)" % ME)
        return 0
    if args == ["target"]:
        write("build/target/build-stamp.txt", ("build stamp, %s\n" % ME).encode())
        return 0
    if len(args) == 3 and args[0] == "matrix-ctl" and args[1].startswith("CTRL=") and args[2].startswith("NAME="):
        c, n = args[1][5:], args[2][5:]
        if not os.path.isfile(c):
            die("no %s" % c)
        write("build/target/matrix-ctl-stand-in.txt", ("%s\n%s\n" % (n, c)).encode())
        return 0
    if args not in (["image", "PROFILE=lab"], ["image", "PROFILE=matrix"]):
        die("unexpected arguments %r" % args)
    profile = args[1][8:]
    ctl = None
    if profile == "matrix":
        with open("build/target/matrix-ctl-stand-in.txt", encoding="utf-8") as f:
            ctl = f.read().split("\n")[:2]
    img = "build/image"
    if os.path.exists(img):
        die("build/image exists already")
    st = img + "/stage"
    bins = sorted(os.path.basename(p)[:-2] for g in GROUPS for p in glob.glob("target/%s/*.c" % g))
    if ctl is not None:
        bins = ["simd", "runner", "lab_test", "hog", "ham_setup", "ham_launch", ctl[0]]
    if not bins:
        die("no programs")
    for b in bins:
        write(st + "/bin/" + b, ("program %s, %s\n" % (b, ME)).encode(), 0o755)
    ham_lines = []
    for key, rel in HAM:
        n = rel.rsplit("/", 1)[1]
        write(st + "/ham/" + n, ("HAM file %s, %s\n" % (n, ME)).encode(), 0o755)
        with open(st + "/ham/" + n, "rb") as f:
            h = sha(f.read())
        ham_lines += ["%s_path=<QNX_TARGET>/x86_64/usr/%s" % (key, rel), "%s_sha256=%s" % (key, h),
                      "%s_package=%s" % (key, HAM_PACKAGE)]
    shutil.copy2("target/image/ham.conf", st + "/ham.conf")
    shutil.copy2("target/image/autorun.sh", st + "/autorun.sh")
    write(st + "/profile", (profile + "\n").encode())
    shutil.copy2("target/secpol/lab-policy.txt", st + "/policy.txt")
    for f in sorted(glob.glob("target/tests/fixtures/*")):
        os.makedirs(st + "/fixtures", exist_ok=True)
        shutil.copy2(f, st + "/fixtures/" + os.path.basename(f))
    shutil.copy2("locks/ktrace" if ctl is None else "locks/ktrace-matrix", st + "/ktrace-rows")
    if ctl is not None:
        write(st + "/matrix-ctl", (ctl[0] + "\n").encode())
    os.makedirs(img + "/local/snippets", exist_ok=True)
    shutil.copy2("target/image/post_start.custom", img + "/local/snippets/post_start.custom")
    df = ["[uid=0 gid=0 type=dir dperms=755] crashlab", "[uid=0 gid=0 type=dir dperms=755] crashlab/bin"]
    df += ["[uid=0 gid=0 perms=755] crashlab/bin/%s = stage/bin/%s" % (n, n) for n in sorted(os.listdir(st + "/bin"))]
    df += ["[uid=0 gid=0 perms=755] crashlab/autorun.sh = stage/autorun.sh",
           "[uid=0 gid=0 perms=444] crashlab/profile = stage/profile",
           "[uid=0 gid=0 type=dir dperms=755] crashlab/fixtures", "[uid=0 gid=0 type=dir dperms=755] crashlab/out"]
    df += ["[uid=0 gid=0 perms=444] crashlab/fixtures/%s = stage/fixtures/%s" % (n, n)
           for n in sorted(os.listdir(st + "/fixtures"))]
    df += ["[uid=0 gid=0 perms=444] crashlab/ktrace-rows = stage/ktrace-rows",
           "[uid=0 gid=0 type=dir dperms=755] crashlab/ham"]
    df += ["[uid=0 gid=0 perms=755] crashlab/ham/%s = stage/ham/%s" % (n, n) for n in sorted(os.listdir(st + "/ham"))]
    df += ["[uid=0 gid=0 perms=444] crashlab/ham.conf = stage/ham.conf"]
    if ctl is not None:
        df += ["[uid=0 gid=0 perms=444] crashlab/matrix-ctl = stage/matrix-ctl"]
    write(img + "/local/snippets/data_files.custom", ("\n".join(df) + "\n").encode())
    qh = os.environ.get("QNX_HOST", "")
    mkq = os.path.join(qh, "..", "..", "common", "bin", "mkqnximage")
    rc = subprocess.call([mkq] + MKQ_ARGS, cwd=img, stdin=subprocess.DEVNULL)
    if rc != 0:
        die("mkqnximage gave %d" % rc)
    with open("locks/ktrace" if ctl is None else "locks/ktrace-matrix", encoding="ascii") as f:
        krows = f.read().strip()
    out = ["profile=" + profile]
    if ctl is not None:
        blob = subprocess.run(["/usr/bin/git", "rev-parse", "HEAD:" + ctl[1]], capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, check=True).stdout.strip()
        out += ["matrix_ctl_name=" + ctl[0], "matrix_ctl_src=" + ctl[1], "matrix_ctl_src_blob=" + blob]
    out += ["qcc_flags=" + QCC_FLAGS,
           "mkqnximage_cmd=cd build/image && PATH=<QNX_HOST>/usr/bin:/usr/bin:/bin "
           "<QNX_HOST>/../../common/bin/mkqnximage " + " ".join(MKQ_ARGS),
           "note=" + ME, "ktrace_rows=" + krows]
    if krows != "none":
        out.append("sdp_tracelogger_sha256=" + sha(("tracelogger, %s" % ME).encode()))
    out += ham_lines
    out.append("# sha256, paths relative to build/image/")
    rels = (["stage/bin/" + n for n in sorted(os.listdir(st + "/bin"))] +
            ["stage/autorun.sh", "stage/profile", "stage/policy.txt", "stage/ktrace-rows"] +
            ([] if ctl is None else ["stage/matrix-ctl"]) + ["stage/ham.conf"] +
            ["stage/ham/" + n for n in sorted(os.listdir(st + "/ham"))] +
            ["stage/fixtures/" + n for n in sorted(os.listdir(st + "/fixtures"))] +
            ["local/snippets/" + n for n in sorted(os.listdir(img + "/local/snippets"))] +
            ["output/ifs.bin", "output/disk-qemu.vmdk", "output/disk-qemu"])
    for rel in rels:
        with open(os.path.join(img, rel), "rb") as f:
            out.append("%s  %s" % (sha(f.read()), rel))
    write("build/deploy-manifest.txt", ("\n".join(out) + "\n").encode())
    return 0


def mkqnximage(args):
    if not (os.path.isdir("stage") and os.path.isdir("local")) or os.path.exists("output"):
        die("not an image folder before its build (stage/ and local/, no output/)")
    sec = [a for a in args if a.startswith("--secpol=")]
    if len(sec) != 1 or args.count("--policy=stage/policy.txt") != 1:
        die("not one --secpol= and one --policy=stage/policy.txt")
    entries = {}
    for top in ("stage", "local"):
        for dp, dns, fns in os.walk(top):
            dns.sort()
            for n in sorted(fns):
                p = os.path.join(dp, n)
                with open(p, "rb") as f:
                    entries[p] = "sha256 %s\n" % sha(f.read())
    date = now_line()
    entries["proc/boot/build.date"] = date
    entries["proc/boot/secpol"] = sec[0][len("--secpol="):] + "\n"
    names = sorted(entries)
    write("output/ifs.bin", json.dumps({"stand_in": ME, "entries": entries}, sort_keys=True).encode())
    write("output/disk-qemu", (("disk, %s, %s" % (ME, date)).encode()).ljust(1024, b"."))
    write("output/disk-qemu.vmdk", b'# Disk DescriptorFile\nversion=1\ncreateType="monolithicFlat"\n\n'
          b'# Extent description\nRW 2 FLAT "disk-qemu" 0\n')
    write("output/build/build.date", date.encode())
    write("output/build/ifs.build", ("".join(n + "\n" for n in names)).encode())
    t = str(int(time.time()))
    users = ""
    for u in ("rootish", "ctl_user"):
        s1 = base64.b64encode(os.urandom(12)).decode()
        s2 = base64.b64encode(os.urandom(6)).decode()
        users += "%s:@S@%s@%s:%s:0:99999:7:::\n" % (u, s1, s2, t)
    write("output/build/shadow", users.encode(), 0o600)
    return 0


def dumpifs(args):
    if len(args) == 1:
        with open(args[0], "rb") as f:
            data = f.read()
        ent = json.loads(data)["entries"]
        print("   Offset     Size  Name (%s)" % ME)
        off = 0
        for n in sorted(ent):
            size = len(ent[n].encode())
            print("%9x %8x %s" % (off, size, n))
            off += size
        print("Image SHA512=" + hashlib.sha512(data).hexdigest())
        print("Image cksum=0x%x" % (zlib.crc32(data) & 0xffffffff))
        return 0
    if len(args) == 2 and args[0] == "-x":
        with open(args[1], "rb") as f:
            ent = json.loads(f.read())["entries"]
        for n in sorted(ent):
            write(n, ent[n].encode())
        return 0
    die("unexpected arguments %r" % args)


def qcc(args):
    if "-o" not in args or args.index("-o") + 1 >= len(args):
        die("no -o")
    o = args[args.index("-o") + 1]
    srcs = [a for a in args if a.endswith(".c")]
    if len(srcs) != 1 or not os.path.isfile(srcs[0]):
        die("not one .c file that exists")
    with open(srcs[0], "rb") as f:
        write(o, ("program from %s (sha256 %s), %s\n" % (srcs[0], sha(f.read()), ME)).encode(), 0o755)
    return 0


def gcc(args):
    if args != ["--version"]:
        die("unexpected arguments %r" % args)
    print("ntox86_64-gcc (%s) 0.0" % ME)
    return 0


TOOLS = {"make": make, "mkqnximage": mkqnximage, "dumpifs": dumpifs, "qcc": qcc, "ntox86_64-gcc": gcc}

if __name__ == "__main__":
    tool = TOOLS.get(os.path.basename(sys.argv[0]))
    if tool is None:
        die("run under one of the names " + " ".join(sorted(TOOLS)))
    sys.exit(tool(sys.argv[1:]))
