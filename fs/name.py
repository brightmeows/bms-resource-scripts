from bms.parse import BMSInfo


def get_valid_fs_name(ori_name: str) -> str:
    """
    Signs:
    ：＼／＊？＂＜＞｜
    """
    return (
        ori_name.replace(":", "：")
        .replace("\\", "＼")
        .replace("/", "／")
        .replace("*", "＊")
        .replace("?", "？")
        .replace("!", "！")
        .replace('"', "＂")
        .replace("<", "＜")
        .replace(">", "＞")
        .replace("|", "｜")
    )


def extract_dir_number(name: str) -> str | None:
    """取目录名首段的纯数字编号："123. title"、"123 title"、"123" 均得 "123"。"""
    head = name.split(" ", 1)[0].split(".", 1)[0]
    return head if head.isdigit() else None


def get_work_folder_name(work_id: str, info: BMSInfo) -> str:
    return f"{work_id}. {get_valid_fs_name(info.title)} [{get_valid_fs_name(info.artist)}]"
