"""Act 5b: points table, the ONE championship comparator, race-result ranking."""
import math
from dataclasses import dataclass
from . import rules
from .sorting import merge_sort


@dataclass
class RaceResult:
    """One racer's result in one race (brief's fields plus status/laps/checkpoints)."""
    race_id: int
    racer_id: int
    finish_position: int
    finish_time: float
    fastest_lap: float
    bonus_points: int
    points_awarded: int
    status: str = "Finished"
    laps: int = 0
    checkpoints: int = 0


@dataclass
class ChampionshipEntry:
    """Championship table row: points, wins, sum of finishing positions, best fastest lap."""
    racer_id: int
    total_points: int = 0
    wins: int = 0
    sum_of_finish_positions: int = 0
    best_fastest_lap: float = math.inf


def compare(a: ChampionshipEntry, b: ChampionshipEntry):
    """-1 if a ranks BEFORE b.  Order: higher points, more wins, lower sum of positions,
    lower best fastest lap, lower racer id.  A strict total order (id is unique)."""
    if a.total_points != b.total_points:
        return -1 if a.total_points > b.total_points else 1
    if a.wins != b.wins:
        return -1 if a.wins > b.wins else 1
    if a.sum_of_finish_positions != b.sum_of_finish_positions:
        return -1 if a.sum_of_finish_positions < b.sum_of_finish_positions else 1
    if a.best_fastest_lap != b.best_fastest_lap:
        return -1 if a.best_fastest_lap < b.best_fastest_lap else 1
    return (a.racer_id > b.racer_id) - (a.racer_id < b.racer_id)


def _grp(r):  # finished < time-limit-unfinished < DNF
    return {"Finished": 0, "Unfinished": 1, "DNF": 2}[r["status"]]


def race_compare(a, b):
    """Section 5 finish order on dict rows {status,time,laps,cps,id}."""
    ga, gb = _grp(a), _grp(b)
    if ga != gb:
        return -1 if ga < gb else 1
    if ga == 0:
        keys = [(a["time"], b["time"])]
    else:
        keys = [(b["laps"], a["laps"]), (b["cps"], a["cps"])]
        if ga == 1:
            keys.append((a["time"], b["time"]))
    for x, y in keys:
        if x != y:
            return -1 if x < y else 1
    return (a["id"] > b["id"]) - (a["id"] < b["id"])


def rank_race(rows, race_id, sort_fn=merge_sort):
    """rows: dicts {id,status,time,laps,cps,lap_times}.  Returns RaceResult list, best first."""
    ordered = sort_fn(rows, race_compare)
    fastest = [(min(r["lap_times"]) if r["lap_times"] else math.inf) for r in ordered]
    best = math.inf
    for r, f in zip(ordered, fastest):
        if r["status"] == "Finished":
            best = min(best, f)
    out = []
    for pos, (r, f) in enumerate(zip(ordered, fastest), 1):
        fin = r["status"] == "Finished"
        pts = rules.POINTS[pos - 1] if fin and pos <= len(rules.POINTS) else rules.UNFINISHED_POINTS
        bonus = rules.BONUS_FASTEST_LAP if (fin and pos <= 10 and f == best and best < math.inf) else 0
        # only ONE racer gets the bonus: lowest id among equal fastest laps
        out.append([r, f, pos, pts, bonus])
    given = False
    res = []
    for r, f, pos, pts, bonus in out:
        if bonus and given:
            bonus = 0
        elif bonus:
            given = True
        res.append(RaceResult(race_id, r["id"], pos, r["time"] if r["status"] == "Finished" else math.inf,
                              f, bonus, pts + bonus, r["status"], r["laps"], r["cps"]))
    return res


def update_championship(entries, results):
    """entries: dict racer_id -> ChampionshipEntry (mutated)."""
    for r in results:
        e = entries.setdefault(r.racer_id, ChampionshipEntry(r.racer_id))
        e.total_points += r.points_awarded
        e.wins += 1 if (r.finish_position == 1 and r.status == "Finished") else 0
        e.sum_of_finish_positions += r.finish_position
        e.best_fastest_lap = min(e.best_fastest_lap, r.fastest_lap)
    return entries
