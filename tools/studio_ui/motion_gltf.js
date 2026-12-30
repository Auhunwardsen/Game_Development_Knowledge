/* Converts observations to an animated marker visualization, NOT a reconstructed skeleton. */
function motionMarkersGltf(clip, frames) {
  if(!frames.length) throw Error('Empty frame range');
  const chunks=[], bufferViews=[], accessors=[];
  let cursor=0;
  const add=(array,type,count,min,max,target)=>{
    const bytes=new Uint8Array(array.buffer,array.byteOffset,array.byteLength);
    const view=bufferViews.length;
    bufferViews.push({buffer:0,byteOffset:cursor,byteLength:bytes.length,...(target?{target}:{})});
    chunks.push(bytes);cursor+=bytes.length;
    const i=accessors.length;accessors.push({bufferView:view,componentType:5126,count,type,...(min?{min,max}:{})});return i;
  };
  const t0=frames[0].t,times=Float32Array.from(frames,f=>f.t-t0);
  const input=add(times,'SCALAR',times.length,[0],[times[times.length-1]]);
  const vertices=new Float32Array([-.007,-.007,0,.007,-.007,0,.007,.007,0,-.007,-.007,0,.007,.007,0,-.007,.007,0]);
  const position=add(vertices,'VEC3',6,[-.007,-.007,0],[.007,.007,0],34962);
  const ids=[...new Set(frames.flatMap(f=>f.points.map(p=>p.id)))];
  if(!ids.length)throw Error('No observed marker points in the selected range');
  if(ids.length*frames.length>1_000_000)throw Error('Marker export exceeds budget; shorten the range');
  const nodes=[],samplers=[],channels=[];
  const byFrame=frames.map(f=>new Map(f.points.map(p=>[p.id,p])));
  for(const id of ids){
    const poses=new Float32Array(frames.length*3),scales=new Float32Array(frames.length*3);
    let xyz=[0,0,0];
    for(let i=0;i<frames.length;i++){
      const p=byFrame[i].get(id);
      const visible=!!p && (p.confidence===null||p.confidence>=.35);
      if(visible)xyz=[(p.x-.5)*clip.width/clip.height,.5-p.y,0];
      poses.set(xyz,i*3);scales.set(visible?[1,1,1]:[.0001,.0001,.0001],i*3);
    }
    const node=nodes.length;nodes.push({name:'marker_'+id,mesh:0,translation:Array.from(poses.slice(0,3)),scale:Array.from(scales.slice(0,3))});
    for(const [path,values]of [['translation',poses],['scale',scales]]){
      const output=add(values,'VEC3',frames.length);
      const sampler=samplers.length;samplers.push({input,output,interpolation:'STEP'});channels.push({sampler,target:{node,path}});
    }
  }
  const bytes=new Uint8Array(cursor);let i=0;for(const chunk of chunks){bytes.set(chunk,i);i+=chunk.length;}
  let binary='';for(let i=0;i<bytes.length;i+=16384)binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
  return {asset:{version:'2.0',generator:'Game Knowledge Studio',extras:{warning:'2D observation markers only; no metric scale or skeletal rig; absent markers shrunk to 0.0001 scale',source:clip.source,license:clip.license,training_approved:false}},scene:0,scenes:[{nodes:nodes.map((_,i)=>i)}],nodes,meshes:[{primitives:[{attributes:{POSITION:position},material:0}]}],materials:[{doubleSided:true,pbrMetallicRoughness:{baseColorFactor:[.15,.85,.65,1],metallicFactor:0,roughnessFactor:1},emissiveFactor:[.08,.65,.45]}],animations:[{name:'observed_motion',samplers,channels}],buffers:[{byteLength:bytes.length,uri:'data:application/octet-stream;base64,'+btoa(binary)}],bufferViews,accessors};
}
if(typeof module!=='undefined'&&module.exports)module.exports=motionMarkersGltf;
