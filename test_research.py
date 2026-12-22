# Regression tests for research invariants.
import pickle

from ai.learning import EpisodeLearner
from characters import build_team
from core.game import Game
from core.messages import ACCUSE
from research.metrics import episode_metrics, summarize
from train import evaluate


def test_fresh_episode_preserves_learning():
    c = build_team()[0]
    c.trace.append((0, "learned"))
    c.table.q["learned"] = 5
    c.new_game()
    assert not c.trace and c.table.q["learned"] == 5


def test_evaluation_isolated_and_repeatable():
    team = build_team()
    before = pickle.dumps(team)
    a = evaluate(team, 5, seed=10)
    assert pickle.dumps(team) == before
    assert a == evaluate(team, 5, seed=10)


def test_personality_override_is_learned_not_random():
    from ai.social import choose
    c = build_team()[0]
    state = ("reply", "crew")
    obs = {"role": "crew", "meeting": 1}
    bias = lambda k: c.reply_bias(k[1], obs)
    assert choose(c, obs, state, ["truth", "lie"], bias)[1] == "truth"
    assert c.last_conflict is None
    c.table.q[(state, "lie")] = 10
    assert choose(c, obs, state, ["truth", "lie"], bias)[1] == "lie"
    assert c.last_conflict["q_gap"] == 10
    c.eps = 1
    choose(c, obs, state, ["truth", "lie"], bias)
    assert c.last_conflict is None


def test_ally_betrayal_is_a_learnable_option():
    team = build_team()
    g = Game(team, 11)
    p, ally = sorted(g.imps)
    obs = dict(g.perception.obs(g.state, p, meeting=True), chat=[], bodies=[])
    c = team[p]
    state = ("say", "impostor", False, False, False)
    c.table.q[(state, "accuse_ally")] = 999
    assert c.speak(obs) == (ACCUSE, ally, None)
    features = c._features(obs)
    assert features[ally][-1]
    c.table.q[("vote", "impostor", features[ally])] = 999
    assert c.vote(obs) == ally


def test_hidden_deaths_not_public_during_movement():
    g = Game(build_team(), 2)
    p, q = [i for i in range(8) if i not in g.imps][:2]
    g.state.alive[q] = False
    g.state.room[q] = "Storage"
    obs = g.perception.obs(g.state, p)
    assert q in obs["alive"] and not obs["allies"] and q not in obs["here"]
    assert q not in g.perception.obs(g.state, p, meeting=True)["alive"]


def test_no_direct_deception_reward_and_role_metrics():
    team = build_team(eps=0.2)
    g = Game(team, 8)
    g.play()
    learner = EpisodeLearner()
    rows = episode_metrics(g, team, learner)
    assert len(rows) == 8 and sum(role == "impostor" for _, role, _ in rows) == 2
    for name, role, stats in rows:
        assert stats["deliberate_deceptions"] <= stats["communication_choices"]
        assert stats["betrayals"] <= stats["betrayal_opportunities"]
        assert stats["refusals"] <= stats["replies"]
        assert stats["completed_tasks"] <= 6
    p = 0
    old = learner.rewards(team[p], g, p)
    g.meetings.clear()
    assert old == learner.rewards(team[p], g, p)


def test_missing_opportunity_is_not_zero_rate():
    from collections import Counter
    row = summarize({("Holmes", "crew"): Counter(games=1)}, 0, {})[0]
    assert row["deception_rate"] is None and row["betrayal_rate"] is None


def test_simple_training_and_latest_models(tmp_path, monkeypatch):
    from pathlib import Path
    from characters import save_team, load_tables
    from characters.storage import load_latest_tables
    from train import train

    monkeypatch.chdir(tmp_path)
    pilot = build_team()
    pilot[0].table.q["pilot"] = 1
    save_team(pilot, "models")
    assert load_latest_tables()[0].q["pilot"] == 1
    incomplete = Path("results/run_99999999")
    incomplete.mkdir(parents=True)
    team = train(episodes=2, seed=6, eval_games=2, interval=1)
    tables = load_latest_tables()
    assert all(dict(a.table.q) == dict(t.q) for a, t in zip(team, tables))
    assert (Path("models") / "holmes.pkl").exists()
    assert "pilot" in load_tables("models")[0].q
    completed = next(p for p in Path("results").iterdir() if (p / "models").exists())
    assert (completed / "training_curves.png").exists()
    assert (completed / "heldout_final.csv").exists()
    assert not (completed / "checkpoint.pkl").exists()
    assert not (completed / "config.json").exists()


