# Mobile Suit Gundam: Gihren's Ambition - War for Zeon Independence (PlayStation 2): English Translation

This is an English fan translation of *Kidou Senshi Gundam: Gihren no Yabou - Zeon Dokuritsu Sensouki* (機動戦士ガンダム
ギレンの野望 ジオン独立戦争記, Bandai 2002, SLPS-25120) for the Sony PlayStation 2, by **shadwolf-labs**. The game is a
strategy game of the One Year War: you lead Zeon, the Federation or an army of your own, research and build mobile suits,
answer your officers' proposals and decide how history goes.

The companion disc in English: [Strategy Instructions](https://github.com/shadwolf-labs/gundam-gihren-warforzeon-guide-ps2-en)
(movies, puzzle, new scenarios and save data for this game).

**Current version: 1.0** (25 December 2026). Download it from [Releases](../../releases/latest).

Also known as: Gihren no Yabou: Zeon Dokuritsu Sensouki, Giren's Ambition: Zeon Independence War, Giren's Greed.

## Screenshots

![Title screen](screenshots/title.png)
![Campaign selection](screenshots/campaign.png)
![Story movie](screenshots/movie.png)
![Dialogue](screenshots/dialogue.png)
![Strategy menu](screenshots/strategy.png)
![Battle planning](screenshots/battle.png)

## Translated

- All dialogue and events, shown in time with the voices.
- Subtitles for the spoken Japanese in the anime movies, which the original game shows without any text.
- All menus, commands, lists, messages, help pages and tutorial diagrams.
- Units, people, areas, development plans and officers' proposals.
- The encyclopedia, the gallery, the chronology and all the endings.
- The text pictures, the title screen, the staff roll and the title of the save on the memory card.
- Name entry with English letters.
- "Translation by shadwolf-labs" on the title screen.

Names follow the official English names of *Mobile Suit Gundam*, as in Bandai's 2001 release. The full lists are in
[`docs/GLOSSARY.md`](docs/GLOSSARY.md) and [`script/names.tsv`](script/names.tsv).

## Patching

The patch applies to the Redump image of the game.

| Your copy (Redump) | Patch |
|---|---|
| `Kidou Senshi Gundam - Gihren no Yabou - Zeon Dokuritsu Sensouki (Japan).iso` | `Gundam.Gihrens.Ambition.War.for.Zeon.Independence.PS2.English.v1.0.xdelta` |

Apply it to the `.iso` with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta patcher.
Check your image first:

| Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|
| 3,524,034,560 | 009138B5 | bfead86229de88b686688fcfcc0fe33b | c6582be9aef894ebeca32c29eea410f81bbec63e |

The patched image has the same size. For its checksums, see the release's `README.txt`.

If you use an emulator, start the patched game normally. An old save state brings the Japanese program back.

## Known limitations

- Songs and cries without words have no subtitles.
- Some staff names are written only in kanji in the game, and a few of those have more than one possible reading.
- The copyright line on the title screen is unchanged.

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game. They need Python 3, Pillow, numpy
and a C compiler (clang or gcc), on Windows (the pictures use Windows fonts). This repository contains no game data.

1. Put the Redump `.iso` in the project folder under the name above, and a copy of it named `test_j.iso`.
2. `clang -O2 -shared -o tools/sd0pack.dll tools/sd0pack.c`
3. `python -X utf8 -I tools/ps2/disc_extract.py "Kidou Senshi Gundam - Gihren no Yabou - Zeon Dokuritsu Sensouki (Japan).iso" work/disc SLPS_251.20 ZZZZZZZ0.MKD ZZZZZZZ1.MKD ZZZZZZZ2.MKD ZZZZZZZ3.MKD ZZZZZZZ4.MKD`
4. `python -X utf8 tools/mkd.py extract`, then `python -X utf8 tools/unpack_all.py` (unpacks the game's files).
5. `python -X utf8 tools/script.py` and `python -X utf8 tools/ovl.py` (list the Japanese text).
6. `python -X utf8 tools/build.py` writes the translation into `test_j.iso`.
7. `python -X utf8 tools/smallpatch.py make ORIGINAL.iso test_j.iso PATCH.xdelta` makes the patch.

[`NOTES.md`](NOTES.md) lists the game's formats and addresses.

## Credits

- Translation and hacking: shadwolf-labs.
- Dialogue font: DejaVu (see `tools/fonts/LICENSE_DEJAVU`).
- *Mobile Suit Gundam* © Sotsu Agency, Sunrise; game © 2002 Bandai.

This is an unofficial fan project, not affiliated with the rights holders. Please own the original game.

## Version history

- **1.0** (2026-12-25): first release.
