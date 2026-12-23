import unittest

from tool import analyze, render_markdown


class MarkdownEscapingTest(unittest.TestCase):
    def test_pipe_and_newline_labels_do_not_split_table_cells(self):
        events = [
            {"session": "demo|alpha\nnext", "turn": "1|a", "type": "user_end", "t_ms": 100},
            {"session": "demo|alpha\nnext", "turn": "1|a", "type": "agent_start", "t_ms": 200},
            {"session": "demo|alpha\nnext", "turn": "2|b", "type": "user_start", "t_ms": 250},
            {"session": "demo|alpha\nnext", "turn": "1|a", "type": "agent_end", "t_ms": 300},
            {"session": "demo|alpha\nnext", "turn": "3|c", "type": "user_end", "t_ms": 400},
        ]
        md = render_markdown(analyze(events))

        self.assertIn("demo\\|alpha next", md)
        self.assertIn("1\\|a", md)
        self.assertIn("2\\|b", md)
        self.assertIn("3\\|c", md)
        self.assertNotIn("demo|alpha\nnext", md)


if __name__ == "__main__":
    unittest.main()
