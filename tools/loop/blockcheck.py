#!/usr/bin/env python3
"""tools/loop/blockcheck.py (P-01 item 5; P-01b items 1 and 2; P-01c scopes 1, 2, 7 and 10): the checks run-block.sh
applies before it runs a QEMU block file.

Usage: python3 -I tools/loop/blockcheck.py <block copy> <APPROVED.txt> <repo root>
Prints one "ok ...", "deferred ..." or "REFUSED: ..." line per finding; the last line is "blockcheck: PASS" or
"blockcheck: REFUSED". Exit 0 = every check passed, 1 = refused, 2 = usage.

A block file is a bash script whose header comment lines declare:
  # timeout: <seconds>            required, 1..86400: run-block.sh runs the block under this hard timeout
  # uses: <path> <sha256>         every file the block runs (repo-relative, or ~/...); its SHA-256 must match
  # icount-ref: <value>           an -icount value as written (in the source text), e.g. shift=auto,rr=record,...
  # icount-var: <key>             the one key whose value may differ from an icount-ref
Checks, over the block and every `uses` file, on every line that is not a comment (first non-blank char '#'):
  1. the block's SHA-256 is listed in APPROVED.txt (`<sha256>  <name>` lines, as sha256sum prints them);
  2. no QEMU sleep option: refused on `sleep=` / `nosleep=` anywhere, or a `sleep` / `nosleep` item in an icount
     value (R216: a sleep option stopped the image finding its disk);
  3. every icount value, written as `-icount <value>` or `--icount <value>` or assigned as `icount=<value>`, equals
     one icount-ref in every comma-separated item, except the value of the icount-var key. `-icount "$icount"` passes
     the assigned variable through: it is accepted only when the same file assigns icount= on a checked line.
     Refused too (P-01b item 2, R237 Q4): an append `icount+=`, and a QEMU `-readconfig` option (options from a file).
     The text check is the first pass; run-block.sh's run-time check (tools/loop/execguard.py) reads the argv each
     program actually receives.
  4. (P-01b item 1, plan 1a) the files the block and its shell `uses` files run: a source (`.`, `source`), a shell or
     Python started with a file, or a path run directly, must name a declared `uses` file (an absolute path to a
     system program, neither it nor its folder the user's, may also be run). Refused: a source named by a variable;
     inline shell code (`sh -c`); a shell or Python reading its program from a pipe or its input; `python -m`;
     `eval`; `env -S`; setting BASH_ENV; `shopt -s expand_aliases`; text this check can't read (it fails closed).
     A shell's or Python's file named by a variable or expansion is "deferred": run-block.sh's run-time check
     (tools/loop/execguard.py) checks the file by its SHA-256 when it starts.
  5. (P-01c scope 1, plan 1a and 1b, R242, R258) a command word that is not literal (R8) passes only as "$N", "${N}"
     or "${N[@]}" of a variable assigned in the same file and set no other way there (read, for, printf -v, mapfile,
     getopts, unset, +=, an element, a nameref, a source of another file) nor in the environment this check runs in.
     Every value it can take (an array: its first element) must be a path, a literal / with literal text after the
     last one: bash never looks a name with a slash up as a function or a builtin (bash(1), COMMAND EXECUTION), so
     no value reaches source, eval or another builtin that runs code with no exec. Each value is then checked as that
     command would be, with the array's other elements and the words after it; after an array, the words after it are
     also checked as a command (an empty array vanishes). Refused too: a command word with an unquoted pattern or
     brace (it can expand to other words); trap's action named by a variable (a literal one is read as shell text);
     enable, fc, bind -x and the -C callbacks of compgen, complete, mapfile and readarray (they run code no exec
     shows); inline Python (-c) whose code is not literal; a shell's or Python's option named by a variable when its
     input is a pipe or a file (the option could make it read that input as code). A $( ) or backtick inside (( ))
     or $(( )) is read as commands (they run). rbash is a shell, and a literal absolute path is also named by the last
     part of its realpath.
  6. (P-01c scope 2, R243) a shell's --rcfile / --init-file file (a startup file it runs) must be a declared uses
     file when it is literal, and is checked at run time when it is not; a login shell (-l, --login, exec -l,
     exec -a -NAME), which reads profile files, is refused.
  7. (P-01c scope 10, R260) the command after `coproc` (with or without a NAME, simple or compound) is read as a
     command; the body of a here-document whose delimiter is unquoted is read for $( ), backticks and $(( )), which
     bash expands there; a quoted delimiter's body stays data.
Limits (plan 1a, P-01c plan 1a): shell text can't be fully known from the text. Not followed: code inside a string
argument (su -c, ssh, let), a variable's value evaluated as arithmetic or as PS4, a `cd` before a relative path (paths
resolve from the repository root), interpreters other than sh, bash, dash and Python, programs that read program
files themselves (make, gdb -x, awk -f), what Python code does, programs found on PATH. R8 counts every assignment in
the file, in any branch; it does not follow the order of the code. The run's own records stay the after-the-fact
check.
"""

import copy
import hashlib
import os
import posixpath
import re
import sys

HEADER = re.compile(r"^#\s*(timeout|uses|icount-ref|icount-var):\s*(.*?)\s*$")
SLEEP = re.compile(r"(?<![A-Za-z0-9_])(no)?sleep=")
# -icount (or --icount, as QEMU accepts) followed by a value (quoted or bare), or a shell assignment icount=<value>
ICOUNT_OPT = re.compile(r"(?<![A-Za-z0-9_-])--?icount(?:\s+|=)(\"[^\"]*\"|'[^']*'|[^\s;|&]+)")
ICOUNT_SET = re.compile(r"(?<![A-Za-z0-9_$-])icount=(\"[^\"]*\"|'[^']*'|[^\s;|&]+)")
ICOUNT_APPEND = re.compile(r"(?<![A-Za-z0-9_$-])icount\+=")
READCONFIG = re.compile(r"(?<![A-Za-z0-9_-])--?readconfig(?![A-Za-z0-9_-])")
PASS_THROUGH = re.compile(r"^\$(\{icount\}|icount)$")


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def unquote(v):
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def items(value):
    out = []
    for part in value.split(","):
        k, eq, v = part.partition("=")
        out.append((k, v if eq else None))
    return out


def differs(value, ref, var):
    """None if value equals ref except for var's value, else a short reason."""
    a, b = items(value), items(ref)
    if [k for k, _ in a] != [k for k, _ in b]:
        return "items %s, reference %s" % ([k for k, _ in a], [k for k, _ in b])
    for (k, va), (_, vb) in zip(a, b):
        if k != var and va != vb:
            return "%s=%s, reference %s=%s" % (k, va, k, vb)
    return None


def read_header(lines):
    """The block's header lines: {"timeout": [...], "uses": [...], "icount-ref": [...], "icount-var": [...]}.
    Also used by tools/loop/execguard.py, so both read the same declarations."""
    head = {"timeout": [], "uses": [], "icount-ref": [], "icount-var": []}
    for line in lines:
        m = HEADER.match(line)
        if m:
            head[m.group(1)].append(m.group(2))
    return head


