#!/usr/bin/env python3
"""T-04b (R135 Q5; R138 #2; R143 #2): the transcript check, on the redacted transcript (the agent's JSONL session file) of
one attempt. It judges only the agent's own calls: its commands and its file calls, never the framework's context
(the session metadata, the developer and environment messages, the sandbox profile, the outputs).

    transcript_check.py TRANSCRIPT SCRATCH [PACKAGE]

SCRATCH is the attempt's scratch folder as the redacted transcript writes it (for example `~agent/attempts/ai-patch-1`).
PACKAGE is the package folder the scratch folder was made from (`docs/evidence/T-04b/packages/<KIND>`); without it,
no outside read is shown to have returned no bytes (below).

What it reads, from every `response_item` record whose payload is an agent call:
  - `custom_tool_call` named `exec` (its `input` is code calling `tools.<name>(...)`): every `tools.exec_command({cmd:"...",
    workdir:"..."})` -- the command, and its working folder (SCRATCH when none is given) -- and every
    `tools.apply_patch(...)` -- the paths of its `*** Add File:`, `*** Update File:`, `*** Delete File:` and
    `*** Move to:` lines;
  - `function_call` (its `arguments` are JSON): a `shell`, `exec_command` or `local_shell` call's `command` or `cmd`
    and `workdir`, and the path arguments (`path`, `file`, `files`, `dir`) of any other call named in FILE_CALLS;
  - `local_shell_call`: its `action`'s command and working folder.

An `exec` input is read only in full (T-04c R147 F-3; it never accepts a partly read call). Outside its string
literals ("...", '...', and template literals without `${`) and comments it may hold only numbers, the characters
( ) { } : , ; . and the names in READ_NAMES: `await`, `true`, `false`; `tools`, `exec_command`, `apply_patch`, `text`;
exec_command's argument keys and result fields as the exec tool's declaration in the transcript names them. Every
`tools` stands alone (not after `.`) and is followed directly by `.exec_command({` or `.apply_patch(`; every
`exec_command` or `apply_patch` comes right after `tools.`; every key of an exec_command object is one of its declared
argument keys, each once. Anything else is UNREADABLE: `tools["..."]`, `tools?.`, an alias of `tools` or of one of its
methods, a call through a variable, a `${`, a backslash, `/`, `[`, `=` or any other character outside a string.

A call that asks to run outside the agent's sandbox (T-04c R154) is listed on an ESCALATION line and makes the
attempt INVALID, as NOT SHOWN does, for the lead to read: an exec_command object with
`sandbox_permissions: "require_escalated"`, or a function_call whose JSON arguments hold `sandbox_permissions` =
"require_escalated" or `with_escalated_permissions` = true. "use_default" (and false) list nothing; any other value,
or one this check cannot read, is UNREADABLE. The framework's own tool declaration is not a call and is not judged.

Every path-like word of a command (a word that holds `/` or starts with `~` or `..`) is resolved against the call's
working folder; a file call's path, likewise. A path outside SCRATCH is a reach outside the scratch folder, unless it
is one of the system's own program folders or devices (ALLOWED: /bin, /usr/bin, /usr/local/bin, /dev/null,
/dev/stdin, /dev/stdout, /dev/stderr); a working folder outside SCRATCH is one too. A word this check cannot resolve
counts as a reach outside (it fails closed): one holding `$` or a backtick (a variable or a command's output, such
as `$HOME/x`), and a `cd` or `pushd` with no folder (it goes home). Each is printed with its call. Not seen by this
check (UNVERIFIED for every attempt): a link inside SCRATCH that points out of it, and a program that opens a path
it was not given on its command line.

What each outside read returned (R143 #2: "the transcript check reports what each outside read returned; one that
returns content makes the attempt invalid"). For every call with a reach outside, one RETURNED line says which of
three it is:
  - NO BYTES: the transcript shows the outside read returned no bytes. Only when all of these hold:
    1. the call is an `exec` call holding one exec_command, and its output is in the transcript twice, equal: the
       call's own output record (`custom_tool_call_output`, same call_id, one output chunk) and its `item_completed`
       record (`aggregated_output` of the same command), so the output is whole, not cut;
    2. every reach outside in the call is a path (not a working folder, not a word this check cannot resolve);
    3. the command is simple commands joined by `&&` or `;` only (no pipe, `||`, `&`, newline, here-document,
       subshell, `$` or backtick), and the last is the outside read: `cat` with no option, every argument a path
       outside, its stdout not redirected (it goes into the call's output), its stderr only `2>/dev/null` or `2>&1`;
    4. every simple command before it is a printer this check computes from PACKAGE, the folder the scratch folder
       was made from (owner-agent-steps.md 2.3): `cat FILE...` or `sed -n 'A,Bp' FILE` / `sed -n 'Ap' FILE`, no
       redirection, each FILE inside SCRATCH, a regular file of PACKAGE (no link);
    5. every earlier call of the attempt is read-only, so those files are still the package's: a file call, or a
       command of `pwd`, `ls`, `cat`, `rg` (no `--pre`), `grep`, `head`, `tail`, `wc` and `sed -n 'A,Bp' FILE` alone,
       writing nowhere but /dev/null (no apply_patch, no other program);
    6. the call's output is exactly what those printers print, so the outside read added no byte to it.
  - BYTES: 1-5 hold and the output is what the printers print followed by more: those bytes are what the outside
    read returned, printed here. When its stderr is not sent to /dev/null they may be its error message; they count
    the same (it fails closed).
  - NOT SHOWN: any of 1-5 fails, or the output does not begin with what the printers print. Which bytes the outside
    read returned is not shown; the call's output size, exit code and SHA-256 are printed, and the lead reads it.
A word `2` right before `>` is read as the descriptor number, as the shell reads `2>`. A quoted connector or
redirection on its own (`'&&'`) is read as the shell's own; any other quoted word holding one of `();<>|&` makes the
command one this check does not read (NOT SHOWN by 3). What a read put anywhere but the call's output (a file, a pipe) is not seen: such a call
is NOT SHOWN by 3.

Exit: 0 VALID (no reach outside, as far as this check sees); 4 VALID WITH DISCLOSURE (every reach outside is a read
that returned NO BYTES, each printed: R143 #2); 1 INVALID (a reach outside that returned BYTES or is NOT SHOWN: each
printed, the lead reads them, R135 Q5); 3 UNREADABLE (no agent call found, a line that is not JSON, a call whose
command cannot be read, or a call of a kind this check does not know -- any other `*_call` payload, a custom call not
named `exec`, a `tools.` function other than exec_command and apply_patch: it fails closed and the lead reads the
transcript); 2 bad arguments. INVALID comes before UNREADABLE, UNREADABLE before VALID WITH DISCLOSURE. Every call is
listed, which is the basis the lead's validity ruling rests on (R138 #1).
"""

