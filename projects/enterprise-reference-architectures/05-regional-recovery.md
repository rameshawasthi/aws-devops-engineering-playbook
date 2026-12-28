# E05 — Regional continuity and worker recovery

A fictional inventory service cannot tolerate an unplanned regional outage with no recovery plan. The team must trade recovery time and data loss against standing costs. Use the [existing recovery guide](../../domains/03-resilient-cloud-solutions/01-failure-recovery-patterns.md); deploy only after the first single-Region lab and cost review.

![AWS icons for independently routed Regions, warm capacity and asynchronous RDS replica](../../architecture/diagrams/enterprise/regional-recovery.svg)

## Flow and implementation plan

1. Define business recovery time objective (RTO, maximum acceptable interruption) and recovery point objective (RPO, tolerated data-loss interval). Example planning targets only: RTO 30 minutes, RPO 5 minutes; measure before declaring success.
2–4. Route 53 DNS failover records use routing-control health checks associated with Amazon Application Recovery Controller (ARC). An ARC assertion safety rule requires at least one routing control ON; it prevents an unsafe control-state transition, not proof of application/database health. Keep emergency endpoints and tested recovery procedure. DNS caches may delay client transitions.
5–8. Provision separate regional ALB and ASG across AZs, with secondary warm capacity and known-good AMI/artifact. Externalize sessions to a regional shared store such as ElastiCache for instance replacement; cross-Region session continuity needs separately approved replication or reauthentication and data semantics. ELB health checks allow ASG to replace failed app instances even when EC2 system checks pass; collect CloudWatch agent memory metrics for OOM diagnosis. Grace/warm-up and min healthy settings must reflect startup behavior.
9. Use supported cross-Region RDS read replica with encryption and observed lag. Multi-AZ is local HA, not regional DR; replication is asynchronous. During authorized failover fence the old writer (where possible), assess loss/lag, promote the replica, update application database endpoint/secrets and verify writes/reads before switching traffic. Failback is a separate resynchronization plan, not flipping DNS to stale writer.

| Alternative workload | Decision and acceptance |
|---|---|
| Interruptible batch | Diversify Spot pools using compatible capacity strategy and tested AMI; checkpoint to EFS/object storage, handle interruption, resume idempotently. Never promise Spot availability. |
| Shared files | EFS for supported Linux workloads, access point, routes, NFS 2049, DNS and identity. For Lambda use a documented compatible access point in its supported account/VPC configuration; cross-account EC2 NFS support does not prove cross-account Lambda mount support. Consider S3 object interface or account-local filesystem. |
| EKS scaling | HPA adjusts pod count (resource requests, available metrics, readiness, stabilization); VPA changes requests, node autoscaler adds nodes. Inspect warm-up and existing HPA before changing bounds. Test load/scale-down with measured saturation. |
| Source/image recovery | Preserve tested image and repository refs with independently protected backups, validate restore before scale-out. Do not clean images referenced by launch templates. |

Read-only after approved provisioning:

    aws rds describe-db-instances --db-instance-identifier "$REPLICA" --region "$DR_REGION"
    aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names "$ASG" --region "$DR_REGION"

Record start/end, last durable primary write, first successful secondary read/write, restored traffic/errors and measured RPO/RTO. Test rejected all-off routing-control update (dedicated control panel only), blocked promotion on excessive lag and failback. Diagnose DNS TTL/cache, target health, standby quotas, lag, stale connection pools and credentials. Restrict recovery identities, encrypted data and replication geography; no dual writer by accident. Costs: standing secondary compute/DB, cross-Region transfer, storage, ARC and logging. Start with table-top/offline rehearsal; remove only approved dedicated recovery resources and retain evidence. **Proposed architecture; no failover result.**

References: [ARC routing control](https://docs.aws.amazon.com/r53recovery/latest/dg/routing-control.html), [safety rules](https://docs.aws.amazon.com/r53recovery/latest/dg/routing-control.safety-rules.html), [RDS cross-Region replica](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ReadRepl.XRgn.html), [Lambda file systems](https://docs.aws.amazon.com/lambda/latest/dg/configuration-filesystem.html), [EKS HPA](https://docs.aws.amazon.com/eks/latest/userguide/horizontal-pod-autoscaler.html), [EC2 Spot best practices](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-best-practices.html).
