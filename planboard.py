"""Planning board on a cutting mat (added 2026-12-10, layout v2 16:40): as you scroll, tape titles and papers land on the mat:
storyboard + location map, then film plan + call sheets on the left; wardrobe prints on the right, with a name tape per student.

In content/<slug>.md, between two sections:   planboard: <slug>.planboard.json
One per page. Images and the marker font live in web/<slug>/planboard/. The json file (in content/) holds:
  steps   the two captions above the mat: [title, line]; switch = when (in seconds) the second one shows
  board   the mat image; ratio = its width / height;  font = the marker font file used for the tape titles
  items   in the order they land. x, y = centre in % of the mat; w = width in %; r = tilt in degrees;
          t = when it lands, in seconds of the sequence (spread over the scroll)
          img + alt = a paper or photo (photo = 1 adds a white print border); tape = a tape title (small = 1 for a name tape)
  mobile  phones (640px and under): an upright mat (board, ratio) and layout = [x, y, w, r] for each item, in the same orderOn phones (640px and under) it isn't pinned: the board scrolls like a picture and plays by itself, once,
when it's mostly on screen (about 5 s). Laptops and tablets: pinned, and the scroll drives it both ways.
Reduced motion: shows the finished board with no pinned scroll. Without JavaScript the section is hidden."""
import json, os, shutil

def load(root, name): return json.load(open(os.path.join(root, "content", name), encoding="utf-8"))

def copy_images(root, web, dst, slug, name):
    d = load(root, name); os.makedirs(os.path.join(dst, "planboard"), exist_ok=True)
    for f in [x["img"] for x in d["items"] if "img" in x] + [d["board"], d["font"]] + ([d["mobile"]["board"]] if "mobile" in d else []):
        shutil.copy2(os.path.join(web, slug, "planboard", f), os.path.join(dst, "planboard"))

def render(root, slug, name, up="../../"):
    d = load(root, name)
    for x in d["items"]:
        if "img" in x: x["img"] = os.path.splitext(x["img"])[0] + ".webp"  # build.py converts every image to WebP
    d["board"] = os.path.splitext(d["board"])[0] + ".webp"
    if "mobile" in d: d["mobile"]["board"] = os.path.splitext(d["mobile"]["board"])[0] + ".webp"
    data = json.dumps(d, ensure_ascii=False).replace("<", "\\u003c")
    return (f'<section class="pb" data-dir="{up}img/{slug}/planboard/" aria-label="Storyboard, locations, film plan and wardrobe"><div class="pb-pin">'
            '<p class="pb-cap"></p><div class="pb-mat"></div></div>'
            f'<script type="application/json" class="pb-data">{data}</script></section>'
            '<noscript><style>.pb{display:none}</style></noscript>'
            f'<script src="{up}assets/planboard.js" defer></script>')

CSS = r"""
/* planning board */
.pb{position:relative;height:440vh;height:440svh;margin:clamp(40px,8vw,120px) 0}
.pb.free{height:auto}.pb.free .pb-pin{position:static;height:auto;padding-top:0}
.pb-pin{position:sticky;top:0;height:100vh;height:100svh;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:var(--pbtop,72px) 16px 16px}
.pb-cap{margin:0 0 16px;text-align:center;line-height:1.35;min-height:2.7em}
.pb-cap span{display:block;color:var(--muted)}
.pb-mat{position:relative;overflow:hidden;isolation:isolate;container-type:inline-size;background-size:cover;background-position:center;flex:none}
.pb-it{position:absolute;margin:0;opacity:0;visibility:hidden;backface-visibility:hidden;transform-origin:50% 40%;will-change:transform;box-shadow:0 .5cqw 1cqw rgb(50 30 10/.35);translate:0 -50%}
.pb-it img{display:block;width:100%;height:auto}
.pb-it.photo{background:#fff;padding:.5cqw .5cqw 1.8cqw}
.pb-it:not(.pb-tape)::after{content:"";position:absolute;left:50%;top:-.9cqw;width:7cqw;height:1.9cqw;margin-left:-3.5cqw;background:rgb(245 240 225/.72);box-shadow:0 .1cqw .3cqw rgb(0 0 0/.15);rotate:-2deg}
.pb-it.photo::after{width:4.2cqw;margin-left:-2.1cqw}
.pb-tape{background:rgb(246 241 226/.9);box-shadow:0 .15cqw .5cqw rgb(0 0 0/.25);font-family:"PB Marker",cursive;text-transform:uppercase;color:#1d1d1f;text-align:center;font-size:2.2cqw;line-height:1;white-space:nowrap;padding:1.1cqw 1cqw .8cqw;letter-spacing:.04em;clip-path:polygon(0 4%,3% 0,97% 6%,100% 0,99% 96%,96% 100%,4% 94%,0 100%)}
.pb-tape.small{font-size:1.5cqw;padding:.7cqw .6cqw .5cqw}
.pb-mat.tall .pb-tape{font-size:4.2cqw;padding:2cqw 1.6cqw 1.5cqw}.pb-mat.tall .pb-tape.small{font-size:3cqw;padding:1.3cqw 1cqw 1cqw}
.pb-mat.tall .pb-it.photo{padding:1cqw 1cqw 3.4cqw}.pb-mat.tall .pb-it::after{width:12cqw;margin-left:-6cqw;height:3.4cqw;top:-1.7cqw}.pb-mat.tall .pb-it.photo::after{width:8cqw;margin-left:-4cqw}
@media(prefers-reduced-motion:reduce){.pb{height:auto}.pb-pin{position:static;height:auto}}
"""

