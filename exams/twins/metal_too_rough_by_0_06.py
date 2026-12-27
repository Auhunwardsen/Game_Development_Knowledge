"""Bare metal 0.06 rougher than the brief in an Unreal pack: just past the limit of 0.05."""
import json,pathlib,shutil
import numpy as np
from PIL import Image
CHECK='ue_pack/orm_packing'
EXPECT='caught'
WHY='Metal that is a little too rough looks like gray paint, and the picture still looks like a normal ORM map.'
def orm(p):t=next(t for t in json.loads((pathlib.Path(p)/'manifest.json').read_text())['textures'] if t['role']=='orm');f=pathlib.Path(p)/t['file'];return f,np.asarray(Image.open(f).convert('RGB')).copy()
def off(a,b):return float(a[...,1][a[...,2]>230].mean()/255-b['metal_roughness'])
def shift(src,out,x):shutil.copytree(src,out);f,a=orm(out);m=a[...,2]>230;a[m,1]=np.clip(np.round(a[m,1]+x*255),0,255);Image.fromarray(a).save(f)
def make(good,out,brief):shift(good,out,.06)
def fault(path,brief):return abs(off(orm(path)[1],brief))>.05
def repair(bad,out,brief):shift(bad,out,-off(orm(bad)[1],brief))
