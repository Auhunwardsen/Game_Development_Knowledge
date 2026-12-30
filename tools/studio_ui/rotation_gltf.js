/* Rotation-bearing canonical skeleton export. No skin, twist or target rig binding implied. */
function GDKRotationGltf(input,S=GDKSkeleton,P=GDKProduction){
  const clip=S.validate(input),rig=P.directions(clip,S),names=S.names,rest=rig.rest_joint_positions;
  const chunks=[],views=[],accessors=[];let offset=0;
  function add(values,type){const width={SCALAR:1,VEC3:3,VEC4:4}[type];const a=new Float32Array(values);if(![...a].every(Number.isFinite))throw Error('Nonfinite animation channel');const b=new Uint8Array(a.buffer),view=views.length;views.push({buffer:0,byteOffset:offset,byteLength:b.length});chunks.push(b);offset+=b.length;const out={bufferView:view,componentType:5126,count:a.length/width,type};if(type==='SCALAR'){out.min=[a[0]];out.max=[a[a.length-1]];}accessors.push(out);return accessors.length-1;}
  const nodes=names.map(n=>{const p=S.parent[n],r=rest[n],children=names.map((c,i)=>S.parent[c]===n?i:-1).filter(i=>i>=0);return {name:n,translation:p?r.map((v,i)=>v-rest[p][i]):r.slice(),...(children.length?{children}:{})};});
  const time=add(rig.times,'SCALAR'),samplers=[],channels=[];
  function track(node,path,values,type){const output=add(values,type),sampler=samplers.length;samplers.push({input:time,output,interpolation:'LINEAR'});channels.push({sampler,target:{node,path}});}
  for(const [name,q] of Object.entries(rig.tracks))track(names.indexOf(name),'rotation',q.flat(),'VEC4');
  track(0,'translation',clip.frames.flatMap(f=>f.joints.pelvis.p),'VEC3');
  const bin=new Uint8Array(offset);let at=0;for(const b of chunks){bin.set(b,at);at+=b.length;}let str='';for(let i=0;i<bin.length;i+=16384)str+=String.fromCharCode(...bin.subarray(i,i+16384));
  return {asset:{version:'2.0',generator:'Game Knowledge Studio V20',extras:{space:clip.space,source:clip.source,license:clip.license,limitations:rig.limitations,training_approved:false}},scene:0,scenes:[{nodes:[0]}],nodes,animations:[{name:'canonical_direction_rotation',samplers,channels}],buffers:[{byteLength:bin.length,uri:'data:application/octet-stream;base64,'+btoa(str)}],bufferViews:views,accessors};
}
if(typeof module!=='undefined'&&module.exports)module.exports=GDKRotationGltf;
