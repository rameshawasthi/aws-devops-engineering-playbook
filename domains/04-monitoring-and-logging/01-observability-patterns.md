# Observability: structured metrics, queue latency and forensic logs

**Status:** designs and example queries; no live AWS validation. Start from the existing CodeBuild logging exercise.

## Business requirement
A fictional document-processing service must distinguish client-version errors, queue processing delay and infrastructure failures. It also needs durable audit and operational logs after ephemeral instances disappear.

```mermaid
flowchart LR
  A[Application JSON logs] --> C[CloudWatch Logs]
  K[EKS control plane] --> C
  E[ECS awslogs] --> C
  C --> M[Metric filter]
  M --> D[Dashboard and alarm]
  C --> I[Logs Insights investigation]
  C --> S[Subscription]
  S --> L[Lambda classifier]
  L --> N[SNS team topics]
  S --> F[Data Firehose]
  F --> B[Private S3 log archive]
  ALB[ALB access logs] --> B
```

## 1. Three CloudWatch Logs mechanisms
| Tool | Purpose | Example |
|---|---|---|
| Metric filter | Publish numerical metrics from incoming matching log records | Count errors by bounded service/version/status dimensions |
| Logs Insights | Query retained data for investigation | Find recent errors and correlation IDs |
| Subscription filter | Stream matching records to a supported destination | Route security logs to a Lambda classifier |

Emit JSON like `{"operation":"document-status","status":503,"release":"v3"}`. Use bounded dimensions; never use request ID, email or raw user-agent as a metric dimension. Metric filters do not backfill past logs. Query example (requires JSON field discovery and appropriate logs selected):
```text
fields @timestamp, operation, status, release
| filter status >= 500
| stats count() as errors by operation, release
| sort errors desc
```

## 2. Queue backlog and downstream throttling
For SQS -> Lambda -> DynamoDB, correlate ApproximateAgeOfOldestMessage and visible backlog with Lambda Throttles/Errors/ConcurrentExecutions and DynamoDB WriteThrottleEvents. If the consumer hits its concurrency cap, tune it within downstream capacity. If provisioned write capacity is throttled, inspect table/GSI scaling limits and key distribution; increasing maximum WCU is useful only if capacity limits are the actual bottleneck. A longer visibility timeout does not increase throughput. A DLQ isolates repeatedly failing messages rather than fixing capacity. Avoid increasing consumers blindly.

## 3. Container and load-balancer logs
EKS control-plane logging exports enabled API, audit, authenticator, controller manager and scheduler logs into CloudWatch Logs. Use a subscription filter with a Lambda classifier, decode base64/gzip, inspect log stream and event content, publish sanitized messages to SNS topics. Log-group subscription filters have quotas; avoid creating one filter for every component when a shared classifier works. Application pod logs require separate collection.

ECS awslogs driver forwards stdout/stderr to CloudWatch Logs; use an appropriate execution/instance role for the launch type. A separate CloudWatch Logs agent is not always required. CloudWatch subscriptions can forward to Amazon Data Firehose and S3; ALB access logging writes directly to its configured S3 bucket. Firehose buffers records, and ALB logs are delivered on a best-effort basis, so archive arrival is not instant. Logs export tasks are batch-oriented; do not use minute-by-minute export as a streaming design.

## 4. Preserve logs before termination
```mermaid
flowchart TD
  A[ASG unhealthy instance] --> H[Terminating Wait lifecycle hook]
  H --> E[EventBridge]
  E --> W[Workflow invokes SSM Run Command]
  W --> C{Upload confirmed?}
  C -- Yes --> L[CompleteLifecycleAction]
  C -- Retry within deadline --> W
  C -- Deadline or offline --> F[Alert and defined timeout outcome]
  L --> X[Instance termination]
```
Record heartbeats while waiting within supported limits. Run Command is asynchronous: check completion and object receipt, not just request acceptance. A broken instance may not respond; continuous log streaming is the primary evidence path. Use encrypted archive, scoped write permissions and retention. Never block replacement indefinitely.

## Troubleshooting and lab design
- No metrics: verify structured fields, filter pattern, time window and namespace/dimensions.
- No notifications: verify subscription destination permission, decoding, SNS subscription confirmation and filtering; prevent recursive logging loops.
- Backlog grows: compare age, consumer throttles, errors and downstream hot keys; adjust one constraint at a time.
- Missing termination evidence: inspect lifecycle state, heartbeat, SSM connectivity and command results.

Lab extension: publish synthetic build/application logs, query known error counts, then introduce an intentionally failed build; later test routing using synthetic container records without deploying EKS. Costs: custom metric cardinality, log ingestion/retention/query, Lambda/SNS, Firehose and S3. Clean up test log groups and alerts after preserving sanitized evidence.

## Official references
- [Metric filters](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/MonitoringLogData.html)
- [Subscription filters](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/SubscriptionFilters.html)
- [EKS control-plane logs](https://docs.aws.amazon.com/eks/latest/userguide/control-plane-logs.html)
- [ECS awslogs](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/using_awslogs.html)
- [DynamoDB Auto Scaling](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/AutoScaling.html)
- [ASG lifecycle hooks](https://docs.aws.amazon.com/autoscaling/ec2/userguide/lifecycle-hooks-overview.html)
