// The village under the demo: Dormer's own map, houses, paths and companions, played on a canvas.
// 1 unit = 1 pixel of the art. Houses are assembled from the app's pieces (VillagePainter.swift), walks follow the app's
// path network (Village.swift). Nothing is loaded before the visitor gets close, nothing runs while it is off screen.
(function(){
const sec=document.getElementById('village'),cv=document.getElementById('vgMap')
if(!sec||!cv||!window.IntersectionObserver)return
const $=s=>sec.querySelector(s),$$=s=>[...sec.querySelectorAll(s)]
const stage=$('.vg-stage'),tag=$('.vg-tag'),card=$('.vg-card'),panel=$('.vg-panel'),range=$('#vgLevel')
const RM=matchMedia('(prefers-reduced-motion: reduce)')
const BASE='/village/',LAND={x:-930,y:-560,w:1860,h:1100}
const BEACH=[-253,-135],PLAZA=[-129,73],SUMMIT=[-70,-319]
const STOPS=[BEACH,PLAZA,SUMMIT,[180,58],[112,326],[529,132],[-536,122],[-415,355],[258,375],[-550,-16],[-118,281]]

// ───── What each level unlocks (catalogue.json of the app)
const LADDER={
 architecture:[[1,'cabin'],[5,'timber'],[10,'chalet'],[20,'two_floor'],[35,'villa'],[50,'manor'],[100,'castle']],
 door:[[1,'plank'],[2,'round'],[12,'glazed'],[26,'double_door'],[80,'royal']],
 window:[[1,'classic'],[3,'shutters'],[16,'lattice'],[60,'stained']],
 chimney:[[10,'brick_chimney'],[18,'stone_chimney'],[38,'copper_chimney']],
 fence:[[1,'wood_fence'],[6,'wicker'],[28,'hedge'],[90,'gilded']],
 mailbox:[[4,'wood_box'],[22,'iron_box']],
 light:[[1,'lamp'],[7,'double_lamp'],[45,'brazier']],
 furniture:[[8,'bench']],
 effect:[[10,'smoke'],[100,'royal_banners']]}
const at=(slot,level)=>LADDER[slot].reduce((a,[n,id])=>n<=level?id:a,null)
const lookAt=(level,own={})=>({...Object.fromEntries(Object.keys(LADDER).map(s=>[s,at(s,level)])),roof:'coral',facade:'terracotta',garden:'flowers',...own})

// lot, companion (row of pets.webp), level, own choices
const NEIGHBOURS=[
 [1,1,22,{roof:'lagoon',facade:'cream',garden:'rose_garden',left:'kennel'}],
 [2,2,12,{roof:'rose',facade:'lilac',garden:'flowers',window:'planter'}],
 [3,3,52,{roof:'slate',facade:'sage',garden:'topiary',effect:'smoke',right:'astro_clock'}],
 [4,4,8,{roof:'honey',facade:'cream',garden:'vegetable',left:'book_box'}],
 [5,5,36,{roof:'violet',facade:'lilac',garden:'zen',left:'pumpkin'}],
 [6,6,14,{roof:'moss',facade:'falun',garden:'pond'}],
 [7,7,5,{roof:'night',facade:'terracotta',garden:'bush',left:'bowl'}],
 [8,8,28,{roof:'rose',facade:'cream',garden:'rose_garden',right:'cherry_pot'}],
 [9,9,10,{roof:'lagoon',facade:'sage',garden:'vegetable'}],
 [11,2,56,{roof:'emerald',facade:'brick',garden:'topiary',furniture:'telescope'}],
 [12,1,20,{roof:'honey',facade:'falun',garden:'pond'}],
 [13,4,18,{roof:'violet',facade:'cream',garden:'flowers',left:'signpost'}],
 [14,5,6,{roof:'coral',facade:'sage',garden:'flowers'}],
 [17,3,24,{roof:'moss',facade:'cream',garden:'greenhouse'}],
 [19,8,11,{roof:'night',facade:'lilac',garden:'zen'}],
 [21,9,38,{roof:'honey',facade:'brick',garden:'vegetable'}],
 [24,6,7,{roof:'rose',facade:'terracotta',garden:'pond',left:'easel'}]]
// row of pets.webp → steps in a walk cycle
const CYCLE=[12,16,16,8,12,20,12,16,16,8]

// ───── Houses
const M=24,HOLD={door:[10,27],window:[8,12],chimney:[10,38],garden:[24,54],side:[14,30],mailbox:[10,26],light:[14,46],furniture:[18,34],decor:[14,46],top:[12,30]}
const FOOT={garden:[117,188],side:[46,172],mailbox:[76,196],light:[143,171],furniture:[157,196],left:[46,172],right:[164,158]}
const canvas=(w,h)=>Object.assign(document.createElement('canvas'),{width:w,height:h})
let D,sheet,pets,land,drops
const pieces={}
const frames=k=>(D.meta[k]&&D.meta[k].frames)||1
function piece(key,tint,t=0){
 const n=frames(key),f=t%n,roofs=tint.roof&&D.ramps.roof[tint.roof],id=key+'|'+f+'|'+(tint.roof||'')+'|'+(tint.facade||'')
 if(pieces[id])return pieces[id]
 const[x,y,w,h]=D.pos[key],c=canvas(w/n,h),g=c.getContext('2d',{willReadFrequently:true})
 g.drawImage(sheet,x+f*w/n,y,w/n,h,0,0,w/n,h)
 const map=new Map(),swap=(from,to)=>from.forEach((a,i)=>map.set(parseInt(a,16),parseInt(to[i],16)))
 if(roofs)swap(D.ramps.roof.coral,roofs)
 if(tint.facade)swap(D.ramps.facade.terracotta,D.ramps.facade[tint.facade])
 if(map.size){
  const p=g.getImageData(0,0,c.width,h),d=p.data
  for(let i=0;i<d.length;i+=4){if(!d[i+3])continue;const v=map.get(d[i]<<16|d[i+1]<<8|d[i+2]);if(v!==undefined){d[i]=v>>16;d[i+1]=v>>8&255;d[i+2]=v&255}}
  g.putImageData(p,0,0)
 }
 return pieces[id]=c
}
function shade(g,cx,cy,w,h){
 g.fillStyle='rgba(15,25,48,.4)'
 for(let y=Math.ceil(cy-h/2);y<=cy+h/2;y++){const r=w/2*Math.sqrt(Math.max(0,1-((y-cy)/(h/2))**2)),x=Math.ceil(cx-r),n=Math.floor(cx+r)-x+1;if(n>0)g.fillRect(x,y,n,1)}
}
function glow(g,x,y,r){
 const s=g.createRadialGradient(x,y,0,x,y,r);s.addColorStop(0,'rgba(255,146,65,.65)');s.addColorStop(1,'rgba(255,146,65,0)')
 g.fillStyle=s;g.fillRect(x-r,y-r,2*r,2*r)
}
/// Still picture plus the few parts that move, each cut out under whatever stands in front of it.
function assemble(layers,ground){
 const base=canvas(180+2*M,208+2*M),g=base.getContext('2d'),moving=[]
 g.translate(M,M)
 if(ground)shade(g,(ground[0][0]+ground[2][0])/2+2,(ground[1][1]+ground[3][1])/2+2,ground[2][0]-ground[0][0]+14,ground[1][1]-ground[3][1]+8)
 for(const l of layers){const s=D.meta[l.key]&&D.meta[l.key].shadow;if(s){const h=HOLD[l.hold]||[0,0];shade(g,l.x+(s.length>2?s[2]:h[0]),l.y+(s.length>2?s[3]:h[1]),s[0],s[1])}}
 layers.forEach((l,i)=>{
  for(const v of(D.meta[l.key]&&D.meta[l.key].glow)||[])glow(g,l.x+v[0],l.y+v[1],v[2])
  const n=frames(l.key)
  if(n===1){g.drawImage(piece(l.key,l.tint),l.x,l.y);return}
  const front=layers.slice(i+1).filter(o=>frames(o.key)===1)
  moving.push({x:l.x,y:l.y,fps:D.meta[l.key].fps||4,shots:Array.from({length:n},(_,t)=>{
   const p=piece(l.key,l.tint,t),c=canvas(p.width,p.height),q=c.getContext('2d')
   q.drawImage(p,0,0);q.globalCompositeOperation='destination-out'
   for(const o of front)q.drawImage(piece(o.key,o.tint),o.x-l.x,o.y-l.y)
   return c})})
 })
 return{base,moving}
}
const built=new Map()
function house(look,lot){
 const id=JSON.stringify(look)+(D.places[lot]?lot:'')
 if(built.has(id))return built.get(id)
 const a=D.anchors[look.architecture],place=D.places[lot]||{},L=[]
 const add=(key,x,y,hold='',tint={})=>{if(D.pos[key])L.push({key,x,y,hold,tint})}
 const put=(key,p,hold,shift=[0,0])=>{const t=D.meta[key]&&D.meta[key].tint;add(key,p[0]-HOLD[hold][0]+shift[0],p[1]-HOLD[hold][1]+shift[1],hold,t?{[t]:look[t]}:{})}
 const arch='architecture/'+look.architecture+'/',pane=w=>put('window/'+look.window+'_'+w.face,w.at,'window')
 if(look.fence)add('fence/'+look.fence+'_back',0,0)
 if(look.right)put('decor/'+look.right,FOOT.right,'decor',place.right)
 if(look.chimney)put('chimney/'+look.chimney,a.chimney,'chimney')
 add(arch+'wall',0,0,'',{facade:look.facade})
 a.windows.filter(w=>!w.over_roof).forEach(pane)
 put('door/'+look.door,a.door,'door')
 add(arch+'roof',0,0,'',{roof:look.roof})
 a.windows.filter(w=>w.over_roof).forEach(pane)
 add(arch+'over',0,0,'',{roof:look.roof,facade:look.facade})
 put('light/'+look.light,FOOT.light,'light')
 if(look.left)put('decor/'+look.left,FOOT.left,'decor')
 else put(D.pos['garden/'+look.garden+'_side']?'garden/'+look.garden+'_side':'garden/bush_side',FOOT.side,'side')
 put('garden/'+look.garden,FOOT.garden,'garden')
 if(look.fence)add('fence/'+look.fence+'_front',0,0)
 if(look.mailbox)put('mailbox/'+look.mailbox,FOOT.mailbox,'mailbox')
 if(look.furniture)put('furniture/'+look.furniture,FOOT.furniture,'furniture',place.furniture)
 if(look.effect==='smoke'&&look.chimney){const s=D.meta['chimney/'+look.chimney].smoke;if(s)add('effect/smoke',a.chimney[0]-22+s[0],a.chimney[1]-84+s[1])}
 if(look.effect==='royal_banners'){const m=a.banner||a.ridge;add('effect/royal_banners',m[0]-32,m[1]-38)}
 const h=assemble(L,a.ground);h.hit=a.hit
 built.set(id,h);return h
}
const alone=(key,hold)=>assemble([{key,x:90-hold[0],y:160-hold[1],hold:'',tint:{}}])
/// Drawn with the house's anchor (90, 160) at the origin.
function paint(g,h){
 g.drawImage(h.base,-90-M,-160-M)
 for(const m of h.moving)g.drawImage(m.shots[RM.matches?0:Math.floor(time*m.fps)%m.shots.length],m.x-90,m.y-160)
}

// ───── Paths
const node=i=>D.nodes[i],dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1])
function nearest(p){let k=0,best=1e9;D.nodes.forEach((n,i)=>{const d=dist(n,p);if(d<best){best=d;k=i}});return k}
function route(a,b){
 const seen=new Int32Array(D.nodes.length).fill(-1),q=[a];seen[a]=a
 for(let i=0;i<q.length&&seen[b]<0;i++){const n=node(q[i]);for(let k=2;k<n.length;k++)if(seen[n[k]]<0){seen[n[k]]=q[i];q.push(n[k])}}
 if(seen[b]<0)return[]
 const r=[b];while(b!==a){b=seen[b];r.push(b)}
 return r.reverse()
}

