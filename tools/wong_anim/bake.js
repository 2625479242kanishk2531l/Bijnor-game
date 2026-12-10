const fs=require('fs');
let html=fs.readFileSync('/mnt/user-data/uploads/wong_3d_freefire_new_jump.html','utf8');
let js=html.split('<script>')[1].split('</script>')[0];
js=js.replace('function skin(D,rt){','function skin(D,rt){window.CAP={D:D.map(m=>m.slice()),rt:rt.slice()};');
js=js.replace('Math.sin(2.2*T0)','Math.sin(Math.PI*T0)');
const prox=()=>new Proxy(function(){},{get:(t,k)=>k==='then'?undefined:(k==='classList'?{add(){},remove(){}}:prox()),set:()=>true,apply:()=>prox()});
const gl=new Proxy({},{get:(t,k)=>()=>1});
const cv={getContext:()=>gl,addEventListener(){},setPointerCapture(){},style:{},classList:{add(){},remove(){}},width:1,height:1};
globalThis.window=globalThis;
globalThis.document={getElementById:()=>new Proxy(cv,{get:(t,k)=>k in t?t[k]:(k==='classList'?{add(){},remove(){}}:undefined),set:(t,k,v)=>{t[k]=v;return true}})};
globalThis.innerWidth=800;globalThis.innerHeight=600;globalThis.devicePixelRatio=1;
globalThis.addEventListener=()=>{};globalThis.requestAnimationFrame=()=>{};
globalThis.createImageBitmap=async()=>({});
eval(js);
setTimeout(()=>{
 const W=globalThis,dbg=W.dbg;
 if(!dbg){console.log('no dbg');process.exit(1)}
 const F=[-1,1,-1];
 function quat(m){ // row-major 3x3 -> x,y,z,w
  const t=m[0]+m[4]+m[8];let w,x,y,z,s;
  if(t>0){s=Math.sqrt(t+1)*2;w=s/4;x=(m[7]-m[5])/s;y=(m[2]-m[6])/s;z=(m[3]-m[1])/s}
  else if(m[0]>m[4]&&m[0]>m[8]){s=Math.sqrt(1+m[0]-m[4]-m[8])*2;w=(m[7]-m[5])/s;x=s/4;y=(m[1]+m[3])/s;z=(m[2]+m[6])/s}
  else if(m[4]>m[8]){s=Math.sqrt(1+m[4]-m[0]-m[8])*2;w=(m[2]-m[6])/s;x=(m[1]+m[3])/s;y=s/4;z=(m[5]+m[7])/s}
  else{s=Math.sqrt(1+m[8]-m[0]-m[4])*2;w=(m[3]-m[1])/s;x=(m[2]+m[6])/s;y=(m[5]+m[7])/s;z=s/4}
  const l=Math.hypot(x,y,z,w);return [x/l,y/l,z/l,w/l]}
 function grab(){const C=W.CAP,out=[];let prev=grab.prev||null;
  for(let i=0;i<18;i++){const m=C.D[i].map((v,k)=>v*F[Math.floor(k/3)]*F[k%3]);out.push(...quat(m))}
  out.push(-C.rt[0],C.rt[1],-C.rt[2]);return out}
 // make quats continuous inside a clip
 function fixSign(frames){for(let f=1;f<frames.length;f++)for(let b=0;b<18;b++){let d=0;for(let c=0;c<4;c++)d+=frames[f][b*4+c]*frames[f-1][b*4+c];if(d<0)for(let c=0;c<4;c++)frames[f][b*4+c]*=-1}}
 const clips=[];
 function cyc(name,mode,period,n){dbg.set(mode);for(let i=0;i<150;i++)dbg.step(0.02);
  const fr=[];for(let i=0;i<n;i++){dbg.step(period/n);fr.push(grab())}
  fixSign(fr);clips.push({name,fps:n/period,dur:period,loop:1,fr})}
 cyc('idle','idle',2,24);
 cyc('walk','walk',1/0.95,32);
 cyc('run','run',0.56,28);
 cyc('sit','sit',2,12);
 cyc('sitwalk','sitwalk',1/0.9,30);
 cyc('lie','lie',2,12);
 cyc('crawl','crawl',1/0.6,40);
 // one-shots
 dbg.set('idle');for(let i=0;i<150;i++)dbg.step(0.02);
 let fr=[];dbg.jump();let k=0;while(k<200){dbg.step(1/60);fr.push(grab());k++;if(fr.length>=48)break}
 fixSign(fr);clips.push({name:'jump',fps:60,dur:fr.length/60,loop:0,fr});
 for(let i=0;i<150;i++)dbg.step(0.02);
 fr=[];dbg.njump();for(let i=0;i<87;i++){dbg.step(1/60);fr.push(grab())}
 fixSign(fr);clips.push({name:'newjump',fps:60,dur:fr.length/60,loop:0,fr});
 const K=75;let tot=12;for(const c of clips)tot+=24+c.fr.length*K*4;
 const buf=Buffer.alloc(tot);let o=0;buf.writeInt32LE(0x41474E57,o);o+=4;buf.writeInt32LE(clips.length,o);o+=4;buf.writeInt32LE(K,o);o+=4;
 for(const c of clips){buf.writeFloatLE(c.fps,o);buf.writeFloatLE(c.dur,o+4);buf.writeInt32LE(c.loop,o+8);buf.writeFloatLE(0,o+12);buf.writeInt32LE(c.fr.length,o+16);buf.writeInt32LE(0,o+20);o+=24;
  for(const f of c.fr)for(let j=0;j<K;j++){buf.writeFloatLE(f[j],o);o+=4}}
 fs.writeFileSync('wong.anim',buf);
 console.log(clips.map(c=>c.name+':'+c.fr.length+'@'+c.fps.toFixed(2)+' dur '+c.dur.toFixed(3)).join('\n'),'bytes',buf.length);
 fs.writeFileSync('clips_dump.json',JSON.stringify(clips.map(c=>({name:c.name,fr:c.fr}))));
 process.exit(0)},800);
