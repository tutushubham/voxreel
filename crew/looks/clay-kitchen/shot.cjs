// Stills: node shot.cjs s 1.2 5     Film a part: node shot.cjs v FROM_FRAME TO_FRAME out.mp4     Sound list: node shot.cjs c
const {chromium}=require('playwright');const {spawn}=require('child_process');const http=require('http'),fs=require('fs'),path=require('path');
(async()=>{const [,,mode,...a]=process.argv;const srv=http.createServer((q,r)=>{const f=path.join(__dirname,q.url.split('?')[0]);if(!fs.existsSync(f)){r.statusCode=404;return r.end()}r.setHeader('content-type',{'.html':'text/html','.js':'text/javascript','.json':'application/json'}[path.extname(f)]||'application/octet-stream');fs.createReadStream(f).pipe(r)}).listen(0);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>{console.log('ERR',e.message.slice(0,300));process.exitCode=1});
await p.goto(`http://localhost:${srv.address().port}/index.html`);await p.waitForFunction('window.seek',null,{timeout:40000});
if(mode=='c'){const o=await p.evaluate(()=>({c:window.CUES,l:window.LEN,s:window.SETS}));fs.writeFileSync('cues.json',JSON.stringify(o.c));console.log(o.l,o.c.length,o.s.map(x=>+x.toFixed(1)).join(' '))}
if(mode=='s')for(const t of a){await p.evaluate(t=>void window.seek(t),+t);await p.screenshot({path:`still-${t}.jpg`,type:'jpeg',quality:80})}
if(mode=='v'){const[f0,f1,out]=[+a[0],+a[1],a[2]],f=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate','60','-c:v','mjpeg','-i','-','-c:v','libx264','-crf','16','-preset','fast','-pix_fmt','yuv420p','-threads','1',out],{stdio:['pipe','inherit','inherit']});
for(let i=f0;i<f1;i++){await p.evaluate(t=>void window.seek(t),i/60);const j=await p.screenshot({type:'jpeg',quality:95});if(!f.stdin.write(j))await new Promise(r=>f.stdin.once('drain',r))}f.stdin.end();await new Promise(r=>f.on('close',r))}
await b.close();srv.close()})()
