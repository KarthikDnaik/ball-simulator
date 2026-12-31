# Formats: a different kind of marble video every day
Karthik, 27 Dec 2026: "don't stick to roller coaster, try different things each day but don't make it lame. Be aware of trends and what's going on
with the world, like what people are searching most now." The marble stays the hero (marbles are what this channel gets views for). Everything else changes.

## Every night, before choosing
1. **Look at what people are searching and watching right now** (WebSearch / WebFetch, about 6 calls): Google Trends daily list, YouTube trending and Shorts
   trends of the week, today's and the next 3 days' events (holidays, sport finals, film/series/game releases, memes). vidIQ has no credits until 6 Jan 2027: don't call it.
2. Write 3 ideas that join ONE of those topics to a marble. Throw away any idea a stranger could not name within one second with the sound off.
3. Pick the format in `engine/trend_calendar.json` for today unless the search shows something clearly bigger; then change the entry and say why in it.
4. Never the same format on two days running, and never the same song within 3 days. Read `data/history.json` (`fmt`, `songs`).

## Quality bar (what "not lame" means)
Learned from his reference of 27 Dec (a snow rally whose graphics upgrade step by step):
- Best-looking frame in the first second, then the problem or ugly start. Never open on a slow build-up.
- Something visibly NEW about every 2.5 s, and it lands exactly on a marble hit. Big short title + progress bar/counter/rank that climbs, so there is a reason to stay.
- A tension line in the middle, a before/after or payoff near the end, then a seamless loop into frame 0. No end card.
- One question that is easy to answer in a comment (a year, a country, a colour, who is SUS). He likes characters everywhere with something suspicious.
- Straight chase or front camera, never sideways. Low warm light or night glow, reflections, motion blur, real CC0/CC-BY models, colour grade.
- A note sounds ONLY when a marble hits something; the sync gate must print PASS. Public-domain melodies only. No film/game characters, logos or music.
- Look at one test frame per scene part BEFORE the full render, and at a contact sheet of the finished file. If it looks cheap, fix it; do not post it.

## Formats
| id | what it is | code | used |
|---|---|---|---|
| glassrun | two glass marbles race a brass track through a themed village | engine/glassrun.py | 23-27 Dec. Rest it: at most once a week |
| upgrade | one marble hops over keys on a lake, graphics jump 1980 -> 2027, sound upgrades too | engine/eras.py, eras_av.py | 28 Dec |
| worldclock | same lake and keys at night, every key is a COUNTRY FLAG in the order midnight reaches it | engine/worldclock.py (uses eras.py) | built 31 Dec |
| flagrace | 8 marbles painted as country flags race down a real physics course, last one out each lap, live ranking | new | not built yet |
| balldrop | giant glass marble as the New Year ball: 10..1, each number is a hit that lights a floor of a tower, 2027 bursts | new | next New Year |
| petrun | cute animals (dog, cat, penguin... own CC-BY models) push/ride the marble through a tiny house, each obstacle a note | new | planned 2 Jan |
| shrink | the marble gets 2x smaller at each hit: city -> street -> table -> ant -> atoms (or bigger: atom -> planet) | build on eras.py | planned 3 Jan |

### worldclock, ready to build
Keys = flag panels (public-domain flag images, e.g. github.com/hampusborgos/country-flags png), about 24 hits, order of midnight: Kiribati, New Zealand, Fiji, Australia (Sydney),
Japan, South Korea, China, Philippines, Indonesia, Thailand, Bangladesh, Nepal, India, Pakistan, UAE, Kenya, Turkey, Egypt, South Africa, Germany, France, UK, Brazil, USA. CHECK the UTC offsets
(summer time!) before rendering, one wrong country ruins it. HUD: country name + clock "00:00", a bar of 24 hours. A firework in the flag's colours over each country.
Song: The Blue Danube (Strauss, 1866, public domain; the New Year concert waltz). Question: "WHERE ARE YOU WATCHING FROM?"

### How eras.py is made (copy it for a new format)
`build` makes the scene once, `pos(t)` is the real parabola between hits, `look(era)` swaps every material, `fx()` writes sparks/fireworks per frame, `eras_av.py` makes sound, HUD and final file.
Everything repeats every L units, so the loop has no cut. Poly Haven (CC0 models, textures, skies) and GitHub are reachable from the shell; new Sketchfab downloads need a token, the ones in
engine/assets/themes are enough. Emission above ~4 goes white under AgX: keep glowing things at 2-4.
Render about 2 h on 2 cores; keep `render` resumable.
If a new format is not good enough by 10:00 IST, post the glassrun world that was used longest ago instead of missing the day.
