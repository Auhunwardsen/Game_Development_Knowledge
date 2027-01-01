import io

p = "tools/gdk_studio.py"
s = io.open(p, encoding="utf-8").read()


def sub(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:80])
    s = s.replace(old, new, count)


sub(
    '<section id="room-model" class="room two-col">',
    '<section id="room-model" class="room two-col ws-room ws-no-timeline">\n'
    '  <div class="ws-heading"><div><h1>3D Model &amp; Parts</h1><p>Inspect geometry, materials and sub-parts, then tune each part for your agent patch.</p></div></div>',
)
sub(
    '  <div class="card model-workspace">',
    '  <div class="card model-workspace ws-stage">',
)
sub(
    """  <div class="card" style="display:flex;flex-direction:column;gap:10px">
    <div style="display:flex;justify-content:space-between;align-items:center">
      <strong>Sub-Part Outliner""",
    """  <div class="card ws-inspector" style="display:flex;flex-direction:column;gap:10px">
    <div style="display:flex;justify-content:space-between;align-items:center">
      <strong>Sub-Part Outliner""",
)

sub(
    '<section id="room-audio" class="room two-col">',
    '<section id="room-audio" class="room two-col ws-room ws-no-timeline">\n'
    '  <div class="ws-heading"><div><h1>Sound &amp; Mix</h1><p>Inspect waveform forensics and tune gain, trim, pitch and shelf for the agent patch.</p></div></div>',
)
sub(
    """  <div class="card">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <div>Audio Asset:""",
    """  <div class="card ws-stage">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <div>Audio Asset:""",
)
sub(
    """  <div class="card">
    <strong>Real-Time WebAudio Fine-Tuning Rack</strong>""",
    """  <div class="card ws-inspector">
    <strong>Real-Time WebAudio Fine-Tuning Rack</strong>""",
)

sub(
    '<section id="room-sprite" class="room two-col">',
    '<section id="room-sprite" class="room two-col ws-room ws-no-timeline">\n'
    '  <div class="ws-heading"><div><h1>Sprite &amp; Palette</h1><p>Inspect silhouettes, outline isolation and exact palette matches for each sprite or render.</p></div></div>',
)
sub(
    """  <div class="card">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <div>Sprite / Render:""",
    """  <div class="card ws-stage">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <div>Sprite / Render:""",
)
sub(
    """  <div class="card">
    <strong>STYLE_GUIDE.md Official Swatches &amp; Live Eyedropper</strong>""",
    """  <div class="card ws-inspector">
    <strong>STYLE_GUIDE.md Official Swatches &amp; Live Eyedropper</strong>""",
)

sub(
    '<section id="room-lighting" class="room two-col">',
    '<section id="room-lighting" class="room two-col ws-room ws-no-timeline">\n'
    '  <div class="ws-heading"><div><h1>Lighting &amp; VFX</h1><p>Preview key/fill lighting, outline and VFX radius on the selected mesh.</p></div></div>',
)
sub(
    """  <div class="card">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <strong>Live Key/Fill Lighting""",
    """  <div class="card ws-stage">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <strong>Live Key/Fill Lighting""",
)
sub(
    """  <div class="card">
    <strong>Lighting, Rim/Outline &amp; VFX Curve Controls</strong>""",
    """  <div class="card ws-inspector">
    <strong>Lighting, Rim/Outline &amp; VFX Curve Controls</strong>""",
)

sub(
    '<section id="room-level" class="room two-col">',
    '<section id="room-level" class="room two-col ws-room ws-no-timeline">\n'
    '  <div class="ws-heading"><div><h1>Level &amp; Arena</h1><p>Drag stage actors on the spatial grid and tune the camera field of view.</p></div></div>',
)
sub(
    """  <div class="card">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <div>Stage / Level JSON:""",
    """  <div class="card ws-stage">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <div>Stage / Level JSON:""",
)
sub(
    """  <div class="card" style="display:flex;flex-direction:column;gap:10px">
    <div>
      <strong>Camera &amp; Stage Controls</strong>""",
    """  <div class="card ws-inspector" style="display:flex;flex-direction:column;gap:10px">
    <div>
      <strong>Camera &amp; Stage Controls</strong>""",
)

io.open(p, "w", encoding="utf-8").write(s)
print("rooms patched")
