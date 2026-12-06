"""文件通信及二维码离线测试，所有写入均在临时目录完成。"""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image
import qrcode

import log_manager as logs
import program_b
import qr_manager as qr


class LocalWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.log = self.root / "log.txt"
        self.output = self.root / "output"
        self.png = self.output / "silkworm_log_qrcode.png"
        for target, value in (("log_manager.LOG_FILE", self.log),
                              ("qr_manager.OUTPUT_DIR", self.output),
                              ("qr_manager.QR_PATH", self.png)):
            replacement = patch(target, value)
            replacement.start()
            self.addCleanup(replacement.stop)

    def test_creation_preserves_history_and_appends(self):
        previous = "已有历史记录；\n"
        self.log.write_text(previous, encoding="utf-8")
        logs.ensure_log_file()
        self.assertEqual(self.log.read_text(encoding="utf-8"), previous)
        with patch.object(logs, "get_current_time_text", return_value="2026年10月14日12时30分05秒"):
            first = logs.append_detection_log("疑似僵病")
            second = logs.append_treatment_log()
        self.assertEqual(logs.read_all_logs(), previous + first + "\n" + second + "\n")
        self.assertEqual(logs.count_log_lines(), 3)
        self.assertIn("12时30分05秒：检查的内容：疑似僵病；", first)

    def test_missing_log_is_empty_and_multiline_input_is_cleaned(self):
        self.assertEqual(logs.read_all_logs(), "")
        logs.append_detection_log("疑似\n僵病")
        self.assertEqual(logs.count_log_lines(), 1)

    def test_full_history_payload_and_standard_png(self):
        text = "第一条检测；\n已除虫；\n第三条检测；\n"
        original = qrcode.QRCode.add_data
        captured = []

        def capture(instance, data, *args, **kwargs):
            captured.append(data)
            return original(instance, data, *args, **kwargs)

        with patch.object(qrcode.QRCode, "add_data", capture):
            self.assertEqual(qr.generate_qrcode(text), self.png)
        self.assertEqual(captured, [text.encode("utf-8")])
        with Image.open(self.png) as image:
            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.mode, "RGB")
            width, height = image.size
            self.assertEqual(width, height)
            self.assertEqual(set(image.getdata()), {(0, 0, 0), (255, 255, 255)})
            self.assertTrue(all(image.getpixel((x, y)) == (255, 255, 255)
                                for y in range(height) for x in range(width)
                                if min(x, y, width - 1 - x, height - 1 - y) < 40))

    def test_empty_and_overflow_do_not_replace_existing_qr(self):
        qr.generate_qrcode("已有记录")
        previous = self.png.read_bytes()
        with patch("builtins.print"):
            self.assertIsNone(qr.generate_qrcode(""))
            self.assertIsNone(qr.generate_qrcode("养蚕" * 2000))
        self.assertEqual(self.png.read_bytes(), previous)

    def test_monitor_passes_all_text_and_reports_failure(self):
        with patch.object(program_b, "generate_qrcode", return_value=self.png) as generate, patch("builtins.print"):
            self.assertTrue(program_b.handle_log_update("第一条\n第二条\n"))
            generate.assert_called_once_with("第一条\n第二条\n")
        with patch.object(program_b, "generate_qrcode", return_value=None):
            self.assertFalse(program_b.handle_log_update("第一条\n第二条\n"))

    def test_monitor_retries_failure_and_skips_unchanged_success(self):
        with patch.object(program_b, "read_all_logs", return_value="全部历史日志"), \
             patch.object(program_b, "handle_log_update", side_effect=[False, True]) as update, \
             patch.object(program_b.time, "sleep", side_effect=[None, None, KeyboardInterrupt]), \
             patch("builtins.print"):
            program_b.main()
        self.assertEqual(update.call_count, 2)


if __name__ == "__main__":
    unittest.main()
