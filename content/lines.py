# Things people say and see. Each key has several variations so nothing repeats too often.
# LinePicker never returns the same line twice in a row for a key.


class LinePicker:
    def __init__(self, rng):
        self.rng, self.last = rng, {}

    def pick(self, key, options):
        options = list(options)
        if len(options) > 1 and self.last.get(key) in options:
            options.remove(self.last[key])
        self.last[key] = self.rng.choice(options)
        return self.last[key]

    def event(self, key, **fmt):
        return self.pick(key, EVENT_LINES[key]).format(**fmt)


# Used by the viewer for banners, results and small reactions. {name} and {room} are filled in.
EVENT_LINES = {
    "body_title": ["BODY REPORTED", "DEAD BODY FOUND", "SOMEONE IS DEAD", "BODY DISCOVERED"],
    "meeting_title": ["MEETING CALLED", "EMERGENCY MEETING", "EVERYBODY GATHER"],
    "body_sub": ["{name} found a body in {room}", "{name} stumbled on a body in {room}",
                 "{name} cried out in {room}", "{name} discovered a body in {room}"],
    "timer_sub": ["The round timer ended", "Time is up. Time to talk", "Nobody has found the Impostor yet",
                  "The clock ran out"],
    "ejected_head": ["{name} was ejected.", "{name} was thrown out.", "The crew voted out {name}.",
                     "{name} was sent into space."],
    "nobody_head": ["Nobody was ejected.", "The vote went nowhere.", "No decision was made."],
    "ejected_impostor": ["{name} WAS the Impostor.", "{name} was the Impostor all along!", "Good catch. {name} was the Impostor."],
    "ejected_crew": ["{name} was NOT the Impostor.", "Oops. {name} was innocent.", "That was a mistake. {name} was crew."],
    "nobody_tail": ["A tie, or too many skips.", "Nobody had the most votes.", "The crew could not agree."],
    "button_title": ["EMERGENCY MEETING", "THE BUTTON WAS PRESSED", "MEETING CALLED"],
    "button_sub": ["{name} slammed the emergency button", "{name} called everybody together", "{name} pressed the button"],
    "doors_locked": ["DOORS LOCKED: {room}!", "THE {room} DOORS SLAMMED SHUT!", "SOMEBODY SEALED {room}!"],
    "doors_open": ["The doors have opened again.", "The doors are open.", "The lock released."],
    "lights_off": ["LIGHTS OFF!", "THE LIGHTS WENT OUT!", "SABOTAGE! LIGHTS OFF!", "IT IS DARK IN HERE!"],
    "lights_on": ["The lights are back.", "Lights restored.", "Power is back on."],
    "kill": ["Aaargh!", "No...!", "Behind you!", "Nooo!", "Help!"],
    "win_crew": ["The crew wins!", "The Impostor is finished!", "Justice is served."],
    "win_impostor": ["The Impostor wins!", "The crew is doomed.", "Nobody is left to stop them."],
    "win_draw": ["Nobody won.", "The game ended in a draw."],
}
