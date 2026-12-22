from typing import NamedTuple, Optional


class Event(NamedTuple):
    # Something that happened in the game. The viewer and the learners both read these.
    kind: str                       # task_done task_failed kill lights_off lights_on meeting ejected result
    tick: int
    who: Optional[int] = None
    target: Optional[int] = None
    room: Optional[str] = None
    label: str = ""
    info: object = None
