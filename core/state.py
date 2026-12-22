from dataclasses import dataclass

from core.config import KILL_CD
from core.world import CAFETERIA


@dataclass
class Busy:
    # What a player is doing for the next few ticks: walking, working on a task, or fixing the lights.
    kind: str
    arg: object
    left: int
    total: int


class State:
    # Everything that changes during a game.

    def __init__(self, n, imps, tasks):
        self.n, self.imps, self.tasks = n, set(imps), tasks
        self.alive = [True] * n
        self.room = [CAFETERIA] * n          # None while walking between rooms
        self.busy = [None] * n
        self.bodies = []                     # (victim, room)
        self.buttons = [1] * n               # emergency button uses left
        self.call = None                     # ('button', player) when somebody pressed it
        self.tick = self.rounds = 0
        self.result = None                   # (winner, reason)
        self.start_round()

    def start_round(self):
        self.public_alive = self.living()  # last publicly announced roster
        self.round_tick, self.lights, self.lights_left = 0, True, 0
        self.kill_cd, self.sab_cd = [KILL_CD] * self.n, 0
        self.locked = {}                     # room -> ticks until its doors open

    def living(self):
        return [p for p in range(self.n) if self.alive[p]]

    def crew_alive(self):
        return [p for p in self.living() if p not in self.imps]

    def imps_alive(self):
        return [p for p in self.living() if p in self.imps]

    def ghosts(self):
        # Dead crew who still have tasks to finish.
        return [p for p in range(self.n) if not self.alive[p] and p not in self.imps and self.tasks[p]]

    def tick_timers(self):
        # Cooldowns, lights and doors. Returns what just ended: [('lights_on', None), ('doors_open', room)].
        ended = []
        self.kill_cd = [max(0, c - 1) for c in self.kill_cd]
        self.sab_cd = max(0, self.sab_cd - 1)
        if not self.lights:
            self.lights_left -= 1
            if self.lights_left <= 0:
                self.lights = True
                ended.append(("lights_on", None))
        for room in list(self.locked):
            self.locked[room] -= 1
            if self.locked[room] <= 0:
                del self.locked[room]
                ended.append(("doors_open", room))
        return ended
