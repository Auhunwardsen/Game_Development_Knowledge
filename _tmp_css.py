import io

p = "tools/studio_ui/workspace_shell.css"
s = io.open(p, encoding="utf-8").read()
# Scope the dock grid to rooms that have been restructured with the ws-* areas.
s = s.replace(
    "body:not(.prod-light) .room.active{", "body:not(.prod-light) .room.active.ws-room{"
)
s = s.replace("body.ws-focus .room.active{", "body.ws-focus .room.active.ws-room{")
s = s.replace(
    "body.ws-focus .room.active .ws-outliner",
    "body.ws-focus .room.active.ws-room .ws-outliner",
)
s = s.replace(
    "body.ws-focus .room.active .ws-inspector",
    "body.ws-focus .room.active.ws-room .ws-inspector",
)
s = s.replace(
    "body.ws-focus .room.active .ws-view-stage canvas",
    "body.ws-focus .room.active.ws-room .ws-view-stage canvas",
)
s = s.replace(
    "body:not(.prod-light) .room.active:not(.animation-workspace){",
    "body:not(.prod-light) .room.active.ws-room:not(.animation-workspace){",
)
s = s.replace(
    "body.ws-focus .room.active:not(.animation-workspace){",
    "body.ws-focus .room.active.ws-room:not(.animation-workspace){",
)
s = s.replace(
    "#room-motion.active{display:grid", "#room-motion.active.ws-room{display:grid"
)
s = s.replace(
    "#room-motion.active .motion-grid", "#room-motion.active.ws-room .motion-grid"
)
s = s.replace(
    "#room-motion.active .workspace-title",
    "#room-motion.active.ws-room .workspace-title",
)
s = s.replace(
    "#room-motion.active{grid-template-columns",
    "#room-motion.active.ws-room{grid-template-columns",
)
s = s.replace(
    "#room-motion.active{grid-template-columns:minmax(0,1fr);grid-template-areas",
    "#room-motion.active.ws-room{grid-template-columns:minmax(0,1fr);grid-template-areas",
)
# Rooms without a timeline row use a two-row layout.
s = s.replace(
    "/* Heading row shared by every room. */",
    """/* Rooms with no timeline keep a two-row dock. */
body:not(.prod-light) .room.active.ws-room.ws-no-timeline{
 grid-template-areas:"heading heading heading" "outliner viewport inspector";
}
@media(max-width:940px){
 body:not(.prod-light) .room.active.ws-room.ws-no-timeline{grid-template-areas:"heading heading" "viewport viewport" "outliner inspector"}
}
@media(max-width:560px){
 body:not(.prod-light) .room.active.ws-room.ws-no-timeline{grid-template-areas:"heading" "viewport" "outliner" "inspector"}
}
/* Heading row shared by every room. */""",
)
io.open(p, "w", encoding="utf-8").write(s)
print("css scoped")
