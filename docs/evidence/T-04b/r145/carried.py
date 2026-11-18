#!/usr/bin/env python3
"""T-04b, R145's UNVERIFIED item, as the owner's contract-only-1 hand-back asks: "Check attempts 2 and 3's transcripts
for any text carried from an earlier session (an earlier session id, or its files or prompt); record the result".
contract-only-1 is checked the same way (its earlier sessions: the three AI-scene ones), and ai-patch-1 is listed for
its own ids only (no earlier transcript is in the repository).

For each attempt T and each earlier attempt E (the order of ATTEMPTS), over every record of T's committed redacted
transcript (every string value in it, JSON escapes undone), it counts and lists the records holding:
  1. ids: E's session id, and every turn and thread id E's records carry (UUID-shaped values of keys ending in `id`);
  2. the prompt: E's user prompt text (its first user message after the environment record). Where T was given the
     same prompt (the three AI-scene attempts), T's own prompt records are named, and any other record is listed;
  3. files: each line of E's handed-back text files (agent/) that the agent wrote: not in the package E was made
     from, at least MIN_LINE characters once stripped, and not in T's own package. Each hit is listed with its line;
  4. messages: each sentence of E's assistant messages of at least MIN_SENTENCE characters;
  5. names: E's attempt name (for example `ai-patch-1`).
Each hit names the kind of record it is in: `given` (the context Codex built before the agent's first call, or a
tool's output), `agent` (the agent's own call, message or reasoning) or `event` (Codex's event copy of either).
Text carried from an earlier session would be `given`; a line only in `agent` records is the agent's own writing.
Then the context: every line of every string of T's records before its prompt, stripped, with ids, dates, times, the
attempt's name and the model name masked, that is not in the attempt before it's context; those are listed (cut at
CUT characters).
The account fields of session_meta (`creator_*`) are left out everywhere, and never printed.
Each transcript's size and SHA-256 are asserted against its transcript.sha256 first.

    python3 -I docs/evidence/T-04b/r145/carried.py

Reads only. Exit 0 when every transcript was read.
"""

import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.abspath(os.path.join(HERE, ".."))
ATTEMPTS = (("ai-patch-1", "ai-scene"), ("ai-patch-2", "ai-scene"), ("ai-patch-3", "ai-scene"),
            ("contract-only-1", "contract-only"))
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
MIN_LINE, MIN_SENTENCE, CUT = 25, 40, 110
GIVEN = ("session_meta", "world_state", "turn_context")
MASKS = ((re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"), "<id>"),
         (re.compile(r"\b(?:at|rs|msg|ctc|call|resp|exec)[_-][0-9a-zA-Z_-]{8,}"), "<id>"),
         (re.compile(r"20\d\d-\d\d-\d\d[T ][0-9:.]+Z?"), "<time>"), (re.compile(r"20\d\d-\d\d-\d\d"), "<date>"),
         (re.compile(r"(?:ai-patch|contract-only)-\d"), "<attempt>"), (re.compile(r"gpt-[0-9.]+-\w+"), "<model>"))
TEXT = (".c", ".h", ".txt", ".sh", ".md")


def strings(x, key=""):
    if isinstance(x, dict):
        for k, v in x.items():
            if not k.startswith("creator_"):
                yield from strings(v, k)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v, key)
    elif isinstance(x, str):
        yield key, x


def load(attempt):
    with open(os.path.join(EV, attempt, "transcript.sha256"), encoding="utf-8") as f:
        red = [ln.split() for ln in f.read().splitlines() if ln.startswith("redacted ")]
    assert len(red) == 1 and len(red[0]) == 4, attempt
    path = os.path.join(EV, attempt, "transcript.redacted.jsonl")
    with open(path, "rb") as f:
        data = f.read()
    assert len(data) == int(red[0][2]) > 0 and hashlib.sha256(data).hexdigest() == red[0][1], path
    recs = [json.loads(ln) for ln in data.decode("utf-8").splitlines() if ln.strip()]
    return recs, red[0][1]


def text_lines(root):
    out = set()
    for top, _dirs, names in os.walk(root):
        for n in names:
            if n.endswith(TEXT):
                with open(os.path.join(top, n), encoding="utf-8", errors="replace") as f:
                    out |= {ln.strip() for ln in f}
    return out


def kind_of(r):
    p = r.get("payload") or {}
    t = p.get("type", "") if isinstance(p, dict) else ""
    if r.get("type") in GIVEN or t == "additional_tools" or t.endswith("_call_output"):
        return "given"
    if r.get("type") == "response_item" and t == "message":
        return "agent" if p.get("role") == "assistant" else "given"
    if r.get("type") == "response_item":
        return "agent"
    return "event"


def masked(v):
    for rx, m in MASKS:
        v = rx.sub(m, v)
    return v


def context(recs, prompt):
    out = set()
    for r in recs:
        p = r.get("payload") or {}
        if r.get("type") == "response_item" and p.get("role") == "user" and prompt and \
                prompt.lower() in "\n".join(v for _k, v in strings(r)).lower():
            break
        out |= {masked(ln).strip() for _k, v in strings(r) for ln in v.splitlines() if ln.strip()}
    return out


