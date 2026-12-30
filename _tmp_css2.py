import io

p = "tools/studio_ui/workspace_shell.css"
s = io.open(p, encoding="utf-8").read()
# The narrative room uses its own 3-column grid; the ws-outliner/ws-stage/ws-inspector
# classes are only a naming tie there, so keep the narrative grid intact.
old = "/* Demo rooms that pre-date the dock shell (exchange, designer, narrative) keep their grids. */"
assert old in s
s = s.replace(
    old,
    """/* Rooms with their own inner grids keep that grid; the ws-* classes only name the panels. */
#room-narrative.active.ws-room .nar-grid,
#room-designer.active.ws-room .designer-grid,
#room-exchange.active.ws-room .exchange-grid {
  display: contents;
}
/* Room-specific grids stay out of the ws-areas; apply only dock classes where intended. */
""",
)
io.open(p, "w", encoding="utf-8").write(s)
print("ok")
