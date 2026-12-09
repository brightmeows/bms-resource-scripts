import contextlib
import shutil
from pathlib import Path

from bms import normalize_ext
from fs.move import is_dir_having_file, move_elements_across_dir
from fs.name import extract_dir_number, get_valid_fs_name
from fs.rawpack import (
    get_num_set_file_names,
    move_out_files_in_folder_in_cache_dir,
    unzip_file_to_cache_dir,
)
from options import Input, InputType, Option

# “索引 + 编号”两段输入的 token 数
TWO_INPUT_TOKENS = 2


def unzip_numeric_to_bms_folder(pack_dir: Path, cache_dir: Path, root_dir: Path, confirm: bool = False) -> None:
    if not cache_dir.is_dir():
        cache_dir.mkdir()
    if not root_dir.is_dir():
        root_dir.mkdir()

    num_set_file_names: list[str] = get_num_set_file_names(pack_dir)

    if confirm:
        for file_name in num_set_file_names:
            print(f" --> {file_name}")
        selection = input("-> Confirm [y/N]:")
        if not selection.lower().startswith("y"):
            print("Aborted.")
            return

    for file_name in num_set_file_names:
        file_path = pack_dir / file_name
        id_str = file_name.split(" ")[0]

        # Prepare an empty cache dir
        cache_dir_path = cache_dir / id_str

        if cache_dir_path.is_dir() and is_dir_having_file(cache_dir_path):
            shutil.rmtree(cache_dir_path)

        if not cache_dir_path.is_dir():
            cache_dir_path.mkdir()

        # Unpack & Copy
        extract_failed = unzip_file_to_cache_dir(file_path, cache_dir_path)
        if extract_failed:
            print(f" !_! {file_path}: extract failed for {len(extract_failed)} item(s). Kept in place.")
            continue

        # Move files in dir
        move_result = move_out_files_in_folder_in_cache_dir(cache_dir_path)
        if not move_result:
            continue

        # Find Existing Target dir
        target_dir_path = None
        for dir_name in [p.name for p in root_dir.iterdir()]:
            dir_path = root_dir / dir_name
            if not dir_path.is_dir():
                continue
            # 精确匹配编号，避免将 "1" 匹配到 "10"、"11" 等
            if extract_dir_number(dir_name) != id_str:
                continue
            target_dir_path = dir_path

        # Create New Target dir
        if target_dir_path is None:
            target_dir_path = root_dir / id_str

        # Move cache to bms dir
        print(f" > Moving files in {cache_dir_path} to {target_dir_path}")
        move_failed = move_elements_across_dir(cache_dir_path, target_dir_path)
        if move_failed:
            print(f" - Move failed for {len(move_failed)} element(s), kept in cache: {move_failed}")
        with contextlib.suppress(OSError):
            cache_dir_path.rmdir()

        # Move File to Another dir
        print(f" > Finish dealing with file: {file_name}")
        used_pack_dir = pack_dir / "BOFTTPacks"
        if not used_pack_dir.is_dir():
            used_pack_dir.mkdir()
        shutil.move(file_path, used_pack_dir / file_name)


def unzip_with_name_to_bms_folder(pack_dir: Path, cache_dir: Path, root_dir: Path, confirm: bool = False) -> None:
    if not cache_dir.is_dir():
        cache_dir.mkdir()
    if not root_dir.is_dir():
        root_dir.mkdir()

    num_set_file_names: list[str] = [
        file_name
        for file_name in [p.name for p in pack_dir.iterdir()]
        if (pack_dir / file_name).is_file() and (file_name.endswith((".zip", ".7z", ".rar")))
    ]

    if confirm:
        for file_name in num_set_file_names:
            print(f" --> {file_name}")
        selection = input("-> Confirm [y/N]:")
        if not selection.lower().startswith("y"):
            print("Aborted.")
            return

    for file_name in num_set_file_names:
        file_path = pack_dir / file_name
        # 获取文件名（不含扩展名），并移除末尾的所有点号
        file_name_without_ext = file_path.stem
        file_name_without_ext = file_name_without_ext.rstrip(".")
        # 目录名合法化，避免包名含 Windows 非法字符时 mkdir 失败
        file_name_without_ext = get_valid_fs_name(file_name_without_ext)

        # Prepare an empty cache dir
        cache_dir_path = cache_dir / file_name_without_ext

        if cache_dir_path.is_dir() and is_dir_having_file(cache_dir_path):
            shutil.rmtree(cache_dir_path)

        if not cache_dir_path.is_dir():
            cache_dir_path.mkdir()

        # Unpack & Copy
        extract_failed = unzip_file_to_cache_dir(file_path, cache_dir_path)
        if extract_failed:
            print(f" !_! {file_path}: extract failed for {len(extract_failed)} item(s). Kept in place.")
            continue

        # Move files in dir
        move_result = move_out_files_in_folder_in_cache_dir(cache_dir_path)
        if not move_result:
            continue

        target_dir_path = root_dir / file_name_without_ext

        # Move cache to bms dir
        print(f" > Moving files in {cache_dir_path} to {target_dir_path}")
        move_failed = move_elements_across_dir(cache_dir_path, target_dir_path)
        if move_failed:
            print(f" - Move failed for {len(move_failed)} element(s), kept in cache: {move_failed}")
        with contextlib.suppress(OSError):
            cache_dir_path.rmdir()

        # Move File to Another dir
        print(f" > Finish dealing with file: {file_name}")
        used_pack_dir = pack_dir / "BOFTTPacks"
        if not used_pack_dir.is_dir():
            used_pack_dir.mkdir()
        shutil.move(file_path, used_pack_dir / file_name)


