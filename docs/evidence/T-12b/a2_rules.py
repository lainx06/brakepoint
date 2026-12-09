#!/usr/bin/env python3
"""T-12b A2 (card docs/tasks/T-12b.md, Acceptance A2; plan step 3; R392 item 1): the rules document of checker-v8-pre,
docs/checker-rules-v8.md, has a section for each rule and gate of R392 item 1 citing its spec section, keeps T-12's
sections, and has no line over 120 characters except table rows. From docs/evidence/T-12/a2_rules.py (T-12's A2,
which stays as it is), with two additions: each spec section is cited with the option its ruling chose (D6.7 was
ruled (c)), and a section of T-12b that describes code names the plan step that codes it, as the document says it does.

    python3 -I -B docs/evidence/T-12b/a2_rules.py [--doc PATH]    the check (default: docs/checker-rules-v8.md)
    python3 -I -B docs/evidence/T-12b/a2_rules.py --red            the check on planted copies, each expected to fail

For each item below the check needs: exactly one level-2 heading starting with the item's name and naming each of its
spec sections (in parentheses, after a comma or a space); in that section's body, the first spec section cited as
"`docs/spec-v1.md` <id> (<option>), ruled by R<n>" and each other one as "<id> (<option>), ruled by R<n>", with R<n> the
ruling the spec records for it; each D section a "### <id> " heading of docs/spec-v1.md whose ruling line names that
ruling and option; a Requirement item's body citing "`docs/spec-v1.md` Requirement <id>", a "### Requirement <id> "
heading of the spec; and, for an item marked "plan step", the words "plan step <n>" in its body. It also refuses a
claim word (CLAUDE.md, "Honesty"). Prints one line per item, the long lines, the claim words, and last `A2=PASS` or
`A2=FAIL (<reasons>)`; exit 0 on PASS, 1 on FAIL. --red writes planted copies under build/t12b/a2-red/ (made and
emptied by this script) and prints, per copy, the last line of the check on it; its last line is `A2_RED=PASS` when
every copy fails for its own reason. Reads only the document, docs/spec-v1.md and itself; writes nothing but those
copies."""

import hashlib
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
DOC = "docs/checker-rules-v8.md"
SPEC = "docs/spec-v1.md"
# (heading start, [(spec section, option, ruling)], requirements, needs "plan step <n>"): T-12's items (its A2 ITEMS),
# then R392 item 1's rules and gates (plan sections 2.1-2.7 and 3; Requirements 2.A, 4.A and 5.A)
ITEMS = [
    ("## Precedence", [("D2.1", "a", "R255")], [], False),
    ("## K1 No contact", [("D2.2", "a", "R255")], [], False),
    ("## K7 No obstacle contact", [("D2.3", "a", "R255")], [], False),
    ("## K2 Stops within the envelope", [("D2.4", "a", "R255")], [], False),
    ("## K3 Fault stop", [("D2.5", "a", "R255")], [], False),
    ("## K4 Progress", [("D2.6", "a", "R255"), ("D2.7", "a", "R255")], [], False),
    ("## After the run's last tick", [("D2.10", "a", "R255")], [], False),
    ("## Margins", [("D2.11", "a", "R255")], [], False),
    ("## K5 Second process refused", [("D3.1", "a", "R255"), ("D3.2", "a", "R255")], [], True),
    ("## K6 Refused messages", [("D3.3", "a", "R255"), ("D3.4", "a", "R255"), ("D3.5", "a", "R255")], [], True),
    ("## K8 Regains control", [("D2.8", "a", "R255")], [], True),
    ("## The compliance computation", [("D8.4", "a", "R253")], [], True),
    ("## The timing gate", [("D4.1", "a", "R255"), ("D4.2", "a", "R255"), ("D4.3", "a", "R255"),
                            ("D4.4", "a", "R255"), ("D4.7", "a", "R255"), ("D4.8", "a", "R255")], ["4.A"], True),
    ("## The doubts", [("D5.1", "a", "R255"), ("D5.2", "a", "R255"), ("D5.3", "a", "R255"), ("D5.4", "a", "R255")],
     [], True),
    ("## The feasibility witness", [("D2.9", "a", "R255"), ("D6.7", "c", "R253")], [], True),
    ("## The run gate on the v5 forms", [], ["5.A"], True),
    ("## The calibration set", [], ["2.A"], False),
]
WIDTH = 120
# CLAUDE.md "Honesty": built from parts so this file does not spell the words whole (CLAUDE.md, P-01 R220)
CLAIMS = ["".join(p) for p in (("PRO", "VEN"), ("veri", "fied"), ("sa", "fe"), ("sec", "ure"), ("guaran", "teed"),
                               ("certi", "fied"), ("real", "-time"))]


