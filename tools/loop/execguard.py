#!/usr/bin/env python3
"""tools/loop/execguard.py (P-01b items 1 and 2; plan sections 1b and 2; R237 Q1; P-01c scope 1): runs a command under a
ptrace exec guard (P-01c scope 2: the startup files of each shell it starts; scope 3: QEMU stays traced). run-block.sh runs every approved block as `execguard.py --block <checked copy> --verdict <file> -- bash <copy>`.

Usage: python3 -I tools/loop/execguard.py --block <block file> [--verdict FILE] -- <command> [args...]

How: the guard forks. The child asks to be traced (PTRACE_TRACEME) and stops itself; the guard sets TRACEFORK,
TRACEVFORK, TRACECLONE, TRACEEXEC and EXITKILL and lets it exec the command. Every process the command starts is then
traced from birth, and stops only at fork, clone and exec events, never at every system call. At an exec event the
new program is loaded but has not run one instruction. The guard reads its argv (/proc/<pid>/cmdline), program
(/proc/<pid>/exe), working folder and environment, and refuses it, killing it with SIGKILL before it runs, when:
  B02 (plan 2): an argument holds a QEMU sleep option (blockcheck's own pattern); an argument is -readconfig or
      --readconfig; an -icount/--icount value has a sleep item, or differs from every `# icount-ref:` of the block in
      anything but the `# icount-var:` key's value (in a reference, $name and ${name} stand for any text inside one
      comma item, so a variable can't add an item); -icount with no value, or written -icount=..., is refused;
  B01 (plan 1b): the program is a shell (bash, sh, dash, ksh, mksh, zsh) or Python with a script operand, or a shell
      with BASH_ENV set, and that file's SHA-256 is neither the block's nor a declared `# uses:` file's, unless the
      file and its folder are neither owned nor writable by the user (a system script);
  inline code (P-01c scope 1, R243): a shell started with -c has its command string read by blockcheck's reader,
      with the same rules as the approved text but run-time decisions (a file passes by its SHA-256, as above);
      anything that reader refuses, or text it can't read, is refused. Python started with -c is refused unless its
      code occurs byte for byte in the block or a declared uses file; Python -m is refused.
  startup files (P-01c scope 2, R243; plan 2b, from bash(1) INVOCATION and dash(1) Invocation): each file a new
      shell reads as it starts gets the script check: a --rcfile / --init-file file (always); for an interactive
      bash (-i, or no -c, no script and terminals on fds 0 and 2) /etc/bash.bashrc and ~/.bashrc unless --norc; for
      a login bash (argv[0] starting with -, -l, --login) /etc/profile, the first of ~/.bash_profile, ~/.bash_login,
      ~/.profile, and ~/.bash_logout, unless --noprofile; ENV for an interactive sh or posix-mode bash; ~/.bashrc
      for a bash started with SSH_CLIENT or SSH2_CLIENT set and SHLVL below 1; BASH_ENV as above. An ENV or BASH_ENV
      value with $ or ` (the shell expands it) is refused. zsh, ksh, ksh93 and mksh are refused (their startup files
      are not modelled). A shell whose environment imports a function (BASH_FUNC_...; R258 Q7) is refused: an
      imported function runs with no exec.
QEMU (P-01c scope 3, R244, R258 Q2 option (a)): no program is detached. QEMU is traced like every other program, so
every program it starts (its own children) is checked at that program's exec, before it runs. It is stopped only at
its fork, vfork, clone and exec events and at signal delivery (which ptrace can't turn off; each signal is passed on
at once), never at a system call. The verdict counts the QEMU programs traced, telling the one pinned in this
repository's locks/host-tools.lock (read for that count only, never changed) from others of that name, and the
signals passed on to QEMU programs. Whether tracing QEMU changes S-01's results is the owner's trial (T1, T2).
On a refusal every traced process is killed. When the command's own process ends, traced processes it left behind are
killed (SIGKILL); a QEMU among them gets SIGTERM first and SIGKILL after 10 s; both counts are in the verdict.
Fails closed (R237 Q1): if tracing can't start, the command does not run. There is no switch to run without it.
Signals: the guard ignores SIGTERM, SIGINT and SIGHUP for itself (a timeout's group signal reaches the block's own
processes, and the guard passes every signal on); a SIGKILL of the guard kills every traced process (EXITKILL). The
child gets SIGPIPE and SIGXFSZ back at their defaults (Python ignores SIGPIPE), as when bash starts a block.
Output: `execguard: ...` lines on stderr. The verdict, the last line and also the whole --verdict file, is
`execguard: PASS (...)` or `execguard: REFUSED ...`. Exit: on PASS the command's own status (128+N if killed by
signal N); 125 on a refusal, a guard error or tracing that could not start; 2 usage.
Limits (plan 1b, 2; P-01c plan 1b): code a program reads itself (a shell or Python reading a pipe or its input,
`source` in a script, what Python code does) is not followed, only the programs it starts; binaries are not checked as code; a program started outside the traced tree is
not seen; job-control stops of traced host programs are not kept; setuid programs run without their privileges
(ptrace); a ptrace-based tool can't run inside a block; a file can change between its hash and the interpreter's read
(the loop guards against mistakes, R228).
"""

