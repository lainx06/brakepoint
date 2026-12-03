#!/usr/bin/env python3
"""T-01c (scopes 3 and 4, plan docs/evidence/T-01c/plan.md 1.3 and 1.4, ruling R268): the build chain's QNX tools and
make, and the check that each built program is a QNX x86_64 executable. Standard library only; it runs no SDP tool.

  sdp-tool [--optional] NAME ...
      Each NAME (qcc, mkifs, mkqnx6fsimg, diskimage, mkfatfsimg, secpolcompile, make: $QNX_HOST/usr/bin/NAME;
      mkqnximage: $QNX_HOST/../../common/bin/mkqnximage) must be a regular executable file whose SHA-512 is the
      digestSHA512 that exactly one of the SDP's package descriptors ($QNX_BASE/.packages/metadata/<package>/<version>/
      AssetDescriptor.json) lists for its path. $QNX_BASE is $QNX_HOST without /host/linux/x86_64. Prints
      NAME_path=<QNX_HOST>/..., NAME_sha256= and NAME_package=<package> <version>; with --optional, a tool that is not
      there prints NAME_path=none instead. T-01f (scope 4, R288 Q4): its real path must be $QNX_BASE's real path
      followed by its descriptor path, so no link below the SDP folder leads elsewhere; an SDP reached as a whole
      through a link passes.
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
      PT_LOAD with the execute flag. T-01d (scope 5): every PT_LOAD and the PT_INTERP lie inside the file, and no
      PT_LOAD has p_filesz > p_memsz. T-01e (scope 6): the entry point lies in the file bytes of an executable PT_LOAD
      (p_vaddr <= e_entry and e_entry - p_vaddr < p_filesz). T-01f (scope 5): no PT_LOAD's p_vaddr + p_memsz passes
      2^64. Prints `elf_check <name> ok` or `elf_check <name> <reason>` per file, then
      (T-01d scope 6) `program_sha256 <sha256> <name>` for each file that passed, hashed from the bytes it checked, then
      elf_check_programs=<n> and elf_check_failures=<m>. A file whose name is not a plain program name
      ([a-z0-9][a-z0-9_-]*) is refused. It reads headers only: it does not show that a program runs on QNX or that qcc
      made it.
  make-parent PID
      T-01e (scope 1, plan 1.1): make-id's check of the make PID runs (/proc/PID/exe: /usr/bin/make, or the SDP's make
      listed in a descriptor; the bytes read through /proc/PID/exe equal those of the file at its real path). Prints
      one line `<sha256> <real path>`: the recipes that hold $(MAKE) export it as CRASHLAB_MK_PARENT_MAKE.
  card-id FILE
      T-01e (scope 3, plan 1.3): FILE (not followed if a link; a regular file) must hold exactly `<id>\n`, the id
      matching ^[A-Z]{1,2}-[0-9]{2}[a-z0-9]*$ (the loop's pattern, tools/loop/handoff.sh). Prints the id; otherwise
      prints nothing on stdout and the reason on stderr. No other byte of the file is ever printed.
  sdp-target [NAME ...]
      T-01e (scope 5, plan 1.5): $QNX_TARGET's real path must be that of $QNX_BASE/target/qnx (qnxsdp-env.sh sets both
      from one QNX_BASE). With traceprinter: $QNX_BASE/target/qnx/x86_64/usr/bin/traceprinter must be a regular file
      (not a link) whose SHA-512 exactly one package descriptor lists for target/qnx/x86_64/usr/bin/traceprinter, whose
      real path is $QNX_BASE's real path followed by that path (T-01f scope 4), and which passes elf-check's rules; prints traceprinter_path=<QNX_TARGET>/x86_64/usr/bin/traceprinter, traceprinter_sha256=
      and traceprinter_package=<package> <version>.
      T-07b (R346, design section (c)): NAME is traceprinter, ham, hamctrl or libham.so.2, each at most once, each
      checked as traceprinter is (a regular file, its SHA-512 listed by exactly one package descriptor for its path
      below the SDP, its real path inside the SDP), ham and hamctrl as programs (target/qnx/x86_64/usr/sbin/) and
      libham.so.2 as a shared library (target/qnx/x86_64/usr/lib/: elf-check's rules but ET_DYN with no
      interpreter and no entry rule). Prints <key>_path=, <key>_sha256= and <key>_package= for each, in the order
      given; the keys are traceprinter, ham, hamctrl and libham.
  tilde-file FILE
      T-01e (R282 Q5): rewrites FILE with every occurrence of $HOME written as ~. HOME is read as data, never as
      program text (ktrace-decode's records).
  make-caller PID
      T-01d (scopes 1 and 2, plan 1.3, R276): the Makefile's first command in every build and run recipe. It reads
      only its environment (the CRASHLAB_MK_* values the Makefile exports, MAKEFLAGS, MAKEFILES, QNX_HOST, QNX_TARGET
      and the loader's LD_PRELOAD, LD_AUDIT, LD_LIBRARY_PATH) and refuses, one reason per line: a variable set on the
      command line that is not one of the Makefile's inputs; an input (or QNX_HOST / QNX_TARGET) whose value held make
      text; PROFILE, MUTANT or SECPOL_MODE outside its list; a QNX path with a character other than A-Z a-z 0-9 _ . / +
      -; make's own MAKE, MAKE_COMMAND or MAKE_VERSION not set by make itself; MAKEFILES set, or any makefile
      read besides this repository's Makefile; a make flag outside ALLOWED_LETTERS / ALLOWED_WORDS (plan 1.4's table);
      a loader variable set. A name or flag is printed as it is when plain, else as a JSON string; no value is printed.
      T-01e (plan 1.1.4, 1.4): PID is the make running the recipe. Also refused: make's CURDIR (CRASHLAB_MK_CURDIR) with
      a character other than letters, digits and _ . / + -, or not this folder; a variable whose name starts with GIT_
      and holds a character other than A-Z a-z 0-9 _; and, when CRASHLAB_MK_PARENT_MAKE is set (by the recipe that
      started this make), a make that is not that file (its real path and SHA-256, read through /proc/PID/exe).
  programs STAMP DIR [NAME ...]
      T-01d (scope 6): STAMP's `program_sha256 <sha256> <name>` lines are well formed, at least one, with no name twice;
      DIR holds exactly the programs NAME ... (all of STAMP's when none is given), each a regular file (not a link)
      whose SHA-256 is its line's.
  manifest-check MANIFEST STAMP [--extra NAME[=SHA256]] [NAME ...]
      T-01d (scope 4, Q5): MANIFEST has no key twice (a line holding `=` that starts with neither `#` nor a space; the
      key is the text before the first `=`, host/evidence.py kv()'s rule) and no two SHA-256 lines (sha256sum's form)
      for one path; and for each program NAME ... (all of STAMP's when none is given) exactly one `<sha256>  stage/bin/
      <name>` line, equal to STAMP's; the only other stage/bin/ line allowed is --extra NAME's. T-01e (scope 5): with
      --extra NAME=SHA256, exactly one stage/bin/NAME line, with that hash.
  matrix-program STAMP NAME CTRL ELF_CHECK GROUP ...
      T-01g (scope 1, R316): the program line `make matrix-ctl` adds to the stamp for its controller NAME. Prints
      ELF_CHECK's `program_sha256 ` lines unchanged, except in the calibration build: CTRL is target/<GROUP>/NAME.c
      for one of the GROUPs make target compiles (NAME a lab program, CTRL its own source) and STAMP holds exactly one
      `program_sha256 <sha256> NAME` line. Then ELF_CHECK must hold exactly one program line, for NAME, with that
      line's SHA-256 (the rebuilt binary is the lab's own), and nothing is printed: the stamp keeps make target's one
      line. STAMP's other lines are not read here; make image checks them (programs, manifest-check).

Exit status: 0 when every check passed; 1 when one refused (the reason on stderr, naming the tool or the files); 2 for
bad arguments.
"""

