"""Driver models (media/cars/Driver.zip .skinbin): parse, rebuild byte-identical, OBJ round trip, replacement skinning."""
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "toolkit"))
import driver_models as dm  # noqa: E402
import xlzx  # noqa: E402

GAME = os.environ.get("FH1_GAME")
needs_game = pytest.mark.skipif(not GAME, reason="set FH1_GAME to a game folder")


def _cube(size=0.1):
    return "\n".join(["v -1 -1 -1", "v 1 -1 -1", "v 1 1 -1", "v -1 1 -1", "v -1 -1 1", "v 1 -1 1", "v 1 1 1", "v -1 1 1",
                      "f 1 2 3 4", "f 5 8 7 6", "f 1 5 6 2", "f 2 6 7 3", "f 3 7 8 4", "f 5 1 4 8"]).replace("-1", f"-{size}").replace(" 1 ", f" {size} ")


def test_obj_quads_become_triangles_and_normals_are_made():
    m = dm.parse_obj("v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nf 1 2 3 4\n")
    assert len(m["index"]) == 6 and len(m["pos"]) == 4
    assert np.allclose(m["nrm"], [0, 0, 1])


def test_build_then_parse_round_trips():
    m = dm.parse_obj("v 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0 0\nvt 1 0\nvt 0 1\nf 1/1 2/2 3/3\n")
    m["bones"] = np.array([[1, 2]] * 3, dtype=np.uint8)
    m["weights"] = np.array([[200, 55]] * 3, dtype=np.uint8)
    back = dm.parse(dm.build(m))
    assert np.allclose(back["pos"], m["pos"]) and list(back["index"]) == [0, 1, 2]
    assert back["bones"].tolist() == m["bones"].tolist()


def test_too_many_vertices_is_refused():
    m = {"pos": np.zeros((70000, 3), np.float32), "nrm": np.zeros((70000, 3), np.float32), "uv": np.zeros((70000, 2), np.float32),
         "bones": np.zeros((70000, 2), np.uint8), "weights": np.zeros((70000, 2), np.uint8), "index": np.zeros(3, np.uint32)}
    with pytest.raises(dm.SkinbinError):
        dm.build(m)


@needs_game
def test_every_driver_skinbin_rebuilds_byte_identical_and_replaces():
    from fh1_sources import open_fh1_game
    z = open_fh1_game(Path(GAME)).zip(dm.DRIVER_ZIP)
    names = dm.skinbin_names(z)
    assert len(names) == 34
    for n in names:
        raw = xlzx.read_member(z, n)
        assert dm.build(dm.parse(raw)) == raw, n
    raw = xlzx.read_member(z, names[0])
    tpl = dm.parse(raw)
    obj = dm.to_obj(tpl, names[0])
    again = dm.parse(dm.replace(raw, obj))
    assert len(again["index"]) == len(tpl["index"])
    assert set(map(int, again["bones"][:, 0])) <= set(map(int, tpl["bones"][:, 0]))


@needs_game
def test_server_replace_and_priority_export(tmp_path):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_desktop_settings import server
    server.set_library(GAME, [])
    server._driver_staged.clear()
    listing = server.driver_list()
    assert len(listing["files"]) == 34
    name = listing["files"][0]["name"]
    obj = server.driver_obj(name).decode()
    res = server.driver_replace({"name": name, "obj": obj})
    assert res["triangles"] == listing["files"][0]["triangles"]
    out = server.driver_export({"out_dir": str(tmp_path), "offer": 935801, "formats": ["xenia"]})
    assert out["problems"] == [] and out["game_path"] == "media/cars/Driver.zip"
    zips = list(Path(out["folder"]).rglob("*.zip"))
    assert len(zips) == 1 and "935801_pri_100001" in str(zips[0]).replace("\\", "/")
    with zipfile.ZipFile(zips[0]) as zf:
        import driver_models
        assert driver_models.build(driver_models.parse(xlzx.read_member(zf, name))) == xlzx.read_member(zf, name)
    server.driver_discard({})
    with pytest.raises(KeyError):
        server.driver_obj("../evil.skinbin")


@needs_game
def test_two_drivers_group_replaces_the_variants():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_desktop_settings import server
    server.set_library(GAME, [])
    server._driver_staged.clear()
    d = {x["key"]: x for x in server.driver_list()["drivers"]}
    assert set(d) == {"driver1", "driver2"}
    assert d["driver2"]["members"] == ["Driver02.skinbin", "Driver02_left.skinbin", "Driver02_New.skinbin"]
    obj = server.driver_obj("Driver02.skinbin").decode()
    one = server.driver_replace({"name": "Driver02.skinbin", "obj": obj})
    assert one["replaced"] == ["Driver02.skinbin"]
    res = server.driver_replace({"name": "Driver02.skinbin", "obj": obj, "variants": True})
    assert res["replaced"] == ["Driver02.skinbin", "Driver02_New.skinbin", "Driver02_left.skinbin"]
    assert server.driver_list()["drivers"][1]["staged"] is True
    server.driver_discard({"name": "Driver02.skinbin", "variants": True})
    assert server._driver_staged == {}
