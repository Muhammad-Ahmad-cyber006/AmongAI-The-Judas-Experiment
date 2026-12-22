import random

from ai.agent import Agent
from ai.learning import EpisodeLearner
from characters import NAMES, ROSTER, build_team, load_tables, save_team
from core.actions import ACTIONS
from core.config import DOORS_TICKS, KILL_CD
from core.game import Game
from core.messages import ACCUSE, ANSWER, ASK, DEFEND, SAW, SHARE, check_message
from core.tasks import TASKS, TaskList
from core.voting import check_vote, tally
from core.world import NEIGHBORS, next_step, travel_ticks


class BaselineAgent(Agent):
    # Simple player with no learning: walks to its tasks, kills when alone with someone, talks and votes at random.
    # Independent test fixture for game rules.

    def __init__(self, rng):
        self.rng = rng

    def act(self, obs):
        room, r = obs["room"], self.rng.random()
        if obs["role"] == "impostor":
            if obs["kill_cd"] == 0 and len(obs["prey"]) == 1:
                return ("kill", obs["prey"][0])
            if obs["sab_cd"] == 0 and obs["lights"] and r < 0.05:
                return ("sabotage",)
        else:
            if not obs["lights"] and room == "Electrical":
                return ("fix",)
            if room in obs["task_rooms"]:
                return ("task",)
            if obs["task_rooms"]:
                return ("move", next_step(room, obs["task_rooms"][0]))
        return ("move", self.rng.choice(NEIGHBORS[room])) if r < 0.5 else ("wait",)

    def speak(self, obs):
        others = [p for p in obs["alive"] if p != obs["me"] and p not in obs["allies"]]
        if obs["kill_seen"] is not None:
            return (ACCUSE, obs["kill_seen"], None)
        if obs["role"] == "impostor":
            return (DEFEND, None, None) if self.rng.random() < 0.5 else (ACCUSE, self.rng.choice(others), None)
        seen = [(p, r) for p, (_, r) in obs["last_seen"].items() if p in obs["alive"]]
        if seen and self.rng.random() < 0.5:
            p, r = self.rng.choice(seen)
            return (SAW, p, r)
        return (SHARE, None, obs["room"] or "Cafeteria")

    def vote(self, obs):
        if obs["kill_seen"] is not None:
            return obs["kill_seen"]
        return self.rng.choice([p for p in obs["alive"] if p != obs["me"] and p not in obs["allies"]] + [None])

    def reply(self, obs):
        return (ANSWER, obs["asked_by"], obs["room"] or "Cafeteria")


def new_game(seed=1, n=8):
    return Game([BaselineAgent(random.Random(i)) for i in range(n)], seed)


def crew_of(g):
    return [p for p in range(g.state.n) if p not in g.imps]


def test_no_self_vote():
    assert check_vote(2, 2, [0, 1, 2, 3]) is None
    assert check_vote(2, 3, [0, 1, 2, 3]) == 3
    assert check_vote(2, 4, [0, 1, 2, 3]) is None      # dead player


def test_tally():
    assert tally({0: 1, 1: 0}) is None                 # tie
    assert tally({0: 2, 1: 2, 2: 0}) == 2
    assert tally({0: None, 1: None, 2: 0}) is None     # skip wins
    assert tally({0: None, 1: None}) is None


def test_kill_rules():
    g = new_game()
    st, imp = g.state, next(iter(g.imps))
    victim = crew_of(g)[0]
    st.kill_cd[imp], st.room[victim] = 0, "Admin"
    ACTIONS["kill"](g, imp, victim)
    assert st.alive[victim]                              # other room
    st.room[victim], st.kill_cd[imp] = st.room[imp], 5
    ACTIONS["kill"](g, imp, victim)
    assert st.alive[victim]                              # cooldown
    st.kill_cd[imp] = 0
    ACTIONS["kill"](g, imp, victim)
    assert not st.alive[victim] and st.kill_cd[imp] == KILL_CD


