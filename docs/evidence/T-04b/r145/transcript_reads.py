#!/usr/bin/env python3
"""T-04b R145 #2(c): "Check attempts 1 and 2's transcripts for any read of ~/.codex or ..; record it." Attempt 3 is
listed too, for the comparison. Reads each committed redacted transcript (its size and SHA-256 asserted against its
transcript.sha256 `redacted` line first), takes every agent call with tools/transcript_check.py's own parser
(calls_of), and prints, per call:
  - its kind and text (the first line of a multi-line command, and its line count);
  - CODEX: the call's text names `.codex` anywhere (a heredoc's script included);
  - DOTDOT: the call's text holds `..` as a path part;
  - GIT: it runs git, which looks for a repository in each parent folder (git's own search);
  - LS-A: it runs ls with -a or -A, which prints the `..` entry's own line (its mode, owner, size and date);
  - HIDDEN: it runs rg or find with --hidden or over hidden names;
and from the call's output record (same call_id): every output line that names `.codex`, and every ls line for `..`.

    python3 -I docs/evidence/T-04b/r145/transcript_reads.py

Reads only. Exit 0 when every transcript was read and every call's output record found, else 1.
"""

import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(EV, "tools"))
import transcript_check  # noqa: E402

ATTEMPTS = ("ai-patch-1", "ai-patch-2", "ai-patch-3")
DOTDOT = re.compile(r"(^|[\s/'\"=(:])\.\.(?=$|[\s/'\")])")
WORD = r"(^|[\s;&|(])%s(?=\s|$)"


def committed(attempt):
    with open(os.path.join(EV, attempt, "transcript.sha256"), encoding="utf-8") as f:
        red = [ln.split() for ln in f.read().splitlines() if ln.startswith("redacted ")]
    assert len(red) == 1 and len(red[0]) == 4, attempt
    path = os.path.join(EV, attempt, "transcript.redacted.jsonl")
    with open(path, "rb") as f:
        data = f.read()
    assert len(data) == int(red[0][2]) > 0, path
    assert hashlib.sha256(data).hexdigest() == red[0][1], path
    return path, red[0][1]


def output_text(records, call_id):
    for rec in records:
        p = rec.get("payload") or {}
        if rec.get("type") == "response_item" and p.get("type", "").endswith("_call_output") \
                and p.get("call_id") == call_id:
            o = p.get("output")
            items = o if isinstance(o, list) else [{"text": o if isinstance(o, str) else json.dumps(o)}]
            parts = []
            for it in items:
                t = it.get("text", "") if isinstance(it, dict) else str(it)
                try:
                    j = json.loads(t)
                    t = j.get("output", "") if isinstance(j, dict) else t
                except ValueError:
                    pass
                parts.append(t)
            return "\n".join(parts)
    return None


def main():
    ok = True
    for attempt in ATTEMPTS:
        path, digest = committed(attempt)
        with open(path, encoding="utf-8") as f:
            records = [json.loads(ln) for ln in f.read().splitlines() if ln.strip()]
        print("== %s: %s, sha256 %s, %d records" % (attempt, os.path.relpath(path, EV), digest, len(records)))
        totals = {"CODEX": 0, "DOTDOT": 0}
        for n, rec in enumerate(records, 1):
            for kind, text, _cwd, _paths in transcript_check.calls_of(n, rec):
                lines = text.splitlines() or [""]
                flags = []
                if ".codex" in text:
                    flags.append("CODEX")
                if any(DOTDOT.search(ln) for ln in lines):
                    flags.append("DOTDOT")
                if kind == "exec_command" and re.search(WORD % "git", text):
                    flags.append("GIT")
                if kind == "exec_command" and re.search(r"(^|[\s;&|(])ls\s+(-\w*[aA]\w*)", text):
                    flags.append("LS-A")
                if kind == "exec_command" and re.search(r"--hidden|-name\s+'?\.", text):
                    flags.append("HIDDEN")
                for f in ("CODEX", "DOTDOT"):
                    totals[f] += f in flags
                more = " (+%d more lines)" % (len(lines) - 1) if len(lines) > 1 else ""
                print("line %d %s: %s%s  [%s]" % (n, kind, lines[0], more, " ".join(flags) or "-"))
                if kind != "exec_command":
                    continue
                out = output_text(records, rec["payload"].get("call_id"))
                if out is None:
                    print("  output: NO OUTPUT RECORD")
                    ok = False
                    continue
                for ol in out.splitlines():
                    if ".codex" in ol or re.search(r"\s\.\.$", ol):
                        print("  output: %s" % ol)
        print("%s: %d call(s) name .codex, %d hold .. as a path part" % (attempt, totals["CODEX"], totals["DOTDOT"]))
    print("transcript reads: %s" % ("every transcript read" if ok else "an output record is missing"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
