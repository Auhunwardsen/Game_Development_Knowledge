import io

p = "tools/studio_ui/keyframe_core.js"
s = io.open(p, encoding="utf-8").read()
old = """ const all=keyMap(out);\r
 for(const t of TRACKS){\r
  if(!(t.id in all))continue;\r
  const ks=keys(out,t.id);\r
  for(let f=0;f<out.frames.length;f++){\r
   const v=linear(out,t.id,f);\r
   if(v!==null)t.set(out.frames[f],v);\r
  }\r
 }\r
"""
new = """ const all=keyMap(out);\r
 /* Authored keys can introduce a track the capture never measured. Create the 2D\r
    array on the bake copy so the authored ramp shows; the source clip is untouched. */\r
 for(const t of TRACKS){\r
  if(!(t.id in all))continue;\r
  const field=t.id.replace(/_(x|y)$/,'');\r
  const axis=t.id.slice(-1)==='x'?0:1;\r
  for(const f of out.frames){\r
   if(!Array.isArray(f[field]))f[field]=[0,0];\r
   if(!Number.isFinite(f[field][axis]))f[field][axis]=0;\r
  }\r
 }\r
 for(const t of TRACKS){\r
  if(!(t.id in all))continue;\r
  const ks=keys(out,t.id);\r
  for(let f=0;f<out.frames.length;f++){\r
   const v=linear(out,t.id,f);\r
   if(v!==null)t.set(out.frames[f],v);\r
  }\r
 }\r
"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("patched")