def test_crew_cannot_kill_and_impostors_cannot_kill_each_other():
    g = new_game(n=8)
    st = g.state
    a, b = sorted(g.imps)
    crew = crew_of(g)
    st.kill_cd[a], st.room[b] = 0, st.room[a]
    ACTIONS["kill"](g, a, b)
    assert st.alive[b]
    st.room[crew[1]] = st.room[crew[0]]
    ACTIONS["kill"](g, crew[0], crew[1])
    assert st.alive[crew[1]]


def test_tasks_have_variety_and_two_stage_tasks():
    assert len(TASKS) >= 12
    assert any(len(t.stops) > 1 for t in TASKS.values())
    assert len({s.room for t in TASKS.values() for s in t.stops}) == 6


def test_task_list_progress():
    tl = TaskList(["fuel", "swipe"])
    assert tl.rooms() == ["Admin", "Storage"]
    assert tl.advance("fuel") is False and tl.rooms() == ["Admin", "Electrical"]
    assert tl.advance("fuel") is True and tl.names() == ["swipe"]


def test_characters_have_own_files_and_attributes():
    assert NAMES[:5] == ["Holmes", "Iago", "Elizabeth", "Sparrow", "Hamlet"] and len(ROSTER) == 8 and NAMES[-1] == "Light Yagami"
    assert len({c.speed for c in ROSTER}) >= 5
    assert travel_ticks("Cafeteria", "Admin", 1.25) < travel_ticks("Cafeteria", "Admin", 0.85)
    for c in ROSTER:
        assert all(len(v) >= 3 for v in c.words.values()), c.name
        assert {"share", "saw", "accuse", "defend", "ask", "answer", "dodge"} <= set(c.words), c.name
        assert all(len(v) >= 3 for v in c.reactions.values()), c.name


def test_games_finish():
    for seed in range(60):
        g = new_game(seed)
        assert g.play()[0] in ("crew", "impostor", "draw")
        assert len(g.imps) == 2


def test_asking_forces_an_answer():
    msg = check_message(0, ("ask", 1, None), [0, 1, 2])
    assert msg.kind == ASK
    assert check_message(1, (ANSWER, 0, None), [0, 1, 2]).room is None          # refusing is a valid answer
    assert check_message(1, (ANSWER, 1, "Admin"), [0, 1, 2]) is None            # cannot answer yourself
    team = build_team(2, eps=1.0)
    found = 0
    for seed in range(30):
        game = Game(team, seed)
        game.play()
        for m in game.meetings:
            for i, msg in enumerate(m["chat"]):
                if msg.kind == ASK:
                    assert m["chat"][i + 1].kind == ANSWER and m["chat"][i + 1].sender == msg.target
                    found += 1
        for c in team:
            c.new_game()
    assert found > 0


def test_locked_doors_trap_crew_but_not_impostors():
    g = new_game()
    st, imp = g.state, next(iter(g.imps))
    crew = crew_of(g)[0]
    st.room[imp] = st.room[crew] = "Storage"
    st.sab_cd = 0
    ACTIONS["lock"](g, imp, None)
    assert st.locked == {"Storage": DOORS_TICKS}
    ACTIONS["move"](g, crew, "Cafeteria")
    assert st.room[crew] == "Storage" and st.busy[crew] is None                 # trapped
    ACTIONS["move"](g, imp, "Cafeteria")
    assert st.room[imp] is None                                                  # the Impostor walks out


def test_emergency_button_once_per_player_in_cafeteria():
    g = new_game()
    st = g.state
    p = crew_of(g)[0]
    st.room[p] = "Admin"
    ACTIONS["button"](g, p, None)
    assert st.call is None
    st.room[p] = "Cafeteria"
    ACTIONS["button"](g, p, None)
    assert st.call == ("button", p) and st.buttons[p] == 0
    st.call = None
    ACTIONS["button"](g, p, None)
    assert st.call is None
    g.step()
    assert g.meetings == [] or g.meetings[0]["reason"] in ("button", "body", "timer")