def _rename_file_with_num(dir_path: Path, file_name: str, input_num: int) -> None:
    file_path = dir_path / file_name
    new_file_name = f"{input_num} {file_name}"
    new_file_path = dir_path / new_file_name
    shutil.move(file_path, new_file_path)
    print(f"Rename {file_name} to {new_file_name}.")
    print()


def _set_file_num(
    dir_path: Path,
    allow_ext: list[str] | None = None,
    disallow_ext: list[str] | None = None,
    allow_others: bool = True,
) -> None:
    if disallow_ext is None:
        disallow_ext = []
    if allow_ext is None:
        allow_ext = []
    file_names = []
    for file_name in [p.name for p in dir_path.iterdir()]:
        file_path = dir_path / file_name
        # Not File?
        if not file_path.is_file():
            continue
        # Has been numbered?
        if file_name.split()[0].isdigit():
            continue
        # Linux: Has Partial File?
        part_file_path = file_path.with_name(f"{file_path.name}.part")
        if part_file_path.is_file():
            continue
        # Linux: Empty File?
        if file_path.stat().st_size == 0:
            continue
        # Is Allowed?
        file_ext = normalize_ext(file_name.rsplit(".", 1)[-1])
        allowed = allow_others
        if file_ext in allow_ext:
            allowed = True
        elif file_ext in disallow_ext:
            allowed = False
        if not allowed:
            continue
        file_names.append(file_name)

    # Print Selections
    print(f"Here are files in {dir_path}:")
    for i, file_name in enumerate(file_names):
        print(f" - {i}: {file_name}")

    print("Input a number: to set num [0] to the first selection.")
    print("Input two numbers: to set num [1] to the selection in index [0].")
    input_str = input("Input:")
    input_str_split = input_str.split()
    if len(input_str_split) == TWO_INPUT_TOKENS:
        file_name = file_names[int(input_str_split[0])]
        input_num = int(input_str_split[1])
        _rename_file_with_num(dir_path, file_name, input_num)
    elif len(input_str_split) == 1:
        file_name = file_names[0]
        input_num = int(input_str_split[0])
        _rename_file_with_num(dir_path, file_name, input_num)
    else:
        print("Invaild input.")
        print()


def set_file_num(dir_path: Path) -> None:
    while True:
        _set_file_num(
            dir_path,
            allow_ext=["zip", "7z", "rar", "mp4", "bms", "bme", "bml", "pms"],
            disallow_ext=[],
            allow_others=False,
        )
        # 询问是否继续
        cont = input("继续处理其他文件? [y/N]: ")
        if not cont.lower().startswith("y"):
            break


OPTIONS: list[Option] = [
    Option(
        unzip_numeric_to_bms_folder,
        name="BMS原文件：将赋予编号的文件，解压或放置至指定根目录下，带对应编号的作品目录（自动处理文件夹嵌套）",
        inputs=[
            Input(InputType.Path, "Pack Dir"),
            Input(InputType.Path, "Cache Dir", allow_missing=True),
            Input(InputType.Path, "Root Dir", allow_missing=True),
        ],
    ),
    Option(
        unzip_with_name_to_bms_folder,
        name="BMS原文件：将文件，解压或放置至指定根目录下，对应原文件名的作品目录（自动处理文件夹嵌套）",
        inputs=[
            Input(InputType.Path, "Pack Dir"),
            Input(InputType.Path, "Cache Dir", allow_missing=True),
            Input(InputType.Path, "Root Dir", allow_missing=True),
        ],
    ),
    Option(
        set_file_num,
        name="BMS原文件：赋予编号",
        inputs=[
            Input(InputType.Path, "RawFile Dir"),
        ],
    ),
]
