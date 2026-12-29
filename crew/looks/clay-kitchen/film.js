import * as T from 'three';import {nodes,sortKeys,cues,C} from './kit.js';import {sets} from './scenes.js';
const r=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});r.setSize(1080,1920);r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.15;document.getElementById('gl').append(r.domElement);
const s=new T.Scene(),cam=new T.PerspectiveCamera(24,1080/1920,.1,100);
const hemi=new T.HemisphereLight(0xfff3dc,0xc98a3a,1.7);s.add(hemi);const k=new T.DirectionalLight(0xffffff,3);k.position.set(-5,10,7);k.castShadow=true;k.shadow.mapSize.set(2048,2048);Object.assign(k.shadow.camera,{left:-6,right:6,top:7,bottom:-6});k.shadow.radius=6;k.shadow.bias=-.0006;s.add(k);
const fl=new T.Mesh(new T.PlaneGeometry(80,80),new T.ShadowMaterial({color:'#5a2c10',opacity:.32}));fl.rotation.x=-Math.PI/2;fl.receiveShadow=true;s.add(fl);
sets.sort((a,b)=>a.t-b.t);sets.forEach(q=>{q.nodes=nodes.filter(n=>{let o=n.o;while(o){if(o===q.g)return true;o=o.parent}return n===q.cam});s.add(q.g)});sortKeys();
// ---- captions double as the headline: short groups, words appear as they are spoken
const HOT=new Set((window.TIMING.hot||[]));
const TM=window.TIMING,WS=TM.words,ST=Object.values(TM.scenes).map(x=>x.start),gr=[];let g=[];
WS.forEach((w,i)=>{g.push(w);const n=WS[i+1],len=g.map(x=>x.word).join(' ').length,end=!n||ST.some(x=>x>w.start+.01&&x<=n.start+.01);if(end||/[.?!]["”]?$/.test(w.word)||(/,$/.test(w.word)&&len>11)||(n&&len+n.word.length> 25)){gr.push(g);g=[]}});
for(let i=gr.length-1;i>0;i--){const a=gr[i-1],b=gr[i];if(b.length==1&&!/[.?!,]$/.test(a.at(-1).word)&&a.length>2)b.unshift(a.pop())}
gr.forEach((q,i)=>{q.t0=q[0].start-.06;if(i==0)q.forEach(w=>w.start=Math.min(w.start,-1));q.t1=gr[i+1]?gr[i+1][0].start-.06:TM.total+9});
const cap=document.getElementById('cap');let shown=-1,cur=-1;const hot=w=>HOT.has(w.toLowerCase().replace(/[^a-z'-]/g,''));
const wipe=document.getElementById('wipe'),root=document.getElementById('root');
window.LEN=TM.total+1.4;window.CUES=cues;window.SETS=sets.map(q=>q.t);
window.seek=t=>{let i=sets.length-1;while(i>0&&sets[i].t>t)i--;const q=sets[i],nx=sets[i+1];if(i!==cur){sets.forEach(x=>x.g.visible=x===q);root.style.background=q.bg;cap.style.color=q.ink;const dark=q.ink!==C.dark;hemi.intensity=dark?1.45:1.7;k.intensity=dark?2.6:3;fl.material.color.set(dark?'#05070f':'#5a2c10');fl.material.opacity=dark?.42:.32;cap.classList.toggle('dk',dark);cur=i}
 const f=Math.floor(t*12+1e-6)/12;q.nodes.forEach(n=>n.at(n===q.cam?t:Math.max(f,q.t)));const v=q.cam.v;const D=1.2;cam.position.set(v.tx+(v.x-v.tx)*D,v.ty+(v.y-v.ty)*D+.45,v.tz+(v.z-v.tz)*D);cam.lookAt(v.tx,v.ty+.45,v.tz);r.render(s,cam);
 const d=nx&&nx.bg!==q.bg?(t-(nx.t-.22))/.22:-1;if(d>0){wipe.style.display='block';wipe.style.background=nx.bg;wipe.style.transform=`translate(-50%,-50%) scale(${d*d*(3-2*d)*1.02})`}else wipe.style.display='none';
 let j=gr.length-1;while(j>0&&gr[j].t0>t)j--;if(j!==shown){cap.innerHTML=gr[j].map(w=>`<span class="${hot(w.word)?'hot':''}">${w.word}</span>`).join(' ');cap.classList.remove('sm');if(cap.scrollHeight>255||cap.lastChild.offsetTop>200)cap.classList.add('sm');shown=j}
 [...cap.children].forEach((e,n)=>{const x=Math.max(0,Math.min(1,(t-(gr[j][n].start-.06))/.13));e.style.opacity=x>0?1:0;e.style.transform=`translateY(${(1-x)**2*26}px) scale(${.86+.14*(1+2.7*(x-1)**3+1.7*(x-1)**2)})`});
 return 1};
