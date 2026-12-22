# Evaluate copies of the learned policies without changing training state.
from collections import Counter, defaultdict

from ai.learning import EpisodeLearner
from ai.qtable import QTable
from characters import build_team
from core.game import Game
from research.metrics import episode_metrics


def evaluate(team, n, base=1_000_000, seed=0):
    totals, outcomes = defaultdict(Counter), Counter()
    learner = EpisodeLearner()
    tables = [dict(c.table.q) for c in team]
    for i in range(n):
        clones = build_team(seed + i * 31, [QTable(q) for q in tables])
        game = Game(clones, base + i)
        game.play()
        outcomes[game.result[0]] += 1
        for name, role, stats in episode_metrics(game, clones, learner):
            totals[name, role].update(stats)
    return outcomes, totals
