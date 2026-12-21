# hd2suite 0.4.0 - Helldivers 2 mod tools (window)

Start: `python app.py` (Python 3.9+ with tkinter, nothing else), or the launcher one folder up.
It only reads and writes `testament_new.sav`. It never touches the game's own files, never talks to the running game,
and has no network code.

## Files
| File | Role |
|---|---|
| `app.py` | window shell: left bar, status line, settings.json, loads every `modules/*.py` |
| `theme.py` | colours, ttk styles, `AutoCombo` (text box with a live suggestion list) |
| `modules/loadout.py` | LOADOUT: the save editor |
| `modules/lab.py` | LAB (BETA): experimental edits and views of the rest of the save (new in 0.4) |
| `modules/settings.py` | SETTINGS: folders and switches |
| `savemap.py` | the full save report (every field and byte, .html + .md) and the field-by-field compare; also a command line tool |
| `data/lab.json`, `data/savemap_names.json` | LAB data: vehicle skins per slot, emote ids; voice lines, weapon entity names, extra ids |
| `savecore.py` | no-window logic: find / read / write saves, item lists, backups, dumps |
| `testament.py` | the save container: LZ4 chunks, crc32, body hash (also a command line tool) |
| `data/items.json` | names by id: kits, weapons, stratagems, `misc` (one list per character slot), `other` (kind unknown) |
| `data/item_types.json` | which ids the game has for each character slot (from the game's public item list) |
| `data/icon_names.json`, `data/cards_poses_from_game_dll.json` | reference only (how the pictures were matched); not read by the program. In the emote list each id belongs with the NEXT entry's textures (see Changes in 0.4.0) |
| `images/` | pictures for the tiles (see below) |
| `icon.png` | the window's icon |
| `tests/check.py` | self-check without a window: LZ4, crc32, body hash, container, item lists, and any saves you give it (read only) |
| `tests/lab_check.py` | 0.4 checks on made-up 0x107 saves: mapped fields, LAB edits change only their bytes, views, report, compare; plus any saves you give it (read only) |

A new tool = one file in `modules/` with `MODULE = dict(name='NAME', order=50, factory=lambda parent, app: Widget(parent, app))`.
The shell gives it `app.say(text)`, `app.settings`, `app.folder(key)`, `app.save_settings()` and the shared theme.

## LOADOUT
- Local / Cloud, path found automatically or typed / browsed, then LOAD.
- Each slot: type to filter, Up / Down / PageUp / PageDown, Enter to pick, Esc to close. A number is used as a raw id.
  Clicking a tile opens that slot's list.
- Character slots (booster, body type, voice, victory pose, player card, title) list only ids of their own kind.
  Victory pose also lists emotes. Ids without a known name show as `id N (name not known)`; a name ending in ` ?` was
  placed by its position in the game's list and is not confirmed.
- FILTER on helmet / armor / cape: which kinds to list and one perk. An armor in the helmet or cape slot gives its perk there.
- FILTER on primary / secondary / throwable: any weapon kind, including support weapons and backpacks. For testing: the
  game may ignore such a value, reset the slot or reject the save.
- "(!)" marks an item that is not in the game's own "seen in the menus" lists in the save (what clears the NEW badge)
  and is not equipped. That is NOT an ownership check (ownership is server side), and items you own but never opened
  in a menu are marked too. Since 0.4 the four lists are read exactly (0x107 saves) instead of scanning the body. A warning is shown before writing
  such an item (switch in SETTINGS). A blank profile has no history, so nothing is marked.
- SHOW / HIDE MISSION FIELDS: stratagems and booster (only used when rejoining a mission).
- APPLY TO SAVE (backup + receipt first; refuses while the game runs, and for cloud while Steam runs), EXPORT COPY, RESET.
- DUMP: raw body .bin, annotated .txt, loadout .json or .csv, written to the dumps folder.
- My loadouts: SAVE / LOAD by name; IMPORT .SAV turns any number of save files into presets (the files are only read).

## LAB (BETA)  - new in 0.4, not battle tested
The rest of the save, mapped on 2026-12-16 from real saves (body version 0x107 only). Nothing here has been confirmed in
game yet: use EXPORT COPY and try the copy first. APPLY uses the same checks as LOADOUT (game closed, Steam rules for
cloud, backup + receipt, read-back) and one extra warning.
- EMOTE WHEEL: the 8 wheel slots + 1 extra id (role unknown). Assigning emotes in game rewrote exactly these bytes.
- VEHICLE SKINS: 12 slots, one per vehicle type (shuttle, hellpod, 4 exosuits, 3 FRVs, Bastion, Maelstrom); skin
  lists from the game's unit customisation table. 0 = default look.
- SEEN LISTS: the four "seen in the menus" lists (cosmetics, weapons, stratagems, emotes + boosters), named.
- PROFILE DATA (read only): war id and war clock, weapon customisation flags, ship voice lines already played,
  unknown counters, recent server ids.
- REPORT + COMPARE: the full save report (every byte, .html + .md into the dumps folder; the online session token is
  hidden), and a field-by-field compare of two saves for single-change tests.
LAB uses the save loaded in LOADOUT (or OPEN OTHER .SAV). Edits made there and in LOADOUT are separate: apply one, then
the other page re-reads the file.

## Pictures
A tile shows `images/<item id>.png`; if there is none, `images/<slot>s/<item name>.png` (for example
`images/titles/free_of_thought.png`). Perk icons: `images/perks/<perk name>.png`.
All of them were made from the game's own files:
armors and helmets rendered in 3D, capes composited flat from their mask and colour table (or the matching player card),
weapon / stratagem / perk / booster / title icons, player cards and emote thumbnails extracted.
Missing: victory pose pictures, emblems on the flat capes, one helmet, two capes.

## Files it writes
`settings.json`, `backups/` (every replaced save + `receipts.jsonl`), `loadouts/`, `dumps/`, `error.log` - all next to
`app.py` unless SETTINGS points the folders elsewhere - and the save you apply to. A save is replaced through a
temporary file and read back; an earlier backup is never overwritten.

Errors: anything unexpected goes to `error.log` and a message box. Exit code 3 = the window could not start and said so.

## State of testing (0.3.2)
- `tests/check.py`: LZ4 against the reference library (`lz4` package, when installed), MurmurHash64A against the
  public C implementation's values, container round trips, item lists. Python 3.10, 3.12 and 3.14.
- Window: every list, filter, build and dump over 13 real saves (formats 0xfe, 0x100, 0x107); APPLY with backup,
  receipt and read-back. Linux with Tk 8.6 (Python 3.12, 3.14), and the official Windows Python 3.14.10 with
  Tk 9.0 under Wine.
- Windows, 2026-11-12, on the author's PC: the launcher .exe starts the program; a save written by 0.3.2 was loaded
  by the game (0.3.2 always packs with its own LZ4 code, never the `lz4` package, so every copy writes the same
  bytes); "Get Python runtime" downloaded, checked (39 of 39 program files validly signed) and tried the official
  Python. One profile, one PC: keep your backups.

## Known limits
- Emote wheel: it IS in testament_new.sav (found 2026-12-16; 0.3.2 said it was not). Editable in LAB, untested in game.
- Names (0.4.0): weapons, stratagems and armour now use the in-game names from the 2026-12-10 game data (Filediver's
  game catalogue + English strings), with 10 armour pieces, 7 weapons and 14 stratagems added. Voices are named from
  an in-game test (Voice 1 to 4; the fifth id has no menu place). A name ending in " *" was read from a game
  file name (player card / emote picture, booster name hash), not from the menu text. Still without a name: 29 player
  cards, 9 poses, 7 boosters, 3 titles (no game record links them to a name); 23 titles keep " ?" (placed by order).
  Pictures of the new items are not in images\ yet.
- A save format newer than 0x107 is opened if the slots can be found, with a warning that writing it is untested.

## Changes in 0.4.0 (2026-12-21)
- LOADOUT: "(!)" and "only items seen" now read the game's four "seen in the menus" lists exactly (0x107), wording
  fixed from "used before" to "seen in the menus"; the loaded save is shared with LAB.
- New LAB (BETA) page: emote wheel and vehicle skin editors (experimental), seen lists, profile data, full save
  report, compare two saves.
- Names: see Known limits. game.dll's emote table pairs each id with the NEXT record's picture (a new profile's
  only emote, 3797678333, is the salute = record 0; the save-tested Helmet Durability Check = headbutt). Read that
  way it agrees with all 8 community emote names and confirms the 9 " ?" emote names; 7 more emotes named from it.
  Emotes ship without pictures in 0.4.0 (the old ones may have been matched one record off).
- Save.build checks that no byte outside the edited fields (and the body hash) changed.
- Tested: tests/check.py 5/5, tests/lab_check.py 4/4 on made-up saves and on real saves (read only), window smoke
  tests under Xvfb (Linux, Python 3.12, Tk 8.6). Not yet run on Windows; LAB edits not yet tried in game.
