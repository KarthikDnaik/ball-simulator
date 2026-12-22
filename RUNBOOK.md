# ball_simulator daily run

Goal: render N satisfying ball-simulation Shorts and schedule them on the **Ball_simulator** YouTube channel through Buffer.

## Setup
```bash
git clone --depth 1 https://github.com/KarthikDnaik/ball-simulator /home/claude/ball-simulator
pip install --break-system-packages -q skia-python numpy pillow
pip install --break-system-packages -q bpy==5.3.0      # Blender as a Python module (~430 MB, needs Python 3.13)
pip install --break-system-packages -q librosa opencv-python-headless demucs   # beat detection + beat-only stems (drums+bass) for the NCS songs
```
ffmpeg must be on PATH.

## Render
Since 9 Dec 2026 BOTH daily slots are `marble` (3D marble music machine, "Guess all songs", Blender/Cycles in
`engine/marble.py`, rendered one after the other). Karthik: marble only, nothing else.
THEMED WALLS (since 21 Dec, Karthik's 2nd reference = BK3D themed wall; "uniqueness makes all the difference",
"use real models from websites"): every video gets a theme that fits its song (engine/themes.json: dragon, royal,
horror, space, samurai, ocean, egypt, jungle): wall colour, block colours, marble core, floating particles, real 3D
props from Sketchfab (CC0/CC-BY) and public-domain paintings (Art Institute of Chicago) in black frames, all cached in
engine/assets/themes/<theme>/ with credits.json (download more with engine/assets_fetch.py; needs a Sketchfab token in
~/.sketchfab_token, never commit it). Credits for the props used go into the description automatically: keep them.
No theme repeats within the last 3 posts, v1 and v2 always differ.
Themed renders are heavier (~18 s/frame here, maybe ~35 s/frame in the scheduled box): the task now starts at 00:07 IST.
Render v1 first and schedule it as soon as it is ready; if v2 cannot be ready by ~13:45 IST, post v2 when it is done
(same day) rather than skipping it.

MUSIC (since 21 Dec, Karthik: "trending songs in every video, fair and square, no copyright excuses"):
every video uses a real popular NoCopyrightSounds song (Cradles, Royalty, On & On, Mortals, Fearless, Heroes Tonight,
the Funk/phonk remixes...) picked by `engine/ncs.py` from ncs.io (most-played first, phonk/trap weighted up, no repeats
for ~20 videos, never the same song for v1 and v2). The marble lands on the song's beats (librosa). NCS is free for
YouTube incl. monetised videos ONLY WITH THE CREDIT BLOCK in the description: meta.json's description already has it,
post it UNCHANGED. Never commit the mp3/wav files to the public repo. If the log says "NCS FAILED, synth music used",
say so in the report.
Since 20 Dec the marble videos use `engine/wall.py` (Karthik: "perform exactly like" the Satisfy3DVerse reference):
white wall, glossy striped marble on harp rails, instruments (speaker/drum/cube/handpan) pinned to the wall that wobble and
flash on each hit, 3D hand-lettered text ("Guess all songs", PHONK, @Ball_simulator, Like & Follow, subscribe), 2 songs
per video in a phonk arrangement with sleigh bells (jingle-bells trend), 720x1280 Cycles 12 spp + motion blur, upscaled
to 1080x1920, seamless loop. ~7.5 s/frame, ~516 frames = ~65-75 min PER VIDEO on 2 CPUs; the task starts at 04:07 IST.
marble.py is the old engine, kept only for reference. Render in background chunks (`wall.py render --start A --end B` is resumable) and poll;
never lower the quality to save time - if v1 is late, post it at the first allowed time after 11:00.

### Learn from the numbers first (every run)
1. Buffer `list_posts` for channel Ball_simulator, status sent, last 21 days, `includeMetrics: true`. Write
   `[{post_id, views, likes, sent_at}]` to /tmp/metrics.json and run `python3 engine/learn.py update /tmp/metrics.json`.