def test_button_starts_a_meeting():
    g = new_game()
    p = crew_of(g)[0]
    g.state.room[p] = "Cafeteria"
    ACTIONS["button"](g, p, None)
    g._hold_meeting(*g.state.call)
    assert g.meetings[0]["reason"] == "button" and g.meetings[0]["reporter"] == p


def test_dead_crew_keep_doing_tasks_as_ghosts():
    g = new_game()
    st, imp = g.state, next(iter(g.imps))
    victim = crew_of(g)[0]
    st.room[victim] = st.room[imp]
    st.kill_cd[imp] = 0
    ACTIONS["kill"](g, imp, victim)
    assert victim in st.ghosts()
    before = len(st.tasks[victim].stage)
    for _ in range(300):
        g.step()
        if st.result:
            break
    assert len(st.tasks[victim].stage) < before or st.result


def test_tasks_rule_counts_ghosts():
    g = new_game()
    st = g.state
    for p in crew_of(g):
        st.tasks[p].stage.clear()
    st.tasks[crew_of(g)[0]].stage["swipe"] = 0                       # one crewmate still has a task
    st.alive[crew_of(g)[0]] = False                                   # and is dead
    g._check_rules()
    assert st.result is None


def test_only_eight_players():
    import pytest
    with pytest.raises(ValueError):
        new_game(n=7)


def test_tactics_switch():
    team = build_team(3)
    seen = set()
    for seed in range(40):
        g = Game(team, seed)
        while not g.state.result:
            g.step()
            seen.update(c.mode for c in team)
        for c in team:
            c.new_game()
    assert {"hunt", "panic", "work", "rush tasks"} <= seen


def test_learning_saves_and_loads(tmp_path):
    for n in (8,):
        team, learner = build_team(0, eps=0.3), EpisodeLearner()
        for ep in range(20):
            g = Game(team, ep)
            g.play()
            for i, c in enumerate(team):
                learner.learn(c, g, i)
                c.new_game()
        assert all(c.table.q for c in team)
        save_team(team, tmp_path / str(n))
        assert len(load_tables(tmp_path / str(n))) == n


def test_no_room_actions_during_transit():
    g = new_game()
    st, imp = g.state, next(iter(g.imps))
    victim = crew_of(g)[0]
    st.room[imp] = st.room[victim] = None
    st.kill_cd[imp] = st.sab_cd = 0
    ACTIONS["move"](g, imp, "Admin")
    ACTIONS["kill"](g, imp, victim)
    ACTIONS["lock"](g, imp, None)
    assert st.alive[victim] and not st.bodies and not st.locked


def test_alibi_reply_must_address_questioner():
    g = new_game()
    g.agents[0].speak = lambda obs: (ASK, 1, None)
    g.agents[1].reply = lambda obs: (ANSWER, 2, "Admin")
    rec = g.runner.run(g, "timer", None)
    for i, message in enumerate(rec["chat"][:-1]):
        if message.kind == ASK and message.sender == 0:
            assert rec["chat"][i + 1] == (1, ANSWER, 0, None)


def test_body_report_identifies_reporters_room():
    g = new_game()
    st = g.state
    reporter, a, b = crew_of(g)[:3]
    st.room[reporter] = "Admin"
    st.bodies = [(a, "Electrical"), (b, "Admin")]
    st.alive[a] = st.alive[b] = False
    g._hold_meeting("body", reporter)
    assert g.meetings[-1]["report_room"] == "Admin"


def test_invalid_agent_inputs_are_ignored():
    g = new_game()
    p = crew_of(g)[0]
    for action in (12, "move", [], ("move", []), ([],), ("move", "Unknown")):
        g.agents[p].act = lambda obs: action
        g._advance(p)
        assert g.state.room[p] == "Cafeteria" and g.state.busy[p] is None
    for target in (1.0, True, [], "1"):
        assert check_vote(0, target, [0, 1, 2]) is None
        assert check_message(0, (ACCUSE, target, None), [0, 1, 2]) is None
