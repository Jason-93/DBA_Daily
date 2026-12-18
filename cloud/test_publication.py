"""Offline smoke tests for the publication guard, including both generator modes."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gen


class PublicCopyTest(unittest.TestCase):
    def test_allows_public_sources_and_reproducible_advice(self):
        gen.validate_public_copy({"items": [{
            "abstract": "公开案例：Percona 介绍 PostgreSQL 的测试方法。",
            "action": "在隔离测试环境用合成数据复现实验，记录延迟和开销。",
        }]})

    def test_rejects_reader_affiliation(self):
        with self.assertRaisesRegex(ValueError, "Public copy check failed"):
            gen.validate_public_copy({"radar": [{"body": "在前东家开展内部评审。"}]})

    def test_both_modes_reject_before_writing(self):
        for mode in ("daily", "weekly"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with (
                    patch.object(gen, "REPO", root),
                    patch.object(gen, "fetch_candidates", return_value=([], {})),
                    patch.object(gen, "recent_context", return_value=([], [])),
                    patch.object(gen, "call_api", return_value=json.dumps(
                        {"text": "梳理某团队现网监控的单点。"}, ensure_ascii=False
                    )) as call,
                    patch.dict("os.environ", {"KIMI_API_KEY": "test-only"}),
                    patch("sys.argv", ["gen.py", "--mode", mode, "--date", "2026-12-18"]),
                ):
                    with self.assertRaisesRegex(ValueError, "Public copy check failed"):
                        gen.main()
                self.assertEqual(list(root.iterdir()), [])
                self.assertEqual(call.call_count, 1)
                self.assertIn(gen.PUBLICATION_RULES, call.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
