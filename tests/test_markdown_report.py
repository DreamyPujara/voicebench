import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tool import analyze, render_markdown


class MarkdownReportTests(unittest.TestCase):
    def test_render_markdown_is_deterministic_and_mentions_findings(self):
        events = [
            {"session": "demo", "turn": 1, "type": "user_end", "t_ms": 900},
            {"session": "demo", "turn": 1, "type": "agent_start", "t_ms": 1120},
            {"session": "demo", "turn": 2, "type": "user_start", "t_ms": 1500},
            {"session": "demo", "turn": 1, "type": "agent_end", "t_ms": 2100},
            {"session": "demo", "turn": 3, "type": "user_end", "t_ms": 4000},
        ]
        report = analyze(events)
        first = render_markdown(report)
        second = render_markdown(report)
        self.assertEqual(first, second)
        self.assertIn("# Voicebench report", first)
        self.assertIn("| p50 | 220 |", first)
        self.assertIn("| demo | 1 | 2 | 1500 | 380 |", first)
        self.assertIn("| demo | 3 | agent_start |", first)
        self.assertIn("does not perform ASR", first)

    def test_cli_markdown_format_preserves_default_json_option(self):
        events = [{"session": "s", "turn": 1, "type": "user_end", "t_ms": 10}, {"session": "s", "turn": 1, "type": "agent_start", "t_ms": 15}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "events.json"
            path.write_text(json.dumps(events), encoding="utf-8")
            md = subprocess.check_output([sys.executable, "tool.py", "--format", "md", str(path)], text=True)
            js = subprocess.check_output([sys.executable, "tool.py", str(path)], text=True)
        self.assertTrue(md.startswith("# Voicebench report\n"))
        self.assertEqual(json.loads(js)["latency_ms"]["max"], 5.0)


if __name__ == "__main__":
    unittest.main()
