"""Take the head and hair out of a built archer scene: python3 head_kit.py ARCHER.gdk_creator.json writes headkit.json for heads.js."""
import json,sys,numpy as np
s=json.load(open(sys.argv[1]))
keep=['Head and Face','Eyeball L','Eyeball R','Lashes L','Lashes R','Ear L','Ear R','Hair Under Layer','Hair Combed']
B={b['id']:b for b in s['bones']}
def w(b): return np.array(B[b]['rest'])+(w(B[b]['parent']) if B[b]['parent'] else 0)
H=w('head'); out=[]
for o in s['objects']:
    if o['name'] in keep:
        q=json.loads(json.dumps(o)); q['bakedMesh']['pos']=(np.array(o['bakedMesh']['pos']).reshape(-1,3)+w(o['bone'])-H).round(5).ravel().tolist(); q.pop('skin',None); out.append(q)
json.dump(dict(parts=out,textures=s['textures']),open('headkit.json','w'))
