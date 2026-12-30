/* V24 animation inspection. Measured 2D bundle points remain on display Z=0;
   3D model preview, when explicitly selected, uses actual asset geometry plus XY delta only. */
const GDKAnimationView=(()=>{
'use strict';
const V=typeof GDKViewport!=='undefined'?GDKViewport:require('./viewport_core.js');
const finite=Number.isFinite, valid3=p=>Array.isArray(p)&&p.length===3&&p.every(finite);
const point=p=>Array.isArray(p)&&p.length>=2&&finite(p[0])&&finite(p[1])?[p[0],p[1],0]:null;
const rad=x=>finite(x)&&x>0?x:0;
const array=x=>Array.isArray(x)?x:[];
const values=x=>x&&typeof x==='object'?Object.values(x):[];
const entries=x=>x&&typeof x==='object'?Object.entries(x):[];
const clampedFrame=(c,n)=>Math.min(Math.max(0,array(c?.frames).length-1),Math.max(0,Math.round(finite(n)?n:0)));
const prop=c=>c?.report?.motion_style==='prop_translation';
function pairedIndex(c,models,pair){if(!prop(c)||!pair||typeof pair.clip!=='string'||typeof pair.model!=='string'||!pair.clip||!pair.model||c?.file!==pair.clip)return -1;const matches=array(models).map((m,i)=>m?.file===pair.model&&array(m.parts).some(p=>array(p?.v).length&&array(p?.f).length)?i:-1).filter(i=>i>=0);return matches.length===1?matches[0]:-1;}
function anchor(f){return point(f?.object)||point(f?.com)||point(f?.source);}
function delta(c,n){if(!prop(c))return null;const a=anchor(c.frames?.[0]),b=anchor(c.frames?.[clampedFrame(c,n)]);return a&&b?[b[0]-a[0],b[1]-a[1],0]:null;}
function pose(c,n,layers={}){
 const f=c?.frames?.[clampedFrame(c,n)];if(!f)return null;
 const factor=finite(c?._hboxScale)?Math.max(.01,c._hboxScale):1;
 const parts=[];
 for(const [name,cap] of entries(f.parts)){if(layers[name]===false||!Array.isArray(cap))continue;const a=point(cap[0]),b=point(cap[1]);if(a&&b)parts.push({name,a,b,r:rad(cap[2])});}
 const obj=point(f.object),tip=point(f.tip),target=point(f.target),aoe=point(f.aoe?.center),projectile=point(f.projectile?.pos);
 const feet=layers.feet===false?[]:values(f.feet).map(ft=>({at:point(ft?.at),planted:!!ft?.planted})).filter(ft=>ft.at);
 return {parts,source:point(f.source),object:obj,com:point(f.com),target:target?{at:target,r:rad(c.target_radius)*factor}:null,weapon:layers.weapon!==false&&obj&&tip?{a:obj,b:tip}:null,projectile:layers.projectile!==false&&projectile?{at:projectile,r:rad(f.projectile?.radius)*factor}:null,aoe:layers.aoe!==false&&aoe?{at:aoe,visual:rad(f.aoe?.visual_radius),hitbox:f.aoe?.active?rad(f.aoe?.hitbox_radius)*factor:0}:null,feet};
}
function traceBounds(c,model){
 const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
 const add=(p,r=0)=>{if(!valid3(p))return; // extent in measured plane, not volume
   for(let k=0;k<3;k++){const rr=k===2?0:r;lo[k]=Math.min(lo[k],p[k]-rr);hi[k]=Math.max(hi[k],p[k]+rr);}
 };
 let dMin=[Infinity,Infinity,0],dMax=[-Infinity,-Infinity,0];
 for(let i=0;i<array(c?.frames).length;i++){
   const f=pose(c,i);if(!f)continue;
   [f.source,f.object,f.com].forEach(p=>add(p));
   for(const p of f.parts){add(p.a,p.r);add(p.b,p.r);}
   if(f.weapon){add(f.weapon.a);add(f.weapon.b);}
   if(f.target)add(f.target.at,f.target.r);
   if(f.projectile)add(f.projectile.at,f.projectile.r);
   if(f.aoe)add(f.aoe.at,Math.max(f.aoe.visual,f.aoe.hitbox));
   for(const ft of f.feet)add(ft.at);
   const d=model&&delta(c,i);if(d){for(let k=0;k<2;k++){dMin[k]=Math.min(dMin[k],d[k]);dMax[k]=Math.max(dMax[k],d[k]);}}
 }
 if(finite(dMin[0]))for(const p of array(model?.parts))for(const v of array(p?.v))if(valid3(v)){for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],v[k]+dMin[k]);hi[k]=Math.max(hi[k],v[k]+dMax[k]);}}
 if(!finite(lo[0]))return {center:[0,.5,0],span:2,lo:[-.5,0,0],hi:[.5,1,0]};
 const ground=finite(c?.ground)?c.ground:0;lo[1]=Math.min(lo[1],ground);hi[1]=Math.max(hi[1],ground);
 return {center:lo.map((x,k)=>(x+hi[k])/2),span:Math.max(.65,Math.hypot(...hi.map((x,k)=>x-lo[k]))),lo,hi};
}
function projector(b,c,w,h){
 c=V.sanitize(c);const p=V.projection(b,c,w,h),cy=Math.cos(c.yaw),sy=Math.sin(c.yaw),cp=Math.cos(c.pitch),sp=Math.sin(c.pitch);
 return {scale:p.scale,at(v){const [x,y,z]=v.map((x,k)=>x-p.center[k]);const u=x*cy+z*sy,d=-x*sy+z*cy,t=y*cp-d*sp,depth=y*sp+d*cp;return [p.ox+u*p.scale,p.oy-t*p.scale,depth];}};
}
function meshTriangles(model,d,P,budget=4200){
 if(!valid3(d))return [];
 const parts=array(model?.parts),total=parts.reduce((s,p)=>s+array(p?.f).length,0),cap=Math.max(1,Math.min(16000,Math.floor(finite(budget)?budget:4200))),stride=Math.max(1,Math.ceil(total/cap)),tris=[];
 let seq=0;
 for(const part of parts){const verts=array(part?.v),faces=array(part?.f),color=/^#[0-9a-f]{6}$/i.test(part?.color)?part.color:'#98a9b6';
  for(const f of faces){if(seq++%stride||!Array.isArray(f)||f.length!==3||!f.every(i=>Number.isInteger(i)&&valid3(verts[i])))continue;
   const p=f.map(i=>P.at(verts[i].map((v,k)=>v+d[k])));
   const cross=(p[1][0]-p[0][0])*(p[2][1]-p[0][1])-(p[1][1]-p[0][1])*(p[2][0]-p[0][0]);
   if(Math.abs(cross)<1e-6||!p.every(q=>q.every(finite)))continue;
   const a=verts[f[0]],b=verts[f[1]],c=verts[f[2]],u=b.map((v,k)=>v-a[k]),v=c.map((v,k)=>v-a[k]);
   const n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],length=Math.hypot(...n);
   const lit=length>1e-9?Math.max(0,(n[0]*-.38+n[1]*.82+n[2]*.43)/length):0;
   tris.push({p,color,shade:.62+.52*lit,depth:(p[0][2]+p[1][2]+p[2][2])/3});
  }
 }
 return tris.sort((a,b)=>a.depth-b.depth);
}
function trajectory(c){const out=[];for(const f of array(c?.frames)){out.push(anchor(f));}return out;}
return {point,prop,pairedIndex,pose,delta,traceBounds,projector,meshTriangles,trajectory,clampedFrame};
})();
if(typeof module!=='undefined')module.exports=GDKAnimationView;
