/* Shell-only navigation; delegates to the original router and never changes room data. */
(()=>{
'use strict';
const $=id=>document.getElementById(id);
const tabs=[...document.querySelectorAll('.tabs .tab')];
const actions=[$('studioWorkspace'),$('studioProduction')];
const dialog=$('studioQuickDialog'),search=$('studioQuickSearch'),results=$('studioQuickResults');
const aliases={exchange:'asset import export marketplace sources',designer:'gui interface ui layout design',motion:'video capture skeletal alignment compliance joints',anim:'animation clip timing hitbox layers',model:'3d model mesh parts material',audio:'sound audio mix sfx',sprite:'sprite palette texture 2d',lighting:'lighting vfx effects shader',level:'level arena world scene',narrative:'story narrative bible plot tree campaign dialogue choice quest'};
let matches=[],active=0,opener=null;
function label(t){return t.textContent.trim().replace(/^\d+\.\s*/,'');}
function sync(){const t=tabs.find(x=>x.classList.contains('active'));if(t)$('studioCurrentRoom').textContent=label(t);}
function select(n){if(!matches.length)return;active=(n+matches.length)%matches.length;[...results.children].forEach((b,i)=>b.classList.toggle('selected',i===active));}
function filter(){const q=search.value.trim().toLowerCase();matches=[...tabs,...actions].filter(t=>(label(t)+' '+(aliases[t.id.slice(4)]||t.title||'')).toLowerCase().includes(q));results.replaceChildren();for(const [i,t] of matches.entries()){const b=document.createElement('button');b.type='button';b.textContent=label(t);b.addEventListener('click',()=>navigate(t));b.addEventListener('focus',()=>select(i));results.append(b);} $('studioQuickEmpty').hidden=matches.length!==0;select(0);}
function open(){if(dialog.open)return;opener=document.activeElement;search.value='';filter();dialog.showModal();search.focus();}
function navigate(t){dialog.close();t.click();$('studioQuickOpen').focus();if(tabs.includes(t))window.scrollTo({top:0,behavior:'instant'});}
$('studioQuickOpen').addEventListener('click',open);
$('studioQuickClose').addEventListener('click',()=>dialog.close());
dialog.addEventListener('close',()=>{if(opener?.isConnected&&!opener.closest('[hidden]')&&!(document.body.classList.contains('studio-nav-hidden')&&opener.closest('#studioNavigation')))opener.focus();else $('studioQuickOpen').focus();});
search.addEventListener('input',filter);
dialog.addEventListener('keydown',e=>{if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();select(active+(e.key==='ArrowDown'?1:-1));results.children[active]?.scrollIntoView({block:'nearest'});}else if(e.key==='Enter'&&document.activeElement===search&&matches.length){e.preventDefault();navigate(matches[active]);}});
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();open();}});
const media=window.matchMedia('(max-width:760px)');
function setNav(show){document.body.classList.toggle('studio-nav-hidden',!show);$('studioNavToggle').setAttribute('aria-expanded',String(show));}
setNav(!media.matches);media.addEventListener('change',e=>setNav(!e.matches));
$('studioNavToggle').addEventListener('click',()=>setNav(document.body.classList.contains('studio-nav-hidden')));
$('studioDensity').addEventListener('click',()=>{const on=document.body.classList.toggle('studio-compact');$('studioDensity').setAttribute('aria-pressed',String(on));$('studioDensity').textContent=on?'Comfortable':'Compact';});
document.addEventListener('gdk-room-change',()=>{sync();if(media.matches){setNav(false);if(document.activeElement?.closest('#studioNavigation'))$('studioNavToggle').focus();}});
sync();
})();