# ---- B01 (P-01b item 1, plan 1a): the run forms in a shell file's text --------------------------------------------
class Unreadable(Exception):
    def __init__(self, line, what):
        super().__init__(what)
        self.line, self.what = line, what


class Word:
    """A shell word: its source text and its parts ("lit", text), ("home",), ("self",) or ("exp",)."""

    def __init__(self, line):
        self.raw, self.parts, self.line, self.glob, self.assign = "", [], line, False, None
        self.assign_kind = self.elements = None        # "set" | "append" | "element"; an array's element words

    def add(self, kind, text=""):
        if kind == "lit" and self.parts and self.parts[-1][0] == "lit":
            self.parts[-1] = ("lit", self.parts[-1][1] + text)
        else:
            self.parts.append((kind, text))

    @property
    def value(self):
        """The text if the word is literal (a leading $HOME, ${HOME} or ~ is written ~), else None."""
        out = []
        for i, (kind, text) in enumerate(self.parts):
            if kind == "lit":
                out.append(text)
            elif kind == "home" and i == 0:
                out.append("~")
            else:
                return None
        return "".join(out)

    @property
    def is_self(self):
        return len(self.parts) == 1 and self.parts[0][0] == "self"

    def value_parts(self):
        """The parts after NAME= of an assignment word (unknown text if they can't be told apart)."""
        lead = self.assign + "="
        if self.parts and self.parts[0][0] == "lit" and self.parts[0][1].startswith(lead):
            rest = self.parts[0][1][len(lead):]
            return ([("lit", rest)] if rest else []) + self.parts[1:]
        return [("exp", "")]


class Cmd:
    def __init__(self, line, piped=False):
        self.line, self.words, self.redirs, self.bodies, self.piped, self.data = line, [], [], [], piped, False


META = frozenset(" \t\n;&|()<>")
ASSIGN = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)(\[[^\]]*\])?\+?")
OPS = (";;&", ";;", ";&", "&&", "||", "|&", ";", "&", "|")
REDIRS = ("<<<", "<<-", "<<", "<>", "<&", "<", ">>", ">&", ">|", ">", "&>>", "&>")
VAR_FORM = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)(?:\[(@)\])?")
NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
PREFIX = frozenset(("if", "then", "else", "elif", "do", "while", "until", "!", "{", "time", "coproc"))
# P-01c scope 10 (P01c-L1): `coproc [NAME] command`: a NAME is given only before a compound command (bash(1) Coprocesses)
COPROC_NAME = re.compile(r"[ \t]*([A-Za-z_][A-Za-z0-9_]*)(?=[ \t]*(?:\{|\(|\[\[|(?:while|until|if|for|select|case)"
                         r"(?![A-Za-z0-9_])))")
CLOSE = frozenset(("fi", "done", "esac", "}"))


