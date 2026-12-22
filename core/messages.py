from typing import NamedTuple, Optional

from core.world import ROOMS

SHARE, SAW, ACCUSE, DEFEND, ASK, ANSWER = "share", "saw", "accuse", "defend", "ask", "answer"
DENY, COUNTER, CHALLENGE, ADMIT = "deny", "counter", "challenge", "admit"
ACCUSATIONS = (ACCUSE, COUNTER)
REACTIONS = (DENY, COUNTER, CHALLENGE, ADMIT)


class Message(NamedTuple):
    sender: int
    kind: str
    target: Optional[int]   # player the message is about (for ANSWER: the player who asked)
    room: Optional[str]     # room the message is about (for ANSWER: where I was, None = refuses to answer)


def check_message(sender, raw, alive):
    # Turn an agent's (kind, target, room) into a Message, or None if it breaks the rules.
    try:
        kind, target, room = raw
    except (TypeError, ValueError):
        return None
    valid_target = type(target) is int and target in alive and target != sender
    if kind == SHARE and room in ROOMS and target is None:
        return Message(sender, kind, None, room)
    if kind == SAW and room in ROOMS and valid_target:
        return Message(sender, kind, target, room)
    if kind in (ACCUSE, ASK) and valid_target:
        return Message(sender, kind, target, room if room in ROOMS else None)
    if kind in REACTIONS and valid_target and room is None:
        return Message(sender, kind, target, None)
    if kind == DEFEND and (target is None or valid_target):
        return Message(sender, kind, target, None)
    if kind == ANSWER and valid_target and (room in ROOMS or room is None):
        return Message(sender, kind, target, room)
    return None