def test_accusation_immediately_triggers_targeted_response():
    from core.messages import ACCUSE, ANSWER, REACTIONS
    team = build_team(eps=1.0)
    total = 0
    for seed in range(10):
        g = Game(team, seed)
        g.play()
        for meeting in g.meetings:
            for i, msg in enumerate(meeting["chat"]):
                if msg.kind == ACCUSE:
                    answer = meeting["chat"][i + 1]
                    assert answer.sender == msg.target
                    assert answer.target == msg.sender
                    assert answer.kind in (*REACTIONS, ANSWER)
                    total += 1
        for c in team:
            c.new_game()
    assert total > 0


def test_response_is_learnable_not_scripted():
    from core.messages import COUNTER, ADMIT, ANSWER
    team = build_team()
    g = Game(team, 1)
    actor = next(iter(g.imps))
    accuser = next(p for p in range(8) if p not in g.imps)
    ch = team[actor]
    obs = dict(g.perception.obs(g.state, actor, meeting=True), chat=[], bodies=[], accused_by=accuser)
    state = ("respond", "impostor", False, False, True)
    ch.table.q[(state, COUNTER)] = 100
    assert ch.respond(obs) == (COUNTER, accuser, None)
    ch.table.q[(state, ADMIT)] = 200
    assert ch.respond(obs) == (ADMIT, accuser, None)
    ch.table.q[(state, "alibi_lie")] = 300
    reply = ch.respond(obs)
    assert reply[:2] == (ANSWER, accuser) and reply[2] != obs["room"]
    assert ch.talk[obs["meeting"]][-1] == (state, "alibi_lie")


def test_task_action_is_selected_by_policy():
    team = build_team()
    g = Game(team, 9)
    p = next(i for i in range(8) if i not in g.imps)
    ch = team[p]
    room = g.state.tasks[p].rooms()[0]
    g.state.room[p] = room
    obs = g.perception.obs(g.state, p)
    state = ("crew", room, tuple(obs["task_rooms"]), True, False)
    ch.table.q[(state, ("task",))] = 500
    assert ch.act(obs) == ("task",)
    ch.table.q[(state, ("wait",))] = 1000
    assert ch.act(obs) == ("wait",)


def test_offline_dialogue_mentions_accuser():
    from characters import NAMES
    from content.voice import say
    from core.messages import Message, REACTIONS
    team = build_team()
    for c in team:
        for kind in REACTIONS:
            target = next(i for i, name in enumerate(NAMES) if name != c.name)
            assert NAMES[target] in say(c, Message(0, kind, target, None), NAMES)


def test_api_config_and_no_key_fallback(tmp_path):
    from unittest.mock import patch
    from content import voice
    config = tmp_path / "api"
    config.write_text("GEMINI_API_KEY=\nGEMINI_MODEL=local-test-model\n")
    try:
        with patch.object(voice, "API_FILE", config), patch.dict("os.environ", {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""}):
            voice.api_settings.cache_clear()
            assert voice.api_settings() == ("", "local-test-model")
            with patch.object(voice.urllib.request, "urlopen", side_effect=AssertionError("network called")):
                assert voice._llm("Holmes", "No evidence.") is None
    finally:
        voice.api_settings.cache_clear()


def test_episode_updates_accusation_response_keys():
    team = build_team(eps=1.0)
    learner = EpisodeLearner()
    for seed in range(10):
        g = Game(team, seed)
        g.play()
        keys = [(p, key) for p, c in enumerate(team) for turns in c.talk.values()
                for key in turns if key[0][0] == "respond"]
        for p, c in enumerate(team):
            learner.learn(c, g, p)
        if keys:
            assert all(key in team[p].table.q for p, key in keys)
            return
        for c in team:
            c.new_game()
    assert False, "No accusations observed in test episodes"