// ───── Residents
let time=0,walkers=[],me,task=null,marker=null,effects=[],bubble=null,water=null,civic=[]
const own={roof:'coral',facade:'terracotta',garden:'flowers'}
let level=1
function populate(){
 const add=(lot,row,look)=>{const l=D.lots[lot],n=node(l[3]);walkers.push({lot,row,look,name:l[2],home:l[3],pos:[n[0],n[1]],path:[],reserve:[],pause:1+walkers.length*7%11,speed:21+walkers.length%6*2,stride:0,depth:0,visits:0,swim:null,left:false,moving:false,happy:0,flip:lot>0&&n[0]>l[0]})}
 add(0,0,lookAt(level,own));me=walkers[0];me.pause=1e9
 NEIGHBOURS.forEach(([lot,row,lv,extra])=>add(lot,row,lookAt(lv,extra)))
 const spots=(key,hold,list)=>{const h=alone(key,hold);list.forEach(p=>civic.push({p,h}))}
 spots('civic/bench',[18,26],[[-215,8],[-213,71],[-75,-4],[146,290],[-440,152]])
 spots('civic/lantern',[14,46],[[-136,124],[-590,-280],[104,308],[496,150],[-638,180],[-336,300],[562,-268],[-120,260]])
 spots('civic/fountain',[61,75],[[-127,44]])
 spots('civic/cafe',[56,112],[[176,252]])
}
function stroll(w,i){
 if(w.reserve.length){w.path=w.reserve.reverse();w.reserve=[];return}
 const start=nearest(w.pos)
 if(dist(w.pos,node(w.home))>9){w.path=route(start,w.home);return}
 const way=route(start,stops[(i*5+w.visits*3+1)%stops.length]);w.visits++
 const taken=[];for(const o of walkers)if(o!==w){taken.push(o.pos);for(const n of o.path)taken.push(node(n));for(const n of o.reserve)taken.push(node(n))}
 const path=[];for(const n of way){const p=node(n);if(taken.some(q=>Math.abs(q[0]-p[0])<28&&Math.abs(q[1]-p[1])<25))break;path.push(n)}
 if(path.length<5){w.pause=time+3;return}
 w.path=path;w.reserve=path.slice()
}
let stops=[]
function arrive(w){
 w.pause=time+3+w.visits%5
 if(w!==me)return
 w.pause=1e9
 const t=task;task=null;marker=null
 if(t==='swim'){for(const o of walkers)if(o!==me&&o.swim!==null){o.swim=null;o.pos=BEACH.slice();o.depth=0}w.swim=time}
 else if(t==='wish'||t==='view'){effects.push({p:w.pos.slice(),t:time,kind:'star'});w.happy=time+1.8}
}
function swim(w,t){
 const f=Math.max(0,Math.min(1,Math.min(t,14-t)/2))
 w.pos=[BEACH[0]+28*Math.sin(t*.73)*f,BEACH[1]-(27+6*Math.cos(t*1.46))*f];w.depth=f;w.left=Math.cos(t*.73)<0
 if(t>=14){w.swim=null;w.pos=BEACH.slice();w.depth=0;w.pause=w===me?1e9:time+.5}
}
function send(kind,p){
 closeCard()
 if(me.swim!==null){me.swim=null;me.pos=BEACH.slice();me.depth=0}
 const goal=nearest(p);task=kind;marker=node(goal);follow=true
 me.path=route(nearest(me.pos),goal);me.speed=Math.min(136,Math.max(60,me.path.length*1.3));me.pause=0
 if(RM.matches){me.pos=node(goal).slice(0,2);me.path=[];arrive(me);if(me.swim!==null){swim(me,6);me.swim=null;me.pause=1e9}follow=false;const t=meView();cam.x=t[0];cam.y=t[1]}
 wake()
}
function tick(dt){
 time+=dt
 effects=effects.filter(e=>time-e.t<1.6)
 if(bubble&&time>bubble.end)bubble=null
 if(water&&time-water.t>2)water=null
 walkers.forEach((w,i)=>{
  w.moving=false
  if(w.swim!==null){swim(w,time-w.swim);return}
  if(time<w.pause||w===cardFor)return
  if(!w.path.length){if(w===me){if(task)arrive(w);return}stroll(w,i)}
  let budget=dt*w.speed
  while(w.path.length&&budget>1e-5){
   const p=node(w.path[0]),d=dist(w.pos,p)
   if(d<.001){w.path.shift();if(!w.path.length)arrive(w);continue}
   if(w!==me&&walkers.some(o=>o!==w&&Math.abs(o.pos[0]-p[0])<23&&Math.abs(o.pos[1]-p[1])<21&&dist(o.pos,p)<dist(o.pos,w.pos)))break
   const f=Math.min(1,budget/d);if(p[0]!==w.pos[0])w.left=p[0]<w.pos[0]
   w.pos[0]+=(p[0]-w.pos[0])*f;w.pos[1]+=(p[1]-w.pos[1])*f;w.stride+=d*f;budget-=d*f;w.moving=true
   if(f===1){w.path.shift();if(!w.path.length)arrive(w)}
  }
 })
}

