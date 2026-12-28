# E08 — Event-driven operations and safe recovery

A fictional managed-services team supports several AWS workload accounts. It wants contextual maintenance alerts, release incidents and safe configuration recovery, while protecting audit records. Use [event remediation foundations](../../domains/05-incident-and-event-response/01-event-driven-remediation.md) and E03/E07 controls.

![AWS icons for member event sources, central bus, workflow, scoped member recovery and evidence](../../architecture/diagrams/enterprise/event-driven-operations.svg)

## Numbered flow

1–2. Capture relevant CloudTrail API activity and AWS Health account-specific maintenance events from documented source/Region. AWS Health event entity information may require enrichment (instance tags, owner and app criticality). API request event is not necessarily completion; for Organizations account creation use appropriate asynchronous completion event if readiness matters. For CI failure separately match pipeline/action and CodeDeploy deployment states, correlate execution/deployment IDs and fetch status with read-only permissions.
3. Member EventBridge rule forwards only expected patterns to an authorized central custom bus. Sender IAM role permits PutEvents on exact destination; bus resource policy permits intended account/org. Keep event source and detail validation in central rules; not every same-named event is trusted. Check Region/source and target retry/DLQ.
4. Step Functions separates validation, enrichment, approval, action and verification. Record event and execution IDs. Deduplicate repeated events; check present state before taking action. Use bounded retry/timeouts, distinguish transient from permanent errors, reject malformed events. Store sanitized evidence, not full sensitive payload.
5. Assume an explicitly scoped member-account remediation role for an approved SSM automation. For audit trail disruption, verify trail identity/state and authorization before StartLogging, then verify delivery; preventive policies should restrict stopping/deleting trail in members. For EC2 retirement, assess supported stop/start or replacement, downtime and storage; do not assume reboot moves underlying host. For threat blocks ensure Network Firewall actually sees routed traffic; validate indicator and expiration/rollback, no automatic broad firewall edits. For new resource tagging derive documented actor/session context from CloudTrail, preserve owner labels and protect tag changes.
6–7. Notify responders with operation ID, affected resource, actual status and owner. SNS subscription confirmation and DLQ are distinct from execution proof. Preserve approved records in encrypted S3 with narrow access and retention; log denied/failed recovery and manual handoff.

Example rule fragment for a sandbox trail interruption detector (filter further by exact expected account/trail after inspecting actual event):

    {
      "source": ["aws.cloudtrail"],
      "detail-type": ["AWS API Call via CloudTrail"],
      "detail": {
        "eventSource": ["cloudtrail.amazonaws.com"],
        "eventName": ["StopLogging"]
      }
    }

This matches events; it neither grants StartLogging nor deploys or authorizes remediation. Test a synthetic event with EventBridge TestEventPattern locally or via a vetted sandbox role; use a sandbox workflow dry-run without changing logging. Test duplicate, wrong source/account, missing affected entity, timeout, denied assume-role, manual approval rejection, and successful mock verification. In actual sandbox collect correlated state before/after and independent verification; do not deliberately disable audit logging in real accounts.

Troubleshooting: no event → actual payload/category/Region and trail configuration; bus target error → sender role and destination policy; duplicate executions → durable dedup and idempotent runbook; stuck SSM → managed-node health, role and service endpoints; missing notifications → SNS confirmation, delivery status and retry/DLQ.

Security: protected audit trail, exact role/resource operations, approval for change, event data minimization, no arbitrary commands from untrusted fields. Cost: events, workflow transitions, logs, Lambda/SSM, storage and network inspection where used. Rollback uses documented known-good state and verifies service health; remove only dedicated sandbox rules/workflow/queues after evidence retention. **Proposed; no live remediation performed.**

References: [EventBridge cross-account](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-cross-account.html), [target roles](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-events-iam-roles.html), [AWS Health events](https://docs.aws.amazon.com/health/latest/ug/aws-health-account-views.html), [AWS CloudTrail with EventBridge](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-service-event-cloudtrail.html), [SSM Automation](https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-automation.html).
