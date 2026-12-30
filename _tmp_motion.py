import io

p = "tools/studio_ui/motion.html"
s = io.open(p, encoding="utf-8").read()
old = '<aside class="card ws-outliner"><h2>Clip details</h2>'
assert s.count(old) == 1
s = s.replace(old, '<aside class="card ws-inspector"><h2>Clip details</h2>')
# keep the timeline row visual but move the transport into a ws-transport bar
old2 = '<div class="row motion-timeline">'
assert s.count(old2) == 1
s = s.replace(old2, '<div class="row motion-timeline ws-transport">')
io.open(p, "w", encoding="utf-8").write(s)
print("motion patched")