// ───── Camera: whole device pixels per art pixel, so the art stays sharp
let k=2,scale=1,VW=0,VH=0,cam={x:0,y:0},goal=null,follow=false
const side=()=>getComputedStyle(panel).position==='absolute'
const rtl=getComputedStyle(sec).direction==='rtl'
/// Middle of the part of the map that the panel leaves free.
const offset=()=>side()?(panel.offsetWidth+40)/2/scale*(rtl?-1:1):0
const clamp=c=>{
 const w=VW/scale/2,h=VH/scale/2
 c.x=Math.max(LAND.x+w,Math.min(LAND.x+LAND.w-w,c.x));c.y=Math.max(LAND.y+h,Math.min(LAND.y+LAND.h-h,c.y));return c
}
const lotView=l=>[D.lots[l][0]+offset(),D.lots[l][1]-50]
const meView=()=>me.swim!==null?[-251+offset(),-181]:[me.pos[0]+offset(),me.pos[1]-25]
function fit(){
 const r=stage.getBoundingClientRect(),dpr=devicePixelRatio||1
 VW=r.width;VH=r.height;k=Math.max(1,Math.round((VW<700?1.34:Math.max(1.5,VW/1150))*dpr));scale=k/dpr
 cv.width=Math.ceil(VW/scale)+2;cv.height=Math.ceil(VH/scale)+2
 cv.style.width=cv.width*scale+'px';cv.style.height=cv.height*scale+'px'
 clamp(cam);wake()
}
const toWorld=(x,y)=>[cam.x+(x-VW/2)/scale,cam.y+(y-VH/2)/scale]
const toScreen=p=>[(p[0]-cam.x)*scale+VW/2,(p[1]-cam.y)*scale+VH/2]

