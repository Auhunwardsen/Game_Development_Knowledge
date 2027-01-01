import io

edits = [
    (
        "tools/studio_ui/exchange.html",
        'class="exchange-grid ws-outliner ws-stage ws-inspector"',
        'class="exchange-grid"',
    ),
    (
        "tools/studio_ui/designer.html",
        'class="card gd-tools ws-outliner"',
        'class="card gd-tools"',
    ),
    (
        "tools/studio_ui/designer.html",
        'class="card gd-center ws-stage"',
        'class="card gd-center"',
    ),
    (
        "tools/studio_ui/designer.html",
        'class="card gd-inspector ws-inspector"',
        'class="card gd-inspector"',
    ),
    (
        "tools/studio_ui/narrative.html",
        'class="card nar-bible ws-outliner"',
        'class="card nar-bible"',
    ),
    (
        "tools/studio_ui/narrative.html",
        'class="card nar-plot ws-stage"',
        'class="card nar-plot"',
    ),
    (
        "tools/studio_ui/narrative.html",
        'class="card nar-checks ws-inspector"',
        'class="card nar-checks"',
    ),
]
for f, a, b in edits:
    s = io.open(f, encoding="utf-8").read()
    if a in s:
        s = s.replace(a, b)
        io.open(f, "w", encoding="utf-8").write(s)
        print("reverted", f, b[:40])
    else:
        print("not found", f, a[:40])
