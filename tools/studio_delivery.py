#!/usr/bin/env python3
"""V10–12: bounded offline conversions, byte checks and auditable output. No in-place changes."""
import argparse, base64, hashlib, json, os, pathlib, shutil, struct, subprocess, tempfile, wave
from PIL import Image
P=pathlib.Path
MAX=128*1024*1024
IMAGES={'.png':'PNG','.jpg':'JPEG','.jpeg':'JPEG','.webp':'WEBP','.tga':'TGA','.bmp':'BMP'}
AUDIO={'.wav','.flac','.ogg','.mp3'}
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def glb_unpack(raw):
    if len(raw)<20 or struct.unpack_from('<4sII',raw)!=(b'glTF',2,len(raw)):raise ValueError('Invalid GLB header')
    i=12;chunks=[]
    while i<len(raw):
        if i+8>len(raw):raise ValueError('Truncated chunk')
        n,t=struct.unpack_from('<I4s',raw,i);i+=8
        if n%4 or i+n>len(raw):raise ValueError('Invalid chunk length')
        chunks.append((t,raw[i:i+n]));i+=n
    if not chunks or chunks[0][0]!=b'JSON' or len(chunks)>2 or len(chunks)==2 and chunks[1][0]!=b'BIN\0':raise ValueError('Unsupported GLB chunks')
    j=json.loads(chunks[0][1]);bs=j.get('buffers',[])
    if j.get('asset',{}).get('version')!='2.0' or len(bs)!=1 or bs[0].get('uri') is not None or len(chunks)!=2:raise ValueError('Only self-contained single-buffer GLB supported')
    n=bs[0].get('byteLength');b=chunks[1][1]
    if not isinstance(n,int) or n<0 or not n<=len(b)<=n+3:raise ValueError('Invalid buffer length')
    for x in j.get('images',[]):
        if 'uri' in x and not x['uri'].startswith('data:'):raise ValueError('External image dependency')
    bs[0]['uri']='data:application/octet-stream;base64,'+base64.b64encode(b[:n]).decode();return j

def glb_pack(j):
    if j.get('asset',{}).get('version')!='2.0' or len(j.get('buffers',[]))!=1:raise ValueError('Only self-contained single-buffer glTF 2 supported')
    b=j['buffers'][0];uri=b.pop('uri','');prefix='data:application/octet-stream;base64,'
    if not uri.startswith(prefix):raise ValueError('External or unsupported buffer URI')
    data=base64.b64decode(uri[len(prefix):],validate=True)
    if b.get('byteLength')!=len(data):raise ValueError('Buffer byte length mismatch')
    for x in j.get('images',[]):
        if 'uri' in x and not x['uri'].startswith('data:'):raise ValueError('External image dependency')
    raw=json.dumps(j,separators=(',',':'),allow_nan=False).encode();raw+=b' '*(-len(raw)%4);data+=b'\0'*(-len(data)%4)
    return struct.pack('<4sII',b'glTF',2,28+len(raw)+len(data))+struct.pack('<I4s',len(raw),b'JSON')+raw+struct.pack('<I4s',len(data),b'BIN\0')+data

def audio_probe(path):
    out=subprocess.run(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=sample_rate,channels:format=duration','-of','json',str(path)],capture_output=True,text=True,timeout=30,check=True)
    j=json.loads(out.stdout);s=j['streams'][0];return {'duration_s':float(j['format']['duration']),'sample_rate':int(s['sample_rate']),'channels':int(s['channels'])}

def convert(source,target):
    source=P(source);target=P(target)
    if not source.is_file() or source.stat().st_size<=0 or source.stat().st_size>MAX:raise ValueError('Input missing, empty or larger than 128 MiB')
    if target.exists() or target.is_symlink() or target.resolve()==source.resolve():raise ValueError('Output exists; choose a new filename')
    a,b=source.suffix.lower(),target.suffix.lower();target.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(dir=target.parent,suffix=b);os.close(fd);tmp=P(name);before=digest(source)
    try:
        if a in IMAGES and b in IMAGES:
            with Image.open(source) as im:
                if im.width*im.height>16_777_216 or getattr(im,'n_frames',1)!=1:raise ValueError('Image too large or animated; single image only')
                size=im.size;mode=im.mode
                if b in ('.jpg','.jpeg') and ('A' in mode or 'transparency' in im.info):raise ValueError('JPEG would lose transparency; choose PNG/WebP')
                im.convert('RGB' if b in ('.jpg','.jpeg') else 'RGBA' if 'A' in mode or 'transparency' in im.info else 'RGB').save(tmp,format=IMAGES[b])
            with Image.open(tmp) as im:im.load();assert im.size==size;metrics={'width':im.width,'height':im.height,'mode':im.mode}
        elif a in AUDIO and b in AUDIO:
            if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):raise ValueError('FFmpeg/ffprobe unavailable')
            old=audio_probe(source)
            if not 0<old['duration_s']<=180:raise ValueError('Audio duration exceeds 180 seconds')
            codec={'.wav':'pcm_s16le','.flac':'flac','.ogg':'libvorbis','.mp3':'libmp3lame'}[b]
            subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(source),'-vn','-map','0:a:0','-c:a',codec,'-ar','48000','-ac',str(min(old['channels'],2)),str(tmp)],capture_output=True,timeout=90,check=True)
            metrics=audio_probe(tmp)
            if abs(metrics['duration_s']-old['duration_s'])>.1 or metrics['sample_rate']!=48000:raise ValueError('Audio duration/rate mismatch')
        elif (a,b)==('.glb','.gltf'):
            j=glb_unpack(source.read_bytes());tmp.write_text(json.dumps(j,separators=(',',':')));metrics={'nodes':len(j.get('nodes',[])),'animations':len(j.get('animations',[]))};glb_pack(json.loads(tmp.read_text()))
        elif (a,b)==('.gltf','.glb'):
            tmp.write_bytes(glb_pack(json.loads(source.read_text())));j=glb_unpack(tmp.read_bytes());metrics={'nodes':len(j.get('nodes',[])),'animations':len(j.get('animations',[]))}
        else:raise ValueError('Unsupported conversion pair; use native Blender/engine importer')
        if digest(source)!=before or not 0<tmp.stat().st_size<=MAX:raise ValueError('Source changed or output too large')
        result={'schema':'gdk-conversion-evidence/1','status':'REVIEW','source':source.name,'source_sha256':before,'output':target.name,'output_sha256':digest(tmp),'metrics':metrics,'checks':['output reread','source unchanged'],'unchecked':['rights','visual/audio fidelity','native engine import','human approval'],'training_approved':False}
        os.link(tmp,target);return result
    finally:tmp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('output');a=p.parse_args()
    try:print(json.dumps(convert(a.source,a.output),indent=2))
    except (ValueError,OSError,KeyError,IndexError,AssertionError,subprocess.SubprocessError) as e:p.exit(2,f'REJECT: {e}\n')
if __name__=='__main__':main()
