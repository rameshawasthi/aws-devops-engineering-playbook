"""Synthetic tests only; no SQS, Lambda, or business database deployment."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       "projects/enterprise-reference-architectures/examples"))
from batch_contract import RetryableRecordError, batch_response


class BatchContractTests(unittest.TestCase):
    def setUp(self):
        self.records = [{"messageId": key} for key in ("a", "b", "c")]
        self.visited = []

    def processor(self, record):
        self.visited.append(record["messageId"])
        if record["messageId"] == "b":
            raise RetryableRecordError("synthetic transient failure")

    def test_all_success(self):
        self.assertEqual(batch_response(self.records, lambda r: None),
                         {"batchItemFailures": []})

    def test_standard_independent_retry(self):
        self.assertEqual(batch_response(self.records, self.processor),
                         {"batchItemFailures": [{"itemIdentifier": "b"}]})
        self.assertEqual(self.visited, ["a", "b", "c"])

    def test_fifo_stops_on_first_failure(self):
        self.assertEqual(batch_response(self.records, self.processor, fifo=True),
                         {"batchItemFailures": [{"itemIdentifier": "b"},
                                                {"itemIdentifier": "c"}]})
        self.assertEqual(self.visited, ["a", "b"])

    def test_unexpected_error_propagates(self):
        def systemic_error(record):
            raise RuntimeError("dependency unavailable")
        with self.assertRaises(RuntimeError):
            batch_response(self.records, systemic_error)

    def test_invalid_envelope_fails_before_processing(self):
        for bad_records in ([{"messageId": "a"}, {}],
                            [{"messageId": "a"}, {"messageId": "a"}],
                            [{"messageId": ""}], [{"messageId": None}]):
            with self.subTest(records=bad_records), self.assertRaises(ValueError):
                batch_response(bad_records, self.processor)
        self.assertEqual(self.visited, [])

    def test_empty_batch(self):
        self.assertEqual(batch_response([], self.processor),
                         {"batchItemFailures": []})
        self.assertEqual(self.visited, [])


if __name__ == "__main__":
    unittest.main()
