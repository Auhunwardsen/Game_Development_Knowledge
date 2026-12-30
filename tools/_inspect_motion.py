import io

s = io.open("Game_Knowledge_Studio_V25.html", encoding="utf-8").read()
i = s.find('<section id="room-motion"')
print(s[i : i + 900])