2. `engine/daily.py` calls `learn.py pick` itself. Songs: 36 public-domain melodies, and a song never returns until ~12 other
   videos have gone out (Karthik: don't use the same music every time); 2 songs per video; in December the first song is a Christmas song.
   Instrument families and title template come from what got the most views (70% best, 30% something new). The choice is saved in the output folder as learned_plan.json.
3. After each Buffer post is created: `python3 engine/learn.py add YYYY-MM-DD 11:00|14:00 <post_id> <vN.json>`.
4. Commit `data/history.json` to main and push. Put `python3 engine/learn.py report` output in the summary to Karthik.
Retention is not available through Buffer; views and likes/views are the signals.
Shell commands time out after 10 min, so run it in the background and poll:
```bash
cd /home/claude/ball-simulator
nohup python3 engine/daily.py YYYY-MM-DD /home/claude/out 2 > /home/claude/out.log 2>&1 &   # date in Asia/Kolkata
# poll every ~9 min:  ls /home/claude/out/work*/frames | wc -l ; ls /home/claude/out/manifest.json
```
The marble frames are resumable: if the process dies, rerun
`python3 engine/wall.py render --work /home/claude/out/workN` then
`python3 engine/wall.py final --work /home/claude/out/workN --out /home/claude/out/vN.mp4 --meta /home/claude/out/vN.json --title-idx <idx>`
and patch manifest.json from vN.json. If a marble video is not ready ~10 min before its slot, schedule it at the first allowed
time after it is ready (same limit rules).
Check `/home/claude/out/manifest.json`: every entry needs a `title` and no `error`. Re-run a failed evolve with
`python3 engine/viral.py --seed <base+i+100> --mode evolve --title-idx <title_idx from manifest> --out ... --meta ...`
(classic modes: `engine/bounce.py`, same arguments; 2D guess-the-song: `--mode stairs`).
QA: for each video, ffprobe duration 15-35 s, 1080x1920; grab a mid frame and look at it (nothing cut off).
Host step: `git clean` must not delete /home/claude/out (it is outside the repo, fine).

## Already done?
Before rendering, list today's Ball_simulator posts in Buffer. If both of today's slots (11:00 and 14:00) already have a
scheduled or sent post (Claude sometimes prepares a day in advance), do nothing else: no render, no push to `media`.
If only one slot is taken, render and post just the other one, and add its file to the `media` branch with a normal
commit on top (never force-push the branch that day, so the earlier file stays online).

## Host (public raw URLs)
Videos go on an orphan branch `media` that is force-pushed each day (keeps the repo small):
```bash
cd /home/claude/ball-simulator
git checkout --orphan media-new && git rm -rq --cached . 2>/dev/null; git clean -fdq -e engine
mkdir -p media/YYYY-MM-DD && cp /home/claude/out/v*.mp4 media/YYYY-MM-DD/
git add media && git commit -qm "media YYYY-MM-DD"
git -c push.negotiate=true push -f origin media-new:media
```
URL of each video: `https://raw.githubusercontent.com/KarthikDnaik/ball-simulator/media/media/YYYY-MM-DD/vN.mp4`
Verify one with `curl -sIL <url> | grep -i -E "^HTTP|content-length"` (expect 200).

## Schedule in Buffer
- Organization id `6b056e5720c50a222653dd91`; channel **Ball_simulator** id `6b0942f78541f09ecbbecb42`
  (re-check with list_channels; NEVER post to Nuke In Action).
- Buffer allows only 2 YouTube posts per channel in any rolling 24 hours (it counts sent posts, not calendar days).
  Normal slots (IST, +05:30): 11:00 -> v1, 14:00 -> v2. Skip a slot already in the past.
  First list the channel's posts (scheduled + sent) for the last 48 h. If a post is already scheduled in today's slot, don't add another.
  A slot is allowed only if fewer than 2 posts were sent in the 24 h before it. If blocked, use the first allowed time:
  2 minutes after the older of those two posts' sentAt + 24 h. If that pushes a slot more than 2 h late, post only v1 today
  (save v2 as a Buffer draft) so the next day starts clean at 11:00 / 14:00.
- 15 Dec 2026: Buffer refused v1 at 11:03 and again at 11:15 IST ("daily posting limit for this channel") although only one
  post had been sent in the 24 h before; it went out at 14:05 IST, 24 h + 5 min after the newest of yesterday's two posts.
  Cause unknown (on 9 Dec a post 2 min after the rule's limit worked). If a post errors with this message, reschedule it
  rather than retrying every few minutes, and check it went out.
- 16 Dec 2026: with v1 scheduled, create_post for v2 was refused: "already scheduled the maximum number of posts YouTube
  allows in a day (1)". So Buffer's cap was 1 per day, not 2; a rolling 24 h window of 1 also fits the 15 Dec refusals.
  v1 was moved to 24 h + 5 min after the previous post, v2 saved as a draft. (upload_asset failed for lack of permission;
  create_post with the video url still worked.)
- 17 Dec 2026: same refusal ("maximum ... in a day (1)") for v2 at 15:30 with v1 scheduled for 14:15 (24 h + 5 min after the
  16 Dec post); v2 saved as a draft. The unposted drafts' files (15, 16, 17 Dec v2) were kept on the `media` branch.
- 18 Dec 2026: v1 scheduled straight at 14:20 (24 h + 5 min after the 17 Dec post), v2 saved as a draft without trying
  (cap 1/24 h). media branch rebuilt keeping the draft files (15-17 Dec v2) + 18 Dec v1/v2.
- 21 Dec 2026: no posts on 19/20 Dec, so v1 went at 11:00 normally; v2 at 14:00 refused again ("maximum ... in a day (1)"),
  saved as a draft. wall.py renders were slower than estimated: ~15 s/frame, v1 451 frames (~115 min), v2 591 frames (~150 min).
- 22 Dec 2026: v1 scheduled at 11:06 (24 h + 6 min after the 21 Dec post); v2 at 14:00 refused again ("maximum ... in a day (1)"),
  saved as a draft. The 21 Dec straight-front camera cut the right-side lettering off; fixed in wall.py (lens 46, camera x = 0.15*marble x).
  A container restart mid-render lost no frames: just rerun `wall.py render` + `final`.
- create_post: mode `customScheduled`, schedulingType `automatic`, `dueAt` e.g. `2026-11-28T08:00:00+05:30`,
  text = manifest description, assets `[{video:{url}}]`,
  metadata.youtube = {type: "short", title: manifest title, categoryId: "24", privacy: "public", madeForKids: false, notifySubscribers: true}.
- Buffer free plan holds max 10 scheduled posts: check list_posts first; if the queue is full, schedule what fits and report.
