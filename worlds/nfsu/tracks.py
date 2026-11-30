"""Shuffle Tracks: career events race on other tracks of their race type.

Only the track and its direction change. Laps, opponents, Bank, rewards and time limits stay with the event.
The stages come from data/event_records.py, read from the game's event records. The race type is the record's
type, not the wiki's: the game races #20 as a drag tournament and #110 as a circuit race.
Each race type only gets tracks in the directions that its own vanilla races use. So a knockout only races where
vanilla knockouts race (6 of the 8 circuit tracks), and drift tracks never run in reverse.
"""
from functools import lru_cache
from random import Random
from typing import Dict, FrozenSet, List, Sequence, Tuple

from .data.event_records import GAME_RACE_TYPES, VANILLA_STAGES, Stage

Track = Tuple[int, int]     # (track id, reverse)

#: Events that keep their tracks: the prologue and the epilogue.
FIXED_EVENTS: FrozenSet[int] = frozenset({0, 112})
#: Race types that keep their tracks: the time limits of a time trial only fit its own track.
FIXED_TYPES: FrozenSet[str] = frozenset({"Time Trial"})


def shuffled_events() -> List[int]:
    """Event numbers (wiki numbering) whose tracks are shuffled."""
    return sorted(n for n, race_type in GAME_RACE_TYPES.items()
                  if n not in FIXED_EVENTS and race_type not in FIXED_TYPES and VANILLA_STAGES.get(n))


@lru_cache(maxsize=None)
def track_pools() -> Dict[str, List[Track]]:
    """Every (track, direction) that the shuffled events of a race type race in vanilla.
    Only pairs the game uses for that type, so no track runs in a direction or mode it may have no data for."""
    pools: Dict[str, set] = {}
    for n in shuffled_events():
        for track, _laps, reverse in VANILLA_STAGES[n]:
            pools.setdefault(GAME_RACE_TYPES[n], set()).add((track, reverse))
    return {name: sorted(tracks) for name, tracks in pools.items()}


def shuffle_tracks(random: Random) -> Dict[int, Tuple[Stage, ...]]:
    """New stages for every shuffled event. Each stage keeps its laps and gets another track of the pool.
    No event races a track twice, and a stage never gets the track it has in vanilla."""
    pools = track_pools()
    result: Dict[int, Tuple[Stage, ...]] = {}
    for n in shuffled_events():
        pool = pools[GAME_RACE_TYPES[n]]
        used = set()
        stages = []
        for vanilla_track, laps, _reverse in VANILLA_STAGES[n]:
            choices = [t for t in pool if t[0] not in used and t[0] != vanilla_track]
            track, reverse = random.choice(choices or [t for t in pool if t[0] not in used])
            used.add(track)
            stages.append((track, laps, reverse))
        result[n] = tuple(stages)
    return result


def is_shuffle_of(number: int, stages: Sequence[Stage]) -> bool:
    """True if `stages` can be a shuffle of the event (from any seed): its laps, tracks of its pool, no track
    twice. The client uses it to tell its own writes from values it does not know."""
    vanilla = VANILLA_STAGES.get(number)
    if number not in shuffled_events() or len(stages) != len(vanilla):
        return False
    pool = set(track_pools()[GAME_RACE_TYPES[number]])
    return (len({track for track, _, _ in stages}) == len(stages)
            and all((track, reverse) in pool and laps == old_laps
                    for (track, laps, reverse), (_, old_laps, _) in zip(stages, vanilla)))


def slot_data(stages: Dict[int, Tuple[Stage, ...]]) -> Dict[str, List[List[int]]]:
    """The shuffle as slot data: {"<event>": [[track, laps, reverse], ...]}."""
    return {str(n): [list(stage) for stage in event_stages] for n, event_stages in sorted(stages.items())}
