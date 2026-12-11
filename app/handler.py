"""Minimal Lambda-compatible health endpoint for delivery engineering exercises."""
import json


def lambda_handler(event, context):
    """Return a deterministic health response; no external dependencies."""
    return {
        "statusCode": 200,
        "headers": {"content-type": "application/json"},
        "body": json.dumps({"service": "order-tracking-demo", "status": "ok"}),
    }
