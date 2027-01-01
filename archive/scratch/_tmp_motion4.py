import io

p = "tools/studio_ui/workspace_shell.css"
s = io.open(p, encoding="utf-8").read()

start = s.find("/* Motion room: motion viewport on the stage")
assert start > 0
end = s.find("@media (max-width: 1150px)")
assert end > start
block = """/* Motion room: a single wide stage. Clip details sit left, the skeleton QA panel spans
   the full stage width because it carries its own two-column layout, and the rig editor
   closes the room as a full-width row. */
#room-motion.active.ws-room {
  display: grid;
  grid-template-columns: var(--ws-dock) minmax(0, 1fr);
  grid-template-areas:
    "heading heading"
    "outliner viewport"
    "sk sk"
    "rig rig";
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
}
#room-motion.active.ws-room .motion-timeline {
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
#room-motion.active.ws-room > .sk-workspace {
  grid-area: sk;
  margin: 0;
  min-width: 0;
}
#room-motion.active.ws-room > .ws-inspector {
  grid-area: rig;
  min-width: 0;
}
#room-motion.active.ws-room > .ws-inspector .ws-panel-body {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 10px 16px;
  align-items: start;
  max-height: none;
}
#room-motion.active.ws-room > .ws-inspector .ws-panel-head {
  grid-column: 1/-1;
}
"""
s = s[:start] + block + s[end:]
io.open(p, "w", encoding="utf-8").write(s)
print("motion wide-stage layout set")
