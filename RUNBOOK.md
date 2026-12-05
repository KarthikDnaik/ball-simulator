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
Since 2026-12-06 each day is one `evolve` (emoji merge-evolution in a neon flask) + one `stairs`
(character bounces down neon stairs playing 3 songs, "Guess all 3 songs"), rendered by `engine/viral.py`;
chains, songs, characters and titles rotate by day automatically. The classic modes stay in `engine/bounce.py`.
Check `/home/claude/out/manifest.json`: every entry needs a `title` and no `error`. Re-run a failed index with
`python3 engine/viral.py --seed <base+i+100> --mode <mode> --title-idx <same as before> --out ... --meta ...`
(classic modes: `engine/bounce.py`, same arguments).
QA: for each video, ffprobe duration 15-35 s, 1080x1920; grab a mid frame and look at it (emoji visible, nothing cut off).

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
- create_post: mode `customScheduled`, schedulingType `automatic`, `dueAt` e.g. `2026-11-28T08:00:00+05:30`,
  text = manifest description, assets `[{video:{url}}]`,
  metadata.youtube = {type: "short", title: manifest title, categoryId: "24", privacy: "public", madeForKids: false, notifySubscribers: true}.
- Buffer free plan holds max 10 scheduled posts: check list_posts first; if the queue is full, schedule what fits and report.
