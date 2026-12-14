"""Live HTML diagram components for content/<slug>.md (added 2026-12-02, v3 same day).

Write a block between ":::name" and ":::" inside a section. It renders above the section text, like an image row.
Styling uses the site's own tokens (--line, --ink, --muted, --bg) with white cards; light and dark both work.
Sizing follows Sanjeev's one-team_approach / _challenge / _flow references: white cards, generous padding,
small letterspaced labels, large line icons, equal boxes per row.

  :::rule      a divider line between two blocks (no content)
  :::cards     one card per line:  icon:name | Label | Title | Body | img:file.jpg   (Label optional: use "-"; icons: folder calendar two scatter cap risk; img optional, sits under the title)
  :::compare   one card per line:  Label | Title | tag, tag, tag          (a leading * darkens a card)
  :::flow      one step per line:  Title | note | body | caption          (body items split by ";":
                                    `x` chip, `!x` dark chip, `~x` faint chip, "#Label ~ note" starts a panel, "↓" arrow, other text = note)
  :::steps     one step per line:  Title | body                           (leading * = highlighted; last line "groups: 3=text | 2=text")
  :::calendar  "legend: SL=#hex | Choose=#hex"; then  Day | Channel: task | Channel: task
  :::org       first line: Title | note; then  - Unit  /  - *Unit (highlighted)  /    - Child | count | note
  :::loop      [icon:name |] Left title | note ;; arrow label | arrow note ;; [icon:name |] Right title | note ;; back label
  :::swatches  one per line:  Name | #hex | use
Any block may end with "caption: text".
"""
import html, re

e = lambda s: html.escape(s, quote=True)

ICONS = {
    "folder": '<path d="M3 7h6.5l2 2.3H21V19H3z"/><path d="M6 13h8M6 15.8h5" opacity=".5"/>',
    "calendar": '<rect x="3.5" y="5.5" width="17" height="14" rx="1.5"/><path d="M3.5 10h17M8 3.5v4M16 3.5v4"/><path d="M8 13.5h.01M12 13.5h.01M16 13.5h.01M8 16.5h.01M12 16.5h.01" stroke-width="2.2"/>',
    "two": '<circle cx="9" cy="12" r="6"/><circle cx="15" cy="12" r="6"/>',
    "scatter": '<circle cx="6" cy="15" r="1.2" fill="currentColor"/><circle cx="10" cy="9" r="1" fill="currentColor" opacity=".55"/><circle cx="12.5" cy="13.5" r="1.3" fill="currentColor"/><circle cx="17" cy="8" r="1" fill="currentColor" opacity=".55"/><circle cx="8" cy="17.5" r=".8" fill="currentColor" opacity=".55"/>',
    "cap": '<rect x="2.5" y="9.5" width="18" height="5" rx="2.5"/><rect x="4.3" y="11.2" width="12" height="1.6" rx=".8" fill="currentColor"/><path d="M18.5 7.5v9"/>',
    "cloud": '<path d="M7 18.5h10.5a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 7.4 9.1 4.75 4.75 0 0 0 7 18.5z"/><path d="M9.5 15h5" opacity=".5"/>',
    "hdd": '<rect x="3" y="6.5" width="18" height="11" rx="2"/><path d="M3 13.5h18" opacity=".5"/><circle cx="17.2" cy="15.5" r=".9" fill="currentColor"/><circle cx="14.4" cy="15.5" r=".9" fill="currentColor" opacity=".5"/>',
    "handoff": '<path d="M4 8h11.5M12.5 5l3 3-3 3"/><path d="M20 16H8.5M11.5 13l-3 3 3 3"/>',
    "risk": '<circle cx="12" cy="12" r="6.5" stroke-dasharray="2 2.2" opacity=".6"/><circle cx="12" cy="5.5" r="1.3" fill="currentColor"/><circle cx="6.4" cy="15.3" r="1.1" fill="currentColor" opacity=".6"/><circle cx="17.6" cy="15.3" r="1.1" fill="currentColor" opacity=".6"/>',
}
def icon(name):
    p = ICONS.get(name, "")
    return f'<svg class="c-ic" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round">{p}</svg>' if p else ""

