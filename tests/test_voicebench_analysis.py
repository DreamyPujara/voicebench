import json
import os
import subprocess
import sys
import tempfile
import unittest

import tool


class VoiceBenchAnalysisTest(unittest.TestCase):
    def test_latency_percentiles_interruptions_and_missing(self):
        events = [
            {"session": "s1", "turn": 1, "type": "user_end", "t_ms": 100},
            {"session": "s1", "turn": 1, "type": "agent_start", "t_ms": 250},
            {"session": "s1", "turn": 1, "type": "agent_end", "t_ms": 600},
            {"session": "s1", "turn": 2, "type": "user_start", "t_ms": 400},
            {"session": "s1", "turn": 2, "type": "user_end", "t_ms": 700},
            {"session": "s1", "turn": 2, "type": "agent_start", "t_ms": 900},
            {"session": "s1", "turn": 3, "type": "user_end", "t_ms": 1200},
        ]
        result = tool.analyze(events)
        self.assertEqual(result["turns_with_latency"], 2)
        self.assertEqual(result["latency_ms"]["p50"], 175)
        self.assertEqual(result["latency_ms"]["p90"], 195)
        self.assertEqual(result["interruptions"][0]["after_agent_ms"], 150)
        self.assertEqual(result["missing_events"], [
            {"session": "s1", "turn": "3", "missing": ["agent_start"]}
        ])

    def test_cli_outputs_json_summary(self):
        events = [
            {"session": "cli", "turn": 1, "type": "user_end", "t_ms": 10},
            {"session": "cli", "turn": 1, "type": "agent_start", "t_ms": 40},
        ]
        with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8") as f:
            json.dump(events, f)
            path = f.name
        try:
            out = subprocess.check_output([sys.executable, "tool.py", path], text=True)
        finally:
            os.unlink(path)
        self.assertEqual(json.loads(out)["latency_ms"]["max"], 30)


if __name__ == "__main__":
    unittest.main()
