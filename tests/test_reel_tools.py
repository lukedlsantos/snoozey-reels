#!/usr/bin/env python3
"""
Checks for the Reel tools: beats.py's length cap and round-number note, and
study.py's script-vs-posted comparison.

    python3 tests/test_reel_tools.py

Exits non-zero on the first failure.
"""

import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REEL = os.path.join(HERE, "..", "skills", "snoozey-reels")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REEL, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


beats = load("beats")
study = load("study")
failures = []


def check(name, ok):
    print(("ok    " if ok else "FAIL  ") + name)
    if not ok:
        failures.append(name)


# beats.py: round numbers
check("11870 rounds to 12000", beats.round_say(11870) == 12000)
check("1,600 is fine to say", beats.exact_numbers("we made 1,600 calls") == [])
check("$12,000 is fine to say", beats.exact_numbers("I closed $12,000") == [])
check("2026 is a year, not a number to round", beats.exact_numbers("in 2026 I started") == [])
check("$11,870 is too exact", [n for _, n in beats.exact_numbers("I closed $11,870")] == [11870])
a = beats.analyse("I closed $11,870 in deals.\nAnd here's how.", wpm=165)
check("beat sheet tells you to say it round",
      any("about $12,000" in n and "$11,870 on the card" in n for n in a["notes"]))

# beats.py: length cap
long_script = "\n".join(["This is one more line about the thing I did today."] * 40)
a = beats.analyse(long_script, wpm=230, max_seconds=90)
check("over 90s is flagged", any("past the 90s cap" in n for n in a["notes"]))
a = beats.analyse("A short line.\nAnother one.", wpm=230, max_seconds=90)
check("short script is not flagged", not any("cap" in n for n in a["notes"]))
slow = beats.analyse(long_script, wpm=170)["total_seconds"]
fast = beats.analyse(long_script, wpm=230)["total_seconds"]
check("edited pace times shorter than raw", fast < slow)

# study.py: comparison
script = """I closed $11,870 worth of deals in 3 weeks.
Number one. Just start.
I met him while rock climbing on a Tuesday night.
Pick one niche, get good at it, then expand."""
said = "I closed $12,000 worth of deals in three weeks. Number one, just start. Pick one niche, get good at it, and then expand from there."
r = study.compare(script, said, seconds=12.0)
check("side story is reported as cut", r["lines_cut"] == ["I met him while rock climbing on a Tuesday night."])
check("nothing reported as added", r["lines_added"] == [])
check("rounded number is reported", "$12,000" in r["numbers_changed"] and "$11,870" in r["numbers_changed"])
check("'three' counts as 3", "3" in study.numbers(said))
check("edited pace is measured", r["edited_wpm"] == round(len(study.words(said)) / 0.2))
check("stage directions are not script lines", study.lines_of('"Hi there."\n<wide>\n[cut]') == ["Hi there."])

print()
if failures:
    print(f"{len(failures)} failed")
    sys.exit(1)
print("all passed")
