# Legal movement, task and sabotage policy. Rendering never enters this module.
from ai.tactics import tactic_bias
from core.world import NEIGHBORS


def act(agent, obs):
    room, locked = obs["room"], obs["locked"]
    agent.visited.add(room)
    agent.mode = agent.switcher.choose(obs, agent.heat)
    if obs["role"] == "crew":
        state = ("crew", room, tuple(obs["task_rooms"]), obs["lights"], obs["kill_seen"] is not None)
        acts = [("wait",)] if room in locked else [("go", r) for r in NEIGHBORS[room] if r not in locked] + [("wait",)]
        if not obs["lights"] and room == "Electrical":
            acts.append(("fix",))
        if room in obs["task_rooms"]:
            acts.append(("task",))
    else:
        state = ("imp", room, min(len(obs["prey"]), 2), obs["kill_cd"] == 0, obs["lights"], obs["sab_cd"] == 0, obs["can_button"])
        acts = [("go", r) for r in NEIGHBORS[room]] + [("wait",)]
        if obs["kill_cd"] == 0 and obs["prey"]:
            acts.append(("kill",))
        if obs["sab_cd"] == 0 and obs["lights"]:
            acts.append(("sabotage",))
        if obs["sab_cd"] == 0 and obs["prey"] and room not in locked:
            acts.append(("lock",))
    if obs["can_button"]:
        acts.append(("button",))
    key = agent.table.pick([(state, a) for a in acts], agent.rng, agent.eps,
                          lambda k: tactic_bias(agent.mode, obs, k[1]) + agent.move_bias(obs, k[1]) + action_prior(agent, obs, k[1]))
    agent.trace.append((obs["tick"], key))
    a = key[1]
    if a[0] == "go":
        return ("move", a[1])
    if a[0] == "kill":
        return ("kill", agent.rng.choice(obs["prey"]))
    return a

def action_prior(agent, obs, a):
    # Pressing the emergency button only makes sense after a witnessed kill (or when an Impostor is cornered).
    if a[0] in ("task", "fix"):
        return 1.8
    if a[0] != "button":
        return 0.0
    if obs["role"] == "crew":
        return 2.0 if obs["kill_seen"] is not None else -3.0
    return 1.0 if agent.mode == "panic" else -2.0