class ShellText:
    """Reads shell text into simple commands (nested ones too: $( ), backticks, <( )). Text it can't read raises
    Unreadable: unclosed quotes, heredocs, $( ), ${ }, ( ), case."""

    def __init__(self, text, line=1):
        self.s, self.i, self.n, self.line = text, 0, len(text), line
        self.cmds, self.heredocs, self.loopvars = [], [], set()

    def parse(self):
        self.parse_list(None)
        return self.cmds

    def skip_blank(self, newlines=False):
        while self.i < self.n and (self.s[self.i] in " \t" or (newlines and self.s[self.i] == "\n")):
            if self.s[self.i] == "\n":
                self.line += 1
            self.i += 1

    def parse_list(self, stop):
        s = self.s
        cmd = Cmd(self.line)
        case, depth = [], 0

        def finish(piped=False):
            nonlocal cmd
            if cmd.data and len(cmd.words) > 1 and cmd.words[0].value in ("for", "select"):
                self.loopvars.add(cmd.words[1].value or "")     # a variable a loop sets (P-01c R8)
            if (cmd.words or cmd.redirs) and not cmd.data:
                self.cmds.append(cmd)
            cmd = Cmd(self.line, piped)

        while True:
            if self.i >= self.n:
                if stop is not None:
                    raise Unreadable(self.line, "a $( or ( is not closed")
                if self.heredocs:
                    raise Unreadable(self.line, "a heredoc is not closed")
                if case or depth:
                    raise Unreadable(self.line, "a case or ( is not closed")
                finish()
                return
            c = s[self.i]
            if c in " \t":
                self.i += 1
                continue
            if c == "\\" and s.startswith("\n", self.i + 1):
                self.i += 2
                self.line += 1
                continue
            if c == "\n":
                self.i += 1
                self.line += 1
                finish()
                self.read_heredocs()
                continue
            if c == "#":
                j = s.find("\n", self.i)
                self.i = self.n if j < 0 else j
                continue
            if case and case[-1] == "pattern":
                if c in "(|":
                    self.i += 1
                elif c == ")":
                    self.i += 1
                    case[-1] = "body"
                elif c in ";&<>":
                    raise Unreadable(self.line, "a case pattern")
                else:
                    if self.read_word().value == "esac":
                        case.pop()
                continue
            if c == ")":
                self.i += 1
                if depth:
                    depth -= 1
                    finish()
                    continue
                if stop == ")":
                    finish()
                    return
                raise Unreadable(self.line, "a ) with no open (")
            if c == "(":
                if not cmd.words and s.startswith("((", self.i):
                    self.skip_arith()
                    continue
                m = re.match(r"\(\s*\)", s[self.i:self.i + 40])
                if m and len(cmd.words) == 1:             # name() : a function definition
                    self.i += m.end()
                    cmd.data = True
                    finish()
                    continue
                if cmd.words:
                    raise Unreadable(self.line, "a ( inside a command")
                self.i += 1
                depth += 1
                finish()
                continue
            if c in "<>" and s.startswith("(", self.i + 1):
                cmd.words.append(self.read_word())        # process substitution: a word, its commands scanned
                continue
            if c in "<>" or s.startswith("&>", self.i):
                op = next(o for o in REDIRS if s.startswith(o, self.i))
                self.i += len(op)
                self.skip_blank()
                target = self.read_word()
                if not target.raw:
                    raise Unreadable(self.line, "a redirection with no target")
                if op in ("<<", "<<-"):
                    if any(k != "lit" for k, _ in target.parts):
                        raise Unreadable(self.line, "a heredoc delimiter")
                    self.heredocs.append((cmd, op == "<<-", target.value, any(q in target.raw for q in "'\"\\")))
                cmd.redirs.append((op, target))
                continue
            if c in ";&|":
                op = next(o for o in OPS if s.startswith(o, self.i))
                self.i += len(op)
                if op in (";;", ";&", ";;&"):
                    finish()
                    if case:
                        case[-1] = "pattern"
                    continue
                finish(piped=op in ("|", "|&"))
                continue
            start = self.i
            w = self.read_word()
            if self.i == start:
                raise Unreadable(self.line, "a character the reader does not know (%r)" % c)
            fd_prefix = w.raw.isdigit() or re.fullmatch(r"\{[A-Za-z_][A-Za-z0-9_]*\}", w.raw)
            if fd_prefix and s[self.i:self.i + 1] in ("<", ">"):
                continue                                  # a file-descriptor prefix of the redirection that follows
            v = w.value
            if not cmd.words:
                if v in PREFIX:
                    if v == "time":
                        self.skip_blank()
                        if s.startswith("-p", self.i) and s[self.i + 2:self.i + 3] in ("", " ", "\t", "\n"):
                            self.i += 2
                    elif v == "coproc":                       # the command after it is read as a command
                        m = COPROC_NAME.match(s, self.i)
                        if m:
                            self.i = m.end(1)
                    continue
                if v in CLOSE:
                    if v == "esac" and case:
                        case.pop()
                    finish()
                    continue
                if v == "case":
                    self.skip_blank(True)
                    self.read_word()
                    self.skip_blank(True)
                    if self.read_word().value != "in":
                        raise Unreadable(self.line, "a case without in")
                    case.append("pattern")
                    continue
                if v == "function":
                    self.skip_blank()
                    self.read_word()
                    m = re.match(r"[ \t]*\(\s*\)", s[self.i:self.i + 40])
                    if m:
                        self.i += m.end()
                    continue
                if v in ("for", "select"):
                    self.skip_blank()
                    if s.startswith("((", self.i):
                        self.skip_arith()
                    cmd.data = True
                    cmd.words.append(w)
                    continue
                if v == "[[":
                    self.skip_test()
                    cmd.data = True
                    cmd.words.append(w)
                    continue
            cmd.words.append(w)

    def skip_test(self):
        """Past the ]] that closes a [[ (its words and operators are data). P-01c scope 7 (R248): read across lines,
        counting them; a # that starts a word is a comment to the end of its line, as bash reads it; the end of the
        text before the ]] is refused."""
        s, first = self.s, self.line
        while True:
            self.skip_blank(True)
            if self.i >= self.n:
                raise Unreadable(first, "a [[ is not closed")
            if s.startswith("\\\n", self.i):
                self.i += 2
                self.line += 1
                continue
            if s[self.i] == "#":
                j = s.find("\n", self.i)
                self.i = self.n if j < 0 else j
                continue
            if s.startswith("]]", self.i) and (self.i + 2 >= self.n or s[self.i + 2] in META):
                self.i += 2
                return
            if s[self.i] in "()!<>|&;":                  # operators, and a =~ regex's ( | ) (data)
                self.i += 1
            else:
                start = self.i
                self.read_word()
                if self.i == start:
                    raise Unreadable(self.line, "a [[ test")

    def skip_arith(self):
        """Past (( ... )) or the (( ... )) of $(( ... )): self.i is at the first (. P-01c (plan 1a): a $( ), a backtick
        or a "..." inside is read, so the commands they run are seen (bash expands them in the expression)."""
        s, depth = self.s, 0
        while True:
            if self.i >= self.n:
                raise Unreadable(self.line, "a (( is not closed")
            c = s[self.i]
            if c == "$" and s.startswith("(", self.i + 1) and not s.startswith("((", self.i + 1):
                self.i += 2
                self.parse_list(")")
                continue
            if c == "$" and s.startswith("{", self.i + 1):
                self.read_dollar(Word(self.line))
                continue
            if c == "`":
                self.read_backtick()
                continue
            if c == '"':
                self.i += 1
                self.read_dquoted(Word(self.line))
                continue
            self.i += 1
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    return
            elif c == "\n":
                self.line += 1

    def read_heredocs(self):
        s = self.s
        for cmd, strip, delim, quoted in self.heredocs:
            body, first = [], self.line
            while True:
                if self.i >= self.n:
                    raise Unreadable(first, "a heredoc (%s) is not closed" % delim)
                j = s.find("\n", self.i)
                text = s[self.i:self.n if j < 0 else j]
                self.i = self.n if j < 0 else j + 1
                self.line += 1
                if (text.lstrip("\t") if strip else text) == delim:
                    break
                body.append(text.lstrip("\t") if strip else text)
            cmd.bodies.append(("\n".join(body) + "\n", first, quoted))
            if not quoted:
                self.read_expansions("\n".join(body) + "\n", first)
        self.heredocs = []

    def read_expansions(self, text, line):
        """P-01c scope 10 (P01c-L2): bash expands the body of a here-document whose delimiter is unquoted (bash(1)
        REDIRECTION, Here Documents: parameter expansion, command substitution and arithmetic expansion), as in a
        double-quoted string, so the commands its $( ), backticks and $(( )) run are read here."""
        sub = ShellText(text, line)
        while sub.i < sub.n:
            c = sub.s[sub.i]
            if c == "\\":
                if sub.s.startswith("\n", sub.i + 1):
                    sub.line += 1
                sub.i += 2
            elif c == "$":
                sub.read_dollar(Word(sub.line), in_dq=True)
            elif c == "`":
                sub.read_backtick()
            else:
                if c == "\n":
                    sub.line += 1
                sub.i += 1
        self.cmds.extend(sub.cmds)
        self.loopvars |= sub.loopvars

    def read_word(self):
        s, w, start = self.s, Word(self.line), self.i
        while self.i < self.n:
            c = s[self.i]
            if c in "<>" and self.i == start and s.startswith("(", self.i + 1):
                self.i += 2
                self.parse_list(")")
                w.add("exp")
                continue
            if c in META:
                break
            if c == "\\":
                nx = s[self.i + 1:self.i + 2]
                if nx == "\n":
                    self.i += 2
                    self.line += 1
                    continue
                if not nx:
                    raise Unreadable(self.line, "a \\ at the end of the text")
                w.add("lit", nx)
                self.i += 2
                continue
            if c == "'":
                j = s.find("'", self.i + 1)
                if j < 0:
                    raise Unreadable(self.line, "a ' quote is not closed")
                w.add("lit", s[self.i + 1:j])
                self.line += s.count("\n", self.i, j)
                self.i = j + 1
                continue
            if c == '"':
                self.i += 1
                self.read_dquoted(w)
                continue
            if c == "$":
                self.read_dollar(w)
                continue
            if c == "`":
                self.read_backtick()
                w.add("exp")
                continue
            if c == "~" and self.i == start and (self.i + 1 >= self.n or s[self.i + 1] == "/" or s[self.i + 1] in META):
                w.add("home")
                self.i += 1
                continue
            if c == "=" and w.assign is None and ASSIGN.fullmatch(s[start:self.i] or "-"):
                prefix = s[start:self.i]
                w.assign = ASSIGN.fullmatch(prefix).group(1)
                w.assign_kind = "append" if prefix.endswith("+") else "element" if "[" in prefix else "set"
                w.add("lit", "=")
                self.i += 1
                if s.startswith("(", self.i):
                    self.read_array(w)
                continue
            if c in "*?[{}":
                w.glob = True
            w.add("lit", c)
            self.i += 1
        w.raw = s[start:self.i]
        return w

    def read_array(self, w):
        s = self.s
        self.i += 1
        w.elements = []
        while True:
            self.skip_blank(True)
            if self.i >= self.n:
                raise Unreadable(self.line, "an array ( is not closed")
            if s[self.i] == ")":
                self.i += 1
                break
            if s[self.i] == "#":
                j = s.find("\n", self.i)
                self.i = self.n if j < 0 else j
                continue
            start = self.i
            w.elements.append(self.read_word())
            if self.i == start:
                raise Unreadable(self.line, "an array element")
        w.add("exp")

    def read_dquoted(self, w):
        s = self.s
        while True:
            if self.i >= self.n:
                raise Unreadable(self.line, 'a " quote is not closed')
            c = s[self.i]
            if c == '"':
                self.i += 1
                return
            if c == "\\":
                nx = s[self.i + 1:self.i + 2]
                if nx == "\n":
                    self.i += 2
                    self.line += 1
                    continue
                if nx in ('"', "\\", "$", "`"):
                    w.add("lit", nx)
                    self.i += 2
                    continue
                w.add("lit", "\\")
                self.i += 1
                continue
            if c == "$":
                self.read_dollar(w, in_dq=True)
                continue
            if c == "`":
                self.read_backtick()
                w.add("exp")
                continue
            if c == "\n":
                self.line += 1
            w.add("lit", c)
            self.i += 1

    def read_dollar(self, w, in_dq=False):
        s, i = self.s, self.i
        nx = s[i + 1:i + 2]
        if in_dq and nx in ("'", '"'):                    # inside "...", $' and $" are a plain $
            w.add("lit", "$")
            self.i = i + 1
            return
        if s.startswith("((", i + 1):
            self.i = i + 1
            self.skip_arith()
            w.add("exp")
            return
        if nx == "(":
            self.i = i + 2
            self.parse_list(")")
            w.add("exp")
            return
        if nx == "{":
            j, depth = i + 2, 1
            while depth:
                if j >= self.n:
                    raise Unreadable(self.line, "a ${ is not closed")
                ch = s[j]
                if ch == "\\":
                    j += 2
                elif ch == "'":
                    k = s.find("'", j + 1)
                    if k < 0:
                        raise Unreadable(self.line, "a ' quote is not closed")
                    j = k + 1
                elif ch == "$" and s.startswith("(", j + 1):
                    self.i = j + 2
                    self.parse_list(")")
                    j = self.i
                elif ch == "$" and s.startswith("{", j + 1):
                    depth += 1
                    j += 2
                elif ch == "}":
                    depth -= 1
                    j += 1
                else:
                    if ch == "\n":
                        self.line += 1
                    j += 1
            inner = s[i + 2:j - 1]
            self.i = j
            m = VAR_FORM.fullmatch(inner)
            if inner == "HOME":
                w.add("home")
            elif inner in ("0", "BASH_SOURCE", "BASH_SOURCE[0]"):
                w.add("self")
            elif m:
                w.add("var", (m.group(1), m.group(2), in_dq))     # ${N} or ${N[@]} (P-01c R8 resolves them)
            else:
                w.add("exp")
            return
        if nx == "'":
            j = i + 2
            while j < self.n and s[j] != "'":
                j += 2 if s[j] == "\\" else 1
            if j >= self.n:
                raise Unreadable(self.line, "a $' quote is not closed")
            self.line += s.count("\n", i, j)
            self.i = j + 1
            w.add("exp")
            return
        if nx == '"':
            self.i = i + 2
            self.read_dquoted(w)
            return
        m = re.match(r"[A-Za-z_][A-Za-z0-9_]*", s[i + 1:i + 200])
        if m:
            self.i = i + 1 + m.end()
            if m.group() == "HOME":
                w.add("home")
            else:
                w.add("var", (m.group(), None, in_dq))
            return
        if nx == "0":
            self.i = i + 2
            w.add("self")
            return
        if nx and nx in "123456789@*#?$!-":
            self.i = i + 2
            w.add("exp")
            return
        w.add("lit", "$")
        self.i = i + 1

    def read_backtick(self):
        s, j, buf = self.s, self.i + 1, []
        while j < self.n and s[j] != "`":
            if s[j] == "\\" and s[j + 1:j + 2] in ("`", "\\", "$"):
                buf.append(s[j + 1])
                j += 2
                continue
            buf.append(s[j])
            j += 1
        if j >= self.n:
            raise Unreadable(self.line, "a ` is not closed")
        sub = ShellText("".join(buf), self.line)
        self.cmds.extend(sub.parse())
        self.loopvars |= sub.loopvars
        self.line += s.count("\n", self.i, j)
        self.i = j + 1


