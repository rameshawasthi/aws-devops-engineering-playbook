# Resilience: warm capacity, database failover and workload recovery

**Status:** planned; sample checks are proposed, not measured.

## Business requirement
A fictional ticket-booking platform needs predictable response time during a scheduled sales window, database continuity and recovery of workers when infrastructure fails. Define recovery time objective (RTO) and recovery point objective (RPO) with stakeholders; do not claim zero downtime or zero loss.

```mermaid
flowchart LR
  U[Clients] --> L[Lambda alias]
  L --> W[Writer endpoint]
  L --> R[Reader endpoint]
  W --> A[Aurora writer AZ A]
  R --> B[Aurora reader AZ B]
  B -. Promotion on writer failure .-> W
  M[CloudWatch utilization] --> S[Application Auto Scaling]
  S --> L
  Q[Async jobs] --> C[Idempotent consumer]
  C --> F[Failure handling and review]
```

## 1. Lambda concurrency
Concurrency is in-flight requests. Approximate steady-state demand = request rate × average duration (seconds), not a guarantee under bursts. For 80 requests/s and 0.25 s average duration, approximately 20 environments are busy. Reserved concurrency reserves capacity and caps a function; it does not preinitialize environments. Provisioned concurrency prepares environments for a published version or alias, can be adjusted with Application Auto Scaling, and incurs extra charges. It does not eliminate every cold start. For predictable peaks consider scheduled scaling ahead of demand. Monitor Duration, Throttles, ConcurrentExecutions and provisioned spillover; consider downstream quotas before increasing concurrency.

Read-only inspection:
```bash
aws lambda get-function-concurrency --function-name "$TEST_FUNCTION"
aws lambda get-provisioned-concurrency-config --function-name "$TEST_FUNCTION" --qualifier live
```

## 2. Aurora endpoints and failure
Use cluster (writer) endpoint for read/write connections, reader endpoint for read-only connections, and a replica in a separate AZ as a failover candidate. A reader endpoint balances connections, not individual statements; when no replica exists it can connect to the writer. The instance endpoint points to a particular instance, so it is not the normal failover routing choice. During failover connections may break; use bounded retries, DNS re-resolution and transaction idempotency. Measure recovery with synthetic writes and reads, not a guessed RTO.

## 3. Instance replacement and startup state
AWS OpsWorks Stacks retired on May 1, 2024. Do not deploy it for new designs. Use an ASG with a launch template, EC2/ELB health checks and replacement policy; a multi-AZ group with at least two instances provides redundancy when the workload permits. Fetch approved configuration using an IAM instance profile. User data generally runs at first boot, not every reboot; use a managed systemd boot unit or equivalent for repeatable startup tasks. EC2 automatic recovery addresses supported underlying system failures and is not a general application-health replacement mechanism.

## 4. Asynchronous failure handling — next-study preview
Separate capacity problems from invalid-message problems. A retry/retention and isolation design needs visibility timeout aligned to execution time, idempotent consumers, a dead-letter queue policy, a bounded receive threshold, sufficient retention and a controlled redrive procedure. Do not indiscriminately replay failures into a live service. Keep payloads encrypted and access restricted. This is a general engineering preview, not a completed exercise or proof of queue design mastery.

## Test plan and operations
| Test | Expected evidence | Failure investigation |
|---|---|---|
| Controlled load burst | Latency and spillover before/after | Alias, quotas, concurrency scaling |
| Planned database failover | Writer reconnect and data checks | DNS caching, retry, replica availability |
| Unhealthy test worker | ASG replacement and config fetched | Health check, startup logs, IAM |
| Queue consumer fault (future) | Isolated failures, healthy work continues | Visibility, retries, permissions, retention |

Extend project 01 after a verified CI/CD build with release health and a separate resilience exercise. Costs: provisioned concurrency, Aurora instance/storage, EC2, queue requests and monitoring. Remove test capacity and retain sanitized evidence. Do not run failover against production.

## Official references
- [Lambda concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)
- [Provisioned concurrency](https://docs.aws.amazon.com/lambda/latest/dg/provisioned-concurrency.html)
- [Aurora cluster endpoint](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Aurora.Endpoints.Cluster.html)
- [Retired AWS services](https://docs.aws.amazon.com/general/latest/gr/full_shutdown_services.html)
- [SQS redrive](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-configure-dead-letter-queue-redrive.html)
