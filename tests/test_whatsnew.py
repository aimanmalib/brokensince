from pathlib import Path

from brokensince import whatsnew

SAMPLE = """\
What's new in 3.1.1 (November 4, 2026)
--------------------------------------

Fixed regressions
~~~~~~~~~~~~~~~~~
- Fixed a regression in :meth:`Series.map` (:issue:`71567`)

Bug fixes
~~~~~~~~~

Datetimelike
^^^^^^^^^^^^
- Fixed a bug in X (:issue:`70991`, :issue:`70992`)

Other API changes
~~~~~~~~~~~~~~~~~
- Changed Y (:issue:`60000`)
"""


def test_sections_and_subsections():
    got = whatsnew.parse_text(SAMPLE)
    assert got == {71567: "Fixed regressions", 70991: "Bug fixes", 70992: "Bug fixes"}


def test_earliest_release_wins(tmp_path: Path):
    (tmp_path / "v3.0.2.rst").write_text(SAMPLE)
    (tmp_path / "v3.1.0.rst").write_text(SAMPLE)
    (tmp_path / "v2.9.0.rst").write_text(SAMPLE)
    got = whatsnew.parse_dir(tmp_path, "3.0.1")
    assert got[71567] == {"fixed_in": "3.0.2", "section": "Fixed regressions"}
