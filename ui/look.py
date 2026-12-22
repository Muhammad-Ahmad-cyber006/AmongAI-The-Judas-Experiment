import math

from core.world import PATHS, SPOTS


class Look:
    # Where one character is drawn, which way it faces, and how far it has walked.

    def __init__(self, pos):
        self.pos, self.face, self.walked, self.route, self.at = list(pos), "down", 0.0, None, "Cafeteria"

    def start_walk(self, a, b, p):
        pts = [self.pos] + PATHS[(a, b)] + [SPOTS[b][p]]
        cum = [0.0]
        for u, v in zip(pts, pts[1:]):
            cum.append(cum[-1] + math.dist(u, v))
        self.route = pts, cum

    def walk_to(self, t):
        # Put the character t (0 to 1) of the way along its route.
        pts, cum = self.route
        d = t * cum[-1]
        i = next((i for i in range(1, len(pts)) if d <= cum[i]), len(pts) - 1)
        k = min(1, (d - cum[i - 1]) / ((cum[i] - cum[i - 1]) or 1))
        dx, dy = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]
        self.pos = [pts[i - 1][0] + dx * k, pts[i - 1][1] + dy * k]
        self.walked = d
        self.face = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("down" if dy > 0 else "up")
