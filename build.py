#!/usr/bin/env python3
import math
import re
"""Builds the static site into ./site from works.csv + web/<slug>/.
Run:  python3 build.py   then open site/index.html in a browser.
Source images in assets/ are never touched."""
import csv, html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import planboard  # planning board on a cutting mat: "planboard: <slug>.planboard.json" (2026-12-10)
import moodboard  # scroll moodboard: "moodboard: <slug>.moodboard.json" in content/<slug>.md (2026-12-10)
import components  # live HTML diagrams: ":::cards" etc. in content/<slug>.md

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "site")
WEB = os.path.join(ROOT, "web")

SITE = {
    "name": "Sanjeev Kugan",
    "making": "Creative direction, brand systems and storytelling.",
    "intro": "I direct campaigns and build creative systems at my studio **sksquared inc.** and in marketing at **Toronto Metropolitan University**, while building **Recess Community**.",
    "about": "I run [sksquared](https://sksquared.ca), the studio I started in 2010 and incorporated in 2018, and I direct campaigns in marketing at [Toronto Metropolitan University](https://www.tmu.ca). At TMU I directed, shot and cut We are the city, the film that opened the fall 2026 admissions cycle: 28.6K Instagram views in its first 20 days, 88% of them from people who didn't follow us. On client work, an engineering firm asked for a website facelift; I made the case for one brand across its UK and US businesses instead, and took it to a full Figma build. Clients range from Google to industrial engineering firms. Since 2019 I've also co-organized [Recess Community](https://www.instagram.com/recess.community/), a Toronto artist collective that runs workshops, pop-ups and an annual market.",
    # 2026-12-21: reworded to sound more collaborative
    "lead": [("I move the work forward", "When a plan breaks, I work with the team to find the better idea inside the constraint. On a campaign film where the cast couldn't be filmed together, I reworked the story around separate shoot days."),
             ("I help other creatives grow", "Each term I help hire our student content creators, then mentor them: we build on their strengths, name the gaps, and talk through how to get there. I guide them through design sprints, with feedback along the way. On studio work, I lead the design conversations with clients."),
             ("I build systems people can share", "Shared drives, naming rules, booking flows and project frameworks, shaped by the people who use them, so a small team can run work at scale without burning out.")],
    "based": "Toronto",
    "now": "sksquared inc. · Marketing at Toronto Metropolitan University · Recess Community",
    "since": "2010",
    # "email" removed 2026-12-08: Sanjeev doesn't want it public. Contact is LinkedIn + Instagram.
    "linkedin": "https://www.linkedin.com/in/sanjeevkugan/",
    "instagram": "https://www.instagram.com/sksquared/",
    "arena": "https://www.are.na/sanjeev-kugan",
    "clients": ["Google", "Cadillac", "Canon", "LG", "Levi's", "jack.org", "JAYU", "Juno College", "ALAS"],
    "photo": "about_sanjeev_v2.jpg",
    "photo_credit": ("Emmanuel Adarkwah", "https://www.instagram.com/mannydark/"),
    # Experience: titles and dates from LinkedIn (2026-11-23). Current roles first (sksquared leads, 2026-12-08), then by date.
    "experience": [
        ("Founder + Creative Director (Brand & Digital Studio)", "sksquared inc.", "2010–now"),
        ("Digital Content Developer, Student Communications", "TMU", "2022–now"),
        ("Creative Producer + Community Strategy", "Recess Community", "2019–now"),
        ("Digital Content Developer, Office of the Registrar", "TMU (then Ryerson)", "2015–2022"),
        ("Front-End Web Designer, Undergraduate Admissions and Recruitment", "TMU (then Ryerson)", "2013–2014"),
        ("Creative Director", "Review Raja", "2012–2014"),
        ("Product Designer (UX/UI)", "unBrokr", "2011–2012"),
    ],
    # Education (LinkedIn PDF, 2026-12-08)
    "education": [("Certificate, User Experience Design", "BrainStation", "2019"), ("Bachelor of Commerce, Business Technology Management", "Toronto Metropolitan University", "2015"), ("Diploma, Computer Systems and Networks Technology (Co-op)", "Centennial College", "2008")],
    "status": "Open to art direction and creative lead roles, Toronto or remote.",
    "recognition": [("2025 · Circle of Excellence Gold (Video)", "https://www.case.org/awards/circle-excellence/2025/estellas-tmu-breakthrough"), ("2017 · 150 Stories", "https://arts.lgontario.ca/canada150/"), ("2015 · SSHRC Top 25", "https://www.youtube.com/watch?v=6nmKfiIToi8&list=PLww1dvjSoO4OUlyHJtogMTDsOCi-G4iq-&index=25"), ("2014 · blogTO, 15 urban explorers from Toronto to follow on Instagram", "https://www.blogto.com/city/2014/08/15_urban_explorers_from_toronto_to_follow_on_instagram/"), ("2014 · TamilCulture, Meet a Tamil urban explorer", "https://tamilculture.com/meet-a-tamil-urban-explorer"), "2011 · Slaight Business Plan Competition, $25K"],
}
# Display name of the client in captions (works.csv keeps the org of record)
CLIENT = {"we-are-the-city": "Toronto Metropolitan University", "faculty-series": "Toronto Metropolitan University", "one-team-one-system": "Toronto Metropolitan University", "red": "RE&D", "method-mortgages": "Method Mortgages", "google": "Google",
          "valifi": "Valifi", "canon-canada": "Canon Canada", "lg-g5": "LG Canada", "cadillac-canada": "Cadillac Canada",
          "jack-org": "jack.org"}
# Project page top bar: when the title already names the client, show the campaign name here instead (or nothing)
CAMPAIGN = {"cadillac-canada": "Cadillac Creators", "canon-canada": "Lens Showcase", "lg-g5": "G5 launch",
            "google": "Pixel + Home launch", "jack-org": "Campaign", "lor-used-to": "Music video"}
CATEGORY_MAP = {"Brand & Systems": "Brand & Web"}
FILTERS = ["Film & Campaigns", "Brand & Web", "Photography", "Community & Experience"]

e = lambda s: html.escape(s or "", quote=True)

# 2026-12-04: photo pages where every image fills the column width (no 88vh height cap), so portraits and landscapes share one width
# 2026-12-04: "Selects" is the default home view (two columns; one on phones); "All" shows every work in the normal grid
SELECTS = {"we-are-the-city", "red", "one-team-one-system", "lor-used-to", "cadillac-canada", "canon-canada", "faculty-series", "method-mortgages"}
PLACE_BEFORE = [("cadillac-canada", "canon-canada")]  # 2026-12-10: (a, b) = show a right before b on the home page, whatever the date sort says
FULLW = {"google", "jack-org", "canon-canada", "lg-g5", "recess-market-2024"}

def clean(s):
    s = re.sub(r"\[[^\]]*\]", "", s or "")             # drop [NEED]/[VERIFY] notes
    s = re.sub(r"\((published credits[^)]*)\)", "", s)  # internal notes
    return re.sub(r"\s{2,}", " ", s).strip(" ;,")

def year_key(y):
    nums = [int(n) for n in re.findall(r"\d{4}", y or "")]
    return (max(nums), min(nums)) if nums else (0, 0)

def proof_url(u):
    u = (u or "").strip()
    if not u or "VERIFY" in u or "framer.app" in u: return ""
    if u.lower().endswith(".pdf") and "://" not in u: return u  # a PDF kept in web/<slug>/, copied next to the images
    return u if u.startswith("http") else "https://" + u

def content_box(path, th=18):
    """Find the picture inside black bars on a video still. Returns (w, h, l, t, r, b) in pixels."""
    from PIL import Image
    im = Image.open(path).convert("L"); w, h = im.size; px = im.load()
    rd = lambda y: sum(px[x, y] for x in range(0, w, 4)) / len(range(0, w, 4)) < th
    cd = lambda x: sum(px[x, y] for y in range(0, h, 4)) / len(range(0, h, 4)) < th
    t = 0
    while t < h - 1 and rd(t): t += 1
    b = h - 1
    while b > t and rd(b): b -= 1
    l = 0
    while l < w - 1 and cd(l): l += 1
    r = w - 1
    while r > l and cd(r): r -= 1
    r += 1; b += 1
    if l < w * 0.02: l = 0
    if w - r < w * 0.02: r = w
    if t < h * 0.02: t = 0
    if h - b < h * 0.02: b = h
    return w, h, l, t, r, b

FULL_VIDS = set()
IMG_LINKS = {}
IMG_HOVER = {}  # "a.jpg ~hover=b.jpg": b shows over a on hover (before/after)
IMG_MOBILE = {}  # 2026-12-08: "a.png ~mobile=b.png": phones (<=640px) get b instead of a

