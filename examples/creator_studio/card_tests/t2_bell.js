/* Test 2: a bronze bell on a chain is pulled aside, let go, swings, rings, settles. Cards: real world, loose parts, audio, model. */
const L=require('./lib.js');const{add,sub,mul,len,mm,turn,ID,dot,cross,unit,perp,clamp,ss,rx,ry,rz,Real}=L;
const fps=60,END=16,F=fps*END,r=new L.Rig();r.bone('root',null,[0,0,0]);const BY=2.3;
r.bone('beam','root',[0,BY,0],.3);
// real chain: 9 links, each link one rigid body; the bell hangs from the last
const N=+(process.env.N||3),wire=.0085,li=.05,lw=.017,pitch=li*2-.0+.0;const top=BY-.14,P=[];for(let i=0;i<=N;i++)P.push([0,top-i*(.083),0]);
for(let i=0;i<N;i++)r.bone('chain_'+(i+1),i?'chain_'+i:'beam',P[i],.083);r.bone('bell','chain_'+N,P[N],.5);const yB=P[N][1];
const shoulder=yB-.085;r.bone('clapper','bell',[0,shoulder-.045,0],.3);
const link=(y,flat)=>{const c=[];for(let k=0;k<=28;k++){const a=k/28*2*Math.PI,s=Math.sin(a),co=Math.cos(a),yy=(Math.abs(s)>1e-9?Math.sign(s):0)*.0245+s*lw,p=[co*lw,yy,0];c.push(flat?[0,y+yy,co*lw]:[co*lw,y+yy,0])}return tubeLoop(c,wire)};
function tubeLoop(c,rad){const n=c.length-1,pos=[],idx=[],S=10;for(let i=0;i<n;i++){const d=unit(sub(c[(i+1)%n],c[(i-1+n)%n])),nn=Math.abs(c[0][2]-c[7][2])+Math.abs(c[3][2])>1e-6?[1,0,0]:[0,0,1],v=cross(d,nn);for(let k=0;k<S;k++){const a=k/S*2*Math.PI;pos.push(...add(c[i],add(mul(nn,Math.cos(a)*rad),mul(v,Math.sin(a)*rad))))}}for(let i=0;i<n;i++)for(let k=0;k<S;k++){const a=i*S+k,b=i*S+(k+1)%S,e=((i+1)%n)*S+k,f=((i+1)%n)*S+(k+1)%S;idx.push(a,b,f,a,f,e)}return{pos,idx}}
const fix=m=>{if(Real.health(m).inside){for(let i=0;i<m.idx.length;i+=3)[m.idx[i+1],m.idx[i+2]]=[m.idx[i+2],m.idx[i+1]]}return m};
const o=[];o.push(L.part(r,'Beam','beam',L.boxMesh([-1.2,BY-.085,-.085],[1.2,BY+.085,.085],.02),'wood','#6B4B31'));for(const s of[1,-1]){o.push(L.part(r,'Post '+(s>0?'L':'R'),'root',L.boxMesh([s*1.02-.075,0,-.075],[s*1.02+.075,BY-.08,.075],.018),'wood','#5E412B'),L.part(r,'Foot '+(s>0?'L':'R'),'root',L.boxMesh([s*1.02-.09,0,-.5],[s*1.02+.09,.13,.5],.02),'wood','#553A26'))}
const staple=[];for(let k=0;k<=12;k++){const a=Math.PI*k/12;staple.push([0,BY-.1-Math.sin(a)*.036,Math.cos(a)*.026])}staple.unshift([0,BY-.05,.026]);staple.push([0,BY-.05,-.026]);o.push(L.part(r,'Staple','beam',fix(L.tube(staple,.008,10)),'steel','#5D6066'));
for(let i=0;i<N;i++)o.push(L.part(r,'Link '+(i+1),'chain_'+(i+1),fix(link((P[i][1]+P[i+1][1])/2,i%2)),'steel','#6A6E75'));
// bell wall: outside then inside, 32 cm wide; crown loop is part of the casting
const h=.3,out=[[.0005,0],[.05,-.002],[.078,-.016],[.09,-.04],[.095,-.09],[.102,-.15],[.115,-.205],[.136,-.25],[.158,-.285],[.165,-.3]],inn=[[.15,-.302],[.13,-.262],[.108,-.21],[.094,-.15],[.086,-.09],[.078,-.045],[.055,-.022],[.0005,-.018]];
const bell=fix(L.spinMesh(out.concat(inn).map(([a,y])=>[a,y+shoulder]),40)),band=fix(L.spinMesh([[.094,-.066],[.1005,-.07],[.1005,-.08],[.0945,-.084]].map(([a,y])=>[a,y+shoulder]),40)),c=[];for(let k=0;k<=28;k++){const a=k/28*2*Math.PI;c.push([0,yB-.045+Math.sin(a)*.05*1,Math.cos(a)*.024])}
o.push(L.part(r,'Bell','bell',bell,'bronze','#9A6B34',{rough:.38}),L.part(r,'Bell band','bell',band,'bronze','#B98A4A',{rough:.3}),L.part(r,'Crown loop','bell',fix(link2()),'bronze','#8A5E2E'));function link2(){const c=[];for(let k=0;k<=28;k++){const a=k/28*2*Math.PI;c.push([(N%2?1:0)*Math.cos(a)*.022+1e-9,yB-.045+Math.sin(a)*.052,(N%2?0:1)*Math.cos(a)*.022])}return tubeLoop(c,.0105)}
const cy=shoulder-.045;o.push(L.part(r,'Clapper','clapper',L.join(fix(L.tube([[0,cy+.03,0],[0,cy-.1,0],[0,cy-.19,0]],.007)),fix(L.grow([L.cone('clapper',[0,cy-.2,0],[0,cy-.208,0],.036,.036)],.006,0))),'steel','#54575C'));
// --- physics: points on fixed-length rods, 4800 steps a second -------------
const dt=1/4800,m=[];for(let i=0;i<N;i++)m.push(.11);const Lk=.083,bellM=Real.body({pos:bell.pos,idx:bell.idx,material:'bronze'}).mass,clapM=Real.body(o.at(-1).bakedMesh?{pos:o.at(-1).bakedMesh.pos,idx:o.at(-1).bakedMesh.idx,material:'steel'}:{}).mass;
// unknowns: the lower end of every link, the bell centre (22 cm under the crown), the clapper ball
const bL=.085+.19,cUp=.085+.045,cL=.21;const X=[[0,top]];const seg=[...Array(N).fill(Lk),bL],mass=[...Array(N-1).fill(.11),.4,bellM];
const a0=+(process.env.A0||40)*Math.PI/180,a1=+(process.env.A1||80)*Math.PI/180;const q=[],v=[];{let p=[0,top];for(let i=0;i<=N;i++){p=[p[0]+Math.sin(i===N?a1:a0)*seg[i],p[1]-Math.cos(i===N?a1:a0)*seg[i]];q.push(p.slice());v.push([0,0])}}
let th=a0*.0,om=0,hits=[],log=[];th=0; // clapper hangs plumb while the bell is held aside
const hang=1.0,limit=Math.atan2(.1065-.036,.19);// where the ball meets the wall
let lastHit=-1;const relA=()=>{const a=N?q[N-1]:[0,top],b=q[N];return Math.atan2(b[0]-a[0],a[1]-b[1])};th=clamp(0,a1-limit,a1+limit);
const acc=[0,0];for(let f=0;f<=F;f++){log.push({q:q.map(p=>p.slice()),th});if(f/fps<hang)continue;for(let s=0;s<dt**-1/fps;s++){const old=q.map(p=>p.slice());for(let i=0;i<=N;i++){v[i][1]-=9.81*dt;const d=i===N?.3:.3;v[i][0]*=1-d*dt;v[i][1]*=1-d*dt;q[i]=[q[i][0]+v[i][0]*dt,q[i][1]+v[i][1]*dt]}
  for(let it=0;it<14;it++)for(let i=0;i<=N;i++){const a=i?q[i-1]:[0,top],w1=i?1/mass[i-1]:0,w2=1/mass[i],dx=q[i][0]-a[0],dy=q[i][1]-a[1],l=Math.hypot(dx,dy),e=(l-seg[i])/l/(w1+w2);if(i){q[i-1][0]+=dx*e*w1;q[i-1][1]+=dy*e*w1}q[i][0]-=dx*e*w2;q[i][1]-=dy*e*w2}
  for(let i=0;i<=N;i++)v[i]=[(q[i][0]-old[i][0])/dt,(q[i][1]-old[i][1])/dt];
  // clapper pivot rides in the bell
  const piv=Q=>{const a=Q[N-1],b=Q[N],u=cUp/bL;return[a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u]},p1=piv(q),p0=piv(old),vp=[(p1[0]-p0[0])/dt,(p1[1]-p0[1])/dt];const ap=piv._||0;const pa=globalThis.__vp?[(vp[0]-globalThis.__vp[0])/dt,(vp[1]-globalThis.__vp[1])/dt]:[0,0];globalThis.__vp=vp;
  om+=(-(9.81+pa[1])*Math.sin(th)-pa[0]*Math.cos(th))/cL*dt-om*.35*dt;th+=om*dt;const A=relA(),Ao=(()=>{const a=old[N-1],b=old[N];return Math.atan2(b[0]-a[0],a[1]-b[1])})(),wb=(A-Ao)/dt,rel=th-A;if(Math.abs(rel)>limit){const sg=Math.sign(rel),vr=(om-wb)*sg;th=A+sg*limit;if(vr>0){const t=(f+s*dt*fps)/fps;if(vr*cL>.12&&t-lastHit>.08){hits.push({t,v:vr*cL});lastHit=t}om=wb-sg*vr*.35;const J=clapM*vr*cL*1.35/bellM;v[N][0]+=sg*J*Math.cos(A);v[N][1]+=sg*J*Math.sin(A)}}}}
