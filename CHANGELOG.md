# Changelog

Notes for each release, newest first. The Windows download for each version is on the [Releases page](https://github.com/ryry2515/ForzaPartTool/releases).

## 2.7.0 (2026-12-13)

- **Driver tab: textures and skeleton.** A custom driver needs all three. Export any driver texture (`Driver01_D`, `Driver02_D`, ...) as PNG and import it back at the same size; move bones of the DriverLOD skeletons (each file has a 1-bone root and a 69-bone body skeleton); everything goes out together in the same priority-file package. Two-channel normal maps (13 textures) and `hands.GR2` are not supported yet.

## 2.6.1 (2026-12-12)

- **Driver tab:** the two drivers come first: Driver 1 (T-shirt, bare head) and Driver 2 (leather jacket and helmet, the multiplayer driver). One model can replace a driver and its pose variants (`_left`, `_New`), each keeping its own bone weights.

## 2.6.0 (2026-12-12)

- **Driver tab:** list the driver files of `media/cars/Driver.zip`, export one as OBJ, import your own model back (it takes the bone weights of the nearest vertex of the file it replaces), and export the changed driver as priority files. Experimental: not yet seen in the game.
- **Driver archive:** the LZX reader now reads every file of `Driver.zip` (two decoder fixes: no pad byte after an odd-length stored block, and a short last frame).
- **macOS and Linux:** `python toolkit/carbin_editor/server.py` now serves the editor and opens your default browser there (the desktop window stays Windows only). See the README section "macOS and Linux".
- **CI:** tests run on Linux, Windows and macOS; a Windows build check, CodeQL scanning and Dependabot were added; the Windows zip can be built on GitHub's runners from the Actions tab.
- Documentation: screenshots, bug report form, contributing guide.

## 2.5.0 (2026-11-28)

New: overwrite a base-game car with priority files from the window (File tab > Export as DLC).

Also in this build: **Unload car** no longer leaves the cockpit interior on screen after the car was reloaded by an edit.

## 2.4.2 (2026-11-28)

Fixes "The editor could not start. Failed to resolve Python.Runtime.Loader.Initialize" on a freshly downloaded zip. Windows marks the downloaded files as blocked; the program now clears that mark from its own files at startup, and the error dialog explains how to unblock the zip if needed (right-click the zip > Properties > Unblock, then extract).

## 2.4.1 (2026-11-28)

Fixes the shading after importing a model (Replace, Merge, Make a new part).

**What was wrong.** Every imported vertex got its baked lighting from one average fit by surface direction. That lost the car's own shading: stock parts looked washed out or flat after an import (even an unchanged model), and a new part got a generic guess.

**What changed.** A vertex on the car's own geometry now keeps exactly that vertex's baked lighting (same place, same level of detail and material, the replaced part's own vertices first). A vertex on new geometry takes its lighting from the nearby surfaces that face the same way. The average fit is only the last fallback.

**Checked.** On a stock model the average error of the four lighting bytes went from 62 (of 255) to 0.5; a rebuilt Audi RS4 front bumper shows 0 error against the original (it was 45). In the game, on an Audi RS4 test pair, the old tool's bumper looked too light and the fixed tool's looked like the original. 149 tests pass.

SHA-256 of the zip: `734eb52f3233efda6791e1fa751e119ee9a9f22d1ac7415cdaf907bb6389b464`. Extract the whole zip and run ForzaPartTool.exe. Not code-signed: Windows may warn.

## 2.4.0 (2026-11-14)

#### ForzaPartTool 2.4.0

**New: priority files, from the command line** (not in the window yet).

`ForzaPartTool.exe --priority-pack` packages files that replace base-game files by path, in a folder named `<offer>_pri_100001`. In an emulator log, such a folder was asked for a file **before** the base game, and the `_pri_99` folders of ordinary car packs **after** it (and only when the base game lacks the file). So a `_pri_99` folder can only add files, while a `_pri_100001` folder is the kind that can replace them.

Open a command prompt in the program folder and run:

```
ForzaPartTool.exe --priority-pack --help
ForzaPartTool.exe --priority-pack --offer 9500 --name "My override" --out OUT --dir FILES
```

**One-file test:** `ForzaPartTool.exe --priority-pack --offer 935710 --name "Priority A-button test" --out OUT --test-pack "<extracted game folder>"` builds a pack that inverts the colours of the controller A-button icon in the menus. Install it in Xenia (close Xenia first); an inverted icon means the game reads priority files for UI textures.

Details, what is known and what is not: `docs/priority-files.md`.

**Checked offline only.** 23 tests; the packaged program builds the same test pack as the source. **Not yet seen in the game:** whether a replacement is used for each kind of file (UI textures, XML settings, car files), the lowest priority number that beats the base game, and car zips (the game mounts them with directory positions read from its `zipmanifest.xml`). Please report what the test shows.

SHA-256 of the zip: `fb1496a21e839d0c04894f397a9adf1e34b3e5e02ac77a4165a0fa6bd5c3e282`

Extract the zip anywhere and run `ForzaPartTool.exe`. Windows WebView2 Runtime is required. Use your own game and DLC files; nothing from the game is included.

## 2.3.1 (2026-11-12)

#### ForzaPartTool 2.3.1

Fix for replace mode (Export as DLC, "Replace the original car"). Windows only; extract the zip and run `ForzaPartTool.exe` (needs the Microsoft Edge WebView2 Runtime, already on current Windows 11). You need your own copy of the game. Not code-signed, so Windows may warn.

##### Fixed
- **Replace mode no longer adds `ContentOffers` and `ContentOffersMapping` rows.** The game builds its installed-content table by grouping the mapping rows per car, and a car that has such a row is treated as DLC content (it can disappear when the offer is not installed). Base cars have none (166 of 176 in the shipped database). The package now changes only the `Data_Car` row, with the new `MediaName`, as a plain `.sql` file.
- Everything else is as in 2.3.0 (same Data_Car id, new folder name, `execute.sql`).

##### Checked, and not
- Rebuilt; the program starts. The fix only removes two inserts and was found by reading the game's code.
- The replace-mode tests were **not re-run** (they need the extracted game folder, which was not available on the build machine).
- **Still not seen in the game.** Please try one replaced car and report what the Autoshow and garage show.

If you used 2.3.0 for a replaced car and it behaves oddly or disappears, rebuild the package with 2.3.1.

SHA-256 of `ForzaPartTool-2.3.1-windows.zip`: `c8eac68bb100e2b28bc33256b9dd128acd4b8a136233230ec26bc4f9b7002094`

## 2.3.0 (2026-11-11)

#### ForzaPartTool 2.3.0

Replace mode for DLC export, as a plain SQL file. Windows only; extract the zip and run `ForzaPartTool.exe` (needs the Microsoft Edge WebView2 Runtime, already on current Windows 11). You need your own copy of the game. Not code-signed, so Windows may warn.

##### New
- **Replace the original car** (Export as DLC, tick the new box). The package keeps the car's **own Data_Car id** and the database change is a **plain-text `.sql` file** (`execute.sql`, run by the game at start-up like the Wheel Adder's), not a `.slt` database. It is one statement, `INSERT OR REPLACE INTO [Data_Car] ...`, with every column of the car's own row and **`MediaName` changed to the name of the folder you made** for the new model. The car's files go in `media/cars/<new name>/`. The same `.sql` is written next to the package so you can read it.
- The new name must have the same length as the original (the name is also patched inside the binary files); the tool suggests a free one. A name equal to the original is refused, because the game reads a base car's own folder first.
- Because the id stays, the car's upgrades, wheels, thumbnail and your garage rows keep working.

##### Checked, and not
- Checked offline: the patch is run on a copy of the game's database and leaves the same number of cars with only `MediaName` changed; the package passes the folder checks; 124 automated tests.
- **Not seen in the game yet.** Please try one replaced car and report what the Autoshow and garage show.

##### Known limits
- Replace mode copies the open car's files into the package (edited files are used); it does not write the car's wheel or audio files other than the car-model tuning file.
- The `.modelbin` export, glass and lamp tint and flat colours are as in 2.2.0 and still unseen in the game. Forza Horizon 6 cars are not supported.

SHA-256 of `ForzaPartTool-2.3.0-windows.zip`: `d77b6479625bd979fbf0e125113cc83f02372251e8f9da7bff00f53ec8cfcc51`

## 2.2.0 (2026-11-11)

#### ForzaPartTool 2.2.0

Sub-parts, colours, drag and drop, and glass and lamp tint. Windows only; extract the zip and run `ForzaPartTool.exe` (needs the Microsoft Edge WebView2 Runtime, already on current Windows 11). You need your own copy of the game. Not code-signed, so Windows may warn.

##### New
- **Sub-parts.** Click a part in the list, then a name under it (a material, all levels of detail together: "glass", "black", ...). It glows orange in the view and the Part tab shows a panel for just that sub-part: **rename** it, give it a flat **colour**, take it **out as a part of its own** (then it is selectable and movable like any part), **move it into another part**, or delete it.
- **Drag and drop.** Drag a name onto another part in the list to move it there, or onto the box at the bottom of the list to take it out as its own part.
- **Colour.** A free block of the car's body texture is painted with the colour and the sub-part is pointed at it, for this part only or for every part with that material. The first colour on a car takes several seconds because the textures are rewritten. Cars with almost no free room in their body texture cannot take another colour (3 of 14 sampled): the editor says so. Glass, lamps and materials with a texture of their own (carbon fibre, grilles, rims, gauges) are not recoloured this way.
- **Glass & lights tab.** Edits the car's `ShaderSettings.xml`: window tint, lamp glass tint and strength, headlight and tail light bulb colours and brightness. The view shows the change at once; Reset puts the car's own value back. Only the one value is changed in the text, so the 5 stock files that are not well-formed XML still work.
- Every edit is one Undo step, applies to the driving and photo model together when ticked, is saved in `.fptproj` projects and goes into the exported car.
- Painting a texture is about twice as fast (the mip levels are built level by level; same bytes as before).

##### Checked, and not
- Checked offline: 121 automated tests; a random sweep over 54 stock cars (149 edits) where every edit was validated and then undone to the identical file; an exported DLC car reads back the colour, the new part and the tint; the packaged build was driven through recolour, split-out and window tint.
- **Not seen in the game yet:** a recoloured part, a tinted window, tinted lamp glass or bulbs, a split-out part. Window tint and lamp values are ones a few stock cars set themselves (Jeep Grand Cherokee SRT8 window; Camaro SS '69 red lamp glass), which is why they are offered. Please try one change at a time and report what the game shows.

##### Known limits
- A sub-part is one material of one part. A material's name is what the game draws it with: use one of the names the car already has.
- The `.modelbin` export from 2.1.0 is still untested in the game. New shop upgrades cannot be created yet. Forza Horizon 6 cars are not supported.

SHA-256 of `ForzaPartTool-2.2.0-windows.zip`: `620867580bbd4b200462b8b5e683012f819420027c71adccaf777342efe4854e`

## 2.1.0 (2026-11-08)

#### ForzaPartTool 2.1.0

Everything since 2.0.0. Windows only; extract the zip and run `ForzaPartTool.exe` (needs the Microsoft Edge WebView2 Runtime, already on current Windows 11). You need your own copy of the game. Not code-signed, so Windows may warn.

##### New
- **Save project / Open project.** Saves everything you have done to the open car (the model with all edits, staged files and painted textures, body numbers) as one `.fptproj` file without writing anything into the game. Open it later or drag it onto the window. Exporting a DLC car also saves a project next to the package.
- **Export as DLC now also writes your edited model for other tools**, next to the package:
  - `<car>.obj` + `<car>.mtl` for Blender (sharpest level of detail)
  - `<car>_modelbin/` with one `.modelbin` per part, in the layout newer Forza games use. **Experimental:** geometry, normals, tangents and UVs only, **no textures**; materials are names the game looks up in its own library, guessed from the FH1 material names. Checked by reading the files back and comparing with a real Forza Horizon 6 part, **not tested in the game**. The layout follows [ForzaTech Studio](https://github.com/D3FEKT/ForzaTechStudio) by D3FEKT (MIT); see `docs/modelbin-experiment.md`.

##### Changed
- Adding a model with "Driving + photo models" no longer fails when the photo model has no part with that name (for example a hood it leaves out). The model is added there as a new part called `<part>_custom`, and the status line says so. Several same-named parts in the other model still stop the edit, with a message.

##### Fixed
- `add_model failed: zero-size array to reduction operation maximum which has no identity`: automatic LODs on thin or flat parts could produce an empty piece.
- `the new car's database rows collide with existing rows` (a list of `UNIQUE constraint failed: List_Upgrade...Id`) when exporting a DLC car whose donor is a car from an installed DLC package, seen with cars imported from Forza Horizon 2. Those packages' databases do not declare their primary keys, so copied rows kept the donor's Ids. **Reproduced with a stand-in database, not with a real FH2 package: please report if it still happens.**

##### Known limits
- The `.modelbin` export is untested in the game and may be rejected.
- Very heavy models (millions of triangles) export fine but may be too heavy for the game to load; not tested.
- New shop upgrades cannot be created yet. Forza Horizon 6 cars are not supported.

SHA-256 of `ForzaPartTool-2.1.0-windows.zip`: `85ad0219589fce21c3bb80dc2fdb0cfcd5b2ebe4c43238548d422af34cd37d1b`

## 2.0.0 (2026-11-07)

ForzaPartTool 2.0.0

Download `ForzaPartTool-2.0.0-windows.zip`, extract it anywhere and run `ForzaPartTool.exe`. Needs your own FH1 game files and the Microsoft Edge WebView2 Runtime. Windows may warn about an unrecognised app because the exe is not code-signed.

**New in 2.0.0: the move, rotate and scale gizmo snaps.**
- Moving snaps to 1 cm, rotating to **1 degree** (so 90 degrees is easy to hit) and scaling to 1 %. Snapping is relative to where you grabbed the gizmo, so a part does not jump when you start a drag.
- Hold **Alt** to turn snapping off while you drag. Let go and it comes back. The toolbar shows "snap paused (Alt)" while it is held; the **Snap** checkbox turns it off for good.
- New checkbox **Scale all sides together** (on by default): any scale handle resizes the whole part, so you do not have to resize each side. Hold **Shift** to do the opposite for one drag. Both settings are remembered.
- `toolkit/extract_game.py` writes a normal, writable copy of your game from a Games-on-Demand image (about 7 GB), which "Apply to existing car" needs.

Everything from the test builds is included: the experimental `.modelbin` import, the mirror and roof-lining fixes, and the fix for the leftover `tmp*.slt` files in Temp (if you ran an old build, delete those files in `%LOCALAPPDATA%\Temp`).

Checks for this release: 78 Python and 13 JavaScript tests pass. The new snapping was driven in the editor page with synthetic mouse drags: move deltas were exact multiples of 1 cm, rotation angles whole degrees, scale ratios whole percents; with Alt held the values were free and with Alt released they snapped again; scale-all-sides scaled all three axes, and Shift flipped it both ways. The packaged exe starts and loads the page with no errors. A new test also makes sure every module the page imports is served and packaged (a missing one would have blanked the whole page). Not checked in the game: validate exported cars in Xenia or on hardware before sharing. Forza Horizon 6 car import is not included.

SHA-256: a02dd5010096ff3c92e1f4b792fc41c893e9069b82b4252334b954e72487fb3e

Credit: the name ForzaPartTool comes from Warshack4874.

## FH1 Carbin Editor 1.0.0 (2026-11-01)

**FH1 Carbin Editor 1.0.0** for Windows: extract the zip, double-click `FH1 Carbin Editor.exe`, and the editor opens in your browser. No Python needed.

What it does: look at a Forza Horizon 1 car in 3D; move and reshape parts; add your own model (FBX, GLB, OBJ) with a gizmo; edit lights, exhausts, collision physics, skeleton and animations; set a car's name and wheelbase; export a new car as a DLC package (Xenia folder and/or console package) or save into an extracted copy of the game.

First run: open the **Open / Save** tab and enter your game folder (Games on Demand folder, .iso or extracted) and, optionally, your Xenia DLC folder. You need your own copy of the game; nothing from the game is included.

Seen working in the game (Xenia): added models, a painted texture, a copied car bought and driven, a plain-text car name, a changed wheelbase, changed collision spheres. See the editor README for what is only tested offline. Back up your save before testing new content.

Windows may say "unrecognised app" for a program it does not know. The zip was scanned with Microsoft Defender (no threats) and is built from this repository with `packaging/build_windows.py`.

SHA-256 of the zip: `ed2ce486226110ac9cef7d68167d4fa1ced783f4f98ac5d380914bbccda58b65`
