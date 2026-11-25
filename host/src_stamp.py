#!/usr/bin/env python3
"""Git-environment guard and git blob stamps (T-01b scope 1, finding E-02; evidence chain, R26).

Every git call in the Makefile and host/a5-check.sh runs `git -C ROOT` after `check-caller-env`. The blob checks do
not trust `git status`: they hash the files themselves (git's blob hash, SHA-1 of "blob <size>\\0" + bytes, computed
here) and compare with HEAD's tree, which `git ls-tree` reads from ROOT's own object store.

R42/R43 (Codex round 2): every subcommand that runs git refuses to run if any GIT_* variable is set (its callers, the
Makefile and host/a5-check.sh, remove them all first and print their names), and its git calls run as
`git --no-replace-objects -C ROOT` with GIT_CONFIG_NOSYSTEM=1 and GIT_CONFIG_GLOBAL=/dev/null set here, so a
replace ref (refs/replace/) can't stand another tree in for HEAD's, and no system or global config applies.

T-01c (scope 1, R268): git() runs one pinned git: the path on the one `git path=... sha256=... version=...` line of
locks/host-tools.lock beside this script (never the ROOT argument's, so a clone or scratch folder is held to this
repository's lock), refused unless that regular file has the line's SHA-256 (checked before it is run) and its
`--version` first line is the line's version. The lock is read when git() first runs, never at import (host/a6_check.py
imports this module for git_env_names() and git_run_env() only). path_git() is the git found on PATH, as git() was
before T-01c, for the judge path only (host/verify_report.py, run by verify.sh on machines this lock does not name;
R268 Q1; tests/host/test_t01c_build_chain.py T19 holds it to that one caller).

Subcommands (ROOT is the repository's top folder):

  check-caller-env
      For a caller that then runs git itself with its own environment and removes every GIT_* variable before
      calling this script. It runs no git. Exit 1, naming each variable or config key (never a value), if:
        - any of REDIRECT_VARS is set, even to the empty string;
        - GIT_CONFIG_COUNT / GIT_CONFIG_KEY_<n> or GIT_CONFIG_PARAMETERS inject a key whose section is not in
          ALLOWED_SECTIONS (other than the one allowed key ALLOWED_KEYS), or cannot be parsed.
      Otherwise print git_env_removed=<the GIT_* names, comma-separated, or none> and exit 0.

  check-env ROOT
      Exit 1 if any GIT_* variable is set (naming them, never a value), or if `git rev-parse --show-toplevel` fails
      or is not ROOT (compared as physical paths). Exit 0 and print nothing otherwise.

  git-pin ROOT / git-path ROOT
      T-01c: check-env, then print the pinned git (git_path=, git_sha256=, git_version=) or its path only.

  tree ROOT PREFIX [--dir DIR]
      Compare every file on disk under DIR (default ROOT/PREFIX; DIR stands in for PREFIX, e.g. a copy of target/)
      with HEAD's tree under PREFIX. One line per path, sorted:
          src_blob <sha1|-> <path> ok|DIFF|EXTRA|MISSING|SYMLINK
      (DIFF: different content; EXTRA: on disk, not in HEAD, ignored files included; MISSING: in HEAD, not on disk;
      SYMLINK: a symlink or other non-regular file on disk), then src_blob_files=<HEAD files under PREFIX> and
      src_blob_mismatches=<lines not ok>.

  staged ROOT STAGED=REPO_PATH [...]
      Compare each STAGED file (a path relative to the current folder) with HEAD's blob for REPO_PATH:
          stage_blob <sha1|-> <REPO_PATH> <STAGED> ok|DIFF|MISSING|NOT_IN_HEAD
      then stage_blob_mismatches=<lines not ok>.

  tracked ROOT
      Compare every file in HEAD's tree with the file on disk (A5's content item). Prints only the paths that differ
      (tracked_blob <path> DIFF|MISSING|SYMLINK), then tracked_blob_files=N and tracked_blob_mismatches=M.

T-01d (scope 4, Q8, Q9; R276): tree, staged and tracked refuse, before printing any line, a path that holds a character
below 0x20 or 0x7f, or bytes that are not UTF-8, naming it as a JSON string: such a name could write lines of its own
choosing into the stamp (t01c-r1 B2, E1).

Exit status for tree / staged / tracked: 0 when the comparison ran (the counts say what it found); 1 when check-env
refuses (any GIT_* variable set included), git fails, HEAD has no file under PREFIX, a file can't be read, or a path is
refused (T-01d).
"""

