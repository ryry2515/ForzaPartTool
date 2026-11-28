"""The window's priority-files export: the edited base-game car ZIP, at its game path, in a _pri_100001 folder."""
import os
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "toolkit"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dlc_builder as dlcb  # noqa: E402
from test_desktop_settings import server  # noqa: E402

GAME = os.environ.get("FH1_GAME")
pytestmark = pytest.mark.skipif(not GAME, reason="set FH1_GAME to a game folder")
CAR = "AUD_RS4_06"


@pytest.fixture()
def opened(tmp_path):
    server.set_library(GAME, [])
    members = server.S.lib.members("game", CAR)
    m = next(x for x in members if x["label"].lower() == CAR.lower() + ".carbin")
    data = server.S.lib.read("game", m["archive"], m["member"])
    server.S.load(data, m["label"], None, {"source": "game", "archive": m["archive"], "member": m["member"]})
    yield m
    server.S.unload() if hasattr(server.S, "unload") else None


def test_priority_export_packs_the_car_zip_at_its_game_path(opened, tmp_path):
    out = server.do_priority({"out_dir": str(tmp_path), "offer": 935800, "formats": ["xenia"]})
    assert out["mode"] == "priority" and out["problems"] == []
    folder = Path(out["folder"])
    zips = [p for p in folder.rglob("*.zip")]
    assert len(zips) == 1
    assert "935800_pri_100001" in str(zips[0]).replace("\\", "/")
    assert str(zips[0]).replace("\\", "/").lower().endswith(out["game_path"].lower())
    with zipfile.ZipFile(zips[0]) as z:
        assert dlcb._bad_member(z) is None
        assert any(n.lower().endswith(CAR.lower() + ".carbin") for n in z.namelist())


def test_priority_export_refuses_an_existing_package(opened, tmp_path):
    server.do_priority({"out_dir": str(tmp_path), "offer": 935801, "formats": ["xenia"]})
    with pytest.raises(FileExistsError):
        server.do_priority({"out_dir": str(tmp_path), "offer": 935801, "formats": ["xenia"]})
