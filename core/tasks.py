# Crew tasks. A task is one or more stops; multi-stop tasks make the crewmate visit several rooms.
# To add a task, add one line to TASKS.
from dataclasses import dataclass


@dataclass(frozen=True)
class Stop:
    room: str
    ticks: int        # standing still while working
    success: float    # chance one try works


@dataclass(frozen=True)
class Task:
    name: str
    label: str
    stops: tuple


def _task(name, label, *stops):
    return Task(name, label, tuple(Stop(*s) for s in stops))


TASKS = {t.name: t for t in (
    _task("swipe", "Swipe card", ("Admin", 3, 0.85)),
    _task("scan", "Medical scan", ("MedBay", 5, 0.70)),
    _task("wiring", "Fix wiring", ("Electrical", 4, 0.90)),
    _task("calibrate", "Calibrate power", ("Electrical", 6, 0.60)),
    _task("cameras", "Check cameras", ("Security", 4, 0.85)),
    _task("shields", "Prime shields", ("Storage", 3, 0.90)),
    _task("tables", "Wipe the tables", ("Cafeteria", 3, 0.95)),
    _task("course", "Chart the course", ("Admin", 5, 0.70)),
    _task("fuel", "Fuel the engines", ("Storage", 4, 0.80), ("Electrical", 4, 0.80)),
    _task("upload", "Download and upload data", ("Cafeteria", 4, 0.85), ("Admin", 5, 0.75)),
    _task("garbage", "Empty the garbage", ("Storage", 3, 0.90), ("Cafeteria", 3, 0.90)),
    _task("samples", "Analyse samples", ("MedBay", 4, 0.80), ("Security", 4, 0.80)),
)}


class TaskList:
    # One crewmate's tasks and how far along each one is.

    def __init__(self, names):
        self.stage = {n: 0 for n in names}

    def __bool__(self):
        return bool(self.stage)

    def names(self):
        return list(self.stage)

    def rooms(self):
        # Rooms the crewmate still has to visit next (sorted, no repeats).
        return sorted({TASKS[n].stops[s].room for n, s in self.stage.items()})

    def stop_here(self, room):
        # (name, stage, Stop) of a task that can be worked on in this room, or None.
        for name, stage in self.stage.items():
            stop = TASKS[name].stops[stage]
            if stop.room == room:
                return name, stage, stop
        return None

    def advance(self, name):
        # One stop done. Returns True when the whole task is finished.
        self.stage[name] += 1
        if self.stage[name] >= len(TASKS[name].stops):
            del self.stage[name]
            return True
        return False