def chip(t, block=False):
    kind = " is-dark" if t.startswith("!") else (" is-faint" if t.startswith("~") else "")
    t = t.lstrip("!~")
    return f'<code class="c-chip{kind}{" is-block" if block else ""}">{e(t).replace("_", "_<wbr>")}</code>'

def inline(s):
    """`code` -> chip, **bold**."""
    out = []
    for part in re.split(r"(`[^`]+`)", s):
        if part.startswith("`") and part.endswith("`"): out.append(chip(part[1:-1]))
        else: out.append(re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e(part)))
    return "".join(out)

IMG = ""  # set by build.py per project: path prefix for card images

def split(line): return [x.strip() for x in line.split(" | ")]

def render(name, lines):
    lines = [l for l in lines if l.strip()]
    cap = ""
    if lines and lines[-1].lower().startswith("caption:"): cap = lines.pop()[8:].strip()
    if name == "rule": return '<hr class="c-rule">'  # 2026-12-08: a divider between two blocks in one section
    fn = {"kit": kit, "cards": cards, "compare": compare, "flow": flow, "steps": steps, "calendar": calendar, "org": org, "loop": loop, "swatches": swatches}.get(name)
    if not fn: return f"<!-- unknown component {e(name)} -->"
    return f'<figure class="c c--{name}">{fn(lines)}' + (f'<figcaption>{inline(cap)}</figcaption>' if cap else "") + "</figure>"

def kit(lines):
    """2026-12-14: a horizontal row of product cut-outs (transparent PNGs), bottoms aligned, name + note under each.
    One item per line:  img:file.png | Name | note"""
    out = ""
    for l in lines:
        p = split(l); f = p.pop(0)[4:].strip() if p and p[0].startswith("img:") else ""
        name, note = (p + ["", ""])[:2]
        out += (f'<div class="c-kit-i"><div class="c-kit-ph"><img src="{e(IMG + f)}" alt="{e(name)}" loading="lazy"></div>'
                f'<p class="c-kit-n">{inline(name)}</p>' + (f'<p class="c-kit-s">{inline(note)}</p>' if note else "") + '</div>')
    return f'<div class="c-kit" style="--n:{len(lines)}">{out}</div>'

def cards(lines):
    groups = take_groups(lines)
    out = ""
    # 2026-12-03: if any card in the row has a label, unlabelled cards keep an empty label line so titles align
    any_label = any((split(x)[1:] if split(x)[0].startswith("icon:") else split(x))[0] not in ("-", "") and len(split(x)) - split(x)[0].startswith("icon:") >= 3 for x in lines)
    for l in lines:
        p = split(l); ic = ""; im = ""
        if p[0].startswith("icon:"): ic = icon(p.pop(0)[5:])
        if p and p[-1].startswith("img:"): f = p.pop()[4:].strip(); im = f'<img class="c-img" src="{e(IMG + f)}" alt="" loading="lazy">'
        if len(p) >= 3: label, title, body = p[:3]
        else: label, (title, body) = "-", (p + ["", ""])[:2]
        lab = f'<span class="c-label">{e(label)}</span>' if label and label != "-" else ('<span class="c-label" aria-hidden="true">&nbsp;</span>' if any_label else "")
        out += f'<div class="c-card{" has-img" if im else ""}">{ic}{lab}<h4>{inline(title)}</h4>{im}<p>{inline(body)}</p></div>'  # 2026-12-09: image under the title, text below
    return f'<div class="c-row" style="--n:{len(lines)}">{out}</div>' + groups

def compare(lines):
    out = ""
    for l in lines:
        dark = l.startswith("*"); label, title, tags = (split(l.lstrip("*")) + ["", "", ""])[:3]
        chips = "".join(f'<li>{e(t.strip())}</li>' for t in tags.split(",") if t.strip())
        out += f'<div class="c-card{" is-dark" if dark else ""}"><span class="c-label">{e(label)}</span><h4>{inline(title)}</h4><ul class="c-tags">{chips}</ul></div>'
    return f'<div class="c-chain" style="--n:{len(lines)}">{out}</div>'

