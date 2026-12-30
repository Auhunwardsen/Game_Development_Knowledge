(() => {
'use strict';
const $=id=>document.getElementById(id), canvas=$('moCanvas'), ctx=canvas.getContext('2d'), video=$('moVideo');
let clip=null,index=0,timer=null,videoURL=null;
const status=s=>$('moStatus').textContent=s;
const links=[
 ['Street walking • CC0','https://commons.wikimedia.org/wiki/File:Big_City_Life.webm','Coverr; downloaded and sampled for feature data.'],
 ['Forward lunge • US public domain','https://commons.wikimedia.org/wiki/File:Strength_Training_Circuit-_Forward_Lunge.webm','Rights-reviewed metadata; footage not inspected.'],
 ['Lunar hops • US public domain','https://commons.wikimedia.org/wiki/File:Bunny_hopping_on_the_Moon.webm','NASA reference lead; footage not inspected.'],
 ['MediaPipe pose documentation','https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker','Optional model setup; no model bundled.']
];
for(const [title,url,note]of links){const div=document.createElement('div'),a=document.createElement('a'),p=document.createElement('small');a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=title;p.textContent=note;div.append(a,p);$('moSources').append(div);}
const connections=[[11,12],[11,13],[13,15],[12,14],[14,16],[11,23],[12,24],[23,24],[23,25],[25,27],[24,26],[26,28],[27,31],[28,32]];
function validate(d){
 if(!d||d.schema!=='gdk-motion-track/1'||!['patch-feature-tracking','mediapipe-pose-estimate'].includes(d.method)||!Number.isFinite(d.fps)||d.fps<1||d.fps>30||!Array.isArray(d.frames)||!d.frames.length||d.frames.length>1800||!Number.isFinite(d.width)||!Number.isFinite(d.height)||d.width<2||d.height<2||d.width>8192||d.height>8192)throw Error('Invalid motion schema');
 let last=-1;
 for(const f of d.frames){if(!Number.isFinite(f.t)||f.t<0||f.t<=last||!Array.isArray(f.points)||f.points.length>100)throw Error('Invalid frame or timestamp');last=f.t;const seen=new Set();for(const p of f.points){if(!p||typeof p.id!=='string'||!/^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$/.test(p.id)||seen.has(p.id)||!Number.isFinite(p.x)||!Number.isFinite(p.y)||Math.abs(p.x)>5||Math.abs(p.y)>5||!(p.confidence===null||Number.isFinite(p.confidence)&&p.confidence>=0&&p.confidence<=1))throw Error('Invalid track point');seen.add(p.id);}if(f.motion!==null&&f.motion!==undefined&&(!Number.isFinite(f.motion.x)||!Number.isFinite(f.motion.y)||!Number.isFinite(f.motion.strength)))throw Error('Invalid motion center');}
 return d;
}
function stop(){if(timer!==null){clearInterval(timer);timer=null;}$('moPlay').textContent='Play';video.pause();}
document.addEventListener('gdk-room-change',e=>{if(e.detail!=='motion')stop();});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
function load(d){const next=validate(d);stop();clip=next;index=0;$('moFrame').max=clip.frames.length-1;$('moEnd').value=clip.frames.length-1;$('moStart').value=0;$('moStart').max=$('moEnd').max=clip.frames.length-1;$('moMethod').textContent=clip.method;$('moCount').textContent=clip.frames.length+' @ '+clip.fps+' fps';$('moLicense').textContent=String(clip.license||'Unreviewed');$('moInfo').textContent=clip.method==='patch-feature-tracking'?'2D feature points — not skeletal animation':'Estimated body landmarks — not a retargeted rig';render();status('Motion data loaded.');}
function render(){
 ctx.fillStyle='#07111e';ctx.fillRect(0,0,canvas.width,canvas.height);
 if(!clip)return;
 const f=clip.frames[index],s=Math.min(canvas.width/clip.width,canvas.height/clip.height),w=clip.width*s,h=clip.height*s,ox=(canvas.width-w)/2,oy=(canvas.height-h)/2;
 if(video.readyState>=2&&$('moOverlay').checked){ctx.globalAlpha=.6;ctx.drawImage(video,ox,oy,w,h);ctx.globalAlpha=1;}
 else{ctx.strokeStyle='#1b3047';ctx.lineWidth=1;for(let x=0;x<=10;x++){ctx.beginPath();ctx.moveTo(ox+x*w/10,oy);ctx.lineTo(ox+x*w/10,oy+h);ctx.stroke();}for(let y=0;y<=6;y++){ctx.beginPath();ctx.moveTo(ox,oy+y*h/6);ctx.lineTo(ox+w,oy+y*h/6);ctx.stroke();}}
 const pos=p=>[ox+p.x*w,oy+p.y*h];ctx.lineWidth=2;
 if($('moTrails').checked){const map=new Map();for(let j=Math.max(0,index-12);j<=index;j++)for(const p of clip.frames[j].points){if(!map.has(p.id))map.set(p.id,[]);map.get(p.id).push({p,j});}ctx.strokeStyle='#57dbc797';for(const trail of map.values()){ctx.beginPath();let prev=-2;for(const {p,j}of trail){const xy=pos(p);if(j===prev+1)ctx.lineTo(...xy);else ctx.moveTo(...xy);prev=j;}ctx.stroke();}}
 if(clip.method==='mediapipe-pose-estimate'){const map=new Map(f.points.map(p=>[p.id,p]));ctx.strokeStyle='#8de6ff';for(const [a,b]of connections){const p=map.get(String(a)),q=map.get(String(b));if(p&&q&&p.confidence>=.4&&q.confidence>=.4){ctx.beginPath();ctx.moveTo(...pos(p));ctx.lineTo(...pos(q));ctx.stroke();}}}
 for(const p of f.points){const [x,y]=pos(p);ctx.fillStyle=p.confidence===null?'#f7bf69':'#62f0ce';ctx.beginPath();ctx.arc(x,y,4,0,Math.PI*2);ctx.fill();}
 if(f.motion){const [x,y]=pos(f.motion);ctx.strokeStyle='#f4a868';ctx.beginPath();ctx.arc(x,y,12,0,Math.PI*2);ctx.stroke();}
 $('moFrame').value=index;$('moTime').textContent=f.t.toFixed(2)+' s · '+(index+1)+' / '+clip.frames.length;$('moPoints').textContent=f.points.length+' in current frame';
}
function seek(i){if(!clip)return;index=Math.max(0,Math.min(clip.frames.length-1,i));if(video.readyState>=1&&Math.abs(video.currentTime-clip.frames[index].t)>.03){try{video.currentTime=clip.frames[index].t;}catch{}}render();}
$('moFrame').oninput=()=>{stop();seek(Number($('moFrame').value));};$('moPrev').onclick=()=>{stop();seek(index-1);};$('moNext').onclick=()=>{stop();seek(index+1);};
$('moPlay').onclick=()=>{if(!clip)return;if(timer!==null){stop();return;}if(index===clip.frames.length-1)seek(0);$('moPlay').textContent='Pause';timer=setInterval(()=>{if(index>=clip.frames.length-1){stop();return;}seek(index+1);},1000/clip.fps);};
$('moTrails').onchange=render;$('moOverlay').onchange=render;
$('moToSkeleton').onclick=()=>{if(!clip||clip.method!=='mediapipe-pose-estimate'){status('Load MediaPipe pose data first; generic feature points cannot identify bones.');return;}document.dispatchEvent(new CustomEvent('gdk-skeleton-input',{detail:clip}));};
$('moDemo').onclick=()=>{try{load(STUDIO.motion_sample);}catch(e){status('Sample unavailable: '+e.message);}};
$('moFile').onchange=async()=>{const file=$('moFile').files[0];if(!file)return;try{if(file.size>25*1048576)throw Error('File too large');load(JSON.parse(await file.text()));}catch(e){status('Import rejected: '+e.message);}$('moFile').value='';};
$('moVideoFile').onchange=()=>{const file=$('moVideoFile').files[0];if(!file)return;if(file.size>250*1048576){status('Video too large');return;}if(videoURL)URL.revokeObjectURL(videoURL);videoURL=URL.createObjectURL(file);video.src=videoURL;video.load();status('Video overlay loaded; confirm it matches the imported motion source.');};
video.onloadeddata=()=>seek(index);video.onseeked=render;video.onerror=()=>status('Browser cannot decode this reference video.');
function chosen(){if(!clip)throw Error('Load a clip first');const a=Number($('moStart').value),b=Number($('moEnd').value);if(!Number.isInteger(a)||!Number.isInteger(b)||a<0||a>b||b>=clip.frames.length)throw Error('Invalid export range');return clip.frames.slice(a,b+1);}
function download(content,name,type){const url=URL.createObjectURL(new Blob([content],{type})),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);}
$('moExport').onclick=()=>{try{const frames=chosen();download(JSON.stringify({...clip,frames,training_approved:false},null,2),'motion_clip.json','application/json');status('Motion JSON exported.');}catch(e){status(e.message);}};
$('moCsv').onclick=()=>{try{const rows=['timestamp,id,x,y,confidence'];for(const f of chosen())for(const p of f.points)rows.push([f.t,'track_'+p.id,p.x,p.y,p.confidence??''].join(','));download(rows.join('\n')+'\n','motion_points.csv','text/csv');status('Motion CSV exported.');}catch(e){status(e.message);}};
$('moGltf').onclick=()=>{try{download(JSON.stringify(motionMarkersGltf(clip,chosen()),null,2),'motion_markers.gltf','model/gltf+json');status('Animated 2D marker glTF exported; not a skeleton.');}catch(e){status(e.message);}};
render();
})();
