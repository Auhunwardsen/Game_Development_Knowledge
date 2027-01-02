// node st.js OUT [scene.json|template] KINDS(json) shots(json)  : uses the real Studio's own buttons/API
const fs=require('fs'),{chromium}=require('playwright');(async()=>{const[,,out,src,kinds,shots]=process.argv;fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']}),p=await b.newPage({viewport:{width:1500,height:950}});p.on('pageerror',e=>console.log('ERR',e.message.slice(0,300)));
await p.goto('file://'+process.env.STUDIO+'/Creator_Studio.html');await p.waitForFunction(()=>window.creatorScene&&creatorScene.state.objects.length);
const J=src.endsWith('.json')?fs.readFileSync(src,'utf8'):null;
const r=await p.evaluate(([J,src,kinds])=>{J?creatorScene.load(JSON.parse(J)):creatorScene.template(src);const S=creatorScene.state,L=[];const tri=()=>S.objects.reduce((a,o)=>a+(o.bakedMesh&&!o.garment?o.bakedMesh.idx.length:0),0);const t0=tri(),b0=S.bones.length;
 const body=S.objects.filter(o=>/body|skin/i.test(o.name))[0];for(const k of kinds){const t=performance.now();if(body)S.selMeshId=body.id;try{const w=creatorScene.wear(k);L.push({...w,ms:Math.round(performance.now()-t)})}catch(e){L.push({error:e.stack.slice(0,400)})}}
 const on=tri(),B=S.bones.length;if(kinds.off){}return{L,t0,on,b0,B,objs:S.objects.length,frames:S.totalFrames,names:S.bones.slice(0,40).map(x=>x.id).join()}},[J,src,JSON.parse(kinds)]);
console.log(JSON.stringify(r));
await p.evaluate(()=>{const w=document.getElementById('viewportWrap');document.querySelectorAll("#viewportWrap > *:not(canvas)").forEach(e=>e.style.display="none");w.style.cssText+=';position:fixed!important;left:0;top:0;width:360px!important;height:480px!important;flex:none;z-index:9999'});
for(const s of JSON.parse(shots)){await p.evaluate(s=>{const S=creatorScene.state;S.curFrame=s.f;S.camYaw=s.yaw;S.camPitch=s.pitch??.1;S.camDist=s.dist||2.9;S.camTarget=s.t||[0,.9,0];S.camMode='orbit';S.selMeshId=null;S.selBoneId=null;creatorScene.refresh();creatorScene.surfacesReady&&creatorScene.surfacesReady()},s);await p.waitForTimeout(350);await p.screenshot({path:`${out}/${s.n}.png`,clip:{x:0,y:0,width:360,height:480}})}
if(process.env.OFF){console.log(await p.evaluate(()=>{const S=creatorScene.state;for(const o of S.objects.filter(o=>o.garment).reverse())creatorScene.takeOff(o.id);return JSON.stringify({tri:S.objects.reduce((a,o)=>a+(o.bakedMesh?o.bakedMesh.idx.length:0),0),bones:S.bones.length})}))}
if(process.env.SAVE){fs.writeFileSync(process.env.SAVE,await p.evaluate(()=>JSON.stringify(creatorScene.project?creatorScene.project():null)))}
await b.close()})()
