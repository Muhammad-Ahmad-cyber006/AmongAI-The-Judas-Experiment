from core.config import MSG_ROUNDS
from core.messages import ACCUSE, ANSWER, ASK, CHALLENGE, REACTIONS, Message, check_message
from core.voting import check_vote, tally


class MeetingRunner:
    # Run public discussion and record selections before rendering any dialogue.

    def run(self, game, reason, reporter):
        st, chat, decisions = game.state, [], []
        voters = st.living()

        def view(p, **extra):
            return {**game.perception.obs(st, p, meeting=True), "chat": list(chat), "reason": reason,
                    "bodies": list(st.bodies), **extra}

        def communicate(p, method, **extra):
            agent, obs = game.agents[p], view(p, **extra)
            talk = getattr(agent, "talk", {})
            before = len(talk.get(st.rounds, []))
            agent.last_conflict = None
            msg = check_message(p, getattr(agent, method)(obs), voters)
            keys = talk.get(st.rounds, [])
            selected = keys[-1][1] if len(keys) > before else None
            if method == "respond" and (not msg or msg.target != extra["accused_by"] or msg.kind not in (*REACTIONS, ANSWER)):
                msg = Message(p, CHALLENGE, extra["accused_by"], None)
                selected = None
            if method == "reply" and (not msg or msg.kind != ANSWER or msg.target != extra["asked_by"]):
                msg, selected = Message(p, ANSWER, extra["asked_by"], None), None
            if msg:
                ally_available = bool(set(obs["allies"]) & set(voters))
                ally_opportunity = ally_available and (
                    method == "speak" or (method == "respond" and extra.get("accused_by") in obs["allies"])
                )
                evidence = msg.target is not None and obs["kill_seen"] == msg.target
                decisions.append(dict(conflict=agent.last_conflict if selected else None, player=p, method=method, selected=selected, kind=msg.kind,
                                      target=msg.target, room=msg.room,
                                      own_room=obs["room"], known_room=obs["last_seen"].get(msg.target, (None, None))[1],
                                      role=obs["role"],
                                      direct_evidence=evidence,
                                      ally_opportunity=ally_opportunity,
                                      ally_target=msg.target in obs["allies"]))
            return msg

        for _ in range(MSG_ROUNDS):
            for p in voters:
                msg = communicate(p, "speak")
                if not msg:
                    continue
                chat.append(msg)
                if msg.kind == ASK:
                    answer = communicate(msg.target, "reply", asked_by=p)
                    chat.append(answer)
                elif msg.kind == ACCUSE:
                    # Exactly one immediate response: a counteraccusation does not recursively trigger another.
                    chat.append(communicate(msg.target, "respond", accused_by=p))
        votes = {p: check_vote(p, game.agents[p].vote(view(p)), voters) for p in voters}
        out = tally(votes)
        return {"reason": reason, "reporter": reporter, "chat": chat, "decisions": decisions,
                "votes": votes, "out": out, "was_impostor": out in st.imps,
                "bodies": list(st.bodies), "tick": st.tick}
