import io

p = "tools/studio_ui/workspace_shell.css"
s = io.open(p, encoding="utf-8").read()
add = """
/* Dock sliders: label and value on one row, the range spans the full row below. Applies to the
   label.slider markup used by Model, Audio, Sprite, Lighting and Level inspectors. */
.room.ws-room .ws-inspector label.slider,
.room.ws-room .ws-inspector label.ws-slider {
  display: grid !important;
  grid-template-columns: minmax(0, 1fr) auto !important;
  grid-template-rows: auto auto !important;
  gap: 4px 7px !important;
  margin: 0 0 12px !important;
  align-items: center !important;
  font-size: 11px !important;
  color: var(--muted) !important;
}
.room.ws-room .ws-inspector label.slider input,
.room.ws-room .ws-inspector label.ws-slider input {
  grid-column: 1 / -1 !important;
  grid-row: 2 !important;
  width: 100% !important;
  min-width: 0 !important;
  margin: 0 !important;
}
.room.ws-room .ws-inspector label.slider span,
.room.ws-room .ws-inspector label.ws-slider span {
  grid-column: 2 !important;
  grid-row: 1 !important;
  color: var(--ink) !important;
  font-variant-numeric: tabular-nums;
  font-size: 12px !important;
  font-weight: 650 !important;
  white-space: nowrap;
}
.room.ws-room .ws-inspector .row input[type="text"] { min-width: 0; width: 100%; }
"""
s = s.rstrip() + "\n" + add
io.open(p, "w", encoding="utf-8").write(s)
print("slider override appended")
