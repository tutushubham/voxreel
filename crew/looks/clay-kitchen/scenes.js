// A 6 second example. Each set() is one shot: its start time, background colour and what happens in it.
import {T,C,Node,Chef,Inspector,to,pop,drop,hop,counter,pot,sign,setParent} from './kit.js';
export const sets=[];
const set=(t,bg,fn,ink=C.dark)=>{const g=new T.Group();setParent(g);const cam=new Node(new T.Object3D(),{x:0,y:6.2,z:19.5,tx:0,ty:1.1,tz:0});cam.draw=()=>{};sets.push({t,bg,g,cam,ink});fn(cam,t)};
set(0,'#efcd6e',c=>{for(let i=0;i<4;i++){const k=new Chef({body:i%2?'cream':'mint',head:['#8fd0bf','#ff9d7a','#fff4df','#7fb6e6'][i]},{x:(i-1.5)*1.25});pop(k,.1+i*.12);hop(k,1.4+i*.06)}to(c,{z:17},0,2.2)});
set(2.1,'#a9cbdc',c=>{counter(4.4,{z:.4},'blue');pot({x:.9,y:.93,z:.4});drop(new Inspector({x:-.9,z:-1}),2.4,8);pop(sign('ONE JOB',{y:.45,z:1.3},{w:2.4,h:.6,bg:C.tom,edge:'tom'}),3.4)});
