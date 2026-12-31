/* Portable source-media container; no compression or network requests. */
const GDKMediaPack = (() => {
  'use strict';
  const M=1048576, MAGIC='GDKPK01\n', MAX_FILES=100, MAX_FILE=100*M, MAX_TOTAL=250*M, MAX_HEADER=M;
  const enc=new TextEncoder(), dec=new TextDecoder('utf-8',{fatal:true});
  const fail=m=>{throw new Error(m);};
  const safeName=n=>typeof n==='string'&&n.length>0&&n.length<=255&&!/[\\/\x00-\x1f\x7f]/.test(n)&&n!=='.'&&n!=='..';
  const short=(s,n)=>typeof s==='string'&&s.length<=n;
  async function hash(blob){
    if(!globalThis.crypto?.subtle)fail('SHA-256 unavailable; open Studio in a secure browser context.');
    return Array.from(new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256',await blob.arrayBuffer())),x=>x.toString(16).padStart(2,'0')).join('');
  }
  function check(h){
    if(!h||h.schema!=='gdk-media-pack/1'||!Array.isArray(h.files)||h.files.length>MAX_FILES)fail('Invalid media pack manifest.');
    if(h.workspace!==null&&(typeof h.workspace!=='object'||Array.isArray(h.workspace)||!h.workspace))fail('Invalid workspace metadata.');
    if(enc.encode(JSON.stringify(h.workspace)).length>512*1024)fail('Workspace metadata exceeds 512 KiB.');
    let total=0;const ids=new Set();
    for(const f of h.files){
      if(!f||!safeName(f.name)||!Number.isSafeInteger(f.size)||f.size<1||f.size>MAX_FILE||!Number.isSafeInteger(f.lastModified)||f.lastModified<0||!short(f.type,255)||!short(f.registryId,128)||!f.registryId||ids.has(f.registryId)||!short(f.source,4096)||!short(f.license,4096)||!(/^[a-f0-9]{64}$/).test(f.sha256))fail('Invalid or duplicate media entry.');
      ids.add(f.registryId);total+=f.size;
      if(total>MAX_TOTAL)fail('Media exceeds 250 MiB.');
    }
    return total;
  }
  async function pack(records,workspace=null,progress=()=>{}){
    if(!Array.isArray(records)||records.length>MAX_FILES)fail('Too many media files.');
    const snapshots=records.map(r=>({blob:r.file,name:r.file.name,size:r.file.size,lastModified:r.file.lastModified,type:r.file.type,registryId:r.registryId,source:r.source,license:r.license,sha256:'0'.repeat(64)}));
    const h={schema:'gdk-media-pack/1',workspace,files:snapshots.map(({blob,...f})=>f)};
    check(h);
    for(let i=0;i<snapshots.length;i++){progress(i,snapshots.length);h.files[i].sha256=await hash(snapshots[i].blob);}
    const header=enc.encode(JSON.stringify(h));if(header.length>MAX_HEADER)fail('Manifest too large.');
    const prefix=new Uint8Array(12);prefix.set(enc.encode(MAGIC));new DataView(prefix.buffer).setUint32(8,header.length,true);
    return new Blob([prefix,header,...snapshots.map(x=>x.blob)],{type:'application/octet-stream'});
  }
  async function unpack(blob,progress=()=>{}){
    if(blob.size<12||blob.size>MAX_TOTAL+MAX_HEADER+12)fail('Invalid package size.');
    const prefix=await blob.slice(0,12).arrayBuffer();
    if(dec.decode(prefix.slice(0,8))!==MAGIC)fail('Not a GDK media pack.');
    const len=new DataView(prefix).getUint32(8,true);if(!len||len>MAX_HEADER||12+len>blob.size)fail('Invalid manifest size.');
    const h=JSON.parse(dec.decode(await blob.slice(12,12+len).arrayBuffer()));
    const total=check(h);if(12+len+total!==blob.size)fail('Incomplete or trailing media data.');
    let offset=12+len;const records=[];
    for(let i=0;i<h.files.length;i++){const f=h.files[i];progress(i,h.files.length);const bytes=blob.slice(offset,offset+f.size);offset+=f.size;
      if(await hash(bytes)!==f.sha256)fail('SHA-256 mismatch: '+f.name);
      records.push({...f,file:new File([bytes],f.name,{type:f.type,lastModified:f.lastModified})});
    }
    return {records,workspace:h.workspace};
  }
  return {pack,unpack,hash,check};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=GDKMediaPack;
