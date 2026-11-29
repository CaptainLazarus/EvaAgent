import unittest
from study import property_statuses


class StatusTests(unittest.TestCase):
    def test_summary_must_reconcile_before_valid_is_inferred(self):
        record = {"status": "completed", "assertions": {"valid": 1, "unknown": 1, "invalid": 0, "total": 2}}
        self.assertEqual(property_statuses("", record, ["a", "b"])["a"], "not_resolved_from_log")
        log = "check 'b' got status unknown."
        self.assertEqual(property_statuses(log, record, ["a", "b"]), {"a": "valid", "b": "unknown"})

    def test_timeout_never_implies_a_property_is_valid(self):
        record = {"status": "timeout", "assertions": {"valid": 1, "unknown": 0, "invalid": 0, "total": 1}}
        self.assertEqual(property_statuses("", record, ["a"]), {"a": "not_evaluated"})


if __name__ == "__main__":
    unittest.main()