const fn=(ps,f)=>{const s=log[f];let pr=[0,top];for(let i=0;i<=N;i++){const a=Math.atan2(s.q[i][0]-pr[0],pr[1]-s.q[i][1]);ps.set(i<N?'chain_'+(i+1):'bell',rz(a*180/Math.PI));pr=s.q[i]}ps.set('clapper',rz(s.th*180/Math.PI))};
const b=L.bake(r,F,fn);const A=log.map(s=>Math.atan2(s.q[N][0]-0,top-s.q[N][1])*180/Math.PI);const zero=[];for(let i=1;i<A.length;i++)if(A[i-1]>0!==A[i]>0)zero.push(i/fps);
console.log('bell',bellM.toFixed(1),'kg clapper',clapM.toFixed(2),'kg; period',((zero.at(-1)-zero[0])/(zero.length-1)*2).toFixed(2),'s, pendulum formula',(2*Math.PI*Math.sqrt((N*Lk+bL)/9.81)).toFixed(2));console.log('peaks',[...Array(7)].map((_,i)=>Math.max(...A.slice(60+i*120,180+i*120).map(Math.abs)).toFixed(0)).join(' '),'hits',hits.length,hits.slice(0,9).map(h=>h.t.toFixed(2)+'/'+h.v.toFixed(2)).join(' '));
let stretch=0;log.forEach(s=>{let p=[0,top];s.q.forEach((c,i)=>{stretch=Math.max(stretch,Math.abs(Math.hypot(c[0]-p[0],c[1]-p[1])-seg[i]));p=c})});console.log('worst link error mm',(stretch*1000).toFixed(2));
const vm=Math.max(...hits.map(h=>h.v));L.save('t2.json',r,o,b,{name:'test2_bell_on_chain',fps,F,hit:Math.round(hits[0].t*fps),cues:hits.map((h,i)=>({id:'h'+i,bone:'bell',sound:'material',frame:Math.round(h.t*fps),pitch:+(1+((i*7)%5-2)*.004).toFixed(3),gainDb:+(-4+20*Math.log10(h.v/vm)).toFixed(1)}))});
