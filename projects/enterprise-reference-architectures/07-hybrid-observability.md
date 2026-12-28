# E07 — Hybrid observability and durable evidence

A fictional operations team monitors cloud workloads and external virtualization estates. It wants immediate alerts for blocked requests or unauthorized access and searchable historical evidence. Use [existing observability](../../domains/04-monitoring-and-logging/01-observability-patterns.md) and connect only sanitized telemetry with a verified, separately authorized collector. No proprietary monitoring environment is represented.

![AWS icons for source telemetry, cross-account CloudWatch views, alerts and S3 analytics](../../architecture/diagrams/enterprise/hybrid-observability.svg)

## Numbered flow

1. Configure AWS WAF to write redacted web ACL logs to an appropriately named CloudWatch Logs group (aws-waf-logs- prefix); explicitly configure logging and retention. Match blocked responses or specific rule IDs with filters, avoiding secrets and user data.
2. Collect Linux OS authentication and application logs via a supported agent and scoped identity; audit Session Manager separately. CloudTrail tracks AWS API calls, not arbitrary OS logins. For Windows choose appropriate event logs. Inject known benign test messages and compare timestamps/metric count/alerts.
3. Enable VPC Flow Logs for supported VPC/subnet/interface scope; Config rule plus approved remediation detects missing logs, with scoped destination and role. Source log groups remain in workload accounts; CloudWatch cross-account observability provides linked access rather than copying logs. Configure explicit central collection/replication if retention requires a separate copy.
4–5. Create metric filters on the applicable log group and alarm on agreed signal. For existing GuardDuty findings use EventBridge → SNS; if requiring a CloudWatch alarm, create a metric bridge rather than treating a finding as a metric. For an idle-instance example use M-of-N with appropriate statistic, period and missing-data treatment (3 of 12 is not necessarily consecutive); an EC2 stop action has impact and requires authorization. Check service quota usage metrics where integrated; Trusted Advisor support/check refresh and event coverage vary.
6–7. Archive approved telemetry explicitly to protected S3 (supported log delivery, subscription pipeline or export as applicable; not an automatic copy from observability). Catalog with Glue, query with Athena workgroups and controlled result location; partition/filter to limit bytes scanned. Use query engine/approved BI dashboards only if needed; real-time alerting and historical analysis have distinct latency and cost.

### Practical examples (synthetic, no real identifiers)

CloudWatch Logs Insights aggregate event categories for a pie/bar chart:

    fields @timestamp, outcome
    | filter ispresent(outcome)
    | stats count(*) as events by outcome
    | sort events desc

Use structured test JSON with outcome such as accepted/rejected; the field must exist. Metric filter for a structured firewall severity (example only): { $.severity = "CRITICAL" }. Validate on synthetic samples; WAF uses its own fields, not assumed firewall severity. For network anomaly use supported CloudWatch metric/anomaly detection and EventBridge/approved investigation; Amazon Lookout for Metrics ended support October 2025. Timestream for LiveAnalytics new-customer access closed June 2025; existing eligible users can batch records and choose memory/magnetic retention to match hot queries, while new designs can evaluate Timestream for InfluxDB or S3/Athena; measure query window and costs, not a promised speed ratio.

Acceptance: synthetic events produce counted metric/filter and authorized SNS alert; central operator sees approved source logs, no unrelated access; verify query totals and archive retention. Negative: schema mismatch/filter error, missing data, endpoint failure and quota warning. Troubleshoot namespace/dimensions/time range/permissions, log group naming, cross-account links and delivery; high cost → ingestion/query/retention review. Costs: log ingestion/storage/scans, metrics/alarms, archive, endpoints and analytics. Delete only test dashboards/alarms/log groups after evidence retention, not shared logs.

**Monitoring project connection:** before importing a Zabbix/Grafana change, reuse E01 gate, compare VM inventory and metric unit/timestamp against authorized synthetic or nonproduction ground truth, then use E08 routing for validated events. Never publish actual inventory, credentials or addresses. **Design only.**

References: [WAF CloudWatch Logs](https://docs.aws.amazon.com/waf/latest/developerguide/logging-cw-logs.html), [Logs Insights visualization](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_AnalyzeLogData_VisualizationQuery.html), [cross-account observability](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-Unified-Cross-Account.html), [usage metrics](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-Service-Quota-Integration.html), [Lookout transition](https://aws.amazon.com/blogs/machine-learning/transitioning-off-amazon-lookout-for-metrics/), [Timestream availability](https://docs.aws.amazon.com/timestream/latest/developerguide/AmazonTimestreamForLiveAnalytics-availability-change.html).