def load_content(slug):
    """content/<slug>.md -> (videos, sections, blocks). Order in the file is the order on the page:
    videos before the first heading go at the top; videos under a heading go after that section's text."""
    path = os.path.join(ROOT, "content", slug + ".md")
    vids, secs, blocks, cur, comp = [], [], [], None, None
    if not os.path.exists(path): return vids, secs, blocks
    for line in open(path):
        line = line.rstrip("\n")
        if comp is not None:  # inside a ":::name" component block
            if line.strip() == ":::": cur[2].append((["__comp__"], comp, False)); comp = None
            else: comp[1].append(line)
            continue
        if line.startswith(":::") and cur is not None: comp = (line[3:].strip(), []); continue
        if line.startswith("<!--"): continue
        if line.lower().startswith("video:"):
            full = "~full" in line; line = line.replace("~full", "")  # "~full": a lone vertical video fills the column width
            inrow = "~inrow" in line; line = line.replace("~inrow", "")  # "~inrow" (2026-12-03): sits in the section's visual rows, in file order (e.g. between a component and stats)
            parts = [x.strip() for x in line[6:].split("|")]
            url, cap = parts[0], (parts[1] if len(parts) > 1 else "")
            ratio = parts[2] if len(parts) > 2 and re.match(r"^\d+(\.\d+)?:\d+(\.\d+)?$", parts[2]) else ""
            m = re.search(r"(?:v=|shorts/|youtu\.be/)([A-Za-z0-9_-]{11})", url)
            mv = re.search(r"vimeo\.com/(?:video/)?(\d+)", url)
            if mv: m = mv
            if m:
                v = (m.group(1), "/shorts/" in url, cap, ratio); vids.append(v)
                if inrow and cur is None: cur = ["", [], []]; secs.append(cur); blocks.append(("sec", cur))  # 2026-12-10: ~inrow above the first heading opens the top section
                if inrow and cur is not None:  # consecutive ~inrow videos share one row
                    if cur[2] and cur[2][-1][0] == ["__vid__"]: cur[2][-1][1].append(v)
                    else: cur[2].append((["__vid__"], [v], False))
                else: blocks.append(("video", v))
                if full: FULL_VIDS.add(m.group(1))
        elif line.lower().startswith("archive:") and cur is not None:  # 2026-12-10: "archive: archive/archive.json" -> a grid of BTS photos/videos that opens as a slideshow
            cur[2].append((["__archive__"], line[8:].strip(), False))
        elif line.lower().startswith("moodboard:"):  # 2026-12-10: full-width scroll section between two sections
            blocks.append(("moodboard", line[10:].strip()))
        elif line.lower().startswith("planboard:"):  # 2026-12-10: same, the planning board
            blocks.append(("planboard", line[10:].strip()))
        elif line.strip() == "---":  # start a new row of videos
            blocks.append(("break", None))
        elif line.startswith("## "):
            cur = [line[3:].strip(), [], []]; secs.append(cur); blocks.append(("sec", cur))
        elif line.lower().startswith("stats:"):
            # "stats: 1.2M = label | 27 = label": big numbers set beside the image row above it
            if cur is None: cur = ["", [], []]; secs.append(cur); blocks.append(("sec", cur))  # 2026-12-09: stats above the first heading (top of page)
            st_ = line[6:].strip(); mode_ = next((k for k in ("under", "after") if st_.endswith("~" + k)), False)  # 2026-12-09: "~under" = stats under the heading + first paragraph; "~after" = under all of the section's text
            cur[2].append((["__stats__"], st_[:-len(mode_) - 1].strip() if mode_ else st_, mode_))
        elif line.lower().startswith("image:"):
            if cur is None: cur = ["", [], []]; secs.append(cur); blocks.append(("sec", cur))  # images above the first heading
            # "image: a.jpg" or "image: a.jpg | b.jpg" (side by side), optional ":: caption"
            spec, _, cap = line[6:].partition("::")
            lm = re.search(r"~link=(\S+)", spec)  # "~link=URL": the image (and its caption) link out
            if lm: spec = spec.replace(lm.group(0), "")
            inset = "~inset" in spec; spec = spec.replace("~inset", "")
            for piece in spec.split("|"):
                hm = re.search(r"~hover=(\S+)", piece)
                if hm: IMG_HOVER[piece.replace(hm.group(0), "").strip()] = hm.group(1)
            for piece in spec.split("|"):
                mm = re.search(r"~mobile=(\S+)", piece)
                if mm: IMG_MOBILE[re.sub(r"~\w+=\S+", "", piece).strip()] = mm.group(1)
            spec = re.sub(r"~(hover|mobile)=\S+", "", spec)
            files_ = [x.strip() for x in spec.split("|") if x.strip()]
            if lm:
                for f_ in files_: IMG_LINKS[f_] = lm.group(1)
            cur[2].append((files_, cap.strip(), inset))
        elif cur is not None:
            cur[1].append(line.rstrip())
    blocks = [(k, (b[0], sec_html(b[1]), b[2]) if k == "sec" else b) for k, b in blocks]
    return vids, [(hd, sec_html(t)) for hd, t, _ in secs], blocks

def sec_html(lines):
    """Paragraphs (blank line between), "- " bullets, "### " sub-heads, [text](url) links, *italic*."""
    def inline(t):
        out, pos = "", 0
        for m in re.finditer(r"\[([^\]]+)\]\((https?://[^)]+|\.\./[^)]+)\)", t):  # 2026-12-09: relative links (e.g. a PDF in img/) too
            out += html.escape(t[pos:m.start()]) + f'<a href="{html.escape(m.group(2))}">{html.escape(m.group(1))} ↗</a>'; pos = m.end()
        out += html.escape(t[pos:])
        out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
        out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
        return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", out)
    res, para, ul = [], [], []
    def flush():
        nonlocal para, ul
        if para: res.append("<p>" + inline(" ".join(para)) + "</p>"); para = []
        if ul: res.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in ul) + "</ul>"); ul = []
    for l in lines:
        st = l.strip()
        if not st: flush(); continue
        if st.startswith("### "): flush(); res.append(f"<h3>{inline(st[4:])}</h3>"); continue
        if st.startswith(("- ", "* ")):
            if para: flush()
            ul.append(st[2:]); continue
        if ul: flush()
        para.append(st)
    flush()
    return "".join(res)

rows = [r for r in csv.DictReader(open(os.path.join(ROOT, "works.csv"), newline="")) if r["v1"].strip() == "yes"]
works = []
for r in rows:
    slug = r["slug"]; d = os.path.join(WEB, slug)
    if not os.path.isdir(d): print("skip (no web images):", slug); continue
    imgs = sorted(f for f in os.listdir(d) if re.match(r"^\d\d\.jpg$", f))
    works.append(dict(slug=slug, title=clean(r["title"]), year=clean(r["year"]).replace("-", "–"),
        client=CLIENT.get(slug, clean(r["client_org"])), category=CATEGORY_MAP.get(r["category"], r["category"]),
        tags=clean(r.get("tags", "")), role_detail=clean(r.get("role_detail", "")),
        deliverables=clean(r.get("deliverables", "")), timeline=clean(r.get("timeline", "")), credits=(r.get("credits") or "").strip(), tools=clean(r.get("tools", "")), role=clean(r["my_role"]), blurb=clean(r["blurb"]),
        metric=clean(r["metric_public"]), proof=proof_url(r["proof_link"].split(";;")[0].split(" | ")[0]), proof_dt=(r["proof_link"].split(";;")[0].split(" | ")[1].strip() if " | " in r["proof_link"].split(";;")[0] else "Links"), proof_dd=(r["proof_link"].split(";;")[0].split(" | ")[2].strip() if r["proof_link"].split(";;")[0].count(" | ") >= 2 else ""),
        proof_more=[(proof_url(x.split(" | ")[0]), (x.split(" | ")[1].strip() if " | " in x else "")) for x in r["proof_link"].split(";;")[1:] if x.strip()],
        cover="00_cover.jpg", images=imgs, loop=os.path.exists(os.path.join(d, "loop.mp4")),
        content=load_content(slug)))
