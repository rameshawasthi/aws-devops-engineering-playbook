# Event-driven incident response and controlled maintenance

**Status:** proposed; no remediation deployed.

## Business requirement
A fictional internal platform needs immediate detection of risky network changes and a controlled response to maintenance notifications without interrupting critical workflows.

```mermaid
flowchart TD
  A[EC2 API activity via CloudTrail] --> E[EventBridge rule]
  H[AWS Health notification] --> R[Health event rule]
  E --> V[Validate current state and exceptions]
  V --> D{Approved policy violation?}
  D -- No --> X[Audit only]
  D -- Yes --> M[Scoped remediation]
  R --> P[Check affected resource and maintenance window]
  P --> Q{Authorized and safe now?}
  Q -- No --> S[Schedule or notify]
  Q -- Yes --> T[SSM Automation]
  M --> N[SNS and audit record]
  T --> N
  S --> N
```

## 1. Detect network drift
CloudTrail records API activity; EventBridge routes matching events, Lambda or Systems Manager executes remediation, SNS notifies operators. Config evaluates current configuration and can detect historical drift missed by event-driven processing. Events can be duplicated or delayed; re-read the current resource, match the exact rule ID, check the approved exception register and record an idempotency key before modifying anything. Do not revoke every 0.0.0.0/0 or ::/0 rule: public HTTPS can be intentional. Start in audit-only mode and limit action to specific test resources.

Example EventBridge pattern for observing changes (does not itself remediate):
```json
{
  "source": ["aws.ec2"],
  "detail-type": ["AWS API Call via CloudTrail"],
  "detail": {
    "eventSource": ["ec2.amazonaws.com"],
    "eventName": ["AuthorizeSecurityGroupIngress", "ModifySecurityGroupRules"]
  }
}
```
Ensure CloudTrail configuration captures the relevant management events, select the correct bus and Region, validate payloads, configure target retry/DLQ and alarms. This is an illustrative pattern, not exhaustive coverage of security group changes.

## 2. AWS Health maintenance workflow
The event source is aws.health, not aws.ec2 or aws.ssm. Match the AWS Health Event detail type, EC2 service and the applicable documented eventTypeCode/status; affected entities may need follow-up inspection. SSM Automation can execute a predefined approved runbook. A direct target does not wait for an SSM maintenance window. If restart must happen only in an approved window, persist the request and use a schedule/window or an approved orchestration step. Check redundant capacity, drain connections, confirm backups where appropriate, and validate health after restart. Do not reboot production resources from a broad event pattern.

Read-only event matching check (synthetic test JSON):
```bash
aws events test-event-pattern --event-pattern file://pattern.json --event file://sample-event.json
```

## Validation and troubleshooting
| Scenario | Expected result |
|---|---|
| Known allowed HTTPS rule | Audit record; no modification |
| Synthetic disallowed test rule | Audit alert first; scoped remediation only after authorization |
| Duplicate notification | No repeated disruptive action |
| Health event outside approved window | Queue/schedule or notify, no immediate reboot |
| Target permission failure | Retry or DLQ and operator alert |

Inspect event pattern match, target invocation metrics, CloudTrail event details, SSM automation steps and SNS confirmation. Keep a human override, documented exceptions, retry limits and an immutable audit record. Costs: events, log ingestion, automation and notification usage. Remove dedicated test rules/targets and logs after review.

Integrate later with pipeline failure and release rollback notifications in project 01. Production automation and destructive actions require separate approval.

## Official references
- [Events via CloudTrail](https://docs.aws.amazon.com/eventbridge/latest/ref/events-ref-cloudtrail.html)
- [AWS Health events](https://docs.aws.amazon.com/eventbridge/latest/ref/events-ref-health.html)
- [Systems Manager Automation](https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-automation.html)
- [EventBridge retries and DLQ](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-retry-policy.html)
