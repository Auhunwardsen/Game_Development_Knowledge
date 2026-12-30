import io, re

ids = set()
for p in [
    "tools/gdk_studio.py",
    "tools/studio_ui/skeleton.html",
    "tools/studio_ui/motion.html",
    "tools/studio_ui/animation_workspace.html",
    "tools/studio_ui/workspace_shell.js",
    "tools/studio_ui/keyframe_ui.js",
    "tools/studio_ui/rig_export_ui.js",
]:
    s = io.open(p, encoding="utf-8").read()
    for m in re.finditer(r'id=[\'"]([A-Za-z0-9_]+)[\'"]', s):
        ids.add(m.group(1))
print("rig/kf/ws ids:", [i for i in sorted(ids) if i.startswith(("rig", "kf", "ws"))])
print("total ids in files:", len(ids))