import ctypes
import hashlib
import importlib.util
import os
import re
import signal
import stat
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("blockcheck", os.path.join(HERE, "blockcheck.py"))
bc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bc)

PTRACE_TRACEME, PTRACE_CONT, PTRACE_DETACH = 0, 7, 17
PTRACE_SETOPTIONS, PTRACE_GETEVENTMSG, PTRACE_GETSIGINFO = 0x4200, 0x4201, 0x4202
O_TRACEFORK, O_TRACEVFORK, O_TRACECLONE, O_TRACEEXEC, O_EXITKILL = 0x2, 0x4, 0x8, 0x10, 0x100000
EV_FORK, EV_VFORK, EV_CLONE, EV_EXEC = 1, 2, 3, 4
WALL = 0x40000000
REFUSED_RC = 125
SHELLS = frozenset(("bash", "rbash", "sh", "dash", "ksh", "ksh93", "mksh", "zsh"))
UNMODELLED = frozenset(("ksh", "ksh93", "mksh", "zsh"))
PYTHON = re.compile(r"^python[0-9.]*$")
REF_VAR = re.compile(r"\$\{?[A-Za-z_][A-Za-z0-9_]*\}?")

libc = ctypes.CDLL(None, use_errno=True)
libc.ptrace.restype = ctypes.c_long
libc.ptrace.argtypes = [ctypes.c_long, ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p]


def ptrace(req, pid, addr=0, data=0):
    ctypes.set_errno(0)
    r = libc.ptrace(req, pid, ctypes.c_void_p(addr), ctypes.c_void_p(data))
    if r == -1:
        e = ctypes.get_errno()
        if e:
            raise OSError(e, os.strerror(e))
    return r


def say(msg):
    try:
        os.write(2, ("execguard: %s\n" % msg).encode("utf-8", "replace"))
    except OSError:
        pass


def show(path):
    home = os.path.expanduser("~")
    return "~" + path[len(home):] if home not in ("", "/") and (path == home or path.startswith(home + "/")) else path


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def proc_text(pid, name):
    with open("/proc/%d/%s" % (pid, name), "rb") as f:
        return f.read()


def starttime(pid):
    try:
        return proc_text(pid, "stat").rsplit(b") ", 1)[1].split()[19]
    except (OSError, IndexError):
        return None


def alive(pid):
    try:
        return proc_text(pid, "stat").rsplit(b") ", 1)[1][:1] != b"Z"
    except (OSError, IndexError):
        return False


class Policy:
    """What the block declares: its own hash, its uses hashes, its icount references and variable; and the approved
    texts (the block and each declared uses file whose bytes have the declared hash), for inline Python."""

    def __init__(self, block):
        with open(block, "rb") as f:
            raw = f.read()
        head = bc.read_header(raw.decode("utf-8", "replace").split("\n"))
        self.hashes = {hashlib.sha256(raw).hexdigest()}
        self.texts = [raw]
        root = os.path.dirname(os.path.dirname(HERE))
        for u in head["uses"]:
            m = re.fullmatch(r"(\S+)\s+([0-9a-f]{64})", u)
            if m:
                self.hashes.add(m.group(2))
                p = m.group(1)
                full = os.path.join(os.path.expanduser("~"), p[2:]) if p.startswith("~/") else os.path.join(root, p)
                try:
                    with open(full, "rb") as f:
                        data = f.read()
                except OSError:
                    continue
                if hashlib.sha256(data).hexdigest() == m.group(2):
                    self.texts.append(data)
        self.refs = head["icount-ref"]
        self.var = head["icount-var"][0] if len(head["icount-var"]) == 1 else None

    def icount(self, value):
        """None if value matches a reference (only the variable's value free), else a reason."""
        got = bc.items(value)
        bad = [k for k, _ in got if k in ("sleep", "nosleep")]
        if bad:
            return "the -icount value %s has a %s item (R216)" % (value, bad[0])
        if not self.refs:
            return "-icount %s, but the block declares no icount-ref" % value
        for ref in self.refs:
            want = bc.items(ref)
            if [k for k, _ in want] != [k for k, _ in got]:
                continue
            if all(k == self.var or item_matches(rv, gv) for (k, rv), (_, gv) in zip(want, got)):
                return None
        return "-icount %s differs from every icount-ref outside %s" % (value, self.var)


