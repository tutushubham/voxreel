// Clay kit: little chefs, an inspector, cards and props, moved by simple keyframes.
import * as T from 'three';import {RoundedBoxGeometry as RB} from '/film/vendor/RoundedBoxGeometry.js';
export {T};
export const C={cream:'#fff4df',mint:'#5fb8a0',tom:'#e23d28',dark:'#3b1f14',steel:'#cfd6d4',wood:'#c9854a',blue:'#7fb6e6',peach:'#ff9d7a',lil:'#b79be8',must:'#f0b83a',green:'#3f9e5a',grey:'#b9b2a6',pink:'#f49ab0',night:'#26335c'};
let q=5;export const rnd=()=>(q=q*16807%2147483647)/2147483647;
const cv=document.createElement('canvas');cv.width=cv.height=256;{const c=cv.getContext('2d');c.fillStyle='#808080';c.fillRect(0,0,256,256);for(let i=0;i<260;i++){const v=rnd()>.5?150:106;c.fillStyle=`rgba(${v},${v},${v},.35)`;c.beginPath();c.ellipse(rnd()*256,rnd()*256,4+rnd()*16,2+rnd()*7,rnd()*3,0,7);c.fill()}}
const bump=new T.CanvasTexture(cv);bump.wrapS=bump.wrapT=T.RepeatWrapping;
const mats={};export const M=c=>mats[c]??=new T.MeshStandardMaterial({color:C[c]||c,roughness:.78,bumpMap:bump,bumpScale:2.2});
const geo={};const G=(k,f)=>geo[k]??=f();
export const box=(w,h,d,r=.1)=>G(`b${w},${h},${d},${r}`,()=>new RB(w,h,d,4,Math.min(r,w/2.01,h/2.01,d/2.01)));
export const ball=()=>G('s',()=>new T.SphereGeometry(1,28,20));
export const cyl=(a,b,h)=>G(`c${a},${b},${h}`,()=>new T.CylinderGeometry(a,b,h,28));
export const cap=(r,l)=>G(`p${r},${l}`,()=>new T.CapsuleGeometry(r,l,6,12));
export const mk=(g,m,p,par,sc,rot)=>{const o=new T.Mesh(g,typeof m=='string'?M(m):m);o.position.set(...p);if(sc)o.scale.set(...(Array.isArray(sc)?sc:[sc,sc,sc]));if(rot)o.rotation.set(...rot);o.castShadow=o.receiveShadow=true;par.add(o);return o};

// ---- keyframes: every value is worked out from the time alone, so any frame can be drawn on its own
export const E={lin:x=>x,out:x=>1-(1-x)**3,in:x=>x**3,io:x=>x<.5?4*x**3:1-(-2*x+2)**3/2,back:x=>1+2.7*(x-1)**3+1.7*(x-1)**2,el:x=>x<=0?0:x>=1?1:2**(-9*x)*Math.sin((x*8-.75)*2.094)+1,step:()=>1};
export const nodes=[];let cur=null;export const cues=[];
export const snd=(n,t,g=1)=>cues.push([n,+t.toFixed(3),g]);
export class Node{constructor(o,d={}){this.o=o;this.d={x:0,y:0,z:0,rx:0,ry:0,rz:0,s:1,sq:1,...d};this.v={...this.d};this.k=[];nodes.push(this);if(!o.parent&&cur)cur.add(o)}
 at(t){Object.assign(this.v,this.d);for(const[t0,d,,b,e]of this.k){if(t<t0)break;const f=d?e(Math.min(1,(t-t0)/d)):1;for(const a in b)this.v[a]+=(b[a]-this.v[a])*f}this.draw(t)}
 draw(){const v=this.v,o=this.o;o.visible=v.s>.004;o.position.set(v.x,v.y,v.z);o.rotation.set(v.rx,v.ry,v.rz);o.scale.set(v.s*(1+(1-v.sq)*.6),v.s*v.sq,v.s*(1+(1-v.sq)*.6))}}
