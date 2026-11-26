import unittest

from scripts.ensure_github_listener import has_active_run


class HasActiveRunTests(unittest.TestCase):
    def test_active_runs_prevent_another_dispatch(self):
        for status in ("queued", "in_progress", "waiting", "requested", "pending"):
            with self.subTest(status=status):
                self.assertTrue(has_active_run([{"status": status}]))

    def test_completed_runs_allow_a_new_dispatch(self):
        for status in ("completed", "cancelled", "failure", "timed_out"):
            with self.subTest(status=status):
                self.assertFalse(has_active_run([{"status": status}]))

    def test_no_runs_allow_a_new_dispatch(self):
        self.assertFalse(has_active_run([]))


if __name__ == "__main__":
    unittest.main()