import base64
import glob
import hashlib
import json
import os
import re
import stat
import struct
import sys

QNX_HOST_SUFFIX = os.path.join("host", "linux", "x86_64")
TOOLS = {"qcc": "usr/bin/qcc", "mkifs": "usr/bin/mkifs", "mkqnx6fsimg": "usr/bin/mkqnx6fsimg",
         "diskimage": "usr/bin/diskimage", "mkfatfsimg": "usr/bin/mkfatfsimg", "secpolcompile": "usr/bin/secpolcompile",
         "make": "usr/bin/make", "mkqnximage": "../../common/bin/mkqnximage",
         "traceprinter": "usr/bin/traceprinter"}   # T-01e (R282 Q8): ktrace-decode's host traceprinter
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


def real_path_problem(name, shown, full, base):
    """T-01f (scope 4, R286 C2, R288 Q4): None when FULL's real path is BASE's real path followed by FULL's path below
    BASE (no link below the SDP folder on the way to the file), else the reason. An SDP reached as a whole through a
    link (BASE itself, or a folder above it) passes."""
    rel = os.path.relpath(full, base)
    want = os.path.join(os.path.realpath(base), rel)
    if os.path.realpath(full) != want:
        return "%s (%s): its real path is not %s/%s: a link inside the SDP leads elsewhere (T-01f scope 4)" % (
            name, shown, tilde(os.path.realpath(base)), rel.replace(os.sep, "/"))
    return None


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
    why = real_path_problem(name, shown, full, base)
    if why:
        raise Refused(why)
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


