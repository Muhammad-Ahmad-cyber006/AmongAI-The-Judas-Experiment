from collections import defaultdict


class QTable:
    # Learned values for (situation, choice) pairs.

    def __init__(self, data=None):
        self.q = defaultdict(float, data or {})

    def pick(self, keys, rng, eps, bias=lambda key: 0.0):
        # Mostly the best choice (learned value + the character's bias), sometimes a random one.
        self.last_explored = rng.random() < eps
        if self.last_explored:
            return rng.choice(keys)
        score = {k: self.q.get(k, 0.0) + bias(k) for k in keys}
        best = max(score.values())
        return rng.choice([k for k in keys if score[k] >= best - 1e-9])

    def update(self, key, target, alpha):
        self.q[key] += alpha * (target - self.q[key])