JS = r"""{
const sec=document.querySelector('.pb');
if(sec){
const $=s=>sec.querySelector(s),D=JSON.parse($('.pb-data').textContent),DIR=sec.dataset.dir;
const pin=$('.pb-pin'),cap=$('.pb-cap'),mat=$('.pb-mat');
const END=Math.max(...D.items.map(o=>o.t))+.8,still=matchMedia('(prefers-reduced-motion:reduce)');
const its=D.items.map((o,i)=>{const f=document.createElement(o.tape?'div':'figure');
  f.className='pb-it'+(o.photo?' photo':'')+(o.tape?' pb-tape':'')+(o.small?' small':'');
  if(o.tape)f.textContent=o.tape;else{const m=new Image;m.alt=o.alt;m.dataset.src=DIR+o.img;f.append(m)}
  f.style.zIndex=o.tape?200+i:10+i;mat.append(f);return{o,f,i}});
let tall=null;
function place(){  // phones get the upright mat and its own layout
  const t=!!D.mobile&&innerWidth<=640;if(t===tall)return;tall=t;mat.classList.toggle('tall',t);
  its.forEach(it=>{const{o,f,i}=it;it.k=-1;const[x,y,w,r]=t?D.mobile.layout[i]:[o.x,o.y,o.w,o.r];o.R=r;Object.assign(f.style,{left:x-w/2+'%',top:y+'%',width:w+'%'})});
  if(loaded)mat.style.backgroundImage=`url("${DIR+(t?D.mobile.board:D.board)}")`}
let loaded=false;
function layout(){
  const head=document.querySelector('.sticky'),top=(head?head.offsetHeight:0)+20;pin.style.setProperty('--pbtop',top+'px');
  const H=still.matches||(D.mobile&&innerWidth<=640)?innerHeight:pin.clientHeight,room=H-top-16-cap.offsetHeight-16-8;
  place();const ratio=tall?D.mobile.ratio:D.ratio;
  const w=Math.max(260,Math.min(1100,innerWidth-32,room*ratio));mat.style.width=w+'px';mat.style.height=w/ratio+'px'}
let cur=0,raf=0,step=-1;
function draw(p){
  const T=still.matches?END:p*END;
  its.forEach(it=>{const{o,f}=it,k=Math.min(1,Math.max(0,(T-o.t)/.7));
    if(k===it.k)return;it.k=k;const e=1-Math.pow(1-k,3);  // only touch items that changed
    f.style.visibility=k>0?'visible':'hidden';f.style.opacity=Math.min(1,k*3);f.style.transform=`rotate(${o.R??o.r}deg) scale(${(1+(1-e)*.12).toFixed(4)})`});
  const s=T<D.switch?0:1;if(s!==step){step=s;cap.textContent=D.steps[s][0];const sp=document.createElement('span');sp.textContent=D.steps[s][1];cap.append(sp)}}
const free=()=>tall&&!still.matches;  // phones: not pinned, plays once by itself
const target=()=>still.matches?1:Math.min(1,Math.max(0,-sec.getBoundingClientRect().top/(sec.offsetHeight-pin.offsetHeight)/.92));
function tick(){const t=target(),d=t-cur;cur=Math.abs(d)<.0005?t:cur+d*.18;draw(cur);raf=cur!==t?requestAnimationFrame(tick):0}
let played=false,t0=0;
function play(ms){if(!t0)t0=ms;cur=Math.min(1,(ms-t0)/1000*1.25/END);draw(cur);if(cur<1)requestAnimationFrame(play)}
const kick=()=>{if(!free()&&!raf)raf=requestAnimationFrame(tick)};
new IntersectionObserver(e=>{const x=e[e.length-1];if(free()&&!played&&x.intersectionRatio>=.6){played=true;requestAnimationFrame(play)}},{threshold:[0,.6,1]}).observe(mat);
let lastW=innerWidth;
function mode(){sec.classList.toggle('free',free())}
addEventListener('scroll',kick,{passive:true});
// only re-lay out when the width changes: the phone's address bar sliding in and out changes the height, not the width
addEventListener('resize',()=>{if(innerWidth===lastW&&tall)return;lastW=innerWidth;layout();mode();if(free()&&played){cur=1;draw(1)}kick()});
still.addEventListener('change',()=>{layout();mode();kick()});
// images and the marker font load when the section is about two screens away
const near=new IntersectionObserver(e=>{if(!e[e.length-1].isIntersecting)return;near.disconnect();
  loaded=true;mat.style.backgroundImage=`url("${DIR+(tall?D.mobile.board:D.board)}")`;sec.querySelectorAll('img[data-src]').forEach(m=>{m.src=m.dataset.src;m.removeAttribute('data-src')});
  try{const ff=new FontFace('PB Marker',`url("${DIR+D.font}")`);ff.load().then(x=>document.fonts.add(x)).catch(()=>{})}catch(e){}},{rootMargin:'200% 0px'});near.observe(sec);
layout();mode();cur=free()?0:target();draw(cur);document.fonts?.ready.then(()=>{layout();if(!free())kick()});
}}
"""