def make_check(exe_path, exe_bytes):
    """T-01e (scope 1): (sha256, real path, the make-id lines but make_version) of the make whose bytes, read through
    /proc/PID/exe, are exe_bytes and whose path is exe_path; Refused unless the real path is /usr/bin/make or the SDP's
    make passing sdp-tool's check, and the bytes equal those of the file at that real path now."""
    real = os.path.realpath(exe_path)
    sha256 = hashlib.sha256(exe_bytes).hexdigest()
    if real == SYSTEM_MAKE:
        lines = ["make_path=%s" % SYSTEM_MAKE, "make_sha256=%s" % sha256, "make_source=system"]
    else:
        lines = None
        if os.environ.get("QNX_HOST"):
            host, base = qnx_paths()
            if real == os.path.realpath(os.path.join(host, TOOLS["make"])):
                tool = check_tool("make", host, base, descriptors(base))
                lines = [tool[0], tool[1], "make_source=sdp %s" % tool[2].split("=", 1)[1]]
        if lines is None:
            raise Refused("the make running this Makefile is %s, neither /usr/bin/make nor the SDP's make "
                          "(<QNX_HOST>/usr/bin/make); run the build with one of them (T-01c)" % tilde(real))
    if file_digests(real)[0] != sha256:
        raise Refused("the make running this Makefile is not the file now at %s (its bytes, read through /proc, "
                      "differ: T-01e)" % tilde(real))
    return sha256, real, lines


def make_identity(exe_path, exe_bytes):
    """T-01e (scope 1): (sha256, real path) of a checked make (make_check)."""
    sha256, real, _ = make_check(exe_path, exe_bytes)
    return sha256, real


def running_make(pid):
    """(exe_path, exe_bytes) of process PID, both read through /proc/PID/exe."""
    if not pid.isdigit():
        raise Refused("the pid %s is not a number" % name_of(pid))
    try:
        exe = os.readlink("/proc/%s/exe" % pid)
        with open("/proc/%s/exe" % pid, "rb") as f:
            data = f.read()
    except OSError as e:
        raise Refused("the make running this Makefile cannot be read from /proc/%s/exe (%s)" % (pid, e.strerror))
    return exe, data


def cmd_make_id(pid, version):
    sha256, real, lines = make_check(*running_make(pid))
    return lines[:2] + ["make_version=%s" % version] + lines[2:]


def cmd_make_parent(args):
    if len(args) != 1:
        raise Refused("make-parent takes PID")
    sha256, real = make_identity(*running_make(args[0]))
    return ["%s %s" % (sha256, real)]


# --- T-01e: the card text (scope 3) ---
CARD_ID_RE = re.compile(rb"\A([A-Z]{1,2}-[0-9]{2}[a-z0-9]*)\n\Z")