def item_matches(ref_value, value):
    if ref_value is None or value is None:
        return ref_value is None and value is None
    pieces = REF_VAR.split(ref_value)
    if any("$" in p or "`" in p for p in pieces):
        return False                                  # a reference this check can't read never matches
    return re.fullmatch(".*".join(re.escape(p) for p in pieces), value) is not None


def shell_argv(argv):
    """What a shell's argv asks for: its script operand, its -c command string, and the flags its startup files
    depend on (bash(1) INVOCATION, dash(1) Invocation)."""
    r = {"operand": None, "command": None, "c": False, "i": False, "s": False, "l": argv[0].startswith("-"),
         "posix": False, "norc": False, "noprofile": False, "rcfile": None}
    i = 1
    while i < len(argv):
        a = argv[i]
        if a in ("--", "-"):
            i += 1
            break
        if a.startswith("--"):
            if a in ("--rcfile", "--init-file"):
                r["rcfile"] = argv[i + 1] if i + 1 < len(argv) else ""
                i += 2
                continue
            r.update({"--login": {"l": True}, "--posix": {"posix": True}, "--norc": {"norc": True},
                      "--noprofile": {"noprofile": True}}.get(a, {}))
            i += 1
            continue
        if len(a) > 1 and a[0] in "-+":
            if a[0] == "-":
                for ch in a[1:]:
                    if ch in "cils":
                        r[ch] = True
            if a[-1] in "oO":
                if a[0] == "-" and a[-1] == "o" and i + 1 < len(argv) and argv[i + 1] == "posix":
                    r["posix"] = True
                i += 2
            else:
                i += 1
            continue
        break
    rest = argv[i:]
    if r["c"]:
        r["command"] = rest[0] if rest else None
    elif not r["s"] and rest:
        r["operand"] = rest[0]
    return r


def python_argv(argv):
    """("script", path), ("code", text), ("module", name) or (None, None) for Python reading its input."""
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == "-":
            return None, None
        if a == "--":
            i += 1
            break
        if a.startswith("--"):
            i += 2 if a == "--check-hash-based-pycs" else 1
            continue
        if len(a) > 1 and a[0] == "-":
            skip = 1
            for j, ch in enumerate(a[1:], 1):
                if ch in "cm":
                    val = a[j + 1:] if j < len(a) - 1 else (argv[i + 1] if i + 1 < len(argv) else "")
                    return ("code" if ch == "c" else "module"), val
                if ch in "WX":
                    skip = 2 if j == len(a) - 1 else 1
                    break
            i += skip
            continue
        break
    return ("script", argv[i]) if i < len(argv) else (None, None)


class RunTimeRuns(bc.Runs):
    """blockcheck's reader over the code a shell got with -c, deciding by what is on disk at run time: a file passes
    when its SHA-256 is the block's or a declared uses file's (or, for a program run by path, a system file)."""

    def __init__(self, policy, cwd, env):
        super().__init__("the -c code", set(), env=env)
        self.policy, self.cwd, self.home = policy, cwd, env.get("HOME", "")

    def full(self, v):
        if self.home and (v == "~" or v.startswith("~/")):
            v = self.home + v[1:]
        return os.path.realpath(v if os.path.isabs(v) else os.path.join(self.cwd, v))

    def declared_file(self, v):
        try:
            return sha256(self.full(v)) in self.policy.hashes
        except OSError:
            return False

    def system_prog(self, v):
        p = self.full(v)
        try:
            return os.path.isfile(p) and system_file(p)
        except OSError:
            return False


