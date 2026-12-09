from pathlib import Path
from subprocess import CompletedProcess

import pytest

import media.video as video_mod


def test_get_video_size_returns_none_on_empty_probe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(*_args: object, **_kw: object) -> CompletedProcess[str]:
        return CompletedProcess(args=[], returncode=0, stdout="")

    monkeypatch.setattr(video_mod.subprocess, "run", fake_run)

    assert video_mod.get_video_size(tmp_path / "whatever.mp4") is None
    assert video_mod.get_video_info(tmp_path / "whatever.mp4") is None


def test_get_video_size_skips_streams_without_dimensions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    probe = '{"streams": [{"codec_type": "audio"}, {"codec_type": "video", "width": 640, "height": 480}]}'

    def fake_run(*_args: object, **_kw: object) -> CompletedProcess[str]:
        return CompletedProcess(args=[], returncode=0, stdout=probe)

    monkeypatch.setattr(video_mod.subprocess, "run", fake_run)

    assert video_mod.get_video_size(tmp_path / "v.mp4") == (640, 480)
