"""Scroll moodboard (added 2026-12-10): images pile up and float as you scroll, then sort into a storyboard.

In content/<slug>.md, between two sections:   moodboard: <slug>.moodboard.json
One per page. Images live in web/<slug>/moodboard/ (.webp or .jpg). The json file (in content/) holds:
  steps   the two captions: [title, line] for the pile, then for the storyboard
  stages  stage name -> card colour
  tiles   pile images, in the order they appear. x, y = centre as a share of the pile area; w = width share;
          r = shape (width / height); pos = which part of the photo stays in view when cropped;
          to = storyboard frame it flies to (0 = fades out); half = "l" or "r" if it fills one side of the frame;
          same = 1 if this exact photo is in the real storyboard, so it stays instead of dissolving
  frames  storyboard frames, in script order: stage, line, img
Tune at the top of JS: LENGTH (scroll distance), SIZE (how big), FLOAT (drift and tilt).
Reduced motion: shows the finished storyboard with no pinned scroll. Without JavaScript the section is hidden."""
import json, os, shutil

def load(root, name): return json.load(open(os.path.join(root, "content", name), encoding="utf-8"))

def copy_images(root, web, dst, slug, name):
    d = load(root, name); os.makedirs(os.path.join(dst, "moodboard"), exist_ok=True)
    for f in {x["img"] for x in d["tiles"] + d["frames"]}:
        shutil.copy2(os.path.join(web, slug, "moodboard", f), os.path.join(dst, "moodboard"))

def render(root, slug, name, up="../../"):
    d = load(root, name)
    for x in d["tiles"] + d["frames"]: x["img"] = os.path.splitext(x["img"])[0] + ".webp"  # build.py converts every image to WebP
    data = json.dumps(d, ensure_ascii=False).replace("<", "\\u003c")
    return (f'<section class="mb" data-dir="{up}img/{slug}/moodboard/" aria-label="Moodboard and storyboard"><div class="mb-stage">'
            '<ol class="mb-slots"></ol><p class="mb-line" aria-hidden="true"></p><p class="mb-cap"></p></div>'
            f'<script type="application/json" class="mb-data">{data}</script></section>'
            '<noscript><style>.mb{display:none}</style></noscript>'
            f'<script src="{up}assets/moodboard.js" defer></script>')

CSS = r"""
/* scroll moodboard */
.mb{position:relative;height:580vh;height:580svh;margin:clamp(40px,8vw,120px) 0}
.mb-stage{position:sticky;top:0;height:100vh;height:100svh;overflow:hidden;isolation:isolate}
.mb-tile{position:absolute;left:0;top:0;margin:0;visibility:hidden;will-change:transform}
.mb-tile{box-shadow:0 14px 34px rgb(23 24 28/var(--sh,0))}
.mb-tile img,.mb-slot .fr{display:block;width:100%;height:100%;object-fit:cover}
.mb-slots{list-style:none;margin:0;padding:0}
.mb-slot{position:absolute;left:0;top:0;z-index:200;pointer-events:none}
.mb-slot .fr{opacity:0}
.mb-slot p{margin:0;padding:8px 10px 10px;color:#17181c;background:var(--c);line-height:1.25;opacity:0}
.mb-slot small{display:block;font-size:inherit;color:#4a4c54;margin-bottom:3px}
.mb-cap{position:absolute;left:0;right:0;margin:0;padding:0 16px;text-align:center;font-size:15px;line-height:1.35;z-index:300}
.mb-cap span{display:block;color:var(--muted)}
.mb-line{position:absolute;left:16px;right:16px;margin:0;text-align:center;line-height:1.35;text-wrap:balance;display:none}
.mb.small .mb-line{display:block}
.mb.small .mb-slot p{height:6px;padding:0;overflow:hidden;font-size:0}.mb.small .mb-slot small{font-size:0}
.mb-cap{text-wrap:balance}
@media(prefers-reduced-motion:reduce){.mb{height:100vh;height:100svh}}
"""

