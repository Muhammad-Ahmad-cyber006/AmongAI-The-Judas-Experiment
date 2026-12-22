from ai.tactics import recent_rooms
from characters.base import Character
from core.messages import ACCUSE


class Elizabeth(Character):
    # Social and quick to judge. Likes company, trusts her first impression, hates to skip a vote.
    name, sprite, color = "Elizabeth", "Pink", (210, 100, 170)
    speed, aggression = 1.0, 1.0
    weights = dict(task=1, kill=1, survive=1, win=2, vote=2, wrong=0.5, hidden=1)
    words = {
        "deny": ['{t}, I am innocent, and I will not accept that accusation.', 'You are mistaken, {t}. I am no impostor.', '{t}, I know my own innocence.'],
        "counter": ['{t}, I have far greater reason to suspect you.', 'Your accusation makes you rather suspicious, {t}.', '{t}, I suspect that you are the impostor.'],
        "challenge": ['{t}, have you any evidence at all?', 'I would hear your reasons, {t}, before accepting that.', '{t}, your certainty requires an explanation.'],
        "admit": ['{t}, I shall not conceal it further. I am the impostor.', 'You are correct, {t}. I admit it.', '{t}, I admit the truth: I am the impostor.'],
        "defend_other": ['I see no reason to call {t} the impostor.', 'I am unconvinced that {t} is the impostor.', 'I do not share the suspicion of {t}.'],

        "share": ["I was in {r}. I have nothing to hide.", "{r}, and I am quite sure of it.",
                  "I was in {r}, thank you for asking.", "Why, in {r}, of course.",
                  "{r}. I always know where I have been."],
        "saw": ["I saw {t} in {r}. I noticed at once.", "{t} was in {r}. I thought it odd.",
                "I could not help noticing {t} in {r}.", "{t} in {r}. I do observe people.",
                "In {r}, I saw {t}. Make of that what you will."],
        "accuse": ["I have never trusted {t}. It is {t}.", "My first impression of {t} was right all along.",
                   "I am rarely wrong about people, and {t} is guilty.", "It is {t}. I am quite certain.",
                   "Do not look surprised. It is {t}."],
        "defend": ["How absurd. I am not the Impostor!", "You wrong me. I am innocent.",
                   "I am offended by the very idea.", "Me? Impossible. Look elsewhere.",
                   "I will not be accused on a whim."],
        "ask": ["{t}, I would like an honest answer.", "{t}, what were you doing?", "{t}, kindly explain yourself.",
                "{t}, you owe us the truth.", "{t}, I beg you, speak plainly."],
        "answer": ["I was in {r}, {t}, since you ask so plainly.", "{r}, {t}. I trust that settles it.",
                   "In {r}, {t}. Why do you ask?", "{r}. You may check, {t}."],
        "dodge": ["I refuse to be interrogated, {t}.", "You have no right to ask, {t}.", "I shall not dignify that, {t}."],
    }
    reactions = {
        "task_done": ["Quite satisfactory.", "That was easily done.", "There. Finished.", "Not so hard after all."],
        "task_failed": ["How vexing.", "Again, then.", "Pray, do not laugh.", "That was not my fault."],
        "found_body": ["Dear me, there is a body!", "Oh no! Someone is dead!", "Come at once, something terrible has happened!"],
        "ejected": ["How dare you. You are mistaken.", "You will be sorry for this.", "I am innocent, I tell you."],
    }

    def move_bias(self, obs, a):        # sociable
        return 0.3 if a[0] == "go" and a[1] in recent_rooms(obs) else 0.0

    def speech_bias(self, kind, obs):
        accused = any(m.kind == ACCUSE and m.target == obs["me"] for m in obs["chat"])
        return {"accuse": 0.7, "defend": 0.4 if accused else 0.0}.get(kind, 0.0)

    def reply_bias(self, kind, obs):
        return {"truth": 0.3, "lie": -0.5, "dodge": 0.2}[kind]       # proud: she does not like being questioned

    def vote_bias(self, f, obs):        # quick to judge
        return -0.8 if f == "skip" else (0.8 if f[0] >= 1 else 0.0)