def flow_body(body):
    out, panel = "", None
    def close():
        nonlocal out, panel
        if panel is not None: out += f'<div class="c-panel">{panel}</div>'; panel = None
    for it in [x.strip() for x in body.split(";") if x.strip()]:
        if it.startswith("#"):
            close(); lab, _, note = it[1:].partition("~")
            panel = f'<div class="c-panelhead">{e(lab.strip())}' + (f' <span>{e(note.strip())}</span>' if note.strip() else "") + '</div>'
            continue
        if it.startswith("`") and it.endswith("`") and it.count("`") == 2: html_ = chip(it[1:-1], True)
        elif it == "↓": html_ = '<span class="c-down" aria-hidden="true">↓</span>'
        else: html_ = f'<p>{inline(it)}</p>'
        if panel is not None: panel += html_
        else: out += html_
    close(); return out

def flow(lines):
    cards_, caps = "", ""
    for l in lines:
        dark = l.startswith("*"); title, note, body, c = (split(l.lstrip("*")) + ["", "", "", ""])[:4]
        cards_ += (f'<div class="c-card{" is-dark" if dark else ""}"><h4>{inline(title)}</h4>' + (f'<span class="c-sub">{e(note)}</span>' if note else "")
                   + f'<div class="c-fbody">{flow_body(body)}</div></div>')
        caps += f'<span style="grid-column:span 1">{e(c)}</span>'
    return f'<div class="c-flow" style="--n:{len(lines)}"><div class="c-chain c-fcards" style="--n:{len(lines)}">{cards_}</div><div class="c-groups" style="--n:{len(lines)}">{caps}</div></div>'

def take_groups(lines):
    """Optional last line "groups: 3=text | 1=text": bracket lines under the row, captions below."""
    if not (lines and lines[-1].lower().startswith("groups:")): return ""
    gs = [g.split("=", 1) for g in lines.pop()[7:].split("|") if "=" in g]
    return f'<div class="c-groups" style="--n:{len(lines)}">' + "".join(f'<span style="grid-column:span {int(n)}">{e(t.strip())}</span>' for n, t in gs) + "</div>"

def steps(lines):
    groups = take_groups(lines)
    out = ""
    for i, l in enumerate(lines):
        hot = l.startswith("*"); title, body = (split(l.lstrip("*")) + ["", ""])[:2]
        out += f'<li class="c-card{" is-dark" if hot else ""}"><span class="c-label">{i+1:02d}</span><h4>{inline(title)}</h4><p>{inline(body)}</p></li>'
    return f'<ol class="c-steps" style="--n:{len(lines)}">{out}</ol>' + groups

def calendar(lines):
    legend, colors = "", {}
    if lines and lines[0].lower().startswith("legend:"):
        for kv in lines.pop(0)[7:].split("|"):
            k, v = kv.strip().split("=", 1); colors[k.strip()] = v.strip()
        legend = '<ul class="c-legend">' + "".join(f'<li><i style="background:{e(v)}"></i>[{e(k)}]</li>' for k, v in colors.items()) + "</ul>"
    cols = ""
    for l in lines:
        p = split(l); day, tasks = p[0], p[1:]
        items = ""
        for t in tasks:
            ch, _, title = t.partition(":")
            col = colors.get(ch.strip()) or colors.get(ch.strip().split(" and ")[0].strip(), "var(--bg)")
            items += f'<li style="background:{e(col)}">[{e(ch.strip())}] {e(title.strip())}</li>'
        cols += f'<div class="c-day"><span class="c-label">{e(day)}</span><ul>{items}</ul></div>'
    return legend + f'<div class="c-week" style="--n:{len(lines)}">{cols}</div>'