const HEART=['.x.x.','xxxxx','xxxxx','.xxx.','..x..'],STAR=['..x..','..x..','xxxxx','.xxx.','.x.x.']
function stamp(g,rows,x,y,c){g.fillStyle=c;rows.forEach((r,j)=>[...r].forEach((v,i)=>{if(v==='x')g.fillRect(x+i,y+j,1,1)}))}
function drawPet(g,w){
 const x=Math.round(w.pos[0]),y=Math.round(w.pos[1]),side=w.moving||w.depth>0
 const nap=!side&&w!==me&&w.pause-time>5&&w!==cardFor
 const col=side?4+Math.round(w.stride*24/26)%CYCLE[w.row]:time<w.happy?3:nap?2:(time*10+w.lot*13|0)%43<2?1:0
 g.save();g.translate(x,y)
 if(w.depth===0){g.fillStyle='rgba(0,0,0,.32)';g.beginPath();g.ellipse(0,0,10,3,0,0,7);g.fill()}
 else{g.strokeStyle='rgba(120,235,255,.75)';g.beginPath();g.ellipse(0,0,14,4,0,0,7);g.stroke();g.beginPath();g.rect(-16,-40,32,41);g.clip();g.translate(0,Math.round(w.depth*(10+Math.sin(time*6))))}
 if(w.left)g.scale(-1,1)
 g.drawImage(pets,col*24,w.row*30,24,30,-12,-29,24,30)
 g.restore()
}
function draw(){
 const left=cam.x-VW/2/scale,top=cam.y-VH/2/scale,ox=Math.floor(left),oy=Math.floor(top),dpr=devicePixelRatio||1
 cv.style.transform=`translate(${-Math.round((left-ox)*k)/dpr}px,${-Math.round((top-oy)*k)/dpr}px)`
 const g=cv.getContext('2d');g.setTransform(1,0,0,1,0,0);g.imageSmoothingEnabled=false
 g.fillStyle='#264a56';g.fillRect(0,0,cv.width,cv.height)
 g.translate(-ox,-oy);g.drawImage(land,LAND.x,LAND.y)
 const x1=ox+cv.width,y1=oy+cv.height,f=Math.floor(time*12)%48
 g.drawImage(drops,f%8*118,(f/8|0)*145,118,145,-311,-277,118,145)
 if(x1>142&&ox<336)for(let lane=-2;lane<=2;lane++){
  const shift=Math.floor(time*(18-Math.abs(lane)*4))+lane*11
  for(let row=oy-25-(((oy-25-shift)%23)+23)%23;row<y1+25;row+=23){
   if(Math.abs(row-58)<19||Math.abs(row-375)<19||Math.abs(row-314)<27)continue
   const mid=241+32*Math.sin((row-58)/77)+16*Math.sin((row-58)/34),wide=33+4*Math.sin(row/17)+7*Math.cos(row/67)
   g.fillStyle=`rgba(100,225,250,${.26+Math.sin(row/14+lane)*.16})`;g.fillRect(Math.round(mid+lane*wide*.28),row,5,1)
  }
 }
 const near=(p,a,b)=>p[0]>ox-a&&p[0]<x1+a&&p[1]>oy-10&&p[1]<y1+b,items=[]
 for(const c of civic)if(near(c.p,114,184))items.push([c.p[1],()=>{g.save();g.translate(c.p[0],c.p[1]);paint(g,c.h);g.restore()}])
 for(const w of walkers){
  const l=D.lots[w.lot]
  if(near(l,114,184))items.push([l[1],()=>{
   g.save();g.translate(l[0],l[1]);if(w.flip)g.scale(-1,1);paint(g,house(w.look,w.lot))
   if(water&&water.w===w)g.drawImage(piece('gesture/water',{},Math.floor((time-water.t)*6)),3,-2)
   g.restore()}])
  if(near(w.pos,18,40))items.push([w.pos[1],()=>drawPet(g,w)])
 }
 items.sort((a,b)=>a[0]-b[0]).forEach(i=>i[1]())
 if(marker){const y=Math.round(marker[1]-13+(RM.matches?0:Math.sin(time*6)*1.5)),x=marker[0];g.fillStyle='#ffcf70';for(let i=0;i<4;i++)g.fillRect(x-3+i,y+i,7-2*i,1)}
 for(const e of effects){const y=Math.round(e.p[1]-34-14*(time-e.t));e.kind==='star'?stamp(g,STAR,Math.round(e.p[0])-2,y,'#ffe08a'):stamp(g,HEART,Math.round(e.p[0])-2,y,'#ff8fb0')}
}

