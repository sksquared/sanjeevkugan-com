# sanjeevkugan.com v1: dev site

**Open it:** double-click `site/index.html` for a quick look. Videos then open on YouTube in a new tab (YouTube blocks embedded players on pages opened from disk: error 153).

**To test the embedded videos locally**, run a tiny web server in Terminal:
```
cd ~/Desktop/claude/systems/career-journey/portfolio/site-v1/site
python3 -m http.server 8000
```
then open http://localhost:8000 . Stop it with Ctrl+C. Once deployed, the videos play in the page.

## How it's made
- `works.csv`: the content. Only rows with `v1 = yes` are built.
- `web/<slug>/`: web-ready images (`00_cover.jpg` 3:2, `01.jpg`…, optional `loop.mp4` for the hover).
- `assets/<slug>/`: **Sanjeev's source library. Never move, rename or delete anything here.**
- `content/<slug>.md`: optional per-project videos (`video: URL | caption | optional ratio like 4:3`: add the ratio when the video's real shape differs from its thumbnail, e.g. a 4:3 film with a 16:9 custom thumbnail; the frame takes that shape and the player fills it, YouTube watch or shorts links, or Vimeo links) and `## Brief / ## Approach / ## Result` sections placed between the images. Video stills live in `web/<slug>/poster_<id>.jpg`.
- Looping clip on a project page: `image: clip.mp4` in `content/<slug>.md`, with a same-named `clip.jpg` still next to it in `web/<slug>/`. Plays silently like a GIF.
- Film with sound on a project page: name it `something_film.mp4`, same `image:` line and `.jpg` still. Gets a normal player that loads on click.
- **works.csv is public (2026-12-03):** live cards only, public columns only. Hidden projects (`v1` = later) and tracking columns (metric_source, role_confirmed, visuals_on_hand, visuals_to_get) live in `../works-private.csv`, outside the repo. To show a hidden project: move its row into works.csv, drop those four columns, set `v1` = yes.
- `build.py`: reads the above and writes `site/`. Edit copy in works.csv, then run `python3 build.py`.
- Header text, links, recognition and caption client names live at the top of `build.py` (`SITE`, `CLIENT`).
- Design decisions: `../2026-11-15_brief_look-and-feel-research.md` (confirmed 2026-11-16).

## Font
Geist (SIL Open Font License), loaded from Google Fonts in `build.py`, weights 400–500. Switched 2026-12-03 from a licensed commercial font so the repo can be public. To change it, edit the `--mono` stack and the Google Fonts `<link>` in `build.py`.

## Updating the live site
Nothing goes live until it is pushed. Edit works.csv, content/ or web/, then run `./preview.sh` (rebuilds and starts localhost:8000 if it isn't running) and check localhost:8000. Then run `git add -A && git commit -m "what changed" && git push`. GitHub rebuilds and redeploys in about a minute. To undo, run `git revert HEAD` and push.

## Deploy
The repo is public. `.gitignore` keeps `assets/`, `_work/`, `_originals/` and `references/` out of it. Hidden projects and tracking notes live in `../works-private.csv`, outside the repo.

`site/` is not committed. On every push to `main`, GitHub Actions (`.github/workflows/pages.yml`) installs Pillow, runs `build.py` and publishes `site/` to GitHub Pages. Locally, run `python3 build.py` to preview, then commit and push.

Domain: GitHub repo → Settings → Pages → Custom domain `sanjeevkugan.com`. Add GitHub's DNS records at GoDaddy, then tick "Enforce HTTPS" once DNS resolves. Then verify the domain in Google Search Console and submit `https://sanjeevkugan.com/`.

- `proof_link` in works.csv: `url | row label | link text`, both labels optional. The row label defaults to "Links" (site-wide since 2026-12-03); keep it as "Links" and put any description in the link-text slot: `https://example.com | Links | Live site (built by client)`. For more links, add ` ;; url | link text` for each one.
- **Live diagrams (added 2026-12-02):** inside a section, write a block between `:::name` and `:::`. Names: `cards`, `compare`, `flow`, `steps`, `calendar`, `org`, `loop`, `swatches`. They render as HTML in the site's own type and colours, above the section text like an image, and work in dark mode and on mobile. Syntax is at the top of `components.py`; `content/one-team-one-system.md` uses all eight.
- **Video inside a section's visuals (2026-12-03):** add ` ~inrow` to a `video:` line and it sits in the section's visual rows in file order (e.g. between a `:::compare` and a `stats:` line). Consecutive `~inrow` videos share one row. Without it, videos still render after the section's text. A section whose first visual is an `~inrow` video reads text-first, like a component.
- **Same-width photo pages (2026-12-04):** slugs in `FULLW` at the top of `build.py` drop the 88vh height cap, so every image fills the column width. Now: google, jack-org, canon-canada, lg-g5.
- **Card images (2026-12-08):** end a `:::cards` line with ` | img:file.jpg` and the image sits at the foot of that card, bottoms aligned across the row. Used on RE&D's moodboard.
- **Phone version of an image (2026-12-08):** `image: a.png ~mobile=b.png` serves b on screens 640px and under, a everywhere else. Used for the One team guide (3 columns desktop, 2 on phones).
- **Stats under the heading (2026-12-09):** end a `stats:` line with ` ~under` (stats after the heading + first paragraph) or ` ~after` (stats after all of the section's text, before its videos). Faculty Series I uses `~after`.
- **Scroll moodboard (2026-12-10):** `moodboard: <slug>.moodboard.json` on its own line between two sections. Images pile up and float on scroll, then sort into a storyboard. Wording, image order and pairings live in that json file (in `content/`); images in `web/<slug>/moodboard/`; code, sizes and speed in `moodboard.py`. One per page. Used on We are the city.
- **Planning board (2026-12-10):** `planboard: <slug>.planboard.json` on its own line between two sections. On scroll, tape titles and papers land on a cutting mat: storyboard + location map, film plan + call sheets on the left, wardrobe prints with name tapes on the right. Tape lettering: Permanent Marker (Apache 2.0), file in the same folder. Layout and wording in that json file; images in `web/<slug>/planboard/`; code in `planboard.py`. One per page. Used on We are the city (replaces the film plan image in Process; `wc_planning.jpg` kept in web/).
- **Archive slideshow (2026-12-10):** in a section, `archive: archive/archive.json` draws a square grid of the photos and clips listed in that JSON (`f`, optional `poster` for .mp4, `cap`); clicking opens a full-screen slideshow (arrows, swipe, Esc). Files live in `web/<slug>/archive/`. Used on Recess.
- **Hover reveal:** `image: after.jpg ~hover=before.jpg` shows the second image on hover or tap.
- **Text-first diagram sections (2026-12-02):** a section whose first visual is a `:::component` renders as heading + first paragraph → diagram → the rest of the text. Sections that open with `image:` stay image-first, as in Method and RE&D.