def org(lines):
    title, note = (split(lines[0]) + [""])[:2]
    units, kids, hot = [], [], None
    for l in lines[1:]:
        if l.startswith("  - "): kids.append(split(l[4:]))
        elif l.startswith("- "):
            u = l[2:].strip(); h = u.startswith("*"); u = u.lstrip("*").strip(); units.append((u, h))
            if h: hot = len(units) - 1
    head = f'<div class="c-card c-orgroot"><h4>{e(title)}</h4><span class="c-note">{e(note)}</span></div>'
    ks = "".join(f'<li><span class="c-kname"><strong>{e(k[0])}</strong> <span class="c-count">{e(k[1] if len(k) > 1 else "")}</span></span><span class="c-note">{e(k[2] if len(k) > 2 else "")}</span></li>' for k in kids)
    us = ""
    for i, (u, h) in enumerate(units):
        inner = f'<ul class="c-kids">{ks}</ul>' if (h and kids) else ""
        us += f'<div class="c-card{" is-dark c-unit-open" if h else ""}"><h4>{e(u)}</h4>{inner}</div>'
    return head + f'<div class="c-units" style="--n:{len(units)}">{us}</div>'

def loop(lines):
    parts = [split(x) for x in " ".join(lines).split(" ;; ")]
    ics = []
    for p in (parts[0], parts[2]):
        ics.append(icon(p.pop(0)[5:]) if p and p[0].startswith("icon:") else "")
    (lt, ln), (al, an), (rt, rn) = [(p + [""])[:2] for p in parts[:3]]
    back = parts[3][0] if len(parts) > 3 else ""
    return (f'<div class="c-loopgrid"><div class="c-card">{ics[0]}<h4>{e(lt)}</h4><p>{e(ln)}</p></div>'
            f'<div class="c-via"><span class="c-arrow" aria-hidden="true">→</span><strong>{e(al)}</strong><span class="c-note">{e(an)}</span>'
            + (f'<span class="c-arrow c-back" aria-hidden="true">←</span><span class="c-note">{e(back)}</span>' if back else "") +
            f'</div><div class="c-card is-dark">{ics[1]}<h4>{e(rt)}</h4><p>{e(rn)}</p></div></div>')

def swatches(lines):
    out = ""
    for l in lines:
        n, h, u = (split(l) + ["", "", ""])[:3]
        out += f'<li><i style="background:{e(h)}"></i><strong>{e(n)}</strong><span>{e(h.upper())}</span><span class="c-note">{e(u)}</span></li>'
    return f'<ul class="c-swatches" style="--n:{len(lines)}">{out}</ul>'

