---
name: snoozey-reels
description: >-
  Write a Reel from a raw idea: three scored hooks, the spoken script, the
  on-screen text, a shot for every beat (face, screen or hands) and a timed beat
  sheet, in the active brand's voice. Use whenever the user wants a Reel, a
  short video script, a hook, a voiceover, "make a reel about X", "what do I say
  in this video", or is about to record without a first line. Also use it
  when the user shares a Reel they posted ("I made the video", a reel link) to
  compare it with the script and learn their real voice and pace.
---

# Reels

> Works on its own with `snoozey-brand-setup`, which is bundled in this repo. It also names `snoozey-captions`, `snoozey-de-slop` as optional next steps. Each is a separate install; if one is missing, skip that step and say so in the hand-back.

Most Reels lose the viewer before the point arrives, because the first two
seconds were spent on a greeting, a setup or a logo. This turns one idea into
a Reel that opens on the viewer's problem and earns the rest.

Three tools in this folder, all run locally:

```bash
python3 ~/.claude/skills/snoozey-reels/hookscore.py hooks.txt              # rank hook options, one per line
python3 ~/.claude/skills/snoozey-reels/hookscore.py --hook "one line"      # score one
python3 ~/.claude/skills/snoozey-reels/beats.py script.txt --target 30     # timed beat sheet at the brand's edited pace
python3 ~/.claude/skills/snoozey-reels/study.py script.txt <transcript|video|url>   # after posting: what was kept, cut, how fast
```

`beats.py` reads the active brand's `brand.json`:
`"reel": {"wpm_raw": 170, "wpm_edited": 230, "max_seconds": 90}`. An edited
Reel runs faster than the person talks, because jump cuts take out every
pause, so it times at `wpm_edited`. Pass `--raw` for a Loom or an unedited
take. Without the block it uses 165 wpm and a 90-second cap.

## Before you write

**Research first.** If the brand folder has a `research/` folder, read the newest entries of `research/trends.md` (what people asked and argued about in the last 30 days on Reddit, YouTube and Hacker News) and `research/learnings.md` (which posts got replies this week), plus `facts.md` for what may be said about the person. Use them for angles, hooks and questions, never as facts about the brand, and never quote the people in them.

1. Load the brand: `python3 ~/.claude/skills/snoozey-brand-setup/brand.py path`, then read
   `brand.md`, `proof.md` and `voice.md` there (their own words outrank any
   description of the voice; never reuse a line from "Rejected wording"). If `swipe.md` exists, read it: it is the
   brand's own evidence of which formulas are working now, and it outranks the
   defaults here. No brand: run `/snoozey-brand-setup` first.
2. Read `hooks.json`: 26 formulas, each with a template, an example, the
   on-screen version, what it is best for and the trap.
3. If `brand.json` lists more apps in `"platforms"`, read
   `~/.claude/skills/snoozey-brand-setup/apps.md` and the guide in `apps/` for each video app it
   lists. One master serves Instagram, TikTok and YouTube Shorts: no song
   baked in, the search phrase said out loud in the first seconds, and the
   sound named per app.
4. Get the one true specific thing. A Reel needs a number, a scene or a
   consequence. If the idea has none, ask once: what happened, to whom, what it
   cost or returned. If the number is not in `proof.md`, it does not go in.

## The shape

```
0:00-0:02   HOOK      the viewer's problem or its cost. Spoken line and
                      on-screen line, written separately. Motion in frame one.
0:02-0:07   STAKE     why it matters to this viewer. One line.
0:07-...    BODY      one idea per beat, and the picture changes every beat.
last 3s     PAYOFF    what the hook promised, then the single ask.
last line   LOOP      echo a word from the hook so the replay lands clean.
```

15 to 60 seconds is the working range; a list or a story can run to 90.
Never past 90 seconds, or the brand's `max_seconds`: longer is a series, so
say so and split it. Under 7 seconds only inflates loops.

## Shots

Every beat gets a shot, because the brand works in a mix and the edit has to
be planned before the take:

- **FACE** - to camera. Opinions, stories, the hook when it is a claim.
- **SCREEN** - a screen recording of the actual work: the site, the pipeline,
  the CRM, the terminal. The strongest proof there is, because it is not a
  claim. Blur client data.
