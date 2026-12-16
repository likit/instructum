import pytest

from instructum.exceptions import FixtureError
from instructum.testing import Fixture


def test_inline_and_empty_fixture_content():
    assert Fixture("inline", content="สวัสดี").resolve_content() == "สวัสดี"
    assert Fixture("empty", content="").resolve_content() == ""


def test_external_file_is_lazy_and_resolves_relative_path(tmp_path):
    fixture = Fixture("external", path="input.txt")
    target = tmp_path / "input.txt"
    target.write_text("ข้อมูล", encoding="utf-8")
    assert fixture.resolve_content(tmp_path) == "ข้อมูล"
    assert fixture.to_dict()["content"] is None


def test_fixture_errors(tmp_path):
    with pytest.raises(FixtureError, match="exactly one"):
        Fixture("both", content="x", path="x")
    with pytest.raises(FixtureError, match="exactly one"):
        Fixture("neither")
    with pytest.raises(FixtureError, match="does not exist"):
        Fixture("missing", path="missing.txt").resolve_content(tmp_path)