SHELL_NAMES = frozenset(("bash", "rbash", "sh", "dash", "ksh", "ksh93", "mksh", "zsh"))
DECLARERS = frozenset(("declare", "typeset", "local", "readonly", "export"))
SETTERS = {"read": ("REPLY",), "mapfile": ("MAPFILE",), "readarray": ("MAPFILE",), "getopts": (), "unset": ()}
CALLBACKS = frozenset(("compgen", "complete", "mapfile", "readarray"))
PYTHON_NAME = re.compile(r"^python[0-9.]*$")
XARGS_WITH_ARG = frozenset(("-a", "-d", "-E", "-I", "-L", "-n", "-P", "-s", "--arg-file", "--delimiter", "--eof",
                            "--replace", "--max-lines", "--max-args", "--max-procs", "--max-chars",
                            "--process-slot-var"))


def path_key(v):
    """A path as the uses lines are compared: ~/x, an absolute path, or repo-relative; None if it leaves the repo."""
    if v == "~" or v.startswith("~/"):
        n = posixpath.normpath(v[2:] or ".")
        return None if n == ".." or n.startswith("../") else "~/" + n
    if v.startswith("/"):
        home = os.path.expanduser("~")
        if home not in ("", "/") and v.startswith(home + "/"):
            return path_key("~/" + v[len(home) + 1:])
        return posixpath.normpath(v)
    n = posixpath.normpath(v)
    return None if n == ".." or n.startswith("../") else n


def system_program(v):
    """An existing file that, like its folder, the user neither owns nor can write (qemu-run.sh's own tool rule)."""
    p = os.path.realpath(v)
    if not os.path.isfile(p):
        return False
    uid = os.getuid()
    for q in (p, os.path.dirname(p) or "/"):
        if os.stat(q).st_uid == uid or os.access(q, os.W_OK):
            return False
    return True


class FileInfo:
    """What one file's text does to its variables (P-01c R8): assigned values, other setters, namerefs, sources."""

    def __init__(self):
        self.values, self.other, self.namerefs, self.sources = {}, {}, set(), []


