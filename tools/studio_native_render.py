#!/usr/bin/env python3
"""Opt-in headless native PBR material preview; low-power CPU settings by default."""
import argparse,json,pathlib,shutil,sys,tempfile,os
from PIL import Image
import studio_delivery as D
import studio_preflight as P
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'exams'));import app_guard

def render(source,output,size=384):
    source=P.bounded(source).resolve();output=pathlib.Path(output).resolve()
    if source.suffix.lower()!='.glb' or output.suffix.lower()!='.png' or output.exists() or not 128<=size<=768:raise ValueError('Choose existing GLB and new PNG, 128–768 pixels')
    report=P.inspect(source)
    if report['status']=='FAIL':raise ValueError('GLB preflight rejected input')
    blender=shutil.which('blender')
    if not blender:raise ValueError('Blender executable unavailable')
    output.parent.mkdir(parents=True,exist_ok=True);fd,n=tempfile.mkstemp(dir=output.parent,suffix='.png');os.close(fd);tmp=pathlib.Path(n);tmp.unlink()
    try:
        rc,log=app_guard.run([blender,'--background','--factory-startup','--python-exit-code','1','--python',str(ROOT/'tools/studio_render_job.py'),'--',str(source),str(tmp),str(size)],timeout=180)
        if rc or not tmp.is_file() or 'GDK_NATIVE_PREVIEW_OK' not in log:raise RuntimeError('Native preview failed: '+'\n'.join(log.splitlines()[-8:]))
        with Image.open(tmp) as im:im.load();assert im.size==(size,size)
        if D.digest(source)!=report['sha256']:raise ValueError('Source changed during render')
        os.link(tmp,output);return {'schema':'gdk-native-preview/1','status':'REVIEW','source_sha256':report['sha256'],'output_sha256':D.digest(output),'resolution':[size,size],'engine':'Blender Cycles CPU','samples':8,'threads':2,'unchecked':['visual approval','target engine lighting fidelity']}
    finally:tmp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('output');p.add_argument('--size',type=int,default=384);a=p.parse_args()
    try:print(json.dumps(render(a.source,a.output,a.size),indent=2))
    except (ValueError,RuntimeError,OSError,AssertionError) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':main()
