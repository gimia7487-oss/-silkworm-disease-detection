"""日志管理模块。

这个文件只负责和 log.txt 有关的事情：
1. 生成统一格式的时间戳。
2. 追加检测日志。
3. 追加“已除虫”日志。
4. 读取全部历史日志。

注意：所有写入都必须使用追加模式，不能覆盖以前的日志。
"""

from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
LOG_FILE = BASE_DIR / "log.txt"


def get_current_time_text() -> str:
    """返回统一格式的当前真实时间，精确到秒。"""
    return datetime.now().strftime("%Y年%m月%d日%H时%M分%S秒")


def ensure_log_file() -> None:
    """确保 log.txt 存在，避免读取不存在的文件时报错。"""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    # A、B 可能同时首次启动；追加模式创建文件，不会截断另一进程刚写入的内容。
    with LOG_FILE.open("a", encoding="utf-8"):
        pass


def _clean_log_result(result: str) -> str:
    """清理用户输入的检测结果，保证一条日志只占一行。"""
    cleaned = " ".join(str(result).strip().split())
    return cleaned or "未填写检测结果"


def _append_line(line: str) -> None:
    """使用追加模式写入一行日志，绝不覆盖旧记录。"""
    ensure_log_file()
    with LOG_FILE.open("a", encoding="utf-8", newline="") as file:
        file.write(line + "\n")


def append_detection_log(result: str) -> str:
    """追加一条 AI 或模拟检测日志，并返回实际写入的日志行。"""
    clean_result = _clean_log_result(result)
    line = f"{get_current_time_text()}：检查的内容：{clean_result}；"
    _append_line(line)
    return line


def append_treatment_log() -> str:
    """追加一条已除虫记录，并返回实际写入的日志行。"""
    line = f"{get_current_time_text()}：已除虫；"
    _append_line(line)
    return line


def read_all_logs() -> str:
    """读取全部历史日志，log.txt 不存在时自动创建空文件。"""
    ensure_log_file()
    return LOG_FILE.read_text(encoding="utf-8")


def count_log_lines(log_text: str | None = None) -> int:
    """统计非空日志行数量，供程序 B 输出当前日志条数。"""
    text = read_all_logs() if log_text is None else log_text
    return len([line for line in text.splitlines() if line.strip()])
