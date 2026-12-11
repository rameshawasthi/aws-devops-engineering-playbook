import json
import unittest
from app.handler import lambda_handler


class HealthHandlerTests(unittest.TestCase):
    def test_status_code(self):
        self.assertEqual(lambda_handler({}, None)["statusCode"], 200)

    def test_content_type(self):
        self.assertEqual(lambda_handler({}, None)["headers"]["content-type"], "application/json")

    def test_response_body(self):
        self.assertEqual(json.loads(lambda_handler({}, None)["body"]),
                         {"service": "order-tracking-demo", "status": "ok"})

    def test_deterministic(self):
        self.assertEqual(lambda_handler({}, None), lambda_handler({"ignored": True}, None))
