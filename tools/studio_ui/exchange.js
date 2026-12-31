(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const files = [];
  let selected = null, previewURL = null, nextId = 0;
  const catalog = STUDIO.catalog;
  const groups = {
    'Model': 'glb gltf fbx obj blend stl dae usd usda usdc usdz ply',
    'Raster image': 'png jpg jpeg webp bmp gif avif',
    'Texture / lighting': 'tga tif tiff exr hdr dds ktx ktx2',
    'Animation': 'bvh anim',
    'Audio': 'wav ogg mp3 flac aac m4a opus',
    'Video': 'mp4 webm mov',
    'Font / icon': 'ttf otf woff woff2 svg',
    'Data / shader': 'json csv txt yaml yml glsl hlsl gdshader material mtl bin xml tmx tsx ldtk'
  };
  const ext = name => name.split('.').pop().toLowerCase();
  const category = name => Object.keys(groups).find(k => groups[k].split(' ').includes(ext(name)));
  const size = n => n >= 1048576 ? (n/1048576).toFixed(1)+' MB' : (n/1024).toFixed(1)+' KB';
  function el(tag, text, cls) {
    const node = document.createElement(tag);
    if(text !== undefined) node.textContent = text;
    if(cls) node.className = cls;
    return node;
  }
  function link(text, url) {
    const a = el('a',text);
    a.href = url; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a;
  }
  function renderCatalog() {
    const q = $('exSearch').value.trim().toLowerCase(), c = $('exCategory').value;
    const result = catalog.filter(a => (!c || a.category===c) && Object.values(a).join(' ').toLowerCase().includes(q));
    $('exCatalog').replaceChildren();
    for(const a of result) {
      const node = el('article',undefined,'source-card');
      node.append(el('span',a.category,'pill'),el('h3',a.name),el('small',a.provider+' · '+a.license),el('p',a.description),el('small',a.formats));
      const row = el('div',undefined,'row'); row.append(link('View source',a.url),link('License',a.rights)); node.append(row); $('exCatalog').append(node);
    }
    if (!result.length) $('exCatalog').append(el('p','No matching resources.'));
  }
  for(const c of [...new Set(catalog.map(a=>a.category))].sort()) $('exCategory').add(new Option(c,c));
  $('exSources').textContent=catalog.length;
  $('exSearch').oninput=renderCatalog; $('exCategory').onchange=renderCatalog;
  renderCatalog();
  function status(msg){$('exStatus').textContent=msg;}
  function download(blob,name) {
    const url=URL.createObjectURL(blob), a=el('a');
    a.href=url;a.download=name; document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  function handoff(f) {
    const e=ext(f.name), flags={glb:'--glb',fbx:'--glb',obj:'--glb',blend:'--glb',wav:'--audio',png:'--sprite'};
    if(e==='json') return 'Use --clip or --level only for matching GDK JSON schema.';
    return flags[e] ? 'git gdk studio '+flags[e]+' "PATH/TO/ASSET.'+e+'"' : 'External editor / engine handoff; original file only.';
  }
  function renderFiles() {
    $('exCount').textContent=files.length;
    $('exSize').textContent=size(files.reduce((n,r)=>n+r.file.size,0));
    $('exFiles').replaceChildren();
    for(const r of files) {
      const b=el('button',r.file.name+' · '+size(r.file.size));
      b.setAttribute('aria-pressed',String(selected===r));b.onclick=()=>inspect(r);$('exFiles').append(b);
    }
  }
  function inspect(r) {
    if(previewURL) URL.revokeObjectURL(previewURL);
    previewURL=null; selected=r; $('exPreview').replaceChildren(); $('exInspector').hidden=!r;
    document.dispatchEvent(new CustomEvent('gdk-asset-selected',{detail:{file:r&&r.file?r.file.name:''}}));
    renderFiles();if(!r)return;
    const f=r.file, c=category(f.name), e=ext(f.name);
    $('exName').textContent=f.name;
    $('exMeta').textContent=c+' · '+e.toUpperCase()+' · '+size(f.size)+' · Not engine validated';
    $('exSource').value=r.source;$('exLicense').value=r.license;$('exHandoff').value=handoff(f);
    $('exConvert').hidden=c!=='Raster image';
    $('exAudioConvert').hidden=c!=='Audio';
    if(['Raster image','Audio','Video'].includes(c)){
      previewURL=URL.createObjectURL(f);
      const media=el(c==='Raster image'?'img':c.toLowerCase());
      if(c==='Raster image'){media.alt='Preview of '+f.name;media.onload=()=>{if(selected===r)$('exMeta').textContent+= ' · '+media.naturalWidth+' × '+media.naturalHeight;};}
      else {media.controls=true;media.preload='metadata';}
      media.onerror=()=>{if(selected===r)status('Browser cannot decode this file. Original export remains available.');};
      media.src=previewURL;$('exPreview').append(media);
    }else $('exPreview').append(el('span',e.toUpperCase()+' file · metadata only'));
  }
  function notifyRefs(){const group={Model:'model','Raster image':'image','Texture / lighting':'image',Animation:'animation',Audio:'audio',Video:'video'};document.dispatchEvent(new CustomEvent('gdk-exchange-assets',{detail:files.map(r=>({id:'exchange:'+r.registryId,name:r.file.name.slice(0,240),type:group[category(r.file.name)]||'data',bytes:r.file.size,sha256:r.sha256||null,source:r.source,license:r.license,deps:[],origin:'exchange'}))}));}
  function registryId(f){let k=14695981039346656037n;for(const c of f.name+'|'+f.size+'|'+f.lastModified){k=BigInt.asUintN(64,(k^BigInt(c.codePointAt(0)))*1099511628211n);}return k.toString(16);}
  let packBusy=false, recoveredWorkspace=null;
  function importFiles(list) {
    if(packBusy){status("Media package operation in progress.");return;}
    let count=0,rejected=0;
    for(const file of list) {
      if(!category(file.name)||!file.size||file.size>100*1048576||files.length>=100||files.reduce((s,r)=>s+r.file.size,0)+file.size>250*1048576){rejected++;continue;}
      const rid=registryId(file);if(files.some(r=>r.registryId===rid)){rejected++;continue;}
      files.push({id:++nextId,registryId:rid,file,source:'',license:'Unreviewed'});count++;
    }
    if(count)inspect(files[files.length-1]); else renderFiles();
    if(count)notifyRefs();
    status(count+' imported; '+rejected+' rejected (unsupported, empty, or session limit).');
  }
  $('exFile').onchange=e=>{importFiles(e.target.files);e.target.value='';};
  const drop=$('exDrop');
  drop.ondragover=e=>{e.preventDefault();drop.classList.add('drag');};
  drop.ondragleave=()=>drop.classList.remove('drag');
  drop.ondrop=e=>{e.preventDefault();drop.classList.remove('drag');importFiles(e.dataTransfer.files);};
  $('exSource').oninput=e=>{if(selected)selected.source=e.target.value;};
  $('exLicense').oninput=e=>{if(selected)selected.license=e.target.value;};
  for(const [id,field] of [['exSource','source'],['exLicense','license']])$(id).addEventListener('change',()=>{if(selected){notifyRefs();document.dispatchEvent(new CustomEvent('gdk-exchange-provenance',{detail:{id:'exchange:'+selected.registryId,field,value:selected[field]}}));}});
  $('exOriginal').onclick=()=>{if(selected)download(selected.file,selected.file.name);};
  $('exRemove').onclick=()=>{if(!selected||packBusy)return;files.splice(files.indexOf(selected),1);inspect(files[0]||null);notifyRefs();status('Asset removed from this session.');};
  $('exExport').onclick=async()=>{
    const snapshot=files.slice(), entries=[];
    try {
      for(const r of snapshot){
        let sha256=null;
        if(globalThis.crypto && crypto.subtle) sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await r.file.arrayBuffer())),x=>x.toString(16).padStart(2,'0')).join('');
        r.sha256=sha256;
        entries.push({name:r.file.name,category:category(r.file.name),bytes:r.file.size,sha256,source:r.source,license:r.license,training_approved:false});
      }
      download(new Blob([JSON.stringify({schema:'gdk-exchange-inventory/1',assets:entries},null,2)],{type:'application/json'}),'gdk_asset_inventory.json');
      notifyRefs();status('Inventory exported (metadata only).');
    }catch(e){status('Inventory export failed: '+e.message);}
  };

  function packLock(on){packBusy=on;$('exPackSave').disabled=on;$('exPackOpen').disabled=on;$('exRemove').disabled=on;}
  const packProgress=(i,n)=>status('Verifying media '+(i+1)+' / '+n+'…');
  $('exPackSave').onclick=async()=>{
    if(packBusy)return;packLock(true);
    try{
      const detail={snapshot:null};document.dispatchEvent(new CustomEvent('gdk-pack-workspace-request',{detail}));
      if(detail.error)throw Error(detail.error);
      const blob=await GDKMediaPack.pack(files,detail.snapshot,packProgress);
      download(blob,'gdk_source_media.gdkpack');status('Media backup exported with SHA-256 checks.');
    }catch(e){status('Backup failed: '+e.message);}finally{packLock(false);}
  };
  $('exPackOpen').onchange=async e=>{
    const blob=e.target.files[0];e.target.value='';if(!blob||packBusy)return;packLock(true);
    try{
      const pack=await GDKMediaPack.unpack(blob,packProgress);
      const staged=[], known=new Map(files.map(r=>[r.registryId,r]));
      for(const r of pack.records){
        if(!category(r.name))throw Error('Unsupported file: '+r.name);
        const existing=known.get(r.registryId);
        if(existing){if(await GDKMediaPack.hash(existing.file)!==r.sha256)throw Error('Conflicting asset ID: '+r.name);continue;}
        staged.push(r);known.set(r.registryId,r);
      }
      if(files.length+staged.length>100||[...files,...staged].reduce((n,r)=>n+r.file.size,0)>250*1048576)throw Error('Restore exceeds session limit; export existing assets first.');
      const workspace=pack.workspace===null?null:GDKWorkbench.validate(pack.workspace);
      for(const r of staged)files.push({...r,id:++nextId});
      recoveredWorkspace=workspace;$('exPackWorkspace').hidden=!workspace;
      if(staged.length)inspect(files[files.length-1]);else renderFiles();
      notifyRefs();status(staged.length+' media files restored; '+(pack.records.length-staged.length)+' already present. Workspace metadata available separately if included.');
    }catch(err){status('Restore rejected; existing media unchanged: '+err.message);}finally{packLock(false);}
  };
  $('exPackWorkspace').onclick=()=>{if(recoveredWorkspace)download(new Blob([JSON.stringify(recoveredWorkspace,null,2)],{type:'application/json'}),'gdk_recovered_workspace.json');};
  $('exConvertButton').onclick=async()=>{
    if(!selected||category(selected.file.name)!=='Raster image')return;
    const f=selected.file, format=$('exFormat').value.toLowerCase();
    try {
      const bitmap=await createImageBitmap(f);
      try {
        if(bitmap.width*bitmap.height>16777216)throw new Error('Image exceeds 16 megapixels.');
        const canvas=el('canvas');canvas.width=bitmap.width;canvas.height=bitmap.height;
        const ctx=canvas.getContext('2d');
        if(format==='jpeg'){ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);}
        ctx.drawImage(bitmap,0,0);
        const type='image/'+format, blob=await new Promise(resolve=>canvas.toBlob(resolve,type,0.92));
        if(!blob||blob.type!==type)throw new Error('Selected encoder unavailable.');
        download(blob,f.name.replace(/\.[^.]+$/,'')+'.'+(format==='jpeg'?'jpg':format));status('Converted image exported as '+format.toUpperCase()+'.');
      }finally{bitmap.close();}
    }catch(e){status('Conversion failed: '+e.message);}
  };
  $('exWav').onclick=async()=>{
    if(!selected||category(selected.file.name)!=='Audio')return;
    const f=selected.file;
    let context;
    try{
      context=new AudioContext();
      const src=await context.decodeAudioData(await f.arrayBuffer());
      const frames=Math.ceil(src.duration*48000), channels=Math.min(src.numberOfChannels,2);
      if(frames*channels>48_000_000)throw new Error('Decoded audio exceeds conversion limit.');
      const offline=new OfflineAudioContext(channels,frames,48000);
      const node=offline.createBufferSource();node.buffer=src;node.connect(offline.destination);node.start();
      const rendered=await offline.startRendering();
      const buffer=new ArrayBuffer(44+frames*channels*2), d=new DataView(buffer);
      const ascii=(offset,value)=>{for(let i=0;i<value.length;i++)d.setUint8(offset+i,value.charCodeAt(i));};
      ascii(0,'RIFF');d.setUint32(4,buffer.byteLength-8,true);ascii(8,'WAVE');ascii(12,'fmt ');
      d.setUint32(16,16,true);d.setUint16(20,1,true);d.setUint16(22,channels,true);d.setUint32(24,48000,true);
      d.setUint32(28,48000*channels*2,true);d.setUint16(32,channels*2,true);d.setUint16(34,16,true);ascii(36,'data');d.setUint32(40,buffer.byteLength-44,true);
      const samples=Array.from({length:channels},(_,i)=>rendered.getChannelData(i));
      let offset=44;
      for(let i=0;i<frames;i++)for(let ch=0;ch<channels;ch++){
        const x=Math.max(-1,Math.min(1,samples[ch][i]));d.setInt16(offset,Math.round(x*(x<0?32768:32767)),true);offset+=2;
      }
      download(new Blob([buffer],{type:'audio/wav'}),f.name.replace(/\.[^.]+$/,'')+'_48k.wav');
      status('PCM WAV exported: 48 kHz, 16-bit. Check headroom before engine use.');
    }catch(e){status('Audio conversion failed: '+e.message);}
    finally{if(context)await context.close();}
  };
  renderFiles();
})();
