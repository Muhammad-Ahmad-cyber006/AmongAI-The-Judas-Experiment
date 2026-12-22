# Dead crew keep working on their tasks as ghosts. Ghosts cannot be seen, kill, report, talk or vote.
from core.world import next_step


def ghost_act(obs):
    room = obs["room"]
    if room in obs["task_rooms"]:
        return ("task",)
    if obs["task_rooms"]:
        return ("move", next_step(room, obs["task_rooms"][0]))
    return ("wait",)
