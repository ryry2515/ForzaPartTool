"""Hardening found by the CodeQL scan: names and keys that come from the page must not reach file paths, SQL text or regexes unchecked.
These tests need no game files."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "toolkit"))
import clone_car as cc  # noqa: E402
import physdef  # noqa: E402


@pytest.mark.parametrize("bad", ["../evil", "a/b", "a\\b", "x\ny", "x\ry", "it's", "", "..", ".", " padded", "a:b", 'q"x', "a*b", "a|b", "tab\tx"])
def test_dangerous_media_names_are_rejected_before_the_game_is_touched(bad):
    with pytest.raises(ValueError, match="media name"):
        cc.check_media_name(bad)
    with pytest.raises(ValueError, match="media name"):
        cc.clone_car(None, "AUD_RS4_06", bad, 9999)          # game=None: the check must come first
    with pytest.raises(ValueError, match="media name"):
        cc.replace_car(None, "AUD_RS4_06", bad, 9999)


@pytest.mark.parametrize("good", ["AUD_RS4_Z0", "FOR_FocusST_22", "car-1", "ALF_8C_08"])
def test_normal_media_names_pass(good):
    assert cc.check_media_name(good) == good


def test_generated_names_pass_the_check():
    name = cc.same_length_name("AUD_RS4_06", set())
    assert cc.check_media_name(name) == name


def test_patch_maxdata_treats_keys_as_plain_text_not_regex():
    text = '<Misc abc="1" a.c="2" Wheelbase="2.5" />'
    out = physdef.patch_maxdata(text, misc={"a.c": 5.0})
    assert 'a.c="5.000000"' in out and 'abc="1"' in out          # an unescaped "a.c" would have rewritten abc
    out = physdef.patch_maxdata(text, misc={"Wheelbase": 3.0})
    assert 'Wheelbase="3.000000"' in out
    assert physdef.patch_maxdata(text, misc={"(": 1.0}) == text      # a bad pattern is just a key that is not there