export const to=(n,p,t,d=.3,e=E.out)=>{for(const m of[n].flat())m.k.push([t,d,0,p,e]);return n};
export const pop=(n,t,s=1,quiet)=>{[n].flat().forEach((m,i)=>{m.d.s=0;m.k.push([t+i*.07,.38,0,{s},E.back]);if(!quiet)snd('pop',t+i*.07)});return n};
export const gone=(n,t,d=.18)=>to(n,{s:0},t,d,E.in);
export const drop=(n,t,h=6,y)=>{for(const m of[n].flat()){const Y=y??m.d.y;m.d.y=h+Y;const S=m.d.s;m.d.s=0;to(m,{s:S},t,0);to(m,{y:Y},t,.32,E.in);to(m,{sq:.78},t+.32,.07);to(m,{sq:1},t+.39,.7,E.el);snd('thump',t+.31)}return n};
export const hop=(n,t,h=.35,d=.32)=>{for(const m of[n].flat()){const y=m.yy??m.d.y;to(m,{y:y+h},t,d/2);to(m,{y},t+d/2,d/2,E.in)}return n};
export const shake=(n,t,k=5,a=.08,ax='rz')=>{for(let i=0;i<k;i++)to(n,{[ax]:i%2?-a:a},t+i*.08,.08,E.lin);to(n,{[ax]:0},t+k*.08,.12);return n};
export const sortKeys=()=>nodes.forEach(n=>n.k.sort((a,b)=>a[0]-b[0]));
export const setParent=g=>cur=g;
export const N=(o,d)=>new Node(o,d);
export const grp=(f,d)=>{const g=new T.Group();f(g);return N(g,d)};

// ---- characters
let id=0;
export class Chef extends Node{constructor({body='mint',head='cream',boss,hat='cream',mono,nohat,person}={},d={}){const g=new T.Group();super(g,{hx:0,hy:0,hz:0,al:.45,ar:.45,f:0,fr:0,hs:1,m:0,ex:0,ey:0,hat:1,wob:1,bl:1,...d});this.id=id++;
 const ap=body=='mint'?'cream':'mint';mk(box(.72,.62,.55,.2),body,[0,.4,0],g);if(!person)mk(box(.5,.34,.08,.04),ap,[0,.36,.27],g);
 this.L=[-1,1].map(e=>{const a=new T.Group();a.position.set(e*.38,.58,.04);mk(cap(.085,.26),person?body:head,[0,-.2,0],a);mk(ball(),head,[0,-.4,0],a,.115);g.add(a);return a});
 const h=this.h=new T.Group();h.position.y=.98;g.add(h);
 person?mk(ball(),head,[0,.02,0],h,[.42,.4,.38]):mk(box(.86,.64,.66,.2),head,[0,0,0],h);const fz=person?.355:.335;
 this.eye=[-.19,.19].map(e=>mk(ball(),'dark',[e,.05,fz],h,[.075,.1,.04]));
 const mo=this.mouth=[];const arc=(r)=>new T.TorusGeometry(.1,.025,8,20,Math.PI);
 const a=mk(arc(),'dark',[0,-.11,fz],h);a.rotation.z=Math.PI;mo.push(a);mo.push(mk(box(.18,.045,.04,.02),'dark',[0,-.15,fz],h));mo.push(mk(ball(),'dark',[0,-.16,fz],h,[.065,.08,.04]));mo.push(mk(arc(),'dark',[0,-.2,fz],h));
 this.brow=[-1,1].map(e=>mk(box(.17,.045,.04,.02),'dark',[e*.2,.2,fz],h,1,[0,0,e*.45]));
 this.hat=new T.Group();h.add(this.hat);if(person){mk(ball(),'dark',[0,.17,-.06],this.hat,[.45,.32,.4]);mk(ball(),'dark',[-.2,.33,.16],this.hat,[.2,.12,.16]);mk(ball(),'dark',[.08,.36,.17],this.hat,[.24,.12,.16])}
 else if(!nohat){const t=boss?.3:0;mk(cyl(.27,.25,.26+t),hat,[0,.42+t/2,0],this.hat);for(const[x,b,c,r]of[[0,.68,0,.25],[-.2,.6,.05,.2],[.2,.6,.05,.2],[0,.6,.18,.19]])mk(ball(),hat,[x*(boss?1.25:1),b+t,c],this.hat,r*(boss?1.2:1));if(boss){mk(cyl(.275,.275,.09),'tom',[0,.35,0],this.hat)}}
 if(boss){for(const e of[-1,1])mk(ball(),'dark',[e*.12,-.1,fz+.03],h,[.15,.055,.05],[0,0,e*-.3]);mk(new T.TorusGeometry(.27,.07,10,24),'tom',[0,.7,0],g,1,[Math.PI/2,0,0]);this.brow.forEach(b=>b.scale.set(1.2,1.5,1));}
 if(mono){mk(new T.TorusGeometry(.15,.03,8,28),'must',[.19,.05,fz+.03],h)}this.boss=boss}
 draw(t){super.draw();const v=this.v,i=this.id,w=v.wob;this.o.rotation.z+=Math.sin(t*2.1+i)*.012*w;this.h.rotation.set(v.hx+Math.sin(t*1.7+i*2)*.03*w,v.hy+Math.sin(t*1.3+i*1.7)*.07*w,v.hz+Math.sin(t*2.3+i)*.03*w);this.h.scale.setScalar(v.hs);this.L[0].rotation.set(-v.f,0,-v.al);this.L[1].rotation.set(-(v.f+v.fr),0,v.ar);
 const m=Math.round(v.m);this.mouth.forEach((o,j)=>o.visible=j==m);if(this.boss)this.mouth.forEach((o,j)=>{o.position.y=[-.17,-.21,-.22,-.26][j]});this.brow.forEach((b,j)=>b.visible=m==3||!!this.boss);const bk=((t*.9+i*1.37)%3.4)<.1?.12:1;this.eye.forEach((e,j)=>{e.position.x=(j?.19:-.19)+v.ex;e.position.y=.05+v.ey;e.scale.y=.1*bk*v.bl});this.hat.visible=v.hat>.01;this.hat.scale.setScalar(Math.max(.001,v.hat))}}
