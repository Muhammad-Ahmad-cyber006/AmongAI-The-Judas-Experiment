from characters.base import Character


class Sparrow(Character):
    # The fast, unpredictable wanderer. Loves new places, dodges questions, never votes the same way twice.
    name, sprite, color = "Sparrow", "Blue", (70, 150, 210)
    speed, aggression = 1.25, 1.1
    weights = dict(task=0.3, kill=1, survive=3, win=1, vote=1, wrong=1, hidden=2)
    words = {
        "deny": ["{t}, you've got the wrong sailor. I'm no impostor.", 'Not me, {t}. Try another suspect.', "{t}, I'm innocent of that charge."],
        "counter": ["Now I'm wondering whether you're the impostor, {t}.", '{t}, my suspicion has rather neatly turned toward you.', "{t}, I reckon you're the impostor."],
        "challenge": ['Hold on, {t}. What have you actually seen?', 'Proof first, {t}. Accusations later.', "{t}, where's the evidence for that little theory?"],
        "admit": ["Well, {t}, you've caught me. I am the impostor.", "Fine, {t}. I'll admit my role.", 'All right, {t}. My secret is out: impostor.'],
        "defend_other": ["{t} doesn't strike me as the impostor.", "I'd say {t} isn't our impostor.", "I'm not betting on {t} being the impostor."],

        "share": ["Me? {r}, savvy?", "I was in {r}. Probably.", "{r}, mate. Or somewhere near it.",
                  "Right, {r}. Yes. That sounds right.", "I was in {r}. Do not ask me for proof."],
        "saw": ["Saw {t} in {r}. Or was it the rum?", "{t} in {r}, I would swear on me ship.",
                "Spotted {t} near {r}. Shifty, that one.", "{t}, in {r}, doing a bit of nothing.",
                "I saw {t} in {r}, and they winked at me."],
        "accuse": ["Call it a hunch: {t}.", "It is {t}, mate. Trust me.", "My gut says {t}. And my gut is rarely wrong.",
                   "Savvy? {t}. Obviously {t}.", "Bet me a bottle it is {t}."],
        "defend": ["I am a good pirate, not an Impostor.", "Not me, mate. Never me.", "I would never. Well, not today.",
                   "Me, an Impostor? I am far too charming.", "Wrong ship, mate."],
        "ask": ["{t}, where were ye, mate?", "{t}, care to explain?", "{t}, what is the story, then?",
                "{t}, why the funny look?", "Out with it, {t}."],
        "answer": ["{r}, {t}, savvy?", "I was in {r}, mate. Probably.", "{r}. Why, did ye lose something, {t}?",
                   "In {r}, {t}. Scout's honour."],
        "dodge": ["Ask me no questions, {t}.", "That is a secret, {t}, mate.", "Eh? Did not hear ye, {t}."],
    }
    reactions = {
        "task_done": ["Easy as pie, mate.", "Done and dusted.", "And that is how it is done.", "Bit of luck, that."],
        "task_failed": ["Blasted thing.", "Try again, as they say.", "It moved. I swear it moved.", "Not a problem. Not a problem at all."],
        "found_body": ["Oi! There is a body here!", "Well, that is bad for business.", "Someone is dead, mates. Come see."],
        "ejected": ["You will rue the day, mates.", "Worst. Decision. Ever.", "I regret nothing... but you are wrong."],
    }

    def move_bias(self, obs, a):        # drawn to rooms it has not been in, with some random wobble
        new = 0.6 if a[0] == "go" and a[1] not in self.visited else 0.0
        return new + self.rng.uniform(-0.4, 0.4)

    def speech_bias(self, kind, obs):
        return {"defend": 0.5, "share_lie": 0.4, "ask": 0.3}.get(kind, 0.0)

    def reply_bias(self, kind, obs):
        return {"truth": 0.0, "lie": 0.4, "dodge": 0.5}[kind]

    def vote_bias(self, f, obs):
        return (0.2 if f == "skip" else 0.0) + self.rng.uniform(-0.3, 0.3)
