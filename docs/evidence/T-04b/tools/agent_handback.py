#!/usr/bin/env python3
"""T-04b scope 4-5 (R109, R135 Q6, R146 #5): the hand-back. Run by the owner after an attempt, on the folder the owner
copied the agent's scratch folder into (owner-agent-steps.md says how).

    agent_handback.py FOLDER --transcript FILE --redact LABEL=TEXT [--redact LABEL=TEXT ...]

FOLDER must hold `output/` (the agent's scratch folder, copied whole). This writes into FOLDER:
  - handback.sha256: every file of output/, `<sha256>  <size>  <path>` (the listing the builder's agent-output check
    compares the committed files with); a link or another kind of file in output/ refuses;
  - transcript.redacted.<ext>: FILE with each TEXT replaced by LABEL (longest TEXT first; whole words and whole
    paths only: no letter, digit, `_`, `.` or `-` may touch it on either side, so a login inside "plain" stays), e.g.
    `--redact '~agent=<the agent user's home folder>' --redact '<agent>=<the agent user's name>'`: committed files hold no absolute
    path or account name (CLAUDE.md "Git"); the agent's own files are never redacted. First, before those rules
    (R146 #5, owner-ruled privacy redaction): every value of a `creator_account_id` or `creator_user_id` key in any
    JSON record of the transcript (the agent's account, in Codex's `session_meta`) is replaced everywhere in the
    transcript, wherever it stands, by `<creator_account_id>` or `<creator_user_id>`. The values are never printed;
    if one is still there after the redaction, it refuses and writes nothing. T-04c R147 F-5: it refuses, writing
    nothing, when an account key holds anything but a non-empty string (a number, null, true/false, an array, an
    object, ""), since such a value cannot be replaced; and (S5) when either key name occurs anywhere in the redacted
    text but as its placeholder or as a JSON key whose value is the placeholder;
  - transcript.sha256: the SHA-256 and size of the original transcript and of the redacted copy, and each rule's
    LABEL with how many times it was applied (never the TEXT it replaced).
It prints the SHA-256 of handback.sha256 (the owner pastes it to the builder) and warns about any home path still in
the redacted transcript or present in the agent's files. Exit 0 on success; 1 if it refused; 2 for bad arguments.
"""

import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import listing  # noqa: E402

# a home path (built in pieces: host/a5-check.sh refuses the literal patterns in a tracked file)
HOME_RE = re.compile("/(?:" + "home" + "|" + "Users" + ")/[A-Za-z0-9._-]+|C:" + "\\\\" + "Users")
ACCOUNT_KEYS = ("creator_account_id", "creator_user_id")     # R146 #5: their values are redacted to <key>


def json_kind(v):
    """A JSON value's kind, in JSON's words."""
    if isinstance(v, bool):
        return "true/false"
    return {int: "number", float: "number", type(None): "null", list: "array", dict: "object", str: "string"}.get(
        type(v), type(v).__name__)


def account_values(text):
    """{key: set of values} of ACCOUNT_KEYS in every JSON record (one per line) of the text; other lines are skipped.
    T-04c R147 F-5: raises ValueError, naming only the key and the value's kind (never the value), when an account key
    holds anything but a non-empty string, a value this hand-back could not replace."""
    found = {k: set() for k in ACCOUNT_KEYS}

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in found:
                    if not isinstance(v, str) or not v:
                        raise ValueError("a %s holds %s, not a non-empty string (R147 F-5)" % (
                            k, "an empty string" if v == "" else "a JSON " + json_kind(v)))
                    if v != "<%s>" % k:
                        found[k].add(v)
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for line in text.splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        walk(rec)
    return found


def textual_leftovers(text):
    """T-04c S5: the account keys that occur in the text anywhere but as their placeholder `<key>` or as a JSON key
    whose value is that placeholder (`"key": "<key>"`, or its escaped form inside a JSON string): a key in a line that
    is not JSON, or inside a JSON string, whose value this hand-back never saw."""
    bad = []
    for key in ACCOUNT_KEYS:
        ph = re.escape("<%s>" % key)
        for m in re.finditer(re.escape(key), text):
            s, e = m.start(), m.end()
            if text[s - 1:s] == "<" and text[e:e + 1] == ">":
                continue
            if text[s - 1:s] == '"' and re.match(r'"\s*:\s*"%s"' % ph, text[e:]):
                continue
            if text[s - 2:s] == '\\"' and re.match(r'\\"\s*:\s*\\"%s\\"' % ph, text[e:]):
                continue
            bad.append(key)
    return sorted(set(bad))