def system_file(path):
    uid = os.getuid()
    for p in (path, os.path.dirname(path) or "/"):
        st = os.stat(p)
        if st.st_uid == uid or os.access(p, os.W_OK):
            return False
    return True


HOST_TOOLS_LOCK = os.path.join(os.path.dirname(os.path.dirname(HERE)), "locks", "host-tools.lock")


def is_qemu(pid):
    try:
        return os.path.basename(os.readlink("/proc/%d/exe" % pid)).startswith("qemu-system-")
    except OSError:
        return False


def pinned_qemu_sha256(lock=HOST_TOOLS_LOCK):
    """The SHA-256 on the lock's one `qemu-system-x86_64 sha256=<64 hex> version=<...>` line (the form qemu-run.sh
    reads), or None when the file is missing or has no such line or more than one (only the verdict's count uses it)."""
    try:
        with open(lock, encoding="utf-8") as f:
            lines = [l.rstrip("\r\n") for l in f if l.startswith("qemu-system-x86_64 ")]
    except OSError:
        return None
    m = re.fullmatch(r"qemu-system-x86_64 sha256=([0-9a-f]{64}) version=(.+)", lines[0]) if len(lines) == 1 else None
    return m.group(1) if m else None


class Guard:
    def __init__(self, policy):
        self.policy = policy
        self.traced, self.started = set(), set()
        self.refusal = None
        self.execs = self.n_pinned = self.n_kept = self.left_killed = self.qemu_stopped = self.qemu_signals = 0
        self.pinned = pinned_qemu_sha256()

    def count_qemu(self, pid):
        """For the verdict only (P-01c option (a): every program stays traced): a QEMU-named program is the pinned one
        (its image, /proc/<pid>/exe, has the lock's SHA-256) or another one of that name."""
        if not is_qemu(pid):
            return
        try:
            digest = sha256("/proc/%d/exe" % pid)
        except OSError:
            digest = None
        if self.pinned is not None and digest == self.pinned:
            self.n_pinned += 1
        else:
            self.n_kept += 1
            say("pid %d is named qemu-system-* but its sha256 %s is not the pinned QEMU (locks/host-tools.lock): it is "
                "traced, as every program is" % (pid, digest))

    # -- the exec check ------------------------------------------------------------------------------------------
    def file_ok(self, what, path, cwd):
        full = os.path.realpath(path if os.path.isabs(path) else os.path.join(cwd, path))
        try:
            if not stat.S_ISREG(os.stat(full).st_mode):
                return "%s %s is not a regular file" % (what, show(path))
            digest = sha256(full)
            if digest in self.policy.hashes or system_file(full):
                return None
        except OSError as e:
            return "%s %s can't be read (%s)" % (what, show(path), e.strerror)
        return "%s %s (sha256 %s) is not the block or a declared uses file" % (what, show(path), digest)

    def check(self, pid):
        argv = [a.decode("utf-8", "surrogateescape") for a in proc_text(pid, "cmdline").split(b"\0")[:-1]]
        exe = os.readlink("/proc/%d/exe" % pid)
        cwd = os.readlink("/proc/%d/cwd" % pid)
        for i, a in enumerate(argv[1:], 1):
            if bc.SLEEP.search(a):
                return "argument %d holds a QEMU sleep option (R216)" % i
            if a in ("-readconfig", "--readconfig") or a.startswith(("-readconfig=", "--readconfig=")):
                return "argument %d is a QEMU -readconfig option (R237 Q4)" % i
            if a in ("-icount", "--icount"):
                if i + 1 >= len(argv):
                    return "-icount with no value"
                why = self.policy.icount(argv[i + 1])
                if why:
                    return why
            elif a.startswith(("-icount=", "--icount=")):
                return "argument %d: -icount written as %s" % (i, a)
        base = os.path.basename(exe)
        if base in SHELLS:
            return self.check_shell(pid, base, argv, cwd)
        if PYTHON.match(base):
            return self.check_python(argv, cwd)
        return None

    def environ(self, pid):
        return {k.decode("utf-8", "surrogateescape"): v.decode("utf-8", "surrogateescape") for k, v in
                (e.split(b"=", 1) for e in proc_text(pid, "environ").split(b"\0") if b"=" in e)}

    @staticmethod
    def is_tty(pid, fd):
        try:
            t = os.readlink("/proc/%d/fd/%d" % (pid, fd))
        except OSError:
            return False
        return t.startswith(("/dev/pts/", "/dev/tty")) or t == "/dev/console"

    @staticmethod
    def startup_files(base, a, env, interactive):
        """(what, path) for each file the new shell reads as it starts (plan 2b)."""
        home = env.get("HOME", "")

        def h(name):
            return os.path.join(home, name) if home else None
        out = []
        if a["rcfile"] is not None:
            out.append(("rcfile", a["rcfile"]))
        if base in ("bash", "rbash"):
            posix = a["posix"] or "POSIXLY_CORRECT" in env
            if a["l"] and not a["noprofile"]:
                out.append(("login profile", "/etc/profile"))
                names = (".profile",) if posix else (".bash_profile", ".bash_login", ".profile")
                first = next((h(n) for n in names if h(n) and os.path.lexists(h(n))), None)
                if first:
                    out.append(("login profile", first))
                out.append(("login logout file", h(".bash_logout")))
            if interactive and posix and env.get("ENV"):
                out.append(("ENV file", env["ENV"]))
            elif interactive and not a["l"] and not a["norc"] and a["rcfile"] is None:
                out += [("rc file", "/etc/bash.bashrc"), ("rc file", h(".bashrc"))]
            shlvl = env.get("SHLVL", "")
            if (not interactive and (env.get("SSH_CLIENT") or env.get("SSH2_CLIENT")) and not a["norc"]
                    and a["rcfile"] is None and not (shlvl.isdigit() and int(shlvl) >= 1)):
                out += [("rc file (ssh)", "/etc/bash.bashrc"), ("rc file (ssh)", h(".bashrc"))]
        else:
            if a["l"]:
                out += [("login profile", "/etc/profile"), ("login profile", h(".profile"))]
            if interactive and env.get("ENV"):
                out.append(("ENV file", env["ENV"]))
        return [(what, p) for what, p in out if p]

    def check_shell(self, pid, base, argv, cwd):
        a = shell_argv(argv)
        env = self.environ(pid)
        if base in UNMODELLED:
            return "%s's startup files are not modelled by this guard (P-01c scope 2): refused" % base
        funcs = sorted(k for k in env if k.startswith("BASH_FUNC_"))
        if funcs:
            return "the shell's environment imports a function (%s): it would run with no exec (R258 Q7)" % funcs[0]
        interactive = a["i"] or (not a["c"] and a["operand"] is None and self.is_tty(pid, 0) and self.is_tty(pid, 2))
        for what, p in self.startup_files(base, a, env, interactive):
            if what == "ENV file" and ("$" in p or "`" in p):
                return "ENV %r is expanded by the shell (not modelled): refused" % p
            full = p if os.path.isabs(p) else os.path.join(cwd, p)
            if what == "rcfile" or os.path.lexists(full):
                why = self.file_ok("the shell's %s" % what, p, cwd)
                if why:
                    return why
        if a["operand"] is not None:
            why = self.file_ok("script", a["operand"], cwd)
            if why:
                return why
        if a["command"] is not None:
            r = RunTimeRuns(self.policy, cwd, env)
            r.scan(a["command"] + "\n")
            bad = [x for s, _, x in r.out if s == "REFUSED"]
            if bad:
                return "the shell's -c code %r: %s" % (a["command"][:300], bad[0])
        if env.get("BASH_ENV"):
            if "$" in env["BASH_ENV"] or "`" in env["BASH_ENV"]:
                return "BASH_ENV %r is expanded by the shell (not modelled): refused" % env["BASH_ENV"]
            why = self.file_ok("BASH_ENV file", env["BASH_ENV"], cwd)
            if why:
                return why
        return None

    def check_python(self, argv, cwd):
        kind, val = python_argv(argv)
        if kind == "script":
            return self.file_ok("script", val, cwd)
        if kind == "module":
            return "python -m %s runs a module found on its path, not a declared file" % val
        if kind == "code" and not any(val.encode("utf-8", "surrogateescape") in t for t in self.policy.texts):
            return "inline Python (-c) whose code is not in the block or a declared uses file: %r" % val[:300]
        return None

    # -- process handling ----------------------------------------------------------------------------------------
    def cont(self, pid, sig=0):
        try:
            ptrace(PTRACE_CONT, pid, 0, sig)
        except OSError:
            pass                                      # it died meanwhile; its exit is reported by waitpid

    def kill_traced(self, qemu_term=False):
        """SIGKILL every process this guard still traces (checked by TracerPid, so a reused pid is never hit);
        returns how many processes (thread groups) that was. qemu_term: a QEMU gets SIGTERM instead, and the
        return is (others killed, QEMU programs sent SIGTERM)."""
        me, groups = str(os.getpid()), set()
        for p in list(self.traced):
            try:
                fields = dict(l.split(":", 1) for l in proc_text(p, "status").decode("utf-8", "replace").splitlines()
                              if ":" in l)
            except OSError:
                continue
            if fields.get("TracerPid", "").strip() == me:
                groups.add(int(fields.get("Tgid", str(p)).strip()))
        n = q = 0
        for g in groups:
            try:
                if qemu_term and is_qemu(g):
                    say("stopping QEMU pid %d, still running (SIGTERM; SIGKILL after 10 s)" % g)
                    os.kill(g, signal.SIGTERM)
                    q += 1
                else:
                    os.kill(g, signal.SIGKILL)
                    n += 1
            except OSError:
                pass
        return (n, q) if qemu_term else n

    def refuse(self, pid, why):
        try:
            argv = proc_text(pid, "cmdline").split(b"\0")[:-1]
            what = "pid %d exe %s argv %s" % (pid, show(os.readlink("/proc/%d/exe" % pid)),
                                              [a.decode("utf-8", "replace") for a in argv])
        except OSError:
            what = "pid %d" % pid
        if self.refusal is None:
            self.refusal = "%s: %s" % (what, why)     # the verdict line prints it
        else:
            say("also refused at run time: %s: %s" % (what, why))
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        self.kill_traced()

    def run(self, top):
        top_status, deadline = None, None
        while True:
            try:
                pid, st = os.waitpid(-1, WALL | (os.WNOHANG if deadline is not None else 0))
            except ChildProcessError:
                break
            if pid == 0:                              # a QEMU was sent SIGTERM at the end: SIGKILL after 10 s
                if time.monotonic() >= deadline:
                    self.kill_traced()
                    deadline = None
                else:
                    time.sleep(0.05)
                continue
            if os.WIFEXITED(st) or os.WIFSIGNALED(st):
                self.traced.discard(pid)
                if pid == top:
                    top_status = st
                    if self.refusal is None:
                        self.left_killed, self.qemu_stopped = self.kill_traced(qemu_term=True)
                        if self.qemu_stopped:
                            deadline = time.monotonic() + 10
                continue
            if not os.WIFSTOPPED(st):
                continue
            sig, event = os.WSTOPSIG(st), (st >> 16) & 0xFF
            if pid not in self.traced:                # a new process's first stop, before its parent's fork event
                self.traced.add(pid)
                self.started.add(pid)
                self.cont(pid, 0 if sig == signal.SIGSTOP else sig)
                continue
            if sig == signal.SIGTRAP and event in (EV_FORK, EV_VFORK, EV_CLONE):
                msg = ctypes.c_ulong(0)
                try:
                    ptrace(PTRACE_GETEVENTMSG, pid, 0, ctypes.addressof(msg))
                    self.traced.add(msg.value)
                except OSError:
                    pass
                self.cont(pid)
                continue
            if sig == signal.SIGTRAP and event == EV_EXEC:
                self.execs += 1
                try:
                    why = self.check(pid)
                except OSError as e:
                    why = "the new program could not be read (%s)" % e.strerror   # fail closed
                if why is not None or self.refusal is not None:
                    self.refuse(pid, why or "a refusal is already in force")
                    continue
                self.count_qemu(pid)
                self.cont(pid)
                continue
            if sig == signal.SIGSTOP and pid not in self.started:
                self.started.add(pid)                 # the automatic first stop of a traced new process
                self.cont(pid)
                continue
            if sig in (signal.SIGSTOP, signal.SIGTSTP, signal.SIGTTIN, signal.SIGTTOU):
                info = ctypes.create_string_buffer(128)
                try:
                    ptrace(PTRACE_GETSIGINFO, pid, 0, ctypes.addressof(info))
                except OSError:
                    self.cont(pid)                    # a group stop: resumed (a stated limit)
                    continue
            if is_qemu(pid):
                self.qemu_signals += 1                # R258: the verdict counts the signals passed on to QEMU
            self.cont(pid, sig)                       # pass the signal on
        return top_status


