import contextlib
import multiprocessing
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from bms import normalize_ext


def is_dir_having_file(dir_path: Path) -> bool:
    has_file = False
    for element_path in dir_path.iterdir():
        if element_path.is_file() and element_path.stat().st_size > 0:
            has_file = True
        elif element_path.is_dir():
            has_file = has_file or is_dir_having_file(element_path)

        if has_file:
            break

    return has_file


def is_same_content(file_a: Path, file_b: Path) -> bool:
    if not file_a.is_file():
        return False
    if not file_b.is_file():
        return False
    ca = file_a.read_bytes()
    cb = file_b.read_bytes()
    return ca == cb


@dataclass
class MoveOptions:
    print_info: bool = False


class ReplaceAction(Enum):
    Skip = 0
    Replace = 1
    Rename = 2
    CheckReplace = 12


@dataclass
class ReplaceOptions:
    ext: dict[str, ReplaceAction] = field(default_factory=dict)
    default: ReplaceAction = ReplaceAction.Replace


REPLACE_OPTION_UPDATE_PACK = ReplaceOptions(
    # ext 键为无点小写形式；谱面类键对应 CHART_FILE_EXTS 加 txt
    ext=dict.fromkeys(["bms", "bml", "bme", "pms", "txt", "bmson"], ReplaceAction.CheckReplace),
    default=ReplaceAction.Replace,
)

DEFAULT_MOVE_OPTIONS = MoveOptions()
DEFAULT_REPLACE_OPTIONS = ReplaceOptions()


def _safe_cpu_count() -> int:
    try:
        return multiprocessing.cpu_count()
    except NotImplementedError:
        return 4


