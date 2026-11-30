"""Dump the career event records ("GCareerRace", 0x14C bytes each) from an EE RAM snapshot.

    python tools/research/dump_event_records.py tools/scans/set2.bin [--write worlds/nfsu/data/event_records.py]

Finds the records by the prerequisite list of game #6 (int16 1..5 at +0x9C), then the pointer table that points
at them, checks every record against data/events.py and lists the tracks per race type. --write generates the
data module with the vanilla stages (track, laps, reverse) of every event. Only numbers go into that file.

Record layout (PC data format from the Nikki library, Support.Underground1/Class/GCareerRace.cs; +0x18, +0x9C
and +0xA8 were found on the PS2 independently, research/Patch_Kartenfreigabe.md):
  +0x00 i32 id   +0x04 i32 behaviour (0 normal, 1 tournament, ...)   +0x08 i32 race type   +0x18 i32 stars
  +0x1C 3 x f32 time limit   +0x28 3 x f32 Bank   +0x38 5 x unlock (12 bytes), +0x74 i32 count
  +0x78 8 x stage (u16 track, u8 laps, u8 reverse), +0x98 i32 count   +0x9C 6 x i16 prerequisites,
  +0xA8 i16 mode, +0xAA i16 count   +0x128 i32 opponent count
"""
import argparse
import pathlib
import struct
import sys
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "worlds" / "nfsu" / "data"))
from events import EVENTS  # noqa: E402

RECORD_SIZE = 0x14C
STAGES, STAGE_COUNT, MAX_STAGES = 0x78, 0x98, 8
PREREQS, MODE, PREREQ_COUNT = 0x9C, 0xA8, 0xAA
RACE_TYPES = {0: "Circuit", 1: "Drag", 2: "Sprint", 3: "Drift", 4: "Time Trial", 5: "Knockout"}
BEHAVIOURS = {0: "normal", 1: "tournament", 6: "rank", 8: "invalid"}
TABLE_ENTRIES = 256
INDEX_GAPS = (85,)            # data/addresses.py event_index_gaps (NTSC-U): no record at game index 85