export class Inspector extends Node{constructor(d={},code){const g=new T.Group();super(g,{lx:0,ly:0,ck:0,al:.3,ar:.3,nod:0,bw:.38,...d});
 mk(box(1.7,2.3,.2,.1),'tom',[0,1.75,0],g);mk(box(1.4,1.85,.06,.03),'cream',[0,1.66,.12],g);mk(box(.7,.32,.28,.1),'steel',[0,2.88,.04],g);
 this.ey=[-.3,.3].map(e=>mk(ball(),'dark',[e,2.06,.17],g,[.11,.13,.05]));this.bw=[-1,1].map(e=>mk(box(.4,.09,.06,.03),'dark',[e*.3,2.32,.18],g));this.mo=mk(box(.36,.07,.05,.02),'dark',[0,1.75,.17],g);
 this.xs=[0,1,2].map(j=>{const y=1.42-j*.24;mk(box(.62,.06,.04,.02),'mint',[.16,y,.16],g);const X=new T.Group();X.position.set(-.38,y,.18);for(const a of[.78,-.78])mk(box(.2,.05,.04,.02),'tom',[0,0,0],X,1,[0,0,a]);g.add(X);return X});
 this.L=[-1,1].map(e=>{const a=new T.Group();a.position.set(e*.86,1.9,0);mk(cap(.09,.55),'dark',[0,-.35,0],a);mk(ball(),'dark',[0,-.75,0],a,.14);g.add(a);mk(cap(.1,.4),'dark',[e*.38,.38,0],g);mk(box(.38,.16,.5,.07),'dark',[e*.38,.09,.1],g);return a})}
 draw(t){super.draw();const v=this.v;this.ey.forEach((e,i)=>{e.position.x=(i?.3:-.3)+v.lx;e.position.y=2.06+v.ly;e.scale.y=(t%2.9)<.09?.02:.13});this.bw.forEach((b,i)=>b.rotation.z=(i?1:-1)*v.bw);this.xs.forEach((x,i)=>x.visible=v.ck>i+.5);this.L[0].rotation.z=-v.al;this.L[1].rotation.z=v.ar;this.o.rotation.x+=v.nod}}

