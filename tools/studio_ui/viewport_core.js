/* Pure viewport state, framing and geometry helpers; shared by both renderer modes. */
const GDKViewport=(()=>{
'use strict';
const clamp=(x,min,max)=>Math.max(min,Math.min(max,x)),finite=(x,f=0)=>Number.isFinite(x)?x:f;
const home=()=>({yaw:-.65,pitch:.22,zoom:1,x:0,y:0});
const sanitize=c=>({yaw:((finite(c.yaw)+Math.PI)%(2*Math.PI)+2*Math.PI)%(2*Math.PI)-Math.PI,pitch:clamp(finite(c.pitch),-Math.PI/2,Math.PI/2),zoom:clamp(finite(c.zoom,1),.15,12),x:clamp(finite(c.x),-4,4),y:clamp(finite(c.y),-4,4)});
const orbit=(c,dx,dy)=>sanitize({...c,yaw:c.yaw+dx*.009,pitch:c.pitch+dy*.009});
const pan=(c,dx,dy,w,h)=>sanitize({...c,x:c.x+dx/Math.max(1,w),y:c.y+dy/Math.max(1,h)});
const zoom=(c,f)=>sanitize({...c,zoom:c.zoom*clamp(finite(f,1),.1,10)});
const preset=(c,v)=>sanitize({...c,...({iso:{yaw:-.65,pitch:.22},front:{yaw:0,pitch:0},back:{yaw:Math.PI,pitch:0},right:{yaw:Math.PI/2,pitch:0},left:{yaw:-Math.PI/2,pitch:0},top:{yaw:0,pitch:Math.PI/2}}[v]||{})});
function resolution(w,h,dpr,quality){w=finite(w);h=finite(h);if(w<1||h<1)return null;const budget={low:400000,standard:900000,high:1600000}[quality]||900000,limit={low:1,standard:1.5,high:2}[quality]||1.5;const d=Math.min(clamp(finite(dpr,1),.25,limit),Math.sqrt(budget/(w*h)),4096/w,4096/h);return {width:Math.max(1,Math.floor(w*d)),height:Math.max(1,Math.floor(h*d))};}
const valid=v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite);
function partCenter(p){let n=0,c=[0,0,0];for(const v of p.v||[])if(valid(v)){n++;for(let k=0;k<3;k++)c[k]+=v[k];}return n?c.map(x=>x/n):c;}
function tuned(p,cfg={}){const center=partCenter(p),scale=clamp(finite(cfg.scale,1),.01,100),d=[finite(cfg.dx),finite(cfg.dz),finite(cfg.dy)];return {...p,v:p.v.map(v=>valid(v)?v.map((x,k)=>center[k]+(x-center[k])*scale+d[k]):v)};}
function bounds(parts){let lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity],n=0;for(const p of parts)for(const v of p.v||[])if(valid(v)){n++;for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],v[k]);hi[k]=Math.max(hi[k],v[k]);}}return n?{center:lo.map((x,k)=>(x+hi[k])/2),span:Math.max(.0001,Math.hypot(...hi.map((x,k)=>x-lo[k]))),lo,hi}:{center:[0,0,0],span:1,lo:[0,0,0],hi:[0,0,0]};}
function scene(model,edits={},hidden={},selection=''){const parts=[];for(const p of model?.parts||[]){if(hidden[model.file+':'+p.name])continue;parts.push({...tuned(p,edits[p.name]),selected:p.name===selection});}return {...model,parts};}
function projection(b,c,w,h){return {center:b.center,scale:Math.min(w,h)*.72/b.span*c.zoom,ox:w*(.5+c.x),oy:h*(.5+c.y)};}
function coalescer(raf,fn){let pending=false;return ()=>{if(!pending){pending=true;raf(()=>{pending=false;fn();});}};}
return {home,sanitize,orbit,pan,zoom,preset,resolution,partCenter,tuned,bounds,scene,projection,coalescer};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=GDKViewport;