// ───── What floats over the map: a name or a few words, and a neighbor's card
let hover=null,cardFor=null
const place=(el,p,up)=>{
 const[x,y]=toScreen(p),w=el.offsetWidth/2,h=el.offsetHeight
 const free=side()&&!rtl?panel.offsetLeft-8:VW-8,from=side()&&rtl?panel.offsetLeft+panel.offsetWidth+8:8
 el.style.transform=`translate(${Math.round(Math.max(from,Math.min(free-2*w,x-w)))}px,${Math.round(Math.max(8,Math.min(VH-h-8,y-up*scale-h)))}px)`
}
function overlay(){
 const b=bubble||(hover&&hover!==cardFor?{w:hover,text:hover===me?'':hover.name}:null),text=b?b.text:''
 tag.hidden=!text;tag.classList.toggle('talk',!!bubble)
 if(text){if(tag.textContent!==text)tag.textContent=text;place(tag,b.w.pos,34)}
 if(cardFor)place(card,[D.lots[cardFor.lot][0],D.lots[cardFor.lot][1]],96)
}
const say=(w,name,sec=2.6)=>{bubble={w,text:$(`[data-say="${name}"]`).textContent.trim(),end:time+sec};if(RM.matches)setTimeout(()=>{bubble=null;wake()},sec*1000)}
function openCard(w){
 cardFor=w;card.querySelector('b').textContent=w.name;card.querySelector('[data-lv]').textContent=NEIGHBOURS.find(n=>n[0]===w.lot)[2]
 card.querySelectorAll('button').forEach(b=>b.disabled=false);card.hidden=false;follow=false;go(lotView(w.lot))
}
function closeCard(){if(cardFor){cardFor=null;card.hidden=true}}
function go(p){goal=clamp({x:p[0],y:p[1]});if(RM.matches){cam.x=goal.x;cam.y=goal.y;goal=null}wake()}

