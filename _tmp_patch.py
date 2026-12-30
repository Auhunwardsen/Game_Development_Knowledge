import io

p = "tools/studio_ui/skeleton_ui.js"
s = io.open(p, encoding="utf-8").read()
old = "+' frames \u00b7 '+report.status;renderIssues();render();fields();}"
new = "+' frames \u00b7 '+report.status;expose();renderIssues();render();fields();}"
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8").write(s)
print("patched")