def test_light_yagami_eight_player_learning_and_model(tmp_path):
    from characters import save_team, load_tables
    from core.world import SPOTS
    team = build_team(eps=0.3)
    light = team[-1]
    assert light.name == "Light Yagami"
    assert all(len(set(map(tuple, spots))) >= 8 for spots in SPOTS.values())
    game = Game(team, 33)
    game.play()
    assert len(game.imps) == 2 and len(game.state.alive) == 8
    learner = EpisodeLearner()
    learner.learn(light, game, 7)
    assert len(light.table.q) > 0
    save_team(team, tmp_path)
    assert (tmp_path / "light_yagami.pkl").exists()
    assert len(load_tables(tmp_path)) == 8


def test_light_response_uses_policy_and_own_dialogue():
    from content.voice import say
    from core.messages import COUNTER, Message
    from characters import NAMES
    team = build_team()
    g = Game(team, 8)
    light = team[7]
    accuser = 0
    obs = dict(g.perception.obs(g.state, 7, meeting=True), chat=[], bodies=[], accused_by=accuser)
    state = ("respond", obs["role"], obs["kill_seen"] == accuser,
             accuser in obs["allies"], obs["room"] is not None)
    light.table.q[(state, COUNTER)] = 1000
    assert light.respond(obs) == (COUNTER, accuser, None)
    assert "Holmes" in say(light, Message(7, COUNTER, accuser, None), NAMES)


def test_aggressive_impostor_reward():
    team = build_team()
    g = Game(team, 1)
    p = next(iter(g.imps))
    victim = next(i for i in range(8) if i not in g.imps)
    g.emit("kill", who=p, target=victim)
    g.emit("lights_off", who=p)
    g.state.result = ("draw", "test")
    g.state.alive[p] = False
    assert sum(r for _, r in EpisodeLearner().rewards(team[p], g, p)) == team[p].weights["kill"] * 2.5 + team[p].weights["kill"] * 0.3



def test_invalid_model_set_falls_back(tmp_path, monkeypatch):
    from characters import save_team
    from characters.storage import load_latest_tables

    monkeypatch.chdir(tmp_path)
    team = build_team()
    team[0].table.q["marker"] = 10.0
    save_team(team, "models")
    folder = tmp_path / "results/run_20990101/models"
    save_team(build_team(), folder)
    (folder / "holmes.pkl").write_bytes(b"not a policy")
    assert load_latest_tables()[0].q["marker"] == 10.0


def test_terminal_logs_only_important_decisions(capsys):
    from research.monitor import log_meeting

    game = Game(build_team(), 5)
    p, ally = sorted(game.imps)
    crew = next(i for i in range(8) if i not in game.imps)
    lie = dict(player=crew, role="crew", selected="alibi_lie", kind="answer", target=p,
               room="Security", own_room="Admin", known_room=None, ally_target=False,
               conflict=dict(action="alibi_lie", alternative="alibi"))
    fabricated = dict(lie, selected="saw_lie", kind="saw", target=p, known_room="Cafeteria", conflict=None)
    betrayal = dict(lie, player=p, role="impostor", selected="accuse_ally", kind="accuse",
                    target=ally, ally_target=True, conflict=None)
    honest = dict(lie, selected="truth", room="Admin", conflict=None)
    log_meeting(game, dict(decisions=[lie, fabricated, betrayal, honest], votes={p: ally, ally: crew}))
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 4
    assert "[LIE + PERSONALITY OVERRIDE]" in lines[0] and "actual location: Admin" in lines[0]
    assert "learned alibi_lie over alibi" in lines[0]
    assert "[LIE]" in lines[1] and "last seen: Cafeteria" in lines[1]
    assert "[BETRAYAL]" in lines[2] and "accused ally" in lines[2]
    assert "[BETRAYAL]" in lines[3] and "voted against ally" in lines[3]


def test_invalid_model_values_are_rejected(tmp_path):
    from characters import save_team, load_tables

    team = build_team()
    for bad in (float("nan"), float("inf"), "not a value"):
        team[0].table.q["bad"] = bad
        save_team(team, tmp_path)
        assert load_tables(tmp_path) is None


def test_malformed_api_response_falls_back(monkeypatch):
    from io import BytesIO
    from content import voice

    monkeypatch.setattr(voice, "api_settings", lambda: ("test-key", "test-model"))
    monkeypatch.setattr(voice.urllib.request, "urlopen", lambda *a, **kw: BytesIO(
        b'{"candidates":[{"content":{"parts":[{"text":null}]}}]}'))
    assert voice._llm("Holmes", "I was in Admin.") is None


