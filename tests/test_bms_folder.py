from pathlib import Path

from options.bms_folder import copy_numbered_workdir_names, undo_set_name


def _make_dir(path: Path) -> Path:
    path.mkdir(parents=True)
    return path


def test_copy_names_matches_number_exactly(tmp_path: Path) -> None:
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    _make_dir(src / "12. twelve [a]")
    _make_dir(src / "123. hundred [b]")
    _make_dir(dst / "12")
    _make_dir(dst / "123")

    copy_numbered_workdir_names(src, dst)

    # "12" 必须匹配 "12. twelve [a]"，不得因前缀撞上 "123. ..."
    assert (dst / "12. twelve [a]").is_dir()
    assert (dst / "123. hundred [b]").is_dir()
    assert not (dst / "12" / "123. hundred [b]").exists()


def test_copy_names_never_nests_into_existing_target(tmp_path: Path) -> None:
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    _make_dir(src / "5. five [a]")
    _make_dir(dst / "5")
    _make_dir(dst / "5. five [a]")

    copy_numbered_workdir_names(src, dst)

    # 目标同名目录已存在：跳过并保留双方，不嵌套
    assert (dst / "5").is_dir()
    assert not (dst / "5. five [a]" / "5").exists()


def test_undo_set_name_restores_number_without_tail_dot(tmp_path: Path) -> None:
    (tmp_path / "123. foo [bar]").mkdir()
    (tmp_path / "plain name").mkdir()
    (tmp_path / "artist [only]").mkdir()

    undo_set_name(tmp_path)

    # 编号目录还原为裸编号（可再次追加命名），带艺术家的普通目录去方括号段，
    # 无关目录不动
    assert (tmp_path / "123").is_dir()
    assert (tmp_path / "plain name").is_dir()
    assert (tmp_path / "artist").is_dir()