def as_path(template):
    """(the text if all of it is literal, else None; the last part after the last /) when a value is a path, else
    None. A path is a literal / with literal text after the last one."""
    segs = []
    for kind, text in template:
        if kind == "lit" and segs and segs[-1][0] == "lit":
            segs[-1] = ("lit", segs[-1][1] + text)
        else:
            segs.append((kind, text))
    if all(k == "lit" for k, _ in segs):
        text = "".join(x for _, x in segs)
        return (text, text.rsplit("/", 1)[-1]) if "/" in text and not text.endswith("/") else None
    last = segs[-1] if segs else ("unk", "")
    if last[0] != "lit" or "/" not in last[1] or last[1].endswith("/"):
        return None
    return None, last[1].rsplit("/", 1)[-1]


def show_template(template):
    text = "".join(x if k == "lit" else "<unknown>" for k, x in template)
    return repr(text) if text else "empty"


class Runs:
    """B01: the run forms in one shell file's text, judged against the declared uses paths."""

    def __init__(self, name, declared, env=None):
        self.name, self.declared, self.out = name, declared, []
        self.env = os.environ if env is None else env
        self.info = None

    def child(self):
        """A collector with this one's file, declarations and decisions (R8's checks of a resolved value)."""
        r = copy.copy(self)
        r.out = []
        return r

    def declared_file(self, v):
        return path_key(v) in self.declared

    def system_prog(self, v):
        return system_program(v)

    def add(self, status, line, text):
        self.out.append((status, line, text))

    def refuse(self, line, text):
        self.add("REFUSED", line, text)

    def scan(self, text, line=1):
        st = ShellText(text, line)
        try:
            cmds = st.parse()
        except Unreadable as e:
            self.refuse(e.line, "cannot read the shell text here (%s): refused, the check fails closed" % e.what)
            return
        if self.info is None:
            self.info = FileInfo()
        self.collect(st)                                 # every assignment first: R8 does not follow the code's order
        for c in cmds:
            words = c.words
            k = 0
            while k < len(words) and words[k].assign is not None:
                if words[k].assign == "BASH_ENV":
                    self.refuse(words[k].line, "sets BASH_ENV (a file every bash then runs): refused")
                    return
                k += 1
            self.words(words[k:], c, False)

    # -- P-01c R8: what a file does to its variables, and the values a command word can take --------------------
    def collect(self, st):
        info = self.info
        for name in st.loopvars:
            info.other.setdefault(name, "set by a for or select loop")
        for c in st.cmds:
            ws, k = c.words, 0
            while k < len(ws) and ws[k].assign is not None:
                self.note_assign(ws[k])
                k += 1
            while k < len(ws) and ws[k].value in ("builtin", "command"):
                k += 1
            if k >= len(ws):
                continue
            v, args = ws[k].value, ws[k + 1:]
            if v in DECLARERS:
                nameref = v != "export" and any(a.assign is None and (a.value or "").startswith("-") and "n" in a.value[1:]
                                                for a in args)
                for a in args:
                    if a.assign is not None:
                        if nameref:
                            info.namerefs.add(a.assign)
                        else:
                            self.note_assign(a)
                    elif nameref and a.value and NAME_RE.fullmatch(a.value):
                        info.namerefs.add(a.value)
            elif v in SETTERS:
                for n in [a.value for a in args if a.value and NAME_RE.fullmatch(a.value)] + list(SETTERS[v]):
                    info.other.setdefault(n, "set by %s" % v)
            elif v == "printf":
                for x, a in enumerate(args):
                    if a.value == "-v" and x + 1 < len(args):
                        info.other.setdefault(args[x + 1].value or "?", "set by printf -v")
                    elif (a.value or "").startswith("-v") and len(a.value) > 2:
                        info.other.setdefault(a.value[2:], "set by printf -v")
            elif v in (".", "source") and args and not args[0].is_self:
                info.sources.append(args[0].raw)

    def note_assign(self, w):
        info = self.info
        if w.assign_kind != "set":
            info.other.setdefault(w.assign, "set with %s" % ("+=" if w.assign_kind == "append" else "an element"))
        elif w.elements is not None:
            info.values.setdefault(w.assign, []).append(("array", w.elements))
        else:
            info.values.setdefault(w.assign, []).append(("scalar", w.value_parts()))

    def unresolvable(self, name):
        info = self.info
        if name in self.env:
            return "%s is also set in the environment this check runs in (a run that skips this file's assignment " \
                   "would use it)" % name
        if any(n in info.values or n in info.other for n in info.namerefs):
            return "a nameref of this file is assigned, so any variable may be set through it"
        if info.sources:
            return "this file sources %s, which may set %s" % (info.sources[0], name)
        if name in info.other:
            return "%s is %s" % (name, info.other[name])
        if name not in info.values:
            return "%s is never assigned in this file (its value would come from the environment)" % name
        return None

    def templates(self, parts, depth=0, seen=frozenset()):
        """The texts a word's parts can stand for: lists of ("lit", text) and ("unk", "")."""
        out = [[]]
        for i, (kind, text) in enumerate(parts):
            if kind == "lit":
                alts = [[("lit", text)]]
            elif kind == "home" and i == 0:
                alts = [[("lit", "~")]]
            elif kind == "var" and text[2]:
                alts = self.var_templates(text[0], text[1], depth, seen)
            else:
                alts = [[("unk", "")]]
            out = [a + b for a in out for b in alts]
            if len(out) > 64:
                return [[("unk", "")]]
        return out

    def var_templates(self, name, sub, depth, seen):
        if sub or depth >= 8 or name in seen or self.unresolvable(name):
            return [[("unk", "")]]
        res = []
        for kind, val in self.info.values[name]:
            if kind == "array":
                res += self.templates(val[0].parts, depth + 1, seen | {name}) if val else [[]]
            else:
                res += self.templates(val, depth + 1, seen | {name})
        return res or [[("unk", "")]]

    def deferred_word(self, words, c, xargs, execd=False):
        """R8 (P-01c scope 1): a command word that is not literal. bash looks a command name without a slash up as a
        function or a builtin first (bash(1), COMMAND EXECUTION), and a builtin runs with no exec for the run-time
        check to see (B1); so every value the word can take must be a path, and is then checked as that command.
        execd: the word follows a program or `exec` that execs it as a file (env, timeout, nohup, setsid, nice,
        stdbuf, xargs, find -exec, exec), so it can't be a builtin: a value that resolves is checked as that command,
        and one that does not is deferred to the run-time check (its exec is seen)."""
        w = words[0]
        line = w.line

        def cannot(why):
            if execd:
                self.add("deferred", line, "runs %s, exec'ed by the program before it (%s): checked at run time"
                         % (w.raw, why))
            else:
                self.refuse(line, "runs %s: %s (R8): refused" % (w.raw, why))

        form = w.parts[0][1] if len(w.parts) == 1 and w.parts[0][0] == "var" else None
        if form is None or not form[2] or form[1] not in (None, "@"):
            cannot("a command word this check can't resolve (only \"$N\", \"${N}\" or \"${N[@]}\" of a variable "
                   "assigned in this file)")
            return
        name, sub, _quoted = form
        why = self.unresolvable(name)
        if why:
            cannot(why)
            return
        sub_runs, shown, may_vanish = self.child(), set(), sub == "@"
        for kind, val in self.info.values[name]:
            if kind == "array":
                if not val:
                    may_vanish = True
                    continue
                first, more = val[0], list(val[1:])
                ts = self.templates(first.parts) if not (len(first.parts) == 1 and first.parts[0][0] == "var"
                                                         and not first.parts[0][1][2]) else [[("unk", "")]]
            else:
                ts, more = self.templates(val), []
            for tpl in ts:
                p = as_path(tpl)
                literal = all(k == "lit" for k, _ in tpl)
                if p is None and not (execd and literal and "".join(x for _, x in tpl)):
                    cannot("%s can be %s, not a path (bash looks a name without a / up as a function or a builtin "
                           "first)" % (name, show_template(tpl)))
                    return
                if p is None:
                    p = ("".join(x for _, x in tpl), "".join(x for _, x in tpl))   # a name an exec finds on PATH
                text, base = p
                shown.add(text if text is not None else "<unknown>/" + base)
                rest = more + list(words[1:])
                if text is not None:
                    syn = Word(line)
                    syn.raw = text
                    syn.add("lit", text)
                    sub_runs.words([syn] + rest, c, xargs)
                    continue
                sub_runs.add("deferred", line, "a path ending in /%s" % base)
                if base in SHELL_NAMES:
                    sub_runs.shell(rest, c, line, xargs)
                elif PYTHON_NAME.match(base):
                    sub_runs.python(rest, c, line, xargs)
        if may_vanish and len(words) > 1:
            sub_runs.words(list(words[1:]), c, xargs)    # an empty array vanishes and the next word is the command
        what = "runs %s (resolved to %s; R8)" % (w.raw, ", ".join(sorted(shown)) or "nothing")
        refused = [(l, x) for s, l, x in sub_runs.out if s == "REFUSED"]
        for l, x in refused:
            self.refuse(l, "%s: %s" % (what, x))
        if not refused:
            if any(s == "deferred" for s, _, _ in sub_runs.out):
                self.add("deferred", line, what + ": checked at run time")
            else:
                self.add("ok", line, what)

    def trap(self, args, line):
        """trap's action runs as code when the signal comes (bash(1)): a literal one is read as shell text."""
        i = 0
        while i < len(args) and args[i].value in ("-l", "-p", "-lp", "-pl", "--"):
            i += 1
        if i >= len(args):
            return
        a = args[i]
        if a.value is None:
            self.refuse(line, "trap's action %s is named by a variable or expansion (it runs as code): refused" % a.raw)
        elif len(args) - i > 1 and a.value != "-":
            self.scan(a.value + "\n", a.line)

    def option_word(self, w, c, line, xargs, who, code_ok):
        """A shell's or Python's option or file named by a variable or expansion: deferred to run time, unless the
        command's input could then be read as code (the word could be -s or -): a pipe or a file is refused; a heredoc
        or here-string for a shell is read as shell text."""
        if not xargs:
            if c.piped:
                self.refuse(line, "%s whose option or file is named by a variable (%s) reads a pipe: refused" % (who, w.raw))
                return
            for op, t in c.redirs:
                if op in ("<", "<>", "<&") and t.value != "/dev/null":
                    self.refuse(line, "%s whose option or file is named by a variable (%s) reads %s: refused"
                                % (who, w.raw, t.raw))
                    return
                if op == "<<<" and code_ok:
                    if t.value is None:
                        self.refuse(line, "%s reading code from an expanded here-string: refused" % who)
                        return
                    self.scan(t.value + "\n", t.line)
            if code_ok:
                for text, first, _quoted in c.bodies:
                    self.scan(text, first)
        self.add("deferred", line, "runs %s (%s's option or file named by a variable or expansion): checked at run "
                 "time" % (w.raw, who))

    def words(self, words, c, xargs, execd=False):
        while words:
            w = words[0]
            v = w.value
            if v is None:
                if w.is_self:
                    self.add("ok", w.line, "runs this file itself")
                else:
                    self.deferred_word(words, c, xargs, execd)
                return
            if w.glob and v != "[":
                self.refuse(w.line, "runs %s, a command word with an unquoted pattern or brace (it can expand to other "
                            "words, bash(1) EXPANSION): refused" % w.raw)
                return
            base, rest = v.rsplit("/", 1)[-1], words[1:]
            wraps_exec = v in ("exec", "timeout", "setsid", "nice", "stdbuf", "xargs", "nohup") or base == "env"
            if v == "exec":
                login = False
                while rest and rest[0].value == "-a":
                    login = login or len(rest) < 2 or (rest[1].value or "-").startswith("-")
                    rest = rest[2:]
                while rest and rest[0].value in ("-c", "-l", "-cl", "-lc"):
                    login = login or "l" in rest[0].value
                    rest = rest[1:]
                if login and rest and (rest[0].value is None or rest[0].value.rsplit("/", 1)[-1] in SHELL_NAMES):
                    self.refuse(w.line, "exec -l or exec -a -NAME starts %s as a login shell, which reads profile "
                                "files (P-01c scope 2): refused" % rest[0].raw)
                    return
            elif v == "command":
                if rest and rest[0].value in ("-v", "-V"):
                    return
                if rest and rest[0].value == "-p":
                    rest = rest[1:]
            elif v in ("builtin", "nohup"):
                pass
            elif v == "time":
                if rest and rest[0].value == "-p":
                    rest = rest[1:]
            elif base == "env":
                while rest:
                    a = rest[0].value
                    if a is None:                         # NAME=VALUE or the command: env decides at run time
                        self.add("deferred", w.line, "runs %s after env (an assignment or a command named by a "
                                 "variable): checked at run time" % rest[0].raw)
                        return
                    if a in ("-S", "--split-string") or a.startswith(("-S", "--split-string=")):
                        self.refuse(w.line, "env -S splits a string into a command: refused")
                        return
                    if a in ("-u", "--unset", "-C", "--chdir"):
                        rest = rest[2:]
                    elif a == "--":
                        rest = rest[1:]
                        break
                    elif a.startswith("-"):
                        rest = rest[1:]
                    elif re.match(r"[A-Za-z_][A-Za-z0-9_]*=", a):
                        if a.startswith("BASH_ENV="):
                            self.refuse(w.line, "sets BASH_ENV (a file every bash then runs): refused")
                            return
                        rest = rest[1:]
                    else:
                        break
            elif v == "timeout":
                while rest and (rest[0].value or "").startswith("-"):
                    rest = rest[2:] if rest[0].value in ("-s", "-k", "--signal", "--kill-after") else rest[1:]
                rest = rest[1:]
            elif v in ("setsid",):
                while rest and (rest[0].value or "").startswith("-"):
                    rest = rest[1:]
            elif v in ("nice", "stdbuf"):
                while rest and (rest[0].value or "").startswith("-"):
                    rest = rest[2:] if rest[0].value in ("-n", "--adjustment", "-i", "-o", "-e") else rest[1:]
            elif v == "xargs":
                while rest and (rest[0].value or "").startswith("-"):
                    a = rest[0].value
                    rest = rest[2:] if a in XARGS_WITH_ARG else rest[1:]
                    if a == "--":
                        break
                xargs = True
            else:
                break
            words = rest
            execd = execd or wraps_exec
        if not words:
            return
        w = words[0]
        v, args, line = w.value, words[1:], w.line
        base = v.rsplit("/", 1)[-1]
        if v.startswith("/") and os.path.exists(v):
            rb = os.path.basename(os.path.realpath(v))   # a shell or Python under another name (rbash, python3)
            if rb in SHELL_NAMES or PYTHON_NAME.match(rb):
                base = rb
        if v in (".", "source"):
            self.source(args, line)
        elif v == "eval":
            self.refuse(line, "eval runs a string built at run time: refused")
        elif v == "trap":
            self.trap(args, line)
        elif v in ("enable", "fc"):
            self.refuse(line, "%s can load or re-run code this check can't read (bash(1), SHELL BUILTIN COMMANDS): "
                        "refused" % v)
        elif v == "bind" and any(a.value is None or (a.value.startswith("-") and "x" in a.value[1:]) for a in args):
            self.refuse(line, "bind -x runs a string as a command: refused")
        elif v in CALLBACKS and any(a.value is None or (a.value.startswith("-") and "C" in a.value[1:]) for a in args):
            self.refuse(line, "%s -C runs a string as a command (or an option is named by a variable): refused" % v)
        elif v == "shopt":
            if any(a.value == "expand_aliases" for a in args) and any((a.value or "").startswith("-") and
                                                                      "s" in a.value for a in args):
                self.refuse(line, "shopt -s expand_aliases (an alias can hide a source): refused")
        elif v in ("export", "declare", "typeset", "local", "readonly"):
            for a in args:
                if a.assign == "BASH_ENV" or (a.value or "").startswith("BASH_ENV=") or \
                        (v == "export" and a.value == "BASH_ENV"):
                    self.refuse(line, "sets BASH_ENV (a file every bash then runs): refused")
                    return
        elif v == "find":
            for k, a in enumerate(args):
                if a.value in ("-exec", "-execdir", "-ok", "-okdir"):
                    sub = []
                    for b in args[k + 1:]:
                        if b.value in (";", "+"):
                            break
                        sub.append(b)
                    self.words(sub, c, False, True)
        elif base in SHELL_NAMES:
            self.shell(args, c, line, xargs)
        elif PYTHON_NAME.match(base):
            self.python(args, c, line, xargs)
        elif "/" in v or v.startswith("~"):
            self.runfile(w, line, path=True)
        # anything else is a program found on PATH or a builtin: not followed (plan 1a)

    def source(self, args, line):
        if not args:
            self.refuse(line, "a source with no file: refused")
            return
        f = args[0]
        if f.is_self:
            self.add("ok", line, "sources this file itself")
            return
        v = f.value
        if v is None or f.glob:
            self.refuse(line, "sources %s, a file named by a variable or expansion (a source is never seen at run "
                        "time): refused" % f.raw)
        elif self.declared_file(v):
            self.add("ok", line, "sources %s, a declared uses file" % v)
        else:
            self.refuse(line, "sources %s, which is not a declared uses file" % v)

    def runfile(self, f, line, path=False):
        if f.is_self:
            self.add("ok", line, "runs this file itself")
            return
        v = f.value
        if v is None or f.glob:
            self.add("deferred", line, "runs %s (named by a variable or expansion): checked at run time" % f.raw)
        elif self.declared_file(v):
            self.add("ok", line, "runs %s, a declared uses file" % v)
        elif path and v.startswith("/") and self.system_prog(v):
            self.add("ok", line, "runs %s, a system program (neither it nor its folder is the user's)" % v)
        else:
            self.refuse(line, "runs %s, which is not a declared uses file" % v)

    def stdin_program(self, c, line, xargs, who, code_ok):
        if xargs:
            self.add("deferred", line, "%s given its files by xargs: checked at run time" % who)
            return
        for op, t in c.redirs:
            if op == "<<<":
                if t.value is None:
                    self.refuse(line, "%s reading code from an expanded here-string: refused" % who)
                elif code_ok:
                    self.scan(t.value + "\n", t.line)
                else:
                    self.add("ok", line, "%s reading code from a here-string in the approved text" % who)
                return
            if op == "<":
                self.runfile(t, line)
                return
        if c.bodies:
            for text, first, _quoted in c.bodies:
                if code_ok:
                    self.scan(text, first)
                else:
                    self.add("ok", line, "%s reading a heredoc in the approved text (not followed)" % who)
            return
        self.refuse(line, "%s reading its program from a pipe or its input: refused" % who)

    def shell(self, args, c, line, xargs):
        i = 0
        while i < len(args):
            a = args[i].value
            if args[i].is_self:
                break                                     # "$0": this file itself is the operand
            if a is None:
                self.option_word(args[i], c, line, xargs, "a shell", True)
                return
            if a in ("--", "-"):
                i += 1
                break
            if a.startswith("--"):
                if a in ("--rcfile", "--init-file"):
                    f = args[i + 1] if i + 1 < len(args) else None
                    if f is None:
                        self.refuse(line, "a shell's %s with no file: refused" % a)
                        return
                    if f.value is None or f.glob:
                        self.add("deferred", line, "a shell's %s %s (a startup file named by a variable or "
                                 "expansion): checked at run time" % (a, f.raw))
                    elif self.declared_file(f.value):
                        self.add("ok", line, "a shell's %s %s, a declared uses file" % (a, f.value))
                    else:
                        self.refuse(line, "a shell's %s %s is not a declared uses file (a startup file it runs; P-01c "
                                    "scope 2): refused" % (a, f.value))
                        return
                    i += 2
                    continue
                if a == "--login":
                    self.refuse(line, "a login shell (--login) reads profile files (P-01c scope 2): refused")
                    return
                i += 1
                continue
            if len(a) > 1 and a[0] in "-+":
                if a[0] == "-" and "c" in a[1:]:
                    self.refuse(line, "inline shell code (-c) is not followed: refused")
                    return
                if a[0] == "-" and ("s" in a[1:] or "i" in a[1:]):
                    self.refuse(line, "a shell reading its commands from its input (-s, -i): refused")
                    return
                if a[0] == "-" and "l" in a[1:]:
                    self.refuse(line, "a login shell (-l) reads profile files (P-01c scope 2): refused")
                    return
                i += 2 if a[-1] in "oO" else 1
                continue
            break
        if i < len(args):
            self.runfile(args[i], line)
        else:
            self.stdin_program(c, line, xargs, "a shell", True)

    def python(self, args, c, line, xargs):
        i = 0
        while i < len(args):
            a = args[i].value
            if args[i].is_self:
                break
            if a is None:
                self.option_word(args[i], c, line, xargs, "Python", False)
                return
            if a == "-":
                self.stdin_program(c, line, xargs, "Python", False)
                return
            if a == "--":
                i += 1
                break
            if a.startswith("--"):
                i += 2 if a == "--check-hash-based-pycs" else 1
                continue
            if len(a) > 1 and a[0] == "-":
                skip = 1
                for j, ch in enumerate(a[1:], 1):
                    if ch == "c":
                        code = args[i + 1] if j == len(a) - 1 and i + 1 < len(args) else None
                        if code is not None and code.value is None:
                            self.refuse(line, "inline Python (-c) whose code %s is named by a variable or expansion "
                                        "(not in the approved text): refused" % code.raw)
                            return
                        self.add("ok", line, "inline Python (-c): in the approved text, not followed")
                        return
                    if ch == "m":
                        self.refuse(line, "python -m runs a module found on its path, not a declared file: refused")
                        return
                    if ch in "WX":
                        skip = 2 if j == len(a) - 1 else 1
                        break
                i += skip
                continue
            break
        if i < len(args):
            self.runfile(args[i], line)
        else:
            self.stdin_program(c, line, xargs, "Python", False)


