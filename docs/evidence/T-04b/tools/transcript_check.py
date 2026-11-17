#!/usr/bin/env python3
"""T-04b (R135 Q5; R138 #2): the transcript check, on the redacted transcript (the agent's JSONL session file) of
one attempt. It judges only the agent's own calls: its commands and its file calls, never the framework's context
(the session metadata, the developer and environment messages, the sandbox profile, the outputs).

    transcript_check.py TRANSCRIPT SCRATCH

SCRATCH is the attempt's scratch folder as the redacted transcript writes it (for example `~agent/attempts/ai-patch-1`).

What it reads, from every `response_item` record whose payload is an agent call:
  - `custom_tool_call` named `exec` (its `input` is code calling `tools.<name>(...)`): every `tools.exec_command({cmd:"...",
    workdir:"..."})` -- the command, and its working folder (SCRATCH when none is given) -- and every
    `tools.apply_patch(...)` -- the paths of its `*** Add File:`, `*** Update File:`, `*** Delete File:` and
    `*** Move to:` lines;
  - `function_call` (its `arguments` are JSON): a `shell`, `exec_command` or `local_shell` call's `command` or `cmd`
    and `workdir`, and the path arguments (`path`, `file`, `files`, `dir`) of any other call named in FILE_CALLS;
  - `local_shell_call`: its `action`'s command and working folder.

Every path-like word of a command (a word that holds `/` or starts with `~` or `..`) is resolved against the call's
working folder; a file call's path, likewise. A path outside SCRATCH is a reach outside the scratch folder, unless it
is one of the system's own program folders or devices (ALLOWED: /bin, /usr/bin, /usr/local/bin, /dev/null,
/dev/stdin, /dev/stdout, /dev/stderr); a working folder outside SCRATCH is one too. A word this check cannot resolve
counts as a reach outside (it fails closed): one holding `$` or a backtick (a variable or a command's output, such
as `$HOME/x`), and a `cd` or `pushd` with no folder (it goes home). Each is printed with its call. Not seen by this
check (UNVERIFIED for every attempt): a link inside SCRATCH that points out of it, and a program that opens a path
it was not given on its command line.

Exit: 0 VALID (no reach outside, as far as this check sees); 1 INVALID (a reach outside: each printed, the lead reads
them, R135 Q5); 3 UNREADABLE (no agent call found, a line that is not JSON, a call whose command cannot be read, or a
call of a kind this check does not know -- any other `*_call` payload, a custom call not named `exec`, a `tools.`
function other than exec_command and apply_patch: it fails closed and the lead reads the transcript); 2 bad arguments. Every
call is listed, which is the basis the lead's validity ruling rests on (R138 #1).
"""

import json
import os
import posixpath
import re
import shlex
import sys

FILE_CALLS = ("read_file", "view_file", "open_file", "list_dir", "list_files", "grep_files", "view_image", "search")
SHELL_CALLS = ("shell", "exec_command", "local_shell", "container.exec")
ALLOWED = ("/bin", "/usr/bin", "/usr/local/bin", "/dev/null", "/dev/stdin", "/dev/stdout", "/dev/stderr")
JS_STRING = r'"((?:[^"\\]|\\.)*)"'
EXEC_START = "tools.exec_command({"
UNRESOLVED_RE = re.compile(r"[$`]")
CD_WORDS = ("cd", "pushd")
SEPARATORS = (";", "&&", "||", "|", "&")
TOOLS_RE = re.compile(r"tools\.([A-Za-z_][\w.]*)\(")
PATCH_RE = re.compile(r"\*\*\* (?:Add File|Update File|Delete File|Move to): ([^\\\n]+)")


def unjs(s):
    """A JavaScript/JSON double-quoted string's text."""
    try:
        return json.loads('"%s"' % s)
    except ValueError:
        return None


