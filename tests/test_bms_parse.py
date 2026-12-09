import json
from pathlib import Path

from bms.parse import BMSDifficulty, parse_bms_file, parse_bmson_file


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_bmp_ext_skips_empty_and_parses_normal(tmp_path: Path) -> None:
    path = _write(tmp_path / "a.bms", "#BMP\n#BMP foo.bmp\n#BMPbar.bmp\n#TITLE t\n")

    info = parse_bms_file(path)

    assert info.bmp_formats == [".bmp", ".bmp"]
    assert info.title == "t"


def test_playlevel_out_of_range_marks_invalid(tmp_path: Path) -> None:
    path = _write(tmp_path / "a.bms", "#PLAYLEVEL 999\n#DIFFICULTY 3\n")

    info = parse_bms_file(path)

    assert info.playlevel == -1
    assert info.difficulty == BMSDifficulty.Hyper


def test_bmson_tolerates_malformed_bga_header(tmp_path: Path) -> None:
    data = {"info": {"title": "t", "artist": "a", "level": 5}, "bga": {"bga_header": [{"id": 1}, "junk", None]}}
    path = tmp_path / "a.bmson"
    path.write_text(json.dumps(data), encoding="utf-8")

    info = parse_bmson_file(path)

    assert info.title == "t"
    assert info.playlevel == 5
    assert info.bmp_formats == []
