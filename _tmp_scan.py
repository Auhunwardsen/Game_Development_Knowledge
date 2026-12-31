import io, re

for f in ["exchange.html", "designer.html", "narrative.html"]:
    s = io.open("tools/studio_ui/" + f, encoding="utf-8").read()
    print("==", f, len(s))
    for m in re.finditer(r'<section[^>]*id="room-([a-z]+)"[^>]*>', s):
        print("  SECTION:", m.group(0)[:150])
    for m in re.finditer(
        r'class="([^"]*(?:workspace-title|exchange-head|designer-head|narrative-head|nar-head)[^"]*)"',
        s,
    ):
        print("  HEADCLASS:", m.group(0)[:120])
    print("  first 200:", s[:200].replace("\n", " "))