def main(argv):
    if len(argv) < 5 or argv[1] != "--block" or "--" not in argv:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    block = argv[2]
    rest = argv[3:]
    verdict_file = None
    if rest[0] == "--verdict":
        verdict_file, rest = rest[1], rest[2:]
    if not rest or rest[0] != "--" or len(rest) < 2:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    cmd = rest[1:]

    def verdict(line, rc):
        say(line[len("execguard: "):])
        if verdict_file:
            with open(verdict_file, "w", encoding="utf-8") as f:
                f.write(line + "\n")
        return rc

    try:
        policy = Policy(block)
    except (OSError, ValueError) as e:
        return verdict("execguard: REFUSED, nothing was run: the block can't be read (%s)" % e, REFUSED_RC)
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(s, lambda *_: None)

    r_fd, w_fd = os.pipe()
    pid = os.fork()
    if pid == 0:
        try:
            os.close(r_fd)
            for s in (signal.SIGPIPE, signal.SIGXFSZ, signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
                signal.signal(s, signal.SIG_DFL)
            if libc.ptrace(PTRACE_TRACEME, 0, None, None) != 0:
                os.write(w_fd, b"PTRACE_TRACEME: " + os.strerror(ctypes.get_errno()).encode())
                os._exit(REFUSED_RC)
            os.write(w_fd, b"ok")
            os.close(w_fd)
            os.kill(os.getpid(), signal.SIGSTOP)
            os.execvp(cmd[0], cmd)
        except BaseException as e:                    # pylint: disable=broad-except
            try:
                os.write(2, ("execguard: the command could not start: %s\n" % e).encode())
            except OSError:
                pass
        os._exit(127)

    os.close(w_fd)
    with os.fdopen(r_fd, "rb") as f:
        hello = f.read(200)
    if hello != b"ok":
        try:
            os.waitpid(pid, 0)
        except ChildProcessError:
            pass
        why = hello.decode("utf-8", "replace") or "the child ended before it was traced"
        return verdict("execguard: REFUSED, nothing was run: tracing could not start (%s)" % why, REFUSED_RC)
    g = Guard(policy)
    try:
        _, st = os.waitpid(pid, WALL)
        if not (os.WIFSTOPPED(st) and os.WSTOPSIG(st) == signal.SIGSTOP):
            raise OSError(0, "the child did not stop before its exec (status %d)" % st)
        ptrace(PTRACE_SETOPTIONS, pid, 0, O_TRACEFORK | O_TRACEVFORK | O_TRACECLONE | O_TRACEEXEC | O_EXITKILL)
    except OSError as e:
        try:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
        except OSError:
            pass
        return verdict("execguard: REFUSED, nothing was run: tracing could not start (%s)" % (e.strerror or e),
                       REFUSED_RC)
    g.traced.add(pid)
    g.started.add(pid)
    g.cont(pid)
    try:
        st = g.run(pid)
    except BaseException as e:                        # pylint: disable=broad-except
        g.kill_traced()
        return verdict("execguard: REFUSED: guard error (%s: %s); every traced process was killed"
                       % (type(e).__name__, e), REFUSED_RC)
    if g.refusal is not None:
        return verdict("execguard: REFUSED at run time: " + g.refusal, REFUSED_RC)
    if st is None:
        return verdict("execguard: REFUSED: guard error (the command's own exit was not seen)", REFUSED_RC)
    rc = os.WEXITSTATUS(st) if os.WIFEXITED(st) else 128 + os.WTERMSIG(st)
    left = "killed %d process%s left by the block" % (g.left_killed, "" if g.left_killed == 1 else "es")
    return verdict("execguard: PASS (execs checked: %d; pinned QEMU programs traced (locks/host-tools.lock): %d; "
                   "QEMU-named programs kept traced (not the pinned binary): %d; signals passed on to QEMU programs: %d; "
                   "%s; QEMU still running at the end and stopped: %d; command exit %d)"
                   % (g.execs, g.n_pinned, g.n_kept, g.qemu_signals, left, g.qemu_stopped, rc), rc)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
