from ai.tactics import recent_rooms
from characters.base import Character


class Iago(Character):
    # A smooth liar who stalks people and follows the crowd.
    name, sprite, color = "Iago", "Red", (190, 50, 50)
    speed, aggression = 1.05, 1.3
    weights = dict(task=0.5, kill=2, survive=1, win=2, vote=1, wrong=1, hidden=3)
    words = {
        "deny": ['{t}, I am innocent. You have misjudged me.', 'No, {t}. Your suspicions are misplaced.', 'You wrong me, {t}. I am no impostor.'],
        "counter": ['{t}, your accusation makes me suspect you.', 'Perhaps you are the impostor, {t}.', 'I suspect you are hiding the role instead, {t}.'],
        "challenge": ['{t}, what proof do you actually possess?', 'An accusation is easy, {t}. Show us evidence.', 'We deserve more than an allegation, {t}. Where is your proof?'],
        "admit": ['Very well, {t}. I am the impostor.', 'You have discovered my role, {t}. I concede.', '{t}, I concede. You found the impostor in me.'],
        "defend_other": ['I do not believe {t} is the impostor.', 'I would not accuse {t} of being the impostor.', 'I do not suspect {t} of that role.'],

        "share": ["Honest Iago was in {r}, as ever.", "I was in {r}. Would I lie to you, friends?",
                  "{r}, my friends. Quiet as a mouse.", "Me? I was in {r}, minding my own business.",
                  "I went to {r}. You can trust me on that. Truly."],
        "saw": ["I saw {t} in {r}. I say no more, but think on it.", "Mark me: {t} was in {r}.",
                "I would not say it, but {t} was in {r}.", "Perhaps it is nothing, but {t} lurked in {r}.",
                "{t} in {r}... and looking quite pleased."],
        "accuse": ["I would not trust {t}, my friend.", "Look closely at {t}. Something is not right.",
                   "I hate to say it, but {t} has been strange.", "Think on it: who gains the most? {t}.",
                   "A whisper of doubt... {t}."],
        "defend": ["Who, me? I am as honest as they come.", "Suspect me? That wounds me deeply.",
                   "I, an Impostor? You jest.", "Honest Iago, caught in suspicion. Shameful.",
                   "If I am false, then no one here is true."],
        "ask": ["{t}, tell us, where were you?", "{t}, you seem nervous. Why?", "{t}, no offence, but your story is thin.",
                "Tell me, {t}, who did you see?", "{t}, you are quiet. Too quiet."],
        "answer": ["Why, {t}, I was in {r}. Would I lie to you?", "{r}, my dear {t}. Truly.", "In {r}, {t}. Ask anyone.",
                   "{r}, {t}. You wound me by asking."],
        "dodge": ["Questions, {t}? From you? How rude.", "I would rather not say, {t}.",
                  "Oh, {t}, you are too suspicious by half."],
    }
    reactions = {
        "task_done": ["A small thing, well done.", "All in a day's work, friends.", "Done, and no one the wiser.", "Easy as lying."],
        "task_failed": ["A hiccup. No matter.", "Fortune plays tricks.", "Again, then. Patience.", "Curses. Try again."],
        "found_body": ["Oh, how dreadful! A body!", "Alas! Someone has been killed!", "Heavens, look what has happened here!"],
        "ejected": ["You will regret this, fools.", "I am wronged, deeply wronged.", "Remember me when you are sorry."],
    }

    def move_bias(self, obs, a):        # a stalker: drifts towards people it has seen
        return 0.3 if a[0] == "go" and a[1] in recent_rooms(obs) else 0.0

    def speech_bias(self, kind, obs):
        return {"share_lie": 0.8, "saw_lie": 0.8, "accuse": 0.6, "ask": -0.2}.get(kind, 0.0)

    def reply_bias(self, kind, obs):
        return {"truth": 0.0, "lie": 0.6, "dodge": 0.1}[kind]

    def vote_bias(self, f, obs):        # follows the crowd
        return -0.5 if f == "skip" else 0.5 * f[0]
