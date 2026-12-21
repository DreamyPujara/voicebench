import json
import math
import os
import tempfile
import unittest

import tool


class AdversarialInputTests(unittest.TestCase):
    def test_empty_list_is_valid_empty_report(self):
        report = tool.analyze([])
        self.assertEqual(report["turns_with_latency"], 0)
        self.assertIsNone(report["latency_ms"]["p50"])
        self.assertEqual(report["interruptions"], [])
        self.assertEqual(report["missing_events"], [])
        self.assertEqual(report["diagnostics"], [])

    def test_malformed_events_are_diagnosed_without_crashing(self):
        events = [
            "not an event",
            {"type": "user_end"},
            {"type": "agent_start", "t_ms": "soon"},
            {"type": "user_end", "t_ms": math.inf},
            {"type": "", "t_ms": 1},
            {"session": "s", "turn": 1, "type": "user_end", "t_ms": 100},
            {"session": "s", "turn": 1, "type": "agent_start", "t_ms": 140},
        ]
        report = tool.analyze(events)
        problems = [d["problem"] for d in report["diagnostics"]]
        self.assertIn("event is not an object", problems)
        self.assertIn("missing type or t_ms", problems)
        self.assertIn("t_ms is not numeric", problems)
        self.assertIn("t_ms must be finite", problems)
        self.assertIn("type must be a non-empty string", problems)
        self.assertEqual(report["turns_with_latency"], 1)
        self.assertEqual(report["latency_ms"]["max"], 40.0)

    def test_boundary_zero_latency_and_duplicate_event_diagnostic(self):
        report = tool.analyze([
            {"session": "s", "turn": 1, "type": "user_end", "t_ms": 500},
            {"session": "s", "turn": 1, "type": "user_end", "t_ms": 500},
            {"session": "s", "turn": 1, "type": "agent_start", "t_ms": 500},
        ])
        self.assertEqual(report["latency_ms"]["p50"], 0.0)
        self.assertIn("duplicate event type for turn", [d["problem"] for d in report["diagnostics"]])

    def test_load_events_reports_bad_top_level_and_bad_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_json = os.path.join(tmp, "bad.json")
            obj_json = os.path.join(tmp, "object.json")
            with open(bad_json, "w", encoding="utf-8") as f:
                f.write("[")
            with open(obj_json, "w", encoding="utf-8") as f:
                json.dump({"type": "user_end", "t_ms": 1}, f)
            with self.assertRaisesRegex(SystemExit, "malformed"):
                tool.load_events(bad_json)
            with self.assertRaisesRegex(SystemExit, "list of event objects"):
                tool.load_events(obj_json)

    def test_analyze_rejects_non_list_api_input(self):
        with self.assertRaisesRegex(TypeError, "events must be a list"):
            tool.analyze({"type": "user_end", "t_ms": 1})


if __name__ == "__main__":
    unittest.main()