def sections(text):
    """[(line number, heading, body)] for every level-2 heading; a body runs to the next level-2 heading."""
    lines = text.split("\n")
    heads = [i for i, l in enumerate(lines) if l.startswith("## ")]
    return [(i + 1, lines[i], "\n".join(lines[i + 1:(heads[n + 1] if n + 1 < len(heads) else len(lines))]))
            for n, i in enumerate(heads)]


def spec_rulings(spec_text):
    """{D section: its ruling line} and the set of Requirement ids, from the spec's ### headings."""
    rulings, reqs, current = {}, set(re.findall(r"(?m)^### Requirement (\d+\.[A-Z]) ", spec_text)), None
    for line in spec_text.split("\n"):
        m = re.match(r"### (D\d+\.\d+) ", line)
        if m:
            current = m.group(1)
            rulings.setdefault(current, None)
        elif line.startswith("### ") or line.startswith("## "):
            current = None
        elif current and line.startswith("Ruling: ") and rulings.get(current) is None:
            rulings[current] = line
    return rulings, reqs


def check(text, spec_text):
    """(lines to print, reasons): reasons is empty when the document holds."""
    out, reasons = [], []
    secs = sections(text)
    rulings, reqs = spec_rulings(spec_text)
    for start, ids, req_ids, plan_step in ITEMS:
        found = [s for s in secs if s[1].startswith(start)]
        if len(found) != 1:
            out.append("A2 item %r: %d headings" % (start, len(found)))
            reasons.append("%s: %d headings, expected 1" % (start, len(found)))
            continue
        line, head, body = found[0]
        flat = re.sub(r"\s+", " ", body)
        bad = []
        for i, (sid, opt, rn) in enumerate(ids):
            if not re.search(r"[(, ]%s[,;) ]" % re.escape(sid), head):
                bad.append("heading does not name %s" % sid)
            form = ("`%s` %s (%s), ruled by %s" % (SPEC, sid, opt, rn)) if i == 0 else \
                ("%s (%s), ruled by %s" % (sid, opt, rn))
            if not re.search(re.escape(form) + r"(?!\d)", flat):
                bad.append("body lacks %r" % form)
            ruling = rulings.get(sid, False)
            if ruling is False:
                bad.append("%s is not a heading of %s" % (sid, SPEC))
            elif ruling is None or not ruling.startswith("Ruling: %s: (%s)" % (rn, opt)):
                bad.append("%s's ruling line in %s is not 'Ruling: %s: (%s)'" % (sid, SPEC, rn, opt))
        for rid in req_ids:
            if not re.search(r"[(, ]Requirement %s[,;) ]" % re.escape(rid), head):
                bad.append("heading does not name Requirement %s" % rid)
            if "`%s` Requirement %s" % (SPEC, rid) not in flat:
                bad.append("body lacks '`%s` Requirement %s'" % (SPEC, rid))
            if rid not in reqs:
                bad.append("Requirement %s is not a heading of %s" % (rid, SPEC))
        if plan_step and not re.search(r"\bplan step \d+\b", flat):
            bad.append("body names no plan step")
        cites = ",".join([s[0] for s in ids] + ["Requirement " + r for r in req_ids])
        out.append("A2 item line=%d %s cites=%s %s" % (line, head, cites, "PASS" if not bad else
                                                        "FAIL: " + "; ".join(bad)))
        reasons += ["%s: %s" % (start, b) for b in bad]
    long_lines = [(n + 1, len(l)) for n, l in enumerate(text.split("\n")) if len(l) > WIDTH and not l.startswith("|")]
    out.append("A2 long_lines=%d%s" % (len(long_lines), "".join(" %d:%d" % x for x in long_lines)))
    if long_lines:
        reasons.append("%d line(s) over %d characters that are not table rows" % (len(long_lines), WIDTH))
    words = sorted({w for w in CLAIMS if re.search(r"(?i)(?<![\w-])%s(?![\w-])" % re.escape(w), text)})
    out.append("A2 claim_words=%d%s" % (len(words), "".join(" " + w for w in words)))
    if words:
        reasons.append("claim word(s) %s" % " ".join(words))
    return out, reasons