def is_shell_file(full, lines):
    first = lines[0] if lines else ""
    if full.endswith(".py") or (first.startswith("#!") and "python" in first):
        return False
    with open(full, "rb") as f:
        return not f.read(4) == b"\x7fELF"


def check(block, approved, root):
    out, bad = [], False

    def refuse(msg):
        nonlocal bad
        bad = True
        out.append("REFUSED: " + msg)

    digest = sha256(block)
    listed = set()
    try:
        with open(approved, encoding="utf-8") as f:
            for line in f:
                m = re.match(r"^([0-9a-f]{64})\s", line.rstrip("\r\n") + " ")
                if m and not line.startswith("#"):
                    listed.add(m.group(1))
    except OSError as e:
        refuse("cannot read APPROVED.txt (%s)" % e.strerror)
    if digest in listed:
        out.append("ok approved: sha256 %s is listed in _lead/APPROVED.txt" % digest)
    else:
        refuse("sha256 %s is not listed in _lead/APPROVED.txt" % digest)

    with open(block, encoding="utf-8", errors="replace") as f:
        block_lines = f.read().split("\n")
    head = read_header(block_lines)
    if len(head["timeout"]) != 1 or not re.fullmatch(r"[1-9][0-9]{0,4}", head["timeout"][0]) \
            or int(head["timeout"][0]) > 86400:
        refuse("needs exactly one '# timeout: <seconds>' line, 1 to 86400")
    if head["icount-ref"] and len(head["icount-var"]) != 1:
        refuse("icount-ref lines need exactly one '# icount-var: <key>' line")
    var = head["icount-var"][0] if len(head["icount-var"]) == 1 else None
    refs = head["icount-ref"]

    files = [("block", block, block_lines)]
    declared = set()
    for u in head["uses"]:
        m = re.fullmatch(r"(\S+)\s+([0-9a-f]{64})", u)
        if not m:
            refuse("uses line %r is not '<path> <sha256>'" % u)
            continue
        p = m.group(1)
        full = os.path.join(os.path.expanduser("~"), p[2:]) if p.startswith("~/") else os.path.join(root, p)
        if p.startswith("/") or ".." in p.split("/") or not os.path.isfile(full) or os.path.islink(full):
            refuse("uses %s: not a regular file given as a repo path or ~/ path" % p)
            continue
        got = sha256(full)
        if got != m.group(2):
            refuse("uses %s: sha256 %s, the block declares %s" % (p, got, m.group(2)))
            continue
        out.append("ok uses %s sha256 %s" % (p, got))
        declared.add(path_key(p))
        with open(full, encoding="utf-8", errors="replace") as f:
            files.append((p, full, f.read().split("\n")))

    n_checked = 0
    runs_checked = runs_deferred = 0
    for name, full, lines in files:
        code = [(i, l) for i, l in enumerate(lines, 1) if not l.lstrip().startswith("#")]
        assigns = [(i, unquote(v)) for i, l in code for v in ICOUNT_SET.findall(l)]
        for i, l in code:
            if SLEEP.search(l):
                refuse("%s line %d: a sleep option (sleep= / nosleep=), refused since R216" % (name, i))
            if ICOUNT_APPEND.search(l):
                refuse("%s line %d: appends to icount (icount+=): an icount value is written whole (R237 Q4)"
                       % (name, i))
            if READCONFIG.search(l):
                refuse("%s line %d: a QEMU -readconfig option (options from a file this check can't read; R237 Q4)"
                       % (name, i))
        values = [(i, unquote(v)) for i, l in code for v in ICOUNT_OPT.findall(l)]
        for i, v in values + assigns:
            if PASS_THROUGH.match(v):
                if assigns:
                    out.append("ok %s line %d: -icount passes $icount through (its assignments are checked)" % (name, i))
                else:
                    refuse("%s line %d: -icount %s, but this file assigns no icount= on a checked line" % (name, i, v))
                continue
            n_checked += 1
            if any(k in ("sleep", "nosleep") for k, _ in items(v)):
                refuse("%s line %d: icount value %s has a sleep item" % (name, i, v))
                continue
            if not refs:
                refuse("%s line %d: icount value %s, but the block declares no icount-ref" % (name, i, v))
                continue
            reasons = [differs(v, r, var) for r in refs]
            if any(r is None for r in reasons):
                out.append("ok %s line %d: icount %s matches a reference (only %s may differ)" % (name, i, v, var))
            else:
                refuse("%s line %d: icount %s differs from every icount-ref outside %s: %s"
                       % (name, i, v, var, "; ".join(reasons)))
        if name == "block" or is_shell_file(full, lines):
            runs = Runs(name, declared)
            runs.scan("\n".join(lines))
            for status, i, text in runs.out:
                if status == "REFUSED":
                    refuse("%s line %d: %s" % (name, i, text))
                else:
                    out.append("%s %s line %d: %s" % (status, name, i, text))
                runs_deferred += status == "deferred"
                runs_checked += status != "deferred"
    out.append("run forms: %d checked, %d deferred to run time" % (runs_checked, runs_deferred))
    out.append("icount values checked: %d" % n_checked)
    out.append("blockcheck: " + ("REFUSED" if bad else "PASS"))
    return out, bad


def main(argv):
    if len(argv) != 4:
        print(__doc__.split("\n\n")[1])
        return 2
    out, bad = check(argv[1], argv[2], argv[3])
    print("\n".join(out))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
