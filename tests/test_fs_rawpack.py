import zipfile
from pathlib import Path

from fs.rawpack import move_out_files_in_folder_in_cache_dir, unzip_file_to_cache_dir


def test_unzip_zip_extracts_all_entries(tmp_path: Path) -> None:
    archive = tmp_path / "1 pack.zip"
    cache = tmp_path / "cache"
    cache.mkdir()
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("sub/a.txt", "a")
        zf.writestr("b.wav", b"audio")

    failed = unzip_file_to_cache_dir(archive, cache)

    assert failed == []
    assert (cache / "sub" / "a.txt").read_text(encoding="utf-8") == "a"
    assert (cache / "b.wav").read_bytes() == b"audio"


def test_unzip_corrupt_archive_reports_failure(tmp_path: Path) -> None:
    bad_zip = tmp_path / "2 bad.zip"
    bad_zip.write_bytes(b"not-a-zip")
    cache = tmp_path / "cache"
    cache.mkdir()

    failed = unzip_file_to_cache_dir(bad_zip, cache)

    assert failed == [bad_zip.name]


def test_naked_file_copied_with_id_stripped(tmp_path: Path) -> None:
    raw = tmp_path / "3 readme.txt"
    raw.write_text("hello", encoding="utf-8")
    cache = tmp_path / "cache"
    cache.mkdir()

    failed = unzip_file_to_cache_dir(raw, cache)

    assert failed == []
    assert (cache / "readme.txt").read_text(encoding="utf-8") == "hello"


def test_move_out_flattens_single_nested_dir(tmp_path: Path) -> None:
    cache = tmp_path / "cache"
    inner = cache / "pack"
    (inner / "deep").mkdir(parents=True)
    (inner / "song.wav").write_bytes(b"x")
    (inner / "deep" / "bga.bmp").write_bytes(b"y")

    ok = move_out_files_in_folder_in_cache_dir(cache)

    assert ok
    assert (cache / "song.wav").exists()
    # 多层嵌套逐轮摊平：deep 的内容上移到缓存顶层，壳目录消失
    assert (cache / "bga.bmp").exists()
    assert not (cache / "deep").exists()
    assert not inner.exists()
