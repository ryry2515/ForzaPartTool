"""Importing geometry that lies on the car's own vertices keeps their baked lighting (2.4.1); the old fit by normal alone did not."""
import os
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "toolkit"))
import carbin_geom as cg  # noqa: E402
import fh1_carbin as cb  # noqa: E402
import fh1_sources as src  # noqa: E402

GAME = os.environ.get("FH1_GAME")
pytestmark = pytest.mark.skipif(not GAME, reason="set FH1_GAME to a game folder")


@pytest.fixture(scope="module")
def car():
    game = src.open_fh1_game(Path(GAME))
    return cb.parse(src.Donor("ALF_8C_08", base=game).read_car("ALF_8C_08.carbin"))


def test_stock_vertices_keep_their_lighting(car):
    sh = cg.SHModel(car)
    err_new = err_old = n = 0
    for s in car.sections:
        if not s.lod.count or s.lod.stride != 28:
            continue
        d = cg.decode_pool(s, s.lod)
        new = sh(d.nrm, d.pos).astype(float)
        old = np.clip(np.round(np.column_stack([np.ones(len(d.nrm)), d.nrm]) @ sh.coef), 0, 255)
        err_new += np.abs(new - d.sh).sum()
        err_old += np.abs(old - d.sh).sum()
        n += d.sh.size
    assert err_new / n < 2.0, f"stock lighting not kept: mean error {err_new / n:.2f}"
    assert err_old / n > 10 * (err_new / n), "the fit by normal alone should be much worse than the kept lighting"


def test_rebuilding_a_stock_part_keeps_its_lighting(car):
    c = cb.parse(cb.build(car))
    si = next(i for i, s in enumerate(c.sections) if s.name.lower() == "bumperra")
    before = cg.decode_pool(c.sections[si], cg.active_pool(c.sections[si]))
    parsed = cg.parse_obj(cg.export_obj(c, [si]))
    key = next(k for k in parsed if k.lower() == "bumperra")
    cg.rebuild_section(c, si, cg.pieces_from_obj(parsed[key], 1, cg.donor_swatches(c)), cg.SHModel(c), seed=3)
    after = cg.decode_pool(c.sections[si], cg.active_pool(c.sections[si]))
    from scipy.spatial import cKDTree
    dist, idx = cKDTree(before.pos).query(after.pos, k=8)
    err = np.where(dist < 0.001, np.abs(after.sh[:, None, :].astype(float) - before.sh[idx].astype(float)).sum(2), np.inf).min(1)
    assert np.isfinite(err).all()
    assert err.mean() / 4 < 1.0, f"rebuilt part lost its lighting: mean error {err.mean() / 4:.2f}"
