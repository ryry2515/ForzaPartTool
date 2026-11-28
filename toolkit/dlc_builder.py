"""dlc_builder.py - assemble an installable Forza Horizon 1 DLC package from files you provide.

What it writes (layout measured from a working multi-part pack):
    Media/<offer>.puboffer                                          one space + CRLF
    Media/DLCZips/<offer>_pri_99.zip, <offer>part2_pri_99.zip ...   your car files (stored zip: no compression needed)
    Media/DLCZips/<offer>_pri_99/Media/db/patch/<offer>00_merge.slt rows merged into the game database at boot
    Media/DLCZips/StringTables_pri_99<offer>/<LANG>/<Table>.str     string tables (superset of the base game's)
    Media/DLCZips/stringtables.xml, zipmount.xml                    which tables the pack overrides and where they are mounted
    plus any loose files you pass (for example engine sound banks under Media/DLCZips/<offer>_pri_99/Media/audio/...)

The result can be written as a folder for Xenia (with the .header file Xenia needs) and/or as an STFS file for a modded console.

Priority files (build_priority_files): a package whose only content is files that REPLACE base-game files by path, in
    Media/DLCZips/<offer>_pri_100001/<path as the game sees it, for example media/ui/textures/horizon/controller/A_Button.xds>
The number after _pri_ is the search order: higher numbers are searched first. In an emulator log, a folder named _pri_100001 was asked for a file
before the base game, and the _pri_99 folders of the car packs after it (and only when the base game lacks the file). See docs/priority-files.md.

Typical use:
    from dlc_builder import *
    db = new_merge_db(base_gamedb_bytes, ["ContentOffers", "Data_Car"])     # empty tables with the game's own schema
    db.execute("insert into ContentOffers ...")                              # add your rows
    files = build_files(3070, merge_db=finish_merge_db(db), car_zips={"cars": {"media/cars/XXX/...": b"..."}}, string_tables={...})
    folder = write_xenia_folder(files, "out", 3070, "My pack")               # then copy into Xenia (xenia_install.py) when Xenia is closed
    write_stfs(files, "out/console/" + package_name(3070), "My pack")        # for a modded 360
    verify_folder(folder)

Nothing here installs anything. Close Xenia before installing.
"""
from __future__ import annotations

import io
import os
import sqlite3
import struct
import tempfile
import zipfile
from pathlib import Path

TITLE_ID = 0x4D5309C9
PUBOFFER = b" \r\n"
# Folder priority that is searched BEFORE the base game (measured in an emulator log; the _pri_99 folders of the car packs come after the base game).
OVERRIDE_PRIORITY = 100001
# Language folder names as found in a working pack (and in the base game's string table archives).
LANGUAGES = ["CHT", "DA", "DE", "DEV", "EN", "ES", "FI", "FR", "GB", "HU", "IT", "JP", "KO", "LOC", "MX", "NB", "PL", "RU", "SV", "br", "cz", "nl"]


def package_name(offer: int) -> str:
    return f"4D5309C9{offer:08d}"


def offer_id_text(offer: int) -> str:
    """ContentOffers.ID for offer number `offer` (for example 3060 -> '4D5309C93060FFFF')."""
    return f"4D5309C9{offer:04d}FFFF"


def offer_id_int(offer: int) -> int:
    """ContentOffers.OfferId: the same value as a 64-bit integer."""
    return int(offer_id_text(offer), 16)


def content_offer_row(offer: int, display_name_ref: str, description_ref: str = "") -> dict:
    """A ContentOffers row shaped like the one in a working pack (IsDLC 1, installed and purchased).
    display_name_ref / description_ref are '_&N' string references."""
    return {"ID": offer_id_text(offer), "OfferId": offer_id_int(offer), "DisplayName": display_name_ref, "Description": description_ref,
            "PubOfferingID": offer, "LicenseLevel": 2, "LicenseMask": 0, "IsDLC": 1, "ImagePath": "", "ThumbPath": "",
            "IsInstalled": 1, "IsPurchased": 1, "IsVIP": 0, "Hidden": 0, "IsALaCarte": 0, "SeasonPassOffer": 0}