def wiki_number(game_index: int) -> int:
    return game_index - sum(1 for gap in INDEX_GAPS if gap < game_index)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("snapshot")
    ap.add_argument("--write", help="generate the event_records data module here")
    args = ap.parse_args()
    ram = pathlib.Path(args.snapshot).read_bytes()
    u32 = lambda a: struct.unpack_from("<I", ram, a)[0]  # noqa: E731

    # 1. The record of game #6 by its prerequisite list.
    rec6 = None
    pos = ram.find(struct.pack("<5h", 1, 2, 3, 4, 5))
    while pos >= 0:
        rec = pos - PREREQS
        rid, = struct.unpack_from("<i", ram, rec)
        mode, count = struct.unpack_from("<hh", ram, rec + MODE)
        if rid == 6 and mode == 0 and count == 5:
            rec6 = rec
            break
        pos = ram.find(struct.pack("<5h", 1, 2, 3, 4, 5), pos + 2)
    if rec6 is None:
        sys.exit("No event record found (game #6 with prerequisites 1..5).")
    print(f"record of game #6 at 0x{rec6:08X}")

    # 2. The pointer table: 256 u32, entry 6 = rec6.
    tables = []
    needle = struct.pack("<I", rec6)
    pos = ram.find(needle)
    while pos >= 0:
        base = pos - 6 * 4
        if base >= 0 and pos % 4 == 0:
            entries = [u32(base + 4 * n) for n in range(TABLE_ENTRIES)]
            valid = sum(1 for p in entries if p and p < len(ram) - RECORD_SIZE and u32(p) == entries.index(p))
            if valid > 50:
                tables.append((base, entries, valid))
        pos = ram.find(needle, pos + 4)
    if not tables:
        sys.exit("No pointer table found for the records.")
    for base, _, valid in tables:
        print(f"pointer table at 0x{base:08X}: {valid} entries point at a record with the matching id")
    table, entries, _ = tables[0]

    # Code references (lui hi / addiu lo) to the table.
    hi, lo = (table + 0x8000) >> 16, table & 0xFFFF
    refs = []
    for a in range(0x00100000, 0x00480000, 4):
        w = u32(a)
        if w >> 26 == 0x0F and w & 0xFFFF == hi:                 # lui
            reg = (w >> 16) & 31
            for b in range(a + 4, a + 40, 4):
                x = u32(b)
                if x >> 26 == 0x09 and (x >> 21) & 31 == reg and x & 0xFFFF == lo:   # addiu reg, reg, lo
                    refs.append(a)
                    break
    print("code references (lui/addiu) to the table:", ", ".join(f"0x{a:08X}" for a in refs) or "none")

    # 3. The records.
    records = {}
    for n, p in enumerate(entries):
        if not p or p >= len(ram) - RECORD_SIZE:
            continue
        rid, behaviour, rtype = struct.unpack_from("<iii", ram, p)
        stars, = struct.unpack_from("<i", ram, p + 0x18)
        bank = struct.unpack_from("<3f", ram, p + 0x28)
        count, = struct.unpack_from("<i", ram, p + STAGE_COUNT)
        stages = tuple(struct.unpack_from("<HBB", ram, p + STAGES + 4 * i) for i in range(min(count, MAX_STAGES)))
        opponents, = struct.unpack_from("<i", ram, p + 0x128)
        records[n] = dict(addr=p, id=rid, behaviour=behaviour, type=rtype, stars=stars, bank=bank,
                          stages=stages, stage_count=count, opponents=opponents)
    addrs = sorted(r["addr"] for r in records.values())
    strides = Counter(b - a for a, b in zip(addrs, addrs[1:]))
    print(f"{len(records)} records, 0x{addrs[0]:08X}..0x{addrs[-1] + RECORD_SIZE:08X}, address steps {dict(strides)}")
    print(f"Game index from: record id == table index for {sum(r['id'] == n for n, r in records.items())}"
          f" of {len(records)}")

    # 4. Agreement with data/events.py.
    agree = Counter()
    total = 0
    for n, r in sorted(records.items()):
        e = next((e for e in EVENTS if e.number == wiki_number(n)), None)
        if e is None or n in INDEX_GAPS:
            print(f"  game #{n}: no event in data/events.py")
            continue
        total += 1
        game_type = RACE_TYPES.get(r["type"], f"?{r['type']}")
        checks = {
            "stars": r["stars"] == (e.reputation_required or 0),
            "type": game_type == e.race_type,
            "tournament": (r["behaviour"] == 1) == e.tournament,
            "bank": all(b is None or abs(f - b) < 0.5 for f, b in zip(r["bank"], e.bank)),
        }
        agree.update(k for k, ok in checks.items() if ok)
        bad = [k for k, ok in checks.items() if not ok]
        if bad:
            print(f"  game #{n} (wiki #{e.number} {e.name}): differs in {', '.join(bad)}: type {game_type}, "
                  f"behaviour {r['behaviour']}, stars {r['stars']}, bank {[round(b) for b in r['bank']]}")
    print("Agreement with data/events.py: " + ", ".join(f"{k} {agree[k]}/{total}"
                                                         for k in ("stars", "type", "tournament", "bank")))

    # 5. Stages and tracks per race type.
    print("== stages per event (game index, wiki number, type, stages as track/laps/reverse)")
    tracks = defaultdict(Counter)
    for n, r in sorted(records.items()):
        if n in INDEX_GAPS:
            continue
        t = RACE_TYPES.get(r["type"], f"?{r['type']}")
        kind = t + (" tournament" if r["behaviour"] == 1 else "")
        print(f"  #{n:3d} wiki #{wiki_number(n):3d} {kind:20s} {r['stage_count']} stages: "
              + " ".join(f"{s[0]}/{s[1]}/{s[2]}" for s in r["stages"]))
        for s in r["stages"]:
            tracks[t][s[0]] += 1
    print("== tracks per race type (track id: uses)")
    for t, c in sorted(tracks.items()):
        print(f"  {t}: " + ", ".join(f"{k}:{v}" for k, v in sorted(c.items())))
    shared = {(a, b): sorted(set(tracks[a]) & set(tracks[b])) for a in tracks for b in tracks if a < b}
    for (a, b), ids in shared.items():
        if ids:
            print(f"  shared {a} / {b}: {ids}")

    if args.write:
        numbers = {e.number for e in EVENTS}
        career = [(n, r) for n, r in sorted(records.items())
                  if n not in INDEX_GAPS and wiki_number(n) in numbers and r["stages"]]
        lines = [
            '"""Vanilla stages and race types of the career events (NTSC-U), read from the event records in RAM.',
            "",
            "Generated by tools/research/dump_event_records.py – do not edit by hand.",
            "VANILLA_STAGES: wiki event number -> stages, each (track id, laps, reverse).",
            "GAME_RACE_TYPES: wiki event number -> race type of the record (+0x08). It differs from the wiki",
            "(data/events.py) for #20 (a drag tournament) and #110 (a circuit race).",
            f"Records: pointer table 0x{table:08X} (256 x u32, indexed by the game's event index).",
            '"""',
            "from typing import Dict, Tuple",
            "",
            "Stage = Tuple[int, int, int]",
            "",
            "VANILLA_STAGES: Dict[int, Tuple[Stage, ...]] = {",
        ]
        for n, r in career:
            stages = ", ".join(f"({s[0]}, {s[1]}, {s[2]})" for s in r["stages"])
            lines.append(f"    {wiki_number(n)}: ({stages}{',' if len(r['stages']) == 1 else ''}),")
        lines += ["}", "", "GAME_RACE_TYPES: Dict[int, str] = {"]
        for n, r in career:
            lines.append(f"    {wiki_number(n)}: {RACE_TYPES.get(r['type'], str(r['type']))!r},")
        lines.append("}")
        pathlib.Path(args.write).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {args.write}")


if __name__ == "__main__":
    main()
