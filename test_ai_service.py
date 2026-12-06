"""离线测试：用替身替换 SDK，不使用真实密钥、不发送网络请求。"""

import base64
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from PIL import Image

import ai_service as ai
import program_a


class OfflineAITests(unittest.TestCase):
    """检查配置、请求结构、错误处理及用户确认行为。"""

    def setUp(self):
        # SDK 替身的构造参数也只来自测试函数替身，无密钥值。
        self.sdk = SimpleNamespace(OpenAI=MagicMock())
        for name in ("APITimeoutError", "APIConnectionError", "AuthenticationError",
                     "BadRequestError", "APIStatusError"):
            setattr(self.sdk, name, type(name, (Exception,), {}))
        self.client = self.sdk.OpenAI.return_value.__enter__.return_value
        self.create = self.client.chat.completions.create
        self.create.return_value = SimpleNamespace(choices=[
            SimpleNamespace(message=SimpleNamespace(content="疑似僵病"))
        ])
        self.config = patch.object(ai, "_load_config", return_value=(None, "", "offline-model"))
        self.modules = patch.dict("sys.modules", {"openai": self.sdk})
        self.config.start()
        self.modules.start()
        self.addCleanup(self.config.stop)
        self.addCleanup(self.modules.stop)

    def test_text_request_and_default_address(self):
        self.assertEqual(ai.analyze_text("身体发白"), "疑似僵病")
        self.assertNotIn("base_url", self.sdk.OpenAI.call_args.kwargs)
        self.assertEqual(self.create.call_args.kwargs["messages"][1]["content"], "身体发白")

    def test_custom_address(self):
        with patch.object(ai, "_load_config", return_value=(None, "https://example.invalid/v1", "offline-model")):
            ai.analyze_text("症状")
        self.assertEqual(self.sdk.OpenAI.call_args.kwargs["base_url"], "https://example.invalid/v1")

    def test_image_data_and_invalid_files(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "image.png"
            Image.new("RGB", (2, 2), "white").save(path)
            self.assertEqual(ai.analyze_image(path), "疑似僵病")
            content = self.create.call_args.kwargs["messages"][1]["content"]
            url = content[1]["image_url"]["url"]
            prefix, payload = url.split(",", 1)
            self.assertEqual(prefix, "data:image/png;base64")
            Image.open(BytesIO(base64.b64decode(payload))).verify()
            path.write_bytes(b"not an image")
            with self.assertRaises(ai.AIServiceError):
                ai.analyze_image(path)
            with self.assertRaises(ai.AIServiceError):
                ai.analyze_image(Path(directory) / "missing.png")

    def test_api_failures_and_invalid_results(self):
        for name in ("APITimeoutError", "APIConnectionError", "AuthenticationError", "BadRequestError"):
            with self.subTest(name=name):
                self.create.side_effect = getattr(self.sdk, name)()
                with self.assertRaises(ai.AIServiceError):
                    ai.analyze_text("症状")
        self.create.side_effect = self.sdk.BadRequestError()
        with self.assertRaisesRegex(ai.AIServiceError, "可能不支持图片"):
            ai._request_judgment([], image=True)
        self.create.side_effect = None
        self.create.return_value.choices[0].message.content = "长篇解释，而非简洁判断"
        with self.assertRaises(ai.AIServiceError):
            ai.analyze_text("症状")

    def test_missing_configuration(self):
        # 解除配置替身，用 dotenv 替身检查空配置；不会读取真实 .env。
        dotenv = SimpleNamespace(dotenv_values=MagicMock(return_value={}))
        self.config.stop()
        with patch.dict("sys.modules", {"dotenv": dotenv}):
            with self.assertRaisesRegex(ai.AIServiceError, "API Key 未设置"):
                ai._load_config()
            dotenv.dotenv_values.return_value = {"OPENAI_API_KEY": "your_api_key_here"}
            with self.assertRaises(ai.AIServiceError):
                ai._load_config()
            # 用非字符串替身表示已配置项，不生成或保存任何测试密钥。
            configured = MagicMock()
            dotenv.dotenv_values.return_value = {"OPENAI_API_KEY": configured}
            with self.assertRaisesRegex(ai.AIServiceError, "模型名称未设置"):
                ai._load_config()

    def test_http_status_and_empty_response(self):
        failure = self.sdk.APIStatusError()
        failure.status_code = 429
        self.create.side_effect = failure
        with self.assertRaisesRegex(ai.AIServiceError, "HTTP 429"):
            ai.analyze_text("症状")
        self.create.side_effect = None
        self.create.return_value.choices = []
        with self.assertRaisesRegex(ai.AIServiceError, "数据格式异常"):
            ai.analyze_text("症状")
        self.create.return_value.choices = [SimpleNamespace(message=SimpleNamespace(content=""))]
        with self.assertRaisesRegex(ai.AIServiceError, "未返回有效判断"):
            ai.analyze_text("症状")

    def test_quoted_image_path_and_cancellation(self):
        path = r"C:\课程图片\蚕 图片.png"
        with patch.object(program_a, "analyze_image", return_value="疑似僵病") as analyze, \
             patch.object(program_a, "append_detection_log") as append, \
             patch("builtins.input", side_effect=['"' + path + '"', "n"]), \
             patch("builtins.print"):
            program_a.handle_ai_detection(image=True)
        analyze.assert_called_once_with(path)
        append.assert_not_called()

    def test_confirmation_and_failure_never_write_real_log(self):
        with patch.object(program_a, "append_detection_log") as append, patch("builtins.print"):
            with patch.object(program_a, "analyze_text", return_value="疑似僵病"):
                with patch("builtins.input", side_effect=["症状", "n"]):
                    program_a.handle_ai_detection()
                append.assert_not_called()
                with patch("builtins.input", side_effect=["症状", "y"]):
                    program_a.handle_ai_detection()
                append.assert_called_once_with("疑似僵病")
            append.reset_mock()
            with patch.object(program_a, "analyze_text", side_effect=ai.AIServiceError("网络错误")), patch("builtins.input", return_value="症状"):
                program_a.handle_ai_detection()
            append.assert_not_called()


if __name__ == "__main__":
    unittest.main()
