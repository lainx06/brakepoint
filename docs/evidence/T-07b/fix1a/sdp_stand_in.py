#!/usr/bin/python3 -I
"""sdp_stand_in.py: throwaway, not product code (T-07b NEXT 69 step 2). Stands in for the SDP programs that
docs/evidence/T-07b/build-e3a.sh calls by full path (make, qcc, ntox86_64-gcc, dumpifs, mkqnximage), so that the build
script itself runs in the builder's sandbox, where the SDP's licence check fails, and its own `rec` calls write a
build record. docs/evidence/T-07b/try-fix1a.sh copies this file to each of the five names; the name it runs under picks
the program. Nothing here is a QNX program or a copy of one: every output is made-up data in the shape build-e3a.sh
checks (a manifest's lines, an image folder, an image listing and its extracted files, a VMDK text descriptor), and
the image files are not images. No home path is written. Exit 0 on the calls build-e3a.sh makes; anything else 2.
"""

import base64
import hashlib
import json
import os
import subprocess
import sys
import time
import zlib

ME = "stand-in (T-07b NEXT 69 try, not the SDP's)"
# the matrix image's mkqnximage words, as the owner's block A build record (sha256 2aa13f65...) lists them on its
# mkqnximage_args_ref line; stand-in data, checked here only for build-e3a.sh's own rules
MKQ_ARGS = ["--noprompt", "--force", "--type=qemu", "--arch=x86_64", "--ssh-ident=none", "--graphics=no", "--cpu=2",
            "--ram=1G", "--secpol=secure", "--policy=stage/policy.txt", "--users=ctl_user"]
QCC_FLAGS = "-Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror -ffile-prefix-map=<repo>=."
BINS = ["hog", "lab_test", "reference", "runner", "simd"]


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
    if args == ["matrix-ctl", "CTRL=target/controllers/reference.c", "NAME=reference"]:
        return 0
    if args != ["image", "PROFILE=matrix"]:
        die("unexpected arguments %r" % args)
    img = "build/image"
    if os.path.exists(img):
        die("build/image exists already")
    write(img + "/local/snippets/data_files.custom", "".join(
        "[uid=0 gid=0 perms=755] crashlab/%s = stage/%s\n" % (p, p)
        for p in ["autorun.sh"] + ["bin/" + b for b in BINS]).encode())
    write(img + "/stage/autorun.sh", ("#!/bin/sh\n# matrix autorun, %s\n" % ME).encode(), 0o755)
    for b in BINS:
        write(img + "/stage/bin/" + b, ("program %s, %s\n" % (b, ME)).encode(), 0o755)
    with open("target/secpol/lab-policy.txt", "rb") as f:
        write(img + "/stage/policy.txt", f.read())
    write(img + "/stage/matrix-ctl", b"reference\n")
    qh = os.environ.get("QNX_HOST", "")
    mkq = os.path.join(qh, "..", "..", "common", "bin", "mkqnximage")
    rc = subprocess.call([mkq] + MKQ_ARGS, cwd=img, stdin=subprocess.DEVNULL)
    if rc != 0:
        die("mkqnximage gave %d" % rc)
    out = ["profile=matrix", "matrix_ctl_name=reference", "matrix_ctl_src=target/controllers/reference.c",
           "ktrace_rows=M5",
           "mkqnximage_cmd=cd build/image && PATH=<QNX_HOST>/usr/bin:/usr/bin:/bin "
           "<QNX_HOST>/../../common/bin/mkqnximage " + " ".join(MKQ_ARGS),
           "qcc_flags=" + QCC_FLAGS, "note=" + ME]
    for rel in ["stage/bin/" + b for b in BINS] + ["output/ifs.bin", "output/disk-qemu.vmdk", "output/disk-qemu"]:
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
