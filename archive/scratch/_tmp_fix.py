import io

p = "tools/studio_ui/animation_workspace.html"
s = io.open(p, encoding="utf-8").read()
start = s.find(
    '      <div class="anim-inspector-divider"></div>\n      <div class="anim-panel-title-row"><h3>Engine export</h3>'
)
end = s.find('  <div class="card anim-timeline-panel">')
print("start", start, "end", end)
print(repr(s[start : start + 80]))
print("---TAIL---")
print(repr(s[end - 200 : end]))
