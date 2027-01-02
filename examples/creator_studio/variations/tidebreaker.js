/* Test 1: a 4.5 kg hammer swings down on a stone. Cards: real world, model, body, rig, human motion, props, weapons, look, audio. */
const L=require('../card_tests/lib.js'),H=require('../card_tests/human.js'),P=require('./people.js');const{add,sub,mul,len,mm,mv,tr,turn,DEG,ID,dot,cross,unit,perp,lerp,clamp,ss,rx,ry,rz,ypr,track,Real}=L;
const fps=60,T=2.02,END=4.7,F=Math.round(END*fps),r=new L.Rig(),PM=P.person(r,'strong',{hair:'#2b211b',gloves:true,glove:'#4a2f1e',legs:'#3b3a35',skin:'#8f6244'}),B=PM.B,br={breaks:[T]};
const TOP=.47,RZ=1.06,LEN=.86,HX=.02; // stone top height and distance, handle length
const gr={L:H.gripAngles(B,'L',.0185),R:H.gripAngles(B,'R',.0185)};
// hammer in bind space: lies along the left hand's thumb direction
const g0=gr.L.center,sB=[0,0,1],nB=H.b_(null,'L','d');r.bone('weapon_L','hand_L',g0,.8);
const body=PM.objs;const top=require('./top.js')(r,PM,false,{color:'#5f4630',mat:'leather',tuck:.2,hem:.84,name:'Leather Jerkin'});const HD=.15,wp=(u,n,x=0)=>add(g0,add(mul(sB,u),add(mul(nB,n),mul(cross(nB,sB),x))));
const toH=m=>({pos:Array.from({length:m.pos.length/3},(_,i)=>wp(m.pos[i*3+2],m.pos[i*3+1],m.pos[i*3])).flat(),idx:m.idx});
const handle=toH(L.tube([-.1,-.085,0,.3,.55,.7,LEN-.02].map(z=>[0,0,z]),u=>u<.05?.021:.0185+.0012*Math.sin(u*9),14));
// Tidebreaker: a ship's anchor made into a war pick. One fluke bites, the other balances it, and an iron weight on a short chain follows each blow.
const HZ=LEN-.109,arm=sg=>{const c=Array.from({length:13},(_,i)=>{const u=i/12;return[0,sg*(HD+(sg<0?-.005:0))*Math.sin(u*1.45)/Math.sin(1.45),HZ+.07*(1-u*u)-.07]});return L.tube(c,u=>.021-.009*u,10)};
const fluke=sg=>{const A=[[0,HD+.004,HZ-.005],[.03,HD-.045,HZ-.028],[.05,HD-.1,HZ-.03],[.014,HD-.085,HZ-.045],[-.014,HD-.085,HZ-.045],[-.05,HD-.1,HZ-.03],[-.03,HD-.045,HZ-.028]].map(([x,n,z])=>[x,sg*n,z]),pos=[],idx=[],c=[0,sg*(HD-.055),HZ-.03],nz=[0,0,1];/* flat spade blade with a raised middle */const a=.0035;for(const s of[1,-1]){for(const p of A)pos.push(p[0],p[1],p[2]+s*a*.5);pos.push(c[0],c[1],c[2]+s*.0115)}const n=A.length;for(let i=0;i<n;i++){const j=(i+1)%n,f=(x,y,z)=>sg>0?idx.push(x,z,y):idx.push(x,y,z);f(n,i,j);f(2*n+1,n+1+j,n+1+i);f(i,n+1+i,n+1+j);f(i,n+1+j,j)}const P0=i=>pos.slice(i*3,i*3+3);let v=0;for(let i=0;i<idx.length;i+=3)v+=L.dot(sub(P0(idx[i]),c),L.cross(sub(P0(idx[i+1]),c),sub(P0(idx[i+2]),c)));if(v<0)for(let i=0;i<idx.length;i+=3){const t=idx[i];idx[i]=idx[i+1];idx[i+1]=t}return{pos,idx}};
const crown=L.grow([L.cone('',[0,0,HZ-.045],[0,0,HZ+.05],.029,.026),L.cone('',[0,0,HZ+.06],[0,0,HZ+.085],.018,.006)],.005,.02),bands=L.join(...[.5,.56,.62].map(z=>L.tube([[0,0,z],[0,0,z+.016]],()=>.0225,16))),wrap=L.join(...Array.from({length:22},(_,i)=>L.tube([[0,0,-.07+i*.0115],[0,0,-.0615+i*.0115]],()=>.0205,12)));
body.push(L.part(r,'Driftwood shaft','weapon_L',handle,'wood','#7d6650'),L.part(r,'Anchor crown','weapon_L',toH(crown),'steel','#5d666b',{rough:.45}),L.part(r,'Anchor arms','weapon_L',toH(L.join(arm(1),arm(-1))),'steel','#5d666b',{rough:.45}),L.part(r,'Flukes','weapon_L',toH(L.join(fluke(1),fluke(-1))),'steel','#8b959a',{rough:.35}),L.part(r,'Bronze bands','weapon_L',toH(bands),'steel','#a8743a',{rough:.35}),L.part(r,'Cord grip','weapon_L',toH(wrap),'leather','#39251a'));
const eye=toH(L.tube(Array.from({length:17},(_,i)=>{const a=i/16*2*Math.PI;return[Math.sin(a)*.013,-.0,HZ+.098+Math.cos(a)*.013]}),()=>.0036,8));body.push(L.part(r,'Chain eye','weapon_L',eye,'steel','#5d666b'));
const LK=.034,NL=4,ring=L.tube(Array.from({length:21},(_,i)=>{const a=i/20*2*Math.PI;return[Math.sin(a)*.0105,-LK/2+Math.cos(a)*(LK/2+.0035),0]}),()=>.0034,8),ids=Array.from({length:NL},(_,i)=>r.mover('link_'+i));ids.forEach((id,i)=>body.push(L.part(r,'Chain link '+(i+1),id,ring,'steel',i%2?'#7b858a':'#666f74',{free:true})));r.mover('bob');body.push(L.part(r,'Iron weight','bob',L.grow([L.cone('',[0,-.045,0],[0,-.0451,0],.034,.034),L.cone('',[0,-.008,0],[0,-.02,0],.009,.012)],.004,.012),'steel','#3f474b',{rough:.5,free:true}));
// stone in two halves plus chips; the crack runs along the swing
const cut=(s)=>[[unit([-s,.1*s,.16*s]),.004]],stone=[1,-1].map(s=>({s,id:r.mover('stone_'+(s>0?'L':'R')),m:L.lump(5,[.34,.245,.3],11,cut(s))}));
const objs=body.concat(stone.map(k=>L.part(r,'Stone '+(k.s>0?'left':'right'),k.id,k.m,'stone','#8C877D',{group:'stone_'+k.id,rough:.92})));
let sd=7;const rnd=()=>{sd=(sd*9301+49297)%233280;return sd/233280};const chips=Array.from({length:16},(_,i)=>{const sz=.012+.03*rnd()**2,a=rnd()*6.283,v=1+rnd()*2.1;return{id:r.mover('chip_'+i),sz,v:[Math.cos(a)*v,1.2+rnd()*2.2,Math.sin(a)*v*.8-.25],w:unit([rnd()-.5,rnd()-.5,rnd()-.5]),sp:(300+rnd()*700)*DEG,m:L.lump(i+20,[sz,sz*.6,sz*.8],3)}});
chips.forEach((c,i)=>objs.push(L.part(r,'Chip '+i,c.id,c.m,'stone','#A39D92',{free:true,group:'chip_'+i})));
const top0=(()=>{let m=-9;for(const k of stone)for(let i=0;i<k.m.pos.length;i+=3)if(Math.hypot(k.m.pos[i],k.m.pos[i+2])<.1)m=Math.max(m,k.m.pos[i+1]);return m})(),low=(()=>{let m=9;for(const k of stone)for(let i=1;i<k.m.pos.length;i+=3)m=Math.min(m,k.m.pos[i]);return m})();
// chips: one arc under gravity, one bounce with loss, then rest
const flight=chips.map(c=>{let p=[HX+(rnd()-.5)*.08,-low+top0+.01,RZ+(rnd()-.5)*.08],v=c.v.slice(),a=0,sp=c.sp,fl=0,o=[],dt=1/480;for(let i=0;i<(END-T)*480+9;i++){if(i%8===0)o.push([p.slice(),a]);if(sp<1e-3)continue;v[1]-=9.81*dt;p=add(p,mul(v,dt));a+=sp*dt;const th=i%3?null:Math.max(...stone.map(k=>L.topAt(k.m,p[0]-HX,p[2]-RZ)??-9));if(th!==null)fl=c.sz*.45+Math.max(0,th-low);if(p[1]<fl&&v[1]<0){p[1]=fl;v=[v[0]*.45,-v[1]*.28,v[2]*.45];sp*=.4;if(v[1]<.25){v=[0,0,0];sp=0}}}return o});
// --- motion -------------------------------------------------------------
// left-hand grip [x,y,z], handle angle in the swing plane (0 = forward, 90 = up, over 90 = behind), sideways lean of that plane, right hand along the handle
const hitY=-low+top0,thHit=-3;
const headDrop=HD; // half the head, struck face to handle
const grip=track([[0,[.1,.98,.3]],[.3,[.1,.975,.3]],[.62,[.07,.95,.33]],[1.0,[-.01,1.3,.37]],[1.3,[-.05,1.62,.28]],[1.48,[-.06,1.69,.25]],[1.66,[-.05,1.62,.44]],[1.84,[-.02,1.25,.66]],[1.94,[.01,.86,.5]],[T,[.02,hitY+headDrop+.035,.31]],[T+.1,[.02,hitY+headDrop+.05,.29]],[T+.3,[.03,.64,.28]],[T+.7,[.05,.7,.26]],[T+1.2,[.09,.9,.28]],[T+1.75,[.1,.985,.3]],[END,[.1,.98,.3]]],br);
const ang=track([[0,62],[.3,62],[.62,46],[1.0,104],[1.3,128],[1.5,143],[1.64,139],[1.76,120],[1.88,72],[1.96,31],[T,thHit],[T+.07,5.5],[T+.19,.5],[T+.34,1.5],[T+.7,7],[T+1.2,45],[T+1.75,63],[END,62]],br);
const lean=track([[0,-38],[.3,-38],[.62,-30],[1.0,-24],[1.3,-10],[1.7,-5],[T,0],[T+.6,0],[T+1.2,-24],[T+1.75,-38],[END,-38]]);
const slide=track([[0,.42],[.3,.42],[.62,.41],[1.0,.385],[1.3,.35],[1.5,.3],[1.84,.14],[T,.115],[T+.5,.115],[T+1.1,.3],[T+1.7,.42],[END,.42]]);
const hips=track([[0,[-.01,.9,0]],[.3,[-.02,.895,0]],[.62,[-.05,.865,-.03]],[1.0,[-.07,.91,-.07]],[1.28,[-.04,.935,-.08]],[1.56,[.005,.9,-.0]],[1.82,[.03,.81,.03]],[T,[.03,.735,.01]],[T+.14,[.03,.72,0]],[T+.5,[.03,.735,0]],[T+1.1,[.01,.83,0]],[T+1.7,[-.01,.9,0]],[END,[-.01,.9,0]]]);
const pelvis=track([[0,[-14,4,0]],[.3,[-15,5,0]],[.62,[-22,10,0]],[1.0,[-30,2,2]],[1.26,[-28,-5,2]],[1.56,[-8,4,0]],[1.78,[2,21,0]],[T,[4,34,0]],[T+.16,[4,37,0]],[T+.5,[2,34,0]],[T+1.1,[-8,18,0]],[T+1.7,[-14,4,0]],[END,[-14,4,0]]]);
const chest=track([[0,[-22,8,0]],[.34,[-24,9,0]],[.68,[-36,20,0]],[1.06,[-36,2,3]],[1.33,[-30,-13,3]],[1.64,[-14,2,0]],[1.86,[0,34,0]],[T,[5,59,0]],[T+.17,[6,64,0]],[T+.55,[3,58,0]],[T+1.15,[-12,28,0]],[T+1.75,[-22,8,0]],[END,[-22,8,0]]]);
const head_=track([[0,[0,4,0]],[.22,[2,24,0]],[.6,[1,25,0]],[1.0,[1,20,0]],[1.35,[0,14,0]],[1.7,[0,22,0]],[T,[2,40,0]],[T+.2,[2,46,0]],[T+.7,[6,36,0]],[T+1.2,[0,26,0]],[T+1.8,[0,12,0]],[END,[0,6,0]]]);
const footL=[.17,0,.2],footR=t=>{const a=ss((t-.52)/.4),b=ss((t-T-.95)/.45);return{at:[-.19-.02*(a-b),.055*(Math.sin(Math.PI*a)+Math.sin(Math.PI*b)),-.14-.12*(a-b)],pitch:track([[0,0],[.5,0],[.62,18],[.9,0],[1.42,0],[1.78,24],[T,34],[T+.5,34],[T+.95,26],[T+1.15,14],[T+1.4,0]])(t)}};
const press=track([[0,0],[T-.03,0],[T+.05,1],[T+.35,.45],[END,.45]]); // stone halves: sudden opening, then rocking to rest
const fn=(ps,f,note)=>{const t=f/fps,breath=Math.sin(t*1.7)*.6;
 H.trunk(ps,{hips:hips(t),pelvis:pelvis(t),chest:add(chest(t),[0,breath,0]),head:head_(t)});
 H.leg(ps,'L',{at:footL,yaw:6},note);H.leg(ps,'R',{...footR(t),yaw:-34},note);
 const a=ang(t)*DEG,l=lean(t)*DEG,tilt=rz(-l/DEG),yw=ry(track([[0,0],[1.3,-8],[1.6,-3],[T,0]])(t)),s=mv(yw,mv(tilt,[0,Math.sin(a),Math.cos(a)])),n=mv(yw,mv(tilt,[0,-Math.cos(a),Math.sin(a)]));let g=grip(t);
 if(t>=T-1e-6&&t<T+.5){// the head may not enter the stone
  const face=add(add(g,mul(s,LEN-.109)),mul(n,HD)),pen=hitY-.004-face[1];if(pen>0)g=add(g,[0,pen,0])}
 const RL=H.handR('L',n,s);ps.H={g,s,n};
 const up=clamp((g[1]-1.2)/.45,0,1);
 const lo=H.freeHand(ps,'L',{at:g,local:g0},s,n,unit([lerp(.75,.9,up),lerp(-.6,-.25,up),lerp(-.35,.55,up)]),note);
 ps.set('weapon_L',RL);
 const gR=add(g,mul(s,slide(t)));H.freeHand(ps,'R',{at:gR,local:gr.R.center},s,n,unit([lerp(-.8,-.95,up),lerp(-.6,-.35,up),lerp(-.3,.1,up)]),note);
 for(const K of['L','R'])for(const[id,R]of Object.entries(gr[K].ang))ps.loc(id,R);
 const o=press(t);for(const k of stone){const R=rz(-k.s*o*9),pv=[k.s*.16,low,0];ps.move(k.id,add([HX,-low,RZ],add(sub(pv,mv(R,pv)),[k.s*o*.035,0,0])),R)}
 chips.forEach((c,i)=>{const q=flight[i][clamp(Math.round((t-T)*60),0,flight[i].length-1)];if(t<T)ps.move(c.id,[HX-.13+(i%4-1.5)*.03,-low-.03,RZ+((i>>2)-1.5)*.05],ID);else ps.move(c.id,q[0],turn(c.w,q[1]))});
};
const ch={};const chain=ps=>{const top=ps.at('weapon_L',wp(HZ+.098,0)),N=NL+1,L0=i=>i===N?.05:LK;if(!ch.p){ch.p=Array.from({length:N+1},(_,i)=>add(top,[0,-LK*i,0]));ch.v=ch.p.map(()=>[0,0,0]);ch.top=top}const n=8,h=1/480;for(let s=1;s<=n;s++){const T_=L.lerp(ch.top,top,s/n),o=ch.p.map(p=>p.slice());ch.p[0]=T_;for(let i=1;i<=N;i++){ch.v[i][1]-=9.81*h;ch.p[i]=add(ch.p[i],mul(ch.v[i],h))}for(let k=0;k<14;k++)for(let i=1;i<=N;i++){const d=sub(ch.p[i],ch.p[i-1]),l=len(d)||1e-6,e=(l-L0(i))/l,w=i===1?1:i===N?.12:.5;ch.p[i]=sub(ch.p[i],mul(d,e*w));if(i>1)ch.p[i-1]=add(ch.p[i-1],mul(d,e*(1-w)));const r_=i===N?.036:.006,a=ps.at('weapon_L',wp(.3,0)),b=ps.at('weapon_L',wp(HZ+.05,0)),u=unit(sub(b,a)),x=clamp(dot(sub(ch.p[i],a),u),0,len(sub(b,a))),c=add(a,mul(u,x)),q=sub(ch.p[i],c),m=len(q);if(m<r_+.03)ch.p[i]=add(c,mul(q,(r_+.03)/(m||1)));const g=Math.hypot((ch.p[i][0]-HX)/.33,(ch.p[i][2]-RZ)/.3)<1?hitY+.0:0;if(ch.p[i][1]<g+r_)ch.p[i][1]=g+r_}for(let i=1;i<=N;i++)ch.v[i]=mul(sub(ch.p[i],o[i]),.9985/h)}ch.top=top;ids.forEach((id,i)=>{const d=sub(ch.p[i+1],ch.p[i]);ps.move(id,ch.p[i],mm(L.arc([0,-1,0],unit(d)),ry(i%2?90:0)))});ps.move('bob',ch.p[NL],L.arc([0,-1,0],unit(sub(ch.p[N],ch.p[NL]))))};
const b=L.bake(r,F,(ps,f,n)=>{fn(ps,f,n);top(ps);chain(ps)});const headPt=b.seq.map(p=>add(p.H.g,mul(p.H.s,LEN-.109))),sp=headPt.map((p,i)=>i?len(sub(p,headPt[i-1]))*fps:0);
console.log('hit frame',T*fps,'stone top',hitY.toFixed(3),'head speed before hit',sp[Math.round(T*fps)].toFixed(1),'max',Math.max(...sp).toFixed(1),'at',sp.indexOf(Math.max(...sp)));
console.log(Object.entries(b.note).map(([k,v])=>k+' '+v[0].toFixed(0)+'@'+v[1]).join('  '));
const hit=Math.round(T*fps);L.save('anchor.json',r,objs,b,{name:'tidebreaker',fps,F,hit,hitEnd:hit+3,extra:{mechanics:[{kind:'grip',weapon:'weapon_L',hand:'hand_R',slides:true},{kind:'swing',weapon:'weapon_L',tip:wp(HZ,HD),hand:'hand_L',tipSpeed:[6,16],hit},{kind:'chain',links:[...ids,'bob'],length:LK,anchor:{bone:'weapon_L',at:wp(HZ+.098,0)},hit},{kind:'feet',feet:['foot_L','foot_R'],ball:['toe_L','toe_R']}],textures:require('./heads.js').textures},cues:[{id:'c1',bone:'stone_L',sound:'material',frame:hit,pitch:1,gainDb:-2},{id:'c2',bone:'weapon_L',sound:'material',frame:hit,pitch:1,gainDb:-9}]});
module.exports={b,r};
