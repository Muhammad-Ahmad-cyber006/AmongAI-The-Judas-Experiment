from core.config import ROUND_TIME
from core.world import CAFETERIA


class Perception:
    # What each player has noticed, and the view of the game each player is allowed to see.

    def __init__(self, n):
        self.n = n
        self.reset()

    def reset(self):
        self.last_seen = [{} for _ in range(self.n)]    # {player: (tick, room)}
        self.kill_seen = [None] * self.n                # killer this player witnessed

    def look(self, st):
        if not st.lights:
            return
        for p in st.living():
            for q in st.living():
                if p != q and st.room[p] and st.room[p] == st.room[q]:
                    self.last_seen[p][q] = (st.tick, st.room[p])

    def witness_kill(self, st, killer, victim, room):
        if st.lights:
            for w in st.living():
                if w not in (killer, victim) and st.room[w] == room:
                    self.kill_seen[w] = killer

    def obs(self, st, p, meeting=False):
        here, imp = st.room[p], p in st.imps
        see = (st.lights or imp) and st.alive[p]
        allies = [q for q in st.imps if q != p] if imp else []       # Impostors know each other
        near = [q for q in st.living() if q != p and st.room[q] == here] if see else []
        public_alive = st.living() if meeting else list(st.public_alive)
        # Impostor ejections are announced; hidden crew deaths are not.
        public_imps = len(st.imps_alive())
        return {"me": p, "meeting": st.rounds, "role": "impostor" if imp else "crew", "room": here, "tick": st.tick,
                "time_left": ROUND_TIME - st.round_tick, "lights": st.lights, "alive": public_alive,
                "crew_alive": len(public_alive) - public_imps, "imps_alive": public_imps, "allies": allies,
                "task_rooms": st.tasks[p].rooms(), "locked": list(st.locked),
                "kill_cd": st.kill_cd[p] if imp else 0, "sab_cd": st.sab_cd if imp else 0,
                "can_button": st.alive[p] and here == CAFETERIA and st.buttons[p] > 0,
                "here": near, "prey": [q for q in near if q not in allies],
                "last_seen": dict(self.last_seen[p]), "kill_seen": self.kill_seen[p]}
