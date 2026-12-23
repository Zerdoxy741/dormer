// The roof of the home page's Mac: pixel art drawn on a canvas, 1 unit = 1 px of a 336 × 83 image.
// Snow and Christmas lights in December and on January 1st; the same chalet without them from January 2nd.
(function(){
const cv=document.getElementById('roof'),house=document.getElementById('house')
if(!cv||!house)return
const d=new Date(),xmas=d.getMonth()===11||(d.getMonth()===0&&d.getDate()===1)
const RM=matchMedia('(prefers-reduced-motion: reduce)')
const W=cv.width,H=cv.height,screen=cv.getContext('2d')
const pal=['1e1936','422738','693541','93494a','c66a54','f99767']
const night='#10112a',ink='#21192c',gold='#ffbd5b',ice='#fff6ca'
let ctx,seed=3921
function rnd(){seed=(seed*1664525+1013904223)>>>0;return seed/4294967296}
function r(x,y,w,h,c){ctx.fillStyle=c.length===6?'#'+c:c;ctx.fillRect(Math.round(x),Math.round(y),w,h)}
function dot(x,y,c){r(x,y,1,1,c)}
function disk(x,y,a,c){for(let j=-a;j<=a;j++){const i=Math.round(Math.sqrt(a*a-j*j));r(x-i,y+j,i*2+1,1,c)}}
function halo(x,y,a,c){const g=ctx.createRadialGradient(x,y,0,x,y,a);g.addColorStop(0,c);g.addColorStop(1,'#ff912000');ctx.fillStyle=g;ctx.fillRect(Math.round(x-a),Math.round(y-a),2*a,2*a)}
function layer(paint){const c=document.createElement('canvas');c.width=W;c.height=H;ctx=c.getContext('2d');paint();return c}

function chimney(x,y){
 r(x-6,y,13,57-y,night);r(x-5,y,11,56-y,'#45283a')
 for(let j=0;j<9;j++)for(let a=-5;a<6;a++)if((a+5+j%2*3)%6&&y+j*3+2<56)r(x+a,y+j*3,1,2,a>2?'#864454':j%2?'#b66059':'#a15251')
 r(x-8,y-3,17,5,night);r(x-7,y-2,15,2,'#865061');r(x-7,y-2,13,1,'#e39772')
 if(xmas){r(x-8,y-4,17,2,'#b4d7ff');r(x-6,y-5,13,2,'#fffaff');r(x+5,y-3,1,4,'#e2f5ff')}
}
function gable(x,top,rad,base){
 const h=base-top
 for(let j=0;j<=h;j++){const a=Math.floor(j*rad/h);r(x-a,top+j,2*a+1,1,j%3===0?'#372239':'#76404a')}
 for(let a=-rad;a<=rad;a++){
  const y=top+Math.floor(Math.abs(a)*h/rad)
  r(x+a,y-3,1,9,night);r(x+a,y+3,1,2,'#a05a4d');dot(x+a,y+3,'#ec995e')
  r(x+a,y-2,1,4,pal[3]);dot(x+a,y-2,pal[5]);if(a%4===0)r(x+a,y-1,1,3,pal[1])
  if(xmas){r(x+a,y-4,1,4,'#a3bcf0');r(x+a,y-4,1,2,'#fffafa');if(rnd()<.1)r(x+a,y,1,2,'#d7eaff')}
 }
}
function glass(x,y,w,h){
 r(x-2,y-2,w+4,h+5,night);r(x-1,y-1,w+2,h+2,'#aa6549');r(x,y,w,h,'#ff9137');r(x+1,y+1,w-2,h-1,gold);r(x+1,y+3,w-2,h-4,ice)
 r(x+Math.floor(w/2),y,1,h,ink);r(x,y+3,w,1,ink);r(x-2,y+h+1,w+4,1,'#d7895a');halo(x+w/2,y+4,12,'#ffad373d')
}
const icicles=[]
const roof=layer(()=>{
 for(let n=0;n<199;n++)rnd()
 chimney(76,32)
 for(let j=0;j<6;j++){
  const y=45+j*5,m=31-j*4
  for(let a=m;a<W-m;a++){
   const c=(a+5*(j%2))%10,t=(j+Math.floor((a+5*(j%2))/10)*7)%5
   r(a,y,1,6,pal[0]);r(a,y,1,c===0?2:4,pal[(t===1?4:3)-(j>3?1:0)])
   dot(a,y,pal[4]);if(c===1||c===2)dot(a,y+1,pal[5]);if(c===9)r(a,y+1,1,3,pal[1])
  }
 }
 for(let a=7;a<329;a++){
  const ly=45+Math.max(0,Math.ceil((31-Math.min(a,335-a))/4)*5)
  r(a,ly-2,1,2,night);dot(a,ly-1,pal[5])
  if(xmas){const l=Math.round(2+Math.sin(a*.27)+Math.cos(a*.5));r(a,ly-3,1,3+l,'#a2b9ee');r(a,ly-4,1,l+2,'#f3f5ff');if(rnd()<.07)r(a,ly-1,1,5,'#c7e4ff')}
 }
 r(7,74,322,3,night);r(8,74,320,1,'#956074')
 if(xmas)for(let a=12;a<324;a++){
  const l=2+Math.round(1.6*Math.sin(a*.25));r(a,72-l,1,l,'#becff5');r(a,71-l,1,l,'#faf9ff')
  if((a<114||a>222)&&rnd()<.09)icicles.push([a,2+Math.floor(4*rnd())])
 }
 gable(168,14,54,49)
 glass(160,29,17,13);r(158,45,21,2,xmas?'#fff5ff':'#a85b42')
 for(const z of [150,185]){r(z,37,2,10,ink);r(z,37,1,10,'#c9845f')}
 r(120,49,96,28,night);r(122,50,92,27,'#633c47');r(124,51,88,26,'#000000');r(119,48,98,2,ink);r(121,48,94,1,'#db8053')
 for(const a of [123,213])r(a,51,1,26,'#c16b46')
})
// the attic lights up when the notch opens
const attic=layer(()=>{
 const warm=['#7a3f1c','#b4632a','#e08d35','#ffb84d','#ffd98a'],B=[0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5]
 for(let y=51;y<77;y++)for(let x=124;x<212;x++){
  const v=(1-Math.hypot((x-167.5)/43,(y-78)/25))*5.4+B[y%4*4+x%4]/16-.5
  if(v>=0)dot(x,y,warm[Math.min(4,Math.floor(v))])
 }
 halo(168,35,20,'#ffb84d66')
})

let now=0,last=0,next=0,puffs=[],light=0,raf=0,seen=false
function advance(dt){
 now+=dt;next-=dt
 if(next<=0){next=.36+rnd()*.25;puffs.push({x:76+rnd()*2-1,y:27,a:0,v:rnd()*1.5+5,dx:0,n:rnd()*6.28,life:4+rnd()*.8})}
 for(const z of puffs){z.a+=dt;z.dx+=(1+z.a*1.6+Math.sin(z.a*2.7+1+now)*2-z.dx)*dt*2;z.x+=z.dx*dt;z.y-=dt*z.v}
 puffs=puffs.filter(z=>z.a<z.life)
 const goal=house.classList.contains('lit')?1:0;light+=Math.max(-dt/.6,Math.min(dt/.6,goal-light))
}
function christmasLights(t){
 const colors=['#ffce56','#ff4852','#ffd872','#45dfaa']
 for(let side=0;side<2;side++)for(let n=0;n<=88;n++){
  const x=side?304-n:31+n,y=52+Math.round(7*Math.abs(Math.sin(n*Math.PI/44)))
  r(x,y,1,1,'#271b30')
  if(n%8!==4)continue
  const j=Math.floor(n/8)+side*11,shine=.5+.5*Math.sin(t*2.7-j*1.35),color=colors[j%4]
  r(x,y+1,1,2,'#242038');r(x-1,y+3,3,2,'#592d34')
  ctx.globalAlpha=.35+.65*shine;r(x-1,y+3,3,2,color);dot(x,y+5,color)
  ctx.globalAlpha=shine;ctx.globalCompositeOperation='lighter'
  const g=ctx.createRadialGradient(x+.5,y+4,0,x+.5,y+4,7);g.addColorStop(0,color+'c0');g.addColorStop(1,color+'00')
  ctx.fillStyle=g;ctx.fillRect(x-7,y-3,15,15)
  ctx.globalCompositeOperation='source-over';r(x,y+3,1,2,'#fffada');ctx.globalAlpha=1
 }
}

// Dormer's cat: it walks, hops, sits, sleeps… and sometimes has a little accident
const atlas=new Image();atlas.onload=()=>{if(!raf)draw()};atlas.src='/roof-cat.png'
const epoch=4.95
function walkCat(f,squat){
 const wave=Math.sin(f*Math.PI/6),y=12-Math.round(wave*wave)
 const colors={'#':'382436',f:'ffe8c9',s:'ebb28d',w:'fff9e9',i:'2b1d30',p:'fc879a',x:'ffffff'}
 function stamp(rows,x,y){rows.forEach((row,j)=>[...row].forEach((ch,k)=>{if(colors[ch])dot(x+k,y+j,colors[ch])}))}
 for(let i of [1,0]){
 if(!i){
 stamp(["..###..", ".#wwf#.", "#wfff#.", "#fs##..", "#ff#...", "#sf#...", ".#ff#..", "..#ff#.", "...#sf#"],wave>.3?1:0,y-6)
 stamp(['...###########...','..#wwwwwwfffff#..','.#sfsffsffffffs#.','#sfffffffffffffs#','#sfffffffffffffs#','#sfffffffffffffs#','.#sssssssssssss#.','..#sssssssssss#..','...###########...'],3,y)
 }
 for(let a of [0,1]){
 let p=(f+i*6+a*3)%12,d=squat?(a?1:2):p<=6?3-p:p-9,b=22-(squat?3:0)-(squat||p<=6?0:Math.min(2,p-6,12-p)),x=a?15:6
 for(let k of [1,0])for(let j=0;j<4;j++)r(x+Math.trunc(d*j/3)-k,b-5+j,3+k*2,3,k?colors['#']:i?'b57762':colors.f)
 r(x+d-1,b-2,6,2,colors['#']);r(x+d,b,4,1,colors['#']);r(x+d,b-2,3,1,i?'b57762':colors.f);r(x+d,b-1,4,1,i?colors.s:colors.w)
 }
 }
 stamp(["..##........##..", ".#wf#......#wf#.", ".#wpf######fpf#.", ".#wppfffsfsppf#.", ".#ffffwffsffff#.", "#wfffffffffffff#", "#wfffffffffffff#", "#ffffffffffffff#", "#fffffixffffixf#", "#fffffiiffffiif#", "#fffffiiffppiff#", "#sspppffwwwwww#.", ".#ffssffwwiwiw#.", "..##ffffwwwiww#.", "....###ssss###..", ".......####....."],8,y-10)
 r(6,y,4,1,colors.w);r(7,y+2,3,1,colors.w)
}
function cat(){
 let t=(now-epoch+24)%24,x=230+Math.min(t,5)*12,dir=1,pose=-1,hop=0
 if(t>=5){x=290;pose=t<7?0:t<9?1:2}
 if(t>=14){dir=-1;x=290-12*Math.min(5,t-14);pose=t<19?-1:0}
 let u=Math.floor((now-epoch)/24)%3===0?t-19.5:-1
 if(u>=0&&u<3.7){
 if(u<1.6){pose=-1;hop=-3}
 else {pose=0;hop=5*Math.max(0,Math.sin(Math.PI*Math.min(1,(u-1.6)*2)))}
 }else if(pose<0&&t<5)hop=7*Math.sin(Math.PI*Math.min(1,Math.max(0,(t-2)*1.3)))

 ctx.save();ctx.translate(Math.round(x),xmas?41:43);ctx.scale(dir,1)
 if(u>.3&&u<3.7){
 ctx.globalAlpha=Math.min(1,(u-.3)*4,(3.7-u)*1.25)
 r(-20,0,Math.min(9,Math.ceil((u-.3)*9)),1,'ffd465')
 if(u<1.45)for(let k=0;k<4;k++){let q=(k/4+u*2)%1;dot(-7-9*q,-4+4*q*q,'ffe275')}
 ctx.globalAlpha=1
 }
 ctx.translate(-12,-23-Math.round(hop));if(hop<0)ctx.translate(0,3+Math.round(hop))
 ctx.imageSmoothingEnabled=false
 if(pose<0)walkCat(hop<0?0:(dir===1 ? Math.round(x)-230 : 290-Math.round(x))%12,hop<0)
 else if(atlas.naturalWidth)ctx.drawImage(atlas,24*pose,24*(t%3<.16?2:Math.floor(t*1.35)%2),24,24,0,0,24,24)
 ctx.restore()
}
function draw(){
 ctx=screen;ctx.clearRect(0,0,W,H);ctx.drawImage(roof,0,0)
 if(light>0){ctx.globalAlpha=light;ctx.drawImage(attic,0,0);ctx.globalAlpha=1}
 // the icicles hang over the screen only when the whole house shows, never over the notch being demonstrated
 if(!house.dataset.k||house.dataset.k==='cat')for(const [x,h] of icicles)r(x,74,1,h,'#d5eaff')
 for(const z of puffs){
  const f=z.a/z.life,a=Math.round(1+f*4),x=z.x,y=z.y
  ctx.globalAlpha=.55*(1-f)**1.25*Math.min(1,Math.max(0,(y-4)/9))
  disk(x,y,a,'#bcc5e6');disk(x+Math.cos(z.n)*a,y-a*.6,Math.ceil(a*.7),'#c3caeb');disk(x-a*.5,y-a,Math.max(1,a-1),'#d7dcfa')
 }
 ctx.globalAlpha=1
 if(xmas){
  christmasLights(now)
  for(let k=0;k<57;k++){const y=(k*41+now*(2+k%4))%73;if(y<48){ctx.globalAlpha=(.4+k%3*.2)*Math.min(1,y/8);dot((k*89+Math.sin(k+y*.12)*3)%335,y,'#fafbff')}}
  ctx.globalAlpha=1
 }
 cat()
}
function frame(t){
 raf=0
 if(!seen||RM.matches)return
 if(t-last>=65){advance(Math.min(.12,(t-last)/1000));draw();last=t}
 raf=requestAnimationFrame(frame)
}
function run(){if(RM.matches){light=house.classList.contains('lit')?1:0;draw()}else if(seen&&!raf)raf=requestAnimationFrame(frame)}
for(let i=0;i<90;i++)advance(.055)
draw()
new IntersectionObserver(es=>{seen=es[es.length-1].isIntersecting;run()}).observe(cv)
new MutationObserver(()=>{if(RM.matches)run()}).observe(house,{attributes:true,attributeFilter:['class','data-k']})
RM.addEventListener('change',run)
})()