CSS = r"""
/* 2026-12-14: :::kit, a product row */.c-kit{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:24px;align-items:end}.c-kit-ph{height:100px;display:flex;align-items:flex-end;justify-content:center}.c-kit-ph img{max-height:100%!important;max-width:100%;width:auto!important;height:auto;object-fit:contain;display:block}.c-kit-n{margin:14px 0 0;text-align:center;color:var(--ink)}.c-kit-s{margin:2px 0 0;text-align:center;color:var(--muted);font-size:.9em}@container (max-width:640px){.c-kit{grid-template-columns:repeat(2,minmax(0,1fr));row-gap:32px}.c-kit-ph{height:75px}}
/* ---- live diagram components (components.py) ---- */
.c{margin:0;width:min(70vw,1100px);container-type:inline-size;--c-r:12px;--c-gap:16px;--c-pad:28px;--c-card:#fff;--c-cardline:color-mix(in srgb,var(--line) 70%,transparent)}
:root[data-theme=dark] .c{--c-card:var(--surface);--c-cardline:var(--line)}
/* dark mode: highlight by raising, not inverting (an inverted near-white block glares and greys wash out) */
:root[data-theme=dark] .c .c-card.is-dark{background:#2a2e37;border-color:#4b5160;color:var(--ink)}
:root[data-theme=dark] .c .c-card.is-dark :is(p,.c-note,.c-label,.c-sub,.c-count){color:var(--muted)}
:root[data-theme=dark] .c .c-card.is-dark .c-ic{color:var(--ink)}
:root[data-theme=dark] .c .c-kids li{background:var(--bg);border-color:var(--line);color:var(--ink)}
:root[data-theme=dark] .c .c-kids :is(.c-count,.c-note){color:var(--muted)}
:root[data-theme=dark] .c .c-chip.is-dark{background:#2a2e37;border-color:#5a6172;color:var(--ink)}
:root[data-theme=dark] .c .c-tags li{background:transparent}
:root[data-theme=dark] .c .is-dark .c-tags li{border-color:#4b5160;color:var(--ink)}
:root[data-theme=dark] .c .is-dark .c-chip{border-color:#4b5160;color:var(--ink)}
:root[data-theme=dark] .c-day li{color:#1d1d1d}
.stack>.picset+.picset>.c:first-child{margin-top:clamp(48px,7vw,112px)}
.c figcaption{margin-top:12px;color:var(--muted)}
.c h4{font:inherit;font-weight:500;margin:0;color:inherit}
.c p{margin:8px 0 0;color:var(--muted)}
.c .c-card{background:var(--c-card);border:1px solid var(--c-cardline);border-radius:var(--c-r);padding:var(--c-pad);min-width:0}
.c .c-card.is-dark{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.c .c-card.is-dark p,.c .c-card.is-dark .c-note,.c .c-card.is-dark .c-label,.c .c-card.is-dark .c-sub{color:color-mix(in srgb,var(--bg) 68%,transparent)}
.c .c-label{display:block;color:var(--muted);margin-bottom:8px;font-size:12px;text-transform:uppercase;letter-spacing:.14em}
.c .c-note{display:block;color:var(--muted);margin-top:6px}
.c .c-sub{display:block;color:var(--muted);font-style:italic;margin-top:2px}
.c .c-ic{width:48px;height:48px;display:block;margin:-4px 0 22px -4px;color:var(--ink);opacity:.8}
.c .c-card.is-dark .c-ic{color:var(--bg)}
.c .c-card.has-img{display:flex;flex-direction:column}.c .c-card .c-img{display:block;width:100%;height:auto;margin:16px 0 4px;max-width:100%}
.c-row{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:var(--c-gap)}
.c-chain{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));column-gap:44px;row-gap:var(--c-gap)}
.c-chain>.c-card{position:relative}
.c-chain>.c-card:not(:first-child)::before{content:"→";position:absolute;left:-30px;top:50%;transform:translateY(-50%);color:var(--muted)}
.c-tags{list-style:none;margin:16px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:6px}
.c-tags li{border:1px solid var(--line);border-radius:8px;padding:3px 10px;color:var(--muted);background:var(--bg);line-height:1.5}
.c .is-dark .c-tags li{border-color:color-mix(in srgb,var(--bg) 28%,transparent);background:transparent;color:color-mix(in srgb,var(--bg) 82%,transparent)}
.c-chip{font:inherit;display:inline-block;background:var(--bg);border:1px solid var(--line);border-radius:7px;padding:3px 9px;color:var(--ink);line-height:1.5;overflow-wrap:anywhere;max-width:100%}
.c-chip.is-block{display:block;text-align:center}
.c-chip.is-dark{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.c-chip.is-faint{background:var(--c-card);color:color-mix(in srgb,var(--muted) 70%,transparent)}
.is-dark .c-chip{background:transparent;color:var(--bg);border-color:color-mix(in srgb,var(--bg) 30%,transparent)}
/* flow: cards centred on one line, captions underneath, as in one-team_flow */
.c-fcards{align-items:center}
.c-fbody{margin-top:16px;display:grid;gap:8px}
.c-fbody p{margin:0}
.c-down{display:block;text-align:center;color:var(--muted);line-height:1}
.c-panel{background:var(--bg);border:1px solid var(--c-cardline);border-radius:9px;padding:10px;display:grid;gap:6px}
.c-panelhead{padding:0 2px 2px}.c-panelhead span{color:var(--muted)}
.c-steps{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:var(--c-gap)}
.c-steps .c-card{--c-pad:22px}
.c-groups{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:var(--c-gap);margin-top:18px;color:var(--muted);text-align:center}
.c-flow .c-groups{column-gap:44px}
.c-groups span:empty{border:0}.c-groups span:empty::before,.c-groups span:empty::after{display:none}
.c-groups span{position:relative;border-top:1px solid var(--muted);padding-top:12px;margin:0 6px}
.c-groups span::before,.c-groups span::after{content:"";position:absolute;top:-8px;height:7px;border-left:1px solid var(--muted)} /* 2026-12-09: ticks point up, toward the cards they group */.c-groups span::before{left:0}.c-groups span::after{right:0}
.c-legend{list-style:none;margin:0 0 12px;padding:0;display:flex;gap:20px;color:var(--muted)}
.c-legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:8px;vertical-align:-1px}
.c-week{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));background:var(--c-card);border:1px solid var(--c-cardline);border-radius:var(--c-r);overflow:hidden}
.c-day{padding:18px 14px 20px;border-left:1px solid var(--c-cardline);min-width:0}.c-day:first-child{border-left:0}
.c-day ul{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.c-day li{border-radius:7px;padding:7px 10px;color:#2e2e2e;line-height:1.45}
.c-units{margin-top:calc(var(--c-gap) * 2);display:grid;grid-template-columns:1fr 2fr 1fr 1fr;gap:var(--c-gap);align-items:start;position:relative;--c-tree:color-mix(in srgb,var(--muted) 55%,transparent)}
.c-units::before{content:"";position:absolute;left:calc((100% - 3 * var(--c-gap)) / 10);right:calc((100% - 3 * var(--c-gap)) / 10);top:calc(var(--c-gap) * -1);border-top:1.5px solid var(--c-tree)}
.c-units .c-card{--c-pad:20px 24px;position:relative}
.c-units .c-card::after{content:"";position:absolute;left:50%;top:calc(-1 * var(--c-gap) - 1px);height:var(--c-gap);border-left:1.5px solid var(--c-tree)}
.c-orgroot{display:flex;justify-content:space-between;align-items:baseline;gap:16px;--c-pad:22px 24px}.c-orgroot{position:relative}.c-orgroot::after{content:"";position:absolute;left:50%;top:100%;height:var(--c-gap);border-left:1.5px solid color-mix(in srgb,var(--muted) 55%,transparent)} /* 2026-12-08: stem from the root down to the branch line, so the line sits clear of the card */.c-orgroot .c-note{margin:0}
.c-kids{list-style:none;margin:16px 0 0;padding:0;display:grid;gap:6px}
.c-kids li{background:color-mix(in srgb,var(--bg) 10%,transparent);border:1px solid color-mix(in srgb,var(--bg) 18%,transparent);border-radius:9px;padding:10px 14px;display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:2px 12px;color:var(--bg)}
.c-kids .c-count{color:color-mix(in srgb,var(--bg) 60%,transparent)}.c .c-kids .c-note{margin:0;color:color-mix(in srgb,var(--bg) 60%,transparent)}
.c-loopgrid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.9fr) minmax(0,1fr);gap:24px;align-items:center}
.c-loopgrid>.c-card{min-height:260px;display:flex;flex-direction:column}.c-loopgrid>.c-card h4{margin-top:auto}

.c-via{display:grid;justify-items:center;text-align:center;gap:2px}.c-via .c-arrow{font-size:18px;color:var(--ink)}.c-via .c-back{color:var(--muted);margin-top:14px}.c-via .c-note{margin-top:0}
.c-swatches{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:var(--c-gap)}
.c-swatches i{display:block;aspect-ratio:3/4;border-radius:var(--c-r);border:1px solid var(--c-cardline);margin-bottom:10px}
.c-swatches strong{display:block;font-weight:500}.c-swatches span{display:block;color:var(--muted)}.c-swatches .c-note{margin-top:2px}
@container (max-width:900px){.c-steps{grid-template-columns:repeat(3,minmax(0,1fr))}.c-groups{display:none}.c-swatches{grid-template-columns:repeat(4,minmax(0,1fr))}}
@container (max-width:900px){.c-row[style*="--n:4"]{grid-template-columns:repeat(2,minmax(0,1fr))}}
@container (max-width:860px){
  .c-flow .c-chain{grid-template-columns:repeat(2,minmax(0,1fr));row-gap:44px;align-items:stretch}
  .c-flow .c-chain>.c-card:nth-child(3){grid-column:2;grid-row:2}.c-flow .c-chain>.c-card:nth-child(4){grid-column:1;grid-row:2}
  .c-flow .c-chain>.c-card:nth-child(3)::before{content:"↓";left:50%;top:-31px;transform:translateX(-50%)}
  .c-flow .c-chain>.c-card:nth-child(4)::before{content:"←";left:auto;right:-30px}}
@container (max-width:520px){.c--flow{--c-pad:16px}.c-flow .c-chain{column-gap:28px}.c-flow .c-chain>.c-card:nth-child(2)::before{left:-21px}.c-flow .c-chain>.c-card:nth-child(4)::before{right:-21px}
  .c-flow .c-chip{font-size:12px;padding:3px 6px}.c-flow h4,.c-flow .c-sub,.c-flow p{font-size:13px}}
@container (max-width:760px){.c-units{grid-template-columns:1fr 1fr}.c-unit-open{grid-column:1/-1;grid-row:1}.c-units::before,.c-units .c-card::after{display:none}}
@container (max-width:640px){.c-row,.c-chain:not(.c-fcards){grid-template-columns:1fr}.c-chain:not(.c-fcards){row-gap:40px}
  .c-chain:not(.c-fcards)>.c-card:not(:first-child)::before{content:"↓";left:50%;top:-30px;transform:translateX(-50%)}
  .c-week{grid-template-columns:1fr}.c-day{border-left:0;border-top:1px solid var(--c-cardline)}.c-day:first-child{border-top:0}
  .c-loopgrid{grid-template-columns:1fr}.c-via .c-arrow{transform:rotate(90deg)}.c-loopgrid>.c-card{min-height:200px}
  .c-swatches{grid-template-columns:repeat(2,minmax(0,1fr))}}
/* 2026-12-09: diagrams, and image rows that end in a caption, get room to breathe; uncaptioned image rows stay tight */
.stack .picset>.c+*,.stack .picset>*+.c,.stack .picset>figure:has(>figcaption)+*{margin-top:clamp(20px,3vw,40px)}.stack .picset>.c-rule+*{margin-top:0}
.c-rule{width:min(70vw,1100px);border:0;border-top:1px solid var(--line);margin:clamp(28px,4vw,48px) 0 clamp(12px,2vw,24px)}.stack>.picset:has(>.c-rule:last-child)+*{margin-top:calc(24px - var(--sg));align-self:start}@media(max-width:640px){.c-rule{width:100%}}
/* 2026-12-08: on narrow screens the org chart becomes a tree: units indented under the root, joined by a rail and ticks */
@container (max-width:760px){.c-units{grid-template-columns:1fr;margin-left:18px;padding-left:22px;margin-top:var(--c-gap)}.c-orgroot::after{display:none}
  .c-unit-open{grid-row:auto}
  .c-units::before{display:block;content:"";position:absolute;left:0;right:auto;top:calc(var(--c-gap) * -1);bottom:auto;height:calc(100% + var(--c-gap) - 30px);border-top:0;border-left:1.5px solid var(--c-tree)}
  .c-units .c-card::after{display:block;content:"";position:absolute;left:-22px;top:30px;width:22px;height:0;border-left:0;border-top:1.5px solid var(--c-tree)}}
@container (max-width:520px){.c-row[style*="--n:4"]{grid-template-columns:1fr}.c-steps{grid-template-columns:1fr}.c-units{grid-template-columns:1fr}.c{--c-pad:22px}}
@media(max-width:640px){.c{width:100%}}
"""
