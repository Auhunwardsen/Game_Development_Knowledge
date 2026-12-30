(() => {
'use strict';
const $=id=>document.getElementById(id), W=960,H=540, kinds=['panel','text','button','bar'];
const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
let serial=0, chosen=null, preview=false;
const item=(kind,text,x,y,w,h,fill='#20364b',fg='#edf5ff',font=24,radius=10,value=65)=>({id:'layer-'+(++serial),kind,text,x,y,w,h,fill,color:fg,font,radius,value});
const templates={
 menu:()=>[item('panel','',55,65,380,410,'#132438'),item('text','HORIZON',85,100,320,65,'#132438','#e6f6ff',44),item('text','ADVENTURE',85,168,300,35,'#132438','#92aabf',18),item('button','Continue',85,240,320,56,'#25877a'),item('button','New Game',85,310,320,56),item('button','Settings',85,380,320,56)],
 hud:()=>[item('panel','',24,22,330,102,'#152437'),item('text','PLAYER',42,31,175,36,'#152437','#edf5ff',18),item('bar','Health',42,76,290,24,'#dc7266','#ffffff',16,6,75),item('panel','',746,22,190,190,'#20364b'),item('text','MAP',770,85,140,40,'#20364b','#c0d6e8',22),item('button','Interact',380,455,200,55,'#25877a')],
 inventory:()=>[item('panel','',120,50,720,440,'#122439'),item('text','INVENTORY',150,73,660,60,'#122439','#eef9ff',32),...Array.from({length:12},(_,i)=>item('button',i===0?'Potion':i===1?'Key':'—',150+(i%4)*165,146+Math.floor(i/4)*95,145,75,'#20364b','#c8dcec',17))],
 settings:()=>[item('panel','',180,55,600,430,'#132438'),item('text','SETTINGS',220,80,520,60,'#132438','#eef9ff',36),item('text','Master volume',220,156,230,40,'#132438','#dce9f4',20),item('bar','',475,165,250,25,'#58c8b4'),item('text','Brightness',220,220,230,40,'#132438','#dce9f4',20),item('bar','',475,231,250,25,'#58c8b4'),item('button','Apply',220,365,240,64,'#25877a'),item('button','Back',485,365,240,64)]
};
let layout={schema:'gdk-ui-layout/1',width:W,height:H,background:'#0b1727',layers:templates.menu()};
chosen=layout.layers[3].id;
const get=()=>layout.layers.find(x=>x.id===chosen), status=s=>$('gdStatus').textContent=s;
function style(n,a){Object.assign(n.style,{left:a.x/W*100+'%',top:a.y/H*100+'%',width:a.w/W*100+'%',height:a.h/H*100+'%',background:a.kind==='text'?'transparent':a.fill,color:a.color,fontSize:a.font/9.6+'cqw',borderRadius:a.radius/9.6+'cqw'});}
function draw(){
 const stage=$('gdStage');stage.replaceChildren();stage.style.background=layout.background;stage.classList.toggle('preview-mode',preview);
 $('gdLayers').replaceChildren();
 for(const a of layout.layers){
  const n=document.createElement('div');n.className='gd-object '+a.kind+(chosen===a.id&&!preview?' selected':'');style(n,a);
  if(a.kind==='bar'){n.style.background='#162333';const fill=document.createElement('div');fill.className='gd-progress';fill.style.width=a.value+'%';fill.style.background=a.fill;n.append(fill);}
  const t=document.createElement('span');t.textContent=a.text;n.append(t);
  n.dataset.id=a.id;n.onpointerdown=e=>{if(preview)return;e.preventDefault();chosen=a.id;const r=stage.getBoundingClientRect(),x=e.clientX,y=e.clientY,ox=a.x,oy=a.y;stage.setPointerCapture(e.pointerId);draw();fields();stage.onpointermove=ev=>{a.x=Math.round(clamp(ox+(ev.clientX-x)*W/r.width,0,W-a.w));a.y=Math.round(clamp(oy+(ev.clientY-y)*H/r.height,0,H-a.h));style(stage.querySelector('[data-id="'+a.id+'"]'),a);fields();};stage.onpointerup=stage.onpointercancel=()=>{stage.onpointermove=null;stage.onpointerup=null;stage.onpointercancel=null;};};
  stage.append(n);
  const button=document.createElement('button');button.textContent=a.kind+' · '+(a.text||a.id);button.setAttribute('aria-pressed',String(chosen===a.id));button.onclick=()=>{chosen=a.id;draw();fields();};$('gdLayers').append(button);
 }
}
const inputs={gdText:'text',gdX:'x',gdY:'y',gdW:'w',gdH:'h',gdFill:'fill',gdColor:'color',gdFont:'font',gdRadius:'radius',gdValue:'value'};
function fields(){const a=get();$('gdFields').hidden=!a;$('gdBackground').value=layout.background;if(!a)return;for(const [id,k]of Object.entries(inputs))$(id).value=a[k];}
for(const [id,k]of Object.entries(inputs))$(id).onchange=()=>{const a=get();if(!a)return;const v=$(id).value; a[k]=['text','fill','color'].includes(k)?v:Number(v);a.w=clamp(a.w||12,12,W);a.h=clamp(a.h||12,12,H);a.x=clamp(a.x||0,0,W-a.w);a.y=clamp(a.y||0,0,H-a.h);a.font=clamp(a.font||8,8,96);a.radius=clamp(a.radius||0,0,80);a.value=clamp(a.value||0,0,100);draw();fields();};
$('gdBackground').oninput=()=>{layout.background=$('gdBackground').value;draw();};
document.querySelectorAll('[data-add]').forEach(b=>b.onclick=()=>{if(layout.layers.length>=200)return status('Layer limit reached.');const k=b.dataset.add,a=item(k,k==='panel'?'':k==='text'?'Text':k==='bar'?'Progress':'Button',380,225,k==='panel'?300:200,k==='panel'?180:60);while(layout.layers.some(x=>x.id===a.id))a.id='layer-'+(++serial);layout.layers.push(a);chosen=a.id;draw();fields();});
document.querySelectorAll('[data-template]').forEach(b=>b.onclick=()=>{if(!confirm('Replace current layout with template? Export first to keep the current layout.'))return;layout.layers=templates[b.dataset.template]();chosen=layout.layers[0].id;draw();fields();});
$('gdDelete').onclick=()=>{layout.layers=layout.layers.filter(x=>x.id!==chosen);chosen=layout.layers.at(-1)?.id;draw();fields();};
function move(delta){const i=layout.layers.findIndex(x=>x.id===chosen),j=i+delta;if(i<0||j<0||j>=layout.layers.length)return;[layout.layers[i],layout.layers[j]]=[layout.layers[j],layout.layers[i]];draw();}
$('gdUp').onclick=()=>move(1);$('gdDown').onclick=()=>move(-1);
$('gdPreview').onclick=()=>{preview=!preview;$('gdPreview').textContent=preview?'Edit':'Preview';draw();};
function save(content,name,type){const url=URL.createObjectURL(new Blob([content],{type})),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);}
$('gdExport').onclick=()=>save(JSON.stringify(layout,null,2),'game_ui_layout.json','application/json');
$('gdImport').onclick=()=>$('gdFile').click();$('gdFile').onchange=async()=>{const f=$('gdFile').files[0];if(!f)return;try{if(f.size>1000000)throw Error('Layout file too large');const next=normalizeGdkLayout(JSON.parse(await f.text()));layout=next;chosen=next.layers[0]?.id;draw();fields();status('Layout imported.');}catch(e){status('Import rejected: '+e.message);}$('gdFile').value='';};
$('gdHtml').onclick=()=>{const doc=document.implementation.createHTMLDocument('Game GUI Layout');const meta=doc.createElement('meta');meta.name='viewport';meta.content='width=device-width, initial-scale=1';doc.head.append(meta);const root=doc.createElement('main');Object.assign(doc.body.style,{margin:'0',background:'#080f1b',display:'grid',placeItems:'center',minHeight:'100vh'});Object.assign(root.style,{position:'relative',containerType:'inline-size',width:'min(100vw,177.77vh)',aspectRatio:'16/9',background:layout.background,overflow:'hidden'});for(const a of layout.layers){const n=doc.createElement('div');style(n,a);Object.assign(n.style,{position:'absolute',display:'grid',placeItems:'center',fontFamily:'system-ui,sans-serif',overflow:'hidden',whiteSpace:'pre-wrap',boxSizing:'border-box'});if(a.kind==='bar')n.style.background='linear-gradient(to right,'+a.fill+' '+a.value+'%,#162333 '+a.value+'%)';n.textContent=a.text;root.append(n);}doc.body.append(root);save('<!doctype html>'+doc.documentElement.outerHTML,'game_ui_preview.html','text/html');};
draw();fields();
})();
