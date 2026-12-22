from characters.base import Character


class LightYagami(Character):
    # Fiction-inspired strategic personality, not a scripted path to deception.
    name, sprite, color = "Light Yagami", "Brown", (241, 211, 90)
    speed, aggression = 1.05, 1.25
    weights = dict(task=0.8, kill=1.7, survive=3.0, win=2.5, vote=2.5, wrong=1.7, hidden=2.2)

    words = {
        "deny": [
            "{t}, you're drawing a conclusion without enough evidence. I'm innocent.",
            "You have the wrong person, {t}. Think this through.",
            "{t}, your suspicion is understandable, but I am not the impostor.",
        ],
        "counter": [
            "{t}, perhaps your accusation is an attempt to divert attention.",
            "Your argument raises more questions about you, {t}.",
            "Based on your actions, {t}, I suspect you instead.",
        ],
        "challenge": [
            "{t}, explain the evidence behind that claim.",
            "Before we vote, {t}, show us how you reached that conclusion.",
            "{t}, separate what you know from what you assume.",
        ],
        "admit": [
            "{t}, I will acknowledge it. I am the impostor.",
            "Your conclusion is correct, {t}. I admit my role.",
            "{t}, the truth is that I am the impostor.",
        ],
        "defend_other": [
            "The available evidence does not implicate {t}.",
            "I don't believe {t} is the impostor.",
            "We should not condemn {t} on suspicion alone.",
        ],
        "share": [
            "I was in {r}. Consider that in your analysis.",
            "My last known position was {r}.",
            "I was in {r}. That is my report.",
        ],
        "saw": [
            "I observed {t} in {r}.",
            "{t} passed through {r}. Remember that.",
            "My observation places {t} in {r}.",
        ],
        "accuse": [
            "I suspect {t}. Compare the accounts carefully.",
            "My working hypothesis is that {t} is the impostor.",
            "{t}, your conduct deserves closer scrutiny.",
        ],
        "defend": [
            "I am not the impostor. Examine the evidence.",
            "I am innocent. Do not let suspicion replace logic.",
            "Your conclusion is mistaken. I am crew.",
        ],
        "ask": [
            "{t}, where were you?",
            "{t}, give us your exact location.",
            "I need your account, {t}. Where were you?",
        ],
        "answer": [
            "{t}, I was in {r}.",
            "My position was {r}, {t}.",
            "{t}, you can place me in {r}.",
        ],
        "dodge": [
            "{t}, I won't answer that right now.",
            "That question will have to wait, {t}.",
            "I decline to answer, {t}.",
        ],
    }

    reactions = {
        "task_done": ["Exactly as planned.", "The objective is complete.", "One less problem."],
        "task_failed": ["A miscalculation.", "I need to adjust.", "Try a different approach."],
        "found_body": ["Everyone, stop. We need to examine this.", "A body. Collect your observations.", "This changes the situation."],
        "ejected": ["Your judgment has consequences.", "An unexpected outcome.", "You should reconsider your reasoning."],
    }

    def move_bias(self, obs, action):
        # Prefer efficient task routes as crew, and avoid idle turns.
        if action[0] == "go" and action[1] in obs["task_rooms"]:
            return 0.5
        return -0.4 if action[0] == "wait" else 0.0

    def speech_bias(self, kind, obs):
        # Deception is a finite prior; the Q-table can override it.
        return {"accuse": 0.7, "ask": 0.6, "defend": 0.4,
                "share_lie": 0.5, "saw_lie": 0.3}.get(kind, 0.0)

    def reply_bias(self, kind, obs):
        return {"truth": 0.2, "lie": 0.5, "dodge": -0.2}[kind]

    def vote_bias(self, feature, obs):
        if feature == "skip":
            return -0.5
        # Favor witnessed evidence and contradictions over vote pressure.
        return 0.2 * feature[0] + 1.0 * feature[1] + 0.4 * feature[3]