import hashlib
import json
import os
import re
import shlex
import stat
import subprocess
import sys

# T-01b card scope 1, plus the config-file redirections (R28: kept as a stricter extra).
REDIRECT_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                 "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_NAMESPACE",
                 "GIT_CONFIG", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM")
# Injected config may only touch network access (http.*, credential.*) or the ownership check (git's literal key
# name below; ruling R28 Q2). Every git call here is local. Anything else (core.worktree, core.fsmonitor, include.*,
# ...) can redirect `git status` or make it report nothing, so it is refused.
ALLOWED_SECTIONS = ("http", "credential")
ALLOWED_KEYS = ("safe.directory",)


class Refused(Exception):
    pass


def injected_config_keys(env):
    """Return the config keys injected through the environment; raise Refused if they can't be parsed."""
    keys = []
    if "GIT_CONFIG_COUNT" in env:
        raw = env["GIT_CONFIG_COUNT"]
        if not raw.isdigit():
            raise Refused("GIT_CONFIG_COUNT is not a non-negative integer")
        for i in range(int(raw)):
            name = "GIT_CONFIG_KEY_%d" % i
            if name not in env:
                raise Refused("GIT_CONFIG_COUNT is %s but %s is not set" % (raw, name))
            keys.append(env[name])
    if "GIT_CONFIG_PARAMETERS" in env:
        try:
            tokens = shlex.split(env["GIT_CONFIG_PARAMETERS"])
        except ValueError:
            raise Refused("GIT_CONFIG_PARAMETERS cannot be parsed")
        for t in tokens:
            keys.append(t.split("=", 1)[0])
    return keys


def key_allowed(key):
    k = key.strip().lower()
    return k in ALLOWED_KEYS or ("." in k and k.split(".", 1)[0] in ALLOWED_SECTIONS)


def env_problems(env):
    problems = ["%s is set" % v for v in REDIRECT_VARS if v in env]
    try:
        bad = sorted({k for k in injected_config_keys(env) if not key_allowed(k)})
    except Refused as e:
        return problems + [str(e)]
    problems += ["injected git config key %s is not allowed" % k for k in bad]
    return problems


def git_env_names(env):
    """R42/R43: the GIT_* variables set in env (names only; no value is read)."""
    return sorted(k for k in env if k.startswith("GIT_"))


def git_run_env():
    """The environment of this script's own git calls (R43): no system or global git config."""
    return dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)


LOCK = os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "locks", "host-tools.lock")
LOCK_NAME = "locks/host-tools.lock"
GIT_LINE_RE = re.compile(r"^git path=(/[^ ]+) sha256=([0-9a-f]{64}) version=(.+)$")
_pinned = []


def pinned_git():
    """T-01c: (path, sha256, version) of the lock's one git line, after checking the file (see the docstring)."""
    if _pinned:
        return _pinned[0]
    try:
        with open(LOCK, "rb") as f:
            text = f.read().decode("utf-8", "replace")
    except OSError as e:
        raise Refused("%s cannot be read (%s); it pins git (T-01c)" % (LOCK_NAME, e.strerror))
    lines = [l for l in text.split("\n") if l.startswith("git ")]
    if len(lines) != 1:
        raise Refused("%s needs exactly one git line (found %d) (T-01c)" % (LOCK_NAME, len(lines)))
    m = GIT_LINE_RE.match(lines[0].rstrip("\r"))
    if m is None:
        raise Refused("%s: malformed git line (git path=<absolute path> sha256=<64 hex> version=<...>)" % LOCK_NAME)
    path, sha, version = m.groups()
    try:
        st = os.lstat(path)
    except OSError:
        raise Refused("%s: the pinned git %s does not exist" % (LOCK_NAME, path))
    if not stat.S_ISREG(st.st_mode):
        raise Refused("%s: the pinned git %s is not a regular file" % (LOCK_NAME, path))
    with open(path, "rb") as f:
        got = hashlib.sha256(f.read()).hexdigest()
    if got != sha:
        raise Refused("%s: the git at %s has sha256 %s, which does not match the lock's %s" % (LOCK_NAME, path, got, sha))
    p = subprocess.run([path, "--version"], capture_output=True, env=git_run_env(), timeout=60)
    first = p.stdout.decode("utf-8", "replace").split("\n")[0].strip()
    if p.returncode != 0 or first != version:
        raise Refused("%s: the git at %s says version %r, which differs from the lock's %r" % (LOCK_NAME, path, first,
                                                                                                version))
    _pinned.append((path, sha, version))
    return _pinned[0]


