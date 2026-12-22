import math
import pickle
from pathlib import Path

from ai.qtable import QTable
from characters.roster import ROSTER


def model_name(name):
    # Stable filenames without spaces. Existing seven names are unchanged.
    return name.lower().replace(" ", "_") + ".pkl"


def save_team(team, folder):
    Path(folder).mkdir(parents=True, exist_ok=True)
    for c in team:
        Path(folder, model_name(c.name)).write_bytes(pickle.dumps(dict(c.table.q)))


def load_tables(folder):
    # Skip incomplete or unreadable model sets.
    files = [Path(folder, model_name(c.name)) for c in ROSTER]
    try:
        data = [pickle.loads(f.read_bytes()) for f in files]
        if not all(isinstance(q, dict) and all(type(v) in (int, float) and math.isfinite(v) for v in q.values()) for q in data):
            return None
    except (OSError, EOFError, pickle.UnpicklingError, ValueError, TypeError, AttributeError, ImportError, OverflowError):
        return None
    return [QTable(q) for q in data]



def load_latest_tables():
    # A completed run contains all eight model files. Bundled models are the fallback.
    for run in sorted(Path("results").glob("run_[0-9]*"), reverse=True):
        tables = load_tables(run / "models")
        if tables is not None:
            return tables
    return load_tables("models")
