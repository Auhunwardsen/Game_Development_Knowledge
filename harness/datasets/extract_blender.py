"""List Blender's own property and operator descriptions with exact defaults. Usage: BPY_PYTHON extract_blender.py OUT.jsonl"""
import bpy,json,sys
o=[]
for n in sorted(dir(bpy.types)):
 c=getattr(bpy.types,n,None);r=getattr(c,'bl_rna',None)
 if r is None or '_OT_' in n or '_PT_' in n or '_MT_' in n or '_UL_' in n or '_HT_' in n:continue
 b={p.identifier for p in r.base.properties} if r.base else set()
 for p in r.properties:
  if p.identifier in b or p.identifier=='rna_type' or not p.description:continue
  d=None
  try:
   if p.type in ('BOOLEAN','INT','FLOAT','ENUM') and not getattr(p,'is_array',False) and not getattr(p,'is_enum_flag',False) and not p.is_readonly:d=p.default
  except Exception:pass
  o.append(dict(owner=n,name=p.identifier,label=p.name,text=p.description,type=p.type.lower(),default=round(d,6) if isinstance(d,float) else d))
for m in sorted(dir(bpy.ops)):
 for f in sorted(dir(getattr(bpy.ops,m))):
  try:r=getattr(getattr(bpy.ops,m),f).get_rna_type()
  except Exception:continue
  if r.description:o.append(dict(owner='bpy.ops.'+m,name=f,label=r.name,text=r.description,type='operator',default=None))
with open(sys.argv[1],'w') as f:f.write(json.dumps(dict(version=bpy.app.version_string))+'\n'+''.join(json.dumps(x)+'\n' for x in o))
print(len(o))
