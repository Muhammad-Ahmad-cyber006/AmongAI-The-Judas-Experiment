# Monte Carlo-style episodic action-value learning, using discounted observed returns.

GAMMA = 0.995


class EpisodeLearner:
    def rewards(self, ch, game, p):
        # Sparse actual game events; task credit only for live, completed stages.
        w = ch.weights
        events = []
        death = None
        for e in game.feed:
            if e.kind in ("kill", "ejected") and e.target == p:
                death = e.tick
                events.append((e.tick, -w["survive"]))
            elif e.kind == "task_done" and e.who == p and death is None:
                events.append((e.tick, w["task"]))
            elif e.kind == "kill" and e.who == p:
                events.append((e.tick, w["kill"] * 2.5))
            elif e.kind in ("lights_off", "doors_locked") and e.who == p:
                events.append((e.tick, w["kill"] * 0.3))
        winner = game.state.result[0]
        role = "impostor" if p in game.imps else "crew"
        if winner != "draw":
            events.append((game.tick, w["win"] * (1.5 if role == "impostor" else 1) * (1 if winner == role else -1)))
        if game.state.alive[p]:
            events.append((game.tick, w["survive"]))
        return events

    @staticmethod
    def discounted(events, tick):
        return sum(r * GAMMA ** (t - tick) for t, r in events if t >= tick)

    def learn(self, ch, game, p):
        w = ch.weights
        role = "impostor" if p in game.imps else "crew"
        events = self.rewards(ch, game, p)
        for tick, key in ch.trace:
            ch.table.update(key, self.discounted(events, tick), ch.alpha)
        for m in game.meetings:
            tick, out = m["tick"], m["out"]
            # Credit each vote separately. Communication gets future outcome
            # credit, not a fabricated per-statement causal reward.
            future = self.discounted(events, tick)
            if m["no"] in ch.votes:
                key, target = ch.votes[m["no"]]
                if role == "crew":
                    r = w["vote"] if target in game.imps else -w["wrong"] if target is not None else 0
                else:
                    r = w["hidden"] if out is not None and out not in game.imps else -w["hidden"] if out in game.imps else 0
                ch.table.update(key, future + r, ch.alpha)
            for key in ch.talk.get(m["no"], []):
                ch.table.update(key, future, ch.alpha)
        return sum(r for _, r in events)
