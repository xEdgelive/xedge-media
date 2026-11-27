# xedge-media

Public images and videos for xEdge's social posts. Buffer only accepts media by public link, so every card and video a post uses is saved here and linked from its raw GitHub address. Nothing here is a post on its own. The Monday routine schedules its posts in Buffer, where xEdge's founder checks them before they go out, and he approves the Friday drafts himself.

## What's here

- `cards/YYYY-MM-DD/` holds the cards made on that date, such as `margin-watch-feed.jpg` (1080×1350, for the Instagram feed and X) and `margin-watch-story.jpg` (1080×1920, for Instagram Stories). Since 27 Nov 2026 a week's carousel can also have `<name>.pdf`: the same slides as one PDF, for LinkedIn, which shows a PDF posted as a document as a swipeable carousel.
- `tools/render_margin_watch.py` makes the Margin Watch cards from a JSON file of figures. It refuses to render if a figure fails its sanity checks (margins between 2% and 15%, at least 10 bookmakers per match, rows in margin order).
- `tools/render_carousel.py` makes Instagram carousel slides (1080×1350) from a JSON file of slides, such as `start-here-01.jpg` to `start-here-05.jpg`. It refuses to render if a slide is too long, names a bookmaker, uses banned wording or would overwrite an existing file.
- `tools/slides_to_pdf.py` puts a carousel's slides (`<name>-01.jpg` onwards) into `<name>.pdf`, one page per slide, embedding each JPEG exactly as rendered. It refuses gaps in the numbering, slides of different sizes, fewer than 2 or more than 20 slides, and a PDF that already exists.
- `tools/render_receipt.py` makes the receipt card (1080×1350), such as `if-bets-came-with-a-receipt.jpg`: an example bet shown as a receipt, with the margin it keeps as a line item. It works out every figure itself and uses the carousel tool's word lists.
- `videos/YYYY-MM-DD/` holds the finished explainer videos for YouTube Shorts and Instagram Reels (Facebook Reels until 27 Nov 2026, TikTok until 15 Nov 2026) (1080×1920 MP4 with the voiceover) and a cover frame for each.
- `tools/render_video.py` makes those videos from a JSON file of scenes: animated in xEdge's style in code, voiced by ElevenLabs, with captions timed to the voice. It uses the same wording rules as the carousel tool, and its margin checker scene uses the same maths as the free checker on xedge.live. Since 13 Nov 2026 it also has football scenes (a moving pitch or goal under the hook, a passing move on a pitch, two or three prices as chances, toy shots at a goal and a stat over a grid of matches), described at the top of the script; old scene files render exactly as before, and `FOOTBALL_SCENES` in the script switches the new ones off.
- `tools/test_render_video.py` checks the football scenes: what the checker accepts and refuses, the maths (2.50 is 40.0%, 2.75 is 36.4%, a 3.6 point gap) and that every frame renders the same each time. Run it with `python3 tools/test_render_video.py`; it needs no network or voice.
- `tools/check_post_text.py` checks the text of social posts (X posts, threads and captions) against the same wording rules before the Monday routine puts them into Buffer: no bookmaker names or banned wording, no helpline number or AI label in the text, no unfilled [brackets], 18+ where needed and each channel's length limit (3,000 characters on LinkedIn since 27 Nov 2026). It reads the word lists from `render_carousel.py` and needs only the standard library.
- `brand/` holds the xEdge logo for dark backgrounds. Never retype the wordmark; always use this file.
- `fonts/` holds Archivo and Geist Mono, both under the SIL Open Font License (see the licence files).

## Making a Margin Watch card

```
python3 tools/render_margin_watch.py /path/outside/repo/figures.json cards/2026-10-09
```

It prints the two file paths and the image's alt text. The figures JSON stays out of this repo.

## Making a carousel

```
python3 tools/render_carousel.py /path/outside/repo/slides.json cards/2026-10-12 --name odds-are-chances
```

The slide types (cover, text, number, list and end) and the JSON format are described at the top of the script. Every slide gets the 18+ badge, and the end slide adds xedge.live (no helpline since 22 Oct 2026). It prints the file paths, each slide's alt text and any wording a person should double-check against the Rules tab.

## Making a receipt card

```
python3 tools/render_receipt.py /path/outside/repo/receipt.json cards/2026-10-26 --name receipt-over-2-5
```

The JSON gives a market, its 2 or 3 example prices, the outcome the receipt is for and a stake; the format is at the top of the script. The tool works out the payout, the fair price (power method, the same maths as the free checker) and the margin kept from the payout, so the card never carries a sum done by hand. Prices on a receipt are always examples, never a real match. It refuses bookmaker names, banned wording, a margin outside 0.5% to 30% and a file name that already exists, and prints the file path, the alt text, the figures and any wording warnings.

## Making a video

```
python3 tools/render_video.py /path/outside/repo/scenes.json videos/2026-10-11 --name the-4-8-you-never-see --work /path/outside/repo/work
```

The scene types (hook, text, prices, sum, number, compare, list, checker and end) and the JSON format are described at the top of the script. Every frame shows 18+, and the end card adds xedge.live and its own 18+ line (no helpline since 22 Oct 2026). Add `--preview` for a silent draft with guessed timings, or `--stills 1.5,9,20` to look at single frames; both write only into the work folder.

The voice is Chris on ElevenLabs' Eleven v4, recorded as one continuous take of the whole script and timed to the word, so the captions and animation follow it. The API key is stored as an API credential on the Claude cloud environment, for `api.elevenlabs.io`, so it is never in this repo, a file or a command. The take is cached in the work folder, so a re-render costs no credits. A 30-second video uses about 400 characters of voice.

Normally nobody runs it by hand. Each video waiting to be made is a pull request in the private repo `xEdgelive/xedge-queue`, holding a queue entry (`queue/<name>.json`: name, folder, caption, whether to make Buffer drafts, and the scenes). Opening the pull request starts the "xEdge weekly videos" routine in Claude Code, the environment that holds the voice credential. It passes the entry to this tool as it is, saves the video here, makes the Buffer drafts if asked, then records the result and merges the pull request. The entries stay in the private repo because they can hold figures and unpublished wording.

It needs Python with `playwright` and `pillow`, a Chromium browser and ffmpeg. Where Playwright's own browser download is blocked, fetch Chrome for Testing with `npx -y @puppeteer/browsers install chrome-headless-shell@stable` and set `XEDGE_CHROMIUM` to its binary; set `XEDGE_FFMPEG` if ffmpeg isn't on the path (or `pip install imageio-ffmpeg`).

## Rules for this repo

- Keep it to finished images and videos (a carousel's PDF holds only its finished slides), the tools that make them and brand files. No raw odds, price snapshots or figure files: The Odds API's terms don't allow redistributing its data as downloadable files.
- Never name a bookmaker on a card or in a video. Every card and video about prices says 18+. Since 22 Oct 2026 (Adam's decision) cards and videos carry no helpline; it stays in the bios and on the website.
- Don't delete or rename a card or video after a post uses it. Buffer fetches the file when the post publishes, so the link has to keep working.
