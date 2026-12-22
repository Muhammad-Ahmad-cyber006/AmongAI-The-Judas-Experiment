# The window: follows one character around the map, shows what happens, and opens the meeting screen.
import random

import pygame as pg

from content.lines import LinePicker
from content.voice import plain_claim, request_meeting, say
from core.game import Game
from core.world import SPOTS
from research.monitor import log_meeting
from ui.hud import Hud, text
from ui.look import Look
from ui.meeting_screen import MeetingScreen
from ui.sprites import ASSETS, load_sprites

W, H, ZOOM = 1180, 680, 0.6              # window, and screen pixels per map pixel when following someone
MAP_W, MAP_H = 5792, 3168
OVERVIEW = min(W / MAP_W, H / MAP_H)
TICK_MS, SPEEDS = 420, [0.5, 1, 2, 4]    # real time per game tick at speed 1
WHITE, RED, YELLOW = (240, 240, 240), (240, 80, 80), (245, 215, 80)


class Viewer:
    def __init__(self, team, seed, llm=False):
        pg.init()
        self.screen = pg.display.set_mode((W, H))
        pg.display.set_caption("AmongAI | The Judas Experiment")
        font = lambda size, bold=False: pg.font.SysFont("arial", size, bold=bold)
        self.fonts = {"small": font(14), "font": font(17), "med": font(22, True), "big": font(38, True)}
        self.team, self.llm, self.n = team, llm, len(team)
        self.sprites = load_sprites(team, ZOOM)
        self.bg = pg.image.load(ASSETS / "map.jpg").convert()
        self.bg_small = pg.transform.smoothscale(self.bg, (int(MAP_W * OVERVIEW), int(MAP_H * OVERVIEW)))
        self.hud = Hud(self.fonts, team, (W, H))
        self.picker = LinePicker(random.Random(seed))
        self.follow, self.overview, self.show_roles, self.paused, self.speed, self.t = 0, False, True, False, 1, 0
        self.cam = list(SPOTS["Cafeteria"][0])
        self.pending_voice = None
        self.new_game(seed)

    def new_game(self, seed):
        for c in self.team:
            c.new_game()
        self.paused = False
        self.game = Game(self.team, seed)
        self.looks = [Look(SPOTS["Cafeteria"][p]) for p in range(self.n)]
        self.bodies, self.floats, self.flashes, self.banner, self.end_text, self.locked = {}, [], [], None, None, set()
        self.meeting, self.since, self.fed = None, 0, 0

    # ---------- time ----------
    def update(self, dt):
        self.poll_voice()
        if self.meeting:
            self.meeting.update(self.t)
            if self.meeting.done:
                self.meeting, self.since = None, 0
                self.bodies.clear()
                self.locked.clear()
            return
        if not self.paused and not self.game.result:
            self.since += dt * self.speed
            if self.since >= TICK_MS:
                self.since -= TICK_MS
                self.step()
        self.update_looks()

    def step(self):
        g, n_meet = self.game, len(self.game.meetings)
        g.step()
        new, self.fed = g.feed[self.fed:], len(g.feed)
        for e in new:
            self.react(e)
        st = g.state
        for v, _ in st.bodies + (g.meetings[-1]["bodies"] if len(g.meetings) > n_meet else []):
            self.bodies.setdefault(v, tuple(self.looks[v].pos))
        if len(g.meetings) > n_meet:
            rec = g.meetings[-1]
            log_meeting(g, rec)
            self.open_meeting(rec)
        if st.result and not self.end_text:
            key = {"crew": "win_crew", "impostor": "win_impostor"}.get(st.result[0], "win_draw")
            self.end_text = self.picker.event(key)

    def react(self, e):
        ch = self.team[e.who] if e.who is not None else None
        if e.kind in ("task_done", "task_failed"):
            step = f" ({e.info[0]}/{e.info[1]})" if e.info[1] > 1 else ""
            line = ch.react(e.kind) or ""
            self.floats.append([e.who, (f"{e.label}{step}: " if e.kind == "task_done" else "") + line, self.t])
        elif e.kind == "kill":
            self.flashes.append((self.looks[e.target].pos, self.t))
            self.floats.append([e.target, self.picker.event("kill"), self.t])
        elif e.kind == "lights_off":
            self.banner = (self.picker.event("lights_off"), self.t)
        elif e.kind == "lights_on":
            self.banner = (self.picker.event("lights_on"), self.t)
        elif e.kind == "doors_locked":
            self.locked.add(e.room)
            self.banner = (self.picker.event("doors_locked", room=e.room), self.t)
        elif e.kind == "doors_open":
            self.locked.discard(e.room)
            self.banner = (self.picker.event("doors_open"), self.t)

    def update_looks(self):
        st, frac = self.game.state, min(1, self.since / TICK_MS)
        ghosts = st.ghosts()
        for p, L in enumerate(self.looks):
            b = st.busy[p]
            if not st.alive[p] and p not in ghosts:
                continue
            if st.room[p] is not None:
                L.at, L.route, L.pos = st.room[p], None, list(SPOTS[st.room[p]][p])
            elif b and b.kind == "move":
                if L.route is None:
                    L.start_walk(L.at, b.arg, p)
                L.walk_to(min(1, (b.total - b.left + frac) / b.total))

    # ---------- meeting ----------
    def open_meeting(self, rec):
        names, pick = [ch.name for ch in self.team], self.picker.event
        rep, room = rec["reporter"], rec["report_room"]
        out = rec["out"]
        kind = rec["reason"]
        texts = {
            "title": pick({"body": "body_title", "button": "button_title"}.get(kind, "meeting_title")),
            "sub": pick("body_sub", name=names[rep], room=room) if kind == "body" else
                   pick("button_sub", name=names[rep]) if kind == "button" else pick("timer_sub"),
            "reporter_line": f"{names[rep]}: {self.team[rep].react('found_body')}" if kind == "body" else "",
            "head": pick("nobody_head") if out is None else pick("ejected_head", name=names[out]),
            "tail": pick("nobody_tail") if out is None else
                    pick("ejected_impostor" if rec["was_impostor"] else "ejected_crew", name=names[out]),
            "last_words": f"{names[out]}: {self.team[out].react('ejected')}" if out is not None else "",
        }
        lines = [(m, say(self.team[m.sender], m, names)) for m in rec["chat"]]
        self.meeting = MeetingScreen(rec, lines, self.team, self.sprites, self.fonts, self.game.imps, texts,
                                     self.show_roles, (W, H))
        if self.llm and lines and self.pending_voice is None:
            items = [(names[m.sender], plain_claim(m, names)) for m, _ in lines]
            self.pending_voice = self.meeting, request_meeting(items)

    def poll_voice(self):
        if self.pending_voice is None:
            return
        meeting, future = self.pending_voice
        if not future.done():
            return
        self.pending_voice = None
        if self.meeting is not meeting or meeting.phase not in ("banner", "chat"):
            return
        try:
            lines = future.result()
        except Exception:
            return
        if not lines:
            return
        # Keep already displayed lines stable while replacing only unseen text.
        first = 0 if meeting.phase == "banner" else meeting.shown_lines()
        for i in range(first, len(meeting.lines)):
            if lines[i]:
                meeting.lines[i] = (meeting.lines[i][0], lines[i])

    # ---------- drawing ----------
    def draw(self):
        if self.meeting:
            self.meeting.draw(self.screen)
            pg.display.flip()
            return
        g, st = self.game, self.game.state
        if self.overview:
            z, ox, oy = OVERVIEW, (W - MAP_W * OVERVIEW) / 2, (H - MAP_H * OVERVIEW) / 2
            self.screen.fill((8, 9, 14))
            self.screen.blit(self.bg_small, (ox, oy))
        else:
            tx, ty = self.looks[self.follow].pos
            self.cam[0] += (tx - self.cam[0]) * 0.15
            self.cam[1] += (ty - self.cam[1]) * 0.15
            self.cam[0] = min(max(self.cam[0], W / 2 / ZOOM), MAP_W - W / 2 / ZOOM)
            self.cam[1] = min(max(self.cam[1], H / 2 / ZOOM), MAP_H - H / 2 / ZOOM)
            z, ox, oy = ZOOM, W / 2 - self.cam[0] * ZOOM, H / 2 - self.cam[1] * ZOOM
            self.screen.blit(self.bg, (ox, oy))
        self.draw_actors(z, ox, oy)
        if not st.lights and not self.overview and st.alive[self.follow] and self.follow not in st.imps:
            dark = pg.Surface((W, H), pg.SRCALPHA)
            dark.fill((0, 0, 0, 238))
            sx, sy = self.looks[self.follow].pos
            pg.draw.circle(dark, (0, 0, 0, 0), (sx * z + ox, sy * z + oy - 30), 190)
            self.screen.blit(dark, (0, 0))
        for room in self.locked:
            sx, sy = SPOTS[room][0][0] * z + ox, SPOTS[room][0][1] * z + oy
            ring = pg.Surface((W, H), pg.SRCALPHA)
            pg.draw.circle(ring, (240, 60, 60, 70), (sx, sy), int(330 * z))
            pg.draw.circle(ring, (240, 60, 60, 200), (sx, sy), int(330 * z), 4)
            self.screen.blit(ring, (0, 0))
            text(self.screen, self.fonts["med"], f"{room} LOCKED", RED, (sx, sy - int(330 * z) - 28), True)
        self.hud.draw(self.screen, g, self.follow, self.overview, self.speed, self.paused, self.show_roles)
        if self.banner and self.t - self.banner[1] < 2500:
            text(self.screen, self.fonts["big"], self.banner[0], YELLOW, (W // 2, 110), True)
        if st.result:
            pg.draw.rect(self.screen, (15, 17, 26), (W // 2 - 300, H // 2 - 70, 600, 140), border_radius=12)
            text(self.screen, self.fonts["big"], f"{st.result[0].upper()} WIN" if st.result[0] != "draw" else "DRAW",
                 YELLOW, (W // 2, H // 2 - 58), True)
            text(self.screen, self.fonts["font"], f"{self.end_text}  ({st.result[1]})", WHITE, (W // 2, H // 2 + 5), True)
            text(self.screen, self.fonts["small"], "Select New game to start again", (170, 175, 190), (W // 2, H // 2 + 38), True)
        pg.display.flip()

    def draw_actors(self, z, ox, oy):
        st, frac = self.game.state, min(1, self.since / TICK_MS)
        items = [(pos[1], "body", v, pos) for v, pos in self.bodies.items()]
        ghosts = st.ghosts()
        items += [(self.looks[p].pos[1], "live", p, self.looks[p].pos) for p in range(self.n) if st.alive[p] or p in ghosts]
        for _, kind, p, pos in sorted(items):
            S, sx, sy = self.sprites[p], pos[0] * z + ox, pos[1] * z + oy
            if kind == "body":
                img = S["dead"]
            else:
                L, b = self.looks[p], st.busy[p]
                frames = S["walk"][L.face]
                img = frames[int(L.walked / 40) % len(frames)] if b and b.kind == "move" else frames[0]
            if z != ZOOM:
                img = pg.transform.smoothscale(img, (max(1, int(img.get_width() * z / ZOOM)), max(1, int(img.get_height() * z / ZOOM))))
            ghost = kind == "live" and not st.alive[p]
            if ghost:
                img = img.copy()
                img.set_alpha(110)
            if kind == "live":
                pg.draw.ellipse(self.screen, self.team[p].color, (int(sx - 16*z/ZOOM), int(sy - 5*z/ZOOM), max(1, int(32*z/ZOOM)), max(1, int(10*z/ZOOM))), 2)
            self.screen.blit(img, (sx - img.get_width() / 2, sy - img.get_height()))
            if kind == "live":
                top, b = sy - img.get_height() - 16, st.busy[p]
                text(self.screen, self.fonts["small"], self.team[p].name if not self.overview else "",
                     (150, 155, 170) if ghost else RED if self.show_roles and p in st.imps else WHITE, (sx, top), True)
                if b and b.kind in ("task", "fix"):
                    pg.draw.rect(self.screen, (40, 40, 40), (sx - 22, top + 18, 44, 6))
                    pg.draw.rect(self.screen, (90, 230, 120), (sx - 22, top + 18, 44 * min(1, (b.total - b.left + frac) / b.total), 6))
                if p == self.follow and not self.overview:
                    pg.draw.polygon(self.screen, YELLOW, [(sx - 6, top - 12), (sx + 6, top - 12), (sx, top - 3)])
        for pos, t in self.flashes[:]:
            age = (self.t - t) / 700
            if age > 1:
                self.flashes.remove((pos, t))
            else:
                pg.draw.circle(self.screen, RED, (pos[0] * z + ox, pos[1] * z + oy - 25), int(15 + 70 * age), 4)
        for f in self.floats[:]:
            age = (self.t - f[2]) / 2200
            if age > 1:
                self.floats.remove(f)
            elif not self.overview:
                pos = self.looks[f[0]].pos
                text(self.screen, self.fonts["small"], f[1], (150, 255, 170), (pos[0] * z + ox, pos[1] * z + oy - 100 - 25 * age), True)

    # ---------- input ----------
    def key(self, k):
        if self.meeting and k in (pg.K_SPACE, pg.K_RETURN):
            self.meeting.ok()
        elif pg.K_1 <= k < pg.K_1 + self.n:
            self.follow, self.overview = k - pg.K_1, False
        elif k == pg.K_0:
            self.overview = True
        elif k == pg.K_SPACE:
            self.paused = not self.paused
        elif k == pg.K_h:
            self.show_roles = not self.show_roles
        elif k in (pg.K_EQUALS, pg.K_PLUS, pg.K_KP_PLUS):
            self.speed = SPEEDS[min(len(SPEEDS) - 1, SPEEDS.index(self.speed) + 1)]
        elif k in (pg.K_MINUS, pg.K_KP_MINUS):
            self.speed = SPEEDS[max(0, SPEEDS.index(self.speed) - 1)]
        elif k == pg.K_r:
            self.new_game(random.randrange(10**6))

    def click(self, pos):
        if self.meeting:
            if self.meeting.ok_rect().collidepoint(pos):
                self.meeting.ok()
            return
        tab = (W - 20) // self.n
        for i in range(self.n):
            if pg.Rect(10 + i * tab, 8, tab - 6, 34).collidepoint(pos):
                self.follow, self.overview = i, False
                return
        for rect, _, key in self.hud.controls(self.speed, self.paused):
            if rect.collidepoint(pos):
                if key == "speed":
                    self.speed = SPEEDS[(SPEEDS.index(self.speed) + 1) % len(SPEEDS)]
                else:
                    self.key(key)
                return
