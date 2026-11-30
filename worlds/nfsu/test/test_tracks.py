"""Shuffle Tracks: the real event data (data/event_records.py) and the shuffle (tracks.py)."""
import unittest
from random import Random

from . import NFSUTestBase
from .. import tracks
from ..data.event_records import GAME_RACE_TYPES, VANILLA_STAGES
from ..data.events import CAREER_EVENTS, TIME_TRIALS


class TestEventRecords(unittest.TestCase):
    def test_every_career_event_has_stages(self):
        for e in CAREER_EVENTS:
            with self.subTest(event=e.number):
                self.assertTrue(VANILLA_STAGES.get(e.number))
        self.assertEqual(set(VANILLA_STAGES), set(GAME_RACE_TYPES))
        self.assertEqual(set(VANILLA_STAGES), set(range(0, 113)))

    def test_time_trials_match_the_wiki(self):
        self.assertEqual(sorted(n for n, t in GAME_RACE_TYPES.items() if t == "Time Trial"), sorted(TIME_TRIALS))

    def test_no_event_mixes_track_families(self):
        # Track ids: 10xx circuit, 11xx sprint, 12xx drag, 13xx drift.
        for n, stages in VANILLA_STAGES.items():
            with self.subTest(event=n):
                self.assertEqual(len({track // 100 for track, _, _ in stages}), 1)

    def test_pools_do_not_share_tracks(self):
        pools = tracks.track_pools()
        self.assertEqual(sorted(pools), ["Circuit", "Drag", "Drift", "Knockout", "Sprint"])
        ids = {name: {track for track, _ in pool} for name, pool in pools.items()}
        for a in ids:
            for b in ids:
                if a < b and (a, b) != ("Circuit", "Knockout"):
                    self.assertFalse(ids[a] & ids[b], (a, b))

    def test_knockouts_keep_to_vanilla_knockout_tracks(self):
        pools = tracks.track_pools()
        self.assertEqual(len({track for track, _ in pools["Knockout"]}), 6)
        self.assertLess(set(pools["Knockout"]), set(pools["Circuit"]))
        self.assertNotIn((1002, 0), pools["Knockout"])

    def test_drift_tracks_never_reverse(self):
        self.assertTrue(all(reverse == 0 for _, reverse in tracks.track_pools()["Drift"]))

    def test_every_pool_has_room(self):
        # Each stage gets a track that is new in its event and not its vanilla track.
        pools = tracks.track_pools()
        for n in tracks.shuffled_events():
            tracks_in_pool = {track for track, _ in pools[GAME_RACE_TYPES[n]]}
            self.assertGreater(len(tracks_in_pool), len(VANILLA_STAGES[n]), n)


class TestShuffle(unittest.TestCase):
    SEEDS = range(200)

    def test_fixed_events_keep_their_tracks(self):
        shuffled = tracks.shuffled_events()
        for n in (0, 112, *TIME_TRIALS):
            self.assertNotIn(n, shuffled)
        self.assertEqual(len(shuffled), 111 - len(TIME_TRIALS))

    def test_shuffle(self):
        pools = tracks.track_pools()
        for seed in self.SEEDS:
            result = tracks.shuffle_tracks(Random(seed))
            self.assertEqual(sorted(result), tracks.shuffled_events())
            for n, stages in result.items():
                vanilla = VANILLA_STAGES[n]
                pool = pools[GAME_RACE_TYPES[n]]
                with self.subTest(seed=seed, event=n):
                    self.assertEqual([laps for _, laps, _ in stages], [laps for _, laps, _ in vanilla])
                    self.assertEqual(len({track for track, _, _ in stages}), len(stages))   # no track twice
                    for (track, _, reverse), (old, _, _) in zip(stages, vanilla):
                        self.assertIn((track, reverse), pool)
                        self.assertNotEqual(track, old)

    def test_same_seed_same_tracks(self):
        self.assertEqual(tracks.shuffle_tracks(Random(5)), tracks.shuffle_tracks(Random(5)))
        self.assertNotEqual(tracks.shuffle_tracks(Random(5)), tracks.shuffle_tracks(Random(6)))

    def test_slot_data(self):
        data = tracks.slot_data({4: ((1201, 2, 1),), 20: ((1202, 2, 0), (1206, 2, 1))})
        self.assertEqual(data, {"4": [[1201, 2, 1]], "20": [[1202, 2, 0], [1206, 2, 1]]})


class TestShuffleTracksOff(NFSUTestBase):
    options = {}

    def test_no_track_stages(self):
        self.assertIsNone(self.multiworld.worlds[self.player].fill_slot_data()["track_stages"])


class TestShuffleTracksOn(NFSUTestBase):
    options = {"shuffle_tracks": True}

    def test_track_stages_in_slot_data(self):
        world = self.multiworld.worlds[self.player]
        data = world.fill_slot_data()["track_stages"]
        self.assertEqual(sorted(int(n) for n in data), tracks.shuffled_events())
        self.assertEqual(data, tracks.slot_data(world.track_stages))
