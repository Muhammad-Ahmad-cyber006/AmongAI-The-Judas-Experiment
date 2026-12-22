from abc import ABC, abstractmethod


class Agent(ABC):
    # What the game needs from a player.
    speed = 1.0          # walking speed multiplier

    def new_game(self):
        # Called before each game.
        pass

    def reply(self, obs):
        # Somebody asked this player a question (obs['asked_by']). Return ('answer', asker, room), room None = refuse.
        return ("answer", obs["asked_by"], None)

    def respond(self, obs):
        # Bounded response addressed to the player who accused me.
        return ("deny", obs["accused_by"], None)

    @abstractmethod
    def act(self, obs):
        # Return ('move', room) | ('task',) | ('fix',) | ('kill', player) | ('sabotage',) | ('wait',).
        pass

    @abstractmethod
    def speak(self, obs):
        # Return (kind, target, room) or None.
        pass

    @abstractmethod
    def vote(self, obs):
        # Return a player id or None to skip.
        pass
