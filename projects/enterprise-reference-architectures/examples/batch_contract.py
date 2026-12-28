"""Offline SQS partial-batch response contract; no AWS client or persistence."""
from collections.abc import Callable, Mapping, Sequence


class RetryableRecordError(Exception):
    """An explicitly classified record-level failure."""


def batch_response(
    records: Sequence[Mapping[str, object]],
    process: Callable[[Mapping[str, object]], None],
    *,
    fifo: bool = False,
) -> dict[str, list[dict[str, str]]]:
    """Return failed identifiers; propagate unexpected/systemic exceptions.

    The caller owns durable idempotency, validation and reporting. An invalid
    envelope cannot safely identify failed messages, so fail the whole batch.
    FIFO conservatively stops at the first failed record, including all
    remaining records in the failure response.
    """
    identifiers: list[str] = []
    for record in records:
        identifier = record.get("messageId")
        if not isinstance(identifier, str) or not identifier.strip():
            raise ValueError("messageId must be a nonempty string")
        identifiers.append(identifier)
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("duplicate messageId in batch")

    failed: list[str] = []
    for index, record in enumerate(records):
        try:
            process(record)
        except RetryableRecordError:
            if fifo:
                failed.extend(identifiers[index:])
                break
            failed.append(identifiers[index])
    return {"batchItemFailures": [
        {"itemIdentifier": identifier} for identifier in failed
    ]}
