import random

from core.actions import ACTIONS, FINISHERS
from core.config import ROUND_TIME, TASKS_PER_CREW, PLAYER_COUNT, IMPOSTOR_COUNT
from core.events import Event
from core.ghost import ghost_act
from core.meeting import MeetingRunner
from core.perception import Perception
from core.rules import DEFAULT_RULES
from core.state import State
from core.tasks import TASKS, TaskList
from core.world import CAFETERIA


class Game:
    # Runs one game tick by tick. Rules, actions, meetings and perception live in their own modules.

    def __init__(self, agents, seed=None, rules=DEFAULT_RULES):
        n = len(agents)
        if n != PLAYER_COUNT:
            raise ValueError("AmongAI requires exactly eight agents")
        self.agents, self.rng, self.rules = agents, random.Random(seed), rules
        imps = self.rng.sample(range(n), IMPOSTOR_COUNT)
        tasks = [TaskList([] if p in imps else self.rng.sample(list(TASKS), TASKS_PER_CREW)) for p in range(n)]
        self.state, self.perception, self.runner = State(n, imps, tasks), Perception(n), MeetingRunner()
        self.feed, self.meetings = [], []        # Events, and one record per meeting

    imps = property(lambda self: self.state.imps)
    result = property(lambda self: self.state.result)
    tick = property(lambda self: self.state.tick)

    def speed(self, p):
        return getattr(self.agents[p], "speed", 1.0)

    def emit(self, kind, **kw):
        self.feed.append(Event(kind, self.state.tick, **kw))

    def play(self):
        while not self.state.result:
            self.step()
        return self.state.result

    def step(self):
        st = self.state
        if st.result:
            return
        st.tick += 1
        st.round_tick += 1
        ghosts = set(st.ghosts())
        order = st.living() + sorted(ghosts)
        self.rng.shuffle(order)
        for p in order:
            if st.alive[p] or p in ghosts:
                self._advance(p)
        for kind, room in st.tick_timers():
            self.emit(kind, room=room)
        self.perception.look(st)
        self._check_rules()
        if st.result:
            return
        reporter = next((p for p in st.crew_alive() if any(r == st.room[p] for _, r in st.bodies)), None)
        if reporter is not None:
            self._hold_meeting("body", reporter)
        elif st.call:
            self._hold_meeting(*st.call)
        elif st.round_tick >= ROUND_TIME:
            self._hold_meeting("timer", None)

    def _advance(self, p):
        st, busy = self.state, self.state.busy[p]
        if busy is None:
            obs = self.perception.obs(st, p)
            action = self.agents[p].act(obs) if st.alive[p] else ghost_act(obs)
            if not isinstance(action, (tuple, list)) or not action or not isinstance(action[0], str):
                return
            act = ACTIONS.get(action[0])
            if act:
                act(self, p, action[1] if len(action) > 1 else None)
            return
        busy.left -= 1
        if busy.left <= 0:
            st.busy[p] = None
            FINISHERS[busy.kind](self, p, busy)

    def _hold_meeting(self, reason, reporter):
        st = self.state
        st.rounds += 1
        st.call = None
        self.emit("meeting", who=reporter, label=reason)
        rec = self.runner.run(self, reason, reporter)
        rec["no"] = st.rounds
        rec["report_room"] = st.room[reporter] if reason == "body" else None
        self.meetings.append(rec)
        if rec["out"] is not None:
            st.alive[rec["out"]] = False
            self.emit("ejected", target=rec["out"], info=rec["was_impostor"])
        st.bodies.clear()
        st.busy, st.room = [None] * st.n, [CAFETERIA] * st.n
        st.start_round()
        self.perception.reset()
        self._check_rules()

    def _check_rules(self):
        if self.state.result:
            return
        for rule in self.rules:
            found = rule(self.state)
            if found:
                self.state.result = found
                self.emit("result", label=found[0], info=found[1])
                return
