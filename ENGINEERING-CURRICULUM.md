# Engineering capability curriculum

**Purpose:** Develop independent AWS delivery and operations skills, aligned with DOP-C02 and extended by modern platform engineering. This is an original project roadmap, not a transcription of any training syllabus. Topics below are planned capabilities, not claims of study completion or deployed experience.

## Capability map

| Domain | Engineering capabilities | Demonstration |
|---|---|---|
| 1 — SDLC Automation (22%) | Reviewed Git workflows; automated build and tests; dependency repositories; artifact integrity and encryption; deployment orchestration; EC2, ECS and Lambda release strategies; immutable AMIs; configuration and secret injection | Trace a commit through a tested release and prove a failure blocks deployment |
| 2 — Configuration Management and IaC (17%) | CloudFormation lifecycle, change sets, nested stacks, StackSets, drift and deletion safeguards; SAM/CDK/Terraform; container build and runtime definitions; AppConfig, Service Catalog and account baselines; reusable platform templates | Provision, update and remove a reproducible test environment; review changes before execution |
| 3 — Resilient Cloud Solutions (15%) | Multi-AZ load balancing and scaling; RDS/Aurora endpoints and failover; DocumentDB topology; backups and restore; private connectivity; regional disaster recovery; resilience assessment | Measure recovery and verify data correctness after controlled failure |
| 4 — Monitoring and Logging (15%) | CloudWatch metrics, alarms and logs; CloudTrail audit; API and container telemetry; OpenTelemetry tracing; stream processing, Firehose and S3 archive; OpenSearch analysis; analytics alternatives; retention and cost control | Produce a dashboard, correlate a known fault and verify an alarm |
| 5 — Incident and Event Response (14%) | EventBridge and AWS Health; SQS/SNS and Lambda; Systems Manager documents, Run Command and Automation; OpsCenter where available; safe remediation, retry, DLQ and root-cause analysis | Detect synthetic fault, route notification, execute authorized recovery and record a postmortem |
| 6 — Security and Compliance (17%) | IAM/STS, Identity Center and ABAC; Organizations/SCPs; KMS, Secrets Manager and Parameter Store; Config, GuardDuty, Inspector, Firewall Manager, Network Firewall and patching; secure artifacts and supply chain | Prove scoped access, denied unauthorized operations, findings and controlled remediation |

These are engineering-oriented groupings. Services often support multiple domains: ALB and Auto Scaling primarily support availability but also participate in release and incident workflows; Organizations and SCPs support governance; Systems Manager spans configuration, response and security. Use the official exam task statements as the scope authority.

## Engineering sequence

```mermaid
flowchart LR
  G[Version-controlled source] --> B[Repeatable build and verification]
  B --> A[Protected release artifact]
  A --> I[Infrastructure as code]
  I --> R[Controlled application release]
  R --> O[Telemetry and service health]
  O --> F[Incident triage and recovery]
  S[Identity, security and cost guardrails] -. Apply throughout .-> G
  S -. Apply throughout .-> I
  S -. Apply throughout .-> F
  F --> L[Evidence and improvement]
  L --> G
```

### Active sprint: secure application delivery
1. Reproduce the existing local test and packaging checks.
2. Execute the approved build-and-logging sandbox exercise; verify success, failure, logs and checksum.
3. Evaluate dependency and artifact controls: distinguish a package repository, an image registry and a pipeline artifact store.
4. Connect reviewed source to the pipeline, then add staging and deployment validation.
5. Start with Lambda version/alias deployment; add separate EC2 and ECS exercises after prerequisite infrastructure and cost review. Contrast CodeDeploy and ECS-native deployment hooks rather than mixing their contracts.
6. Compare managed AWS tooling with GitHub Actions and Jenkins; add Systems Manager and secret retrieval using least privilege.

Existing references: [Domain 1 index](domains/01-sdlc-automation/README.md), [release patterns](domains/01-sdlc-automation/08-release-engineering-patterns.md), [first lab](domains/01-sdlc-automation/labs/01-codebuild-cloudwatch.md), [delivery platform](projects/01-cicd-delivery-platform/README.md). Extend these rather than duplicate tutorials.