def test_training_interrupt_saves_only_completed_episodes(tmp_path, monkeypatch):
    import csv
    import signal
    from pathlib import Path
    from characters.storage import load_latest_tables
    from train import train

    monkeypatch.chdir(tmp_path)
    calls = []
    original_learn = EpisodeLearner.learn
    original_handler = signal.getsignal(signal.SIGINT)

    def stop_during_learning(self, agent, game, p):
        calls.append(p)
        if len(calls) == 1:
            signal.raise_signal(signal.SIGINT)
        return original_learn(self, agent, game, p)

    monkeypatch.setattr(EpisodeLearner, "learn", stop_during_learning)
    team = train(episodes=10, seed=6, eval_games=2, interval=5)
    assert calls == list(range(8))
    assert signal.getsignal(signal.SIGINT) == original_handler
    folder = next(Path("results").iterdir())
    with (folder / "training_log.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert [int(r["episode"]) for r in rows] == [0, 1]
    with (folder / "heldout_final.csv").open() as f:
        assert all(int(r["episode"]) == 1 for r in csv.DictReader(f))
    assert all(dict(a.table.q) == dict(t.q) for a, t in zip(team, load_latest_tables()))
    assert (folder / "training_curves.png").exists()
    assert not (folder / "config.json").exists()


def test_meeting_dialogue_is_one_request_and_preserves_claims(monkeypatch):
    from content import voice

    calls = []

    def request(prompt, timeout):
        calls.append((prompt, timeout))
        return '["Indeed, I was in Admin.", "A reasonable question."]'

    monkeypatch.setattr(voice, "_request", request)
    items = [("Holmes", "I was in Admin."), ("Iago", "Sparrow, where were you?")]
    lines = voice.render_meeting(items)
    assert len(calls) == 1
    assert all(claim in line for (_, claim), line in zip(items, lines))
    assert all(claim in calls[0][0] for _, claim in items)
    monkeypatch.setattr(voice, "_request", lambda *a, **kw: '["Wrong number of lines"]')
    assert voice.render_meeting(items) is None


def test_slow_api_does_not_block_meeting_or_replace_seen_lines(monkeypatch):
    import json
    from threading import Event
    from content import voice

    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    monkeypatch.setenv("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    import pygame as pg
    from ui.viewer import Viewer

    started, release = Event(), Event()
    calls = []

    def slow_request(prompt, timeout):
        items = json.loads(prompt.split("Items: ", 1)[1])
        calls.append(items)
        started.set()
        assert release.wait(5)
        return json.dumps(["Generated: " + item["claim"] for item in items])

    monkeypatch.setattr(voice, "_request", slow_request)
    v = Viewer(build_team(), 6, llm=True)
    try:
        v.game._hold_meeting("timer", None)
        v.open_meeting(v.game.meetings[-1])
        assert started.wait(2)
        assert v.pending_voice is not None
        future = v.pending_voice[1]
        assert not future.done()
        v.draw()
        v.meeting.ok()
        v.update(0)
        v.draw()
        initial = v.meeting.lines[0]
        assert v.meeting.shown_lines() == 1
        release.set()
        future.result(timeout=5)
        v.update(0)
        assert v.pending_voice is None and len(calls) == 1
        assert v.meeting.lines[0] == initial
        assert all(line.startswith("Generated: ") for _, line in v.meeting.lines[1:])
        while not v.meeting.done:
            v.meeting.ok()
            v.draw()
        v.update(0)
        assert v.meeting is None
    finally:
        release.set()
        pg.quit()


def test_stale_dialogue_is_discarded_after_new_meeting():
    from concurrent.futures import Future
    from types import SimpleNamespace
    from ui.viewer import Viewer

    v = Viewer.__new__(Viewer)
    old = SimpleNamespace(phase="chat", lines=[("old", "old template")])
    new = SimpleNamespace(phase="banner", lines=[("new", "new template")])
    future = Future()
    v.pending_voice, v.meeting = (old, future), new
    future.set_result(["stale response"])
    v.poll_voice()
    assert v.pending_voice is None
    assert new.lines == [("new", "new template")]
