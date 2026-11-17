#!/usr/bin/env python3
"""T-04b R141 #5: the listing the review of writes through a descriptor a program did not open rests on. Read-only.

    python3 -I docs/evidence/T-04b/r141/fd_writes.py FILE...

For each C file (comments and string literals removed first), prints:
  - every call that writes through a descriptor or stream: write, writev, pwrite, pwritev, send, sendto, sendmsg,
    MsgSend*, devctl, dprintf, vdprintf, fwrite, fputs, fputc, putc, fprintf, vfprintf, printf, vprintf, puts, putchar,
    perror. Each is given with its line and its descriptor or stream argument (printf, vprintf, puts, putchar: stdout;
    perror: stderr);
  - every line where a descriptor is made: open, openat, creat, dup, dup2, dup3, fcntl F_DUPFD, pipe, socket,
    socketpair, fopen, fdopen, freopen, name_open, ConnectAttach, opendir;
  - every integer literal >= 3 used as a descriptor argument (write(3, ...) and the like): "LITERAL".
It decides nothing: the review (r141/fd-review.md) reads each write against the file's own descriptors.
"""

import re
import sys

WRITES = ("write", "writev", "pwrite", "pwritev", "send", "sendto", "sendmsg", "MsgSend", "MsgSendv", "MsgSendnc",
          "MsgSendvnc", "MsgSendsv", "MsgSendvs", "devctl", "dprintf", "vdprintf", "fwrite", "fputs", "fputc", "putc",
          "fprintf", "vfprintf", "printf", "vprintf", "puts", "putchar", "perror")
STDOUT_ONLY = {"printf": "stdout", "vprintf": "stdout", "puts": "stdout", "putchar": "stdout", "perror": "stderr"}
STREAM_LAST = {"fwrite": -1, "fputs": -1, "fputc": -1, "putc": -1}   # the stream is the last argument
MAKERS = ("open", "openat", "creat", "dup", "dup2", "dup3", "pipe", "socket", "socketpair", "fopen", "fdopen", "freopen",
          "name_open", "ConnectAttach", "opendir")


def strip(text):
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    text = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', text)
    return re.sub(r"'(?:\\.|[^'\\\n])'", "''", text)


def args_at(code, i):
    """The argument list of the call whose '(' is at code[i], split at top-level commas."""
    depth, j, start, out = 0, i, i + 1, []
    while j < len(code):
        c = code[j]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                out.append(code[start:j].strip())
                return out
        elif c == "," and depth == 1:
            out.append(code[start:j].strip())
            start = j + 1
        j += 1
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    call_re = re.compile(r"(?<![\w.>])(%s)\s*\(" % "|".join(sorted(set(WRITES) | set(MAKERS), key=len, reverse=True)))
    for path in argv[1:]:
        with open(path, encoding="utf-8") as f:
            code = strip(f.read())
        print("== %s" % path)
        for m in call_re.finditer(code):
            name, line = m.group(1), code.count("\n", 0, m.start()) + 1
            args = args_at(code, m.end() - 1)
            if name in MAKERS or (name == "fcntl"):
                print("  %5d MAKES  %s(%s)" % (line, name, ", ".join(args)[:90]))
                continue
            if name in STDOUT_ONLY:
                target = STDOUT_ONLY[name]
            elif name in STREAM_LAST:
                target = args[-1] if args else "?"
            else:
                target = args[0] if args else "?"
            lit = " LITERAL" if re.fullmatch(r"\d+", target or "") and int(target) >= 3 else ""
            print("  %5d WRITE  %-10s via %s%s" % (line, name, target, lit))
        for m in re.finditer(r"fcntl\s*\(([^;]*F_DUPFD[^;]*)\)", code):
            print("  %5d MAKES  fcntl(%s)" % (code.count("\n", 0, m.start()) + 1, m.group(1)[:90]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
