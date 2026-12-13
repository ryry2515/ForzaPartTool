<p align="center"><img src="docs/images/banner.svg" alt="ForzaPartTool: edit Forza Horizon 1 cars" width="100%"></p>

<p align="center">A Windows desktop app for editing the cars of <b>Forza Horizon 1</b> (Xbox 360, on Xenia or a modded console).<br>
3D model viewer, part editing, custom models and DLC export, plus Python libraries for the game's file formats.</p>

<p align="center"><img alt="Windows" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078d4"> <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776ab"> <img alt="License" src="https://img.shields.io/badge/license-MIT-green"> <a href="https://github.com/ryry2515/ForzaPartTool/actions/workflows/tests.yml"><img alt="Tests" src="https://github.com/ryry2515/ForzaPartTool/actions/workflows/tests.yml/badge.svg"></a></p>

<p align="center"><a href="#features">Features</a> · <a href="#file-formats">File formats</a> · <a href="#getting-started">Getting started</a> · <a href="#building-from-source">Building</a> · <a href="#known-limitations">Limitations</a></p>

> You need your own copy of the game (a Games on Demand folder, an `.iso` or an extracted folder). Nothing from the game is in this repository. Modding is at your own risk: keep a backup of your game files and your save, and test one change at a time. Not affiliated with Microsoft, Turn 10 or Playground Games.

## Features

**Viewer**

| | |
|---|---|
| 3D car view | Every part with its LODs (0-5), per-part show/hide/isolate, filter box, selection box, normals and wireframe |
| Textures | Per-material textures from the car's own atlases ("all textures"), damaged versions, and single-atlas inspection |
| Wheels | The file holds one wheel at the centre; the viewer draws it at the four corners from the car's wheelbase and track (or hides it) |
| Interior | The driving model's low-detail interior can be replaced in the preview by the sharp interior of the cockpit model, with lit dials; a model switcher opens the driving, close-up/photo and cockpit files |

**Editing**

