# The meeting: banner, discussion, votes, result. The viewer opens one when a meeting happens and
# shows it step by step. OK moves on to the next step.
import pygame as pg

from core.messages import ACCUSE, ACCUSATIONS, ADMIT, ANSWER, ASK, CHALLENGE, COUNTER, DEFEND, DENY
from ui.hud import GREY, WHITE, YELLOW, text

RED = (240, 80, 80)
KIND_COLOR = {ACCUSE: RED, COUNTER: RED, DENY: YELLOW, ADMIT: YELLOW, CHALLENGE: (110, 180, 250), DEFEND: YELLOW, ASK: (110, 180, 250), ANSWER: (150, 230, 170)}
CHAT_MS, VOTE_MS, BANNER_MS = 1300, 900, 1800


def wrap(font, s, width):
    rows, cur = [], ""
    for word in s.split():
        if cur and font.size(cur + " " + word)[0] > width:
            rows.append(cur)
            cur = ""
        if font.size(word)[0] > width:
            # An unusually long LLM token must fit within the chat viewport.
            for char in word:
                if cur and font.size(cur + char)[0] > width:
                    rows.append(cur)
                    cur = ""
                cur += char
        else:
            cur = (cur + " " + word).strip()
    return rows + [cur]


class MeetingScreen:
    def __init__(self, rec, lines, team, sprites, fonts, imps, texts, show_roles, size):
        self.rec, self.lines, self.team, self.sprites, self.f = rec, lines, team, sprites, fonts
        self.imps, self.texts, self.show_roles, self.w, self.h = imps, texts, show_roles, size[0], size[1]
        self.offset = self.max_scroll = 0
        self.voters, self.phase, self.t, self.t0 = list(rec["votes"]), "banner", 0, 0

    done = property(lambda self: self.phase == "done")

    # ---- time and input ----
    def update(self, t):
        if self.phase == "banner" and self.t0 == 0:
            self.t0 = t
        self.t = t
        if self.phase == "banner" and t - self.t0 > BANNER_MS:
            self.phase, self.t0 = "chat", t

    def scroll_chat(self, delta):
        if self.phase == "chat":
            self.offset = max(0, min(self.max_scroll, self.offset + delta * 72))

    def shown_lines(self):
        return min(len(self.lines), (self.t - self.t0) // CHAT_MS + 1)

    def shown_votes(self):
        return min(len(self.voters), (self.t - self.t0) // VOTE_MS + 1)

    def ready(self):
        return (self.phase == "chat" and self.shown_lines() == len(self.lines)) or \
               (self.phase == "vote" and self.shown_votes() == len(self.voters)) or self.phase == "result"

    def ok(self):
        if self.phase == "banner":
            self.phase, self.t0 = "chat", self.t
        elif not self.ready():                       # first click shows everything at once
            self.t0 = self.t - 10**6
        elif self.phase == "chat":
            self.phase, self.t0 = "vote", self.t
        elif self.phase == "vote":
            self.phase = "result"
        else:
            self.phase = "done"

    def ok_rect(self):
        return pg.Rect(self.w // 2 - 110, self.h - 105, 220, 48)

    # ---- drawing ----
    def draw(self, screen):
        screen.fill((12, 15, 24))
        if self.phase == "banner":
            text(screen, self.f["big"], self.texts["title"], RED, (self.w // 2, self.h // 2 - 70), True)
            text(screen, self.f["med"], self.texts["sub"], WHITE, (self.w // 2, self.h // 2 - 15), True)
            if self.texts["reporter_line"]:
                text(screen, self.f["font"], self.texts["reporter_line"], YELLOW, (self.w // 2, self.h // 2 + 25), True)
            return
        panel = pg.Surface((self.w - 60, self.h - 50), pg.SRCALPHA)
        panel.fill((18, 22, 34, 255))
        screen.blit(panel, (30, 25))
        pg.draw.rect(screen, (90, 100, 130), (30, 25, self.w - 60, self.h - 50), 3, border_radius=8)
        text(screen, self.f["big"], self.texts["title"], RED, (self.w // 2, 35), True)
        text(screen, self.f["font"], "DISCUSSION" if self.phase == "chat" else "RESULT" if self.phase == "result" else "VOTING", GREY, (self.w // 2, 82), True)
        shown = self.lines[:self.shown_lines()] if self.phase == "chat" else self.lines
        votes = {v: self.rec["votes"][v] for v in self.voters[:self.shown_votes()]} if self.phase == "vote" \
            else (self.rec["votes"] if self.phase == "result" else {})
        self.draw_cards(screen, shown, votes)
        area = pg.Rect(370, 115, self.w - 430, self.h - 230)
        self.draw_chat(screen, shown, area) if self.phase == "chat" else self.draw_votes(screen, votes, area)
        r = self.ok_rect()
        pg.draw.rect(screen, (60, 150, 90) if self.ready() else (70, 75, 95), r, border_radius=10)
        label = "Show all" if not self.ready() else ("OK - go to voting" if self.phase == "chat" else "OK")
        text(screen, self.f["med"], label, WHITE, (r.centerx, r.y + 11), True)

    def draw_cards(self, screen, shown, votes):
        f, alive = self.f, set(self.voters)
        for p, ch in enumerate(self.team):
            r = pg.Rect(50, 115 + p * 57, 290, 51)
            pg.draw.rect(screen, (32, 39, 55) if p in alive else (25, 28, 37), r, border_radius=7)
            pg.draw.rect(screen, ch.color if p in alive else GREY, (r.x, r.y, 4, r.h), border_radius=2)
            face = pg.transform.smoothscale(self.sprites[p]["face"], (43, 43))
            screen.blit(face, (r.x + 10, r.y + 4))
            role = "Impostor" if self.show_roles and p in self.imps else "Crew" if self.show_roles else "Alive"
            text(screen, f["font"], ch.name, WHITE if p in alive else GREY, (r.x + 60, r.y + 5))
            text(screen, f["small"], role if p in alive else "Eliminated",
                 RED if role == "Impostor" and p in alive else GREY, (r.x + 60, r.y + 27))
            if self.phase == "chat":
                count = len({m.sender for m, _ in shown if m.kind in ACCUSATIONS and m.target == p})
                label = f"{count} accused" if count else ""
            else:
                count = sum(t == p for t in votes.values())
                label = f"{count} vote" + ("s" if count != 1 else "")
            if label and p in alive:
                badge = pg.Rect(r.right - 79, r.y + 12, 70, 26)
                pg.draw.rect(screen, (57, 65, 83), badge, border_radius=6)
                text(screen, f["small"], label, YELLOW if count else GREY, (badge.centerx, badge.y + 5), True)

    def draw_chat(self, screen, shown, area):
        f = self.f
        blocks = []
        for msg, line in shown:
            rows = wrap(f["font"], line, area.w - 48)
            height = 30 + 22 * len(rows)
            blocks.append((msg, rows, height))
        self.max_scroll = max(0, sum(b[2] for b in blocks) - area.h)
        self.offset = min(self.offset, self.max_scroll)
        y = area.y - self.max_scroll + self.offset
        old_clip = screen.get_clip()
        screen.set_clip(area)
        for msg, rows, height in blocks:
            if y + height > area.y and y < area.bottom:
                ch = self.team[msg.sender]
                pg.draw.rect(screen, (29, 35, 49), (area.x, y + 2, area.w - 14, height - 5), border_radius=6)
                pg.draw.rect(screen, ch.color, (area.x, y + 2, 4, height - 5), border_radius=2)
                text(screen, f["small"], ch.name, ch.color, (area.x + 13, y + 6))
                for i, row in enumerate(rows):
                    text(screen, f["font"], row, KIND_COLOR.get(msg.kind, WHITE), (area.x + 13, y + 24 + i * 22))
            y += height
        screen.set_clip(old_clip)
        if self.max_scroll:
            track = pg.Rect(area.right - 7, area.y, 5, area.h)
            pg.draw.rect(screen, (43, 49, 63), track, border_radius=2)
            thumb = max(22, int(area.h ** 2 / (area.h + self.max_scroll)))
            top = area.y + int((area.h - thumb) * (1 - self.offset / self.max_scroll))
            pg.draw.rect(screen, GREY, (track.x, top, track.w, thumb), border_radius=2)

    def draw_votes(self, screen, votes, area):
        f = self.f
        text(screen, f["small"], "VOTER", GREY, (area.x + 14, area.y))
        text(screen, f["small"], "VOTE", GREY, (area.centerx, area.y))
        y = area.y + 24
        for v, t in votes.items():
            pg.draw.rect(screen, (30, 36, 50), (area.x, y, area.w, 28), border_radius=4)
            pg.draw.circle(screen, self.team[v].color, (area.x + 15, y + 14), 5)
            text(screen, f["font"], self.team[v].name, WHITE, (area.x + 29, y + 4))
            text(screen, f["font"], "Skip" if t is None else self.team[t].name,
                 GREY if t is None else self.team[t].color, (area.centerx, y + 4))
            y += 32
        if self.phase == "result":
            y = area.y + 287
            pg.draw.line(screen, (65, 75, 93), (area.x, y), (area.right, y))
            text(screen, f["med"], self.texts["head"], YELLOW, (area.centerx, y + 10), True)
            text(screen, f["font"], self.texts["tail"], RED if self.rec["was_impostor"] else WHITE,
                 (area.centerx, y + 40), True)
            for i, row in enumerate(wrap(f["small"], self.texts["last_words"], area.w - 24)):
                text(screen, f["small"], row, GREY, (area.centerx, y + 66 + i * 18), True)
