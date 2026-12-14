import unittest

from textutil import normalize


class TextUtilTest(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize("  a   b "), "a b")


if __name__ == "__main__":
    unittest.main()
