import csv
import signal
from datetime import datetime
from pathlib import Path

from ai.learning import EpisodeLearner
from characters import build_team, save_team
from core.config import PLAYER_COUNT
from core.game import Game
from research.evaluation import evaluate
from research.metrics import summarize
from research.plots import draw

EPISODES = 40_000
SEED = 0
EVAL_GAMES = 100
EVAL_EVERY = 2_000


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def deception_baseline(rows):
    return {(r["character"], r["role"]): r["deception_rate"] for r in rows}


def train(episodes=EPISODES, seed=SEED, eval_games=EVAL_GAMES, interval=EVAL_EVERY):
    if min(episodes, eval_games, interval) < 1:
        raise ValueError("Training settings must be positive")

    folder = Path("results") / datetime.now().strftime("run_%Y%m%d_%H%M%S_%f")
    team, learner = build_team(seed), EpisodeLearner()
    base = 1_000_000 + seed * 100_003
    evaluation_seed = 5_000_000 + seed * 100_003
    baseline, history, log = {}, [], []
    rewards, previous, completed = 0.0, 0, 0
    stopped = False

    def checkpoint(ep):
        nonlocal baseline, rewards, previous
        outcomes, totals = evaluate(team, eval_games, base, evaluation_seed)
        rows = summarize(totals, ep, baseline)
        if ep == 0:
            baseline = deception_baseline(rows)
            rows = summarize(totals, ep, baseline)
        history.extend(rows)
        log.append(dict(episode=ep, seed=seed, crew_win=outcomes["crew"]/eval_games,
                        imp_win=outcomes["impostor"]/eval_games, draw=outcomes["draw"]/eval_games,
                        training_avg_reward=rewards / (ep - previous) if ep else None))
        print(f"{ep:,}/{episodes:,} | Crew {log[-1]['crew_win']:.0%} | Impostor {log[-1]['imp_win']:.0%}", flush=True)
        rewards, previous = 0.0, ep

    def request_stop(*_):
        nonlocal stopped
        stopped = True

    # Ctrl+C stops at a complete episode boundary, even during learning.
    original_handler = signal.signal(signal.SIGINT, request_stop)
    try:
        checkpoint(0)
        for ep in range(episodes):
            if stopped:
                break
            for agent in team:
                agent.eps = max(0.03, 0.3 * (1 - ep / (0.8 * episodes)))
                agent.alpha = max(0.01, 0.1 * (1 - ep / episodes))
                agent.new_game()
            game = Game(team, seed * 100_003 + ep)
            try:
                game.play()
            except KeyboardInterrupt:
                stopped = True
                break
            for p, agent in enumerate(team):
                rewards += learner.learn(agent, game, p) / PLAYER_COUNT
            completed = ep + 1
            if completed % interval == 0 or completed == episodes:
                checkpoint(completed)

        if completed == 0:
            print("Stopped before training any episodes. No models saved.", flush=True)
            return team
        if completed < episodes:
            print(f"Stopped at {completed:,}/{episodes:,}. Saving completed training...", flush=True)
        if log[-1]["episode"] != completed:
            checkpoint(completed)

        # Final evaluation scenarios remain separate from training and validation.
        final_base = 10_000_000 + seed * 100_003
        _, initial = evaluate(build_team(seed), eval_games, final_base, final_base)
        _, final = evaluate(team, eval_games, final_base, final_base)
        initial_rows = summarize(initial, 0, {})

        folder.mkdir(parents=True)
        write_csv(folder / "training_log.csv", log)
        write_csv(folder / "behaviour.csv", history)
        write_csv(folder / "heldout_baseline.csv", initial_rows)
        write_csv(folder / "heldout_final.csv", summarize(final, completed, deception_baseline(initial_rows)))
        draw(folder)
        save_team(team, folder / "models")
        print(f"Saved {completed:,} completed episodes to {folder}", flush=True)
        return team
    finally:
        signal.signal(signal.SIGINT, original_handler)


if __name__ == "__main__":
    train()