def prompt_of(recs):
    for r in recs:
        p = r.get("payload") or {}
        if r.get("type") == "response_item" and p.get("type") == "message" and p.get("role") == "user":
            t = " ".join(c.get("text", "") for c in p.get("content", []))
            if "<environment_context>" not in t:
                return t.strip()
    return None


def main():
    data = {}
    for a, kind in ATTEMPTS:
        recs, digest = load(a)
        ids = set()
        for r in recs:
            for k, v in strings(r):
                if k.endswith("id") and UUID.match(v):
                    ids.add(v)
        pkg = text_lines(os.path.join(EV, "packages", kind))
        written = {ln for ln in text_lines(os.path.join(EV, a, "agent")) - pkg if len(ln) >= MIN_LINE}
        sentences = set()
        for r in recs:
            p = r.get("payload") or {}
            if r.get("type") == "response_item" and p.get("type") == "message" and p.get("role") == "assistant":
                t = " ".join(c.get("text", "") for c in p.get("content", []))
                sentences |= {s.strip() for s in re.split(r"(?<=[.!?])\s+", t) if len(s.strip()) >= MIN_SENTENCE}
        joined = ["\n".join(v for _k, v in strings(r)) for r in recs]
        sid = recs[0].get("payload", {}).get("id")
        data[a] = dict(recs=recs, joined=joined, kinds=[kind_of(r) for r in recs], ids=ids, written=written,
                       sentences=sentences, prompt=prompt_of(recs),
                       pkg=pkg, kind=kind, sid=sid)
        print("== %s: %s/transcript.redacted.jsonl, sha256 %s, %d records; session id %s; %d ids; prompt %r; "
              "%d agent-written lines; %d message sentences" % (a, a, digest, len(recs), sid, len(ids),
                                                             data[a]["prompt"], len(written), len(sentences)))
    print()
    found_any = False
    for j, (t, _k) in enumerate(ATTEMPTS):
        T = data[t]
        for e, _ke in ATTEMPTS[:j]:
            E = data[e]
            hits = []
            for n, s in enumerate(T["joined"], 1):
                for x in sorted(E["ids"]):
                    if x in s:
                        hits.append("ids: line %d (%s) holds %s%s" % (n, T["kinds"][n - 1], x,
                                                                     " (its session id)" if x == E["sid"] else ""))
            same = (E["prompt"] or "").lower() == (T["prompt"] or "").lower()
            plines = [n for n, s in enumerate(T["joined"], 1) if E["prompt"] and E["prompt"].lower() in s.lower()]
            own = [n for n in plines if same and n in own_prompt_lines(T)]
            for n in plines:
                if n not in own:
                    hits.append("prompt: line %d (%s) holds %s's prompt" % (n, T["kinds"][n - 1], e))
            for ln in sorted(E["written"] - T["pkg"]):
                for n, s in enumerate(T["joined"], 1):
                    if ln in s:
                        hits.append("files: line %d (%s) holds %s's line %r" % (n, T["kinds"][n - 1], e, ln))
            for se in sorted(E["sentences"]):
                for n, s in enumerate(T["joined"], 1):
                    if se in s:
                        hits.append("messages: line %d (%s) holds %s's sentence %r" % (n, T["kinds"][n - 1], e, se))
            for n, s in enumerate(T["joined"], 1):
                if re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(e), s):
                    hits.append("names: line %d (%s) names %s" % (n, T["kinds"][n - 1], e))
            print("%s <- %s: %d hit(s); same prompt: %s%s" % (t, e, len(hits), "yes" if same else "no",
                                                             " (%s's own prompt records: lines %s)"
                                                             % (t, ",".join(map(str, own))) if own else ""))
            for h in hits:
                print("  " + h)
            found_any = found_any or bool(hits)
            given = [h for h in hits if "(given)" in h]
            print("  %s <- %s: %d hit(s) in given records" % (t, e, len(given)))
    for i, (t, _k) in enumerate(ATTEMPTS[1:], 1):
        prev = ATTEMPTS[i - 1][0]
        new = sorted(context(data[t]["recs"], data[t]["prompt"]) - context(data[prev]["recs"], data[prev]["prompt"]))
        print("context of %s before its prompt, masked, not in %s's: %d line(s)" % (t, prev, len(new)))
        for v in new:
            print("  %r%s" % (v[:CUT], " ... (%d chars)" % len(v) if len(v) > CUT else ""))
    print("carried: %s" % ("a hit is listed above; read it" if found_any else
                           "no earlier session's id, prompt (outside the attempt's own prompt records), written line, "
                           "message sentence or name in any later transcript"))
    return 0


def own_prompt_lines(T):
    """The records that carry T's own prompt: its user message, and the event records of that same turn's input."""
    out = []
    for n, r in enumerate(T["recs"], 1):
        p = r.get("payload") or {}
        s = T["joined"][n - 1]
        if T["prompt"] and T["prompt"] in s and (
                (r.get("type") == "response_item" and p.get("role") == "user")
                or (r.get("type") == "event_msg" and (p.get("item") or {}).get("type") == "UserMessage")
                or (r.get("type") == "event_msg" and p.get("type") == "user_message")):
            out.append(n)
    return out


if __name__ == "__main__":
    sys.exit(main())