// ───── The loop stops when the village is off screen; with reduced motion, it only draws after an action
let raf=0,last=0,seen=false,ready=false
function wake(){if(ready&&!raf&&seen&&!document.hidden){last=0;raf=requestAnimationFrame(loop)}}
function loop(now){
 raf=0
 const dt=last?Math.min(.1,(now-last)/1000):1/60;last=now
 if(!RM.matches)tick(dt)
 if(follow){const p=meView();goal=clamp({x:p[0],y:p[1]});if(!task&&me.swim===null&&Math.hypot(goal.x-cam.x,goal.y-cam.y)<1)follow=false}
 if(goal&&!drag){const f=1-Math.exp(-dt*4);cam.x+=(goal.x-cam.x)*f;cam.y+=(goal.y-cam.y)*f;if(!follow&&Math.hypot(goal.x-cam.x,goal.y-cam.y)<.3)goal=null}
 draw();overlay()
 if(!RM.matches&&seen&&!document.hidden)raf=requestAnimationFrame(loop)
}

// ───── Pointer: a click acts, a drag moves the map. The page keeps its own scroll.
let drag=null
const at2=e=>{const r=stage.getBoundingClientRect();return[e.clientX-r.left,e.clientY-r.top]}
const petAt=p=>walkers.filter(w=>Math.abs(w.pos[0]-p[0])<16&&w.pos[1]-p[1]>-6&&w.pos[1]-p[1]<30).sort((a,b)=>dist(a.pos,p)-dist(b.pos,p))[0]
const homeAt=p=>walkers.filter(w=>{const l=D.lots[w.lot],h=house(w.look,w.lot).hit,x=(p[0]-l[0])*(w.flip?-1:1)+90,y=p[1]-l[1]+160;return x>h[0]&&x<h[2]&&y>h[1]&&y<h[3]}).sort((a,b)=>D.lots[b.lot][1]-D.lots[a.lot][1])[0]
function act(p){
 const w=petAt(p)
 if(w){closeCard();w.happy=time+1.8;effects.push({p:w.pos.slice(),t:time,kind:'heart'});if(w!==me){w.pause=Math.max(w.pause,time+2.6);say(w,['hello','lake','wish'][w.visits%3]);w.visits++}
  if(RM.matches)setTimeout(()=>{effects=[];w.happy=0;wake()},1600);wake();return}
 const h=homeAt(p)
 if(h===me){closeCard();follow=false;go(lotView(0));if(!RM.matches)panel.animate([{boxShadow:'0 0 0 3px #ffcf70'},{boxShadow:'0 0 0 3px #ffcf7000'}],{duration:900});return}
 if(h){openCard(h);return}
 if(Math.abs(p[0]+253)<58&&p[1]>-253&&p[1]<-139)return send('swim',BEACH)
 if(Math.abs(p[0]+133)<43&&Math.abs(p[1]-27)<33)return send('wish',PLAZA)
 if(Math.abs(p[0]+97)<50&&Math.abs(p[1]+355)<52)return send('view',SUMMIT)
 send('walk',p)
}
cv.addEventListener('pointerdown',e=>{if(e.button||!ready)return;drag={x:e.clientX,y:e.clientY,cx:cam.x,cy:cam.y,moved:false};cv.setPointerCapture(e.pointerId)})
cv.addEventListener('pointermove',e=>{
 if(!ready)return
 if(drag){
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y
  if(!drag.moved&&Math.hypot(dx,dy)<6)return
  if(!drag.moved){drag.moved=true;follow=false;goal=null;stage.classList.add('drag')}
  cam.x=drag.cx-dx/scale;cam.y=drag.cy-dy/scale;clamp(cam);wake();return
 }
 if(e.pointerType!=='mouse')return
 const p=toWorld(...at2(e)),w=petAt(p),h=w||homeAt(p)
 if(hover!==(w||null)){hover=w||null;wake()}
 cv.style.cursor=h?'pointer':''
})
const drop=e=>{const d=drag;drag=null;stage.classList.remove('drag');if(d&&!d.moved&&e.type==='pointerup')act(toWorld(...at2(e)))}
cv.addEventListener('pointerup',drop);cv.addEventListener('pointercancel',drop)
cv.addEventListener('pointerleave',()=>{if(hover){hover=null;wake()}})
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeCard()})

