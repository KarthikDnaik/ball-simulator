# ball_simulator daily run

Goal: render N satisfying ball-simulation Shorts and schedule them on the **Ball_simulator** YouTube channel through Buffer.

## Setup
```bash
git clone --depth 1 https://github.com/KarthikDnaik/ball-simulator /home/claude/ball-simulator
pip install --break-system-packages -q skia-python numpy
```
ffmpeg must be on PATH.

## Render
```bash
cd /home/claude/ball-simulator
python3 engine/daily.py YYYY-MM-DD /home/claude/out 2    # date in Asia/Kolkata
```
Check `/home/claude/out/manifest.json`: every entry needs a `title` and no `error`. Re-run a failed index with
`python3 engine/bounce.py --seed <base+i> --mode <mode> --out ... --meta ...` (different seed if it fails again).
QA: for each video, ffprobe duration 15-35 s, 1080x1920; grab a mid frame and look at it.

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
  Normal slots (IST, +05:30): 14:00 -> v1, 19:00 -> v2. Skip a slot already in the past.
  Before scheduling, list the channel's sent posts from the last 48 h. A slot is allowed only if fewer than 2 posts were
  sent in the 24 h before it (count posts scheduled earlier today too). If a slot is blocked, move it to 10 minutes after
  the moment the older of those two posts turns 24 h old (same day if possible; otherwise save that video as a Buffer
  draft and say so in the summary). Never schedule two posts less than ~5 hours apart.
- metadata.youtube.type must be "short".
- create_post: mode `customScheduled`, schedulingType `automatic`, `dueAt` e.g. `2026-11-28T08:00:00+05:30`,
  text = manifest description, assets `[{video:{url}}]`,
  metadata.youtube = {type: "short", title: manifest title, categoryId: "24", privacy: "public", madeForKids: false, notifySubscribers: true}.
- Buffer free plan holds max 10 scheduled posts: check list_posts first; if the queue is full, schedule what fits and report.