def _run_git(binary, root, args):
    names = git_env_names(os.environ)
    if names:
        raise Refused("GIT_* variables are set (%s); the caller runs this with every GIT_* variable removed (R43)"
                      % " ".join(names))
    p = subprocess.run([binary, "--no-replace-objects", "-C", root] + list(args), capture_output=True,
                       env=git_run_env())
    if p.returncode != 0:
        raise Refused("git %s failed: %s" % (" ".join(args), p.stderr.decode("utf-8", "replace").strip()))
    return p.stdout


def git(root, *args):
    """git with no replacement objects and no system or global config (R42/R43), run as the pinned git (T-01c)."""
    names = git_env_names(os.environ)
    if names:   # refused before the lock is read, as before T-01c
        raise Refused("GIT_* variables are set (%s); the caller runs this with every GIT_* variable removed (R43)"
                      % " ".join(names))
    return _run_git(pinned_git()[0], root, args)


def path_git(root, *args):
    """git() as it was before T-01c: the git found on PATH. Only for the judge path (host/verify_report.py, R268 Q1)."""
    return _run_git("git", root, args)


def check_caller_env():
    """T-01b scope 1 / R28 for the caller's own environment (runs no git); names what the caller removes (R43)."""
    problems = env_problems(os.environ)
    if problems:
        raise Refused("; ".join(problems))
    return ["git_env_removed=%s" % (",".join(git_env_names(os.environ)) or "none")]


def check_env(root):
    top = git(root, "rev-parse", "--show-toplevel").decode("utf-8", "surrogateescape").strip()
    if os.path.realpath(top) != os.path.realpath(root):
        raise Refused("%s is not the top folder of its git repository" % root)


def path_problem(p):
    """T-01d: True when a path holds a control character (below 0x20, or 0x7f) or bytes that are not UTF-8 (decoded
    here with surrogateescape, so they are lone surrogates)."""
    return any(ord(c) < 0x20 or ord(c) == 0x7f or 0xdc80 <= ord(c) <= 0xdcff for c in p)


def refuse_odd_paths(paths, where):
    bad = sorted(p for p in paths if path_problem(p))
    if bad:
        shown = ", ".join(json.dumps(p, ensure_ascii=True) for p in bad[:10])
        raise Refused("%d path(s) %s hold a control character or bytes that are not UTF-8 (T-01d): %s%s" % (
            len(bad), where, shown, " ..." if len(bad) > 10 else ""))


