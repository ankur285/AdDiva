# Decisions

Key product and technical calls, with the reasoning.

## 2026-08: Terminal-first before any UI
Built the pipeline as standalone CLI stages that save every intermediate file to `outputs/`. Ad quality lives in the prompts, so I wanted to judge brief and script quality on real sites before spending time on a front end. Each stage can be re-run alone, so iterating on a prompt never re-pays for earlier stages.

## 2026-08: Archetypes as few-shot examples, not templates
The script prompt teaches five UGC archetypes, each with the psychological reason it works ("opening with doubt makes the endorsement feel earned"). The model picks the three that fit the brand and adapts the mechanism, not the wording. Fill-in templates read like ads; this reads more like people.

## 2026-08: Avatar selection by keyword match, not an LLM
Choosing an avatar from a small curated list is a lookup problem. Tag matching is free, instant and predictable, and better tags improve it.

## 2026-12: Video off in the public demo
HeyGen cost money every month even with no users, so I disabled the key. Rather than remove the feature, it sits behind `VIDEO_ENABLED`. The API refuses video requests with a clear message, and the UI explains why the button is disabled. One env var brings it back.

## 2026-12: Static examples + capped live runs
Two ways to try it: six bundled example runs (static JSON, free, load even while the API sleeps) and live runs on the owner's keys, capped at 1 per visitor and 10 per day in total. Examples carry the demo for most visitors; the cap means a shared link can cost at most about 10 runs a day.

## 2026-12: Render, same setup as Sift
Next.js as a static export on Render's free static hosting, FastAPI as a free Render web service. No server-side rendering is needed, so static hosting is free and fast. The trade-off is the free API's cold start (up to a minute); the page pings the API on load and says so when it's waking up.

## 2026-12: In-memory jobs and caps
No database. Jobs and counters reset on restart, which is acceptable for a demo with a daily cap. If this ever needed real users, the first upgrade would be Redis or SQLite for jobs and limits.

## 2026-12: Video back on, behind a hard cap
The talking-head video is the most impressive part of the demo, so I turned it back on for the public site. Video is the costliest step, so it has its own cap: 1 per visitor and 3 per day in total. That puts a fixed ceiling on monthly HeyGen spend however far a link spreads. `VIDEO_ENABLED=false` switches it off again without a code change.

## 2026-12: Failed runs don't cost the visitor, and errors say whose fault it is
The first live test failed because the Anthropic account was out of credit. The visitor saw "some sites block automated reading" and lost their one run for the day. Now a failed run is refunded, and the message depends on the stage: a scrape failure points at the site, and anything after that says the problem is on our side. Showing a recruiter "your URL is the problem" when it was our billing would undercut the whole demo.

## 2026-12: Dark landing page built around a product mockup
Reworked the UI after looking at how AI ad tools present themselves: dark theme, one centred headline, and a mockup window instead of a "How it works" grid. Five chips (one per script format) switch the mockup between real example runs: steps on the left, a 9:16 preview on the right. It shows the product instead of describing it. Kept it MVP-sized: no extra sections, our own colours and copy. Where no rendered video exists, the phone plays the script as captions and is labelled "Script preview" so it never passes for a real ad.

## 2026-12: More avatars, matched by gender and whole words
Four avatars took the cast to seven, and the matcher still runs without an LLM. Two fixes made it trustworthy. First, tags match whole words only, so "app" no longer matches "apparel". Second, if the brief names the audience's gender ("Indian men aged 18–30"), only avatars of that gender are considered. I also ask HeyGen to fill the 9:16 frame (`fit: cover`); left to choose, it letterboxed landscape looks into a thin strip. One demo video (Nothing) uses a manual override to show the expert avatar. The matcher would pick the gadget avatar for that brand, and I left that honest rather than adding a special case.
