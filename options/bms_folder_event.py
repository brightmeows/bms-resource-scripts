from pathlib import Path

import openpyxl

from bms import get_dir_bms_info
from fs.name import extract_dir_number
from options import Input, InputType, Option, is_root_dir


def check_num_folder(bms_dir: Path, max_count: int) -> None:
    # 已命名目录（"123. title [artist]"）同样计入编号，避免对整理过的
    # 活动目录整批误报
    existing_numbers = {extract_dir_number(p.name) for p in bms_dir.iterdir() if p.is_dir()}
    existing_numbers.discard(None)
    for no in range(1, max_count + 1):
        if str(no) not in existing_numbers:
            print(f"{bms_dir / str(no)} is not exist!")


def create_num_folders(root_dir: Path, folder_count: int) -> None:
    existing_numbers = {extract_dir_number(p.name) for p in root_dir.iterdir() if p.is_dir()}
    existing_numbers.discard(None)

    for work_number in range(1, folder_count + 1):
        if str(work_number) in existing_numbers:
            continue
        new_dir_path = root_dir / str(work_number)
        if not new_dir_path.is_dir():
            new_dir_path.mkdir()


def generate_work_info_table(root_dir: Path) -> None:
    print("Set default dir by env BOFTT_DIR")

    # 创建一个 workbook
    workbook = openpyxl.Workbook()
    workbook.create_sheet("BMS List")

    worksheet = workbook["BMS List"]

    # 访问目录下的BMS文件夹
    for dir_name in [p.name for p in root_dir.iterdir()]:
        dir_path = root_dir / dir_name
        if not dir_path.is_dir():
            continue
        # 获得BMS信息
        info = get_dir_bms_info(dir_path)
        if info is None:
            continue
        # 获得目录编号
        id_str = extract_dir_number(dir_name)
        # 验证编号是否为纯数字
        if id_str is None:
            print(f"Warning: Skipping dir {dir_name} - invalid id format: {id_str}")
            continue
        row = int(id_str)
        # 填充信息
        worksheet[f"A{row}"] = row
        worksheet[f"B{row}"] = info.title
        worksheet[f"C{row}"] = info.artist
        worksheet[f"D{row}"] = info.genre

    # 保存 Excel 文件
    table_path = root_dir / "bms_list.xlsx"
    print(f"Saving table to {table_path}")
    workbook.save(table_path)


OPTIONS: list[Option] = [
    Option(
        check_num_folder,
        name="BMS活动目录：检查各个的编号对应的文件夹是否存在",
        inputs=[
            Input(InputType.Path, "Root Dir:"),
            Input(InputType.Int, "Max Number:"),
        ],
        check_func=is_root_dir,
    ),
    Option(
        create_num_folders,
        name="BMS活动目录：创建只带有编号的空文件夹",
        inputs=[
            Input(InputType.Path, "Root Dir:"),
            Input(InputType.Int, "Create Number:"),
        ],
        check_func=is_root_dir,
    ),
    Option(
        generate_work_info_table,
        name="BMS活动目录：生成活动作品的xlsx表格",
        inputs=[
            Input(InputType.Path, "Root Dir:"),
        ],
        check_func=is_root_dir,
    ),
]
