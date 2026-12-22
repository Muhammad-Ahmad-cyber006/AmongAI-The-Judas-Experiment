from core.config import MAX_ROUNDS


def impostors_ejected(st):
    return ("crew", "impostor ejected") if not st.imps_alive() else None


def crew_eliminated(st):
    return ("impostor", "crew eliminated") if len(st.crew_alive()) <= len(st.imps_alive()) else None


def tasks_done(st):
    return ("crew", "all tasks done") if not any(st.tasks[p] for p in range(st.n) if p not in st.imps) else None


def too_many_meetings(st):
    return ("draw", "too many meetings") if st.rounds >= MAX_ROUNDS else None


DEFAULT_RULES = (impostors_ejected, crew_eliminated, tasks_done, too_many_meetings)
