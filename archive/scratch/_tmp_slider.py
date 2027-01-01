import io

p = "tools/studio_ui/workspace_shell.css"
s = io.open(p, encoding="utf-8").read()
old = ".room .ws-inspector label.ws-slider{"
new = ".room .ws-inspector label.ws-slider,.room .ws-inspector label.slider{"
assert old in s
s = s.replace(old, new)
old2 = ".room .ws-inspector label.ws-slider input{"
new2 = (
    ".room .ws-inspector label.ws-slider input,.room .ws-inspector label.slider input{"
)
assert old2 in s
s = s.replace(old2, new2)
old3 = ".room .ws-inspector label.ws-slider span{"
new3 = ".room .ws-inspector label.ws-slider span,.room .ws-inspector label.slider span{"
assert old3 in s
s = s.replace(old3, new3)
io.open(p, "w", encoding="utf-8").write(s)
print("slider selectors fixed")
