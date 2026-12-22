from characters.base import Character


class Chief(Character):
    # A calm super soldier in a green suit. Fast, tactical, terse and always on the move. Reports like it is a mission.
    name, sprite, color = "Chief", "Green", (90, 170, 90)
    speed, aggression = 1.15, 1.0
    weights = dict(task=1.5, kill=1, survive=1.5, win=2.5, vote=2, wrong=1, hidden=1)
    words = {
        "deny": ["Negative, {t}. I'm not the impostor.", "{t}, incorrect identification. I'm crew.", '{t}, accusation denied. I am crew.'],
        "counter": ["{t}, you're now my suspect.", "My assessment is that you're the impostor, {t}.", '{t}, I identify you as a suspect.'],
        "challenge": ['{t}, confirm your evidence.', 'State your observations, {t}.', '{t}, report your supporting evidence.'],
        "admit": ['Confirmed, {t}. I am the impostor.', '{t}, my role is compromised. I admit it.', '{t}, confirmed. I am the impostor.'],
        "defend_other": ["I don't assess {t} as the impostor.", 'My assessment clears {t} of the impostor role.', 'I do not identify {t} as the impostor.'],

        "share": ["Sector {r}. All quiet.", "I was in {r}. Sweeping the area.", "Position: {r}. No contact.",
                  "{r}. I checked the perimeter.", "Holding in {r}, standing by."],
        "saw": ["Contact. {t}, in {r}.", "I tracked {t} to {r}.", "Visual on {t}. Location: {r}.",
                "{t} was in {r}. Confirmed.", "Spotted {t} near {r}. Noted."],
        "accuse": ["Intel says {t}. I trust my gut.", "Target identified: {t}.", "{t} is the hostile. Prove me wrong.",
                   "Evidence is thin, but it is {t}.", "I am calling it. {t}."],
        "defend": ["I am clean. I am no Impostor.", "Check my record. I am clean.", "Negative. Not me.",
                   "Stand down. I am on your side.", "I have been on task the whole time."],
        "ask": ["{t}, report your position.", "{t}, where were you? Status.", "{t}, I need answers. Now.",
                "{t}, give me your location.", "{t}, talk to me."],
        "answer": ["Position was {r}, {t}. Copy?", "{r}, {t}. That is my report.", "I was in {r}, {t}. Nothing more.", "{r}. Roger, {t}."],
        "dodge": ["Classified, {t}.", "No comment, {t}.", "Not answering that, {t}."],
    }
    reactions = {
        "task_done": ["Task complete.", "Objective cleared.", "Done. Moving out.", "One down."],
        "task_failed": ["Setback. Retrying.", "That did not go to plan.", "Adapt and retry.", "Again."],
        "found_body": ["Man down! We have a body!", "Contact! Someone is dead.", "Regroup. We have a casualty."],
        "ejected": ["Bad call. You will regret it.", "I will be watching from out there.", "Mistake. You ejected a friendly."],
    }

    def move_bias(self, obs, a):        # always moving, sweeps rooms it has not checked
        new = 0.3 if a[0] == "go" and a[1] not in self.visited else 0.0
        return new + (0.3 if a[0] == "go" and a[1] in obs["task_rooms"] else 0.0) - (0.6 if a[0] == "wait" else 0.0)

    def speech_bias(self, kind, obs):
        return {"saw": 0.5, "accuse": 0.3, "share_lie": -0.5}.get(kind, 0.0)

    def reply_bias(self, kind, obs):
        return {"truth": 0.8, "lie": -0.5, "dodge": 0.1}[kind]

    def vote_bias(self, f, obs):        # mission first: decisive, uses every clue
        return -0.6 if f == "skip" else 0.5 * (f[1] or f[2] or f[3]) + 0.3 * f[4]
