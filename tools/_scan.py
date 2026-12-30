import io, re

s = io.open("Game_Knowledge_Studio_V25.html", encoding="utf-8").read()
for pat in ["litModelSelect", "spriteZoom", "lvlSelect", "modelSelect"]:
    i = s.find(pat)
    print(pat, "at", i)
    if i > 0:
        print("   ", re.sub(r"\s+", " ", s[i - 120 : i + 160])[:280])
