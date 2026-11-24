#!/usr/bin/env python3
"""T-01c (scopes 3 and 4, plan docs/evidence/T-01c/plan.md 1.3 and 1.4, ruling R268): the build chain's QNX tools and
make, and the check that each built program is a QNX x86_64 executable. Standard library only; it runs no SDP tool.

  sdp-tool [--optional] NAME ...
      Each NAME (qcc, mkifs, mkqnx6fsimg, diskimage, mkfatfsimg, secpolcompile, make: $QNX_HOST/usr/bin/NAME;
      mkqnximage: $QNX_HOST/../../common/bin/mkqnximage) must be a regular executable file whose SHA-512 is the
      digestSHA512 that exactly one of the SDP's package descriptors ($QNX_BASE/.packages/metadata/<package>/<version>/
      AssetDescriptor.json) lists for its path. $QNX_BASE is $QNX_HOST without /host/linux/x86_64. Prints
      NAME_path=<QNX_HOST>/..., NAME_sha256= and NAME_package=<package> <version>; with --optional, a tool that is not
      there prints NAME_path=none instead.
  qnx-host
      Prints qnx_host=<$QNX_HOST, the home folder written as ~>.
  make-id PID MAKE_VERSION
      The make running the recipe (PID is the recipe shell's parent): /proc/PID/exe must be /usr/bin/make (the
      system's) or $QNX_HOST/usr/bin/make passing sdp-tool's check. Prints make_path=, make_sha256=, make_version=,
      make_source=system or make_source=sdp <package> <version>. A planted make is not caught here: it is the program
      that reads the Makefile (plan 1.4).
  elf-check FILE ...
      Each FILE must be ELF, ELFCLASS64, little-endian, ELF version 1, machine 62 (x86-64), type ET_EXEC or ET_DYN, its
      program-header table inside the file, exactly one PT_INTERP naming /usr/lib/ldqnx-64.so.2, and at least one
      PT_LOAD with the execute flag. Prints `elf_check <name> ok` or `elf_check <name> <reason>` per file, then
      elf_check_programs=<n> and elf_check_failures=<m>. It reads headers only: it does not show that a program runs on
      QNX or that qcc made it.

Exit status: 0 when every check passed; 1 when one refused (the reason on stderr, naming the tool or the files); 2 for
bad arguments.
"""

import base64
import glob
import hashlib
import json
import os
import stat
import struct
import sys

QNX_HOST_SUFFIX = os.path.join("host", "linux", "x86_64")
TOOLS = {"qcc": "usr/bin/qcc", "mkifs": "usr/bin/mkifs", "mkqnx6fsimg": "usr/bin/mkqnx6fsimg",
         "diskimage": "usr/bin/diskimage", "mkfatfsimg": "usr/bin/mkfatfsimg", "secpolcompile": "usr/bin/secpolcompile",
         "make": "usr/bin/make", "mkqnximage": "../../common/bin/mkqnximage"}
SYSTEM_MAKE = "/usr/bin/make"
QNX_INTERP = b"/usr/lib/ldqnx-64.so.2"
PT_LOAD, PT_INTERP, PF_X = 1, 3, 1


class Refused(Exception):
    pass


def qnx_paths():
    """($QNX_HOST, $QNX_BASE), both normalized absolute paths, or Refused."""
    host = os.environ.get("QNX_HOST", "")
    if not host or not os.path.isabs(host):
        raise Refused("QNX_HOST is not set to an absolute path (source qnxsdp-env.sh first)")
    h = os.path.normpath(host)
    if not h.endswith(os.sep + QNX_HOST_SUFFIX):
        raise Refused("QNX_HOST (%s) does not end in /host/linux/x86_64" % tilde(h))
    return h, h[:-len(QNX_HOST_SUFFIX) - 1]


def tilde(path):
    home = os.environ.get("HOME", "")
    if home and home != "/" and (path == home or path.startswith(home.rstrip("/") + "/")):
        return "~" + path[len(home.rstrip("/")):]
    return path


def descriptors(base):
    """{path relative to base: [(package, version, digestSHA512)]} from every package descriptor."""
    out = {}
    for f in sorted(glob.glob(os.path.join(base, ".packages", "metadata", "*", "*", "AssetDescriptor.json"))):
        package, version = f.split(os.sep)[-3], f.split(os.sep)[-2]
        try:
            with open(f, "rb") as fh:
                assets = json.loads(fh.read().decode("utf-8")).get("assets", [])
        except (OSError, ValueError, AttributeError) as e:
            raise Refused("SDP package descriptor %s cannot be read (%s)" % (tilde(f), type(e).__name__))
        for a in assets if isinstance(assets, list) else []:
            if isinstance(a, dict) and isinstance(a.get("name"), str):
                out.setdefault(a["name"], []).append((package, version, a.get("digestSHA512")))
    return out


def file_digests(path):
    with open(path, "rb") as f:
        data = f.read()
    return hashlib.sha256(data).hexdigest(), base64.b64encode(hashlib.sha512(data).digest()).decode()


def check_tool(name, host, base, desc, optional=False):
    rel_host = TOOLS[name]
    full = os.path.normpath(os.path.join(host, rel_host))
    shown = "<QNX_HOST>/" + rel_host
    try:
        st = os.lstat(full)
    except FileNotFoundError:
        if optional:
            return ["%s_path=none" % name]
        raise Refused("%s (%s) is not there" % (name, shown))
    if not stat.S_ISREG(st.st_mode) or not st.st_mode & stat.S_IXUSR:
        raise Refused("%s (%s) is not a regular executable file" % (name, shown))
    sha256, sha512 = file_digests(full)
    rel = os.path.relpath(full, base).replace(os.sep, "/")
    found = [(p, v) for p, v, d in desc.get(rel, []) if d == sha512]
    if len(found) != 1:
        raise Refused("%s (%s): its SHA-512 is not listed in any SDP package descriptor for %s%s" % (
            name, shown, rel, "" if not found else " (listed by %d packages)" % len(found)))
    return ["%s_path=%s" % (name, shown), "%s_sha256=%s" % (name, sha256), "%s_package=%s %s" % (name, found[0][0],
                                                                                                 found[0][1])]


