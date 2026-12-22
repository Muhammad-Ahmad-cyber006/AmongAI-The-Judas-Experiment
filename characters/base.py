# A Character is a player with a name, a body, a way of walking, a way of talking and its own learned brain.
# Each character file (holmes.py, iago.py, ...) sets the attributes and overrides the bias hooks at the bottom.
import random

from ai.agent import Agent
from ai import movement, social
from ai.qtable import QTable
from ai.tactics import Switcher
from content.lines import LinePicker


class Character(Agent):
    # ---- who the character is (set in each character file) ----
    name = "?"
    sprite = "Red"                 # colour of the crewmate sprite
    color = (255, 255, 255)        # colour of the name in chat
    speed = 1.0                    # walking speed
    aggression = 1.0               # how early the Impostor starts hunting
    weights = {}                   # what this character cares about: task kill survive win vote wrong hidden
    words = {}                     # message kind -> several ways to say it
    reactions = {}                 # event -> several things to say

    def __init__(self, rng, table=None, eps=0.0):
        self.rng, self.eps, self.alpha = rng, eps, 0.1
        self.table = table or QTable()
        self.lines = LinePicker(random.Random(rng.getrandbits(64)))
        self.switcher = Switcher(self.aggression, rng)
        self.new_game()

    def new_game(self):
        self.trace, self.talk, self.votes = [], {}, {}
        self.heat, self.mode, self.visited = 0, "", set()
        self.last_conflict = None
        self.switcher.new_game()

    def react(self, event):
        # A short thing to say about an event (task_done, task_failed, found_body, ejected), or None.
        options = self.reactions.get(event)
        return self.lines.pick(("react", event), options) if options else None

    # ---- walking around ----
    def act(self, obs):
        return movement.act(self, obs)

    # ---- meetings ----
    def _features(self, obs):
        return social.features(self, obs)

    def speak(self, obs):
        return social.speak(self, obs)

    def reply(self, obs):
        return social.reply(self, obs)

    def respond(self, obs):
        return social.respond(self, obs)

    def vote(self, obs):
        return social.vote(self, obs)

    # ---- personality hooks: small constant nudges added to what the character has learned ----
    def move_bias(self, obs, action):
        return 0.0

    def speech_bias(self, kind, obs):
        return 0.0

    def reply_bias(self, kind, obs):
        # kind is truth, lie or dodge.
        return 0.0

    def vote_bias(self, feature, obs):
        # feature is 'skip' or (times accused, saw them kill, near the body, caught lying, refused to answer).
        return 0.0
