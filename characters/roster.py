import random
from characters.chief import Chief
from characters.elizabeth import Elizabeth
from characters.hamlet import Hamlet
from characters.holmes import Holmes
from characters.iago import Iago
from characters.samurai import Samurai
from characters.sparrow import Sparrow

from characters.light_yagami import LightYagami

ROSTER = [Holmes, Iago, Elizabeth, Sparrow, Hamlet, Samurai, Chief, LightYagami]
NAMES = [c.name for c in ROSTER]


def build_team(seed=0, tables=None, eps=0.0):
    if tables is not None and len(tables) != len(ROSTER):
        raise ValueError("Expected eight policy tables")
    return [cls(random.Random(seed + i), tables[i] if tables is not None else None, eps)
            for i, cls in enumerate(ROSTER)]
