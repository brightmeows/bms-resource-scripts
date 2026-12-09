import importlib

import bms
import fs


def test_packages_importable() -> None:
    for name in ("bms", "fs", "media", "options", "scripts", "main"):
        importlib.import_module(name)


def test_shared_constants_present() -> None:
    assert len(bms.CHART_FILE_EXTS) == 5
    assert len(bms.MEDIA_FILE_EXTS) == 13
    assert fs.SIMILARITY_CONTENT_TRIGGER == 0.8
