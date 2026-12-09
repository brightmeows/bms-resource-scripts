from pathlib import Path

import pytest

import scripts.pack as pack_mod


def _make_file(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_setup_check_rejects_existing_root_dir(tmp_path: Path) -> None:
    root_dir = tmp_path / "existing"
    root_dir.mkdir()

    assert pack_mod._pack_setup_rawpack_to_hq_check(tmp_path, root_dir) is False
    assert pack_mod._pack_setup_rawpack_to_hq_check(tmp_path, tmp_path / "missing") is True


def test_update_flow_leaves_no_empty_shell_in_delta_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pack_dir = tmp_path / "pack"
    pack_dir.mkdir()
    root_dir = tmp_path / "delta"
    sync_dir = tmp_path / "existing"
    _make_file(sync_dir / "123. old [artist]" / "old.bms", "old")

    def fake_unzip(pack_dir: Path, cache_dir: Path, root_dir: Path, confirm: bool = False) -> None:
        # 模拟解压产物：编号目录已搬空，CacheDir 只剩空壳
        _make_file(root_dir / "123" / "new.bms", "new")
        cache_dir.mkdir()

    monkeypatch.setattr(pack_mod, "unzip_numeric_to_bms_folder", fake_unzip)
    monkeypatch.setattr(pack_mod, "bms_folder_transfer_audio", lambda **_kw: None)

    pack_mod.pack_update_rawpack_to_hq(pack_dir, root_dir, sync_dir)

    # 差量目录里不出现空壳 CacheDir，差量文件保留待打包
    assert not (root_dir / "CacheDir").exists()
    assert not (sync_dir / "CacheDir").exists()
    assert (root_dir / "123. old [artist]" / "new.bms").read_text(encoding="utf-8") == "new"
