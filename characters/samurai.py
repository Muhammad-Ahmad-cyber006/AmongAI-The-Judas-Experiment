from characters.base import Character


class Samurai(Character):
    # A stoic warrior bound by honor. Never lies, speaks in short sentences, acts decisively on evidence.
    name, sprite, color = "Samurai", "Purple", (150, 80, 170)
    speed, aggression = 1.1, 1.1
    weights = dict(task=1, kill=1.5, survive=1, win=2, vote=2, wrong=1.5, hidden=1.5)
    words = {
        "deny": ['{t}, I am innocent. My word stands.', 'You mistake me, {t}. I am no impostor.', '{t}, I deny it. I am innocent.'],
        "counter": ['{t}, I suspect you instead.', '{t}, your conduct brings suspicion upon you.', "{t}, I believe you bear the impostor's role."],
        "challenge": ['{t}, show your evidence.', 'An accusation demands proof, {t}.', '{t}, speak of what you witnessed.'],
        "admit": ['{t}, I will not lie. I am the impostor.', 'I acknowledge my role, {t}. I am the impostor.', '{t}, I accept the truth. I am the impostor.'],
        "defend_other": ['I do not judge {t} to be the impostor.', 'I do not believe {t} bears that role.', 'I find no reason to call {t} an impostor.'],

        "share": ["I was in {r}. I speak plainly.", "My post was {r}. Nothing more.", "I stood watch in {r}.",
                  "{r}. A warrior keeps no secrets.", "I walked the halls of {r}."],
        "saw": ["I saw {t} in {r}. I saw clearly.", "{t} passed through {r}. I marked it.", "In {r}, I witnessed {t}.",
                "{t} was in {r}. I do not mistake faces.", "My eyes caught {t} in {r}."],
        "accuse": ["{t}, your conduct lacks honor. I accuse you.", "It is {t}. A blade does not lie, and neither do I.",
                   "I name {t}. Answer me.", "{t} hides behind words. I see you.", "The signs point to {t}. I will not look away."],
        "defend": ["I have no stain on my honor. I am no Impostor.", "To accuse me is to insult me.",
                   "I am not the Impostor. My word is my blade.", "Doubt me, then look at the facts.", "I stand innocent."],
        "ask": ["{t}, state where you stood.", "{t}, speak. Silence is not an answer.", "{t}, I ask once. Where were you?",
                "{t}, face me and answer.", "{t}, explain yourself."],
        "answer": ["I stood in {r}, {t}. That is the truth.", "{r}, {t}. I do not lie.",
                   "In {r}, {t}. Ask again and my answer is the same.", "{r}. Is that clear, {t}?"],
        "dodge": ["I will not answer such a question, {t}.", "Hm. Not today, {t}.", "Silence, {t}. It is my right."],
    }
    reactions = {
        "task_done": ["Done. Next.", "Duty fulfilled.", "One task closer.", "Clean work."],
        "task_failed": ["A poor stroke. Again.", "I will not fail twice.", "Patience. Again.", "Discipline. Try again."],
        "found_body": ["A comrade has fallen! Come!", "Dishonor. A killer is among us.", "Gather. There is a body."],
        "ejected": ["You have cut down the wrong man.", "I accept this. But you are wrong.", "My honor is clean."],
    }

    def move_bias(self, obs, a):        # walks with purpose, never idles
        if a[0] == "go" and a[1] in obs["task_rooms"]:
            return 0.4
        return -0.4 if a[0] == "wait" else 0.0

    def speech_bias(self, kind, obs):   # honor: no lies
        return {"share_lie": -3.0, "saw_lie": -3.0, "accuse": 0.4, "ask": 0.3}.get(kind, 0.0)

    def reply_bias(self, kind, obs):
        return {"truth": 1.2, "lie": -3.0, "dodge": -0.3}[kind]

    def vote_bias(self, f, obs):        # decisive: acts on evidence, hates to skip
        if f == "skip":
            return -0.8
        return 0.6 * (f[1] or f[2] or f[3])
