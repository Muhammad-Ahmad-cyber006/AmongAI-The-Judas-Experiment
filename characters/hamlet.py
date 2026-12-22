from ai.tactics import recent_rooms
from characters.base import Character


class Hamlet(Character):
    # Slow, suspicious and hesitant. Avoids people, asks questions, prefers not to vote at all.
    name, sprite, color = "Hamlet", "Black", (130, 130, 160)
    speed, aggression = 0.85, 0.6
    weights = dict(task=1, kill=1, survive=3, win=1, vote=1.5, wrong=2, hidden=1)
    words = {
        "deny": ['{t}, I am not the impostor, though you doubt me.', 'No, {t}. Your suspicion falls upon the wrong person.', '{t}, I deny the charge; I am no impostor.'],
        "counter": ['Perhaps you are the impostor, {t}.', '{t}, is it not your conduct that deserves suspicion?', 'I suspect you, {t}, of bearing that role.'],
        "challenge": ['{t}, on what certainty do you rest that claim?', 'What proof have you, {t}, beyond your doubt?', '{t}, what grounds have we for such a judgment?'],
        "admit": ['{t}, I cannot deny it. I am the impostor.', 'I confess, {t}. My role is the impostor.', '{t}, I confess that I am the impostor.'],
        "defend_other": ['I doubt that {t} is the impostor.', 'I do not think the impostor is {t}.', 'My doubts about that charge favor {t}.'],

        "share": ["I was in {r}... or so I believe.", "In {r}. But who can be certain?",
                  "I wandered to {r}. Alone with my thoughts.", "{r}. I think. The mind plays tricks.",
                  "I was in {r}. It matters little."],
        "saw": ["I saw {t} in {r}. Or did my mind deceive me?", "{t} in {r}. Something is rotten here.",
                "I thought I saw {t} in {r}. A shadow, perhaps.", "{t}, in {r}. Why? Why there?",
                "{t} was in {r}. I cannot unsee it."],
        "accuse": ["Can it be {t}? I fear it is.", "I suspect {t}. And yet, who can know?", "It is {t}. God help us all.",
                   "My doubts all point to {t}.", "Is it {t}? It must be {t}."],
        "defend": ["I am not the Impostor. Or am I doubting myself?", "Not I. Surely not I.",
                   "Suspect me if you must, but I am innocent.", "I would sooner doubt the stars than my own heart.",
                   "I am no Impostor. I am only tired."],
        "ask": ["{t}, where were you? Speak.", "{t}... I cannot trust my own eyes. Tell me.",
                "{t}, tell me true, were you there?", "{t}, what are you hiding?", "{t}, answer me, if you dare."],
        "answer": ["I was in {r}, {t}. Or so I believe.", "{r}. Does it matter, {t}?", "In {r}, {t}, alone with my thoughts.",
                   "{r}, {t}. I think."],
        "dodge": ["I know not what to say, {t}.", "Why do you ask me, {t}? Why?", "Speak no more of it, {t}."],
    }
    reactions = {
        "task_done": ["Done. Does it matter?", "One more task. To what end?", "It is finished.", "At least that is certain."],
        "task_failed": ["Of course it failed.", "Again, and again.", "Even this defeats me.", "Alas."],
        "found_body": ["A body... oh, how heavy the air!", "Someone is dead. I knew it.", "Come, see. Something is rotten."],
        "ejected": ["Then the rest is silence.", "You are making a grave mistake.", "I leave you to your doubts."],
    }

    def move_bias(self, obs, a):        # hesitates, and keeps away from people
        if a[0] == "wait":
            return 0.5
        return -0.3 if a[0] == "go" and a[1] in recent_rooms(obs) else 0.0

    def speech_bias(self, kind, obs):
        return {"ask": 0.6, "defend": 0.5}.get(kind, 0.0)

    def reply_bias(self, kind, obs):
        return {"truth": 0.2, "lie": -0.5, "dodge": 0.4}[kind]

    def vote_bias(self, f, obs):
        return 0.2 if f == "skip" else (0.3 if f[2] else 0.0)
