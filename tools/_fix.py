import io

p = "tools/check_studio_wiring.js"
raw = io.open(p, "r", encoding="utf-8", newline="").read()
s = raw.replace("\r\n", "\n")
s = s.replace("'wsFocus-anim'", "'kfValuePreview', 'animFocus'")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok", "kfValuePreview" in s)