JS = r"""{
const LENGTH=4.8;                     // scroll distance, in screens
const SIZE={pile:.8,board:1100};       // pile: share of the space it could fill; board: widest the storyboard gets, in px
const FLOAT={px:7,deg:.7};            // how far images drift and tilt while they hover
const $=s=>document.querySelector(s),mb=$('.mb'),DIR=mb.dataset.dir,{steps:STEPS,stages:C,tiles:TILES,frames:FRAMES}=JSON.parse($('.mb-data').textContent),stage=$('.mb-stage'),cap=$('.mb-cap'),line=$('.mb-line'),list=$('.mb-slots');
const still=matchMedia('(prefers-reduced-motion:reduce)');
const clamp=v=>Math.min(1,Math.max(0,v)),seg=(p,a,b)=>clamp((p-a)/(b-a)),ease=t=>t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2,mix=(a,b,t)=>a+(b-a)*t;
TILES.forEach((t,i)=>{const e=document.createElement('figure');e.className='mb-tile';const m=new Image;m.alt=t.alt;m.dataset.src=DIR+t.img;m.style.objectPosition=t.pos;e.append(m);stage.insertBefore(e,list);t.el=e;t.in=0;t.k=0;t.ph=i*2.4;t.sp=.75+(i*7%5)*.09});
const slots=FRAMES.map(({stage:s,line:l,img},i)=>{const e=document.createElement('li');e.className='mb-slot';e.style.setProperty('--c',C[s]);const m=new Image;m.className='fr';m.alt='';m.dataset.src=DIR+img;const p=document.createElement('p'),k=document.createElement('small');k.textContent=s;p.append(k,l);e.append(m,p);list.append(e);const same=TILES.filter(t=>t.to==i+1&&t.same);
  // real storyboard photo shows only where we don't already have it in high res
  if(same.length)m.style.clipPath=same.length>1||!same[0].half?'inset(100%)':same[0].half=='r'?'inset(0 50% 0 0)':'inset(0 0 0 50%)';
  return{el:e,m,p}});
let W,H,fw,fh,cur=0,raf=0;
function layout(){
  W=stage.clientWidth;H=stage.clientHeight;const small=W<900||H<720;mb.classList.toggle('small',small);
  mb.style.height=still.matches?'100svh':(LENGTH+1)*100+'svh';
  const head=$('.sticky').offsetHeight+24,top=head+68,foot=small?72:0,bot=32+foot,ah=H-top-bot,cy=top+ah/2;
  // pile
  cap.style.top=head+'px';
  const PW=Math.min(W*.94,1120,ah*1.6)*(W<560?.88:SIZE.pile),PH=Math.min(ah,small?PW*1.25:PW*.66),S=1.14*Math.sqrt(PW*PH/.66);
  TILES.forEach(t=>{const w=t.w*S,h=w/t.r;t.A={x:W/2+t.x*PW-w/2,y:cy+t.y*PH-h/2,w,h};
    t.A.x=Math.min(W-w-8,Math.max(8,t.A.x));t.A.y=Math.min(H-bot+(foot?0:20)-h,Math.max(top,t.A.y))});
  // storyboard
  const g=small?8:14,gy=small?10:24;let txt=small?6:130;
  const fit=c=>{const r=Math.ceil(FRAMES.length/c);return Math.min((Math.min(W<560?W-56:W-32,SIZE.board,W<900?W*.86:W)-g*(c-1))/c,((ah-gy*(r-1))/r-txt)*4/3)};
  const cols=small?[3,4,5,7].reduce((a,c)=>fit(c)>fit(a)?c:a):7,rows=Math.ceil(FRAMES.length/cols);fw=fit(cols);
  // cards are as tall as their longest line needs, so measure and refit
  if(!small)for(let n=0;n<4;n++){slots.forEach(s=>s.el.style.width=fw+'px');txt=Math.max(...slots.map(s=>s.p.offsetHeight));fw=fit(cols)}
  fh=fw*.75;
  const x0=(W-(fw*cols+g*(cols-1)))/2,th=rows*(fh+txt)+gy*(rows-1),y0=top+Math.max(0,(ah-th)/2);
  slots.forEach((s,i)=>{s.x=x0+(i%cols)*(fw+g);s.y=y0+Math.floor(i/cols)*(fh+txt+gy);s.el.style.width=fw+'px';s.el.style.transform=`translate(${s.x}px,${s.y}px)`;s.m.style.height=fh+'px'});
  line.style.top=H-bot+10+'px';draw(cur)}
const FILL=.4,FIRST=.02,S0=.48,STEP=.312/FRAMES.length,DUR=.11;   // pile fills, holds, then frames land in script order
const shown=(i,p)=>p>=FIRST+(FILL-FIRST)*i/(TILES.length-1);
let now=0,dt=0,step=-1;
function draw(p){
  const calm=still.matches;let busy=false;
  TILES.forEach((t,i)=>{const on=shown(i,p);
    t.in=calm?+on:clamp(t.in+(on?dt/.7:-dt/.2));          // drifts up into place over 0.7s, leaves faster
    let {x,y,w,h}=t.A,o=Math.min(1,t.in*3),z=i+1,k=0;
    if(t.to){const a=S0+STEP*(t.to-1);k=ease(seg(p,a,a+DUR));const s=slots[t.to-1],hw=t.half?fw/2:fw,hx=s.x+(t.half=='r'?fw/2:0);
      x=mix(x,hx,k);y=mix(y,s.y,k);w=mix(w,hw,k);h=mix(h,fh,k);if(k>0)z=100+t.to}
    else o*=1-seg(p,S0,S0+.1);
    const live=calm?0:1-k,settle=Math.pow(1-t.in,3),q=now*t.sp+t.ph;
    const fx=Math.sin(q)*FLOAT.px*.7*live,fy=(Math.cos(q*.83)*FLOAT.px+settle*26)*live,rot=Math.sin(q*.61+1)*FLOAT.deg*live;
    const vis=o>0&&t.in>0;if(vis&&live>0||t.in>0&&t.in<1||on!=t.in>0)busy=true;
    const st=t.el.style;st.visibility=vis?'visible':'hidden';if(!vis)return;
    st.opacity=o;st.zIndex=z;st.setProperty('--sh',(.16*live).toFixed(3));
    const W1=w.toFixed(1)+'px',H1=h.toFixed(1)+'px';if(t.w1!=W1)st.width=t.w1=W1;if(t.h1!=H1)st.height=t.h1=H1;
    st.transform=`translate3d(${(x+fx).toFixed(2)}px,${(y+fy).toFixed(2)}px,0) rotate(${rot.toFixed(3)}deg)`});
  let last=-1;slots.forEach((s,i)=>{const L=S0+STEP*i+DUR;if(p>=L-.01)last=i;s.p.style.opacity=seg(p,L-.02,L+.01);s.m.style.opacity=seg(p,L,L+.05)});
  const ln=last<0?'':FRAMES[last].line,st=+(p>S0);
  if(line.textContent!=ln)line.textContent=ln;if(step!=st){step=st;cap.textContent=STEPS[st][0];const d=document.createElement('span');d.textContent=STEPS[st][1];cap.append(d)}
  return busy}
const target=()=>still.matches?1:clamp(-mb.getBoundingClientRect().top/(mb.offsetHeight-stage.offsetHeight));
// runs only while the section is on screen and something is moving
let seen=false,prev=0;
function tick(ms){dt=prev?Math.min(.05,(ms-prev)/1000):0;prev=ms;now+=dt;
  const t=target(),d=t-cur;cur=Math.abs(d)<.0004?t:cur+d*(1-Math.exp(-13*dt));
  const busy=draw(cur);if(seen&&(busy||cur!=t)&&!(still.matches&&cur==t))raf=requestAnimationFrame(tick);else{raf=0;prev=0}}
const kick=()=>{if(!raf)raf=requestAnimationFrame(tick)};
const io=new IntersectionObserver(e=>{seen=e[e.length-1].isIntersecting;if(seen)kick()});io.observe(mb);
// images load when the section is about two screens away
const near=new IntersectionObserver(e=>{if(!e[e.length-1].isIntersecting)return;near.disconnect();mb.querySelectorAll('img[data-src]').forEach(m=>{m.src=m.dataset.src;m.removeAttribute('data-src')})},{rootMargin:'200% 0px'});near.observe(mb);
addEventListener('scroll',()=>{if(seen)kick()},{passive:true});addEventListener('resize',()=>{layout();kick()});still.addEventListener('change',()=>{cur=target();layout();kick()});
cur=target();layout();document.fonts?.ready.then(()=>{layout();kick()});
}
"""
