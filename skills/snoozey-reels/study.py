#!/usr/bin/env python3
"""
study.py - compare the script with the Reel that was actually posted.

People never say the script word for word. They cut side stories, round
numbers and swap lines for their own. This measures what changed, so the next
script is written the way the person really talks: the length they keep, the
pace their edits run at, and the lines they drop.

It takes the script and what was said. What was said can be:
  - a transcript: .txt, whisper .json (with timings), .srt or .vtt
  - a video or audio file, transcribed locally if mlx_whisper or whisper is
    installed
  - a post URL, downloaded first if yt-dlp is installed

It prints what was kept, cut and added, the edited pace in words a minute,
and rows ready to paste into the brand's voice.md and brand.json.

Usage
  python3 study.py script.txt transcript.json
  python3 study.py script.txt said.txt --seconds 80.8
  python3 study.py script.txt reel.mp4
  python3 study.py script.txt https://www.instagram.com/reel/XXXX/
  python3 study.py script.txt said.txt --json
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

WORD_RE = re.compile(r"[A-Za-z0-9$%'’-]+")
SENT_RE = re.compile(r"[^.!?]+[.!?]*")
NUM_RE = re.compile(r"\$?\d[\d,]*(?:\.\d+)?%?")
MEDIA_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".mp3", ".m4a", ".wav", ".aac"}
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on", "for",
    "with", "that", "this", "it", "is", "are", "was", "were", "be", "been",
    "you", "your", "i", "my", "me", "we", "our", "they", "them", "he", "she",
    "so", "just", "not", "no", "do", "did", "does", "have", "has", "had",
    "will", "can", "at", "as", "by", "from", "out", "up", "off", "all", "um",
    "uh", "like", "yeah", "okay", "really", "very", "actually", "basically",
    "i'm", "it's", "that's", "don't", "i'd", "i'll", "you're", "he's",
}
NUMBER_WORDS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
    "eleven": "11", "twelve": "12", "fifteen": "15", "twenty": "20",
    "thirty": "30", "fifty": "50", "hundred": "100",
}
KEEP = 0.5   # share of a line's content words that must appear to count as said


def words(text):
    return WORD_RE.findall(re.sub(r"(?<=\d),(?=\d)", "", text))


def norm(w):
    w = w.lower().strip("'’-").replace("’", "'")
    return NUMBER_WORDS.get(w, w)


def content(text):
    return [norm(w) for w in words(text) if norm(w) not in STOPWORDS and len(norm(w)) > 1]


def lines_of(text):
    """Script lines, or sentences when the text is one long paragraph."""
    out = []
    for line in text.splitlines():
        line = line.strip().strip('"“”')
        if not line or re.fullmatch(r"<[^>]*>|\[[^\]]*\]", line):
            continue
        parts = [p.strip() for p in SENT_RE.findall(line) if p.strip()]
        out.extend(parts if len(line.split()) > 25 else [line])
    return out


# ---------- reading what was said ----------

def read_transcript(path):
    """Returns (text, seconds or None)."""
    ext = os.path.splitext(path)[1].lower()
    raw = open(path, encoding="utf-8").read()
    if ext == ".json":
        data = json.loads(raw)
        segs = data.get("segments") or []
        text = data.get("text") or " ".join(s.get("text", "") for s in segs)
        end = max((s.get("end", 0) for s in segs), default=0) or None
        return text.strip(), end
    if ext in (".srt", ".vtt"):
        stamps = re.findall(r"(\d+):(\d\d):(\d\d)[,.](\d+)", raw)
        end = None
        if stamps:
            h, m, s, ms = stamps[-1]
            end = int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 10 ** len(ms)
        keep = [l for l in raw.splitlines()
                if l.strip() and "-->" not in l and not l.strip().isdigit() and l.strip() != "WEBVTT"]
        return " ".join(keep).strip(), end
    return raw.strip(), None


def media_seconds(path):
    if not shutil.which("ffprobe"):
        return None
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                              "-of", "default=nw=1:nk=1", path],
                             capture_output=True, text=True, timeout=60).stdout.strip()
        return float(out) if out else None
    except (subprocess.SubprocessError, ValueError):
        return None


def transcribe(media, workdir):
    """Local transcription with whichever whisper is installed."""
    base = os.path.splitext(os.path.basename(media))[0]
    if shutil.which("mlx_whisper"):
        cmd = ["mlx_whisper", media, "--model", "mlx-community/whisper-large-v3-turbo",
               "--output-format", "json", "--output-dir", workdir]
    elif shutil.which("whisper"):
        cmd = ["whisper", media, "--model", "small", "--output_format", "json",
               "--output_dir", workdir]
    else:
        sys.exit("No local transcriber (mlx_whisper or whisper). Paste the transcript into a "
                 ".txt file and run: study.py script.txt said.txt --seconds <length>")
    subprocess.run(cmd, check=True, capture_output=True)
    return os.path.join(workdir, base + ".json")


def download(url, workdir):
    if not shutil.which("yt-dlp"):
        sys.exit("yt-dlp is not installed, so the post can't be downloaded. Save the video "
                 "and pass the file, or pass a transcript.")
    out = os.path.join(workdir, "post.%(ext)s")
    subprocess.run(["yt-dlp", "-q", "--no-warnings", "-o", out, url], check=True)
    for name in os.listdir(workdir):
        if name.startswith("post."):
            return os.path.join(workdir, name)
    sys.exit("The download produced no video.")


def said_from(source, workdir):
    if re.match(r"https?://", source):
        source = download(source, workdir)
    ext = os.path.splitext(source)[1].lower()
    if ext in MEDIA_EXT:
        seconds = media_seconds(source)
        text, end = read_transcript(transcribe(source, workdir))
        return text, seconds or end
    return read_transcript(source)


# ---------- comparing ----------

def numbers(text):
    text = re.sub(r"\b(" + "|".join(NUMBER_WORDS) + r")\b",
                  lambda m: NUMBER_WORDS[m.group(1).lower()], text, flags=re.I)
    return [n.rstrip(",.") for n in NUM_RE.findall(text)]


def compare(script, said, seconds=None):
    s_lines, t_lines = lines_of(script), lines_of(said)
    said_bag = set(content(said))
    script_bag = set(content(script))

    def coverage(line, bag):
        c = content(line)
        return (sum(1 for w in c if w in bag) / len(c)) if c else 1.0

    kept, cut = [], []
    for line in s_lines:
        (kept if coverage(line, said_bag) >= KEEP else cut).append(line)
    added = [line for line in t_lines if coverage(line, script_bag) < KEEP]

    n_script, n_said = len(words(script)), len(words(said))
    wpm = round(n_said / (seconds / 60)) if seconds else None
    s_nums, t_nums = numbers(script), numbers(said)
    return {
        "script_words": n_script,
        "said_words": n_said,
        "kept_share": round(n_said / n_script, 2) if n_script else None,
        "seconds": round(seconds, 1) if seconds else None,
        "edited_wpm": wpm,
        "lines_kept": kept,
        "lines_cut": cut,
        "lines_added": added,
        "numbers_scripted": s_nums,
        "numbers_said": t_nums,
        "numbers_changed": sorted(set(s_nums) ^ set(t_nums)),
        "said": said,
    }


def render(r, source, date):
    print("\nSCRIPT VS POSTED")
    print("=" * 72)
    print(f"  scripted   {r['script_words']} words")
    line = f"  said       {r['said_words']} words"
    if r["kept_share"] is not None:
        line += f"  ({r['kept_share']:.0%} of the script)"
    print(line)
    if r["seconds"]:
        print(f"  length     {r['seconds']}s  ·  {r['edited_wpm']} words a minute as edited")
    print("-" * 72)
    for title, key in (("CUT (scripted, not said)", "lines_cut"),
                       ("ADDED (said, not scripted)", "lines_added")):
        print(f"  {title}: {len(r[key])}")
        for l in r[key]:
            print(f"    - {l}")
    if r["numbers_changed"]:
        print(f"  NUMBERS  scripted {', '.join(r['numbers_scripted']) or '-'}"
              f"  ·  said {', '.join(r['numbers_said']) or '-'}")
    print("-" * 72)
    print("  For voice.md, \"Their words\" (newest first):")
    print(f"  | {date} | {source} | \"{r['said']}\" | English |")
    if r["edited_wpm"]:
        print("  For brand.json, if it differs from what is there:")
        print(f'  "reel": {{"wpm_edited": {r["edited_wpm"]}}}')
    print("  Then add what the cuts show to voice.md \"What the words show\".\n")


def main():
    ap = argparse.ArgumentParser(description="Compare a Reel script with what was posted.")
    ap.add_argument("script", help="the script file")
    ap.add_argument("said", help="transcript (.txt/.json/.srt/.vtt), video or audio file, or post URL")
    ap.add_argument("--seconds", type=float, help="length of the posted video, if not in the transcript")
    ap.add_argument("--source", default="", help="where it was posted, for the voice.md row")
    ap.add_argument("--date", default="YYYY-MM-DD", help="post date, for the voice.md row")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    script = open(args.script, encoding="utf-8").read()
    with tempfile.TemporaryDirectory() as work:
        said, seconds = said_from(args.said, work)
    r = compare(script, said, args.seconds or seconds)
    if args.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
    else:
        render(r, args.source or args.said, args.date)


if __name__ == "__main__":
    main()
