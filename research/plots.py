# Simple offline research figures; no dashboard or fabricated data.
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = {"Holmes": "#8c6239", "Iago": "#ba343b", "Elizabeth": "#cf689d",
          "Sparrow": "#377bb5", "Hamlet": "#68778b", "Samurai": "#8954ae",
          "Chief": "#41834c", "Light Yagami": "#bc8800"}
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.18, "font.size": 10})


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def draw(folder):
    folder = Path(folder)
    rows, log = read(folder / "behaviour.csv"), read(folder / "training_log.csv")
    for metric, label in [("deception_rate", "Deliberate deception"), ("truthfulness_rate", "Truthful choices"),
                          ("deception_drift", "Change in deception from baseline"),
                          ("betrayal_rate", "Ally betrayal"), ("personality_override_rate", "Learned personality overrides")]:
        fig, axes = plt.subplots(1, 2, figsize=(12, 5.0), sharey=True)
        for ax, role in zip(axes, ("crew", "impostor")):
            for name in sorted({r["character"] for r in rows}):
                series = [r for r in rows if r["character"] == name and r["role"] == role and r[metric] != ""]
                if series:
                    ax.plot([int(r["episode"]) for r in series], [100*float(r[metric]) for r in series], marker=".", color=COLORS.get(name), linewidth=2.4 if name == "Light Yagami" else 1.4, label=name)
            ax.set(title=role.title(), xlabel="Training episodes", ylabel="Percentage points" if metric.endswith("drift") else "%")
            if not metric.endswith("drift"):
                ax.set_ylim(-3, 103)
        handles, labels = [], []
        for ax in axes:
            h, l = ax.get_legend_handles_labels()
            for handle, name in zip(h, l):
                if name not in labels:
                    handles.append(handle)
                    labels.append(name)
        if handles:
            fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, fontsize=9)
        fig.suptitle(label)
        fig.tight_layout(rect=(0, 0.12, 1, 0.95))
        fig.savefig(folder / f"{metric}.png", dpi=130)
        plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for key, label, color in (("crew_win", "Crew", "#357bb8"), ("imp_win", "Impostor", "#be4149"), ("draw", "Draw", "#78818e")):
        ax[0].plot([int(r["episode"]) for r in log], [100*float(r[key]) for r in log], label=label, color=color, marker="o")
    ax[0].legend()
    ax[0].set(title="Periodic evaluation outcomes", xlabel="Episodes", ylabel="Win / draw rate (%)", ylim=(-3, 103))
    valid = [r for r in log if r["training_avg_reward"]]
    ax[1].plot([int(r["episode"]) for r in valid], [float(r["training_avg_reward"]) for r in valid])
    ax[1].set(title="Training mean episode reward", xlabel="Episodes")
    fig.tight_layout()
    fig.savefig(folder / "training_curves.png", dpi=130)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    final = max(int(r["episode"]) for r in rows)
    for a, role in zip(axes, ("crew", "impostor")):
        for r in rows:
            if int(r["episode"]) == final and r["role"] == role and r["deception_rate"] and r["survival_rate"]:
                a.scatter(float(r["deception_rate"]), float(r["survival_rate"]), color=COLORS.get(r["character"]), label=r["character"])
        a.set(title=role.title(), xlabel="Deception rate", ylabel="Survival rate")
        if a.collections:
            a.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(folder / "deception_vs_survival.png", dpi=130)
    plt.close(fig)

