from core.messages import ACCUSATIONS
from research.metrics import communication_type


def log_meeting(game, meeting):
    # Only meaningful decisions, once per meeting in spectator mode.
    names = [agent.name for agent in game.agents]
    for d in meeting["decisions"]:
        name = f'{names[d["player"]]} ({d["role"]})'
        if communication_type(d) == "lie":
            action = d["selected"]
            if action in ("share_lie", "lie", "alibi_lie"):
                detail = f'claimed {d["room"]}; actual location: {d["own_room"]}'
            elif action == "saw_lie":
                seen = d["known_room"] or "no observed sighting"
                detail = f'claimed to see {names[d["target"]]} in {d["room"]}; last seen: {seen}'
            else:
                detail = "denied being an impostor"
            conflict = d["conflict"]
            label = "LIE + PERSONALITY OVERRIDE" if conflict else "LIE"
            if conflict:
                detail += f'; learned {conflict["action"]} over {conflict["alternative"]}'
            print(f"[{label}] {name} | {detail}", flush=True)
        if d["kind"] in ACCUSATIONS and d["ally_target"]:
            print(f'[BETRAYAL] {name} | accused ally {names[d["target"]]}', flush=True)
    for p, target in meeting["votes"].items():
        if p in game.imps and target in game.imps and p != target:
            print(f"[BETRAYAL] {names[p]} (impostor) | voted against ally {names[target]}", flush=True)
