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

## Regional continuity and recovery budgets

A fictional equipment telemetry platform separates globally shared device metadata from location-restricted service records. Deploy regional application stacks and choose the data replication strategy per dataset. Do not replicate restricted records merely to reduce latency. Measure recovery with synthetic traffic and a stated RTO/RPO target.

```mermaid
flowchart TD
  U[Clients] --> D[Route 53 health-aware DNS]
  D --> A[Regional application A]
  D --> B[Regional application B]
  A --> M[Shared metadata replica A]
  B --> N[Shared metadata replica B]
  M <-->|Approved replication| N
  A --> L[Local regulated records A]
  B --> K[Local regulated records B]
```

For DynamoDB global tables select an available consistency mode and account for conflict semantics and Region constraints. For Aurora Global Database, distinguish planned switchover from unplanned failover which can lose recent writes. Confirm lag, writer readiness and client reconnection; prevent two writers in independent promotion workflows. Route 53 weighted routing approximates DNS response distribution, not exact request percentages. Test caching and endpoint health. For classic zonal NAT gateways align private subnet routes with the same AZ; current regional NAT gateways also provide automatic multi-AZ expansion, so the older claim that all NAT gateways are single-AZ is incomplete. Evaluate availability and charges before choosing. EC2 system-status recovery addresses supported underlying-host failures; it is not a substitute for redundant application capacity. Warm pools reduce startup time but lifecycle readiness checks still matter.

For streaming continuity inspect Kinesis consumer lag (GetRecords.IteratorAgeMilliseconds for shared-throughput consumers) against retention and processing capacity. Increasing retention buys time for unexpired records; it neither restores expired records nor fixes a slow consumer. Test a bounded synthetic backlog and duplicate-safe processing. Read-only example: `aws kinesis describe-stream-summary --stream-name "$STREAM" --region "$REGION"`. For regional DR check replica lag, health check, application reconnect, quotas and data residency; failback must be tested separately. Costs: replicated data, regional compute, NAT, retention and transfer. No recovery measurements or deployment claimed.

[Regional NAT gateways](https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateways-regional.html) · [Aurora Global Database recovery](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-global-database-disaster-recovery.html) · [Kinesis consumer troubleshooting](https://docs.aws.amazon.com/streams/latest/dev/troubleshooting-consumers.html) · [Retention](https://docs.aws.amazon.com/streams/latest/dev/kinesis-extended-retention.html).
