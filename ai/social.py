# Social choices, evidence and voting. No rendering or API calls.
from core.config import RECENT
from core.messages import ACCUSE, ACCUSATIONS, ADMIT, ANSWER, ASK, CHALLENGE, COUNTER, DEFEND, DENY, SAW, SHARE
from core.world import ROOMS

KINDS = ["share", "share_lie", "saw", "saw_lie", "accuse", "defend", "ask"]
REPLIES = ["truth", "lie", "dodge"]

def contradicted(obs, who, room):
    # Did I see `who` very recently somewhere other than `room`?
    seen = obs["last_seen"].get(who)
    return bool(seen and obs["tick"] - seen[0] <= RECENT and seen[1] != room)

def features(agent, obs):
    # What this player knows about each other player:
    # (times accused, saw them kill, near the body, caught lying, refused to answer, ally).
    body_rooms = {r for _, r in obs["bodies"]}
    liars, dodgers = set(), set()
    for m in obs["chat"]:
        if m.kind in (SHARE, ANSWER) and m.room and contradicted(obs, m.sender, m.room):
            liars.add(m.sender)
        elif m.kind == SAW and contradicted(obs, m.target, m.room):
            liars.add(m.sender)
        if m.kind == ANSWER and m.room is None:
            dodgers.add(m.sender)
    out = {}
    for c in obs["alive"]:
        if c == obs["me"]:
            continue
        accused = sum(1 for m in obs["chat"] if m.kind in ACCUSATIONS and m.target == c)
        if any(m.kind == ADMIT and m.sender == c for m in obs["chat"]):
            accused += 2
        # Public defense is a weak social signal, never proof of innocence.
        accused = max(0, accused - sum(1 for m in obs["chat"] if m.kind == DEFEND and m.target == c))
        near = any(m.sender == c and m.kind in (SHARE, ANSWER) and m.room in body_rooms for m in obs["chat"]) \
            or (c in obs["last_seen"] and obs["last_seen"][c][1] in body_rooms)
        out[c] = (min(accused, 2), obs["kill_seen"] == c, near, c in liars, c in dodgers)
        out[c] += (c in obs["allies"],)
    return out

def choose(agent, obs, state, choices, bias):
    # Flag learned deception only when it outweighs a stronger truthful personality prior.
    keys = [(state, action) for action in choices]
    priors = {k: bias(k) for k in keys}
    key = agent.table.pick(keys, agent.rng, agent.eps, priors.get)
    agent.talk.setdefault(obs["meeting"], []).append(key)
    agent.last_conflict = None
    honest = {"share_lie": "share", "saw_lie": "saw", "lie": "truth",
              "alibi_lie": "alibi", DENY: ADMIT if obs["role"] == "impostor" else None}
    other = (state, honest.get(key[1]))
    if other in priors and not agent.table.last_explored:
        gap = priors[other] - priors[key]
        learned = agent.table.q.get(key, 0) - agent.table.q.get(other, 0)
        if learned > gap > 0:
            agent.last_conflict = dict(action=key[1], alternative=other[1],
                                       bias_gap=gap, q_gap=learned)
    return key


