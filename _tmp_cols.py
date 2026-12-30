import io

p = "tools/studio_ui/workspace_shell.css"
s = io.open(p, encoding="utf-8").read()
add = """
/* Rooms that have a stage and inspector but no outliner use two columns, so the stage is not squeezed. */
body:not(.prod-light) .room.active.ws-room.ws-no-timeline:not(:has(.ws-outliner)) {
  grid-template-columns: minmax(0, 1fr) var(--ws-inspector);
  grid-template-areas: "heading heading" "viewport inspector";
}
@media (max-width: 940px) {
  body:not(.prod-light) .room.active.ws-room.ws-no-timeline:not(:has(.ws-outliner)) {
    grid-template-columns: minmax(0, 1fr) minmax(220px, 0.6fr);
    grid-template-areas: "heading heading" "viewport viewport" "inspector inspector";
  }
}
@media (max-width: 560px) {
  body:not(.prod-light) .room.active.ws-room.ws-no-timeline:not(:has(.ws-outliner)) {
    grid-template-columns: minmax(0, 1fr);
    grid-template-areas: "heading" "viewport" "inspector";
  }
}
"""
anchor = "/* Heading row shared by every room. */"
i = s.find(anchor)
if i < 0:
    # minified: find the ws-heading rule
    i = s.find(".ws-heading{")
assert i > 0
s = s[:i] + add + s[i:]
io.open(p, "w", encoding="utf-8").write(s)
print("two-column rule added")
