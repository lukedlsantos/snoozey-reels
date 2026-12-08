#!/usr/bin/env python3
"""
beats.py - turn a Reel script into a timed beat sheet before you record it.

Estimates how long each line takes to say, stacks them into timecodes, and
flags the four things that kill a Reel in the edit: a hook that runs past the
three-second mark, a beat long enough for the viewer to leave, a run of lines
with nothing concrete in them, and a total length that does not match what you
said you were making.

The timings are an estimate from word count at a words-per-minute rate. They
are close enough to plan an edit and not a substitute for recording it. Set
your own rate with --wpm once you have timed yourself reading a script out
loud: most people land between 150 and 200, and the default here is 165.

The active brand can set its own pace and length cap in brand.json:

  "reel": {"wpm_raw": 170, "wpm_edited": 230, "max_seconds": 90}

An edited Reel runs faster than the person talks, because jump cuts take out
every pause, so the beat sheet uses wpm_edited unless you pass --raw (for a
Loom or an unedited take). --wpm always wins. Any script past max_seconds
(default 90) is flagged, whatever --target says.

Usage
  python3 beats.py script.txt
  python3 beats.py script.txt --target 30
  python3 beats.py script.txt --wpm 185 --target 45
  pbpaste | python3 beats.py -
  python3 beats.py script.txt --raw             # unedited take: the brand's raw pace
  python3 beats.py script.txt --json
"""

import argparse
import importlib.util
import json
import os
import re
import sys

WORD_RE = re.compile(r"[A-Za-z0-9$%'’-]+")
SENT_RE = re.compile(r"[^.!?]+[.!?]*")
CONCRETE_RE = re.compile(r"\$\s?\d|\b\d[\d,.]*\b|(?<!^)\b[A-Z][a-z]{2,}\b", re.MULTILINE)
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on", "for",
    "with", "that", "this", "it", "is", "are", "was", "were", "be", "been",
    "you", "your", "i", "my", "me", "we", "our", "they", "them", "he", "she",
    "so", "just", "not", "no", "do", "did", "does", "have", "has", "had",
    "will", "can", "at", "as", "by", "from", "out", "up", "off", "one", "all",
}

HOOK_WINDOW = 3.0        # seconds. Past this, the thumb has already decided.
MAX_SECONDS = 90.0       # default cap on any Reel; a brand can set its own.
DEFAULT_WPM = 165
MAX_BEAT = 4.0           # seconds on one idea with no change on screen.
ABSTRACT_RUN = 3         # beats in a row with nothing checkable in them.


def words(text):
    # "$18,000" is one word when it is spoken, so it is one word here too.
    return WORD_RE.findall(re.sub(r"(?<=\d),(?=\d)", "", text))


def pretty(token):
    """Put the thousands separator back for display."""
    return re.sub(r"(\d)(?=(\d{3})+$)", r"\1,", token)


def round_say(n):
    """11870 -> 12000: two significant figures, the way a person says it."""
    digits = len(str(n))
    step = 10 ** max(digits - 2, 0)
    return int(round(n / step) * step)


def exact_numbers(text):
    """Numbers too exact to say out loud: 4+ digits with 3+ significant ones.
    Years (1900-2100 with no currency sign) are left alone."""
    out = []
    for m in re.finditer(r"(\$\s?)?(\d{1,3}(?:,\d{3})+|\d{4,})(?:\.\d+)?", text):
        n = int(m.group(2).replace(",", ""))
        if not m.group(1) and 1900 <= n <= 2100:
            continue
        if len(str(n).rstrip("0")) > 2:
            out.append((m.group(0), n))
    return out


