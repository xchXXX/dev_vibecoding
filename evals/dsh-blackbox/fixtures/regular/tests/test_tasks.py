import unittest

from tasks import add_task, done_count


class TaskTest(unittest.TestCase):
    def test_add_task(self):
        tasks = add_task([], "写周报")
        self.assertEqual(tasks[0]["title"], "写周报")
        self.assertFalse(tasks[0]["done"])

    def test_done_count(self):
        tasks = [{"title": "a", "done": True}, {"title": "b", "done": False}]
        self.assertEqual(done_count(tasks), 1)


if __name__ == "__main__":
    unittest.main()
