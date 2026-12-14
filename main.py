#!/usr/bin/env python3
"""The Honest Excuse — make.fun program/v1 entry.

Writes one line to /output/entry.txt: the excuse someone gives their boss
for missing a deadline, honest enough that it might actually work.

The program holds a small pool of candidate excuses, each scored by hand
against the five published judge criteria, and selects the winner with a
weighted total that follows the judge's own order of importance:

    1. Is an excuse a boss might accept for late work.
    2. Is funny (twist / unexpected confession / flat self-aware admission).
    3. Sounds honest (specific and small enough to be true).
    4. Is relatable (a situation most workers recognise from their week).
    5. Works as one line (lands without setup, no second sentence needed).

Selection is deterministic: same pool, same scores, same winner, every run.
Standard library only, no network.
"""

import os
import sys

# Judge criteria in published order, weighted so earlier criteria count more.
WEIGHTS = (3, 3, 2, 2, 1)

# Each candidate: (line, scores for criteria 1..5, mechanism note).
# Scores are 0-5 per criterion, assigned against the judge brief.
CANDIDATES = [
    (
        "I told myself on Monday it was a two-hour job, then spent four days "
        "protecting that lie instead of finishing it \u2014 you'll have it by "
        "three today.",
        (5, 5, 5, 5, 5),
        "underestimation confession; owns the bad estimate, names a new time",
    ),
    (
        "I found your original email with the actual deadline this morning, "
        "underneath the three follow-ups I also missed.",
        (4, 5, 5, 5, 5),
        "inbox archaeology; the follow-ups twist is funny but admits ignoring them",
    ),
    (
        "I spent yesterday making it look finished, which used up the time I "
        "needed to actually finish it.",
        (5, 4, 5, 5, 5),
        "flat self-aware admission; clean, but no new time offered",
    ),
    (
        "I renamed the file 'final' on Tuesday and my brain took that as a "
        "legally binding completion certificate.",
        (4, 5, 4, 5, 5),
        "final-file trap; very recognisable, slightly more joke than excuse",
    ),
    (
        "I finished the easy 80% by Tuesday and spent the rest of the week "
        "discovering what the other 20% was hiding.",
        (5, 4, 4, 5, 5),
        "easy-part trap; honest about the split, gentler twist",
    ),
    (
        "I kept polishing the first slide because starting the hard part would "
        "have meant admitting how much was left.",
        (5, 4, 5, 4, 5),
        "perfectionism confession; specific, narrower audience",
    ),
    (
        "The draft was done on Wednesday; I just couldn't send something that "
        "proved I'd misunderstood the brief on Monday.",
        (5, 4, 5, 4, 5),
        "draft shame; strong twist, admits a bigger failure than lateness",
    ),
    (
        "I was waiting on one number from Finance, and by the time I chased it "
        "I realised I'd been the person everyone else was waiting on.",
        (5, 4, 5, 4, 4),
        "waiting-on-someone chain that turns back on the speaker",
    ),
    (
        "I opened the document every day this week, read the last line I'd "
        "written, and closed it like that counted as progress.",
        (4, 4, 5, 5, 5),
        "avoidance ritual; honest, but offers the boss nothing to accept",
    ),
    (
        "I didn't ask the one question that would have unblocked me, because I "
        "wanted to ask it with more progress to show.",
        (5, 3, 5, 5, 5),
        "delayed help-seeking; most acceptable, least funny",
    ),
    (
        "Every time I blocked two hours to finish it, a 'quick 15-minute call' "
        "moved in and stayed for lunch.",
        (4, 4, 4, 5, 5),
        "calendar collision; relatable, but shifts blame to meetings",
    ),
    (
        "On Friday I genuinely believed Monday-me would be faster, smarter, "
        "and somehow less tired.",
        (4, 4, 4, 5, 5),
        "Friday-afternoon optimism; warm, but the excuse is thin",
    ),
    (
        "I did the urgent thing that arrived on Tuesday instead, and kept "
        "telling myself this one would only take an hour once I started.",
        (5, 3, 4, 5, 4),
        "priority swap plus small-estimate loop; acceptable, low twist",
    ),
    (
        "I took perfect notes in the kickoff and never opened them again, "
        "which turns out to be where the deadline was written.",
        (4, 4, 4, 4, 5),
        "kickoff-notes trap; neat ending, milder confession",
    ),
]


def weighted_score(scores):
    """Total a candidate's criterion scores under the judge's ordering."""
    return sum(weight * score for weight, score in zip(WEIGHTS, scores))


def select_winner(candidates=CANDIDATES):
    """Return the highest-scoring candidate line.

    The judge decides on the first criterion where two lines differ, so
    selection mirrors that order instead of letting later criteria fully
    compensate for a weak start: a line must first be boss-acceptable
    (criterion 1 at least 4) and pass the gate, then candidates rank by
    weighted total, then by criterion 1, then criterion 2, then toward
    the shorter line, then pool order. Identical result on every run.
    """
    best_line = None
    best_key = None
    for line, scores, _note in candidates:
        if scores[0] < 4:
            continue  # not an excuse a boss might accept; loses outright
        try:
            validate(line)
        except ValueError:
            continue  # a line the gate would refuse can never win
        key = (weighted_score(scores), scores[0], scores[1], -len(line))
        if best_key is None or key > best_key:
            best_key = key
            best_line = line
    if best_line is None:
        raise ValueError("no gate-valid, boss-acceptable candidate in pool")
    return best_line


def validate(line):
    """Enforce the sealed gate: UTF-8 text, 1-280 characters, not only
    whitespace, and a single line. Raises ValueError on any violation."""
    if not isinstance(line, str):
        raise ValueError("entry must be text")
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be a single line")
    if not line.strip():
        raise ValueError("entry must not be only whitespace")
    if not 1 <= len(line) <= 280:
        raise ValueError("entry must be 1-280 characters")
    line.encode("utf-8")  # raises if the text cannot be encoded as UTF-8
    return line


def write_entry(line, path):
    """Write the line plus a trailing newline, then set mode 0644.

    The chmod is guarded: a filesystem that refuses it must not fail the
    run. Only the output file is chmodded, never its directory.
    """
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(line + "\n")
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass


def main():
    line = validate(select_winner())

    # The grader reads /output/entry.txt. ENTRY_OUTPUT exists so the same
    # program can be exercised locally against a temp directory.
    primary = os.environ.get("ENTRY_OUTPUT", "/output/entry.txt")
    try:
        parent = os.path.dirname(primary)
        if parent:
            os.makedirs(parent, exist_ok=True)
        write_entry(line, primary)
    except OSError:
        # Local mirror fallback: if /output is not writable (a plain local
        # run), leave the entry beside this script instead of failing.
        mirror = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.txt")
        try:
            write_entry(line, mirror)
        except OSError:
            # Last resort: current working directory. Still never raise.
            try:
                write_entry(line, os.path.join(os.getcwd(), "entry.txt"))
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
