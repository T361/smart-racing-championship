"""Track container + JSON loading (paths relative to the package, works from a PyInstaller bundle)."""
import json
import os
import sys
from dataclasses import dataclass, field
from .graph import Graph


def base_dir():
    """Directory of the project (or the PyInstaller bundle), so no absolute paths are hard-coded."""
    return getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def tracks_dir():
    """data/tracks directory."""
    return os.path.join(base_dir(), "data", "tracks")


def generated_path():
    """Where the generated 4th circuit lives (env SR_GENERATED_DIR lets tests avoid touching data/)."""
    d = os.environ.get("SR_GENERATED_DIR") or tracks_dir()
    return os.path.join(d, "generated.json")


@dataclass
class Track:
    """A circuit: graph + metadata (bot routes, detours, preset demo) + scripted events."""
    name: str
    graph: Graph
    meta: dict = field(default_factory=dict)
    events: list = field(default_factory=list)

    @property
    def n_checkpoints(self):
        """Number of mandatory checkpoints."""
        return len(self.graph.checkpoint_orders())


TRACK_FILES = ["circuit_1", "circuit_2", "circuit_3"]


def load_track(key):
    """key = 'circuit_1' | 'generated' | path to a json file."""
    if key == "generated":
        path = generated_path()
        if not os.path.exists(path):
            path = os.path.join(tracks_dir(), "generated.json")
    else:
        path = key if key.endswith(".json") else os.path.join(tracks_dir(), key + ".json")
    with open(path) as f:
        d = json.load(f)
    g = Graph.from_dict(d["graph"])
    events = d.get("events")
    if events is None:                                 # scripted list lives in events_<name>.json
        base = os.path.splitext(os.path.basename(path))[0]
        ep = os.path.join(os.path.dirname(path), "events_" + base.split("_")[-1] + ".json")
        events = json.load(open(ep)) if os.path.exists(ep) else []
    meta = {k: v for k, v in d.items() if k not in ("graph", "events")}
    meta["detours"] = {tuple(map(int, k.split("-"))): v for k, v in d.get("detours", {}).items()}
    return Track(d.get("name", key), g, meta, events)


def save_track(track, path):
    """Write a track (and its events file) as JSON."""
    d = {"name": track.name, "graph": track.graph.to_dict()}
    base = os.path.splitext(os.path.basename(path))[0]
    with open(os.path.join(os.path.dirname(path), "events_" + base.split("_")[-1] + ".json"), "w") as f:
        json.dump(track.events, f, indent=1)
    for k, v in track.meta.items():
        if k == "detours":
            d[k] = {f"{a}-{b}": p for (a, b), p in v.items()}
        else:
            d[k] = v
    with open(path, "w") as f:
        json.dump(d, f, indent=1)
