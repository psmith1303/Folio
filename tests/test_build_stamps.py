"""scripts/build_stamps.py: a stamp whose glyph the font lacks is reported
as MISSING, and the rest are still written. Runs main() on a tiny made-up
font, with no download and OUT_DIR in tmp_path."""
import importlib.util
import json
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "build_stamps.py"
_spec = importlib.util.spec_from_file_location("build_stamps", SCRIPT)
bs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bs)

FONT = '<font><glyph unicode="&#xE047;" d="M0 0 L10 10" horiz-adv-x="500"/></font>'
GNAMES = {"segno": {"codepoint": "U+E047"}, "coda": {"codepoint": "U+E048"}}
META = {"glyphBBoxes": {"segno": {"bBoxSW": [0, 0], "bBoxNE": [1, 2]}}}


def test_a_missing_glyph_is_reported_and_the_rest_are_written(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(bs, "fetch_sources", lambda force=False: None)
    monkeypatch.setattr(bs, "load", lambda: (FONT, GNAMES, META))
    monkeypatch.setattr(bs, "OUT_DIR", str(tmp_path))
    monkeypatch.setattr(bs, "STAMPS", [
        ("segno", "Segno", ("g", "segno")),
        ("coda", "Coda", ("g", "coda")),    # in the name map, not in the font
    ])

    bs.main()

    out = capsys.readouterr().out
    assert "MISSING: [('coda', 'coda')]" in out
    manifest = json.loads((tmp_path / "stamps.json").read_text())
    assert [s["id"] for s in manifest["stamps"]] == ["segno"]
    assert (tmp_path / "segno.svg").exists()
    assert not (tmp_path / "coda.svg").exists()