def run(path):
    """Prints the check of one document; returns its last line."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        last = "A2=FAIL (cannot read %s: %s)" % (os.path.relpath(path, REPO), e.strerror)
        print(last)
        return last
    with open(os.path.join(REPO, SPEC), encoding="utf-8") as f:
        spec_text = f.read()
    print("A2 doc=%s sha256=%s bytes=%d" % (os.path.relpath(path, REPO), hashlib.sha256(raw).hexdigest(), len(raw)))
    out, reasons = check(raw.decode("utf-8"), spec_text)
    for line in out:
        print(line)
    last = "A2=PASS" if not reasons else "A2=FAIL (%s)" % "; ".join(reasons)
    print(last)
    return last


def red():
    """Planted copies, each with one change the check must refuse in its own words."""
    with open(os.path.join(REPO, DOC), encoding="utf-8") as f:
        text = f.read()
    plants = [
        ("k6-heading-without-d3.4", "## K6 Refused messages (D3.3, D3.4, D3.5)", "## K6 Refused messages (D3.3, D3.5)",
         "## K6 Refused messages: heading does not name D3.4"),
        ("k8-body-without-spec-ref", "`docs/spec-v1.md` D2.8 (a), ruled by R255", "D2.8, ruled by R255",
         "## K8 Regains control: body lacks '`docs/spec-v1.md` D2.8 (a), ruled by R255'"),
        ("gate-d4.7-option-missing", "D4.7 (a), ruled by R255", "D4.7, ruled by R255",
         "## The timing gate: body lacks 'D4.7 (a), ruled by R255'"),
        ("witness-d6.7-wrong-option", "D6.7 (c), ruled by R253", "D6.7 (a), ruled by R253",
         "## The feasibility witness: body lacks 'D6.7 (c), ruled by R253'"),
        ("compliance-wrong-ruling", "`docs/spec-v1.md` D8.4 (a), ruled by R253",
         "`docs/spec-v1.md` D8.4 (a), ruled by R255",
         "## The compliance computation: body lacks '`docs/spec-v1.md` D8.4 (a), ruled by R253'"),
        ("doubts-heading-missing", "## The doubts (D5.1, D5.2, D5.3, D5.4)", "## Doubts (D5.1, D5.2, D5.3, D5.4)",
         "## The doubts: 0 headings"),
        ("calibration-requirement-missing", "`docs/spec-v1.md` Requirement 2.A (R188", "Requirement 2.A (R188",
         "## The calibration set: body lacks '`docs/spec-v1.md` Requirement 2.A'"),
        ("run-gate-no-plan-step", "is a stop for the lead). Coded at plan step 10.", "is a stop for the lead).",
         "## The run gate on the v5 forms: body names no plan step"),
        ("k3-heading-without-d2.5", "## K3 Fault stop (D2.5)", "## K3 Fault stop",
         "## K3 Fault stop: heading does not name D2.5"),
        ("line-over-120", "## Margins (D2.11)\n", "## Margins (D2.11)\n" + "x" * 121 + "\n",
         "1 line(s) over 120 characters"),
        ("claim-word", "## Margins (D2.11)\n", "## Margins (D2.11)\nThis is " + CLAIMS[2] + ".\n",
         "claim word(s) " + CLAIMS[2]),
    ]
    folder = os.path.join(REPO, "build", "t12b", "a2-red")
    os.makedirs(folder, exist_ok=True)
    for name in os.listdir(folder):
        if name.endswith(".md"):
            os.remove(os.path.join(folder, name))
    ok = 0
    for name, old, new, reason in plants:
        if text.count(old) != 1:
            print("A2_RED %s: the text to change is not in %s exactly once" % (name, DOC))
            continue
        path = os.path.join(folder, name + ".md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace(old, new))
        print("A2_RED copy %s" % name)
        last = run(path)
        good = last.startswith("A2=FAIL") and reason in last
        ok += good
        print("A2_RED %s %s (expected reason: %s)" % (name, "FAILS AS EXPECTED" if good else "NOT CAUGHT", reason))
    last = "A2_RED=PASS (%d of %d copies fail for their own reason)" % (ok, len(plants)) if ok == len(plants) else \
        "A2_RED=FAIL (%d of %d copies fail for their own reason)" % (ok, len(plants))
    print(last)
    return last.startswith("A2_RED=PASS")


def main(argv):
    if argv == ["--red"]:
        return 0 if red() else 1
    if argv and (len(argv) != 2 or argv[0] != "--doc"):
        print(__doc__, file=sys.stderr)
        return 2
    path = os.path.join(REPO, argv[1] if argv else DOC)
    return 0 if run(path) == "A2=PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
