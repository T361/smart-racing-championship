"""Game session: settings, championship state."""
import os
from core import rules
from core.track_io import load_track, generated_path, TRACK_FILES

PRESET_ORDER = ["Balanced", "Speed", "Economy", "Safety"]


class Settings:
    def __init__(self):
        self.laps = rules.LAPS
        self.preset = "Balanced"
        self.events_on = True
        self.sound = False
        self.seed = 1
        self.time_limit = 900
        self.show_counters = True


class Session:
    def __init__(self):
        self.settings = Settings()
        self.reset_championship()
        self.generated = None

    def reset_championship(self):
        self.entries = {}
        self.history = []          # (track title, [RaceResult])
        self.race_index = 0
        self.names = {0: "You", 1: "Main Mike", 2: "Shortcut Sue", 3: "Direct Dan"}

    def circuits(self):
        keys = list(TRACK_FILES)
        if os.path.exists(generated_path()):
            keys.append("generated")
        return keys

    def track(self, key):
        return load_track(key)
