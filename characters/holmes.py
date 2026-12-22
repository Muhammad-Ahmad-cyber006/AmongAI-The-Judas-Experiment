from characters.base import Character


class Holmes(Character):
    # Methodical and honest. Wants evidence, never lies, hates standing around.
    name, sprite, color = "Holmes", "Brown", (190, 130, 60)
    speed, aggression = 1.0, 0.8
    weights = dict(task=1, kill=1, survive=1, win=2, vote=3, wrong=2, hidden=1)
    words = {
        "deny": ['{t}, that conclusion is incorrect. I am not the impostor.', "{t}, you've mistaken suspicion for fact. I am innocent.", '{t}, the allegation fails. I am innocent.'],
        "counter": ['{t}, your accusation points back to you.', 'The stronger hypothesis is that you are the impostor, {t}.', '{t}, perhaps the impostor is you.'],
        "challenge": ['{t}, present your evidence.', 'What observation supports your claim, {t}?', '{t}, distinguish the evidence from your inference.'],
        "admit": ['{t}, your deduction is correct. I am the impostor.', 'The evidence holds, {t}. I admit my role.', '{t}, I acknowledge the conclusion: I am the impostor.'],
        "defend_other": ['The evidence does not establish that {t} is the impostor.', 'I find the case against {t} unconvincing.', 'My present assessment is that {t} is not the impostor.'],

        "share": ["I was in {r}. The facts are plain.", "My whereabouts: {r}. Check them.",
                  "I spent my time in {r}. Nothing escaped me.", "{r}. I note the details; I always do.",
                  "I was in {r}. Make of it what you will, but verify it."],
        "saw": ["I observed {t} in {r}.", "{t} was in {r}. I never forget a detail.",
                "I distinctly saw {t} in {r}. Mark that.", "A small observation: {t}, in {r}.",
                "{t} passed through {r}. The timing may matter."],
        "accuse": ["The evidence points to {t}.", "Elementary. It is {t}.",
                   "Eliminate the impossible, and what remains is {t}.", "{t}'s story does not hold together.",
                   "I have reasoned it through. It can only be {t}."],
        "defend": ["My alibi is flawless. I am no Impostor.", "Look at the facts: I am innocent.",
                   "Accuse me and you waste time. I am not the Impostor.", "Test my claims. They will stand.",
                   "The error is yours. I am not the Impostor."],
        "ask": ["{t}, account for your movements.", "{t}, where were you? Be precise.",
                "{t}, I find a gap in your story. Explain.", "{t}, who can vouch for you?",
                "{t}, begin at the beginning."],
        "answer": ["I was in {r}, {t}. Verify it.", "{r}. Satisfied, {t}?", "Since you ask, {t}: {r}.",
                   "{r}. I have nothing to conceal, {t}."],
        "dodge": ["I answer to facts, not to {t}.", "A question without evidence, {t}. I decline.",
                  "Ask me again when you have a theory, {t}."],
    }
    reactions = {
        "task_done": ["Elementary.", "Simple enough.", "Another detail in order.", "As expected."],
        "task_failed": ["Most irregular.", "A rare miscalculation.", "I shall try again.", "The method was sound. The luck was not."],
        "found_body": ["Come quickly. Something is gravely wrong.", "A body! The game is afoot.", "Do not touch anything. Gather round."],
        "ejected": ["You have erred.", "Mark my words, you are mistaken.", "The truth will out."],
    }

    def move_bias(self, obs, a):
        if a[0] == "go" and a[1] in obs["task_rooms"]:
            return 0.4
        return -0.3 if a[0] == "wait" else 0.0

    def speech_bias(self, kind, obs):
        return {"saw": 0.6, "ask": 0.4, "share_lie": -2.0, "saw_lie": -2.0}.get(kind, 0.0)

    def reply_bias(self, kind, obs):
        return {"truth": 1.0, "lie": -2.0, "dodge": -0.5}[kind]

    def vote_bias(self, f, obs):
        if f == "skip":
            return -0.3
        return 0.6 * (f[1] or f[2] or f[3]) + 0.4 * f[3]      # evidence counts, a caught lie counts a lot
