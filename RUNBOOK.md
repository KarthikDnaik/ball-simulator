# ball_simulator daily run

Goal: render N satisfying ball-simulation Shorts and schedule them on the **Ball_simulator** YouTube channel through Buffer.

## Posting route since 31 Dec 2026: Windsor.ai, not Buffer (this beats every Buffer instruction below)
Buffer's Free plan refuses automatic YouTube posts since 29 Dec. Post with Windsor.ai `execute_action`: connector youtube, action upload_video,
account **304723** (Ball_simulator, channel UC-rsFHIoQxjABhaHOrXKS9Q). NEVER account 171547 (Karthik's other channel).
params: video_url = raw github url (max 100 MB), title, description (all licence credits), made_for_kids false, category_id "24",
privacy_status "private", publish_at = the day at 11:12 IST, e.g. 2027-01-02T11:12:00+05:30 (YouTube then makes it public by itself).
Karthik, 31 Dec: same metadata and time as the 500k Short. That is JINGLE BELLS: title "JINGLE BELLS Marble Music" (NAME IN CAPITALS + Marble Music,
no emoji, no hashtags), 11:12 IST, first line says what the marble does and plays, then "Did you recognise the song? Comment below! New marble music every day, subscribe!",
credits, hashtags #marblerun #marblemusic #satisfying ... #simulation #shorts.
One upload per day. Before uploading look in data/history.json for that date, so nothing goes up twice. A repeated call uploads a second copy: never retry blindly.
**Windsor's free plan allows 1 YouTube upload a day; the count resets at 13:30 IST (midnight Pacific).** Found 1 Jan 2027. So a night run that starts at 00:37 IST cannot upload if anything went up
after 13:30 the afternoon before. Work one day ahead: build tomorrow's video at night, upload it after 13:30 IST with publish_at the next day 11:12 (if refused, use send_later for 13:40 IST).
**SOLVED 2 Jan 2027: the limit is per Windsor TEAM, so Karthik's history channel (171547, Nuke In Action) and Ball_simulator share ONE upload a day.** The reset at 13:30 IST is real: on 1 Jan the history channel
took the slot at 13:35, so our try at 13:49 was refused, and so were all others until the next 13:30. Always call get_action_history WITHOUT the account filter: if any upload_video succeeded since the last 13:30 IST, do not try at all.
Do not take the slot from the other channel's scheduled upload unless Karthik has said that ball_simulator gets it (write his decision here). Every video without a slot waits in data/pending_upload*.json.
DECISION for 2 Jan 2027 (Karthik, 12:34 IST, main chat): the 13:30 slot of 2 Jan goes to Ball_simulator, CAT DANCE, public at 13:45 IST. The main chat uploads it; no other run should.
3 Jan: TWINKLE (data/pending_upload_2027-01-03.json) is uploaded by Karthik by hand, or by the night run's follow-up at 13:36 IST on 3 Jan if the slot is free. Other runs: leave it alone.
Scheduled/private videos do not show in get_data;
use `get_action_history` (connector youtube, no account filter) to see whether an upload went through.
Every `data/pending_upload*.json` is a finished, hosted video (its date counts as BUILT: do not build that day again) that still has to be uploaded: FIRST check the channel and history.json for it, then upload it with exactly those params, add its `history` entry with the
video_id and delete the file. Never force-push `media` while that file exists unless you keep its video on the branch.
Views: Windsor get_data, connector youtube, accounts ["304723"], fields channel_id, video, video_title, published_at, views, likes, average_view_percentage.
Its shared YouTube quota can run out; it resets at 13:30 IST (midnight Pacific). If the upload is refused for quota, leave the hosted file and tell Karthik.

## Read FORMATS.md first (27 Dec)
Each day is a DIFFERENT kind of marble video, chosen after a search of what is trending that night. `engine/daily.py` only renders the `glassrun` format;
for any other format in today's calendar entry run (or build) that format's own engine and write the same v1.mp4 + v1.json. Everything below about hosting, sync gate and Buffer applies to all formats.

## Setup
```bash
git clone --depth 1 https://github.com/KarthikDnaik/ball-simulator /home/claude/ball-simulator
pip install --break-system-packages -q skia-python numpy pillow
pip install --break-system-packages -q bpy==5.3.0      # Blender as a Python module (~430 MB, needs Python 3.13)
pip install --break-system-packages -q librosa opencv-python-headless demucs   # beat detection + beat-only stems (drums+bass) for the NCS songs
```
ffmpeg must be on PATH.

## Render
**Since 23 Dec 2026 the daily video is the glass marble run, `engine/glassrun.py`** (Karthik, 22 Dec: "I want output like the video
I sent"). Two glass marbles race a brass track on two lanes through a snowy, lit Christmas village at night: chase camera,
sprung glass bars they bounce on, chrome rails for held notes, clock gate, big tree, light tunnel, train, aurora. Real Sketchfab models
(CC-BY, engine/assets/themes/xmas, credits go into the description automatically: keep them).
- **Worlds and trends** (Karthik, 23 Dec: "understand the current trend ... make videos which are relatable"): `engine/glassrun_worlds.py` has storm
  (doomsday city), desert (two-moon dune planet), newyear (2027 skyline + fireworks on the beat); xmas is the village in glassrun.py. Which world and
  song each day gets is in `engine/trend_calendar.json`; days without an entry use the evergreen lists. When a daily run finds fewer than 3 days of entries
  left, web-search what is trending (film releases, holidays, sport, memes), and add entries using the existing worlds. Mood only: never film
  characters, logos, footage or film music, and never a title that pretends to be official.
- Test any world with `glassrun.py build --world W --song S --work X`, then render single frames before a full run.
- Right marble = melody, left marble = accompaniment. EVERY sound is an impact. Songs are public domain (`SONGS` in glassrun.py); daily.py
  picks the one used longest ago. The track is a closed loop, exactly 20.0 s / 600 frames, so the Short loops with no cut.
- ONE video per day (Buffer's cap is 1 post per 24 h): run daily.py with count 1.
- ~14 s/frame at 810x1440 on 2 CPUs (~2.5 h); the scheduled box can be up to 2x slower. Never lower the quality to save time.
- **Sync gate**: `glassrun.py final` measures the finished file (a sound at every impact, no stray sound, worst offset < 34 ms) and daily.py
  returns an error if it fails. Never post a video that prints FAIL. Re-check any file with `glassrun.py check --work W --video F`.
- Look at frames 0, 60, 105, 250, 400, 550 before posting: nothing may cut through the camera, both marbles in frame.
- A new `--seed` changes the village layout. Adding a song: one line in `SONGS` (melody beats must fill the bars; get_song asserts it).
The older engines (wall.py, marble.py, mosaic.py, bounce.py, viral.py, ncs.py) are kept only for reference. Do not use them.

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
nohup python3 engine/daily.py YYYY-MM-DD /home/claude/out 1 > /home/claude/out.log 2>&1 &   # date in Asia/Kolkata
# poll every ~9 min:  ls /home/claude/out/work*/frames | wc -l ; ls /home/claude/out/manifest.json
```
The marble frames are resumable: if the process dies, rerun
`python3 engine/glassrun.py render --work /home/claude/out/workN` then
`python3 engine/glassrun.py final --work /home/claude/out/workN --out /home/claude/out/vN.mp4 --meta /home/claude/out/vN.json --title-idx <idx>`
and patch manifest.json from vN.json. If a marble video is not ready ~10 min before its slot, schedule it at the first allowed
time after it is ready (same limit rules).
Check `/home/claude/out/manifest.json`: every entry needs a `title` and no `error`. Re-run a failed evolve with
`python3 engine/viral.py --seed <base+i+100> --mode evolve --title-idx <title_idx from manifest> --out ... --meta ...`
(classic modes: `engine/bounce.py`, same arguments; 2D guess-the-song: `--mode stairs`).
QA: for each video, ffprobe duration 15-35 s, 1080x1920; grab a mid frame and look at it (nothing cut off).
Host step: `git clean` must not delete /home/claude/out (it is outside the repo, fine).

## Already done?
Before rendering, list today's Ball_simulator posts in Buffer. If today already has one
scheduled or sent post (Claude sometimes prepares a day in advance), do nothing else: no render, no push to `media`.
One post a day is the target while Buffer's cap is 1 per 24 h: never add a second one, and never force-push `media` on a day
whose post is still only scheduled (its file must stay online until it is sent).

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
- SINCE 27 DEC: posting is automatic, one post per day, due 14:00 IST or 24 h + 6 min after the previous sent post, whichever is later. Never leave the day's video as a draft waiting for Karthik. (Older 2-per-day notes follow.)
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
- 23 Dec 2026: first glass marble run (Jingle Bells) made ahead of time and scheduled for 11:12 IST. Render took ~2.6 h (15.5 s/frame).
- create_post: mode `customScheduled`, schedulingType `automatic`, `dueAt` e.g. `2026-11-28T08:00:00+05:30`,
  text = manifest description, assets `[{video:{id}}]` (since 23 Dec 2026 Buffer wants an asset id: first `upload_asset` with organizationId and url = the raw github url, wait for status ready, then use its id),
  metadata.youtube = {type: "short", title: manifest title, categoryId: "24", privacy: "public", madeForKids: false, notifySubscribers: true}.
- Buffer free plan holds max 10 scheduled posts: check list_posts first; if the queue is full, schedule what fits and report.

## Trend videos: recognisable in one second (Karthik, 23 Dec)
He rejected the first doomsday video: "it's a normal video, not able to recognise what is there regarding doomsday ... the song doesn't even make sense". Before rendering, look at frame 0 and ask: would a stranger name the theme with the sound off? Use a big readable word on a sign, real famous landmarks, and a story that builds (countdown, growing asteroid). The song must mean something for the theme. Still no film characters, logos or film music.
The `storm` world is now that doomsday video and only plays Ride of the Valkyries (meteors are timed to its long notes). Karthik, 23 Dec night: "add characters everywhere with some sus so we can attract comments": every trend video needs original characters, a suspicious detail and one question viewers can answer in a comment (who is SUS, how many ducks: 5). Sketchfab is full of fan copies of film and game characters marked CC-BY: read the model description and skip them.

The desert world has no story, sign or cast yet: do not use it until it is rebuilt like storm, xmas and newyear (27 Dec).
