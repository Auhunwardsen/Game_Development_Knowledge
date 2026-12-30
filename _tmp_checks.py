import io, re, subprocess, tempfile, pathlib

html = io.open("_b.html", encoding="utf-8").read()
m = re.search(r"<script>(.*)</script>", html, re.S)
t = pathlib.Path(tempfile.mkdtemp()) / "gen.js"
t.write_text(m.group(1), encoding="utf-8")
r = subprocess.run(["node", "--check", str(t)], capture_output=True, text=True)
print("generated script check:", r.returncode, r.stderr[:400])
# verify all new IDs are unique in the whole document
ids = re.findall(r'id="([A-Za-z0-9_]+)"', html)
dupes = sorted({x for x in ids if ids.count(x) > 1})
print("duplicate ids:", dupes)
for k in ["kfEditor", "rigPanel", "wsFocus-anim", "studioOverviewDialog"]:
    print(k, k in ids)
print("has workspace_shell.css:", ".ws-panel-head" in html)
print("has deeplink:", "gdk-deeplink" in html)