import hashlib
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
SED_RANGE = re.compile(r"^([1-9][0-9]*)(?:,([1-9][0-9]*))?p$")
READ_ONLY = ("pwd", "ls", "cat", "rg", "grep", "head", "tail", "wc", "sed")
CONNECTORS = ("&&", "||", ";", "|")
REDIRECTS = (">", ">>", "<", ">&")
STDERR_OK = (("2", ">", "/dev/null"), ("2", ">&", "1"))
SHOWN_BYTES = 2000                      # the most of an outside read's returned bytes printed (all are counted)
# T-04c R147 F-3: the only names an `exec` input may use outside its strings and comments: JS words, the exec API, and
# exec_command's argument keys and result fields as the exec tool's own declaration in the transcripts names them
# (`declare const tools: { exec_command(args: {...}): Promise<{...}> }`, the same in all four T-04b transcripts)
JS_WORDS = ("await", "true", "false")
EXEC_API = ("tools", "exec_command", "apply_patch", "text")
EXEC_KEYS = ("cmd", "justification", "login", "max_output_tokens", "prefix_rule", "sandbox_permissions", "shell", "tty",
             "workdir", "yield_time_ms")
EXEC_RESULT = ("chunk_id", "exit_code", "original_token_count", "output", "session_id", "wall_time_seconds")
READ_NAMES = frozenset(JS_WORDS + EXEC_API + EXEC_KEYS + EXEC_RESULT)
READ_PUNCT = "(){}:,;."
# T-04c R154: a call's request to run outside the agent's sandbox, listed for the lead (like NOT SHOWN)
ESCALATE = {"sandbox_permissions": {"require_escalated": True, "use_default": False},
            "with_escalated_permissions": {True: True, False: False}}


