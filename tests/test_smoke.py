import importlib

import bms
import fs
from fs.name import extract_dir_number


def test_packages_importable() -> None:
    for name in ("bms", "fs", "media", "options", "scripts", "main"):
        importlib.import_module(name)


def test_shared_constants_present() -> None:
    assert len(bms.CHART_FILE_EXTS) == 5
    assert len(bms.MEDIA_FILE_EXTS) == 13
    assert fs.SIMILARITY_CONTENT_TRIGGER == 0.8


def test_extract_dir_number() -> None:
    assert extract_dir_number("123. title [artist]") == "123"
    assert extract_dir_number("123 title") == "123"
    assert extract_dir_number("123") == "123"
    assert extract_dir_number("title only") is None
    assert extract_dir_number("") is None