def make_zip(members: dict[str, bytes]) -> bytes:
    """Stored (uncompressed) zip with the members in the order given. Keep the order of an existing archive when you rewrite one."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for name, data in members.items():
            z.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), data)
    return buf.getvalue()


def stringtables_xml(tables: list[str]) -> bytes:
    body = "".join(f'   <table Name="{t}" /> \r\n' for t in tables)
    return f'<?xml version="1.0" ?> \r\n<stringtables> \r\n{body}</stringtables> \r\n'.encode()


def zipmount_xml(offer: int, extra_mounts: list[tuple[str, str]] = (), strings: bool = True) -> bytes:
    """Mount the string table folder, plus optional extra mounts [(zip/folder name, game path)] such as engine tuning folders."""
    rows = [f'   <zip Name="StringTables_pri_99{offer}" Mount="game:\\Media\\StringTables\\" AltRootPath="game:\\Media\\StringTables\\" ShouldCache="0"  />'] if strings else []
    rows += [f'   <zip Name="{n}" Mount="{m}" AltRootPath="same" ShouldCache="0"/>' for n, m in extra_mounts]
    return ('<?xml version="1.0" ?> \r\n<zipmount> \r\n' + " \r\n".join(rows) + ' \r\n</zipmount> \r\n').encode()


def new_merge_db(base_gamedb: bytes, tables: list[str]) -> sqlite3.Connection:
    """An empty database that has only the named tables, created with the base game's own CREATE statements.
    Insert your rows, then call finish_merge_db(). Only add rows: a primary key the game already has breaks the boot-time merge."""
    import fh1_sources as srcmod
    src = srcmod.open_db(base_gamedb)                 # in memory: no temporary copy is left behind
    handle = tempfile.NamedTemporaryFile(suffix=".slt", delete=False)
    handle.close()
    out = sqlite3.connect(handle.name)                # the merge database is a real file until finish_merge_db() reads and removes it
    try:
        for t in tables:
            row = src.execute("select sql from sqlite_master where type='table' and name=?", (t,)).fetchone()
            if not row:
                raise KeyError(f"table {t} is not in the game database")
            out.execute(row[0])
    except Exception:
        out.close()
        Path(handle.name).unlink(missing_ok=True)
        raise
    finally:
        src.close()
    return out


def insert(db: sqlite3.Connection, table: str, row: dict) -> None:
    cols = list(row)
    db.execute(f'insert into "{table}" ({",".join(chr(34) + c + chr(34) for c in cols)}) values ({",".join("?" * len(cols))})', [row[c] for c in cols])


def finish_merge_db(db: sqlite3.Connection) -> bytes:
    db.commit()
    path = db.execute("pragma database_list").fetchone()[2]
    db.close()
    data = Path(path).read_bytes()
    Path(path).unlink(missing_ok=True)                # the temporary merge file is not needed any more
    return data


def build_files(offer: int, *, merge_db: bytes | None = None, execute_sql: bytes | None = None, car_zips: dict[str, dict[str, bytes]] | None = None,
                string_tables: dict[str, dict[str, bytes]] | None = None, loose_files: dict[str, bytes] | None = None,
                extra_mounts: list[tuple[str, str]] = ()) -> dict[str, bytes]:
    """Return {path inside the package: bytes}.

    car_zips      {label: {member path: bytes}} - the first becomes <offer>_pri_99.zip, the next <offer>part2_pri_99.zip, ... Keep one car's files in one zip, each zip about 900 MB or less.
    string_tables {table name: {LANG: bytes of a .str file}} - build the bytes with lsb2.write(). A mounted table replaces the game's table of that name, so it must contain every key the game uses.
    loose_files   {path relative to Media/DLCZips/<offer>_pri_99/ : bytes}
    """
    files: dict[str, bytes] = {f"Media/{offer}.puboffer": PUBOFFER}
    for i, (_, members) in enumerate((car_zips or {}).items()):
        files[f"Media/DLCZips/{offer}_pri_99.zip" if i == 0 else f"Media/DLCZips/{offer}part{i + 1}_pri_99.zip"] = make_zip(members)
    if merge_db is not None:
        files[f"Media/DLCZips/{offer}_pri_99/Media/db/patch/{offer}00_merge.slt"] = merge_db
    if execute_sql is not None:                       # a plain-text SQL patch the game runs at start-up (like the Wheel Adder's execute.sql)
        files[f"Media/DLCZips/{offer}_pri_99/Media/db/patch/{offer}00_execute.sql"] = execute_sql
    tables = ["ContentOffers", "Data_Car"]
    for table, langs in (string_tables or {}).items():
        if table not in tables:
            tables.append(table)
        for lang, data in langs.items():
            files[f"Media/DLCZips/StringTables_pri_99{offer}/{lang}/{table}.str"] = data
    if string_tables or extra_mounts:                  # a pack that ships no strings must not declare string tables (the game would look for ours and find nothing)
        if string_tables:
            files["Media/DLCZips/stringtables.xml"] = stringtables_xml(tables)
        files["Media/DLCZips/zipmount.xml"] = zipmount_xml(offer, extra_mounts, strings=bool(string_tables))
    for rel, data in (loose_files or {}).items():
        files[f"Media/DLCZips/{offer}_pri_99/{rel}"] = data
    return files


def priority_folder(offer: int, priority: int = OVERRIDE_PRIORITY) -> str:
    """Package-relative folder that holds the priority files of `offer`."""
    if not isinstance(priority, int) or priority < 1:
        raise ValueError("priority must be a positive whole number")
    return f"Media/DLCZips/{offer}_pri_{priority}"


def clean_game_path(path: str) -> str:
    """A path as the game sees it, with forward slashes and no 'game:' prefix, drive letter, leading slash or '..'.
    Raises ValueError for anything else, so a typo cannot write outside the priority folder."""
    p = path.replace("\\", "/").strip()
    if p.lower().startswith("game:"):
        p = p[5:]
    parts = [x for x in p.split("/") if x not in ("", ".")]
    if not parts or ".." in parts or any(":" in x for x in parts):
        raise ValueError(f"not a game-relative path: {path!r}")
    return "/".join(parts)


def build_priority_files(offer: int, files: dict[str, bytes], *, priority: int = OVERRIDE_PRIORITY) -> dict[str, bytes]:
    """Return {path inside the package: bytes} for a package that replaces base-game files.

    files  {game path: bytes}, for example {"media/effects/Smoke.xml": b"..."}; the path is where the game looks for the file.
    A path that the game does not have is only ADDED (it still works for a file that nothing else provides); check your paths with missing_in_game().
    Two paths that differ only by case are refused: they are the same file to the game and crash it when both ship in one folder.
    """
    if not files:
        raise ValueError("no files to package")
    folder = priority_folder(offer, priority)
    out: dict[str, bytes] = {f"Media/{offer}.puboffer": PUBOFFER}
    seen: dict[str, str] = {}
    for raw, data in files.items():
        rel = clean_game_path(raw)
        if rel.lower() in seen:
            raise ValueError(f"two files differ only by case: {seen[rel.lower()]!r} and {rel!r}")
        seen[rel.lower()] = rel
        out[f"{folder}/{rel}"] = data
    return out


def _ci_child(directory: Path, name: str) -> Path | None:
    """The entry of `directory` called `name`, ignoring case (the game ignores case; the file system may not)."""
    direct = directory / name
    if direct.exists():
        return direct
    low = name.lower()
    try:
        with os.scandir(directory) as it:
            for e in it:
                if e.name.lower() == low:
                    return Path(e.path)
    except OSError:
        pass
    return None


def game_has_path(game_dir, rel: str) -> bool:
    """True if an EXTRACTED game folder has the file `rel`, either loose or inside a zip that sits on the way
    (`media/effects/Smoke.xml` is the member `Smoke.xml` of `media/effects.zip`). Zip members are only listed, never unpacked."""
    cur = Path(game_dir)
    parts = clean_game_path(rel).split("/")
    for i, part in enumerate(parts):
        last = i == len(parts) - 1
        child = _ci_child(cur, part)
        if child is not None and (child.is_file() if last else child.is_dir()):
            cur = child
            continue
        if last:
            return False
        z = _ci_child(cur, part + ".zip")
        if z is None or not z.is_file():
            return False
        rest = "/".join(parts[i + 1:]).lower()
        try:
            with zipfile.ZipFile(z) as zf:
                return rest in {n.replace("\\", "/").lower() for n in zf.namelist()}
        except (zipfile.BadZipFile, OSError):
            return False
    return True


def missing_in_game(game_dir, paths) -> list[str]:
    """The paths (game-relative) that an extracted game folder does not have. A path in this list is not a replacement, only an addition."""
    return [p for p in paths if not game_has_path(game_dir, p)]


def xenia_header(name: str, display: str, title_id: int = TITLE_ID) -> bytes:
    """The 332-byte .header file Xenia needs next to an installed package."""
    h = bytearray(332)
    struct.pack_into(">II", h, 0, 1, 2)
    d = display.encode("utf-16-be")[:254]
    h[0x8:0x8 + len(d)] = d
    n = name.encode("ascii")[:42]
    h[0x108:0x108 + len(n)] = n
    struct.pack_into(">I", h, 0x140, title_id)
    return bytes(h)


def write_xenia_folder(files: dict[str, bytes], out_dir, offer: int, display: str) -> Path:
    """Write <out_dir>/xenia/<package name>/ (the package) and <out_dir>/xenia/Headers/00000002/<package name>.header.
    To install, copy the package folder to <xenia>/content/0000000000000000/4D5309C9/00000002/ and the header to .../4D5309C9/Headers/00000002/ with Xenia closed."""
    name = package_name(offer)
    root = Path(out_dir) / "xenia"
    folder = root / name
    for n, data in files.items():
        p = folder / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    hdr = root / "Headers" / "00000002" / f"{name}.header"
    hdr.parent.mkdir(parents=True, exist_ok=True)
    hdr.write_bytes(xenia_header(name, display))
    return folder


def write_stfs(files: dict[str, bytes], out_path, display: str, description: str = "") -> Path:
    """Console package (STFS). A file inside must stay under 4 GB and the whole package under about 3.8 GiB; split larger packs into more offers."""
    import stfs
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    p = stfs.build_stfs(files, Path(out_path), display_name=display, description=description)
    r = stfs.STFSReader(p)
    errs = r.verify()
    same = set(r.entries()) == set(files) and all(r.read(n) == d for n, d in files.items())
    r.close()
    if errs or not same:
        raise RuntimeError(f"STFS check failed: {errs}, identical={same}")
    return p


def _bad_member(z) -> str | None:
    """The first member of a zip that fails its CRC, or None. Zips of the game itself use Xbox LZX, which `zipfile` cannot read: those are checked with xlzx."""
    try:
        return z.testzip()
    except NotImplementedError:
        import zlib
        import xlzx
        for info in z.infolist():
            if info.is_dir():
                continue
            try:
                data = xlzx.read_member(z, info.filename)
            except Exception:  # noqa: BLE001
                return info.filename
            if (zlib.crc32(data) & 0xFFFFFFFF) != info.CRC:
                return info.filename
        return None


def verify_folder(folder, *, allow_no_database: bool = False) -> list[str]:
    """Offline checks of a built package folder. Returns a list of problems (empty = looks right). This does not run the game.
    allow_no_database=True accepts a package that only carries priority files (no merge database, no execute.sql)."""
    import fh1_sources as srcmod
    problems = []
    pkg = srcmod.DLCPackage(Path(folder))
    if pkg.offer is None:
        problems.append("no Media/<offer>.puboffer")
    for n, z in pkg.zips.items():
        bad = _bad_member(z)
        if bad:
            problems.append(f"{n}: bad member {bad}")
        low = [m.lower() for m in z.namelist()]
        if len(low) != len(set(low)):
            problems.append(f"{n}: two members differ only by case (crashes the game)")
    merges = pkg.merges()
    has_sql = any(n.lower().endswith("_execute.sql") for n in pkg.names())
    if len(merges) != 1 and not (has_sql and not merges) and not (allow_no_database and not merges and not has_sql):
        problems.append(f"expected one merge database or one execute.sql, found {len(merges)} databases")
    for blob in merges:
        con = srcmod.open_db(blob)
        if con.execute("pragma integrity_check").fetchone()[0] != "ok":
            problems.append("merge database fails the SQLite integrity check")
        offers = [r[0] for r in con.execute("select ID from ContentOffers")] if con.execute("select 1 from sqlite_master where name='ContentOffers'").fetchone() else []
        if pkg.offer is not None and offer_id_text(pkg.offer) not in offers:
            problems.append(f"ContentOffers has no row with ID {offer_id_text(pkg.offer)}")
    names = {n.lower() for n in pkg.names()}
    if any(n.startswith("media/dlczips/stringtables_pri_99") for n in names) and "media/dlczips/stringtables.xml" not in names:
        problems.append("string tables are shipped but stringtables.xml is missing")
    return problems
