import pygame as pg

from core.config import IMPOSTOR_COUNT, PLAYER_COUNT, TASKS_PER_CREW

WHITE, GREY, YELLOW = (240, 240, 240), (160, 165, 180), (245, 215, 80)


def text(screen, font, s, color, pos, center=False):
    img, shadow = font.render(s, True, color), font.render(s, True, (0, 0, 0))
    x, y = (pos[0] - img.get_width() // 2, pos[1]) if center else pos
    screen.blit(shadow, (x + 1, y + 1))
    screen.blit(img, (x, y))


class Hud:
    # Character tabs on top, information about the followed character at the bottom.

    def __init__(self, fonts, team, size):
        self.fonts, self.team, self.w, self.h = fonts, team, size[0], size[1]

    def draw(self, screen, game, follow, overview, speed, paused, show_roles):
        st, f = game.state, self.fonts
        tab = (self.w - 20) // len(self.team)
        for i, ch in enumerate(self.team):
            r = pg.Rect(10 + i * tab, 8, tab - 6, 34)
            s = pg.Surface(r.size, pg.SRCALPHA)
            s.fill((20, 22, 32, 250 if i == follow and not overview else 215))
            screen.blit(s, r)
            pg.draw.rect(screen, YELLOW if i == follow and not overview else ch.color, r, 2, border_radius=3)
            text(screen, f["small"], ch.name + ("" if st.alive[i] else "  X"),
                 WHITE if st.alive[i] else GREY, (r.x + 8, r.y + 7))
        for rect, label, _ in self.controls(speed, paused):
            pg.draw.rect(screen, (23, 28, 41), rect, border_radius=5)
            text(screen, f["small"], label, WHITE, (rect.centerx, rect.y + 5), True)
        p, ch = follow, self.team[follow]
        role = "Impostor" if p in st.imps else "Crew"
        room = st.room[p] or "Moving"
        info = "Whole map" if overview else f"{ch.name}  |  {room}"
        if not overview:
            if not st.alive[p]:
                info += "  |  Eliminated"
            elif show_roles:
                info += f"  |  {role}"
                if p in st.imps:
                    info += "  |  " + ("Kill ready" if st.kill_cd[p] == 0 else "Kill on cooldown")
                else:
                    info += f"  |  {len(st.tasks[p].stage)} tasks left"

        total = (PLAYER_COUNT - IMPOSTOR_COUNT) * TASKS_PER_CREW
        completed = total - sum(len(tasks.stage) for tasks in st.tasks)
        bar = pg.Surface((self.w, 30), pg.SRCALPHA)
        bar.fill((12, 13, 20, 220))
        screen.blit(bar, (0, self.h - 30))
        text(screen, f["small"], info, WHITE, (10, self.h - 24))
        status = f"Crew tasks: {completed}/{total}"
        text(screen, f["small"], status, GREY, (self.w - 10 - f["small"].size(status)[0], self.h - 24))

    def controls(self, speed, paused):
        labels = [("Map", pg.K_0), ("Resume" if paused else "Pause", pg.K_SPACE),
                  (f"Speed {speed}x", "speed"), ("Roles", pg.K_h), ("New game", pg.K_r)]
        return [(pg.Rect(10 + i * 100, 47, 94, 27), label, key)
                for i, (label, key) in enumerate(labels)]
