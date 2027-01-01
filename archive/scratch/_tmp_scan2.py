import io

s = io.open("tools/studio_ui/exchange.js", encoding="utf-8").read()
i = s.find("function exportInventory")
if i < 0:
    i = s.find("exExport")
print(s[max(0, i - 200) : i + 1200])
