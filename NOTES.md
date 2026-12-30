# Technical notes - Gihren no Yabou: Zeon Dokuritsu Sensouki (PS2, SLPS-25120)

## Disc
- DVD, 1,720,720 sectors (3,524,034,560 bytes). BOOT2 = cdrom0:\SLPS_251.20;1, VER 1.04, NTSC.
  CRC32 009138B5, MD5 bfead86229de88b686688fcfcc0fe33b, SHA-1 c6582be9aef894ebeca32c29eea410f81bbec63e.
  Matches the Redump record (checked against libretro's copy of the database).
- SLPS_251.20 (7,142,476), IOP\ (11 modules), ZZZZZZZ0-4.MKD (LBA 1000 / 66511 / 132023 / 197556 / 262979) = game data, DMY.BIN,
  MOVIE\TITLE_BG.M2V, MOVIE\M00 (25 PSS), M01 (16), MM00 (25), MM01 (15).

## Program
- The ELF keeps its symbol table and debug sections: 13,940 symbols, 5,586 functions with real names (work/syms.txt).
- main 0x100000-0x15A480; $gp 0x162470. MKD file 0001 = "MWo3" overlay (header + code + data), loaded at 0x280000 whole, not packed.
- tools/re/mkelf.py joins both into work/full.elf; Ghidra export out/ghidra/export/decomp.c, read with tools/re/fn.py NAME.
  Ghidra refuses this folder's name (long dash): run it from the temp folder.

## MKD containers - tools/mkd.py
- One index for all five, in file 0000: records (u16 first, u16 last, u32 LBA, u32 table offset) ended by 0xFFFF; table = (u16 sector, u16 bytes
  used in the last sector). 5,308 files. A file's length comes from the next entry's sector, so files must stay in order. u16 = at most 65,536 sectors each.
- All but 0000/0001 are packed: "SD0\0", u32 packed size, u32 unpacked size, LZ (tools/sd0.py, routine PS_DecSlide 0x12C690). 880 MB unpacked.
- Unpacked files: MRG (4,020), PTNS pictures (793), FORM 3D models, IECS sound banks. MRG = "MRG\0", size, count, offsets (tools/mrg.py).

## Third Gihren project (added 2026-12-25)
- `..\Mobile Suit Gundam Gihren's Ambition – The Menace of Axis V` (PS2, Axis no Kyoui V) uses the same container family:
  ZZZPS2.MIF index (same record shape as this game's MKD header) + ZZZPS2*.MKD with "SD0"-compressed blocks.
  All three Gihren projects share MKD tools and one glossary - check its NOTES.md before cracking MKD here.

## Companion disc (added 2026-12-26)
- `..\Mobile Suit Gundam Gihren’s Ambition War for Zeon Independence Strategy Instructions` = the Kouryaku Shireisho
  disc (SLPS-25212): one ZZZZZZZ0.MKD (39 MB, same container family) + 86 movies. It copies this project's MKD tools
  and glossary; compare its movies with this game's to share subtitles.

## Text = plain Shift-JIS in the unpacked files
- 09DF-1361 voiced event lines (2,330 files): TX extra glyphs, u32 size + SRF text, PAK mouth movement, VAGp voice; several SRF/PAK/VAG sets per file possible.
  The SRF text is shown on screen: voice clips already have text.
- 0229-0328 development plans (proposal text, result text); 0418-059C encyclopedia (CSV: size, "series","height","weight","text");
  0380-0390 help pages (name\0 text); 0600-06DD command messages; 020B-0217, 03A1-03B1, 13FE-1409 tables with half-width kana names.

## Font
- File 0002: TX = 4-bit glyph sheet, header "TX", u32 size, bits, width, height. Type 2 = 22x22 (1024 wide, 1,510 glyphs), type 1 = 16x16 (256 wide),
  type 0 = 8x16 (128 wide, ASCII + half-width kana, code - 0x20). Code lists (Shift-JIS) follow types 2 and 1.
- FONT_setCode 0x131110: code -> sjis2num -> table -> glyph; missing = "ア". FONT_seek 0x130EE0 advances by a fixed width.

- TWO font files: 0002 (game) and 13FD (memory card screens, title); FONT_JotyuType picks. tools/latin.py puts letters in the same slots of both.
  Styles in memory at 0x188530 (+0x48, 12 bytes per type: page width, columns, cell w, h, advance, line height).
- New FONT_Putc (tools/latin.py) at 0x12C3D0 = PS_DecRunlen, the only free routine there; PS_DecZero is used by GSYS_TenkaiMain for pictures.
  The compiler keeps values in scratch registers across calls: a hook may change only at, v1, a1, a2 before drawing.
- The ELF keeps relocation tables (.relmain 0x5F8B40, .reloverlay.bin 0x611BD0): every pointer to a string / routine can be found exactly.
- RAM 0x5AAD18-0x680000 (after the overlay's own memory) looks unused: to be checked before use.

## Test recipe
- captures/pcsx2/cards_keep/sysdata.ps2 = card WITH system data (boots to the title); Mcd001.ps2 without = "SYSTEM LOAD" question first.
- tools/run.py (hidden desktop gihren_ps2_capture, PINE 28150). Title: Left, Circle (makes system data), Circle x3, Start.

## Pictures: PTNS - tools/ptns.py (all 2,288 decode; 1,835 different)
- "PTNS", u32 size, u8 kind, u8 patterns, u8 groups, group counts, padding, then u32 palette block, u32 single pictures, u32 group pictures.
  Picture = TX (bits, width, height, pixels) plain or packed as CMP0 (PS_DecZero: zeros count, literal count). 256-colour palettes are swizzled.
- Pictures holding Japanese: 0005 (military map), 0008 / 0009 (strategy menu), 000A (battle commands), 0210 (title + gallery), 059E/059F (phase labels),
  05FB-0620, 06BA-06CC, 06CE-06D6 (manual diagrams), 06DB-06DD, 1410-1411 (campaign titles), 13A3 (staff roll, 34 pages), 140A-140E (phase titles),
  140F (army names). Everything else is art. 06D9 is a dummy, 13A4/13A5 are "SAMPLE" pictures.

## Program changes, second round
- Relocation info>>8 is a SYMBOL index; the address is stored in place (type 2 word, 5/6 hi/lo, 4 jal). tools/ovl.py moves strings and corrects pointers.
- Start-up code 0x100008 clears 0x15A480-0x1FA0000; ours skips 0x5B0000-0x680000 = our memory block, loaded by the 6th program header
  (file offset 0xCC000, over .debug). tools/subs.py. An overlay clear once wiped the block when it started at 0x5AB000.
- MRG: the u32 just before each member = exact length of that member; members keep offset mod 16. tools/script.py apply().
- Packing with tools/sd0pack.dll (C, optimal parse): whole build about 35 s.
- Movies: m_mov_list 0x4EDA00 (34 bytes x 81), MoviePlay_Task 0x35FDD0, picture is a sprite, so FONT_Print text lies on top. Start skips.

## Names, tables and small strings (added 2026-12-25)
- Fixed-record tables (units, weapons, people, areas, development plans) in files 20B, 20D-20F, 13FB, 13FE-1409: script/tables.tsv + tools/tables.py, replaced in place.
  Record sizes: tables.SHAPE. Plan names: member of 11,350 bytes, 50 a record, name 35 bytes with the zero.
- The game widens half-width text before printing (CORD_HankakuToZenkaku); the patch WIDE at 0x14EECC makes it leave ASCII alone.
- script/en/addr.json = English for one address (short words the extraction skips, or a word that needs another English there). Up to 7 letters: 8-byte slot.
- Menu entries are "title 0 description 0" and the program finds the description at a fixed distance: a title may not be longer than the Japanese (ovl.py pads it, warns).
- Percent: full-width sign only (FONT_Print reads ASCII % as a code).
- Help/mission pages with a picture: member 0 has 8 int16 a page (on, 0, place, 0, w, h, w, h); build.page() wraps the text round the picture.

## Text routines that assumed Japanese (patched in tools/build.py)
- 0x3F5210 kpwin_ConvString (development proposals): put ranks for digits and never got past an ASCII letter: THE GAME HUNG. Now a plain copy.
- 0x3F70D0 strplan (plan name in confirmation boxes): same idea, now a plain copy.
- 0x3FB98C kakunin_meisyouTenkai (confirmation boxes): copied two bytes at a time, so codes like *h at odd places were missed. ASCII is now copied singly.

## Movies
- 81 PSS. M00_M01..M01_M39 have speech; M00_M00 is a trailer of another game with Japanese title cards; M00_M23, M01_M40 and all MM clips: no speech, no Japanese in the picture.
- script/subs/movies.txt (English + the Japanese words each line starts at) -> tools/subtime.py -> movies.json -> tools/subs.py (drawn by the game over the untouched movie).
- Skipping on first viewing: L1+R1 held + Start, once the movie plays.
- Staff roll = picture file 13A3: script/en/roll.txt + tools/roll.py.

## Test helpers
- Frame counter 0x16E060 (60 a second). Campaigns cleared flags 0x1FF8390/91/92 (bytes): poke 01 01 01 at the title and every campaign is open (test emulator only).
- Save states of an older build show a black screen when the disc layout changed: boot afresh (work/camp.sh, st7.sh).

## Later findings (2026-12-25)
- Packing for a small patch: tools/splice.py + sd0_splice (sd0pack.c) keep the original packed pieces of unchanged contents, in step with the groups of 8. disc.py packs a grown file
  tightly only where its container is out of room.
- 88 files (0BE0-6, 0DD5-A, 0E0A-C, 121A-1220, 1362-13A2) are packed twice on the original disc, but the loader unpacks once; ours are packed once. 0BE6 and 121B seen working.
- Text files: events 09DF-13A2, endings 13FD-1443 without the tables 13FD-1413. 0380-039D and area names in 03A1-03B1 are developer text, not shown.
- Name entry: KanaTbl 0x4ED3E0, 60 cells of 3 bytes, now A-Z a-z . - ' ! ? & , ; accent-mark cells made plain; 7 letters at most (as in the original).
- Save titles need double-width letters: routine `wide` in tools/subs.py.
- Test emulator only: IF-LEVEL 0x1FF8388; gallery flags 0x1FF8D98 (0x1E4 bytes of 1); any ending: work/ending.sh TYPE NUM SHOTS GAP; any event: work/forceev.sh FILE.
- Voiced messages: text is revealed over the voice's length (SRF +0xC, frames) by letters counted in 0x4B0620, which skipped ASCII: English came only at the end. Fixed: subs.CHARSIZE, subs.reveal.
  Skipping: Cross while the voice runs; Circle works once the arrow shows (as in the original).
