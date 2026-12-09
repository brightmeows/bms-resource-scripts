from pathlib import Path

import pytest

from options.bms_folder_event import check_num_folder


def test_check_num_folder_recognizes_named_dirs(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "1. foo [artist]").mkdir()
    (tmp_path / "3").mkdir()

    check_num_folder(tmp_path, 3)

    out = capsys.readouterr().out
    assert f"{tmp_path / '2'} is not exist!" in out
    assert f"{tmp_path / '1'} is not exist!" not in out
    assert f"{tmp_path / '3'} is not exist!" not in out
