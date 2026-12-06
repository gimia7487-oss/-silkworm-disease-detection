"""二维码生成模块。

程序 B 会把 log.txt 的全部历史内容传给本模块，本模块负责生成二维码图片。
"""

from pathlib import Path

import qrcode
from qrcode.exceptions import DataOverflowError
from qrcode.image.pil import PilImage


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
QR_PATH = OUTPUT_DIR / "silkworm_log_qrcode.png"


def generate_qrcode(text: str) -> Path | None:
    """将完整日志文本写入二维码，并保存到 output/silkworm_log_qrcode.png。

    返回二维码文件路径；如果日志为空或生成失败，则返回 None。
    """
    if not text or not text.strip():
        print("日志为空，暂不生成二维码。")
        return None

    try:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        # ERROR_CORRECT_M 是中等纠错等级，适合课程演示使用。
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            border=4,
        )
        # 完整文本按 UTF-8 编码，不拆分优化数据，也不截取日志。
        qr.add_data(text.encode("utf-8"), optimize=0)
        qr.make(fit=True)

        # 使用标准 Pillow 图片工厂，保存为无透明通道的 RGB PNG。
        image = qr.make_image(
            image_factory=PilImage, fill_color="black", back_color="white"
        )
        image.get_image().convert("RGB").save(QR_PATH, format="PNG")
        return QR_PATH
    except DataOverflowError:
        # 不截断历史日志、不改为链接；失败时原二维码可能已不是最新版本。
        print("二维码生成失败：日志内容过长，已超过二维码容量上限。")
        return None
    except Exception as error:
        print(f"二维码生成失败：{error}")
        return None