$$('[data-go]').forEach(b=>b.addEventListener('click',()=>{
 if(!ready)return
 const g=b.dataset.go
 g==='swim'?send('swim',BEACH):g==='wish'?send('wish',PLAZA):g==='view'?send('view',SUMMIT):send('walk',node(D.lots[0][3]))
}))
card.addEventListener('click',e=>{
 const b=e.target.closest('button'),w=cardFor;if(!b||!w)return
 b.disabled=true
 if(b.dataset.act==='like'){const l=D.lots[w.lot];[-14,4,18].forEach((x,i)=>effects.push({p:[l[0]+x,l[1]-20-i*7],t:time+i*.12,kind:'heart'}));w.happy=time+2;if(RM.matches)setTimeout(()=>{effects=[];wake()},1600)}
 else{water={w,t:time};w.happy=time+3;say(w,'thanks',3);if(RM.matches)setTimeout(()=>{water=null;wake()},1600)}
 wake()
})

// ───── My house
const names=Object.fromEntries($$('[data-home]').map(e=>[e.dataset.home,e]))
function dress(){
 $$('[data-slot] button').forEach(b=>{
  const slot=b.parentElement.dataset.slot,need=+b.dataset.need||1
  b.disabled=need>level
  if(b.disabled&&own[slot]===b.dataset.id)own[slot]=b.parentElement.querySelector('button').dataset.id
 })
 $$('[data-slot]').forEach(s=>{
  s.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.id===own[s.dataset.slot]))
  const o=$(`[data-pick="${s.dataset.slot}"]`);if(o)o.textContent=s.querySelector('[aria-pressed=true] .vh').textContent.trim()
 })
 const look=lookAt(level,own),next=LADDER.architecture.find(([n])=>n>level)
 for(const id in names)names[id].hidden=id!==look.architecture
 $$('[data-n]').forEach(e=>e.textContent=level);range.style.setProperty('--p',(level-1)/99*100+'%')
 range.setAttribute('aria-valuetext',level+', '+names[look.architecture].textContent.trim())
 $('[data-more]').hidden=!next;$('[data-top]').hidden=!!next
 if(next)$('[data-next]').textContent=next[0]
 if(!me)return
 const grown=look.architecture!==me.look.architecture
 me.look=look
 if(grown)[-24,-4,16].forEach((x,i)=>effects.push({p:[x,-52-i%2*12],t:time+i*.1,kind:'star'}))
 // Show the house if the map is elsewhere
 const v=lotView(0);if(!follow&&Math.hypot(v[0]-cam.x,v[1]-cam.y)>40||follow&&!task){follow=false;closeCard();go(v)}
 if(RM.matches)setTimeout(()=>{effects=[];wake()},900)
 wake()
}
range.addEventListener('input',()=>{level=+range.value;dress()})
$$('[data-slot]').forEach(s=>s.addEventListener('click',e=>{const b=e.target.closest('button');if(b){own[s.dataset.slot]=b.dataset.id;dress()}}))
level=+range.value;dress()