def cmd_sdp_tool(args):
    optional = bool(args) and args[0] == "--optional"
    names = args[1:] if optional else args
    if not names or any(n not in TOOLS for n in names):
        raise Refused("sdp-tool takes tool names from: %s" % " ".join(sorted(TOOLS)))
    host, base = qnx_paths()
    desc = descriptors(base)
    out = []
    for n in names:
        out += check_tool(n, host, base, desc, optional)
    return out


def cmd_make_id(pid, version):
    if not pid.isdigit():
        raise Refused("make-id: the pid %r is not a number" % pid)
    try:
        exe = os.readlink("/proc/%s/exe" % pid)
    except OSError as e:
        raise Refused("the make running this Makefile cannot be read from /proc/%s/exe (%s)" % (pid, e.strerror))
    if exe == SYSTEM_MAKE:
        return ["make_path=%s" % SYSTEM_MAKE, "make_sha256=%s" % file_digests(SYSTEM_MAKE)[0],
                "make_version=%s" % version, "make_source=system"]
    sdp_make = None
    if os.environ.get("QNX_HOST"):
        host, base = qnx_paths()
        sdp_make = os.path.normpath(os.path.join(host, TOOLS["make"]))
        if os.path.realpath(exe) == os.path.realpath(sdp_make):
            lines = check_tool("make", host, base, descriptors(base))
            package = lines[2].split("=", 1)[1]
            return [lines[0], lines[1], "make_version=%s" % version, "make_source=sdp %s" % package]
    raise Refused("the make running this Makefile is %s, neither /usr/bin/make nor the SDP's make "
                  "(<QNX_HOST>/usr/bin/make); run the build with one of them (T-01c)" % tilde(exe))


def elf_problem(data):
    """None for a QNX x86_64 executable's headers, else the first reason it is not one."""
    if data[:4] != b"\x7fELF":
        return "not an ELF file"
    if len(data) < 64:
        return "an ELF header cut short"
    if data[4] != 2:
        return "not ELFCLASS64"
    if data[5] != 1:
        return "not little-endian"
    e_type, e_machine, e_version = struct.unpack_from("<HHI", data, 16)
    if data[6] != 1 or e_version != 1:
        return "ELF version is not 1"
    if e_machine != 62:
        return "machine %d is not x86-64 (62)" % e_machine
    if e_type not in (2, 3):
        return "type %d is not ET_EXEC or ET_DYN" % e_type
    e_phoff, = struct.unpack_from("<Q", data, 32)
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 54)
    if e_phentsize != 56 or e_phnum == 0 or e_phoff + 56 * e_phnum > len(data):
        return "program headers missing or outside the file"
    interps, exec_load = [], False
    for i in range(e_phnum):
        p_type, p_flags, p_offset = struct.unpack_from("<IIQ", data, e_phoff + 56 * i)
        p_filesz, = struct.unpack_from("<Q", data, e_phoff + 56 * i + 32)
        if p_type == PT_INTERP:
            if p_offset + p_filesz > len(data):
                return "the interpreter string is outside the file"
            interps.append(data[p_offset:p_offset + p_filesz].rstrip(b"\0"))
        elif p_type == PT_LOAD and p_flags & PF_X:
            exec_load = True
    if len(interps) != 1:
        return "%d PT_INTERP headers (1 needed)" % len(interps)
    if interps[0] != QNX_INTERP:
        return "interpreter %s is not %s" % (interps[0].decode("ascii", "replace"), QNX_INTERP.decode())
    if not exec_load:
        return "no PT_LOAD with the execute flag"
    return None


def cmd_elf_check(files):
    if not files:
        raise Refused("elf-check takes one or more files")
    out, bad = [], []
    for f in files:
        name = os.path.basename(f)
        try:
            with open(f, "rb") as fh:
                why = elf_problem(fh.read())
        except OSError as e:
            why = "cannot be read (%s)" % e.strerror
        out.append("elf_check %s %s" % (name, why or "ok"))
        if why:
            bad.append("%s (%s)" % (name, why))
    out += ["elf_check_programs=%d" % len(files), "elf_check_failures=%d" % len(bad)]
    return out, bad


def main(argv):
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    cmd, args = argv[0], argv[1:]
    try:
        if cmd == "sdp-tool":
            out = cmd_sdp_tool(args)
        elif cmd == "qnx-host" and not args:
            out = ["qnx_host=%s" % tilde(qnx_paths()[0])]
        elif cmd == "make-id" and len(args) == 2:
            out = cmd_make_id(args[0], args[1])
        elif cmd == "elf-check":
            out, bad = cmd_elf_check(args)
            sys.stdout.write("\n".join(out) + "\n")
            if bad:
                print("build_tools: refusing: %d program(s) are not QNX x86_64 executables: %s" % (
                    len(bad), ", ".join(bad)), file=sys.stderr)
                return 1
            return 0
        else:
            print(__doc__, file=sys.stderr)
            return 2
    except (Refused, OSError) as e:
        print("build_tools: refusing: %s" % e, file=sys.stderr)
        return 1
    sys.stdout.write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