def move_elements_across_dir(
    dir_path_ori: Path,
    dir_path_dst: Path,
    options: MoveOptions = DEFAULT_MOVE_OPTIONS,
    replace_options: ReplaceOptions = DEFAULT_REPLACE_OPTIONS,
) -> list[Path]:
    """将源目录内容移动/合并进目标目录，返回移动失败的源路径清单。

    空列表即全部成功。存在失败项时不删除源目录，失败的源文件保留
    原地，供调用方重试或人工处理；成功（含 Skip 语义留下的合法残留）
    时维持原有清理行为。
    """
    failed: list[Path] = []
    if dir_path_ori == dir_path_dst:
        return failed
    if not dir_path_ori.is_dir():
        return failed

    # Dst directory not exist? Move it
    if not dir_path_dst.is_dir():
        try:
            shutil.move(dir_path_ori, dir_path_dst)
        except (shutil.Error, OSError) as e:
            print(f" !_! Move {dir_path_ori} -> {dir_path_dst} failed: {e}")
            failed.append(dir_path_ori)
        return failed

    next_folder_paths: list[tuple[Path, Path]] = []
    write_ops: list[tuple[Path, Path]] = []
    reserved_paths: set[Path] = set()
    reserve_lock = threading.Lock()

    def plan_move_file(ori_path: Path, dst_path: Path) -> tuple[Path, Path] | None:
        # Replace?
        file_ext = normalize_ext(ori_path.suffix)
        action = replace_options.ext.get(file_ext) or replace_options.default

        def plan_move() -> tuple[Path, Path]:
            return (ori_path, dst_path)

        def plan_move_rename() -> tuple[Path, Path] | None:
            # 计划重命名后的移动，不实际写入
            for i in range(100):
                name = dst_path.stem
                ext = dst_path.suffix
                ext = ext.removeprefix(".")
                new_file_name = f"{name}.{i}.{ext}"
                new_dst_path = dir_path_dst / new_file_name
                # 并发下使用预占位避免冲突
                with reserve_lock:
                    if new_dst_path in reserved_paths:
                        continue
                    if new_dst_path.is_file():
                        if is_same_content(ori_path, new_dst_path):
                            # 已存在且内容相同：无需移动
                            return None
                        # 存在但内容不同，尝试下一个序号
                        continue
                    reserved_paths.add(new_dst_path)
                return (ori_path, new_dst_path)
            print(f" !_! No available rename slot for {ori_path} in {dir_path_dst}")
            failed.append(ori_path)
            return None

        match action:
            case ReplaceAction.Replace:
                return plan_move()
            case ReplaceAction.Skip:
                if dst_path.exists():
                    return None
                return plan_move()
            case ReplaceAction.Rename:
                return plan_move_rename()
            case ReplaceAction.CheckReplace:
                if not dst_path.is_file():
                    return plan_move()
                if is_same_content(ori_path, dst_path):
                    # 内容相同？仍计划移动以统一位置
                    return plan_move()
                return plan_move_rename()

    def plan_move_dir(ori_path: Path, dst_path: Path) -> tuple[Path, Path] | None:
        # 目录：若目标不存在则计划整体移动，否则递归后续
        if not dst_path.is_dir():
            return (ori_path, dst_path)
        next_folder_paths.append((ori_path, dst_path))
        return None

    def plan_action(ori_path: Path, dst_path: Path) -> tuple[Path, Path] | None:
        if ori_path.is_file():
            return plan_move_file(ori_path, dst_path)
        if ori_path.is_dir():
            return plan_move_dir(ori_path, dst_path)
        return None

    # 第一阶段：仅执行读操作与规划
    dir_lists: list[tuple[Path, Path]] = [
        (
            dir_path_ori / element_name,
            dir_path_dst / element_name,
        )
        for element_name in [p.name for p in dir_path_ori.iterdir()]
    ]
    with ThreadPoolExecutor(max_workers=_safe_cpu_count()) as executor:
        futures = [executor.submit(plan_action, path_ori, path_dst) for path_ori, path_dst in dir_lists]
        for (path_ori, _path_dst), f in zip(dir_lists, futures, strict=True):
            try:
                res = f.result()
                if res is not None:
                    write_ops.append(res)
            except Exception as e:
                print(f" !_! Move plan error: {e}")
                failed.append(path_ori)

    # 第二阶段：等待读操作完成后，统一执行写操作（批量并发）
    def _do_move(src: Path, dst: Path) -> None:
        if dst.is_dir():
            # 目标是同名目录：文件不能覆盖目录，直接失败以免被 shutil.move
            # 嵌套进目录内部
            msg = f"dst is an existing directory: {dst}"
            raise shutil.Error(msg)
        if options.print_info:
            print(f" - Moving from {src} to {dst}")
        try:
            src.rename(dst)
        except OSError:
            # 跨盘或 rename 受阻时退回复制；删除源失败则整体视为移动失败，
            # 清理已复制的副本，避免源与目标各留一份
            shutil.copy2(src, dst)
            try:
                src.unlink()
            except OSError as e:
                with contextlib.suppress(OSError):
                    Path(dst).unlink()
                msg = f"copied but failed to unlink source {src}: {e}"
                raise OSError(msg) from e

    with ThreadPoolExecutor(max_workers=_safe_cpu_count()) as executor:
        futures = [executor.submit(_do_move, src, dst) for src, dst in write_ops]
        for (src, _dst), f in zip(write_ops, futures, strict=True):
            try:
                f.result()
            except Exception as e:
                print(f" !_! Move error: {e}")
                failed.append(src)

    # Next Level：子目录沿用同一套替换策略，失败项向上聚合
    for ori_path, dst_path in next_folder_paths:
        failed.extend(move_elements_across_dir(ori_path, dst_path, options, replace_options))

    # Clean Source：有失败项时源目录连同残留文件一并保留
    if not failed and (replace_options.default != ReplaceAction.Skip or not is_dir_having_file(dir_path_ori)):
        try:
            shutil.rmtree(dir_path_ori)
        except PermissionError:
            print(f" x PermissionError! ({dir_path_ori})")

    return failed
