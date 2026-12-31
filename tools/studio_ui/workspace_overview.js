/* Layout and overview: original studio shell, no external services. */
(()=>{
'use strict';
const $=id=>document.getElementById(id),dialog=$('studioOverviewDialog');
let side=false,focusView=false,opener=null;
const rooms=[
 ['anim','Animation','Motion review, timing and synchronized audio',()=>STUDIO.clips.length+' clips','◉'],
 ['model','3D models','Geometry, materials and part-level editing',()=>STUDIO.models.length+' models','◇'],
 ['motion','Motion capture','Video tracks and skeletal alignment',()=> 'Capture tools','◎'],
 ['audio','Sound & mix','Waveform, foley and sound matching',()=>STUDIO.audio.length+' audio assets','♫'],
 ['sprite','Sprites & palette','Texel inspection and silhouette checks',()=>STUDIO.sprites.length+' images','▧'],
 ['lighting','Lighting & VFX','Lighting and effect previews',()=> 'Preview tools','✧'],
 ['level','Level & arena','Scene layout and camera placement',()=>STUDIO.levels.length+' layouts','▱'],
 ['narrative','Narrative','Story bible, branches and campaign playtest',()=> 'Story tools','⌘'],
 ['designer','GUI designer','Menus, HUDs and interface layout',()=> 'Layout tools','▤'],
 ['exchange','Asset exchange','Source discovery, imports and project recovery',()=> 'Asset tools','⇄']
];
function layout(on){side=on;document.body.classList.toggle('studio-wide',!side);$('studioLayout').textContent=side?'Top tabs':'Sidebar';$('studioLayout').setAttribute('aria-pressed',String(side));}
$('studioLayout').onclick=()=>layout(!side);layout(false);
function make(tag,cls,t){const e=document.createElement(tag);if(cls)e.className=cls;e.textContent=t;return e;}
function overview(){
 opener=document.activeElement;
 $('studioOverviewProject').textContent=STUDIO.project+' · '+rooms.length+' workspaces';
 const total=STUDIO.models.length+STUDIO.clips.length+STUDIO.audio.length+STUDIO.sprites.length+STUDIO.levels.length;
 $('studioOverviewSummary').textContent=total+' embedded assets and layouts · Offline project';
 const host=$('studioOverviewRooms');host.replaceChildren();
 for(const [id,name,description,stat,symbol] of rooms){
  const b=make('button','overview-room','');b.type='button';b.append(make('span','overview-icon',symbol));
  const body=make('span','overview-room-body','');body.append(make('strong','',name),make('span','overview-description',description),make('small','overview-stat',stat()));
  b.append(body);b.onclick=()=>{dialog.close();$('tab-'+id).click();window.scrollTo({top:0,behavior:'instant'});};host.append(b);
 }
 dialog.showModal();$('studioOverviewClose').focus();
}
$('studioOverview').onclick=overview;$('studioOverviewClose').onclick=()=>dialog.close();
dialog.addEventListener('close',()=>{if(opener?.isConnected)opener.focus();});
function metrics(clip,frame){
 if(!clip||!clip.frames?.length)return;
 const fps=Number(clip.report?.fps),n=clip.frames.length,spd=clip.report?.telemetry?.tip_speeds_mps?.[frame];
 $('animClipName').textContent=clip.id+' · '+String(clip.report?.motion_style||'action trace').replaceAll('_',' ')+' · '+n+' samples';
 $('animFpsMetric').textContent=Number.isFinite(fps)&&fps>0?fps+' fps':'—';
 $('animDurationMetric').textContent=fps>0?((n-1)/fps).toFixed(2)+' s':'—';
 $('animTimeMetric').textContent=fps>0?(frame/fps).toFixed(2)+' s':'—';
 $('animSpeedMetric').textContent=Number.isFinite(spd)?spd.toFixed(2)+' m/s':'—';
 const faults=(clip.report?.tier1_failures||[]).length,notes=(clip.report?.tier2_advisories||[]).length;
 $('animIssueCount').textContent=faults+' issues · '+notes+' notes';
}
document.addEventListener('gdk-anim-frame',e=>metrics(e.detail.clip,e.detail.frame));
$('animShowAll').onclick=()=>{for(const el of $('animLayers').querySelectorAll('[data-anim-layer]')){el.checked=true;layerVis[el.dataset.animLayer]=true;}drawAnim();};
$('animGrid').addEventListener('change',drawAnim);
$('animFocus').onclick=()=>{focusView=!focusView;$('room-anim').classList.toggle('anim-focus',focusView);$('animFocus').setAttribute('aria-pressed',String(focusView));$('animFocus').textContent=focusView?'Exit focus':'Focus view';};
document.addEventListener('gdk-room-change',e=>{if(e.detail==='anim')metrics(STUDIO.clips[curClipIdx],animFrame);});
metrics(STUDIO.clips[curClipIdx],animFrame);
})();
