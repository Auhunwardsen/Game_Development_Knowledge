/* glTF joint hierarchy with local translation animation; not a skinned character or rotation retarget. */
function skeletonPositionGltf(input,S=GDKSkeleton){
 const c=S.validate(input),report=S.audit(c);
 if(c.space==='image-plane')throw Error('No calibrated/inferred depth; export skeletal JSON instead');
 if(report.failures||report.warnings)throw Error('Resolve compliance failures and warnings before hierarchy export');
 const frames=c.frames, names=S.names, offsets=[],views=[],accessors=[];let cursor=0;
 function add(data,type,min,max){const a=new Float32Array(data),b=new Uint8Array(a.buffer),vi=views.length;views.push({buffer:0,byteOffset:cursor,byteLength:b.length});offsets.push(b);cursor+=b.length;const id=accessors.length;accessors.push({bufferView:vi,componentType:5126,count:data.length/(type==='SCALAR'?1:3),type,...(min?{min,max}:{})});return id;}
 const times=frames.map(f=>f.t-frames[0].t),time=add(times,'SCALAR',[0],[Math.fround(times.at(-1))]),nodes=[],samplers=[],channels=[];
 for(const n of names){
  const i=nodes.length,children=names.map((k,j)=>S.parent[k]===n?j:-1).filter(j=>j>=0);
  const xyz=frames.flatMap(f=>{const p=f.joints[n].p,base=S.parent[n]?f.joints[S.parent[n]].p:[0,0,0];return p.map((x,k)=>x-base[k]);});
  nodes.push({name:n,translation:xyz.slice(0,3),...(children.length?{children}:{})});
  const output=add(xyz,'VEC3');samplers.push({input:time,output,interpolation:'STEP'});channels.push({sampler:i,target:{node:i,path:'translation'}});
 }
 const bin=new Uint8Array(cursor);let p=0;for(const b of offsets){bin.set(b,p);p+=b.length;}let binary='';for(let i=0;i<bin.length;i+=16384)binary+=String.fromCharCode(...bin.subarray(i,i+16384));
 return {asset:{version:'2.0',generator:'Game Knowledge Skeletal Alignment',extras:{coordinate_space:c.space,warning:'Positional joint hierarchy with translation channels, no skin, twist or rotation retarget. Estimated 3D is not calibrated world motion.',source:c.source,license:c.license,training_approved:false}},scene:0,scenes:[{nodes:[0]}],nodes,animations:[{name:'aligned_joint_positions',samplers,channels}],buffers:[{byteLength:bin.length,uri:'data:application/octet-stream;base64,'+btoa(binary)}],bufferViews:views,accessors};
}
if(typeof module!=='undefined'&&module.exports)module.exports=skeletonPositionGltf;
