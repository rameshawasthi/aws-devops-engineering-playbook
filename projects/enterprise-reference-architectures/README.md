# Enterprise reference architecture portfolio

**Status:** eight independently authored, proposed reference projects. No cloud deployment or customer implementation is claimed. The existing delivery platform and six domain guides remain canonical; these case studies turn their foundations into distinct business requirements, designs, staged implementation and acceptance criteria.

| ID | Enterprise problem (fictional) | Primary domain | Case study |
|---|---|---|---|
| E01 | Control software supply across private application accounts | SDLC / Security | [Secure release evidence factory](01-release-evidence-factory.md) |
| E02 | Update a dispatch API and legacy application without uncontrolled exposure | SDLC / Resilience | [Progressive release](02-progressive-release.md) |
| E03 | Govern onboarding and security control across business units | Security / IaC | [Delegated governance](03-delegated-governance.md) |
| E04 | Standardize images, configuration and patch levels across cloud and data center | IaC / Security | [Hybrid fleet lifecycle](04-hybrid-fleet.md) |
| E05 | Recover regional service and maintain worker availability | Resilience | [Regional recovery](05-regional-recovery.md) |
| E06 | Process warehouse events without losing or double-applying mutations | Resilience / Incident | [Durable business events](06-durable-events.md) |
| E07 | Receive timely alerts and retain searchable forensic evidence | Monitoring | [Hybrid observability](07-hybrid-observability.md) |
| E08 | Coordinate safe recovery and maintenance across accounts | Incident / Security | [Event-driven operations](08-event-operations.md) |

## Engineering delivery order

1. Complete the [existing first CodeBuild lab](../../domains/01-sdlc-automation/labs/01-codebuild-cloudwatch.md) and its failure, logs, checksum and cleanup criteria. E01 then E02 extend the same project, not a competing application.
2. E04 follows the IaC foundation. E03 needs separately approved organization/account access; start with sandbox policy tests rather than production governance.
3. E06 local contract and E07 synthetic logs can be exercised without AWS charges; cloud versions need budget approval. E08 depends on verified telemetry and role boundaries.
4. E05 builds on the resilience foundation and E02 evidence. Regional failover is later because it is costly and stateful. EKS/Spot variants follow container basics.
5. Integrate selected cases into the capstone only once each acceptance gate has measured evidence.

Original layouts use official AWS icon artwork; see [provenance](../../architecture/README.md). The numbered flows align with each diagram. Variants are deliberately described outside the main topology to avoid conflating different services or deployment mechanisms. No training material or actual company infrastructure is included.