// ---- paper with writing
const FONT='Ar';
export const tex=(w,h,draw,px=260)=>{const c=document.createElement('canvas');c.width=w*px;c.height=h*px;const x=c.getContext('2d');x.scale(px,px);draw(x,w,h);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;return t};
export const txt=(x,s,px,py,size,col='#3b1f14',al='center',wt=900)=>{x.font=`${wt} ${size}px ${FONT}`;x.fillStyle=col;x.textAlign=al;x.textBaseline='middle';x.fillText(s,px,py)};
export const paper=(w,h,draw,d={},{bg='#fff8e8',edge='cream',th=.07}={})=>{const g=new T.Group();mk(box(w,h,th,.035),edge,[0,0,0],g);const t=tex(w,h,(x)=>{x.fillStyle=bg;x.fillRect(0,0,w,h);draw(x,w,h)});const p=new T.Mesh(new T.PlaneGeometry(w-.06,h-.06),new T.MeshStandardMaterial({map:t,roughness:.9}));p.position.z=th/2+.004;p.receiveShadow=true;g.add(p);const n=N(g,d);n.w=w;n.h=h;return n};
// a simple card: title line, then "label value" rows; tag is a coloured band
export const card=(title,rows=[],d={},{w=1.5,h=1.9,col=C.mint,ts=.26,rs=.17}={})=>paper(w,h,x=>{x.fillStyle=col;x.fillRect(0,0,w,.42);txt(x,title,w/2,.23,ts,[C.tom,C.green,C.dark].includes(col)?'#fff':C.dark);rows.forEach((r,i)=>{const y=.42+(h-.42)*(i+.5)/rows.length;if(Array.isArray(r)){txt(x,r[0],.14,y,rs,'#7a5c48','left',800);txt(x,r[1],w-.14,y,rs*1.1,r[2]||'#3b1f14','right')}else txt(x,r,w/2,y,rs)})},d);
export const sign=(s,d={},{w=1.3,h=.42,bg=C.dark,col='#fff4df',size=.24,edge='dark',th=.1}={})=>paper(w,h,x=>txt(x,s,w/2,h/2+.015,size,col),d,{bg,edge,th});
export const stamp=(s,d={},{col=C.green,w=1.5,h=.55,size=.4}={})=>{const t=tex(w,h,x=>{x.strokeStyle=col;x.lineWidth=.055;x.strokeRect(.05,.05,w-.1,h-.1);txt(x,s,w/2,h/2+.02,size,col)});const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshStandardMaterial({map:t,transparent:true,roughness:.9}));const g=new T.Group();g.add(m);return N(g,d)};
export const phone=(d={},face='')=>grp(g=>{mk(box(.95,1.8,.16,.12),'dark',[0,0,0],g);const t=tex(.8,1.6,(x,w,h)=>{x.fillStyle='#bfe3f2';x.fillRect(0,0,w,h);if(face=='apps')for(let i=0;i<12;i++){x.fillStyle=[C.tom,C.must,C.mint,C.lil,C.peach,C.green][i*5%6];x.beginPath();x.roundRect(.1+(i%3)*.22,.25+(i/3|0)*.28,.16,.16,.04);x.fill()}else{txt(x,face||'?',w/2,h/2,face.length>3?.17:.5,'#26335c')}});const p=new T.Mesh(new T.PlaneGeometry(.8,1.6),new T.MeshStandardMaterial({map:t,roughness:.4}));p.position.z=.085;g.add(p)},d);
export const plug=(d={})=>grp(g=>{const c=new T.CatmullRomCurve3([[0,0,0],[.35,.02,.1],[.7,.05,-.1],[1.2,.02,.15],[2.6,.02,0]].map(p=>new T.Vector3(...p)));const o=new T.Mesh(new T.TubeGeometry(c,40,.055,10),M('dark'));o.castShadow=true;g.add(o);mk(box(.34,.22,.2,.05),'dark',[-.1,.02,0],g);mk(box(.18,.12,.08,.02),'steel',[-.34,.02,0],g)},d);
export const counter=(w=3,d={},c='mint')=>grp(g=>{mk(box(w,.8,1,.08),c,[0,.4,0],g);mk(box(w+.16,.14,1.14,.06),'wood',[0,.86,0],g)},d);
export const dome=(d={})=>grp(g=>{mk(cyl(.62,.5,.07),'cream',[0,.04,0],g);const b=mk(new T.SphereGeometry(.48,28,16,0,7,0,1.571),'steel',[0,.09,0],g);mk(ball(),'must',[0,.61,0],g,.07)},d);
export const dish=(d={},c='peach')=>grp(g=>{mk(cyl(.5,.38,.07),'cream',[0,.04,0],g);mk(ball(),c,[0,.16,0],g,[.28,.17,.28]);mk(ball(),'green',[.16,.27,.1],g,.08);mk(ball(),'tom',[-.12,.28,.1],g,.09)},d);
export const pot=(d={})=>grp(g=>{mk(cyl(.42,.38,.5),'blue',[0,.25,0],g);for(const e of[-1,1])mk(box(.2,.08,.14,.03),'dark',[e*.48,.38,0],g);mk(cyl(.36,.36,.03),'peach',[0,.49,0],g)},d);
export const lens=(d={})=>grp(g=>{mk(new T.TorusGeometry(.24,.05,10,28),'must',[0,.35,0],g);mk(cyl(.045,.045,.38),'wood',[0,-.06,0],g);const m=new T.Mesh(new T.CircleGeometry(.22,28),new T.MeshStandardMaterial({color:'#dff4ff',transparent:true,opacity:.45}));m.position.y=.35;g.add(m)},d);
export const siren=(d={})=>{const n=grp(g=>{mk(cyl(.4,.45,.16),'dark',[0,.08,0],g);const m=new T.MeshStandardMaterial({color:C.tom,emissive:'#ff2200',emissiveIntensity:0});g.bulb=mk(new T.SphereGeometry(.32,24,14,0,7,0,1.571),m,[0,.15,0],g,[1,1.3,1])},{em:0,...d});const dr=n.draw;n.draw=function(t){Node.prototype.draw.call(this);this.o.bulb.material.emissiveIntensity=this.v.em*(1.2+Math.sin(t*22))};return n};
export const cross=(d={},s=1,c='tom')=>grp(g=>{for(const a of[.78,-.78])mk(box(1*s,.2*s,.14,.06),c,[0,0,0],g,1,[0,0,a])},d);
export const tick=(d={},s=1,c='green')=>grp(g=>{mk(box(.42*s,.18*s,.14,.06),c,[-.22*s,-.12*s,0],g,1,[0,0,-.78]);mk(box(.85*s,.18*s,.14,.06),c,[.17*s,.04*s,0],g,1,[0,0,.88])},d);