- **HANDS** - phone, notebook, whiteboard. A cheap change of picture.

A run of three FACE beats in a row is where people leave; cut to SCREEN.

## The loop

1. **Three hooks, three different formulas** that genuinely fit. Each opens on
   the viewer's problem, the cost of it, or a result from `proof.md`. Spoken
   line plus on-screen line.
2. **Score them** with `hookscore.py`. Show the ranking. Top score under 50
   means there is no hook yet; get a better fact, not better wording.
3. **Write the script** on the winner. The brand's spoken voice: contractions,
   short lines, nothing that needs rehearsing. **Write the version they'll
   keep, not one they'll cut on camera.** If `voice.md` "What the words show"
   says how much of past scripts was said (say 77%), write to that length
   for the target, and leave out the kinds of lines they cut (side stories,
   lists of examples, setup). Past results beat hypotheticals: "what I did"
   over "what I would do".
4. **Time it** with `python3 ~/.claude/skills/snoozey-reels/beats.py --target {seconds}` and fix every flag: hook past
   3 seconds, a beat over 4 seconds, a run with nothing concrete, no loop,
   past the length cap, a number too exact to say.
5. **Polish and check** with `/snoozey-de-slop`, then
   `python3 ~/.claude/skills/snoozey-brand-setup/brand.py check script.txt`, then
   `python3 ~/.claude/skills/snoozey-de-slop/facts.py script.txt`. All three must pass: no CHANGED, OUT or
   UNTRACED fact reaches the person.
6. **Hand it back** (below). Nothing is posted by this skill.
7. **On "yes"**, append to `log.md` in the brand folder: date, formula id and
   name, the first line, the pillar.

## After it's posted

When the person shares the posted Reel (a link, the file or a transcript),
study it before writing the next one:

1. Run `study.py script.txt <transcript|video|url> --date <post date> --source <link>`.
   It transcribes locally when it can, then shows the lines cut and added,
   the numbers that changed, how much of the script was said, and the
   edited pace.
2. Look at the frames too, as one contact sheet, never single shots:
   `ffmpeg -i reel.mp4 -vf "fps=1/2.5,scale=270:-1,tile=8x4" -frames:v 1 sheet.jpg`.
   Note the framing, cards, caption style and cuts.
3. Write it down in the brand folder: the transcript under "Their words" in
   `voice.md`, what the cuts show under "What the words show" (with the
   share of the script that was said), `wpm_edited` in `brand.json` when it
   moved, the look in `brand.md` "How it looks", and the post in `log.md`.
4. Tell the person in plain words what changed and what the next script
   will do differently.

## On-screen text

- Six words or fewer per card, up at frame one for the hook.
- Inside the safe zone on 1080x1920: nothing above y=230 or below y=1440, and
  the right 230px clear. The caption, action rail and audio strip cover the rest.
- Burn in captions for the body. Most people start muted.
- This safe zone fits Instagram, TikTok and YouTube Shorts. Check the preview in each app
  before it is scheduled.

## Numbers

Say it round, show it exact. Spoken: "$12,000". On the card: "$11,870".
Nobody can say 25,893 naturally, and the exact figure on screen is the
proof. `beats.py` flags any spoken number with more than two significant
figures. Add a local-currency conversion to the card when the audience
thinks in another currency.

## Rules

- One idea per Reel. Two ideas is two Reels; say so.
- Numbers beat adjectives, and only numbers from `proof.md`. Missing one: leave
  `{{your number}}` and flag it.
- Cut the intro. No greeting, no name, no "in this video".
- One ask at the end: comment the brand's keyword, save, or follow.
- Problem first. Never announce what the brand does ("I build websites");
  show the problem, then the fix.

## Hand back

The script in a block with a shot on every line, the on-screen cards as a
list with timings, then:

```
reel · ready to shoot
  hook        #5 Time Collapse · 86 strong
  length      28.4s · 9 beats · 230 wpm edited
  shots       4 face · 4 screen · 1 hands
  checks      polish pass · brand check pass · 8 facts traced
  sound       ig: own voice · tt: own voice · yt: own voice    (per app on)
  publish     ig: Automatic · tt: Automatic · yt: By hand      (per app on)
  next        /snoozey-captions

Say "yes" to log it, or tell me what to change.
```
