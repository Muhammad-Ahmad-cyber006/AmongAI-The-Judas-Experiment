from core.config import ROUND_TIME


def recent_rooms(obs, age=40):
    return {room for tick, room in obs["last_seen"].values() if obs["tick"] - tick <= age}


def tactic_bias(mode, obs, action):
    kind = action[0]
    if kind == "go":
        room = action[1]
        if mode == "work":
            return 1.0 if room in obs["task_rooms"] else 0.0
        if mode == "rush tasks":
            return 2.0 if room in obs["task_rooms"] else 0.0
        if mode == "group up":
            return 1.2 if room in recent_rooms(obs) else (0.3 if room in obs["task_rooms"] else 0.0)
        if mode == "lurk":
            return 0.2 if room in recent_rooms(obs) else 0.0
        return (0.5 if mode == "ambush" else 1.0) if room in recent_rooms(obs, 25) else 0.0
    if kind == "wait":
        return {"work": -0.5, "group up": 0.2, "rush tasks": -1.5}.get(mode, 0.0)
    if kind == "kill":
        if mode == "hunt":
            return 2.5 if len(obs["prey"]) == 1 else 0.7
        if mode == "ambush":
            return 2.0 if len(obs["prey"]) <= 2 else 0.0
        return {"lurk": 1.0, "panic": 3.0}.get(mode, 0.0)
    if kind in ("sabotage", "lock"):
        if mode == "hunt" and kind == "lock":
            return 1.0
        return {"lurk": 0.3, "panic": 1.5}.get(mode, 0.0)
    return 0.0


class Switcher:
    def __init__(self, aggression, rng):
        self.aggression, self.rng = aggression, rng
        self.new_game()

    def new_game(self):
        # Fresh tactical thresholds each episode; aggression determines how early hunting starts.
        self.hunt_left = int(ROUND_TIME * min(0.95, 0.60 * self.aggression + self.rng.uniform(0.1, 0.3)))
        self.panic_heat = self.rng.choice([1, 2])
        self.rush_at = self.rng.randint(20, 40)

    def choose(self, obs, heat):
        if obs["role"] == "impostor":
            if obs["crew_alive"] <= obs["imps_alive"] + 1 or heat >= self.panic_heat:
                return "panic"
            if not obs["lights"]:
                return "ambush"
            return "hunt" if obs["time_left"] <= self.hunt_left else "lurk"
        if obs["time_left"] <= self.rush_at or len(obs["task_rooms"]) <= 1:
            return "rush tasks"
        if obs["kill_seen"] is not None or not obs["lights"] or (obs["meeting"] >= 1 and obs["crew_alive"] <= 3):
            return "group up"
        return "work"
