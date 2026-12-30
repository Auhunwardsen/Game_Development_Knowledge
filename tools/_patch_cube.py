import io, re

p = "tools/studio_ui/rig_export.js"
raw = io.open(p, "r", encoding="utf-8", newline="").read()
s = raw.replace("\r\n", "\n")

start = s.find("const cube = [")
end = s.find("const positions = []", start)
assert start > 0 and end > start
block = """const cube = [
        [-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],
        [-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1],
      ];
      const cubeIdx = [
        0,1,2, 0,2,3,
        4,6,5, 4,7,6,
        0,4,5, 0,5,1,
        1,5,6, 1,6,2,
        2,6,7,2,7,3,
        3,7,4, 3,4,0,
      ];
      """
s = s[:start] + block + s[end:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("cube block replaced")
