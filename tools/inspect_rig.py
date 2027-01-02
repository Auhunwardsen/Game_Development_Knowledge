#!/usr/bin/env python3
"""Read the skeleton and skin of a .glb and list what to clean up. Reads only; changes nothing.
Usage: inspect_rig.py FILE.glb [--max-influences 4] [--json]
FAIL breaks deformation in an engine. WARN needs a look by eye. Exit code 1 on any FAIL."""
import argparse,json,pathlib,re,sys
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'exams'))
import glb

GENERIC=re.compile(r'(?i)^(bone|joint|node)?[_. -]*\d*$')
def side(name):
 """('L' or 'R', name without the side), or (None, name). Reads arm_L, L_arm, arm.l, LeftArm and mixamorig:LeftArm."""
 for s,pat in (('L',r'(?:^|(?<=[_. :-]))[lL](?=$|[_. -])|Left|(?<![a-z])left'),('R',r'(?:^|(?<=[_. :-]))[rR](?=$|[_. -])|Right|(?<![a-z])right')):
  m=re.search(pat,name)
  if m:return s,name[:m.start()]+'*'+name[m.end():]
 return None,name
def short(names,n=6):names=list(names);return ', '.join(names[:n])+(f' and {len(names)-n} more' if len(names)>n else '')

def inspect(path,limit=4):
 """(facts, findings); a finding is (status, check, text)."""
 g=glb.Glb(path);out=[];add=lambda s,c,t:out.append((s,c,t));skins=g.j.get('skins',[])
 if not skins:return {'joints':0},[('FAIL','skin','no skin: the mesh is not bound to a skeleton')]
 joints=list(dict.fromkeys(j for k in skins for j in k['joints']));J=set(joints);name=lambda i:g.nodes[i].get('name',f'node {i}')
 def up(i): # nearest joint above, so plain nodes between joints do not count as roots
  i=g.parent.get(i)
  while i is not None and i not in J:i=g.parent.get(i)
  return i
 parent={i:up(i) for i in joints};kids={i:[c for c in joints if parent[c]==i] for i in joints};roots=[i for i in joints if parent[i] is None]
 if len(roots)>1:add('WARN','one_root',f'{len(roots)} root joints: {short(map(name,roots))}')
 bad=[name(i) for i in joints if GENERIC.match(name(i))]
 if bad:add('WARN','names',f'{len(bad)} joints without a meaningful name: {short(bad)}')
 rest=g.world();scaled=[name(i) for i in joints if np.abs(g.trs(i)[2]-1).max()>.001]
 if scaled:add('WARN','scale',f'{len(scaled)} joints not at scale 1: {short(scaled)}')
 length={i:float(np.linalg.norm(rest[i][:3,3]-rest[parent[i]][:3,3])) for i in joints if parent[i] is not None}
 sides={};[sides.setdefault(k,{}).update({s:i}) for i in joints for s,k in [side(name(i))] if s]
 alone=[name(i) for d in sides.values() if len(d)==1 for i in d.values()]
 if alone:add('WARN','pairs',f'{len(alone)} joints without a partner on the other side: {short(alone)}')
 odd=[name(d['L']) for d in sides.values() if len(d)==2 and all(i in length for i in d.values()) and abs(length[d['L']]-length[d['R']])>.02*max(length[d['L']],length[d['R']],1e-6)]
 if odd:add('WARN','symmetry',f'{len(odd)} pairs differ over 2% in length: {short(odd)}')
 twist=[name(i) for i in joints if re.search(r'(?i)twist|roll',name(i))]
 if not twist and any(re.search(r'(?i)fore_?arm|lower_?arm|radius|elbow',name(i)) for i in joints):add('WARN','twist','no joint named twist or roll: test the forearm at full twist for a pinch')
 used=set();most=0;loose=off=over=points=0
 for node in g.nodes:
  if 'skin' not in node or 'mesh' not in node:continue
  ids=np.array(skins[node['skin']]['joints'])
  for p in g.j['meshes'][node['mesh']]['primitives']:
   a=p['attributes'];n=0;W=[];I=[]
   while f'JOINTS_{n}' in a:I.append(g.acc(a[f'JOINTS_{n}']).astype(int));W.append(g.acc(a[f'WEIGHTS_{n}']).astype(float));n+=1
   if not W:loose+=g.j['accessors'][a['POSITION']]['count'];points+=g.j['accessors'][a['POSITION']]['count'];continue
   W=np.concatenate(W,1);I=np.concatenate(I,1);on=W>1e-4;t=W.sum(1);points+=len(W);c=on.sum(1);most=max(most,int(c.max(initial=0)))
   over+=int((c>limit).sum());loose+=int((t<1e-4).sum());off+=int(((t>=1e-4)&(np.abs(t-1)>.01)).sum());used|=set(ids[I[on]].tolist())
 if loose:add('FAIL','unweighted',f'{loose} of {points} points follow no joint')
 if off:add('FAIL','weight_sum',f'{off} of {points} points have weights that do not add to 1')
 if over:add('FAIL','influences',f'{over} points use more than {limit} joints, up to {most}')
 idle=[name(i) for i in joints if i not in used and kids[i] and i not in roots]
 if idle:add('WARN','idle',f'{len(idle)} inner joints move no points: {short(idle)}')
 body=set() # root down to the first fork (the pelvis) may travel; below it a bone keeps its length
 for i in roots:
  while True:
   body.add(i)
   if len(kids[i])!=1:break
   i=kids[i][0]
 clips=[]
 for a in g.j.get('animations',[]):
  clips.append(a.get('name','unnamed'));moved=[]
  for c in a['channels']:
   i=c['target'].get('node')
   if i not in length or i in body or c['target']['path']!='translation':continue
   m=a['samplers'][c['sampler']];v=g.acc(m['output']).astype(float);v=v[1::3] if m.get('interpolation')=='CUBICSPLINE' else v;r=np.linalg.norm(g.trs(i)[0])
   if r>1e-5 and np.abs(np.linalg.norm(v,axis=1)-r).max()>.01*r:moved.append(name(i))
  if moved:add('WARN','stretch',f'clip {clips[-1]}: {len(moved)} bones change length over 1%, fine only for parts meant to slide: {short(moved)}')
 return {'joints':len(joints),'roots':[name(i) for i in roots],'twist_helpers':twist,'most_influences':most,'points':points,'clips':clips},out

def main(argv=None):
 a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);a.add_argument('file');a.add_argument('--max-influences',type=int,default=4);a.add_argument('--json',action='store_true');o=a.parse_args(argv)
 facts,found=inspect(o.file,o.max_influences);bad=any(s=='FAIL' for s,_,_ in found)
 if o.json:print(json.dumps({'facts':facts,'findings':[dict(zip(('status','check','text'),f)) for f in found]},indent=1))
 else:
  print(f"{facts['joints']} joints, {len(facts.get('twist_helpers',[]))} twist helpers, up to {facts.get('most_influences',0)} joints per point, {len(facts.get('clips',[]))} clips")
  print('\n'.join(f'{s} {c}: {t}' for s,c,t in found) or 'PASS nothing to clean up')
 return int(bad)
if __name__=='__main__':sys.exit(main())
