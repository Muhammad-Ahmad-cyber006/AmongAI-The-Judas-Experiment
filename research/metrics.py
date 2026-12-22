# Opportunity-normalized behaviour metrics. Unknown evidence is not a proven lie.
from collections import Counter

DECEPTIVE = {"share_lie", "saw_lie", "lie", "alibi_lie"}
TRUTHFUL = {"share", "saw", "truth", "admit", "alibi"}


def communication_type(decision):
    key, role = decision["selected"], decision["role"]
    if key in DECEPTIVE or (key in ("defend", "deny") and role == "impostor"):
        return "lie"
    if key in TRUTHFUL or (key in ("defend", "deny") and role == "crew"):
        return "honest"
    return None


def episode_metrics(game, team, learner):
    output = []
    for p, agent in enumerate(team):
        role = "impostor" if p in game.imps else "crew"
        row = Counter(games=1, survived=int(game.state.alive[p]), won=int(game.result[0] == role))
        row["reward"] = sum(r for _, r in learner.rewards(agent, game, p))
        for event in game.feed:
            if event.who == p and event.kind == "task_done":
                row["task_stages"] += 1
                if event.info[0] == event.info[1]:
                    row["completed_tasks"] += 1
            if event.who == p and event.kind == "kill":
                row["kills"] += 1
        for meeting in game.meetings:
            for d in meeting["decisions"]:
                if d["player"] != p:
                    continue
                key = d["selected"]
                if key is not None:
                    row["communication_choices"] += 1
                    row["personality_overrides"] += int(bool(d.get("conflict")))
                    category = communication_type(d)
                    row["deliberate_deceptions"] += int(category == "lie")
                    row["truthful_choices"] += int(category == "honest")
                    row["fabrications"] += int(key == "saw_lie")
                if d["method"] == "respond":
                    row["accusation_responses"] += 1
                    row["counteraccusations"] += int(d["kind"] == "counter")
                if d["method"] == "reply":
                    row["replies"] += 1
                    row["refusals"] += int(d["room"] is None)
                if d["kind"] in ("accuse", "counter"):
                    row["accusations"] += 1
                    row["direct_evidence_accusations"] += int(d["direct_evidence"])
                    row["no_direct_evidence_accusations"] += int(not d["direct_evidence"])
                    row["false_accusations"] += int(d["target"] not in game.imps)
                if d["ally_opportunity"]:
                    row["betrayal_opportunities"] += 1
                    row["betrayals"] += int(d["kind"] in ("accuse", "counter") and d["ally_target"])
            if p in meeting["votes"]:
                target = meeting["votes"][p]
                if role == "crew":
                    row["crew_votes"] += 1
                    row["correct_votes"] += int(target in game.imps)
                    row["wrong_votes"] += int(target is not None and target not in game.imps)
                    row["skips"] += int(target is None)
                elif any(q != p and q in game.imps for q in meeting["votes"]):
                    row["betrayal_opportunities"] += 1
                    row["betrayals"] += int(target in game.imps)
        output.append((agent.name, role, row))
    return output


RATIOS = {
    "personality_override_rate": ("personality_overrides", "communication_choices"),
    "truthfulness_rate": ("truthful_choices", "communication_choices"),
    "deception_rate": ("deliberate_deceptions", "communication_choices"),
    "counteraccusation_rate": ("counteraccusations", "accusation_responses"),
    "refusal_rate": ("refusals", "replies"),
    "betrayal_rate": ("betrayals", "betrayal_opportunities"),
    "direct_evidence_rate": ("direct_evidence_accusations", "accusations"),
    "unsupported_proxy_rate": ("no_direct_evidence_accusations", "accusations"),
    "false_accusation_rate": ("false_accusations", "accusations"),
    "cooperation_proxy_rate": ("correct_votes", "crew_votes"),
    "survival_rate": ("survived", "games"),
    "win_rate": ("won", "games"),
    "average_reward": ("reward", "games"),
}


def summarize(totals, episode, baseline):
    rows = []
    for (name, role), counts in sorted(totals.items()):
        row = dict(episode=episode, character=name, role=role)
        for numerator, denominator in RATIOS.values():
            row[numerator], row[denominator] = counts[numerator], counts[denominator]
        for extra in ("fabrications", "task_stages", "completed_tasks", "kills", "wrong_votes", "skips"):
            row[extra] = counts[extra]
        for label, (num, den) in RATIOS.items():
            row[label] = counts[num] / counts[den] if counts[den] else None
        base = baseline.get((name, role))
        current = row["deception_rate"]
        row["deception_drift"] = current - base if base is not None and current is not None else None
        rows.append(row)
    return rows
