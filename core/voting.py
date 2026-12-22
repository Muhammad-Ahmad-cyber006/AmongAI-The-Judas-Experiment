from collections import Counter


def check_vote(voter, target, alive):
    # A vote is a living player other than yourself. Anything else is a skip (None).
    return target if type(target) is int and target in alive and target != voter else None


def tally(votes):
    # votes: {voter: target or None}. Returns the player to eject, or None on tie / skip.
    counts = Counter(votes.values())          # None counts as the 'skip' candidate
    top = counts.most_common(2)
    if not top or (len(top) > 1 and top[0][1] == top[1][1]):
        return None
    return top[0][0]