### Integrated follow-on projects
- Infrastructure: reviewed reusable stacks, safe previews, configuration and a container deployment.
- Resilience: load balancing, health-driven replacement, database failover and restore.
- Observability: correlated logs, metrics, traces, alarms and durable evidence.
- Incident response: event routing, bounded remediation and recovery exercises.
- Governance: scoped access, encryption, compliance findings and patch controls.
- Capstone: delivery of a fictional order service through ECS and, when appropriate, EKS; Terraform, Kubernetes, GitHub Actions, Prometheus/Grafana and SRE practices are supplementary professional skills.

## Service lifecycle decisions — reviewed 2026-12-11
- AWS Proton support ended on October 7, 2026. Learn the platform-template concept historically; use versioned IaC modules and pipeline templates for new work. [Migration guide](https://docs.aws.amazon.com/proton/latest/userguide/proton-end-of-support.html).
- X-Ray SDKs and daemon entered maintenance mode on February 25, 2026. Prefer OpenTelemetry/ADOT for new instrumentation; X-Ray remains a trace backend. [Support timeline](https://docs.aws.amazon.com/xray/latest/devguide/xray-sdk-daemon-timeline.html).
- Assess App2Container language-specific availability before attempting an exercise; use ordinary Docker build and modern migration workflows when appropriate. [App2Container overview](https://docs.aws.amazon.com/app2container/latest/UserGuide/what-is-a2c.html).
- Follow current CodeDeploy compute-platform and AppSpec requirements; ECS-native blue/green has different hooks. [CodeDeploy](https://docs.aws.amazon.com/codedeploy/latest/userguide/welcome.html) and [ECS migration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/migrate-codedeploy-to-ecs-bluegreen.html).

## Tutorial and evidence contract
For each concept, identify business need, component responsibilities, alternatives, an original architecture, scoped implementation, expected results, observed results, failure diagnosis, security/cost and cleanup. Review existing notes first; add new information to the appropriate canonical document. Cross-link related domains instead of duplicating whole tutorials. Prefer original SVG artwork and retain Mermaid source where useful. Never treat viewing a demonstration as execution.

Private inputs may identify gaps and topics only. Never publish source training sequence, lesson titles copied as a curriculum, question wording, answer choices, answer keys, screenshots, diagrams, branding or private performance statistics. Use independently constructed fictional requirements and official vendor documentation. If a source may contain unauthorized exam content, do not reproduce or distribute it; create original scenarios instead.

## Official scope
[AWS DOP-C02 exam guide](https://docs.aws.amazon.com/aws-certification/latest/devops-engineer-professional-02/devops-engineer-professional-02.html) and [in-scope services](https://docs.aws.amazon.com/aws-certification/latest/devops-engineer-professional-02/dop-02-in-scope-services.html). The guide is not a comprehensive list of questions. This map is planned, not a guarantee of exam coverage.

## Enterprise application and lifecycle checkpoint — 2026-12-28

Use the [enterprise reference portfolio](projects/enterprise-reference-architectures/README.md) to apply the existing curriculum to fictional business operations. New designs prefer supported services and verify enablement by account and Region before implementation.

- AWS CodeCommit reopened to new customers in November 2025; selection still depends on organizational source-control, integration and governance requirements. [AWS announcement](https://docs.aws.amazon.com/codecommit/latest/userguide/history.html).
- Amazon Lookout for Metrics reached end of support on October 10, 2025; prefer supported monitoring and analysis approaches rather than creating a new dependency. [AWS announcement](https://aws.amazon.com/blogs/machine-learning/transitioning-off-amazon-lookout-for-metrics/).
- Amazon Timestream for LiveAnalytics closed to new customers on June 20, 2025; evaluate CloudWatch, managed Prometheus or a supported time-series database according to access, data model and retention. [AWS documentation](https://docs.aws.amazon.com/timestream/latest/developerguide/AmazonTimestreamForLiveAnalytics-availability-change.html).