def cmd_card_id(args):
    if len(args) != 1:
        raise Refused("card-id takes FILE")
    try:
        fd = os.open(args[0], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError as e:
        raise Refused("%s cannot be opened as a file that is not a link (%s)" % (name_of(args[0]), e.strerror))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise Refused("%s is not a regular file" % name_of(args[0]))
        data = os.read(fd, 65)
    finally:
        os.close(fd)
    m = CARD_ID_RE.match(data)
    if not m:
        raise Refused("%s must hold one card id and a newline, the id like T-02, T-04b or SP-01 "
                      "(^[A-Z]{1,2}-[0-9]{2}[a-z0-9]*$); its text is not shown" % name_of(args[0]))
    return [m.group(1).decode("ascii")]


# --- T-01e: the SDP's target tree and its traceprinter (scope 5) ---
TRACEPRINTER_REL = "target/qnx/x86_64/usr/bin/traceprinter"
# T-07b (R346, design section (c)): the SDP target files the lab image stages, by name: (key, path below the SDP,
# whether a shared library)
SDP_TARGET_FILES = {
    "traceprinter": ("traceprinter", TRACEPRINTER_REL, False),
    "ham": ("ham", "target/qnx/x86_64/usr/sbin/ham", False),
    "hamctrl": ("hamctrl", "target/qnx/x86_64/usr/sbin/hamctrl", False),
    "libham.so.2": ("libham", "target/qnx/x86_64/usr/lib/libham.so.2", True),
}


def cmd_sdp_target(args):
    if any(a not in SDP_TARGET_FILES for a in args) or len(set(args)) != len(args):
        raise Refused("sdp-target takes no name, or names among %s, each once" % ", ".join(SDP_TARGET_FILES))
    host, base = qnx_paths()
    target = os.environ.get("QNX_TARGET", "")
    if not target or not os.path.isabs(target):
        raise Refused("QNX_TARGET is not set to an absolute path (source qnxsdp-env.sh first)")
    want = os.path.join(base, "target", "qnx")
    if os.path.realpath(target) != os.path.realpath(want):
        raise Refused("QNX_TARGET (%s) is not the target tree of the SDP of QNX_HOST (%s/target/qnx, both compared "
                      "by their real paths; qnxsdp-env.sh sets both from one QNX_BASE)" % (tilde(target), tilde(base)))
    out = []
    for name in args:
        out += sdp_target_file(base, name)
    return out


def sdp_target_file(base, name):
    """T-01e (scope 5), T-07b: one SDP target file's checks (cmd_sdp_target); its three lines, or Refused."""
    key, rel, library = SDP_TARGET_FILES[name]
    full = os.path.join(base, *rel.split("/"))
    shown = "<QNX_TARGET>/" + rel[len("target/qnx/"):]
    try:
        st = os.lstat(full)
    except FileNotFoundError:
        raise Refused("%s (%s) is not there" % (name, shown))
    if not stat.S_ISREG(st.st_mode):
        raise Refused("%s (%s) is not a regular file" % (name, shown))
    why = real_path_problem(name, shown, full, base)   # T-01f (scope 4)
    if why:
        raise Refused(why)
    with open(full, "rb") as f:
        data = f.read()
    sha256 = hashlib.sha256(data).hexdigest()
    sha512 = base64.b64encode(hashlib.sha512(data).digest()).decode()
    found = [(p, v) for p, v, d in descriptors(base).get(rel, []) if d == sha512]
    if len(found) != 1:
        raise Refused("%s (%s): its SHA-512 is not listed in any SDP package descriptor for %s%s" % (
            name, shown, rel, "" if not found else " (listed by %d packages)" % len(found)))
    why = elf_problem(data, library=library)
    if why:
        raise Refused("%s (%s) is not a QNX x86_64 %s: %s" % (name, shown,
                                                            "shared library" if library else "executable", why))
    return ["%s_path=%s" % (key, shown), "%s_sha256=%s" % (key, sha256), "%s_package=%s %s" % ((key,) + found[0])]


def cmd_tilde_file(args):
    """T-01e (R282 Q5): HOME is data here; the file is rewritten in place only when it changes."""
    if len(args) != 1:
        raise Refused("tilde-file takes FILE")
    home = os.environ.get("HOME", "").rstrip("/")
    with open(args[0], "r", encoding="utf-8", errors="surrogateescape") as f:
        text = f.read()
    if home and os.path.isabs(home) and home in text:
        with open(args[0], "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(text.replace(home, "~"))
    return []


def elf_problem(data, library=False):
    """None for a QNX x86_64 executable's headers, else the first reason it is not one. T-07b: with library, the
    rules of a QNX x86_64 shared library instead: ET_DYN, no PT_INTERP, a PT_LOAD with the execute flag, no entry
    rule (a library's entry is not run)."""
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
    if library and e_type != 3:
        return "type %d is not ET_DYN (a shared library)" % e_type
    e_entry, e_phoff = struct.unpack_from("<QQ", data, 24)
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 54)
    if e_phentsize != 56 or e_phnum == 0 or e_phoff + 56 * e_phnum > len(data):
        return "program headers missing or outside the file"
    interps, exec_load, entry_in = [], False, False
    for i in range(e_phnum):
        p_type, p_flags, p_offset, p_vaddr = struct.unpack_from("<IIQQ", data, e_phoff + 56 * i)
        p_filesz, p_memsz = struct.unpack_from("<QQ", data, e_phoff + 56 * i + 32)
        # T-01d (scope 5): the comparison is written so it cannot wrap (offset first, then the size left after it)
        inside = p_offset <= len(data) and p_filesz <= len(data) - p_offset
        if p_type == PT_INTERP:
            if not inside:
                return "the interpreter string is outside the file"
            interps.append(data[p_offset:p_offset + p_filesz].rstrip(b"\0"))
        elif p_type == PT_LOAD:
            if p_filesz > p_memsz:
                return "PT_LOAD %d: p_filesz %d is larger than p_memsz %d" % (i, p_filesz, p_memsz)
            if not inside:
                return "PT_LOAD %d reaches beyond the file (offset %d, file size %d, the file %d bytes)" % (
                    i, p_offset, p_filesz, len(data))
            # T-01f (scope 5, R286 E1): the address range ends at 2^64 at most; written so nothing wraps
            if p_memsz > 2 ** 64 - p_vaddr:
                return "PT_LOAD %d: p_vaddr 0x%x + p_memsz %d passes the end of the 64-bit address space" % (
                    i, p_vaddr, p_memsz)
            if p_flags & PF_X:
                exec_load = True
                # T-01e (scope 6): the entry in this load's file bytes; written without an addition, so nothing wraps
                if p_filesz >= 1 and p_vaddr <= e_entry and e_entry - p_vaddr < p_filesz:
                    entry_in = True
    if library:   # T-07b: a shared library has no interpreter, and its entry is not run
        if interps:
            return "%d PT_INTERP headers (a shared library has none)" % len(interps)
        return None if exec_load else "no PT_LOAD with the execute flag"
    if len(interps) != 1:
        return "%d PT_INTERP headers (1 needed)" % len(interps)
    if interps[0] != QNX_INTERP:
        return "interpreter %s is not %s" % (interps[0].decode("ascii", "replace"), QNX_INTERP.decode())
    if not exec_load:
        return "no PT_LOAD with the execute flag"
    if not entry_in:
        return "the entry point 0x%x is not in the file bytes of an executable PT_LOAD" % e_entry
    return None


def cmd_elf_check(files):
    if not files:
        raise Refused("elf-check takes one or more files")
    names = [os.path.basename(f) for f in files]
    odd = [n for n in names if not PROGRAM_NAME_RE.match(n)]
    if odd:   # T-01d (scope 6): the program lines need plain names
        raise Refused("elf-check: not a plain program name ([a-z0-9][a-z0-9_-]*): %s" % ", ".join(map(name_of, odd)))
    out, bad, hashes = [], [], []
    for f, name in zip(files, names):
        try:
            with open(f, "rb") as fh:
                data = fh.read()
            why = elf_problem(data)
        except OSError as e:
            why = "cannot be read (%s)" % e.strerror
        out.append("elf_check %s %s" % (name, why or "ok"))
        if why:
            bad.append("%s (%s)" % (name, why))
        else:
            hashes.append("program_sha256 %s %s" % (hashlib.sha256(data).hexdigest(), name))
    out += hashes + ["elf_check_programs=%d" % len(files), "elf_check_failures=%d" % len(bad)]
    return out, bad


# --- T-01d: the programs tied to the image (scope 6) and the manifest check (scope 4) ---
PROGRAM_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
PROGRAM_LINE_RE = re.compile(r"^program_sha256 ([0-9a-f]{64}) ([a-z0-9][a-z0-9_-]*)$")
HASH_LINE_RE = re.compile(r"^\\?([0-9a-f]{64})  (.+)$")
PLAIN_RE = re.compile(r"^[A-Za-z0-9_.,/=+:@%-]+$")


def name_of(s):
    """A name or flag as printed: as it is when plain, else a JSON string (ASCII only), so no control character or
    newline gets out (the form of host/verify_compare.py name())."""
    s = str(s)
    return s if PLAIN_RE.match(s) else json.dumps(s, ensure_ascii=True)


def lines_of(text):
    """Split on "\\n" only and drop one trailing "\\r" per line (host/evidence.py lines_of()'s rule)."""
    parts = text.split("\n")
    if parts and parts[-1] == "":
        parts.pop()
    return [p[:-1] if p.endswith("\r") else p for p in parts]


def read_text(path, what):
    try:
        with open(path, "rb") as f:
            return f.read().decode("utf-8", "surrogateescape")
    except OSError as e:
        raise Refused("%s %s cannot be read (%s)" % (what, name_of(path), e.strerror))


def stamp_programs(stamp_text):
    """{name: sha256} from a stamp's program lines, or Refused (none, a malformed one, a name twice)."""
    out = {}
    for line in lines_of(stamp_text):
        if not line.startswith("program_sha256"):
            continue
        m = PROGRAM_LINE_RE.match(line)
        if m is None:
            raise Refused("the stamp has a malformed program line: %s" % name_of(line))
        sha, name = m.groups()
        if name in out:
            raise Refused("the stamp names the program %s twice" % name)
        out[name] = sha
    if not out:
        raise Refused("the stamp has no program_sha256 line (run make target again)")
    return out


def wanted_programs(progs, names):
    if not names:
        return dict(progs)
    out = {}
    for n in names:
        if n not in progs:
            raise Refused("the program %s is not in the stamp" % name_of(n))
        if n in out:
            raise Refused("the program %s is named twice" % name_of(n))
        out[n] = progs[n]
    return out


def cmd_programs(args):
    if len(args) < 2:
        raise Refused("programs takes STAMP DIR [NAME ...]")
    stamp, folder, names = args[0], args[1], args[2:]
    want = wanted_programs(stamp_programs(read_text(stamp, "the stamp")), names)
    try:
        found = sorted(os.listdir(folder))
    except OSError as e:
        raise Refused("the folder %s cannot be listed (%s)" % (name_of(folder), e.strerror))
    problems = []
    for n in found:
        if n not in want:
            problems.append("%s holds %s, which the stamp's program list for it does not name" % (name_of(folder),
                                                                                                name_of(n)))
    for n in sorted(want):
        p = os.path.join(folder, n)
        try:
            st = os.lstat(p)
        except FileNotFoundError:
            problems.append("%s has no %s" % (name_of(folder), n))
            continue
        if not stat.S_ISREG(st.st_mode):
            problems.append("%s/%s is not a regular file" % (name_of(folder), n))
            continue
        got = file_digests(p)[0]
        if got != want[n]:
            problems.append("%s/%s has sha256 %s, not the stamp's %s (changed after make target)" % (
                name_of(folder), n, got, want[n]))
    if problems:
        raise Refused("; ".join(problems))
    return ["programs_checked=%d" % len(want)]


def manifest_line_problems(text):
    """The manifest's line rules (scope 4): no key twice under kv()'s rule, no two SHA-256 lines for one path."""
    problems, keys, paths = [], set(), {}
    for line in lines_of(text):
        if "=" in line and not line.startswith(("#", " ")):
            k = line.split("=", 1)[0]
            if k in keys:
                problems.append("the key %s is there twice" % name_of(k))
            keys.add(k)
        m = HASH_LINE_RE.match(line)
        if m:
            paths[m.group(2)] = paths.get(m.group(2), 0) + 1
    problems += ["%d SHA-256 lines for %s" % (n, name_of(p)) for p, n in sorted(paths.items()) if n > 1]
    return problems


def cmd_manifest_check(args):
    extra, extra_sha = None, None
    if len(args) >= 4 and args[2] == "--extra":
        extra, args = args[3], args[:2] + args[4:]
        if "=" in extra:   # T-01e (scope 5): NAME=SHA256, exactly one line with that hash
            extra, extra_sha = extra.split("=", 1)
            if not re.match(r"^[0-9a-f]{64}$", extra_sha) or not PROGRAM_NAME_RE.match(extra):
                raise Refused("manifest-check: --extra takes NAME or NAME=<sha256>")
    if len(args) < 2:
        raise Refused("manifest-check takes MANIFEST STAMP [--extra NAME] [NAME ...]")
    text = read_text(args[0], "the manifest")
    want = wanted_programs(stamp_programs(read_text(args[1], "the stamp")), args[2:])
    problems = manifest_line_problems(text)
    staged = {}
    for line in lines_of(text):
        m = HASH_LINE_RE.match(line)
        if m and m.group(2).startswith("stage/bin/"):
            staged.setdefault(m.group(2)[len("stage/bin/"):], []).append(m.group(1))
    for n in sorted(staged):
        if n not in want and n != extra:
            problems.append("stage/bin/%s is in the manifest but is not a program of this image" % name_of(n))
    if extra_sha is not None:
        got = staged.get(extra, [])
        if len(got) != 1:
            problems.append("%d SHA-256 lines for stage/bin/%s (1 needed)" % (len(got), extra))
        elif got[0] != extra_sha:
            problems.append("stage/bin/%s has sha256 %s in the manifest, not the --extra's %s" % (extra, got[0],
                                                                                                  extra_sha))
    for n in sorted(want):
        got = staged.get(n, [])
        if len(got) != 1:
            problems.append("%d SHA-256 lines for stage/bin/%s (1 needed)" % (len(got), n))
        elif got[0] != want[n]:
            problems.append("stage/bin/%s has sha256 %s in the manifest, not the stamp's %s" % (n, got[0], want[n]))
    if problems:
        raise Refused("the manifest %s: %s" % (name_of(args[0]), "; ".join(problems)))
    return ["manifest_check=ok"]


# --- T-01g: the matrix controller's program line (scope 1, plan docs/evidence/T-01g/plan.md 1.2, R316) ---
def cmd_matrix_program(args):
    if len(args) < 5:
        raise Refused("matrix-program takes STAMP NAME CTRL ELF_CHECK GROUP ...")
    stamp, name, ctrl, elf, groups = args[0], args[1], args[2], args[3], args[4:]
    stamp_lines = lines_of(read_text(stamp, "the stamp"))
    new = [l for l in lines_of(read_text(elf, "the elf-check output")) if l.startswith("program_sha256 ")]
    own = ["target/%s/%s.c" % (g, name) for g in groups]
    have = [m.group(1) for m in map(PROGRAM_LINE_RE.match, stamp_lines) if m and m.group(2) == name]
    if ctrl not in own or len(have) != 1:   # not the calibration build: the line is appended as before T-01g
        return new
    m = PROGRAM_LINE_RE.match(new[0]) if len(new) == 1 else None
    if m is None or m.group(2) != name:
        raise Refused("matrix-program: %s holds %d program line(s), not one for %s (T-01g)" % (
            name_of(elf), len(new), name_of(name)))
    if m.group(1) != have[0]:
        raise Refused("the calibration build's %s has sha256 %s, but the stamp's line for the lab's own %s (make "
                      "target) is %s: the rebuilt program is not the lab's binary (T-01g)" % (
                          name_of(name), m.group(1), name_of(name), have[0]))
    return []


# --- T-01d: make-caller (scopes 1 and 2, plan 1.3 and 1.4) ---
# Make's own flags as make writes them into a recipe's MAKEFLAGS (plan M2): single letters in the first word, then
# words. Allowed: they change output, rule lookup or parallelism only. Everything else is refused, with a reason for
# the ones the plan names.
ALLOWED_LETTERS = "BdkLrRsSw"
REFUSED_LETTERS = {"e": "lets the environment replace the Makefile's assignments",
                   "i": "passes over a refused step and goes on",
                   "n": "runs the recipes that hold $(MAKE) without the build",
                   "q": "runs the recipes that hold $(MAKE) without the build",
                   "t": "runs the recipes that hold $(MAKE) without the build",
                   "p": "prints every variable's value, the environment's included"}
ALLOWED_WORDS = ("--no-print-directory", "--print-directory", "--no-builtin-rules", "--no-builtin-variables",
                 "--no-silent", "--trace", "--warn-undefined-variables")
ALLOWED_PREFIXES = ("-I", "-j", "-l", "-O", "--jobserver-auth=", "--jobserver-style=", "--shuffle", "--debug")
QNX_PATH_RE = re.compile(r"^[A-Za-z0-9_./+-]+$")
EXPECTED_ORIGINS = "MAKE=default MAKE_COMMAND=default MAKE_VERSION=default"
LOADER_VARS = ("LD_PRELOAD", "LD_AUDIT", "LD_LIBRARY_PATH")
MK_NEEDED = ("CRASHLAB_MK_CALLER", "CRASHLAB_MK_INPUTS", "CRASHLAB_MK_MAKE_TEXT", "CRASHLAB_MK_ORIGINS",
             "CRASHLAB_MK_LIST", "CRASHLAB_MK_PROFILE", "CRASHLAB_MK_PROFILES", "CRASHLAB_MK_MUTANT",
             "CRASHLAB_MK_MUTANTS", "CRASHLAB_MK_SECPOL_MODE", "CRASHLAB_MK_SECPOL_MODES", "CRASHLAB_MK_CURDIR")
CURDIR_RE = re.compile(r"^/[A-Za-z0-9_./+-]*$")
GIT_NAME_RE = re.compile(r"^GIT_[A-Za-z0-9_]+$")
PARENT_PROBLEM = "this make is not the file its parent make checked"


def make_words(value):
    """MAKEFLAGS split on spaces that are not escaped with a backslash (make's own form)."""
    words, cur, i = [], "", 0
    while i < len(value):
        c = value[i]
        if c == "\\" and i + 1 < len(value):
            cur += value[i:i + 2]
            i += 2
            continue
        if c == " ":
            if cur:
                words.append(cur)
            cur = ""
        else:
            cur += c
        i += 1
    if cur:
        words.append(cur)
    return words


def flag_problems(makeflags):
    problems = []
    words = make_words(makeflags)
    if words and not words[0].startswith("-"):
        for ch in words.pop(0):
            if ch in REFUSED_LETTERS:
                problems.append("the make flag -%s is refused: it %s" % (ch, REFUSED_LETTERS[ch]))
            elif ch not in ALLOWED_LETTERS:
                problems.append("the make flag %s is not known here: refused" % name_of("-" + ch))
    for w in words:
        if w == "--":
            break   # command-line variables follow; CRASHLAB_MK_CALLER names them
        if w.startswith(("--eval", "-E")):
            problems.append("the make flag --eval is refused: its text is the caller's make code")
        elif w in ALLOWED_WORDS or w.startswith(ALLOWED_PREFIXES):
            continue
        else:
            problems.append("the make flag %s is not known here: refused" % name_of(w))
    return problems


def make_caller_problems(env, cwd=".", make=None):
    missing = [k for k in MK_NEEDED if k not in env]
    if missing:
        return ["%s is not set: make-caller runs as the first command of a Makefile recipe" % ", ".join(missing)]
    problems = []
    # T-01e (plan 1.4 row 1, R282 condition 1): CURDIR is pasted into recipes as shell text
    cur = env["CRASHLAB_MK_CURDIR"]
    if not CURDIR_RE.match(cur):
        problems.append("the checkout folder's path (make's CURDIR) may hold only letters, digits and _ . / + -: "
                        "clone the repository into a folder whose path holds only those")
    elif os.path.realpath(cur) != os.path.realpath(cwd):
        problems.append("make's CURDIR is not the folder this recipe runs in")
    # T-01e (plan 1.4 row 4, D1g): the GIT_* names are pasted into env -u ... as shell text
    for n in sorted(k for k in env if k.startswith("GIT_")):
        if not GIT_NAME_RE.match(n):
            problems.append("the environment holds a variable named %s: a GIT_ name may hold only A-Z a-z 0-9 _" %
                            json.dumps(n))
    # T-01e (plan 1.1.4): a sub-make is the file its parent make checked
    parent = env.get("CRASHLAB_MK_PARENT_MAKE")
    if parent is not None and (make is None or parent != "%s %s" % tuple(make)):
        problems.append("%s (CRASHLAB_MK_PARENT_MAKE): run the build with one make, from the top" % PARENT_PROBLEM)
    inputs = env["CRASHLAB_MK_INPUTS"].split()
    for n in env["CRASHLAB_MK_CALLER"].split():
        if n not in inputs:
            problems.append("the variable %s is set on the command line and is not an input (the inputs: %s)" % (
                name_of(n), " ".join(inputs)))
    for n in env["CRASHLAB_MK_MAKE_TEXT"].split():
        problems.append("the value of %s holds make text ($): refused, and emptied before anything used it" %
                        name_of(n))
    # the lists are the Makefile's own text, printed as the recipes' own checks print them; the value is not printed
    if env["CRASHLAB_MK_PROFILE"] not in env["CRASHLAB_MK_PROFILES"].split():
        problems.append("PROFILE must be one of: %s" % env["CRASHLAB_MK_PROFILES"])
    m = env["CRASHLAB_MK_MUTANT"]
    if m and m not in env["CRASHLAB_MK_MUTANTS"].split():
        problems.append("MUTANT must be one of: %s" % env["CRASHLAB_MK_MUTANTS"])
    if env["CRASHLAB_MK_SECPOL_MODE"] not in env["CRASHLAB_MK_SECPOL_MODES"].split():
        problems.append("SECPOL_MODE is not one of the Makefile's SECPOL_MODES")
    for k in ("QNX_HOST", "QNX_TARGET"):
        v = env.get(k, "")
        if v and not QNX_PATH_RE.match(v):
            problems.append("%s holds a character other than A-Z a-z 0-9 _ . / + -" % k)
    if env["CRASHLAB_MK_ORIGINS"] != EXPECTED_ORIGINS:
        problems.append("make's own variables are not make's (%s; %s expected): one was set from outside" % (
            name_of(env["CRASHLAB_MK_ORIGINS"]), EXPECTED_ORIGINS))
    if env.get("MAKEFILES", ""):
        problems.append("MAKEFILES is set: make read another makefile before this one")
    lst = env["CRASHLAB_MK_LIST"].split()
    ours = os.path.realpath(os.path.join(cwd, "Makefile"))
    if len(lst) != 1 or os.path.realpath(os.path.join(cwd, lst[0])) != ours:
        problems.append("make read makefiles other than this repository's Makefile alone: %s" % " ".join(
            map(name_of, lst)))
    problems += flag_problems(env.get("MAKEFLAGS", ""))
    for k in LOADER_VARS:
        if env.get(k, ""):
            problems.append("%s is set: the dynamic loader would put the caller's library into every program" % k)
    return problems


def cmd_make_caller(args):
    if len(args) != 1:
        raise Refused("make-caller takes PID (the make running the recipe)")
    make = None
    if "CRASHLAB_MK_PARENT_MAKE" in os.environ:
        try:
            make = make_identity(*running_make(args[0]))
        except Refused as e:
            raise Refused("the caller's make (T-01e): %s: %s" % (PARENT_PROBLEM, e))
    problems = make_caller_problems(os.environ, make=make)
    if problems:
        raise Refused("the caller's make (T-01d):\n  " + "\n  ".join(problems))
    return []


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
        elif cmd == "make-caller":
            out = cmd_make_caller(args)
        elif cmd == "make-parent":
            out = cmd_make_parent(args)
        elif cmd == "card-id":
            out = cmd_card_id(args)
        elif cmd == "sdp-target":
            out = cmd_sdp_target(args)
        elif cmd == "tilde-file":
            out = cmd_tilde_file(args)
        elif cmd == "programs":
            out = cmd_programs(args)
        elif cmd == "manifest-check":
            out = cmd_manifest_check(args)
        elif cmd == "matrix-program":
            out = cmd_matrix_program(args)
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
    if out:   # make-caller prints nothing when it passes
        sys.stdout.write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