_MON = {m: i for i, m in enumerate(["jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"], 1)}
def end_month(w):  # tiebreak within a year: the last month named in the timeline
    ms = re.findall(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b", (w.get("timeline") or "").lower())
    return _MON[ms[-1]] if ms else 0
works.sort(key=lambda w: (-year_key(w["year"])[0], -year_key(w["year"])[1], -end_month(w), w["title"]))
for a_, b_ in PLACE_BEFORE:
    ia_ = next((i for i, w_ in enumerate(works) if w_["slug"] == a_), None); ib_ = next((i for i, w_ in enumerate(works) if w_["slug"] == b_), None)
    if ia_ is not None and ib_ is not None and ia_ > ib_: works.insert(ib_, works.pop(ia_))

# ---- copy images
# empty site/ but keep the folder itself, so a running preview server (cd site && python3 -m http.server) keeps serving the fresh build
if os.path.isdir(OUT):
    for _n in os.listdir(OUT):
        _p = os.path.join(OUT, _n)
        try:
            shutil.rmtree(_p) if os.path.isdir(_p) and not os.path.islink(_p) else os.remove(_p)
        except OSError:
            pass  # some sandboxes can't delete; files are overwritten instead
for w in works:
    dst = os.path.join(OUT, "img", w["slug"]); os.makedirs(dst, exist_ok=True)
    w["geo"] = {}
    for v in w["content"][0]:
        src = os.path.join(WEB, w["slug"], f"poster_{v[0]}.jpg")
        if not os.path.exists(src): continue
        from PIL import Image
        g = content_box(src)
        if v[3]:  # explicit ratio "4:3": the video's real shape (check YouTube). Still is centre-cropped to it; player is not cropped
            fw, fh = g[0], g[1]; a, b2 = (float(x) for x in v[3].split(":")); want = a / b2
            if fw / fh > want: cw = round(fh * want); g = (fw, fh, (fw - cw) // 2, 0, (fw - cw) // 2 + cw, fh)
            else: ch = round(fw / want); g = (fw, fh, 0, (fh - ch) // 2, fw, (fh - ch) // 2 + ch)
        w["geo"][v[0]] = g
        if (g[5] - g[3]) > (g[4] - g[2]): w.setdefault("portrait", set()).add(v[0])
        if v[3]: w.setdefault("native", set()).add(v[0])  # video itself has this shape: crop the still only, never the player
        Image.open(src).convert("RGB").crop(g[2:]).save(os.path.join(dst, f"poster_{v[0]}.jpg"), quality=85)
    refs = [f for k, b in w["content"][2] if k == "sec" for row, *_ in b[2] for f in row if f not in ("__stats__", "__comp__", "__vid__", "__archive__")]
    refs += [f[:-4] + ".jpg" for f in refs if f.endswith(".mp4")]  # still frame for a looping clip
    refs += [IMG_HOVER[f] for f in refs if f in IMG_HOVER]  # the image revealed on hover
    refs += [IMG_MOBILE[f] for f in refs if f in IMG_MOBILE]  # the phone version
    _md = os.path.join(ROOT, "content", w["slug"] + ".md")
    if os.path.exists(_md): refs += re.findall(r"\bimg:([^\s|]+)", open(_md).read())  # 2026-12-09: images inside :::cards
    for k_, b_ in w["content"][2]:
        if k_ == "sec":
            for row_, cap_, _ in b_[2]:
                if row_ == ["__archive__"]:
                    sub_ = os.path.dirname(cap_); shutil.copytree(os.path.join(WEB, w["slug"], sub_), os.path.join(dst, sub_), dirs_exist_ok=True)
    for f in [w["cover"]] + w["images"] + (["loop.mp4"] if w["loop"] else []) + refs:
        shutil.copy2(os.path.join(WEB, w["slug"], f), dst)
    for k, b in w["content"][2]:
        if k == "moodboard": moodboard.copy_images(ROOT, WEB, dst, w["slug"], b)
        if k == "planboard": planboard.copy_images(ROOT, WEB, dst, w["slug"], b)
    if w["proof"].lower().endswith(".pdf") and "://" not in w["proof"]:
        shutil.copy2(os.path.join(WEB, w["slug"], w["proof"]), dst)

ARC_LB = """<div class="arc-lb" hidden role="dialog" aria-modal="true" aria-label="Archive slideshow"><button type="button" class="arc-x" aria-label="Close">×</button><button type="button" class="arc-p" aria-label="Previous">←</button><figure class="arc-m"></figure><button type="button" class="arc-nx" aria-label="Next">→</button><p class="arc-c"></p></div>
<script>(function(){var lb=document.querySelector('.arc-lb');if(!lb||lb.dataset.on)return;lb.dataset.on=1;var ts=[].slice.call(document.querySelectorAll('.arc-t')),m=lb.querySelector('.arc-m'),c=lb.querySelector('.arc-c'),i=0,x0=null;
function show(n){i=(n+ts.length)%ts.length;var t=ts[i],s=t.getAttribute('data-src');m.innerHTML=t.getAttribute('data-kind')=='v'?'<video src="'+s+'" poster="'+t.getAttribute('data-poster')+'" controls autoplay muted loop playsinline></video>':'<img src="'+s+'" alt="">';c.textContent=(i+1)+' / '+ts.length+(t.getAttribute('data-cap')?' · '+t.getAttribute('data-cap'):'');}
function open(n){lb.hidden=false;document.documentElement.style.overflow='hidden';show(n);lb.querySelector('.arc-x').focus();}
function close(){lb.hidden=true;m.innerHTML='';document.documentElement.style.overflow='';ts[i].focus();}
ts.forEach(function(t,n){t.addEventListener('click',function(){open(n);});});
lb.querySelector('.arc-x').onclick=close;lb.querySelector('.arc-p').onclick=function(){show(i-1);};lb.querySelector('.arc-nx').onclick=function(){show(i+1);};
lb.addEventListener('click',function(ev){if(ev.target===lb)close();});
document.addEventListener('keydown',function(ev){if(lb.hidden)return;if(ev.key=='Escape')close();if(ev.key=='ArrowLeft')show(i-1);if(ev.key=='ArrowRight')show(i+1);});
lb.addEventListener('touchstart',function(ev){x0=ev.touches[0].clientX;},{passive:true});lb.addEventListener('touchend',function(ev){if(x0===null)return;var dx=ev.changedTouches[0].clientX-x0;if(Math.abs(dx)>40)show(i+(dx<0?1:-1));x0=null;});})();</script>"""

CSS = r"""
/* 2026-12-10: archive grid + slideshow */.arc{width:min(70vw,1100px)}.arc-g{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px}.arc-t{position:relative;display:block;padding:0;border:0;background:var(--line);cursor:zoom-in;aspect-ratio:1/1;overflow:hidden}.arc-t img{width:100%!important;height:100%!important;max-height:none!important;object-fit:cover!important;display:block;transition:transform .3s}.arc-t:hover img{transform:scale(1.04)}.arc-play{position:absolute;left:8px;bottom:6px;color:#fff;font-size:13px;text-shadow:0 1px 4px rgba(0,0,0,.6)}.arc-n{margin:10px 0 0;color:var(--muted)}@media(max-width:900px){.arc-g{grid-template-columns:repeat(4,minmax(0,1fr))}}@media(max-width:640px){.arc{width:100%}.arc-g{grid-template-columns:repeat(3,minmax(0,1fr));gap:4px}}
.arc-lb{position:fixed;inset:0;z-index:100;background:rgba(10,10,12,.94);display:flex;align-items:center;justify-content:center;padding:56px 72px}.arc-lb[hidden]{display:none}.arc-m{margin:0;max-width:100%;max-height:100%;display:flex}.arc-m img,.arc-m video{max-width:calc(100vw - 144px);max-height:calc(100vh - 120px);width:auto;height:auto;display:block}.arc-lb button{position:absolute;background:none;border:0;color:#fff;font-size:28px;line-height:1;padding:12px;cursor:pointer}.arc-x{top:8px;right:12px}.arc-p{left:8px;top:50%;transform:translateY(-50%)}.arc-nx{right:8px;top:50%;transform:translateY(-50%)}.arc-c{position:absolute;bottom:14px;left:0;right:0;text-align:center;color:#ddd;margin:0;font-size:14px}@media(max-width:640px){.arc-lb{padding:48px 8px}.arc-m img,.arc-m video{max-width:calc(100vw - 16px);max-height:calc(100vh - 110px)}.arc-p,.arc-nx{top:auto;bottom:36px;transform:none}}
:root{--bg:#ebe3d4;--surface:#f3ede2;--ink:#17181c;--muted:#5d606a;--line:#d6ccba;--accent:#005dcc;
--mono:"Geist",ui-sans-serif,system-ui,Menlo,Consolas,monospace;--gut:16px;--ls:-.04em;color-scheme:light}
@media(max-width:640px){:root{--gut:8px}}
:root[data-theme=dark]{--bg:#121317;--surface:#1a1c21;--ink:#ecedf1;--muted:#a2a5b0;--line:#2c2f37;--accent:#0a7aff;color-scheme:dark}
/* metric overrides centre the text on the line */
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:400 15px/1.6 var(--mono);letter-spacing:var(--ls)}
button,input{letter-spacing:inherit}
a{color:inherit;text-underline-offset:3px}
a:hover{color:var(--accent)}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.wrap{max-width:1440px;margin:0 auto;padding:20px clamp(16px,1.7vw,20px) 64px}
.top{display:flex;position:relative;justify-content:space-between;align-items:flex-start;gap:24px}
.rows{display:grid;grid-template-columns:120px minmax(0,1fr);gap:4px 24px;margin:0;max-width:820px}
.rows dt{color:var(--muted)}.rows dd{margin:0}
.rows dd a{margin-right:16px;white-space:nowrap;display:inline-block}
.theme{background:none;border:0;color:var(--ink);padding:10px;cursor:pointer;border-radius:6px;line-height:0}
.theme:hover{color:var(--accent)}
.hbar{display:flex;justify-content:space-between;align-items:center;gap:16px}
.brand{display:inline-flex;align-items:center;gap:14px;text-decoration:none;font-weight:500;font-size:15px;white-space:nowrap;color:var(--accent)}
.brand:hover{color:var(--accent)}
.brand .mark{flex:none;width:30px;height:30px;animation:spin 1.4s cubic-bezier(.2,.7,.2,1) both}
.brand>span{animation:namein 1.1s ease-out .35s both}
@keyframes namein{from{opacity:0;transform:translateX(-6px)}to{opacity:1;transform:none}}
.brand:hover .mark{animation:spin2 1s cubic-bezier(.2,.7,.2,1)}
@keyframes spin{from{transform:rotate(-180deg)}to{transform:rotate(0)}}
@keyframes spin2{from{transform:rotate(0)}to{transform:rotate(360deg)}}
@media(prefers-reduced-motion:reduce){.brand .mark,.brand:hover .mark,.brand>span{animation:none}}
.nav{display:flex;align-items:center;gap:28px;font-size:15px}.nav a{text-decoration:none}.nav .socs{display:inline-flex;align-items:center;gap:14px}.nav a.soc{display:inline-flex;color:var(--ink);line-height:0}.nav a.soc:hover{color:var(--accent)}@media(max-width:480px){.nav .socs{gap:10px}.nav a.soc svg{width:17px;height:17px}}
.hero{margin-top:clamp(72px,13.5vw,164px);max-width:290px}
.hero p{font-size:15px;line-height:1.35;font-weight:400;color:var(--ink);margin:0}
.hero .sub{margin-bottom:18px;color:var(--muted)}
.picset{display:grid;gap:var(--gut);width:min(70vw,1100px)}@media(max-width:640px){.picset{width:100%}}
.vpair{display:flex;gap:var(--gut);align-items:flex-start;width:min(70vw,1100px);margin:0 auto}.vpair>div{min-width:0;overflow:hidden}.vpair figure{width:100%!important}
@media(max-width:640px){.vpair{flex-direction:column}.vpair>div{flex:none!important;width:100%}.vpair{width:100%}}
.nav a[aria-current]{color:var(--ink);text-decoration:underline;text-underline-offset:4px}
.aboutpage .info#about{margin-top:clamp(24px,5vw,64px)}
.info>*,.aboutwrap>*{min-width:0}
.marquee{max-width:720px;overflow:hidden;color:var(--muted);margin-top:4px;-webkit-mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent);mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent)}
.marquee .track{display:flex;width:max-content;animation:mq 40s linear infinite}
.marquee:hover .track{animation-play-state:paused}
.marquee svg{display:block;height:24px;width:auto;flex:none;padding-right:calc(24px * 38 / 55)}
@keyframes mq{to{transform:translateX(-50%)}}
@media(prefers-reduced-motion:reduce){.marquee .track{animation:none;flex-wrap:wrap}.marquee{-webkit-mask-image:none;mask-image:none}.marquee svg+svg{display:none}.marquee svg{height:auto;width:100%}}
.also{font-size:15px;line-height:1.65;color:var(--muted);margin:12px 0 0}
.para{color:var(--muted);font-size:15px;line-height:1.65;margin:0}
.para b{color:var(--ink);font-weight:400}
.hero .para{color:var(--muted)}.hero .para b{color:var(--ink)}
.info{margin-top:96px;padding-top:14px;border-top:1px solid var(--line);display:grid;grid-template-columns:120px minmax(0,1fr);gap:8px 24px}
.info h2{font:inherit;color:var(--muted);margin:0}
.info>div{max-width:720px}
.info>div.aboutwrap{max-width:none}
.aboutwrap{display:grid;grid-template-columns:minmax(0,720px) minmax(0,1fr);gap:24px 56px;align-items:stretch}
.abouttxt{max-width:720px}.abouttxt .para{max-width:none}
.aboutwrap .photo{display:flex;flex-direction:column;min-height:420px}
.aboutwrap .photo .ph{position:relative;flex:1 1 auto;min-height:0}
.aboutwrap .photo img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 40%;display:block}
.aboutwrap .credit{margin:8px 0 0;color:var(--muted)}
.aboutwrap .lead,.aboutwrap h3,.aboutwrap .recog,.aboutwrap .clients{max-width:720px}
.clients{list-style:none;margin:0;padding:0;column-count:3;column-gap:24px;font-size:15px;line-height:1.65;color:var(--ink)}
@media(max-width:899px){.aboutwrap{grid-template-columns:1fr}.aboutwrap .photo{min-height:0}.aboutwrap .photo .ph{flex:none;aspect-ratio:4/5}}
/* 2026-12-08: About photo keeps a 4:5 shape. Side by side from 900px (was 1100px), photo column clamp(240px,28vw,480px). Below 900px it stacks under the paragraph, capped at 400px wide instead of filling the column. Phones unchanged. */
@media(min-width:900px){.aboutwrap{grid-template-columns:minmax(0,720px) clamp(240px,28vw,480px)}.aboutwrap .photo{min-height:0;align-self:start}.aboutwrap .photo .ph{flex:none;aspect-ratio:4/5}}
@media(min-width:641px) and (max-width:899px){.aboutwrap .photo{width:100%;max-width:400px}}
@media(min-width:900px) and (max-width:1199px){.info .aboutwrap .lead{grid-template-columns:1fr;gap:16px}} /* three lead columns were ~130px wide beside the photo */
@media(max-width:899px){.aboutwrap .abouttxt>.open{order:-1;margin:0 0 16px}.info .aboutwrap .lead{margin-top:20px;padding-top:16px;border-top:1px solid var(--line)}}
@media(max-width:899px){.aboutwrap{gap:0}.abouttxt{display:contents}.aboutwrap .photo{order:1;margin:24px 0 4px}.abouttxt>*:not(.para){order:2}}
.exp li:first-child{border-top:0;padding-top:0}
@media(max-width:900px){.clients{column-count:2}}
.info .para{color:var(--ink)}
.info .lead{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;margin:28px 0 0}
.info .para,.info .lead dt,.info .lead dd,.info h3,.recog,.info .links{font-size:15px;line-height:1.65;font-weight:400;color:var(--ink)}
.info .lead dd,.info h3{color:var(--muted)}
.info .lead dt{margin:0 0 8px}.info .lead dd{margin:0}
.info h3{margin:32px 0 0}
.recog{list-style:none;margin:0;padding:0}
.exp{list-style:none;margin:0;padding:0;max-width:720px;font-size:15px;line-height:1.65}
.exp li{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(0,1fr) 80px;gap:24px;padding:6px 0;border-top:1px solid var(--line)}
.exp li:last-child{border-bottom:1px solid var(--line)}
.exp li span:nth-child(2){color:var(--muted)}.exp li span:nth-child(3){color:var(--muted);text-align:right}
@media(max-width:640px){.exp li{grid-template-columns:1fr auto;gap:0 16px}.exp li span:nth-child(2){grid-column:1;grid-row:2}.exp li span:nth-child(3){grid-row:1/3;grid-column:2}}
.info .links{display:flex;flex-wrap:wrap;gap:8px 28px}
@media(max-width:640px){.info{grid-template-columns:1fr}.info .lead{grid-template-columns:1fr}.nav{gap:16px}}
.bar{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;margin:24px 0 12px;padding-top:10px;border-top:1px solid var(--line)}
.chips,.views{display:flex;gap:4px 18px;flex-wrap:wrap}
.brow{display:flex;align-items:baseline;gap:12px;min-width:0}.brow .chips{min-width:0}.blab{color:var(--muted);opacity:.7;flex:none;padding:6px 0}.views{gap:14px;align-self:center}.views button{line-height:0;padding:6px 2px}.brow:has(.views){align-items:center} /* 2026-12-09: grid/list as icons */@media(max-width:640px){.blab{min-width:3.4em}} /* 2026-12-09: plain labels so non-designers know what each row does */
.chips button,.views button{font:inherit;background:none;border:0;color:var(--muted);padding:6px 0;cursor:pointer;text-transform:uppercase;letter-spacing:-.02em}
@media(max-width:640px){.bar{gap:2px 16px}.chips{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin-right:calc(-1*var(--gut,16px));padding-right:16px;-webkit-mask-image:linear-gradient(90deg,#000 85%,transparent);mask-image:linear-gradient(90deg,#000 85%,transparent)}.chips::-webkit-scrollbar{display:none}.chips button{white-space:nowrap;flex:none}}
.chips button[aria-pressed=true],.views button[aria-pressed=true]{color:var(--accent)}
@media(hover:hover){.chips button[aria-pressed=false]:hover,.views button[aria-pressed=false]:hover{color:var(--ink)}} /* 2026-12-09: a tapped filter on a phone kept the hover colour instead of turning blue */
.chips sup{font-size:11px;margin-left:2px}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:40px 24px}
.grid.single{grid-template-columns:repeat(2,minmax(0,1fr))}
@media(max-width:640px){.grid.single{grid-template-columns:1fr}}
@media(max-width:1024px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:640px){.grid{grid-template-columns:1fr}.rows{grid-template-columns:92px minmax(0,1fr);gap:4px 14px}}
@media(max-width:640px){.grid:not(.single){grid-template-columns:repeat(2,minmax(0,1fr));gap:28px 12px}.grid:not(.single) .cap{display:block}.grid:not(.single) .cap .y{display:block;margin-bottom:2px}} /* 2026-12-09: on phones, any filter other than Selects switches to two columns so the click visibly does something */
.card{text-decoration:none;display:block}
.frame{position:relative;aspect-ratio:3/2;overflow:hidden;background:var(--line)}
.frame img,.frame video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.frame video{opacity:0;transition:opacity .25s}
.card.playing .frame video{opacity:1}
.cap{margin-top:10px;display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 12px}
.cap .y{color:var(--muted)}
.cap .t{text-transform:uppercase;letter-spacing:-.02em}
.cap .m{grid-column:2;color:var(--muted)}
.card:hover .t{color:var(--accent)}
.list{width:100%;border-collapse:collapse}
.list th{font-weight:400;color:var(--muted);text-align:left;padding:8px 12px 8px 0;border-bottom:1px solid var(--line)}
.list td{padding:10px 12px 10px 0;border-bottom:1px solid var(--line);vertical-align:top}
.list td:first-child{text-transform:uppercase}
.list tr:hover td{color:var(--accent)}
.list a{text-decoration:none}
.lthumb{position:fixed;z-index:20;width:260px;aspect-ratio:3/2;object-fit:cover;pointer-events:none;opacity:0;transition:opacity .15s;box-shadow:0 6px 24px rgba(0,0,0,.18)}
.lthumb.on{opacity:1}
@media(max-width:640px){.list .hide-s{display:none}}
[hidden]{display:none!important}
.rec{margin-top:72px;padding-top:14px;border-top:1px solid var(--line);display:grid;grid-template-columns:120px minmax(0,1fr);gap:4px 24px}
.rec ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:4px 28px}
footer{margin-top:40px;color:var(--muted);display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
/* project page */
.sticky{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line)}
.sticky .brand{font-size:15px}.sticky .brand .mark{width:22px;height:22px}.sticky .brand>span{animation:none}
.sticky .in{max-width:1440px;margin:0 auto;padding:12px clamp(16px,3vw,40px);display:flex;gap:8px 20px;flex-wrap:wrap;justify-content:space-between;align-items:center}
.sticky .t{text-transform:uppercase}
.sticky .tm{display:flex;gap:20px;align-items:baseline;flex:1;justify-content:center;min-width:0}
.sticky .nav{font-size:15px}
@media(max-width:860px){.sticky .tm{order:3;flex:1 0 100%;justify-content:flex-start;flex-wrap:wrap;gap:0 14px}}
.open{display:flex;align-items:center;gap:10px;font-size:15px;line-height:1.65;color:var(--ink);margin:22px 0 0}
.open i{width:7px;height:7px;border-radius:50%;background:var(--accent);flex:none}
.abouttxt .open{margin:0 0 16px}
.hero .open{margin-top:22px;color:var(--ink)}
@media(max-width:860px){.sticky .in{flex-wrap:wrap;gap:12px 20px;padding-top:14px;padding-bottom:14px}}
@media(max-width:480px){.sticky .brand>span{display:none}}
@media(max-width:480px){.hbar{gap:8px}.hbar .brand{gap:8px}.hbar .nav{gap:14px}.hbar .theme{padding:10px 0}}
@media(max-width:359px){.hbar .brand>span{display:none}}
.sticky .meta{color:var(--muted)}
.intro{max-width:820px;margin:40px auto 56px;display:grid;grid-template-columns:120px minmax(0,1fr);gap:6px 24px;padding:0 clamp(16px,3vw,40px)}
.intro dt{color:var(--muted)}.intro dd{margin:0}
.intro dd.lead{grid-column:1/-1;font-size:17px;line-height:1.55;margin-bottom:18px;max-width:62ch}
.intro .cr{} .intro dd.cr li{margin-bottom:0} /* 2026-12-08: credits match the other rows on all screens */.intro dd.cr ul{list-style:none;margin:0;padding:0}.intro dd.cr li{margin-bottom:2px}
@media(max-width:640px){.intro{grid-template-columns:1fr;gap:0}.intro dt{margin:0 0 1px}.intro dd{margin:0 0 12px;line-height:1.45}.intro dd.cr li{margin-bottom:0}.intro dd.lead{margin-bottom:22px}}
.stack{--sg:clamp(40px,8vw,120px);display:grid;gap:var(--sg);justify-items:center;padding:0 clamp(16px,3vw,40px)}
.stack figure{margin:0;width:min(70vw,1100px)}
/* image after image: same gap as the grids; big gap only around text sections */
.stack>:is(figure,.picset,.shorts,.vpair)+:is(figure,.picset,.shorts,.vpair){margin-top:calc(var(--gut) - var(--sg))}
/* text section straight after text section: tighter, so runs of text read as one block */
.stack>.sec+.sec:not(.rest){margin-top:calc(clamp(32px,4vw,56px) - var(--sg))}
.stack>.sec.lede{align-self:start}.stack>.sec.lede+*{margin-top:calc(36px - var(--sg));align-self:start} /* 2026-12-08: a negative margin-bottom here stretched the lede in the grid and left a ~100px gap */.stack>.picset+.sec.rest{margin-top:calc(36px - var(--sg))}.stack>.picset:has(>.c)+.sec{margin-top:calc(36px - var(--sg));align-self:start} /* 2026-12-08: text after a card/diagram block sits as close as the text above it */
.stack img{display:block;width:100%;height:auto;max-height:88vh;object-fit:contain}
.stack.fullw img{max-height:none}.stack.fullw .pic .row>:only-child{flex:1 1 auto!important} /* 2026-12-10: a lone portrait fills the column on full-width pages (flex-grow under 1 left it at ~67%) */
@media(max-width:640px){.stack figure{width:100%}}
.vid{position:relative}
.vid .vframe{position:relative;width:100%;overflow:hidden;background:#000}
.vid .play{position:absolute;inset:0;display:block;width:100%;height:100%;padding:0;border:0;background:#000;cursor:pointer}
.vid .play img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;max-height:none}
.vid .pbtn{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:64px;height:64px;border-radius:50%;background:rgba(0,0,0,.55);color:#fff;display:grid;place-items:center;font-size:20px;padding-left:4px;transition:background .2s}
.vid .play:hover .pbtn{background:var(--accent)}
.vid iframe{position:absolute;left:0;top:0;width:100%;height:100%;border:0;background:#000}
.vid figcaption{margin-top:8px;color:var(--muted)}
.shorts{width:min(70vw,1100px);display:grid;gap:var(--gut);align-items:start}
.shorts .vid{width:auto}
@media(max-width:640px){.shorts{grid-template-columns:repeat(2,minmax(0,1fr))!important}}
@media(max-width:640px){.shorts{width:100%}}
@media(max-width:640px){.shorts.one{grid-template-columns:minmax(0,1fr)!important}} /* 2026-12-08: a single vertical video fills the width on phones (was forced into half of a 2-col grid) */
.sec{width:min(70vw,1100px);display:grid;grid-template-columns:180px minmax(0,1fr);gap:4px 24px}
.sec h2{font:inherit;color:var(--muted);margin:0}
.sec .body{max-width:62ch}.sec p{margin:0 0 12px}.sec p:last-child{margin-bottom:0}.sec ul{margin:0 0 12px;padding-left:18px}.sec li{margin-bottom:4px}.sec h3{font:inherit;font-weight:500;margin:16px 0 4px}.sec h3:first-child{margin-top:0}.sec em{font-style:italic}
@media(max-width:640px){.sec{width:100%;grid-template-columns:1fr}}
.stack .pic{width:min(70vw,1100px);margin:0}
.pic .row{display:flex;gap:var(--gut);align-items:flex-start}
.pic .row img,.pic .row video{display:block;width:100%;height:auto;min-width:0;border-radius:0;max-height:none}
.swap{position:relative;display:block;min-width:0;cursor:pointer;outline:none}.swap .alt{position:absolute;inset:0;width:100%;height:100%;opacity:0;transition:opacity .35s ease}
.swap:hover .alt,.swap:focus .alt,.swap:active .alt{opacity:1}@media(max-width:640px){.pic .row:has(.swap){flex-direction:column}.pic .row:has(.swap)>.swap{flex:none!important;width:100%}}@media(prefers-reduced-motion:reduce){.swap .alt{transition:none}}
.pic.inset{padding:clamp(24px,6vw,96px) clamp(24px,8vw,140px)}
.pic figcaption{margin-top:8px;color:var(--muted)}
.pstat{width:min(70vw,1100px);display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px var(--gut);align-items:stretch}
.pstat.pvid .shorts{width:auto;margin:0}.pstat.pvid{align-items:center}.pstat .pic{width:auto!important;margin:0}.pstat .pic .row>*{flex:1 1 auto!important}
.stats{margin:0;padding-left:clamp(16px,3.5vw,48px);display:flex;flex-direction:column;justify-content:flex-start}
.stats>div{border-top:1px solid var(--line);padding:clamp(20px,2.6vw,36px) 0 clamp(28px,3.4vw,48px)}
.stats dt{font-size:clamp(40px,5.2vw,76px);line-height:.9;letter-spacing:-.06em;font-weight:400;color:var(--ink)}
.stats dd{margin:12px 0 0;color:var(--muted);max-width:34ch;line-height:1.3}
.pcap{grid-column:1;margin:0;color:var(--muted)}
.imglink{display:block;min-width:0}.imglink img{display:block;width:100%;height:auto}.imglink:hover img{opacity:.92}
.stats.strip{width:min(70vw,1100px);flex-direction:row;padding-left:0;gap:var(--gut)}.stats.strip>div{flex:1 1 0;padding-bottom:0}
@media(max-width:640px){.pstat{width:100%;grid-template-columns:1fr}.stats{grid-row:3;margin-top:16px}.stats{padding-left:0}.pcap{grid-row:2}.stats.strip{width:100%;flex-direction:column;gap:0}.stats.strip>div{padding-bottom:20px}}
.sec.two .body{max-width:none;column-count:2;column-gap:40px}
.sec.two .body>*{break-inside:avoid}.sec.two .body:has(>.cols){column-count:1}.sec.two .cols{display:grid;grid-template-columns:1fr 1fr;gap:0 40px}.sec.two .grp{padding-bottom:20px}.sec.two .cols>div>.grp:last-child{padding-bottom:0}@media(max-width:900px){.sec.two .cols{display:flex;flex-direction:column}.sec.two .cols>div{display:contents}.sec.two .cols>div>.grp:last-child{padding-bottom:20px}}
.sec.two .body h3:first-child,.sec .body h3:first-child{margin-top:0}
@media(max-width:900px){.sec.two .body{column-count:1}}
@media(max-width:640px){.stack .pic{width:100%}}
.split{width:min(100%,1360px);display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2.2fr);gap:24px 48px;align-items:start}
.split .txt{position:sticky;top:64px}
.split h2{font:inherit;color:var(--muted);margin:0 0 10px}
.split .body{max-width:46ch}.split p{margin:0 0 12px}.split ul{margin:0 0 12px;padding-left:18px}.split li{margin-bottom:4px}.split h3{font:inherit;font-weight:500;margin:14px 0 4px}
.split .pics{display:grid;gap:16px}
.split strong,.sec strong{font-weight:500}.sec code{font:inherit}.split code{font:inherit}
.split figure{margin:0;width:auto}
.split .row{display:grid;gap:16px}
.split .r2 .row{grid-template-columns:1fr 1fr}.split .r2 img{aspect-ratio:4/3;object-fit:cover}.split .r3 .row{grid-template-columns:1fr 1fr 1fr}
.split img{display:block;width:100%;height:auto;max-height:none;border-radius:0}
.split figcaption{margin-top:6px;color:var(--muted)}
@media(max-width:820px){.split{grid-template-columns:1fr;width:100%}.split .txt{position:static}}
/* 2026-12-08: tools row is the last .sec in the stack, so it lines up with Impact / What I learned */
.next{max-width:1440px;margin:96px auto 0;padding:14px clamp(16px,3vw,40px) 64px;border-top:1px solid var(--line);display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
"""

JS = r"""
(function(){
  var root=document.documentElement,KEY='sk-theme';
  function get(){try{return localStorage.getItem(KEY)}catch(e){return null}}
  function set(v){try{localStorage.setItem(KEY,v)}catch(e){}}
  var saved=get(), dark=saved==='dark';  /* 2026-12-08: light by default; dark only if the visitor picked it with the toggle */
  root.setAttribute('data-theme',dark?'dark':'light');
  document.addEventListener('DOMContentLoaded',function(){
    var t=document.querySelector('.theme');
    if(t){t.setAttribute('aria-pressed',dark?'true':'false');t.addEventListener('click',function(){
      dark=!dark;root.setAttribute('data-theme',dark?'dark':'light');set(dark?'dark':'light');t.setAttribute('aria-pressed',dark?'true':'false');});}
    // filter
    var chips=[].slice.call(document.querySelectorAll('.chips button')),items=[].slice.call(document.querySelectorAll('[data-cat]'));
    chips.forEach(function(b){b.addEventListener('click',function(){
      chips.forEach(function(c){c.setAttribute('aria-pressed',c===b?'true':'false')});
      var cat=b.getAttribute('data-filter');
      items.forEach(function(i){i.hidden=!(cat==='all'||(cat==='selects'?i.hasAttribute('data-sel'):i.getAttribute('data-cat')===cat))});
      var g=document.getElementById('overview');if(g)g.classList.toggle('single',cat==='selects');});});
    // overview / list
    var views=[].slice.call(document.querySelectorAll('.views button'));
    views.forEach(function(b){b.addEventListener('click',function(){
      views.forEach(function(v){v.setAttribute('aria-pressed',v===b?'true':'false')});
      var v=b.getAttribute('data-view');
      document.getElementById('overview').hidden=v!=='overview';document.getElementById('list').hidden=v!=='list';});});
    // list view: show the cover next to the cursor
    if(window.matchMedia&&matchMedia('(hover: hover)').matches){
      var th=document.createElement('img');th.className='lthumb';th.alt='';document.body.appendChild(th);
      [].slice.call(document.querySelectorAll('.list tr[data-thumb]')).forEach(function(r){
        r.addEventListener('mouseenter',function(){th.src=r.getAttribute('data-thumb');th.classList.add('on');});
        r.addEventListener('mousemove',function(ev){var x=ev.clientX+24,y=ev.clientY-90;if(x+270>innerWidth)x=ev.clientX-284;th.style.left=x+'px';th.style.top=Math.max(8,y)+'px';});
        r.addEventListener('mouseleave',function(){th.classList.remove('on');});});
    }
    // hover loops (pointer devices only)
    if(window.matchMedia&&matchMedia('(hover: hover)').matches){
      [].slice.call(document.querySelectorAll('.card[data-loop]')).forEach(function(c){
        var v=null;
        c.addEventListener('mouseenter',function(){
          if(!v){v=document.createElement('video');v.muted=true;v.loop=true;v.playsInline=true;v.setAttribute('aria-hidden','true');v.src=c.getAttribute('data-loop');c.querySelector('.frame').appendChild(v);}
          var p=v.play();if(p&&p.catch)p.catch(function(){});c.classList.add('playing');});
        c.addEventListener('mouseleave',function(){if(v){v.pause();}c.classList.remove('playing');});});
    }
    // looping clips: respect reduced motion (show the still, with controls)
    if(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches){
      [].slice.call(document.querySelectorAll('video.clip')).forEach(function(v){v.removeAttribute('autoplay');v.pause();v.controls=true;});
    }
    // video facades: load the player only on click
    [].slice.call(document.querySelectorAll('.play[data-vimeo]')).forEach(function(b){
      b.addEventListener('click',function(){
        var f=document.createElement('iframe');
        f.src='https://player.vimeo.com/video/'+b.getAttribute('data-vimeo')+'?autoplay=1&title=0&byline=0&portrait=0&dnt=1&texttrack=false';
        f.allow='autoplay; fullscreen; picture-in-picture';f.allowFullscreen=true;f.title=b.getAttribute('aria-label');
        b.replaceWith(f);});});
    [].slice.call(document.querySelectorAll('.play[data-yt]')).forEach(function(b){
      b.addEventListener('click',function(){
        var id=b.getAttribute('data-yt');
        // Opened from disk (file://): YouTube refuses embeds without a site address (error 153), so open it on YouTube instead
        if(location.protocol==='file:'){window.open('https://www.youtube.com/watch?v='+id,'_blank','noopener');return;}
        var f=document.createElement('iframe');
        f.referrerPolicy='strict-origin-when-cross-origin';
        f.src='https://www.youtube-nocookie.com/embed/'+id+'?autoplay=1&rel=0&playsinline=1&iv_load_policy=3&modestbranding=1&cc_load_policy=0&origin='+encodeURIComponent(location.origin);
        f.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';f.allowFullscreen=true;f.title=b.getAttribute('aria-label');
        var c=b.getAttribute('data-crop');
        if(c){c=c.split(',');f.style.width=c[0]+'%';f.style.height=c[1]+'%';f.style.left=c[2]+'%';f.style.top=c[3]+'%';}
        b.replaceWith(f);});});
    // project page counter
    var figs=[].slice.call(document.querySelectorAll('.stack figure[data-i]')),n=document.getElementById('n');
    if(figs.length&&n&&'IntersectionObserver' in window){
      var io=new IntersectionObserver(function(es){es.forEach(function(en){if(en.isIntersecting)n.textContent=en.target.getAttribute('data-i');});},{rootMargin:'-45% 0px -45% 0px'});
      figs.forEach(function(f){io.observe(f)});
    }
  });
})();
"""

DOTS = [(149,29),(234.2,64.3),(269.5,149.5),(234.2,234.7),(149,270),(63.8,234.7),(28.5,149.5),(63.8,64.3)]
MARK = '<svg class="mark" width="36" height="36" viewBox="0 0 300 300" aria-hidden="true"><g fill="currentColor">' + "".join(f'<circle cx="{x}" cy="{y}" r="19.5"/>' for x, y in DOTS) + "</g></svg>"
SUN = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'

def grp(h):
    """2026-12-08: two-column sections with ### subheadings. Each subheading + its text is one group; groups stay in
    reading order and split once into two fixed columns (balanced by word count), so the layout is the same at
    every width. On narrow screens the columns dissolve and groups show in their original order."""
    if "<h3" not in h: return h
    parts = [x for x in re.split(r"(?=<h3)", h) if x.strip()]
    lead = "" if parts[0].startswith("<h3") else parts.pop(0)
    words = [len(re.sub(r"<[^>]+>", " ", x).split()) for x in parts]
    # chronological: groups stay in order; split once, where the longer column is shortest (ties go left)
    k = min(range(1, len(parts) + 1) if len(parts) > 1 else [1], key=lambda k: (max(sum(words[:k]), sum(words[k:])), -k))
    cols = [[f'<div class="grp">{x}</div>' for x in parts[:k]], [f'<div class="grp">{x}</div>' for x in parts[k:]]]
    return lead + '<div class="cols">' + "".join(f"<div>{''.join(c)}</div>" for c in cols) + "</div>"

def mdlinks(t):
    """2026-12-08: [text](url) in the About paragraph becomes an outbound link; everything else is escaped."""
    out, pos = "", 0
    for m in re.finditer(r"\[([^\]]+)\]\((https?://[^)]+)\)", t):
        out += e(t[pos:m.start()]) + f'<a href="{e(m.group(2))}" target="_blank" rel="noopener">{e(m.group(1))}</a>'; pos = m.end()
    return out + e(t[pos:])

def bold(t):
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", e(t))

def head(title, depth):
    up = "../" * depth
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(SITE['making'])}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist:wght@400..500&display=swap">
<link rel="icon" href="{up}favicon.svg" type="image/svg+xml"><link rel="icon" href="{up}favicon-32.png" sizes="32x32" type="image/png"><link rel="apple-touch-icon" href="{up}apple-touch-icon.png">
<link rel="stylesheet" href="{up}assets/style.css"><script src="{up}assets/app.js"></script></head><body>"""

IC_IG = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4.2"/><circle cx="17.3" cy="6.7" r="1" fill="currentColor" stroke="none"/></svg>'
IC_LI = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><rect x="2.5" y="2.5" width="19" height="19" rx="3" fill="currentColor"/><path d="M7.2 10v7M7.2 7.2v.01M11 17v-7M11 13.2c0-1.9 1.2-3.2 2.9-3.2 1.6 0 2.6 1.1 2.6 3V17" fill="none" stroke="var(--bg)" stroke-width="1.9" stroke-linecap="round"/></svg>'
IC_AR = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M12 3.5v17M4.6 7.75l14.8 8.5M4.6 16.25l14.8-8.5"/></svg>'

def navlinks(up, cur):
    items = [("Work", f"{up}index.html"), ("About", f"{up}about/index.html")]
    out = "".join(f'<a href="{h}"' + (' aria-current="page"' if n.lower() == cur or (n == "Work" and cur == "home") else '') + f'>{n}</a>' for n, h in items)
    # 2026-12-13: "Contact" replaced by social icons (Tyler's feedback: make reaching out the obvious next step)
    soc = "".join(f'<a class="soc" href="{e(u)}" target="_blank" rel="noopener" aria-label="{l}" title="{l}">{ic}</a>' for l, u, ic in
                  (("Instagram", SITE["instagram"], IC_IG), ("LinkedIn", SITE["linkedin"], IC_LI), ("Are.na", SITE["arena"], IC_AR)))
    return f'<nav class="nav" aria-label="Site">{out}<span class="socs">{soc}</span><button type="button" class="theme" aria-label="Dark mode" aria-pressed="false">{SUN}</button></nav>'

def footer():
    return f"""<footer><span>© {e(SITE['name'])}</span></footer>"""

# ---- client logos: one-line marquee in About (track holds two copies, slides -50%)
_p = os.path.join(WEB, "_site", "clients2.svg")
_svg = open(_p).read() if os.path.exists(_p) else ""
def _copy(svg, n, hidden):
    svg = re.sub(r'id="(\w+)"', lambda m: f'id="{m.group(1)}{n}"', svg)
    svg = re.sub(r'url\(#(\w+)\)', lambda m: f'url(#{m.group(1)}{n})', svg)
    return svg.replace('<svg ', '<svg aria-hidden="true" ', 1) if hidden else svg
LOGOS = ('<div class="marquee"><div class="track">' + _copy(_svg, 1, False) + _copy(_svg, 2, True) + '</div></div>') if _svg else ""
NOLOGO = [c for c in SITE['clients'] if c not in ("Google","Cadillac","Canon","LG","Levi's","jack.org")]

# ---- index
counts = {c: sum(1 for w in works if w["category"] == c) for c in FILTERS}
chips = '<button type="button" data-filter="selects" aria-pressed="true">Selects<sup>' + str(sum(1 for w in works if w["slug"] in SELECTS)) + '</sup></button><button type="button" data-filter="all" aria-pressed="false">All<sup>' + str(len(works)) + "</sup></button>" + "".join(
    f'<button type="button" data-filter="{e(c)}" aria-pressed="false">{e(c)}<sup>{counts[c]}</sup></button>' for c in FILTERS if counts[c])
cards = "".join(f"""
<a class="card" href="work/{w['slug']}/index.html" data-cat="{e(w['category'])}"{' data-sel="1"' if w['slug'] in SELECTS else ' hidden'}{' data-loop="img/'+w['slug']+'/loop.mp4?v='+str(int(os.path.getmtime(os.path.join(WEB,w['slug'],'loop.mp4'))))+'"' if w['loop'] else ''}>
 <div class="frame"><img src="img/{w['slug']}/{w['cover']}" alt="{e(w['title'])}" loading="lazy"></div>
 <div class="cap"><span class="y">{e(w['year'])}</span><span class="t">{e(w['title'])}</span></div>
</a>""" for w in works)
rowsx = "".join(f"""<tr data-cat="{e(w['category'])}"{' data-sel="1"' if w['slug'] in SELECTS else ' hidden'} data-thumb="img/{w['slug']}/{w['cover']}"><td><a href="work/{w['slug']}/index.html">{e(w['title'])}</a></td><td class="hide-s">{e(w['client'])}</td><td class="hide-s">{e(w['category'])}</td><td>{e(w['year'])}</td></tr>""" for w in works)
index = head(SITE["name"], 0) + f"""
<div class="wrap">
<header class="hb">
 <div class="hbar"><a class="brand" href="index.html">{MARK}<span>{e(SITE['name'])}</span></a>
 {navlinks("", "home")}</div>
 <div class="hero">
  <p class="st">{e(SITE['making'])}</p>
  <p class="sub">{e(SITE['based'])}, since {e(SITE['since'])}.</p>
  <p class="para">{bold(SITE['intro'])}</p>
 </div>
</header>
<main>
<div class="bar"><div class="brow"><span class="blab" aria-hidden="true">Index:</span><nav class="chips" aria-label="Filter work">{chips}</nav></div>
<div class="brow"><span class="blab" aria-hidden="true">View:</span><div class="views" role="group" aria-label="View"><button type="button" data-view="overview" aria-pressed="true" aria-label="Grid" title="Grid"><svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><rect x="1" y="1" width="6" height="6"/><rect x="9" y="1" width="6" height="6"/><rect x="1" y="9" width="6" height="6"/><rect x="9" y="9" width="6" height="6"/></svg></button><button type="button" data-view="list" aria-pressed="false" aria-label="List" title="List"><svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><rect x="1" y="2" width="14" height="2"/><rect x="1" y="7" width="14" height="2"/><rect x="1" y="12" width="14" height="2"/></svg></button></div></div></div>
<section id="overview" class="grid single">{cards}</section>
<section id="list" hidden><table class="list"><thead><tr><th>Title</th><th class="hide-s">Client</th><th class="hide-s">Category</th><th>Year</th></tr></thead><tbody>{rowsx}</tbody></table></section>
<section class="info" id="contact"><h2>Contact</h2><div class="links">
 <a href="{e(SITE['linkedin'])}">LinkedIn ↗</a><a href="{e(SITE['instagram'])}">Instagram ↗</a><a href="{e(SITE['arena'])}">Are.na ↗</a>
</div></section>
</main>
{footer()}
</div></body></html>"""
ABOUT_HTML = f"""<section class="info" id="about"><h2>About</h2><div class="aboutwrap"><div class="abouttxt">
 <p class="open"><i></i>{e(SITE['status'])}</p>
 <p class="para">{mdlinks(SITE['about'])}</p>
 <dl class="lead">{"".join(f"<div><dt>{e(h)}</dt><dd>{e(t)}</dd></div>" for h, t in SITE['lead'])}</dl>
 <h3>Select clients</h3>{LOGOS}
 <h3>Recognition</h3><ul class="recog">{''.join(('<li><a href="'+e(x[1])+'">'+e(x[0])+' ↗</a></li>') if isinstance(x, tuple) else '<li>'+e(x)+'</li>' for x in SITE['recognition'])}</ul></div>
 <div class="photo"><div class="ph"><img src="../img/{e(SITE['photo'])}" alt="Sanjeev Kugan, seated on a wooden stool" loading="lazy"></div><p class="credit">Photo: <a href="{e(SITE['photo_credit'][1])}" target="_blank" rel="noopener">{e(SITE['photo_credit'][0])} ↗</a></p></div>
</div></section>
"""
EXP_HTML = f"""<section class="info" id="experience"><h2>Experience</h2><div><ul class="exp">{"".join(f"<li><span>{e(r)}</span><span>{e(org)}</span><span>{e(y)}</span></li>" for r, org, y in SITE['experience'])}</ul></div></section><section class="info" id="education"><h2>Education</h2><div><ul class="exp">{"".join(f"<li><span>{e(r)}</span><span>{e(org)}</span><span>{e(y)}</span></li>" for r, org, y in SITE['education'])}</ul></div></section>"""
CONTACT_HTML = f"""<section class="info" id="contact"><h2>Contact</h2><div class="links">
 <a href="{e(SITE['linkedin'])}">LinkedIn ↗</a><a href="{e(SITE['instagram'])}">Instagram ↗</a><a href="{e(SITE['arena'])}">Are.na ↗</a>
</div></section>"""
about_page = head(f"About · {SITE['name']}", 1) + f"""
<div class="wrap">
<header class="hb">
 <div class="hbar"><a class="brand" href="../index.html">{MARK}<span>{e(SITE['name'])}</span></a>
 {navlinks("../", "about").replace('href="../about/index.html#contact"','href="#contact"').replace('href="../about/index.html"','href="index.html"')}</div>
</header>
<main class="aboutpage">
{ABOUT_HTML}{EXP_HTML}{CONTACT_HTML}
</main>
{footer()}
</div></body></html>"""
os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
if os.path.isdir(os.path.join(WEB, "_site", "fonts")): shutil.copytree(os.path.join(WEB, "_site", "fonts"), os.path.join(OUT, "assets", "fonts"), dirs_exist_ok=True)
shutil.copy2(os.path.join(WEB, "_site", SITE["photo"]), os.path.join(OUT, "img", SITE["photo"]))
open(os.path.join(OUT, "index.html"), "w").write(index)
os.makedirs(os.path.join(OUT, "about"), exist_ok=True)
open(os.path.join(OUT, "about", "index.html"), "w").write(about_page)
open(os.path.join(OUT, "assets", "style.css"), "w").write(CSS + components.CSS + moodboard.CSS + planboard.CSS)
# ---- browser icon (2026-12-07): the dot ring, dots enlarged (r 19.5 -> 30) so they survive at 16px
FAV_R = 32  # bigger dots on a tighter ring than the header mark, so they read at 16px
FAV_DOTS = [(150 + 116 * math.sin(i * math.pi / 4), 150 - 116 * math.cos(i * math.pi / 4)) for i in range(8)]
open(os.path.join(OUT, "favicon.svg"), "w").write(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300"><style>circle{fill:#005dcc}'
    '@media(prefers-color-scheme:dark){circle{fill:#0a7aff}}</style>'
    + "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{FAV_R}"/>' for x, y in FAV_DOTS) + "</svg>")
def _fav_png(px, bg=None, pad=0.0):
    from PIL import Image as _I, ImageDraw as _D
    k = 8; big = px * k
    im = _I.new("RGBA", (big, big), bg or (0, 0, 0, 0)); d = _D.Draw(im)
    sc = big * (1 - 2 * pad) / 300; off = big * pad
    for x, y in FAV_DOTS:
        cx, cy, r = off + x * sc, off + y * sc, FAV_R * sc
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 93, 204, 255))
    return im.resize((px, px), _I.LANCZOS)
_fav_png(32).save(os.path.join(OUT, "favicon-32.png"))
_fav_png(180, bg=(235, 227, 212, 255), pad=0.16).save(os.path.join(OUT, "apple-touch-icon.png"))
open(os.path.join(OUT, "assets", "app.js"), "w").write(JS)
open(os.path.join(OUT, "assets", "moodboard.js"), "w").write(moodboard.JS)
open(os.path.join(OUT, "assets", "planboard.js"), "w").write(planboard.JS)

# ---- project pages
for i, w in enumerate(works):
    components.IMG = f"../../img/{w['slug']}/"  # 2026-12-08: card images (":::cards ... | img:file.jpg")
    nxt = works[(i + 1) % len(works)]
    vids, secs, _order = w["content"]
    pics = w["images"] if w["images"] else ([] if vids else [w["cover"]])
    total = len(pics)
    def fig(k, p): return f'<figure data-i="{k}"><img src="../../img/{w["slug"]}/{p}" alt="{e(w["title"])}, image {k} of {total}" loading="{"eager" if k==1 else "lazy"}"></figure>'
    def vid(v):
        vid_id, short, cap, _ = v
        short = short or vid_id in w.get("portrait", ())
        host = "vimeo" if vid_id.isdigit() else "yt"
        poster = f"../../img/{w['slug']}/poster_{vid_id}.jpg"
        g = w["geo"].get(vid_id)
        if g:
            fw, fh, l, t, r, b = g; cw, ch = r - l, b - t
            ar = f"{cw}/{ch}"
            crop = "" if vid_id in w.get("native", ()) else f'data-crop="{100*fw/cw:.3f},{100*fh/ch:.3f},{-100*l/cw:.3f},{-100*t/ch:.3f}"'
        else:
            ar, crop = ("9/16" if short else "16/9"), ""
        return (f'<figure class="vid{" short" if short else ""}"><div class="vframe" style="aspect-ratio:{ar}"><button type="button" class="play" data-{host}="{vid_id}" {crop} aria-label="Play video: {e(cap or w["title"])}">'
                f'<img src="{poster}" alt="" loading="lazy"><span class="pbtn" aria-hidden="true">▶</span></button></div>'
                + (f'<figcaption>{e(cap)}</figcaption>' if cap else '') + '</figure>')
    def vrow(group):
        if not group: return ""
        isshort = lambda v: v[1] or v[0] in w.get("portrait", ())
        wide = [v for v in group if not isshort(v)]; short = [v for v in group if isshort(v)]
        def _ar(v):
            if v[3]: a, b = v[3].split(":"); return float(a) / float(b)
            g = w["geo"].get(v[0])
            return ((g[4]-g[2]) / (g[5]-g[3])) if g else (9/16 if isshort(v) else 16/9)
        if len(wide) == 1 and len(short) == 1:  # one wide + one vertical: side by side, equal height
            return '<div class="vpair">' + "".join(f'<div style="flex:{_ar(v):.4f} 1 0">{vid(v)}</div>' for v in (wide[0], short[0])) + '</div>'
        out = "".join(vid(v) for v in wide)
        if len(short) == 1 and short[0][0] in FULL_VIDS:  # "~full": fill the column width
            out += '<div class="shorts one" style="grid-template-columns:minmax(0,1fr)">' + vid(short[0]) + "</div>"
        elif len(short) == 1:  # one vertical video: cap its height to the screen
            g = w["geo"].get(short[0][0]); ar = ((g[4]-g[2]) / (g[5]-g[3])) if g else 9/16
            out += f'<div class="shorts one" style="grid-template-columns:minmax(0,calc(85vh * {ar:.4f}));justify-content:center">' + vid(short[0]) + "</div>"
        elif short and len({round(_ar(v), 3) for v in short}) > 1:
            out += '<div class="vpair">' + "".join(f'<div style="flex:{_ar(v):.4f} 1 0">{vid(v)}</div>' for v in short) + '</div>'
        elif short: out += f'<div class="shorts" style="grid-template-columns:repeat({min(len(short),4)},minmax(0,1fr))">' + "".join(vid(v) for v in short) + "</div>"
        return out
    order = w["content"][2]
    explicit = any(k == "sec" and b[2] for k, b in order)
    if explicit: pics, total = [], 0
    items = [fig(k, p) for k, p in enumerate(pics, 1)]
    nsec = sum(1 for k, _ in order if k == "sec")
    per = -(-len(items) // nsec) if (items and nsec) else 0
    blocks, pend, si = "", [], 0
    for k, x in order:
        if k == "video": pend.append(x); continue
        if k == "break": blocks += vrow(pend); pend = []; continue
        blocks += vrow(pend); pend = []
        if k in ("moodboard", "planboard"):  # full width, so it sits between two .stack columns
            blocks += '</div>' + (moodboard if k == "moodboard" else planboard).render(ROOT, w["slug"], x) + f'<div class="stack{" fullw" if w["slug"] in FULLW else ""}">'; continue
        if si > 0: blocks += "".join(items[(si-1)*per:si*per])
        if len(x) > 2 and x[2]:
            from PIL import Image as _I
            # Diagram sections read text-first: heading + first paragraph above the component, the rest below.
            # Sections that open with images (artefacts) keep image-first.
            textfirst = x[2][0][0] in (["__comp__"], ["__vid__"], ["__archive__"])  # an ~inrow video (or an archive grid) first also reads text-first
            textfirst = textfirst or (x[2][0][0] == ["__stats__"] and x[2][0][2] in ("under", "after"))
            rest_html = x[1]
            if textfirst:
                m_ = re.match(r"\s*(<(p|ul|ol)\b[^>]*>.*?</\2>)(.*)$", x[1], re.S)
                lede_html, rest_html = (m_.group(1), m_.group(3)) if m_ else (x[1], "")
                if x[2][0][0] == ["__stats__"] and x[2][0][2] == "after": lede_html, rest_html = x[1], ""
                if x[0] or lede_html.strip(): blocks += f'<section class="sec lede"><h2>{e(x[0])}</h2><div class="body">{lede_html}</div></section>'
            blocks += '<div class="picset">'
            rows_ = list(x[2])
            for ri, (row, cap, inset) in enumerate(rows_):
                if row == ["__archive__"]:
                    items_ = json.load(open(os.path.join(WEB, w["slug"], cap)))
                    base_ = f'../../img/{w["slug"]}/{os.path.dirname(cap)}/'
                    cells_ = ""; PLAY_ = '<span class="arc-play" aria-hidden="true">▶</span>'
                    for ai_, it_ in enumerate(items_):
                        isv_ = it_["f"].endswith(".mp4"); th_ = base_ + (it_.get("poster") or it_["f"])
                        cells_ += (f'<button type="button" class="arc-t" data-i="{ai_}" data-src="{e(base_ + it_["f"])}" data-kind="{"v" if isv_ else "i"}" data-poster="{e(th_)}" data-cap="{e(it_.get("cap", ""))}" aria-label="Open {e(it_.get("cap", "image"))}">'
                                   f'<img src="{e(th_)}" alt="" loading="lazy">{PLAY_ if isv_ else ""}</button>')
                    blocks += f'<div class="arc"><div class="arc-g">{cells_}</div><p class="arc-n">{len(items_)} photos and clips · click to open</p></div>' + ARC_LB
                    continue
                if row == ["__comp__"]:
                    blocks += components.render(*cap); continue
                if row == ["__vid__"]:
                    # 2026-12-10: one video followed by a stats line -> the stats sit beside it (like a single image)
                    if len(cap) == 1 and ri + 1 < len(rows_) and rows_[ri+1][0] == ["__stats__"]:
                        items_ = [t.split("=", 1) for t in rows_[ri+1][1].split("|") if "=" in t]
                        dl_ = "".join(f'<div><dt>{e(n.strip())}</dt><dd>{e(l.strip())}</dd></div>' for n, l in items_)
                        blocks += f'<div class="pstat pvid">{vrow(cap)}<dl class="stats">{dl_}</dl></div>'; continue
                    blocks += vrow(cap); continue
                if row == ["__stats__"]:
                    # beside a single image above it (handled there); otherwise a full-width strip
                    if ri > 0 and rows_[ri-1][0] not in (["__stats__"], ["__comp__"], ["__vid__"]) and len(rows_[ri-1][0]) == 1: continue
                    if ri > 0 and rows_[ri-1][0] == ["__vid__"] and len(rows_[ri-1][1]) == 1: continue  # drawn beside that video
                    items_ = [t.split("=", 1) for t in cap.split("|") if "=" in t]
                    blocks += '<dl class="stats strip">' + "".join(f'<div><dt>{e(n.strip())}</dt><dd>{e(l.strip())}</dd></div>' for n, l in items_) + '</dl>'
                    continue
                nxt_ = ri + 1 < len(rows_) and rows_[ri+1][0] == ["__stats__"]
                stats_ = rows_[ri+1][1] if nxt_ and len(row) == 1 else ""
                cells = ""
                lnk_ = next((f' · <a href="{e(IMG_LINKS[f])}" target="_blank" rel="noopener">{"Open the PDF" if IMG_LINKS[f].lower().endswith(".pdf") else ("Watch on Instagram" if "/reel/" in IMG_LINKS[f] or w["slug"] != "canon-canada" else "View on Instagram")} ↗</a>' for f in row if f in IMG_LINKS), "")
                for f in row:
                    still = f[:-4] + ".jpg" if f.endswith(".mp4") else f
                    iw, ih = _I.open(os.path.join(WEB, w["slug"], still)).size
                    if f.endswith("_film.mp4"):  # a film with sound: normal player, loads on click; needs a same-named .jpg still
                        cells += (f'<video class="film" style="flex:{iw/ih:.4f} 1 0;aspect-ratio:{iw}/{ih}" src="../../img/{w["slug"]}/{f}" poster="../../img/{w["slug"]}/{still}" '
                                  f'controls playsinline preload="none" aria-label="{e(w["title"])}: {e(cap or "film")}"></video>')
                        continue
                    if f.endswith(".mp4"):  # silent looping clip, plays like a GIF; needs a same-named .jpg still
                        cells += (f'<video class="clip" style="flex:{iw/ih:.4f} 1 0;aspect-ratio:{iw}/{ih}" src="../../img/{w["slug"]}/{f}" poster="../../img/{w["slug"]}/{still}" '
                                  f'autoplay muted loop playsinline preload="metadata" aria-label="{e(w["title"])}: {e(cap or x[0] or "screen recording")}"></video>')
                        continue
                    img_ = f'<img style="flex:{iw/ih:.4f} 1 0" src="../../img/{w["slug"]}/{f}" alt="{e(w["title"])}: {e(x[0])}" loading="lazy">'
                    if f in IMG_MOBILE:
                        img_ = f'<picture style="display:contents"><source media="(max-width:640px)" srcset="../../img/{w["slug"]}/{IMG_MOBILE[f]}">' + img_ + '</picture>'
                    if f in IMG_HOVER:
                        img_ = (f'<span class="swap" style="flex:{iw/ih:.4f} 1 0" tabindex="0">' + img_.replace(f'style="flex:{iw/ih:.4f} 1 0" ', '')
                                + f'<img class="alt" src="../../img/{w["slug"]}/{IMG_HOVER[f]}" alt="" aria-hidden="true" loading="lazy"></span>')
                    if f in IMG_LINKS:
                        img_ = (f'<a class="imglink" style="flex:{iw/ih:.4f} 1 0" href="{e(IMG_LINKS[f])}" target="_blank" rel="noopener" '
                                f'aria-label="{e(cap or x[0])}: open on Instagram">' + img_.replace(f'style="flex:{iw/ih:.4f} 1 0" ', '') + '</a>')
                    cells += img_
                fig_ = (f'<figure class="pic{" inset" if inset else ""}"><div class="row">{cells}</div>'
                           + (f"<figcaption>{e(cap)}{lnk_}</figcaption>" if cap else "") + "</figure>")
                if stats_:
                    items_ = [t.split("=", 1) for t in stats_.split("|") if "=" in t]
                    dl_ = "".join(f'<div><dt>{e(n.strip())}</dt><dd>{e(l.strip())}</dd></div>' for n, l in items_)
                    fig_ = (f'<div class="pstat"><figure class="pic"><div class="row">{cells}</div></figure><dl class="stats">{dl_}</dl>'
                            + (f'<p class="pcap">{e(cap)}{lnk_}</p>' if cap else '') + '</div>')
                blocks += fig_
            blocks += '</div>'
            nwords = len(re.sub(r"<[^>]+>", " ", rest_html).split())
            if textfirst:
                if rest_html.strip(): blocks += f'<section class="sec rest{" two" if nwords > 70 else ""}"><h2></h2><div class="body">{grp(rest_html) if nwords > 70 else rest_html}</div></section>'
            elif x[0] or x[1].strip(): blocks += f'<section class="sec{" two" if nwords > 70 else ""}"><h2>{e(x[0])}</h2><div class="body">{grp(x[1]) if nwords > 70 else x[1]}</div></section>'
        else:
            # 2026-12-10: a text-only section with ### subheads keeps the two-column layout (We are the city: Process)
            nw_ = len(re.sub(r"<[^>]+>", " ", x[1]).split()); two_ = "<h3" in x[1] and nw_ > 70
            blocks += f'<section class="sec{" two" if two_ else ""}"><h2>{e(x[0])}</h2><div class="body">{grp(x[1]) if two_ else x[1]}</div></section>'
        si += 1
    blocks += vrow(pend)
    blocks += "".join(items[(si-1)*per:] if si else items)
    figs = blocks
    counter = (' · <span id="n">1</span>/' + str(total)) if total else ""
    intro = f"<dd class=\"lead\">{e(w['blurb'])}</dd>"
    intro += f"<dt>Role</dt><dd>{e(w['role_detail'] or w['role'])}</dd>"
    if w["deliverables"]: intro += f"<dt>Deliverables</dt><dd>{e(w['deliverables'])}</dd>"
    if w["timeline"]: intro += f"<dt>Timeline</dt><dd>{e(w['timeline'])}</dd>"
    if w["metric"]: intro += f"<dt>Impact</dt><dd>{e(w['metric'])}</dd>"
    if w["tags"]: intro += f"<dt>Tags</dt><dd>{e(w['tags'])}</dd>"
    if w["credits"]:
        def linkify(t):
            out, pos = "", 0
            for m in re.finditer(r"\[([^\]]+)\]\((https?://[^)]+)\)", t):
                out += e(t[pos:m.start()]) + f'<a href="{e(m.group(2))}">{e(m.group(1))}</a>'; pos = m.end()
            return out + e(t[pos:])
        cr = "".join(f"<li>{linkify(c.strip())}</li>" for c in w["credits"].split(" · ") if c.strip())
        intro += f'<dt class="cr">Credits</dt><dd class="cr"><ul>{cr}</ul></dd>'
    if w["proof"]:
        local_pdf = w["proof"].lower().endswith(".pdf") and "://" not in w["proof"]
        href = f'../../img/{w["slug"]}/{w["proof"]}' if local_pdf else w["proof"]
        label = w.get("proof_dd") or ("PDF" if local_pdf else re.sub(r"^https?://(www\.)?", "", w["proof"]).rstrip("/"))
        more = "".join('<br><a href="' + e(u) + '" target="_blank" rel="noopener">' + e(l or re.sub(r"^https?://(www\.)?", "", u).rstrip("/")) + ' ↗</a>' for u, l in w.get("proof_more", []) if u)
        intro += f'<dt>{e(w["proof_dt"])}</dt><dd><a href="{e(href)}" target="_blank" rel="noopener">{e(label)} ↗</a>{more}</dd>'
    sub = CAMPAIGN.get(w["slug"], "") if w["client"].lower() in w["title"].lower() else w["client"]
    page = head(f"{w['title']} · {SITE['name']}", 2) + f"""
<div class="sticky"><div class="in"><a class="brand" href="../../index.html">{MARK}<span>{e(SITE['name'])}</span></a>
<span class="tm"><span class="t">{e(w['title'])}</span><span class="meta">{(e(sub) + " · ") if sub else ""}{e(w['year'])}{counter}</span></span>
{navlinks("../../", "")}</div></div>
<main><dl class="intro">{intro}</dl><div class="stack{" fullw" if w["slug"] in FULLW else ""}">{figs}{('<section class="sec tools"><h2>Tools</h2><div class="body">' + e(w["tools"]) + '</div></section>') if w["tools"] else ""}</div></main>
<nav class="next"><a href="../../index.html">← All work</a><a href="../{nxt['slug']}/index.html">Next: {e(nxt['title'])} →</a></nav>
<div class="wrap" style="padding-top:0">{footer()}</div></body></html>"""
    d = os.path.join(OUT, "work", w["slug"]); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w").write(page)

# ---- lean images (2026-12-04): every jpg/png in site/img becomes WebP, max 2400px wide; pages are rewritten to match
from PIL import Image
MAXW, Q = 2400, 82
before = after = 0
for dp, _, fs in os.walk(os.path.join(OUT, "img")):
    for f in fs:
        if not f.lower().endswith((".jpg", ".jpeg", ".png")): continue
        src = os.path.join(dp, f); before += os.path.getsize(src)
        im = Image.open(src)
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") and "transparency" in im.info or im.mode in ("RGBA", "LA") else "RGB")
        if im.width > MAXW: im = im.resize((MAXW, round(im.height * MAXW / im.width)), Image.LANCZOS)
        dst = os.path.splitext(src)[0] + ".webp"
        im.save(dst, "WEBP", quality=Q, method=6); after += os.path.getsize(dst)
        try: os.remove(src)
        except OSError: pass  # some chats can't delete files; a leftover jpg is harmless (pages point at the .webp, site/ is never committed)
_ref = re.compile(r"(img/[^\"'()\s]+?)\.(?:jpe?g|png)\b", re.I)
for dp, _, fs in os.walk(OUT):
    for f in fs:
        if not f.endswith((".html", ".css", ".js")): continue
        fp = os.path.join(dp, f); t = open(fp).read(); n = _ref.sub(r"\1.webp", t)
        if n != t: open(fp, "w").write(n)
print(f"Images: {before/1e6:.1f}MB -> {after/1e6:.1f}MB as WebP")
print(f"Built {len(works)} works into site/:", ", ".join(w["slug"] for w in works))
