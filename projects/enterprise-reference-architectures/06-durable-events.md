# E06 — Durable business-event processing

A fictional warehouse publishes shipment-state transitions. Temporary database downtime must not discard accepted events, and retries must not apply the same transition twice. Extend the [resilience queue preview](../../domains/03-resilient-cloud-solutions/01-failure-recovery-patterns.md#4-asynchronous-failure-handling--next-study-preview) with an independent, offline batch contract.

![AWS icons for SNS, SQS, Lambda, DynamoDB and separate failure queues](../../architecture/diagrams/enterprise/durable-business-events.svg)

## Numbered flow

1–2. Producer uses a stable business operation ID and publishes to SNS; a subscribed standard SQS queue buffers work. Restrict queue resource policy to the intended topic/account and encrypt as required. SNS subscription DLQ is about failure to deliver to the subscriber, not consumer processing.
3. Lambda event source mapping polls the source queue. Set visibility timeout according to Lambda timeout, batching and AWS guidance; bound receive count, queue retention and DLQ retention; align concurrency with downstream capacity. Configure ReportBatchItemFailures on the mapping. Without it the handler may reprocess the whole failed batch.
4. Store an idempotency record and business mutation atomically where possible (e.g. conditional/transactional DynamoDB write keyed by operation ID; check existing payload identity and state before treating duplicate as success). In-memory sets and message IDs alone are not reliable across invocations/re-publishing. Standard queues deliver at least once. Use FIFO only when per-group ordering matters; on first failure report failed/unprocessed records to preserve order.
5–6. Make separate delivery and processing DLQs observable, classify poison records, and replay only reviewed records after fixing cause and checking idempotency. Lambda asynchronous invocation failure destinations are a different mechanism; SQS event-source processing uses queue redrive.
7. Monitor age of oldest message, backlog, errors/throttles and DLQ depth, then bound capacity and retries. Redact payloads; track operation IDs without customer details.

### Offline practical example

Run from repository root:

    python3 -m unittest discover -s tests -v

[Batch contract example](examples/batch_contract.py) accepts a processing callback and returns failed message identifiers in the Lambda SQS partial-batch format. [Tests](../../tests/test_batch_contract.py) exercise success, independent retry, FIFO stop and propagation of unexpected systemic failure. This is deliberately not a deployed Lambda handler, a persisted idempotency implementation, or an AWS event-source test.

### Adjacent patterns (separate delivery semantics)

- Kinesis streams: configure retry count, maximum record age and optional BisectBatchOnFunctionError to isolate bad records; use event-source on-failure destination as supported (S3 can retain full invocation record; verify exact destination payload). A stream checkpoint has shard ordering/retention constraints, not SQS redrive semantics.
- S3 object event → Lambda: add resource-based invoke permission constrained by bucket ARN/source account; separate execution role for GetObject and KMS decrypt where needed. Filter input prefix/suffix, avoid recursive writes to triggering locations; duplicates/out-of-order events require idempotency and object version semantics.
- For FIFO processing ensure stable order within message group; use bounded retries, not infinite poison-message loop. Test duplicates, transient failure and invalid schema in a dedicated queue.

Expected cloud evidence: one accepted business mutation after repeated duplicate events, valid sibling messages complete while invalid message is redriven, bounded retry and DLQ metrics, safe replay after fix. No such cloud result yet. Diagnose missing queue messages through topic subscription/policy, visibility/batch age and Lambda logs; missing failed identifiers through mapping config, incorrect response or systemic error; stalled work via concurrency and DB throttle metrics.

Protection: least-privilege queue and table roles, KMS/policy, no sensitive payload logs, guarded redrive. Costs: request volume, Lambda duration and retries, DB capacity, retention/logs. Cleanup dedicated queues/event mappings and test items after approved evidence retention; do not purge shared queues. Rollback pauses consumer and restores compatible function/schema, without losing retained messages.

References: [SQS partial batch handling](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html), [Kinesis failure destination](https://docs.aws.amazon.com/lambda/latest/dg/kinesis-on-failure-destination.html), [S3 notifications to Lambda](https://docs.aws.amazon.com/lambda/latest/dg/with-s3.html), [SQS DLQ redrive](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html).
