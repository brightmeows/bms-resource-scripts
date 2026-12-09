from pathlib import Path

from media.audio import AUDIO_PRESET_FLAC, _is_zero_sample_wav, transfer_audio_by_format_in_dir

_SILENT_WAV = (
    b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00"
    b"\x40\x1f\x00\x00\x40\x1f\x00\x00\x01\x00\x08\x00data\x00\x00\x00\x00"
)


def test_same_input_output_is_kept(tmp_path: Path) -> None:
    # 选 FLAC 预设时输入面包含 flac：同路径文件必须原样保留而非先删后转
    (tmp_path / "foo.flac").write_bytes(b"FLAC-CONTENT")

    ok = transfer_audio_by_format_in_dir(tmp_path, ["flac"], [AUDIO_PRESET_FLAC])

    assert ok
    assert (tmp_path / "foo.flac").read_bytes() == b"FLAC-CONTENT"


def test_zero_sample_wav_classified_and_kept(tmp_path: Path) -> None:
    silent = tmp_path / "silent.wav"
    silent.write_bytes(_SILENT_WAV)
    assert _is_zero_sample_wav(silent)

    ok = transfer_audio_by_format_in_dir(tmp_path, ["wav"], [AUDIO_PRESET_FLAC])

    assert ok
    assert silent.read_bytes() == _SILENT_WAV
    assert not (tmp_path / "silent.flac").exists()