| | |
|---|---|
| Parts | Move / rotate / scale with a gizmo (snaps to 1 cm, 1 degree and 1 %, so 90 degrees is easy to hit; hold Alt to turn snapping off; one handle can scale all sides together) or numbers, mirror, rename, merge into another part, copy a part from another car, delete or retarget sub-meshes, hide a part from the game; every step undoable |
| Sub-parts | Click a name under a part (a material, all LODs together): rename it, give it a flat colour, take it out as a part of its own or move it into another part (or drag it onto a part in the list); it glows in the view |
| Glass and lamps | Window tint, lamp glass tint and strength, bulb colours and brightness (the car's `ShaderSettings.xml`), shown in the view and saved with the car |
| Both models | Edits can be applied to the driving model and the close-up/photo model together |
| Custom models | Import FBX, GLB/glTF or OBJ (and, as an experiment, a part from a modern Forza game: a `.modelbin`, sharpest LOD, no textures), place it with the gizmo, and add it as its own part (stays selectable and movable) or merge it into an existing part; automatic LODs; optional texture painted into the car's atlas |
| Lights and exhausts | Light records and exhaust emitters, with position and colour |
| Physics | Collision spheres, hull and body numbers (wheelbase, track, ride height, bounding box) |
| Other tabs | Skeleton and animations (`.gr2`), archive browser, string tables, texture viewer and replacement |

**Saving**

| | |
|---|---|
| Save project | Saves everything you have done in the tool (the open model with its edits, staged files and painted textures, body numbers) as one `.fptproj` file without writing anything into the game; open it again later or drag it onto the window. Exporting as a DLC car also saves one next to the package |
| Export car ZIP | A replacement car archive for an extracted game or DLC copy |
| Apply to existing car | Writes into a writable game or DLC folder (a `.bak` is made once) |
| Export as a new DLC car | A new car with its own ID and database rows, as a Xenia folder and/or console package, using your edited files; the output folder is remembered. It also writes the project, the model as OBJ + MTL (for Blender), and an experimental folder of `.modelbin` files, one per part |
| Priority files (command line) | `toolkit/priority_pack.py` (in the Windows program: `ForzaPartTool.exe --priority-pack`, run from a command prompt) packages files that replace base-game files by path, in a `_pri_100001` folder that the game asks before the base game. Not in the window yet; checked offline only. See [docs/priority-files.md](docs/priority-files.md) for what was measured, what is not known and a one-file in-game test |
| Export as DLC, replace mode | Replaces the open car in place: **the same Data_Car id**, the database change as a plain-text **`.sql` file** (`INSERT OR REPLACE INTO [Data_Car] ...`, run by the game at start-up like the Wheel Adder's `execute.sql`) with `MediaName` set to the name of the folder you made for the new model. The new name must be the same length as the original. A readable copy of the `.sql` is written next to the package. Checked offline only |

Also: a loading bar while cars load, **Unload car**, and remembered game and DLC folders. Saved settings live in `%APPDATA%\FH1CarbinEditor` (the folder keeps its first name so nothing is lost on upgrade) and never leave your computer.

## Screenshots

<p align="center"><img src="docs/images/screenshot-3d-view.png" alt="The 3D view with an Audi RS4 loaded, the parts list on the left and the part panel on the right" width="100%"></p>

| | |
|---|---|
| <img src="docs/images/screenshot-parts-list.png" alt="The parts list filtered to bumper parts, showing only those parts in the 3D view"> | <img src="docs/images/screenshot-edit-in-progress.png" alt="An edit in progress: the wing selected with the move gizmo and a move value typed in"> |
| Filter the parts list to work on a few parts | Select a part and move it with the gizmo or by numbers |

## File formats

| Extension | What | Read | Write |
|---|---|---|---|
| `.carbin` | Car models (sections, LOD vertex pools, sub-meshes, draw lists, lights, exhausts) | yes | yes |
| `.fptproj` | A ForzaPartTool project (a zip: the open model, staged files, car origin, body numbers) | yes | yes |
| `.modelbin` | Models of newer Forza games (experimental: geometry only, no textures, not tested in the game) | yes (sharpest LOD) | yes (one per part, on DLC export) |
| `.obj` + `.mtl` | Wavefront model, for Blender | yes (custom model) | yes (on DLC export) |
| `.xds` | Xbox 360 textures (DXT1/3/5, 8888) | yes | yes |
| `.zip` (car archives) | Xbox LZX-compressed members | yes | yes |
| `.gr2` | Granny skeletons and animations | yes | yes |
| `physicsdefinition.bin`, `MAXData.xml` | Collision shapes and body data | yes | yes |
| `gamedb.slt` | The game database (copied into merge databases) | yes | merge DB |
| string tables (LSB2) | Car and UI text | yes | no |
| STFS, Xenia DLC folders | DLC packages | yes | yes |

## Getting started

Requirements: Windows 10/11 and the Microsoft Edge **WebView2 Runtime** (already on current Windows 11; the app tells you if it is missing). No Python needed.

1. Download `ForzaPartTool-<version>-windows.zip` from [Releases](../../releases) and extract it anywhere.
2. Run `ForzaPartTool.exe`. The editor opens in its own window; it does not use your browser.
3. **Settings:** choose your FH1 game (folder, `.iso` or GoD container) and, for Xenia, your DLC folder (`...\4D5309C9\00000002`). Press *Save paths & load cars*.
4. **Cars:** right-click a car → *Import*, then edit. The program is built from this source with `packaging/build_windows.py`; the release page lists the SHA-256 of the zip.

Windows may show **"Windows protected your PC"** because the program is not code-signed (a signing certificate costs money). Click **More info**, then **Run anyway**. To be sure the file is the real one, compare its SHA-256 with the `.sha256` file on the Releases page.

## Building from source

```
pip install numpy pywebview pyinstaller
python toolkit/selftest.py "<your 4D5309C9 game folder>"        # checks the libraries against your files first
python toolkit/carbin_editor/server.py --game "<game folder>" --dlc "<...\4D5309C9\00000002>"    # run from source
python packaging/build_windows.py --version 2.7.0                # the Windows program, in build/
```

To change the real cars you need a writable copy of the game, because a disc image is read-only. `python toolkit/extract_game.py "<game folder>" "<empty output folder>"` writes one (about 7 GB; it skips files already there, so it can be repeated after an interruption). Use that folder as the game folder in *Settings*, then *Apply to existing car*.

Python 3.10+. The libraries need only the standard library and `numpy`; the desktop window needs `pywebview`. three.js is bundled, so the editor works offline. More: `toolkit/carbin_editor/README.md` (editor) and `toolkit/README.md` (libraries and command-line tools).

## macOS and Linux

The Windows download is for Windows, but the editor itself is Python plus a web page, so it runs anywhere Python 3.10 or newer does:

```
pip install numpy
python toolkit/carbin_editor/server.py --game "/path/to/extracted/game" --dlc "/path/to/dlc/folder"
```

It starts a local server (only your own computer can reach it) and opens your default browser. Compared with the Windows window:

- There is no native **Browse** button: type or paste folder paths into the fields.
- The check that refuses to write while Xenia is running is skipped.
- Reading the game's compressed archives uses a pure-Python decoder instead of the Windows fast path. Measured on Windows with `FH_NO_FAST_LZX=1` (which forces the Python decoder) on one 2 MB car model: 0.03 s with the fast path, 0.52 s with the Python decoder, about 17 times slower but still half a second per model (one run, warm cache). A whole-game scan would feel the difference more.
- Settings are kept in `~/.config/FH1CarbinEditor`.

What has been checked: the test suite runs on macOS in GitHub Actions, and the server was started and served the editor page on macOS 13. Editing real game files on a Mac has not been tried. Running the edited car still happens in Xenia or on your console.

## Tests

```
pip install pytest numpy
python -m pytest tests          # integration tests need your own game: set FH1_GAME (and optionally FH1_DLC) to its folder; they skip without it
node --test tests/*.test.mjs
```

The Python and JavaScript suites cover the carbin reader/writer, every edit operation, saving and exporting, the library, settings, and the viewer's material rules. A larger check (every carbin of the base game and both DLC packs opened, rebuilt and validated, and the edit operations run at random on hundreds of cars) found and fixed the bugs listed in the release notes.

## Known limitations

- What has been seen working **in the game**: adding models onto a car, painting a texture into a car atlas, copying a car into a new DLC car that was bought and driven, a plain-text car name, changing wheelbase, changing collision spheres. The viewer is an approximation of the game's materials and lighting. Anything else is tested offline only.
- New shop upgrades cannot be created yet (existing upgrade slots work). Part names must be plain ASCII without spaces, because the file format only stores them that way.
- `FOR_F350SuperDuty_08_lod0.carbin` is an empty placeholder in the game and cannot be opened.
- Forza Horizon 6 cars are not supported yet.
- The **desktop window is Windows only** (it uses WebView2). On macOS and Linux the editor opens in your browser instead: see [macOS and Linux](#macos-and-linux). The libraries run anywhere Python does.

## Security

The editor serves itself to its window on `127.0.0.1` only, with a random per-run secret. See [`SECURITY.md`](SECURITY.md).

## Credits

- The name **ForzaPartTool** comes from Warshack4874.
- [three.js](https://threejs.org/) (MIT), bundled for the 3D view.
- Granny `.gr2` handling follows the layout documented by the community (`toolkit/gr2.py`, MPL-2.0).
- [Xenia](https://xenia.jp/) for running the game, and the Forza modding community for format knowledge.
- [ForzaTech Studio](https://github.com/D3FEKT/ForzaTechStudio) by D3FEKT (MIT; its bundle library carries Nenkai's copyright): the `.modelbin` layout written by `toolkit/modelbin_writer.py` follows its Modelbin Creator (a Python reimplementation, no code copied).

See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) for licences of bundled code. Licence: MIT ([`LICENSE`](LICENSE)), except `toolkit/gr2.py` (MPL-2.0 header) and the bundled three.js files (MIT).
