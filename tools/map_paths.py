# python -m tools.map_paths   Reads the map's wall rectangles (assets/map.tmx) and writes assets/paths.json:
# a standing anchor and standing spots for all supported agents per room, and walking routes between every pair of rooms.
from core.config import PLAYER_COUNT
import heapq
import json
import math
import re
from collections import deque

CELL, PAD = 16, 22          # grid cell and extra wall distance so characters do not touch walls (world pixels)
ANCHORS = {"Cafeteria": (3316, 1000), "MedBay": (2500, 1200), "Security": (1840, 1400),
           "Electrical": (2480, 2000), "Storage": (3200, 2400), "Admin": (3960, 1950)}
SOLID = {"walls", "wall", "props", "tables", "engines", "reactor", "medbay_comp", "security_room_comp",
         "generator", "laptop", "emergency_btn", "admin_btn1", "admin_btn2"}

src = open("assets/map.tmx", encoding="utf8").read()
objs = [dict(re.findall(r'(\w+)="([^"]*)"', o)) for o in re.findall(r"<object ([^>]*)/?>", src)]
W, H = 5792 // CELL + 1, 3168 // CELL + 1
blocked = [[False] * W for _ in range(H)]
for o in objs:
    if o.get("name") in SOLID:
        x, y, w, h = (float(o.get(k, 0)) for k in ("x", "y", "width", "height"))
        for cy in range(int((y - PAD) // CELL), int((y + h + PAD) // CELL) + 1):
            for cx in range(int((x - PAD) // CELL), int((x + w + PAD) // CELL) + 1):
                if 0 <= cx < W and 0 <= cy < H:
                    blocked[cy][cx] = True


def free(c):
    return 0 <= c[0] < W and 0 <= c[1] < H and not blocked[c[1]][c[0]]


def nearest_free(p):
    start = (int(p[0] // CELL), int(p[1] // CELL))
    q, seen = deque([start]), {start}
    while q:
        c = q.popleft()
        if free(c):
            return c
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + d[0], c[1] + d[1])
            if 0 <= n[0] < W and 0 <= n[1] < H and n not in seen:
                seen.add(n)
                q.append(n)


def astar(a, b):
    pq, g, prev = [(0, a)], {a: 0}, {}
    while pq:
        _, c = heapq.heappop(pq)
        if c == b:
            break
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                n = (c[0] + dx, c[1] + dy)
                if (dx or dy) and free(n) and not (dx and dy and (not free((n[0], c[1])) or not free((c[0], n[1])))):
                    ng = g[c] + math.hypot(dx, dy)
                    if ng < g.get(n, 1e18):
                        g[n], prev[n] = ng, c
                        heapq.heappush(pq, (ng + math.hypot(b[0] - n[0], b[1] - n[1]), n))
    path = [b]
    while path[-1] != a:
        path.append(prev[path[-1]])
    return path[::-1]


def clear_line(a, b):
    n = int(math.hypot(b[0] - a[0], b[1] - a[1]) * 2) + 1
    return all(free((round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n))) for i in range(n + 1))


def straighten(path):
    out, i = [path[0]], 0
    while i < len(path) - 1:
        j = len(path) - 1
        while j > i + 1 and not clear_line(path[i], path[j]):
            j -= 1
        out.append(path[j])
        i = j
    return out


def world(c):
    return [c[0] * CELL + CELL // 2, c[1] * CELL + CELL // 2]


def spots(a):
    # Free places near the anchor, at least 105 px apart, reachable from it.
    seen, q, found = {a}, deque([a]), []
    while q:
        c = q.popleft()
        found.append(c)
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + d[0], c[1] + d[1])
            if free(n) and n not in seen and math.hypot(n[0] - a[0], n[1] - a[1]) * CELL < 560:
                seen.add(n)
                q.append(n)
    found.sort(key=lambda c: math.hypot(c[0] - a[0], c[1] - a[1]))
    pick = []
    for c in found:
        if all(math.hypot(c[0] - p[0], c[1] - p[1]) * CELL *1 >= 105 for p in pick):
            pick.append(c)
    return [world(c) for c in pick[:PLAYER_COUNT]]


cells = {r: nearest_free(p) for r, p in ANCHORS.items()}
out = {"anchor": {r: world(c) for r, c in cells.items()}, "spots": {r: spots(c) for r, c in cells.items()}, "paths": {}}
for a in cells:
    for b in cells:
        if a != b:
            out["paths"][f"{a}|{b}"] = [world(c) for c in straighten(astar(cells[a], cells[b]))]
assert all(len(s) == PLAYER_COUNT for s in out["spots"].values()), {r: len(s) for r, s in out["spots"].items()}
json.dump(out, open("assets/paths.json", "w"))
print({k: len(v) for k, v in out["paths"].items() if k.startswith("Cafeteria")})