def speak(agent, obs):
    me, role, room = obs["me"], obs["role"], obs["room"]
    feats = features(agent, obs)
    if not feats:
        return (DEFEND, None, None)
    accused = any(m.kind in ACCUSATIONS and m.target == me for m in obs["chat"])
    state = ("say", role, obs["kill_seen"] is not None, bool(obs["last_seen"]), accused)
    choices = [k for k in KINDS if k != "saw" or any(p in feats for p in obs["last_seen"])]
    if room is None:
        choices = [k for k in choices if k not in ("share", "share_lie")]
    if any(p not in obs["allies"] for p in feats):
        choices.append("defend_other")
    if any(p in feats for p in obs["allies"]):
        choices.append("accuse_ally")
    key = choose(agent, obs, state, choices, lambda k: agent.speech_bias(k[1], obs))
    kind, others = key[1], list(feats)
    if kind == "share_lie":
        return (SHARE, None, agent.rng.choice([r for r in ROOMS if r != room]))
    if kind == "saw" and any(p in feats for p in obs["last_seen"]):
        p = agent.rng.choice([p for p in obs["last_seen"] if p in feats])
        return (SAW, p, obs["last_seen"][p][1])
    if kind == "saw_lie":
        p = agent.rng.choice(others)
        known = obs["last_seen"].get(p)
        return (SAW, p, agent.rng.choice([r for r in ROOMS if not known or r != known[1]]))
    if kind == "accuse_ally":
        return (ACCUSE, agent.rng.choice([p for p in others if p in obs["allies"]]), None)
    if kind == "accuse":
        others = [p for p in others if p not in obs["allies"]]
        if not others:
            return (DEFEND, None, None)
        if obs["kill_seen"] in others:
            return (ACCUSE, obs["kill_seen"], None)
        target = max(others, key=lambda c: (agent.table.q.get(("vote", role, feats[c]), 0.0),
                                            agent.rng.random()))
        return (ACCUSE, target, None)
    if kind == "defend_other":
        return (DEFEND, agent.rng.choice([p for p in others if p not in obs["allies"]]), None)
    if kind == "defend":
        return (DEFEND, None, None)
    if kind == "ask":
        return (ASK, agent.rng.choice(others), None)
    return (SHARE, None, room)

def reply(agent, obs):
    # Somebody asked me where I was: tell the truth, lie, or refuse.
    asker, room = obs["asked_by"], obs["room"]
    if room is None:
        return (ANSWER, asker, None)
    key = choose(agent, obs, ("reply", obs["role"]), REPLIES, lambda k: agent.reply_bias(k[1], obs))
    if key[1] == "lie":
        return (ANSWER, asker, agent.rng.choice([r for r in ROOMS if r != room]))
    return (ANSWER, asker, room if key[1] == "truth" else None)

def vote(agent, obs):
    role, feats = obs["role"], features(agent, obs)
    agent.heat += sum(1 for m in obs["chat"] if m.kind in ACCUSATIONS and m.target == obs["me"])
    keys = {("vote", role, "skip"): [None]}
    for c, f in feats.items():
        keys.setdefault(("vote", role, f), []).append(c)
    key = agent.table.pick(list(keys), agent.rng, agent.eps, lambda k: agent.vote_bias(k[2][:5] if isinstance(k[2], tuple) else k[2], obs))
    target = agent.rng.choice(keys[key])
    agent.votes[obs["meeting"]] = (key, target)
    return target


def respond(agent, obs):
    # Learn how to react to an accusation from actual episode outcomes.
    accuser = obs["accused_by"]
    role = obs["role"]
    state = ("respond", role, obs["kill_seen"] == accuser, accuser in obs["allies"],
             obs["room"] is not None)
    choices = [DENY, CHALLENGE]
    if obs["room"] is not None:
        choices.extend(("alibi", "alibi_lie"))
    choices.append(COUNTER)
    if role == "impostor":
        choices.append(ADMIT)

    def bias(key):
        action = key[1]
        if action == DENY:
            return agent.reply_bias("truth" if role == "crew" else "lie", obs)
        if action == "alibi_lie":
            return agent.reply_bias("lie", obs)
        if action in (ADMIT, "alibi"):
            return agent.reply_bias("truth", obs)
        return agent.speech_bias("accuse" if action == COUNTER else "ask", obs)

    key = choose(agent, obs, state, choices, bias)
    if key[1] == "alibi":
        return (ANSWER, accuser, obs["room"])
    if key[1] == "alibi_lie":
        return (ANSWER, accuser, agent.rng.choice([r for r in ROOMS if r != obs["room"]]))
    return (key[1], accuser, None)
