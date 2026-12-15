from pathlib import Path

from fs.move import (
    REPLACE_OPTION_UPDATE_PACK,
    ReplaceAction,
    ReplaceOptions,
    move_elements_across_dir,
)


def _make_file(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_recursive_moves_keep_replace_options(tmp_path: Path) -> None:
    ori = tmp_path / "ori"
    dst = tmp_path / "dst"
    _make_file(ori / "a.bms", "new-a")
    _make_file(ori / "sub" / "b.bms", "new-b")
    _make_file(dst / "a.bms", "old-a")
    _make_file(dst / "sub" / "b.bms", "old-b")

    failed = move_elements_across_dir(ori, dst, replace_options=REPLACE_OPTION_UPDATE_PACK)

    assert failed == []
    # CheckReplace：同名不同内容的谱面重命名保留，目标原件不被覆盖
    assert (dst / "a.bms").read_text(encoding="utf-8") == "old-a"
    assert (dst / "sub" / "b.bms").read_text(encoding="utf-8") == "old-b"
    assert (dst / "a.0.bms").read_text(encoding="utf-8") == "new-a"
    assert (dst / "sub" / "b.0.bms").read_text(encoding="utf-8") == "new-b"


def test_failed_move_preserves_source(tmp_path: Path) -> None:
    ori = tmp_path / "ori"
    dst = tmp_path / "dst"
    dst.mkdir()
    blocked = _make_file(ori / "blocked.txt", "blocked")
    _make_file(ori / "free.txt", "free")
    # 目标同名目录制造移动失败：POSIX 不阻止移动已打开的文件，
    # 文件锁机制在 Linux 上不可用
    (dst / "blocked.txt").mkdir()

    failed = move_elements_across_dir(ori, dst)

    # 失败项上报，源文件保留，普通文件照常移动，源目录不删除
    assert failed == [blocked]
    assert blocked.exists()
    assert (dst / "blocked.txt").is_dir()
    assert (dst / "free.txt").read_text(encoding="utf-8") == "free"
    assert ori.is_dir()


def test_skip_keeps_source_files(tmp_path: Path) -> None:
    ori = tmp_path / "ori"
    dst = tmp_path / "dst"
    _make_file(ori / "a.txt", "src")
    _make_file(dst / "a.txt", "dst")
    skip_options = ReplaceOptions(default=ReplaceAction.Skip)

    failed = move_elements_across_dir(ori, dst, replace_options=skip_options)

    assert failed == []
    assert (dst / "a.txt").read_text(encoding="utf-8") == "dst"
    assert (ori / "a.txt").exists()


def test_move_into_same_named_dir_fails_without_nesting(tmp_path: Path) -> None:
    ori = tmp_path / "ori"
    dst = tmp_path / "dst"
    _make_file(ori / "a.txt", "src")
    (dst / "a.txt").mkdir(parents=True)

    failed = move_elements_across_dir(ori, dst)

    assert failed == [ori / "a.txt"]
    # 文件不被嵌套进同名目录
    assert not (dst / "a.txt" / "a.txt").exists()
    assert (ori / "a.txt").exists()