def brand_reel_settings():
    """The active brand's "reel" block from brand.json, or {} without a brand."""
    here = os.path.dirname(os.path.abspath(__file__))
    tool = os.path.join(here, "..", "snoozey-brand-setup", "brand.py")
    if not os.path.exists(tool):
        return {}
    try:
        spec = importlib.util.spec_from_file_location("brandtool", tool)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        slug = mod.active_slug()
        if not slug:
            return {}
        path = os.path.join(mod.BRANDS, slug, "brand.json")
        return mod.load_json(path).get("reel", {}) or {}
    except (Exception, SystemExit):
        return {}


def tc(seconds):
    m, s = divmod(seconds, 60)
    return f"{int(m)}:{s:04.1f}"


def split_beats(raw, wps):
    """One line is one beat, unless a line is too long to be one."""
    beats = []
    for line in [l.strip() for l in raw.splitlines()]:
        if not line:
            continue
        if len(words(line)) / wps <= MAX_BEAT * 1.5:
            beats.append(line)
            continue
        # Long paragraph: break it at sentence ends so the timings mean
        # something, and let the report say it was split.
        parts = [p.strip() for p in SENT_RE.findall(line) if p.strip()]
        buf = ""
        for part in parts:
            candidate = (buf + " " + part).strip()
            if buf and len(words(candidate)) / wps > MAX_BEAT:
                beats.append(buf)
                buf = part
            else:
                buf = candidate
        if buf:
            beats.append(buf)
    return beats


def analyse(raw, wpm=DEFAULT_WPM, target=None, max_seconds=MAX_SECONDS):
    wps = wpm / 60.0
    beats = split_beats(raw, wps)
    if not beats:
        return None

    rows, clock = [], 0.0
    for i, text in enumerate(beats):
        n = len(words(text))
        dur = n / wps
        rows.append({
            "n": i + 1,
            "start": round(clock, 2),
            "dur": round(dur, 2),
            "words": n,
            "text": text,
            "concrete": len(CONCRETE_RE.findall(text)),
            "label": "",
            "flags": [],
        })
        clock += dur
    total = clock

    # Label the structural positions a Reel is actually built around.
    for r in rows:
        if r["n"] == 1 or r["start"] + r["dur"] <= HOOK_WINDOW:
            r["label"] = "HOOK"
    rows[-1]["label"] = "CTA" if rows[-1]["label"] != "HOOK" else "HOOK/CTA"
    half = total / 2
    for r in rows:
        if not r["label"] and r["start"] <= half < r["start"] + r["dur"]:
            r["label"] = "MID"

    notes = []
    if rows[0]["dur"] > HOOK_WINDOW:
        rows[0]["flags"].append(f"hook runs {rows[0]['dur']:.1f}s, past the {HOOK_WINDOW:.0f}s mark")
        notes.append(f"Beat 1 takes {rows[0]['dur']:.1f}s to say. Cut it to "
                     f"{int(HOOK_WINDOW * wps)} words or fewer, or the hook lands after "
                     "the decision has been made.")
    if rows[0]["concrete"] == 0:
        notes.append("Beat 1 has no number and no name in it. Hooks without something "
                     "checkable are the ones that get scrolled.")

    for r in rows:
        if r["dur"] > MAX_BEAT:
            r["flags"].append(f"{r['dur']:.1f}s on one beat")
    long_beats = [r["n"] for r in rows if r["dur"] > MAX_BEAT]
    if long_beats:
        notes.append(f"Beat(s) {', '.join(map(str, long_beats))} run past {MAX_BEAT:.0f}s. "
                     "Either split the line or change what is on screen inside it. "
                     "A static frame is where people leave.")

    run, start = 0, None
    for r in rows:
        if r["concrete"] == 0:
            run += 1
            start = start if start is not None else r["n"]
            if run == ABSTRACT_RUN:
                notes.append(f"Beats {start}-{r['n']} have nothing concrete in them. "
                             "Put a number, a name or a price in one of them.")
        else:
            run, start = 0, None

    # Does the last line hand you back to the first one?
    first = {w.lower() for w in words(rows[0]["text"]) if w.lower() not in STOPWORDS}
    last = {w.lower() for w in words(rows[-1]["text"]) if w.lower() not in STOPWORDS}
    loop = sorted(pretty(w) for w in first & last)
    if loop:
        notes.append(f"Loops: the last beat repeats \"{', '.join(loop[:3])}\" from the hook. "
                     "Second watches are free reach.")
    else:
        notes.append("No loop. The last beat shares no word with the hook, so the video "
                     "ends flat. Echoing one word from beat 1 is the cheapest replay you get.")

    for r in rows:
        for shown, n in exact_numbers(r["text"]):
            notes.append(f"Beat {r['n']} says {shown} out loud. Say it round "
                         f"(about {'$' if shown.startswith('$') else ''}{round_say(n):,}) and put the exact {shown} on the card.")

    if max_seconds and total > max_seconds:
        notes.append(f"Runs {total:.0f}s, past the {max_seconds:.0f}s cap. Cut about "
                     f"{int((total - max_seconds) * wps)} words, or split it into a series.")

    if target:
        delta = total - target
        if abs(delta) <= target * 0.1:
            notes.append(f"Length is on target ({total:.1f}s against {target}s).")
        elif delta > 0:
            notes.append(f"{delta:.1f}s over target. Cut about {int(delta * wps)} words.")
        else:
            notes.append(f"{-delta:.1f}s under target. Either add {int(-delta * wps)} words "
                         "or shoot it short. Short is usually right.")

    return {
        "wpm": wpm, "target": target, "max_seconds": max_seconds,
        "total_seconds": round(total, 2),
        "total_words": sum(r["words"] for r in rows),
        "beats": rows,
        "notes": notes,
    }


