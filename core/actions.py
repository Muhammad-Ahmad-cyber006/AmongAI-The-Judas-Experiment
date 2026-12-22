from core.config import DOORS_TICKS, FIX_TICKS, LIGHTS_OFF_PENALTY, LIGHTS_TICKS, SAB_CD, KILL_CD
from core.state import Busy
from core.tasks import TASKS
from core.world import CAFETERIA, ELECTRICAL, NEIGHBORS, travel_ticks


def move(game, p, arg):
    st = game.state
    if not isinstance(arg, str):
        return
    if st.alive[p] and p not in st.imps and (st.room[p] in st.locked or arg in st.locked):
        return                                   # crew cannot pass locked doors (Impostors and ghosts can)
    if arg in NEIGHBORS.get(st.room[p], ()):
        ticks = travel_ticks(st.room[p], arg, game.speed(p))
        st.busy[p], st.room[p] = Busy("move", arg, ticks, ticks), None


def task(game, p, arg):
    st, found = game.state, game.state.tasks[p].stop_here(game.state.room[p])
    if found:
        name, stage, stop = found
        st.busy[p] = Busy("task", (name, stage), stop.ticks, stop.ticks)


def fix(game, p, arg):
    st = game.state
    if st.alive[p] and p not in st.imps and not st.lights and st.room[p] == ELECTRICAL:
        st.busy[p] = Busy("fix", None, FIX_TICKS, FIX_TICKS)


def kill(game, p, arg):
    st = game.state
    if p in st.imps and st.alive[p] and st.kill_cd[p] == 0 and type(arg) is int and arg in range(st.n) \
            and st.room[p] is not None and arg not in st.imps and st.alive[arg] and st.room[arg] == st.room[p]:
        here = st.room[p]
        st.alive[arg], st.busy[arg], st.kill_cd[p] = False, None, KILL_CD
        st.bodies.append((arg, here))
        game.perception.witness_kill(st, p, arg, here)
        game.emit("kill", who=p, target=arg, room=here)


def sabotage(game, p, arg):
    st = game.state
    if p in st.imps and st.alive[p] and st.sab_cd == 0 and st.room[p] is not None and st.lights:
        st.lights, st.lights_left, st.sab_cd = False, LIGHTS_TICKS, SAB_CD
        game.emit("lights_off", who=p)


def lock(game, p, arg):
    st = game.state
    if p in st.imps and st.alive[p] and st.sab_cd == 0 and st.room[p] is not None and st.room[p] not in st.locked:
        st.locked[st.room[p]], st.sab_cd = DOORS_TICKS, SAB_CD
        game.emit("doors_locked", who=p, room=st.room[p])


def button(game, p, arg):
    st = game.state
    if st.alive[p] and st.room[p] == CAFETERIA and st.buttons[p] > 0 and st.call is None:
        st.buttons[p] -= 1
        st.call = ("button", p)


ACTIONS = {"move": move, "task": task, "fix": fix, "kill": kill, "sabotage": sabotage, "lock": lock, "button": button}


def finish_move(game, p, busy):
    game.state.room[p] = busy.arg


def finish_task(game, p, busy):
    st = game.state
    name, stage = busy.arg
    stop = TASKS[name].stops[stage]
    dark = not st.lights and st.alive[p]             # ghosts do not mind the dark
    chance = max(0.05, stop.success - (LIGHTS_OFF_PENALTY if dark else 0))
    steps = len(TASKS[name].stops)
    success = game.rng.random() < chance
    if success:
        st.tasks[p].advance(name)
    game.emit("task_done" if success else "task_failed", who=p, room=st.room[p], label=TASKS[name].label, info=(stage + 1, steps))


def finish_fix(game, p, busy):
    game.state.lights = True
    game.emit("lights_on", who=p)


FINISHERS = {"move": finish_move, "task": finish_task, "fix": finish_fix}
