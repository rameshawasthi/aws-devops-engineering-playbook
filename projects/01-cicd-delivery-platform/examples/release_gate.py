"""Offline release decision exercise. Synthetic input only; no AWS calls."""
from math import isfinite
import unittest


def decide(requests, errors, p95_ms, smoke_passed, artifact_verified):
    """Example policy, not AWS defaults or a production release controller."""
    if artifact_verified is not True or smoke_passed is not True:
        return "ROLLBACK_OR_STOP"
    if type(requests) is not int or type(errors) is not int:
        return "HOLD"
    if requests <= 0 or not 0 <= errors <= requests:
        return "HOLD"
    if type(p95_ms) not in (int, float) or not isfinite(p95_ms) or p95_ms < 0:
        return "HOLD"
    if errors / requests > 0.02 or p95_ms > 350:
        return "ROLLBACK_OR_STOP"
    if requests < 200:
        return "HOLD"
    return "ELIGIBLE_FOR_APPROVAL"


class ReleaseGateTests(unittest.TestCase):
    def test_healthy(self):
        self.assertEqual(decide(300, 2, 240, True, True), "ELIGIBLE_FOR_APPROVAL")

    def test_error_regression(self):
        self.assertEqual(decide(300, 15, 240, True, True), "ROLLBACK_OR_STOP")

    def test_latency_regression(self):
        self.assertEqual(decide(300, 0, 420, True, True), "ROLLBACK_OR_STOP")

    def test_low_sample(self):
        self.assertEqual(decide(30, 0, 220, True, True), "HOLD")

    def test_missing_or_invalid(self):
        for args in [(0, 0, 220), (300, 301, 220), (300, 0, float("nan")), (300, 0, None)]:
            with self.subTest(args=args):
                self.assertEqual(decide(*args, True, True), "HOLD")

    def test_failed_precondition(self):
        for smoke, artifact in [(False, True), (True, False), (None, True)]:
            self.assertEqual(decide(300, 0, 200, smoke, artifact), "ROLLBACK_OR_STOP")


if __name__ == "__main__":
    unittest.main()