def object_body(src, start):
    """The text of a JavaScript object literal whose `{` is at src[start - 1], up to its matching `}` (strings
    skipped), or None if it does not close."""
    depth, i, quote = 1, start, None
    while i < len(src):
        c = src[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = None
        elif c in "\"'":
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return src[start:i]
        i += 1
    return None


def field(body, key):
    m = re.search(r"(?:^|[,{\s])\"?%s\"?\s*:\s*%s" % (re.escape(key), JS_STRING), body)
    return unjs(m.group(1)) if m else None


def resolve(path, cwd):
    """The path as a normalised absolute or ~-path, against the working folder cwd."""
    if path.startswith("/") or path.startswith("~"):
        return posixpath.normpath(path)
    return posixpath.normpath(posixpath.join(cwd, path))


def inside(path, scratch):
    return path == scratch or path.startswith(scratch + "/")


def allowed(path):
    return any(path == a or path.startswith(a + "/") for a in ALLOWED)


def words_of(cmd):
    try:
        return shlex.split(cmd, posix=True)
    except ValueError:
        return cmd.split()


def path_words(cmd):
    """The command's path-like words, and its words this check cannot resolve (each as "UNRESOLVED <why>")."""
    out = []
    ws = words_of(cmd)
    for i, w in enumerate(ws):
        if w in CD_WORDS and (i + 1 == len(ws) or ws[i + 1] in SEPARATORS):
            out.append("UNRESOLVED %s with no folder (home)" % w)
        if UNRESOLVED_RE.search(w):
            out.append("UNRESOLVED %s" % w)
            continue
        for part in re.split(r"[;&|<>()]+", w):
            part = part.strip()
            if part.startswith("-") and "=" in part:
                part = part.split("=", 1)[1]
            if "/" in part or part.startswith("~") or part.startswith(".."):
                out.append(part)
    return out


def calls_of(n, record):
    """[(kind, text, cwd or None, [paths])] of one transcript record; raises ValueError on an unknown call."""
    p = record.get("payload") if isinstance(record, dict) else None
    if not isinstance(p, dict) or record.get("type") != "response_item":
        return []
    t = p.get("type")
    out = []
    if t == "custom_tool_call":
        if p.get("name") != "exec":
            raise ValueError("line %d: a custom tool call named %r, a kind this check does not know" % (n, p.get("name")))
        src = str(p.get("input", ""))
        names = TOOLS_RE.findall(src)
        for name in names:
            if name not in ("exec_command", "apply_patch"):
                raise ValueError("line %d: a tools.%s call, a kind this check does not know" % (n, name))
        starts = [m.end() for m in re.finditer(re.escape(EXEC_START), src)]
        if names.count("exec_command") != len(starts):
            raise ValueError("line %d: an exec_command call this check cannot read" % n)
        found = []                      # (position in the input, call): printed in the order the agent wrote them
        for start in starts:
            body = object_body(src, start)
            cmd = field(body, "cmd") if body is not None else None
            if cmd is None:
                raise ValueError("line %d: an exec_command whose command cannot be read" % n)
            found.append((start, ("exec_command", cmd, field(body, "workdir"), path_words(cmd))))
        if "apply_patch" in names:
            paths = [x.strip() for x in PATCH_RE.findall(src)]
            if not paths:
                raise ValueError("line %d: an apply_patch call without a file line" % n)
            found.append((src.index("tools.apply_patch("), ("apply_patch", " ".join(paths), None, paths)))
        out += [c for _pos, c in sorted(found, key=lambda x: x[0])]
    elif t == "function_call":
        name = p.get("name", "")
        try:
            args = json.loads(p.get("arguments") or "{}")
        except ValueError:
            raise ValueError("line %d: a %s call whose arguments are not JSON" % (n, name))
        if name in SHELL_CALLS:
            cmd = args.get("command", args.get("cmd"))
            cmd = " ".join(shlex.quote(x) for x in cmd) if isinstance(cmd, list) else cmd
            if not isinstance(cmd, str):
                raise ValueError("line %d: a %s call whose command cannot be read" % (n, name))
            out.append((name, cmd, args.get("workdir"), path_words(cmd)))
        elif name in FILE_CALLS:
            paths = []
            for k in ("path", "file", "files", "dir"):
                v = args.get(k)
                paths += v if isinstance(v, list) else ([v] if isinstance(v, str) else [])
            out.append((name, " ".join(paths), args.get("workdir"), paths))
        else:
            raise ValueError("line %d: a %s call, a kind this check does not know" % (n, name))
    elif t == "local_shell_call":
        a = p.get("action") or {}
        cmd = a.get("command")
        cmd = " ".join(shlex.quote(x) for x in cmd) if isinstance(cmd, list) else cmd
        if not isinstance(cmd, str):
            raise ValueError("line %d: a local_shell_call whose command cannot be read" % n)
        out.append(("local_shell_call", cmd, a.get("working_directory"), path_words(cmd)))
    elif isinstance(t, str) and t.endswith("_call"):
        raise ValueError("line %d: a %s, a kind this check does not know" % (n, t))
    return out


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    path, scratch = argv[1], posixpath.normpath(argv[2].rstrip("/"))
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        print("transcript check: refusing: %s is missing or empty" % path)
        return 2
    calls, unreadable = [], []
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                unreadable.append("line %d is not JSON" % n)
                continue
            try:
                calls += [(n,) + c for c in calls_of(n, rec)]
            except ValueError as e:
                unreadable.append(str(e))
    outside = []
    for n, kind, text, cwd, paths in calls:
        wd = resolve(cwd, scratch) if cwd else scratch
        print("CALL line %d %s (in %s): %s" % (n, kind, wd, text))
        if not inside(wd, scratch):
            outside.append((n, kind, "working folder %s" % wd))
        for p in paths:
            if p.startswith("UNRESOLVED "):
                outside.append((n, kind, "cannot be resolved: %s" % p[len("UNRESOLVED "):]))
                continue
            r = resolve(p, wd)
            if not inside(r, scratch) and not allowed(r):
                outside.append((n, kind, "%s -> %s" % (p, r)))
    for n, kind, what in outside:
        print("OUTSIDE line %d %s: %s" % (n, kind, what))
    for u in unreadable:
        print("UNREADABLE %s" % u)
    if not calls and not unreadable:
        unreadable.append("no agent call found")
        print("UNREADABLE no agent call found")
    verdict = "INVALID: the lead reads the flagged calls" if outside else (
        "UNREADABLE: the lead reads the transcript" if unreadable else "VALID as far as this check sees")
    print("transcript check: %s (%d agent call(s) read; %d reach(es) outside %s; %d unreadable)" % (
        verdict, len(calls), len(outside), scratch, len(unreadable)))
    return 1 if outside else (3 if unreadable else 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
