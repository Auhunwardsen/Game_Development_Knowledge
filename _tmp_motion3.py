import io

p = "tools/studio_ui/workspace_shell.css"
s = io.open(p, encoding="utf-8").read()
old = """/* Skeleton QA + rig editor share the inspector column; they stack and scroll. */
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
new = """/* Skeleton QA and the rig editor stack inside the inspector column and scroll together. */
#room-motion.active.ws-room > .sk-workspace,
#room-motion.active.ws-room > .ws-inspector {
  grid-column: 3;
  min-width: 0;
  margin: 0;
}
#room-motion.active.ws-room > .sk-workspace {
  grid-row: 2;
  overflow: auto;
  max-height: 42vh;
}
#room-motion.active.ws-room > .ws-inspector {
  grid-row: 3;
  overflow: auto;
  max-height: 46vh;
}
"""
assert old in s, "block missing"
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8").write(s)
print("stacked inspector set")