// ───── Loading, when the visitor gets close
const image=f=>{const i=new Image();i.src=BASE+f;return i.decode().then(()=>i)}
async function load(){
 [D,sheet,pets,land,drops]=await Promise.all([fetch(BASE+'data.json').then(r=>{if(!r.ok)throw r.status;return r.json()}),image('pieces.webp'),image('pets.webp'),image('land.webp'),image('drops.webp')])
 stops=STOPS.map(nearest);populate()
 // One house at a time, so that the page never freezes
 for(const w of walkers){house(w.look,w.lot);await new Promise(r=>setTimeout(r))}
 ready=true;fit();const v=lotView(0);cam.x=v[0];cam.y=v[1];clamp(cam)
 // A few minutes into the evening: the neighbors are already out
 if(!RM.matches)for(let i=0;i<160;i++)tick(.1)
 new ResizeObserver(fit).observe(stage)
 stage.classList.add('ready');wake()
}
let asked=false
new IntersectionObserver(es=>{if(!asked&&es.some(e=>e.isIntersecting)){asked=true;load().catch(()=>{asked=false})}},{rootMargin:'1200px 0px'}).observe(stage)
new IntersectionObserver(es=>{seen=es[es.length-1].isIntersecting;seen?wake():raf&&(cancelAnimationFrame(raf),raf=0)}).observe(stage)
document.addEventListener('visibilitychange',wake)
RM.addEventListener&&RM.addEventListener('change',wake)
})();
