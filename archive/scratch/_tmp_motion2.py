import io

p = "tools/studio_ui/workspace_shell.css"
s = io.open(p, encoding="utf-8").read()

# Replace the weak motion-room block with an explicit dock: viewport+timeline in the
# stage, clip details in the outliner, skeleton QA and rig editor in the inspector.
old_start = s.find("#room-motion.active.ws-room{display:grid")
old_end = s.find(".workspace-title{grid-area:heading}", old_start)
if old_end > 0:
    old_end = s.find("}", old_end) + 1
block = """/* Motion room: motion viewport on the stage, clip details left, skeleton + rig right. */
#room-motion.active.ws-room {
  display: grid;
  grid-template-columns: var(--ws-dock) var(--ws-stage) var(--ws-inspector);
  grid-template-areas: "heading heading heading" "outliner viewport inspector" "timeline timeline timeline";
  gap: var(--ws-gap);
  max-width: 1800px;
  padding: 18px;
}
#room-motion.active.ws-room .motion-grid {
  display: contents;
}
#room-motion.active.ws-room .motion-grid > .card:first-child {
  grid-area: viewport;
}
#room-motion.active.ws-room .motion-grid > aside {
  grid-area: outliner;
  grid-row: 2 / span 2;
}
#room-motion.active.ws-room .motion-timeline {
  grid-area: timeline;
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  padding: 8px 10px;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 8px;
}
#room-motion.active.ws-room .motion-timeline input[type="range"] {
  flex: 1;
  min-width: 120px;
}
#room-motion.active.ws-room .workspace-title {
  grid-area: heading;
}
/* Skeleton QA + rig editor share the inspector column; they stack and scroll. */
#room-motion.active.ws-room > .sk-workspace,
#room-motion.active.ws-room > .ws-inspector {
  grid-column: 3;
  grid-row: 2;
  min-width: 0;
  margin: 0;
  overflow: auto;
  max-height: 100%;
}
#room-motion.active.ws-room > .ws-inspector {
  display: none;
}
#room-motion.active.ws-room.sk-open > .sk-workspace {
  display: none;
}
#room-motion.active.ws-room.sk-open > .ws-inspector {
  display: block;
}
"""
s = s[:old_start] + block + s[old_end:]

# Drop the old motion title rule fragment if it survived.
s = s.replace("workspace-title{grid-area:heading}", "")
io.open(p, "w", encoding="utf-8").write(s)
print("motion layout replaced")
