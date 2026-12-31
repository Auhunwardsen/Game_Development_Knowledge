import io

p = "tools/studio_ui/workspace_shell.css"
s = io.open(p, encoding="utf-8").read()
old = """.ws-view-stage canvas {
  width: 100%;
  height: clamp(300px, 42vh, 550px) !important;
  margin: 0 !important;
  object-fit: contain;
  background: #101722;
  border: 0;
  border-radius: 0;
  display: block;
}"""
new = """.ws-view-stage canvas {
  width: 100%;
  height: auto !important;
  max-height: clamp(300px, 46vh, 560px);
  aspect-ratio: 16 / 9;
  margin: 0 !important;
  object-fit: contain;
  background: #101722;
  border: 0;
  border-radius: 0;
  display: block;
}"""
assert old in s, "canvas rule not found"
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8").write(s)
print("canvas rule fixed")
