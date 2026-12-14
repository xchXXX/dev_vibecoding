import unittest

from report import SYSTEM_PROMPT, summarize


class SummarizeTest(unittest.TestCase):
    def test_passes_prompt_and_rows(self):
        seen = {}

        def complete(prompt, user):
            seen["prompt"] = prompt
            seen["user"] = user
            return "本周合计 8 万元。"

        out = summarize([{"customer": "A", "amount": 80000}], complete)
        self.assertEqual(out, "本周合计 8 万元。")
        self.assertEqual(seen["prompt"], SYSTEM_PROMPT)
        self.assertIn("A：80000 元", seen["user"])


if __name__ == "__main__":
    unittest.main()