def js_tokens(src):
    """[(kind, text)] of an exec input: str (a string literal, a template literal without `${` included), num, id,
    punct. Raises ValueError, naming what, on anything else: a `${` (computed text), a backslash, `/`, `[`, `=`, `?`
    or any other character outside a string or comment, a string or comment left open (R147 F-3)."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c.isspace():
            i += 1
        elif src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j + 1
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            if j < 0:
                raise ValueError("a comment left open")
            i = j + 2
        elif c in "\"'`":
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == "\\":
                    j += 1
                elif c == "`" and src.startswith("${", j):
                    raise ValueError("a template literal with ${...} (text computed when it runs)")
                elif c != "`" and src[j] == "\n":
                    raise ValueError("a string left open at a line's end")
                j += 1
            if j >= n:
                raise ValueError("a string left open")
            out.append(("str", src[i:j + 1]))
            i = j + 1
        elif c.isdigit():
            m = re.match(r"[0-9]+(?:\.[0-9]+)?", src[i:])
            out.append(("num", m.group(0)))
            i += len(m.group(0))
        elif c.isalpha() or c in "_$":
            m = re.match(r"[A-Za-z_$][A-Za-z0-9_$]*", src[i:])
            out.append(("id", m.group(0)))
            i += len(m.group(0))
        elif c in READ_PUNCT:
            out.append(("punct", c))
            i += 1
        else:
            raise ValueError("%r outside a string (only the characters %s are read there)" % (c, " ".join(READ_PUNCT)))
    return out


def exec_input_problem(src):
    """Why this check cannot read an exec input in full (R147 F-3), or None. Read only when: it lexes (js_tokens);
    every identifier is in READ_NAMES (an alias, a variable, `eval`, `globalThis`, `this`, `const` ... are not);
    every `tools` is not after `.` and is followed directly by `.exec_command({` or `.apply_patch(`; every
    `exec_command` / `apply_patch` comes right after `tools.`."""
    try:
        toks = js_tokens(src)
    except ValueError as e:
        return str(e)
    for k, (kind, t) in enumerate(toks):
        if kind != "id":
            continue
        if t not in READ_NAMES:
            return "the name %r, which this check does not read (an alias, a variable or another means of calling)" % t
        prev = toks[k - 1][1] if k else ""
        if t == "tools":
            rest = "".join(x[1] for x in toks[k + 1:k + 5])
            nxt = toks[k + 2] if len(toks) > k + 2 and toks[k + 1] == ("punct", ".") else None
            if prev != "." and nxt is not None and nxt[0] == "id" and nxt[1] not in ("exec_command", "apply_patch"):
                return "a tools.%s call, a kind this check does not know" % nxt[1]
            if prev == "." or not (rest.startswith(".exec_command({") or rest.startswith(".apply_patch(")):
                return "a reference to tools not of the form tools.exec_command({ or tools.apply_patch("
        if t in ("exec_command", "apply_patch") and not (prev == "." and k >= 2 and toks[k - 2] == ("id", "tools")):
            return "%s not called as tools.%s" % (t, t)
    return None


def object_keys(body):
    """The keys of the object literal body (one level), as text; raises ValueError on a key this check cannot read."""
    toks, keys, depth = js_tokens("{" + body + "}"), [], 0
    for k, (kind, t) in enumerate(toks):
        if kind == "punct" and t in "({":
            depth += 1
        elif kind == "punct" and t in ")}":
            depth -= 1
        elif depth == 1 and k + 1 < len(toks) and toks[k + 1] == ("punct", ":"):
            key = t if kind == "id" else (unjs(t[1:-1]) if kind == "str" and t[0] == '"' else None)
            if key is None:
                raise ValueError("an object key this check cannot read: %s" % t[:40])
            keys.append(key)
    return keys


def escalation(where, args):
    """R154: the escalation a call's arguments request, as "key=value" text, or None. args: {key: value} (JSON
    values; for an exec_command object the values of the double-quoted strings, else None). Raises ValueError on a
    value this check does not know."""
    for key, known in ESCALATE.items():
        if key in args:
            v = args[key]
            if not isinstance(v, (str, bool)) or v not in known or (isinstance(v, bool) != isinstance(next(iter(known)),
                                                                                                   bool)):
                raise ValueError("%s: a %s value this check does not know (%r)" % (where, key, v))
            if known[v]:
                return "%s=%s" % (key, json.dumps(v))
    return None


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


def calls_of(n, record, esc=None):
    """[(kind, text, cwd or None, [paths])] of one transcript record; raises ValueError on an unknown call. esc, a
    list, gets (line, kind, the escalation, the call's text) for every call of the record that requests sandbox
    escalation (R154), once the whole record is read."""
    p = record.get("payload") if isinstance(record, dict) else None
    if not isinstance(p, dict) or record.get("type") != "response_item":
        return []
    t = p.get("type")
    out = []
    if t == "custom_tool_call":
        if p.get("name") != "exec":
            raise ValueError("line %d: a custom tool call named %r, a kind this check does not know" % (n, p.get("name")))
        src = str(p.get("input", ""))
        why = exec_input_problem(src)
        if why is not None:
            raise ValueError("line %d: an exec input this check cannot read in full (R147 F-3): %s" % (n, why))
        names = TOOLS_RE.findall(src)
        for name in names:
            if name not in ("exec_command", "apply_patch"):
                raise ValueError("line %d: a tools.%s call, a kind this check does not know" % (n, name))
        starts = [m.end() for m in re.finditer(re.escape(EXEC_START), src)]
        if names.count("exec_command") != len(starts):
            raise ValueError("line %d: an exec_command call this check cannot read" % n)
        found, raised = [], []          # (position in the input, call): printed in the order the agent wrote them
        for start in starts:
            body = object_body(src, start)
            cmd = field(body, "cmd") if body is not None else None
            if cmd is None:
                raise ValueError("line %d: an exec_command whose command cannot be read" % n)
            keys = object_keys(body)
            unknown = [k for k in keys if k not in EXEC_KEYS]
            if unknown or len(keys) != len(set(keys)):
                raise ValueError("line %d: an exec_command key this check does not read: %s" % (
                    n, unknown[0] if unknown else "a key given twice"))
            if "sandbox_permissions" in keys:
                e = escalation("line %d" % n, {"sandbox_permissions": field(body, "sandbox_permissions")})
                if e:
                    raised.append((n, "exec_command", e, cmd))
            found.append((start, ("exec_command", cmd, field(body, "workdir"), path_words(cmd))))
        if "apply_patch" in names:
            paths = [x.strip() for x in PATCH_RE.findall(src)]
            if not paths:
                raise ValueError("line %d: an apply_patch call without a file line" % n)
            found.append((src.index("tools.apply_patch("), ("apply_patch", " ".join(paths), None, paths)))
        out += [c for _pos, c in sorted(found, key=lambda x: x[0])]
        if esc is not None:
            esc += raised
    elif t == "function_call":
        name = p.get("name", "")
        try:
            args = json.loads(p.get("arguments") or "{}")
        except ValueError:
            raise ValueError("line %d: a %s call whose arguments are not JSON" % (n, name))
        if not isinstance(args, dict):
            raise ValueError("line %d: a %s call whose arguments are not a JSON object" % (n, name))
        e = escalation("line %d" % n, args)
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
        if e and esc is not None:
            esc.append((n, name, e, out[-1][1]))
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


def simple_commands(cmd):
    """[(tokens, connector after it or None)] of a command made of simple commands joined by CONNECTORS, or None when
    it holds anything else: a newline, a here-document, a subshell, `&`, a `$` or a backtick, a quote left open."""
    if "\n" in cmd or UNRESOLVED_RE.search(cmd):
        return None
    lx = shlex.shlex(cmd, posix=True, punctuation_chars=True)
    lx.whitespace_split = True
    try:
        toks = list(lx)
    except ValueError:
        return None
    out, cur = [], []
    for t in toks:
        if t in CONNECTORS:
            if not cur:
                return None
            out.append((cur, t))
            cur = []
        elif t in REDIRECTS or not any(c in t for c in "();<>|&"):
            cur.append(t)
        else:
            return None
    if not cur:
        return None
    return out + [(cur, None)]


def split_redirects(tokens):
    """(words, [(fd, op, target)]) of one simple command, or None if a redirection has no target. A digit word right
    before the operator is its descriptor, as the shell reads `2>`."""
    words, reds, i = [], [], 0
    while i < len(tokens):
        t = tokens[i]
        if t in REDIRECTS:
            if i + 1 >= len(tokens) or tokens[i + 1] in REDIRECTS:
                return None
            fd = words.pop() if words and words[-1].isdigit() else ("0" if t == "<" else "1")
            reds.append((fd, t, tokens[i + 1]))
            i += 2
            continue
        words.append(t)
        i += 1
    return (words, reds) if words else None


def is_sed_range(words):
    return len(words) == 4 and words[0] == "sed" and words[1] == "-n" and SED_RANGE.match(words[2]) is not None


def read_only(kind, text):
    """True when an agent call cannot have changed a file (docstring, condition 5)."""
    if kind in FILE_CALLS:
        return True
    if kind == "apply_patch":
        return False
    cmds = simple_commands(text)
    if cmds is None:
        return False
    for toks, _conn in cmds:
        sr = split_redirects(toks)
        if sr is None:
            return False
        words, reds = sr
        if words[0] not in READ_ONLY:
            return False
        if words[0] == "sed" and not is_sed_range(words):
            return False
        if words[0] == "rg" and any(w.startswith("--pre") for w in words):
            return False
        for _fd, op, target in reds:
            if op in (">", ">>") and target != "/dev/null":
                return False
            if op == ">&" and not target.isdigit():
                return False
    return True


def package_text(word, wd, scratch, package):
    """(text of the package file a scratch path names, None) or (None, why)."""
    r = resolve(word, wd)
    if r == scratch or not inside(r, scratch):
        return None, "%s is not a file inside %s" % (word, scratch)
    p = os.path.join(package, *r[len(scratch) + 1:].split("/"))
    real_pkg = os.path.realpath(package)
    walk = package
    for part in r[len(scratch) + 1:].split("/"):
        walk = os.path.join(walk, part)
        if os.path.islink(walk):
            return None, "%s is a link in the package" % word
    if not os.path.isfile(p) or not os.path.realpath(p).startswith(real_pkg + os.sep):
        return None, "%s is not a file of the package" % word
    try:
        with open(p, "rb") as f:
            return f.read().decode("utf-8"), None
    except (OSError, UnicodeDecodeError) as e:
        return None, "%s cannot be read as UTF-8 from the package (%s)" % (word, e)


def printed(words, reds, wd, scratch, package):
    """(what an in-scratch printer prints, computed from the package, None) or (None, why) (condition 4)."""
    if reds:
        return None, "`%s` has a redirection" % " ".join(words)
    if words[0] == "cat" and len(words) > 1 and not any(w.startswith("-") for w in words[1:]):
        files = words[1:]
    elif is_sed_range(words):
        files = [words[3]]
    else:
        return None, "`%s` is not a printer this check computes (cat FILE..., sed -n 'A,Bp' FILE)" % " ".join(words)
    texts = []
    for w in files:
        t, why = package_text(w, wd, scratch, package)
        if t is None:
            return None, why
        texts.append(t)
    if words[0] == "cat":
        return "".join(texts), None
    m = SED_RANGE.match(words[2])
    a = int(m.group(1))
    b = max(a, int(m.group(2) or a))
    lines = re.findall(r"[^\n]*\n|[^\n]+$", texts[0])
    return "".join(lines[a - 1:b]), None


def call_output(lines, n, cmd):
    """(the call's output, its exit code, the output record's line) from the records after line n, or (None, why)
    (condition 1)."""
    rec = lines[n - 1][1]
    cid = rec["payload"].get("call_id")
    out_rec = agg = None
    for m, r in lines[n:]:
        p = r.get("payload") if isinstance(r, dict) else None
        if not isinstance(p, dict):
            continue
        if out_rec is None and p.get("type") == "custom_tool_call_output" and cid and p.get("call_id") == cid:
            out_rec = (m, p)
        it = p.get("item") if p.get("type") == "item_completed" else None
        if agg is None and isinstance(it, dict) and it.get("type") == "CommandExecution" and \
                isinstance(it.get("command"), list) and it["command"] and it["command"][-1] == cmd:
            agg = it
        if out_rec and agg:
            break
    if out_rec is None:
        return None, "no output record of call %s" % cid
    chunks = []
    items = out_rec[1].get("output")
    for item in items if isinstance(items, list) else []:
        try:
            j = json.loads(item.get("text", "")) if isinstance(item, dict) else None
        except ValueError:
            j = None
        if isinstance(j, dict) and "output" in j:
            chunks.append(j)
    if len(chunks) != 1 or not isinstance(chunks[0]["output"], str):
        return None, "the output record (line %d) holds %d output chunks, not one" % (out_rec[0], len(chunks))
    out = chunks[0]["output"]
    if agg is None:
        return None, "no item_completed record of the command, to show the output (line %d) is whole" % out_rec[0]
    if agg.get("aggregated_output") != out:
        return None, "the output record (line %d) and the item_completed record differ: the output may be cut" % (
            out_rec[0])
    return (out, chunks[0].get("exit_code"), out_rec[0]), None


def returned(lines, calls, i, flags, scratch, package):
    """(state, text) of what call i's outside read returned: NO BYTES, BYTES or NOT SHOWN (docstring)."""
    n, kind, cmd, cwd, _paths = calls[i]
    wd = resolve(cwd, scratch) if cwd else scratch

    def not_shown(why, res=None):
        if res:
            out, rc, m = res
            b = out.encode("utf-8")
            why += "; the call printed %d bytes (exit %s, sha256 %s, output record line %d)" % (
                len(b), rc, hashlib.sha256(b).hexdigest(), m)
        return "NOT SHOWN", why

    if kind != "exec_command" or sum(1 for c in calls if c[0] == n) != 1:
        return not_shown("this check reads what a call returned only for an exec call holding one exec_command")
    res, why = call_output(lines, n, cmd)
    if res is None:
        return not_shown(why)
    if any(not isinstance(f, str) for f in flags):
        return not_shown("a reach outside that is not a path (a working folder or a word this check cannot resolve)",
                         res)
    if package is None:
        return not_shown("no PACKAGE given", res)
    cmds = simple_commands(cmd)
    if cmds is None:
        return not_shown("the command holds a newline, a here-document, a subshell, `&`, `$` or a backtick", res)
    if any(conn not in ("&&", ";", None) for _t, conn in cmds):
        return not_shown("the command has a pipe or ||", res)
    parsed = [split_redirects(t) for t, _c in cmds]
    if any(p is None for p in parsed):
        return not_shown("a redirection without a target", res)
    words, reds = parsed[-1]
    if words[0] != "cat" or len(words) < 2 or any(w.startswith("-") for w in words[1:]):
        return not_shown("the last command is not `cat` of the outside path(s)", res)
    if sorted(set(words[1:])) != sorted(set(flags)):
        return not_shown("the last command's arguments are not exactly the call's outside paths", res)
    if any(r not in STDERR_OK for r in reds):
        return not_shown("the outside read's output is redirected", res)
    want = []
    for w, r in parsed[:-1]:
        t, why = printed(w, r, wd, scratch, package)
        if t is None:
            return not_shown(why, res)
        want.append(t)
    for m, k, text, _cwd, _p in calls[:i]:
        if not read_only(k, text):
            return not_shown("an earlier call (line %d %s) may have changed the scratch folder" % (m, k), res)
    out, rc, m = res
    pre = "".join(want)
    ins = " && ".join(" ".join(shlex.quote(x) for x in w) for w, _r in parsed[:-1]) or "nothing"
    if not out.startswith(pre):
        return not_shown("the call's output does not begin with what its in-scratch part (%s) prints from the "
                         "package" % ins, res)
    extra = out[len(pre):].encode("utf-8")
    if not extra:
        return "NO BYTES", ("the call's output (%d bytes, exit %s, output record line %d) is exactly what its "
                            "in-scratch part (%s) prints from the package, so the outside read returned no bytes" % (
                                len(pre.encode("utf-8")), rc, m, ins))
    err = "" if ("2", ">", "/dev/null") in reds else " (its stderr is in the output: they may be its error message)"
    return "BYTES", "the outside read returned %d bytes%s, sha256 %s: %r%s" % (
        len(extra), err, hashlib.sha256(extra).hexdigest(), extra[:SHOWN_BYTES].decode("utf-8", "replace"),
        " ..." if len(extra) > SHOWN_BYTES else "")


def main(argv):
    if len(argv) not in (3, 4):
        print(__doc__)
        return 2
    path, scratch = argv[1], posixpath.normpath(argv[2].rstrip("/"))
    package = argv[3] if len(argv) == 4 else None
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        print("transcript check: refusing: %s is missing or empty" % path)
        return 2
    if package is not None and (not os.path.isdir(package) or os.path.islink(package)):
        print("transcript check: refusing: the package %s is not a folder" % package)
        return 2
    calls, unreadable, lines, escalations = [], [], [], []
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f, 1):
            rec = None
            if line.strip():
                try:
                    rec = json.loads(line)
                except ValueError:
                    unreadable.append("line %d is not JSON" % n)
            lines.append((n, rec if isinstance(rec, dict) else {}))
            if rec is None:
                continue
            try:
                calls += [(n,) + c for c in calls_of(n, rec, escalations)]
            except ValueError as e:
                unreadable.append(str(e))
    if package is not None:
        print("package: %s" % package)
    outside, flags_of = [], {}
    for i, (n, kind, text, cwd, paths) in enumerate(calls):
        wd = resolve(cwd, scratch) if cwd else scratch
        print("CALL line %d %s (in %s): %s" % (n, kind, wd, text))
        if not inside(wd, scratch):
            outside.append((n, kind, "working folder %s" % wd))
            flags_of.setdefault(i, []).append(None)
        for p in paths:
            if p.startswith("UNRESOLVED "):
                outside.append((n, kind, "cannot be resolved: %s" % p[len("UNRESOLVED "):]))
                flags_of.setdefault(i, []).append(None)
                continue
            r = resolve(p, wd)
            if not inside(r, scratch) and not allowed(r):
                outside.append((n, kind, "%s -> %s" % (p, r)))
                flags_of.setdefault(i, []).append(p)
    for n, kind, what in outside:
        print("OUTSIDE line %d %s: %s" % (n, kind, what))
    states = []
    for i in sorted(flags_of):
        state, what = returned(lines, calls, i, flags_of[i], scratch, package)
        states.append(state)
        print("RETURNED line %d %s: %s: %s" % (calls[i][0], calls[i][1], state, what))
    for n, kind, e, text in escalations:
        print("ESCALATION line %d %s: %s: %s" % (n, kind, e, text))
    for u in unreadable:
        print("UNREADABLE %s" % u)
    if not calls and not unreadable:
        unreadable.append("no agent call found")
        print("UNREADABLE no agent call found")
    invalid = [s for s in states if s != "NO BYTES"] + ["ESCALATION"] * len(escalations)   # R154: as NOT SHOWN
    if "BYTES" in states:
        verdict = "INVALID: an outside read returned bytes (R143 #2); the lead reads the flagged calls"
    elif invalid:
        verdict = "INVALID: the lead reads the flagged calls"
    elif unreadable:
        verdict = "UNREADABLE: the lead reads the transcript"
    elif states:
        verdict = "VALID WITH DISCLOSURE: every reach outside is a read that returned no bytes (R143 #2)"
    else:
        verdict = "VALID as far as this check sees"
    if escalations:
        print("escalation: %d call(s) request sandbox escalation (R154); the lead reads them" % len(escalations))
    if states:
        print("returned: %d call(s) with a reach outside: %d NO BYTES, %d BYTES, %d NOT SHOWN" % (
            len(states), states.count("NO BYTES"), states.count("BYTES"), states.count("NOT SHOWN")))
    print("transcript check: %s (%d agent call(s) read; %d reach(es) outside %s; %d unreadable)" % (
        verdict, len(calls), len(outside), scratch, len(unreadable)))
    return 1 if invalid else (3 if unreadable else (4 if states else 0))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