def blob_sha1(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def head_tree(root, prefix=None):
    """Return {path: (mode, sha1)} for HEAD's files (under prefix, if given)."""
    args = ["ls-tree", "-r", "-z", "--full-tree", "HEAD"]
    if prefix:
        args += ["--", prefix]
    out = {}
    for entry in git(root, *args).split(b"\0"):
        if not entry:
            continue
        meta, path = entry.split(b"\t", 1)
        mode, kind, sha = meta.decode().split()
        out[path.decode("utf-8", "surrogateescape")] = (mode, sha, kind)
    return out


def disk_state(path):
    """Return ('file', sha1) for a regular file, ('symlink', None) for anything else, (None, None) if absent."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return None, None
    if not stat.S_ISREG(st.st_mode):
        return "symlink", None
    with open(path, "rb") as f:
        return "file", blob_sha1(f.read())


def cmd_tree(root, prefix, disk_dir):
    prefix = prefix.rstrip("/") + "/"
    head = head_tree(root, prefix)
    if not head:
        raise Refused("HEAD has no file under %s" % prefix)
    on_disk = set()
    for d, dirs, files in os.walk(disk_dir):
        for n in files + [x for x in dirs if os.path.islink(os.path.join(d, x))]:
            rel = os.path.relpath(os.path.join(d, n), disk_dir)
            on_disk.add(prefix + rel.replace(os.sep, "/"))
    refuse_odd_paths(set(head) | on_disk, "under %s (HEAD's or on disk)" % prefix)
    lines, bad = [], 0
    for path in sorted(set(head) | on_disk):
        kind, sha = disk_state(os.path.join(disk_dir, path[len(prefix):]))
        mode, hsha, _ = head.get(path, (None, None, None))
        if kind is None:
            verdict = "MISSING"
        elif kind == "symlink":
            verdict = "SYMLINK"
        elif mode is None:
            verdict = "EXTRA"
        elif mode not in ("100644", "100755") or sha != hsha:
            verdict = "DIFF"
        else:
            verdict = "ok"
        bad += verdict != "ok"
        lines.append("src_blob %s %s %s" % (sha or "-", path, verdict))
    lines += ["src_blob_files=%d" % len(head), "src_blob_mismatches=%d" % bad]
    return lines


def cmd_staged(root, pairs):
    refuse_odd_paths([side for pair in pairs for side in pair.partition("=")[::2]], "named to staged")
    head = head_tree(root)
    lines, bad = [], 0
    for pair in pairs:
        staged, sep, repo_path = pair.partition("=")
        if not sep or not staged or not repo_path:
            raise Refused("staged: expected STAGED=REPO_PATH, got %r" % pair)
        kind, sha = disk_state(staged)
        entry = head.get(repo_path)
        if kind != "file":
            verdict = "MISSING"
        elif entry is None:
            verdict = "NOT_IN_HEAD"
        elif entry[1] != sha:
            verdict = "DIFF"
        else:
            verdict = "ok"
        bad += verdict != "ok"
        lines.append("stage_blob %s %s %s %s" % (sha or "-", repo_path, staged, verdict))
    lines.append("stage_blob_mismatches=%d" % bad)
    return lines


def cmd_tracked(root):
    head = head_tree(root)
    refuse_odd_paths(head, "in HEAD")
    lines, bad = [], 0
    for path in sorted(head):
        mode, hsha, kind_in_head = head[path]
        kind, sha = disk_state(os.path.join(root, path))
        if kind is None:
            verdict = "MISSING"
        elif kind == "symlink" or mode not in ("100644", "100755"):
            verdict = "SYMLINK"
        elif sha != hsha:
            verdict = "DIFF"
        else:
            continue
        bad += 1
        lines.append("tracked_blob %s %s" % (path, verdict))
    lines += ["tracked_blob_files=%d" % len(head), "tracked_blob_mismatches=%d" % bad]
    return lines


def main(argv):
    if argv == ["check-caller-env"]:
        try:
            print("\n".join(check_caller_env()))
        except Refused as e:
            print("src_stamp: refusing: %s" % e, file=sys.stderr)
            return 1
        return 0
    if len(argv) < 2:
        print(__doc__.split("\n\n")[0], file=sys.stderr)
        return 1
    cmd, rest = argv[0], argv[1:]
    root = rest[0]
    try:
        check_env(root)
        if cmd == "check-env" and len(rest) == 1:
            return 0
        if cmd in ("git-pin", "git-path") and len(rest) == 1:
            path, sha, version = pinned_git()
            out = ["git_path=%s" % path, "git_sha256=%s" % sha, "git_version=%s" % version] if cmd == "git-pin" \
                else [path]
            sys.stdout.write("\n".join(out) + "\n")
            return 0
        if cmd == "tree" and len(rest) in (2, 4):
            disk_dir = os.path.join(root, rest[1])
            if len(rest) == 4:
                if rest[2] != "--dir":
                    raise Refused("tree: unknown option %s" % rest[2])
                disk_dir = rest[3]
            out = cmd_tree(root, rest[1], disk_dir)
        elif cmd == "staged" and len(rest) >= 2:
            out = cmd_staged(root, rest[1:])
        elif cmd == "tracked" and len(rest) == 1:
            out = cmd_tracked(root)
        else:
            raise Refused("usage: src_stamp.py check-caller-env | check-env ROOT | git-pin ROOT | git-path ROOT | "
                          "tree ROOT PREFIX [--dir DIR] | "
                          "staged ROOT STAGED=REPO_PATH ... | tracked ROOT")
    except (Refused, OSError) as e:
        print("src_stamp: refusing: %s" % e, file=sys.stderr)
        return 1
    sys.stdout.write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