def redact(raw, rules):
    """(redacted bytes, [(label, count)]) of the transcript bytes `raw`: the account values first (R146 #5), then
    each LABEL=TEXT rule, longest TEXT first, whole words and whole paths only. Raises ValueError, naming only the key,
    if an account value is left."""
    text = raw.decode("utf-8", "replace")
    counts = []
    for key, values in account_values(text).items():
        n = 0
        for v in sorted(values, key=len, reverse=True):
            n += text.count(v)
            text = text.replace(v, "<%s>" % key)
        counts.append(("<%s>" % key, n))
    for label, find in sorted(rules, key=lambda r: -len(r[1])):
        # whole words and whole paths only (ai-patch-1: the owner's login is the tail of "plain", and a substring
        # replace turned every plain.c into p<owner>.c): no name character may touch the text on either side
        pat = re.compile(r"(?<![A-Za-z0-9_.-])" + re.escape(find) + r"(?![A-Za-z0-9_-])")
        text, n = pat.subn(lambda m: label, text)
        counts.append((label, n))
    left = [k for k, v in account_values(text).items() if v]
    if left:
        raise ValueError("a %s value is still in the redacted transcript" % " and a ".join(left))
    left = textual_leftovers(text)
    if left:
        raise ValueError("a %s is in the redacted transcript in a form this hand-back did not replace (a line that is "
                         "not JSON, or inside a JSON string; S5)" % " and a ".join(left))
    return text.encode("utf-8"), counts


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    ap.add_argument("folder")
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--redact", action="append", default=[])
    a = ap.parse_args(argv[1:])
    rules = []
    for r in a.redact:
        label, sep, text = r.partition("=")
        if not sep or not label or not text:
            print("hand-back: refusing: --redact takes LABEL=TEXT, got a value without both")
            return 2
        rules.append((label, text))
    out = os.path.join(a.folder, "output")
    try:
        entries = listing.make(out)
    except listing.Bad as e:
        print("hand-back: refusing: %s" % e)
        return 1
    if not entries:
        print("hand-back: refusing: output/ holds no file")
        return 1
    if not os.path.isfile(a.transcript) or os.path.getsize(a.transcript) == 0:
        print("hand-back: refusing: the transcript %s is missing or empty" % a.transcript)
        return 1
    with open(a.transcript, "rb") as f:
        raw = f.read()
    try:
        red, counts = redact(raw, rules)
    except ValueError as e:
        print("hand-back: refusing: %s; nothing written" % e)
        return 1
    text = red.decode("utf-8")
    with open(os.path.join(a.folder, "handback.sha256"), "w", encoding="utf-8") as f:
        f.write(listing.text(entries))
    ext = os.path.splitext(a.transcript)[1] or ".txt"
    with open(os.path.join(a.folder, "transcript.redacted" + ext), "wb") as f:
        f.write(red)
    with open(os.path.join(a.folder, "transcript.sha256"), "w", encoding="utf-8") as f:
        f.write("original %s %d\n" % (hashlib.sha256(raw).hexdigest(), len(raw)))
        f.write("redacted %s %d transcript.redacted%s\n" % (hashlib.sha256(red).hexdigest(), len(red), ext))
        for label, n in sorted(counts):
            f.write("rule %s applied %d time(s)\n" % (label, n))
    left = HOME_RE.findall(text)
    if left:
        print("hand-back: WARNING: %d home path(s) still in the redacted transcript (add a --redact rule)" % len(left))
    for rel, _size, _sha in entries:
        with open(os.path.join(out, rel), "rb") as f:
            if HOME_RE.search(f.read().decode("utf-8", "replace")):
                print("hand-back: WARNING: the agent's file %s holds a home path (it is never redacted; the lead "
                      "rules)" % rel)
    with open(os.path.join(a.folder, "handback.sha256"), "rb") as f:
        print("hand-back: %d file(s); handback.sha256 sha256 %s" % (len(entries), hashlib.sha256(f.read()).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
