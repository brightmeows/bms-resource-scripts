from pathlib import Path

from bms import normalize_ext
from fs.move import REPLACE_OPTION_UPDATE_PACK, move_elements_across_dir
from fs.sync import SYNC_PRESET_FLAC, sync_folder
from options.bms_folder import remove_zero_sized_media_files
from options.bms_folder_bigpack import REMOVE_MEDIA_RULE_ORAJA, _workdir_remove_unneed_media_files


def test_normalize_ext() -> None:
    assert normalize_ext(".WAV") == "wav"
    assert normalize_ext("BMS") == "bms"
    assert normalize_ext(".flac") == "flac"
    assert normalize_ext("") == ""


def test_sync_allows_uppercase_ext(tmp_path: Path) -> None:
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    src.mkdir()
    dst.mkdir()
    (src / "a.FLAC").write_bytes(b"audio")

    sync_folder(src, dst, SYNC_PRESET_FLAC)

    assert (dst / "a.FLAC").read_bytes() == b"audio"


def test_update_pack_checks_uppercase_chart(tmp_path: Path) -> None:
    ori = tmp_path / "ori"
    dst = tmp_path / "dst"
    ori.mkdir()
    dst.mkdir()
    (ori / "A.BMS").write_text("new", encoding="utf-8")
    (dst / "A.BMS").write_text("old", encoding="utf-8")

    move_elements_across_dir(ori, dst, replace_options=REPLACE_OPTION_UPDATE_PACK)

    # 大写扩展名的谱面同样走 CheckReplace：原件保留，新文件重命名
    assert (dst / "A.BMS").read_text(encoding="utf-8") == "old"
    assert (dst / "A.0.BMS").read_text(encoding="utf-8") == "new"


def test_remove_zero_sized_media_uppercase(tmp_path: Path) -> None:
    empty_wav = tmp_path / "b.WAV"
    empty_wav.write_bytes(b"")
    keep = tmp_path / "keep.txt"
    keep.write_bytes(b"")

    remove_zero_sized_media_files(tmp_path)

    assert not empty_wav.exists()
    # 非媒体空文件不在清理范围
    assert keep.exists()


def test_remove_media_rule_matches_uppercase(tmp_path: Path) -> None:
    (tmp_path / "v.WAV").write_bytes(b"wav-data")
    (tmp_path / "v.FLAC").write_bytes(b"flac-data")

    _workdir_remove_unneed_media_files(tmp_path, REMOVE_MEDIA_RULE_ORAJA)

    # flac 覆盖 wav 规则对大写扩展名同样生效
    assert (tmp_path / "v.FLAC").exists()
    assert not (tmp_path / "v.WAV").exists()
