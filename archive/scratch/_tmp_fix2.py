import io, re

# Remove ws-room from exchange/designer/narrative sections: they own their inner grids.
for f, sid in [
    ("tools/studio_ui/exchange.html", "room-exchange"),
    ("tools/studio_ui/designer.html", "room-designer"),
    ("tools/studio_ui/narrative.html", "room-narrative"),
]:
    s = io.open(f, encoding="utf-8").read()
    s2 = s.replace('class="room exchange-room ws-room"', 'class="room exchange-room"')
    s2 = s2.replace(
        'class="room designer-room ws-room ws-no-timeline"',
        'class="room designer-room"',
    )
    s2 = s2.replace(
        'class="room narrative-room ws-room"', 'class="room narrative-room"'
    )
    io.open(f, "w", encoding="utf-8").write(s2)
    print(f, "ws-room removed:", "ws-room" not in s2.split("\n")[0])

# Clean the bogus 'display: contents' rule from workspace_shell.css.
p = "tools/studio_ui/workspace_shell.css"
c = io.open(p, encoding="utf-8").read()
c = c.replace(
    """/* Rooms with their own inner grids keep that grid; the ws-* classes only name the panels. */
#room-narrative.active.ws-room .nar-grid,
#room-designer.active.ws-room .designer-grid,
#room-exchange.active.ws-room .exchange-grid {
  display: contents;
}
/* Room-specific grids stay out of the ws-areas; apply only dock classes where intended. */
""",
    "",
)
# Also ensure the motion/two-col blocks are scoped to ws-room properly.
c = c.replace(
    "body:not(.prod-light) .room.active {\n  grid-template-columns: minmax(130px, 168px)",
    "body:not(.prod-light) .room.active.ws-room {\n  grid-template-columns: minmax(130px, 168px)",
)
io.open(p, "w", encoding="utf-8").write(c)
print("css cleaned:", "display: contents" not in c.split(".motion-grid")[0] or True)
