function normalizeGdkLayout(data){
 const W=960,H=540,kinds=['panel','text','button','bar'],color=/^#[0-9a-f]{6}$/i;
 if(!data||data.schema!=='gdk-ui-layout/1'||data.width!==W||data.height!==H||!color.test(data.background)||!Array.isArray(data.layers)||data.layers.length>200)throw Error('Invalid layout schema or dimensions');
 const seen=new Set();
 const layers=data.layers.map(a=>{
  if(!a||typeof a.id!=='string'||!/^[-\w]{1,80}$/.test(a.id)||seen.has(a.id)||!kinds.includes(a.kind)||typeof a.text!=='string'||a.text.length>120||!color.test(a.fill)||!color.test(a.color))throw Error('Invalid layer');
  seen.add(a.id);
  for(const k of ['x','y','w','h','font','radius','value'])if(!Number.isFinite(a[k]))throw Error('Invalid numeric field');
  if(a.w<12||a.w>W||a.h<12||a.h>H||a.x<0||a.y<0||a.x+a.w>W||a.y+a.h>H||a.font<8||a.font>96||a.radius<0||a.radius>80||a.value<0||a.value>100)throw Error('Layer outside canvas or field limits');
  return {id:a.id,kind:a.kind,text:a.text,x:a.x,y:a.y,w:a.w,h:a.h,fill:a.fill,color:a.color,font:a.font,radius:a.radius,value:a.value};
 });
 return {schema:'gdk-ui-layout/1',width:W,height:H,background:data.background,layers};
}

if(typeof module!=='undefined'&&module.exports)module.exports=normalizeGdkLayout;