def render(a, out=sys.stdout):
    head = (f"BEAT SHEET  ·  {a['total_words']} words  ·  ~{a['total_seconds']:.1f}s "
            f"at {a['wpm']} wpm" + (f"  ·  target {a['target']}s" if a["target"] else ""))
    print("\n" + head, file=out)
    print("=" * max(len(head), 72), file=out)
    for r in a["beats"]:
        label = f"{r['label']:<8}" if r["label"] else " " * 8
        print(f"  {tc(r['start'])}  {r['dur']:4.1f}s  {label}{r['text']}", file=out)
        for f in r["flags"]:
            print(f"  {'':>6}  {'':>5}  {'':<8}^ {f}", file=out)
    print("-" * max(len(head), 72), file=out)
    for n in a["notes"]:
        print(f"  - {n}", file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="Time a Reel script into a beat sheet.")
    ap.add_argument("input", nargs="?", default="-", help="script file, or - for stdin")
    ap.add_argument("--wpm", type=float, help="speaking rate; overrides the brand's pace")
    ap.add_argument("--raw", action="store_true",
                    help="unedited take (Loom, no jump cuts): use the brand's raw pace")
    ap.add_argument("--target", type=float, help="target length in seconds")
    ap.add_argument("--max", type=float, dest="max_seconds",
                    help="length cap in seconds (default: brand's max_seconds, else 90)")
    ap.add_argument("--no-brand", action="store_true", help="ignore the active brand's settings")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    # Windows pipes default to the ANSI code page (cp1252), which cannot print
    # an emoji and misreads UTF-8 input. Read and write UTF-8 everywhere.
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    reel = {} if args.no_brand else brand_reel_settings()
    if args.wpm:
        wpm = args.wpm
    elif args.raw:
        wpm = reel.get("wpm_raw") or DEFAULT_WPM
    else:
        wpm = reel.get("wpm_edited") or reel.get("wpm_raw") or DEFAULT_WPM
    max_seconds = args.max_seconds or reel.get("max_seconds") or MAX_SECONDS
    a = analyse(raw, wpm=wpm, target=args.target, max_seconds=max_seconds)
    if not a:
        print("empty script", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a)
    sys.exit(0)


if __name__ == "__main__":
    main()
