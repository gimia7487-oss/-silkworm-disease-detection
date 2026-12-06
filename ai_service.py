"""大模型辅助识别服务：配置、图片处理和 API 调用集中在此处。"""

import base64
from io import BytesIO
from pathlib import Path

from PIL import Image, UnidentifiedImageError


ENV_FILE = Path(__file__).resolve().parent / ".env"
JUDGMENTS = (
    "蚕生长状态正常",
    "疑似僵病",
    "疑似脓病",
    "疑似软化病",
    "疑似其他病害",
    "无法确定，建议人工进一步检查",
)
SYSTEM_PROMPT = (
    "你是一个用于编程课程演示的养蚕病害辅助识别程序。"
    "根据用户提供的蚕症状描述或图片给出简洁的辅助判断。"
    "只返回以下判断中的一项：" + "、".join(JUDGMENTS) + "。"
    "如果信息不足，返回：无法确定，建议人工进一步检查。"
    "不要输出解释或 Markdown，不要声称这是专业确诊结果。"
)


class AIServiceError(Exception):
    """可由程序 A 捕获并展示的中文服务错误。"""


def _load_config() -> tuple[str, str, str]:
    """每次调用读取项目 .env，不在源码中保存密钥。"""
    try:
        from dotenv import dotenv_values
    except ImportError as error:
        raise AIServiceError("缺少 python-dotenv，请先安装 requirements.txt 中的依赖。") from error
    try:
        # 不向系统环境变量写入配置，也不使用环境中的其他密钥作为备用。
        config = dotenv_values(ENV_FILE, encoding="utf-8", interpolate=False)
    except (OSError, UnicodeError) as error:
        raise AIServiceError("无法读取 .env，请检查文件权限和 UTF-8 编码。") from error
    api_key = (config.get("OPENAI_API_KEY") or "").strip()
    base_url = (config.get("OPENAI_BASE_URL") or "").strip()
    model = (config.get("OPENAI_MODEL") or "").strip()
    if not api_key or api_key == "your_api_key_here":
        raise AIServiceError("API Key 未设置，请在项目 .env 中填写 OPENAI_API_KEY。")
    if not model or model == "your_model_name":
        raise AIServiceError("模型名称未设置，请在项目 .env 中填写 OPENAI_MODEL。")
    return api_key, base_url, model


def _request_judgment(content: str | list[dict], *, image: bool = False) -> str:
    """使用兼容接口请求判断；不打印可能包含密钥的底层错误。"""
    api_key, base_url, model = _load_config()
    try:
        import openai
    except ImportError as error:
        raise AIServiceError("缺少 openai，请先安装 requirements.txt 中的依赖。") from error

    options = {"api_key": api_key, "timeout": 30.0, "max_retries": 0}
    if base_url:
        options["base_url"] = base_url
    try:
        # 空 base_url 不传入 SDK，由 SDK 采用默认 API 地址。
        with openai.OpenAI(**options) as client:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": content},
                ],
            )
    except openai.APITimeoutError as error:
        raise AIServiceError("AI 请求超时，请检查网络后重试。") from error
    except openai.APIConnectionError as error:
        raise AIServiceError("无法连接 AI 服务，请检查网络和 OPENAI_BASE_URL。") from error
    except openai.AuthenticationError as error:
        raise AIServiceError("API 身份验证失败，请检查 OPENAI_API_KEY。") from error
    except openai.BadRequestError as error:
        message = (
            "图片请求被拒绝：当前模型可能不支持图片理解，或服务不接受该图片格式。"
            "请确认模型支持图片及 OpenAI 兼容的图片输入。"
            if image else "AI 请求参数被拒绝，请检查模型名称及服务的接口兼容性。"
        )
        raise AIServiceError(message) from error
    except openai.APIStatusError as error:
        raise AIServiceError(
            f"AI 服务请求失败（HTTP {error.status_code}），请检查模型权限、额度和服务状态。"
        ) from error
    except Exception as error:
        raise AIServiceError("AI 调用失败，请检查配置和服务的 OpenAI 接口兼容性。") from error

    try:
        result = response.choices[0].message.content
    except (AttributeError, IndexError, TypeError) as error:
        raise AIServiceError("AI 返回的数据格式异常，未获得有效判断。") from error
    if not isinstance(result, str) or not result.strip():
        raise AIServiceError("AI 未返回有效判断，请重试或使用模拟检测。")
    result = result.strip()
    # 拒绝长解释等非预期输出，避免将其直接写入正式日志。
    if result not in JUDGMENTS:
        raise AIServiceError("AI 返回结果不符合简洁判断格式，本次结果不写入日志。")
    return result


def analyze_text(description: str) -> str:
    """根据症状文本返回一项简洁辅助判断。"""
    if not isinstance(description, str) or not description.strip():
        raise AIServiceError("症状描述不能为空。")
    return _request_judgment(description.strip())


def analyze_image(image_path: str | Path) -> str:
    """验证本地图片并转成 PNG 数据，再发送图片理解请求。"""
    try:
        if not str(image_path).strip():
            raise AIServiceError("图片路径不能为空。")
        path = Path(image_path).expanduser()
        if not path.is_file():
            raise AIServiceError("图片不存在或路径不是文件，请检查图片路径。")
        with Image.open(path) as source:
            source.load()
            buffer = BytesIO()
            # 统一转换成真实 PNG，避免扩展名与 MIME 类型不一致。
            source.convert("RGB").save(buffer, format="PNG")
        data = buffer.getvalue()
    except AIServiceError:
        raise
    except (OSError, ValueError, TypeError, UnidentifiedImageError, Image.DecompressionBombError) as error:
        raise AIServiceError("图片无法读取，请检查权限及图片是否损坏或过大。") from error
    encoded = base64.b64encode(data).decode("ascii")
    return _request_judgment(
        [
            {"type": "text", "text": "请根据这张蚕图片给出一项简洁的辅助判断。"},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded}"}},
        ],
        image=True,
    )
