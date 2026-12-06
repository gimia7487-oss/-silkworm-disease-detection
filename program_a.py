"""程序 A：AI 辅助检测与模拟养蚕病害检测程序。

AI 判断需要用户确认；没有 API 配置时仍可手动模拟检测。
程序 A 的职责是把记录追加写入 log.txt。
"""

from ai_service import AIServiceError, analyze_image, analyze_text
from log_manager import append_detection_log, append_treatment_log, read_all_logs


def print_menu() -> None:
    """打印主菜单。"""
    print("\n==============================")
    print("养蚕病害检测数据记录系统")
    print("==============================")
    print("1. AI 文字症状检测")
    print("2. AI 图片检测")
    print("3. 模拟病害检测")
    print("4. 添加“已除虫”记录")
    print("5. 查看全部历史日志")
    print("6. 退出")


def handle_ai_detection(*, image: bool = False) -> None:
    """请求 AI 判断，只有成功且用户确认后才追加正式日志。"""
    prompt = "请输入本地图片路径：" if image else "请输入蚕的症状描述："
    value = input(prompt).strip()
    if image:
        # 允许粘贴 Windows 中带外层引号的图片路径。
        value = value.strip('"').strip("'")
    try:
        result = analyze_image(value) if image else analyze_text(value)
    except AIServiceError as error:
        print(f"AI 检测失败：{error}")
        return
    except Exception:
        print("AI 检测失败：发生未预期错误，本次未写入日志。")
        return

    print(f"AI 辅助判断：{result}")
    confirmation = input("是否将该结果写入日志？输入 y 确认，其他输入取消：").strip().lower()
    if confirmation != "y":
        print("已取消，本次结果未写入日志。")
        return
    try:
        # 与模拟检测共用追加接口；程序 B 无需了解结果来自文字还是图片。
        line = append_detection_log(result)
        print(f"已写入日志：{line}")
    except Exception as error:
        print(f"写入检测日志失败：{error}")


def handle_simulated_detection() -> None:
    """处理模拟病害检测流程。"""
    result = input("请输入模拟检测结果，例如：疑似僵病：").strip()
    if not result:
        print("检测结果不能为空。")
        return

    try:
        line = append_detection_log(result)
        print(f"已写入日志：{line}")
    except Exception as error:
        print(f"写入检测日志失败：{error}")


def handle_treatment_log() -> None:
    """直接追加“已除虫”处理记录。"""
    try:
        line = append_treatment_log()
        print(f"已写入日志：{line}")
    except Exception as error:
        print(f"写入除虫记录失败：{error}")


def handle_show_history() -> None:
    """读取并打印全部历史日志。"""
    try:
        logs = read_all_logs()
        if not logs.strip():
            print("暂无历史日志。")
            return
        print("\n========== 全部历史日志 ==========")
        print(logs.rstrip())
        print("================================")
    except Exception as error:
        print(f"读取历史日志失败：{error}")


def main() -> None:
    """程序 A 主循环。"""
    while True:
        print_menu()
        choice = input("请选择：").strip()

        if choice == "1":
            handle_ai_detection()
        elif choice == "2":
            handle_ai_detection(image=True)
        elif choice == "3":
            handle_simulated_detection()
        elif choice == "4":
            handle_treatment_log()
        elif choice == "5":
            handle_show_history()
        elif choice == "6":
            print("养蚕病害检测程序已退出。")
            break
        else:
            print("输入错误，请输入 1 到 6。")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n养蚕病害检测程序已退出。")
