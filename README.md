> **AI notice: the code of this project is not handwritten.** It was written by AI (Claude by Anthropic).

# Need for Speed: Underground – Archipelago

An [Archipelago](https://archipelago.gg) world and PCSX2 client for **Need for Speed: Underground** (PS2,
NTSC-U `SLUS-20811`). Race rewards become checks, and parts, cars and Bank come from the multiworld.

**Version 0.5.0.** Everything listed below was tested in game. Please report bugs in the issues.

## Features

- **Checks** are the game's own race rewards (one per unlock in the "Race Victory Reward" popup, "Victory" for
  events without a reward). The popup shows the Archipelago item you found. Each time trial has one "Victory"
  check; the unique part you pick there stays the game's own.
- **Items:** progressive performance parts, progressive visual parts per category, cars, Event Packs, Bank bonuses.
  The client patches the shop and the car lot so that only received parts and cars can be bought.
- **Events as items:** #1–#5 are open from the start, all other events come in "Event Packs" whose contents
  the seed decides. Tournaments and the finale need reputation stars from received visual parts; optional
  star gates also lock whole tiers. The seven time trials are items of their own ("Time Trial: ..."), not part
  of the packs. The client fills the race map's 12 slots (`/nfsu events`, `/nfsu pin`).
- **Tournaments** are the hard part of a run: several races in a row against strong opponents. Buy and install
  every upgrade you have received before you enter one.
- **Goal:** win the finale "Wrath of Eddie" (needs the "Finale: #111" item, "Samantha's Big Tease", 5 stars and,
  if you set it, a number of time trials), or win a set number of events.
- **Bank:** races pay their normal Bank, or – option *Vanilla Bank Rewards* off – all Bank comes from Bank
  items (with *Large Bank Bonuses* and *Early Bank Bonuses* to tune it).
- **Death Link** (optional): losing a race sends a death; a received death blows your engine ("Blown Engine").
  Tournaments count as a whole: a lost round sends nothing, losing or leaving the tournament does.
- **Shuffle Tracks** (optional): every event races on other tracks of its race type. Laps, opponents, Bank and
  rewards stay with the event; time trials, the prologue and the epilogue keep their tracks.
- **First car:** with a random start car any car can be the first one – or, with *random_shitbox*, one of the five
  weakest cars; the client makes sure you can buy it.
- **Crash-safe:** parts, cars, events and checks come back from the server, and the Bank count lives in your
  save, so a crash or an older save loses nothing.

Details: [game page](worlds/nfsu/docs/en_Need%20for%20Speed%20Underground.md) ·
[setup guide](worlds/nfsu/docs/setup_en.md).

## Quick start

You need your own copy of the game (NTSC-U `SLUS-20811`, as `.iso`). This project contains no game files.

1. Install [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.8 or newer and
   [PCSX2](https://pcsx2.net/downloads) 2.x.
2. From the [releases page](../../releases) (newest release, *Assets*) download **`nfsu.apworld`** and
   **`nfsu_options.html`**. Double-click `nfsu.apworld` to install it (close the Archipelago Launcher first;
   a newer version replaces the old one).
3. **Create your YAML:** double-click `nfsu_options.html` – it opens in your browser (works offline). Enter your
   player name, keep the *Standard* preset or change options and click *Download YAML*.
4. **Enable PINE in PCSX2** (once): *Tools → Show Advanced Settings*, then *Settings → Advanced → PINE Settings*:
   tick *Enable*, slot **28011**.
5. Generate the game in the Archipelago Launcher (*Generate*), host it (upload the `.zip` on
   [archipelago.gg](https://archipelago.gg/uploads) or *Host* in the Launcher), start the game in PCSX2,
   open **NFSU Client** from the Launcher and connect. Start a new Underground Mode career.

Every step is explained in detail for first-time users in the
[setup guide](worlds/nfsu/docs/setup_en.md).

**Optional tracker:** `nfsu_poptracker.zip` from the same release is a pack for
[PopTracker](https://github.com/black-sliver/PopTracker/releases). Put the `.zip` into PopTracker's `packs` folder,
open it and click *AP*: it shows all 111 events (checks done, events you can enter), the time trials and your items.

## Known limitations

- Only the PS2 version, NTSC-U (`SLUS-20811`), is supported.
- The choice event #110 and the finale have no checks. A time trial's found item is shown in its Bank popup
  only (never in the unique part choice), otherwise just in the client.
- A few events show one reward popup more than they have checks (the game also unlocks a track there); that
  popup says "No Archipelago item here.".
- Death Link for a lost tournament is sent when you return to the race map; "Restart Tournament" on the results
  screen sends none.
- Shuffle Tracks is new: a race on a shuffled drift track was tested in game, and the client wrote the tracks of
  all events. Knockouts and tournaments on shuffled tracks were not raced yet.
- Only one program can use PINE at a time. A savestate made while the client runs contains its in-memory patches.

More in the [setup guide](worlds/nfsu/docs/setup_en.md#known-limitations).

## Development

- `worlds/nfsu/` – the world (`items.py`, `locations.py`, `options.py`, `logic.py`, `rules.py`, `world.py`),
  game data in `data/` (`addresses.py` holds every RAM address and code patch), the client in `client/`,
  tests in `test/`.
- `tools/build_apworld.py --archipelago <Archipelago source>` builds `build/nfsu.apworld`.
- `tools/build_options_page.py --archipelago <Archipelago source>` builds `build/nfsu_options.html`, a stand-alone
  page to create a player YAML (generated from `options.py`; template `tools/options_page.html`).
- `tools/build_poptracker.py --archipelago <Archipelago source>` builds `build/nfsu_poptracker.zip`, the
  PopTracker pack (generated from the world's data; drawn panels only, no game assets).
- `tools/pine_memscan.py` – RAM snapshots / search over PINE; `tools/research/` – data scrapers, MIPS disassembler.

Tests run with Archipelago's test runner from an Archipelago source checkout that contains `worlds/nfsu`:
`python -m pytest worlds/nfsu/test`.

## Credits

- Underground Mode event and reward data: [NFS Wiki](https://nfs.fandom.com/wiki/Need_for_Speed:_Underground/Underground_Mode).
- Need for Speed: Underground is a trademark of Electronic Arts. This is an unofficial fan project.

## License

[MIT](LICENSE)
