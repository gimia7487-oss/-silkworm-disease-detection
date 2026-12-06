"""程序 B：二维码日志管理程序。

程序 B 独立运行，每隔 1 秒检查一次 log.txt。
如果日志内容发生变化，就读取全部历史日志并重新生成二维码。
"""

import hashlib
import time
from pathlib import Path

from log_manager import LOG_FILE, count_log_lines, read_all_logs
from qr_manager import generate_qrcode


CHECK_INTERVAL_SECONDS = 1


def get_text_hash(text: str) -> str:
    """计算日志内容 hash，用于判断内容是否真的发生变化。"""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def handle_log_update(log_text: str) -> bool:
    """使用完整日志快照生成二维码；返回是否成功，供主循环决定是否重试。"""
    qr_path = generate_qrcode(log_text)
    if qr_path is None:
        return False

    log_count = count_log_lines(log_text)
    relative_path = Path("output") / qr_path.name
    print("检测到日志更新。")
    print(f"当前共有 {log_count} 条日志。")
    print("二维码已更新：")
    print(relative_path.as_posix())
    return True


def main() -> None:
    """持续监控 log.txt，只有内容变化时才更新二维码。"""
    last_hash = ""

    print("二维码日志管理程序已启动。")
    print(f"正在监控：{LOG_FILE}")
    print("按 Ctrl+C 停止程序。")

    try:
        while True:
            try:
                # 每次都读取整个 log.txt，确保二维码包含全部历史记录。
                log_text = read_all_logs()
                current_hash = get_text_hash(log_text) if log_text.strip() else ""

                if current_hash and current_hash != last_hash:
                    # 只有成功保存才记录 hash；权限等暂时性错误恢复后可再次尝试。
                    if handle_log_update(log_text):
                        last_hash = current_hash
                elif not current_hash:
                    last_hash = ""

                time.sleep(CHECK_INTERVAL_SECONDS)
            except Exception as error:
                print(f"监控日志时出错：{error}")
                time.sleep(CHECK_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("\n二维码日志管理程序已停止。")


if __name__ == "__main__":
    main()
