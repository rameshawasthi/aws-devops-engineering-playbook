# Engineering roadmap

Baseline: 2026-12-11 (JST). Sequence is milestone-driven, not a promised certification date. Each sprint requires a reviewed design, working sandbox implementation, failure/recovery evidence, cost and cleanup notes, and an approved PR.

| Sprint | Domain | Deliverable | Exit criteria | State |
|---|---|---|---|---|
| 01 | SDLC Automation (22%) | Secure delivery pipeline | Successful and failed builds; artifact checksum; reviewed release and rollback plan | Active |
| 02 | Configuration Management and IaC (17%) | Reusable infrastructure platform | Repeatable stack provisioning; change preview; drift investigation; teardown | Planned |
| 03 | Resilient Cloud Solutions (15%) | Resilience and recovery platform | Failure injection, measured recovery, backup restore evidence | Planned |
| 04 | Monitoring and Logging (15%) | Observability platform | Metrics and logs, tested alarm, retention policy | Planned |
| 05 | Incident and Event Response (14%) | Event-driven remediation platform | Test event, notification, safe remediation and rollback | Planned |
| 06 | Security and Compliance (17%) | Secure cloud delivery platform | Least-privilege tests, encryption, audit evidence and security gates | Planned |
| 07 | Integrated capstone (supplementary) | Containerized delivery platform | CI/CD + IaC + observability + recovery + security; ECS then EKS when budget allows | Planned |

## Capability map

See [Engineering capability curriculum](ENGINEERING-CURRICULUM.md) for cross-domain skills, planned evidence and service lifecycle decisions.

## Supplementary engineering track

Git and GitHub Actions; Linux and networking; Python and Bash; Terraform and CDK; Jenkins; Docker, ECS, EKS and Kubernetes; Prometheus and Grafana; SRE and DevSecOps. Prioritize skills that support the active project; not all are explicit exam objectives.

## Sprint 01 milestones

| ID | Deliverable | State |
|---|---|---|
| S01-01 | Repository governance and domain indexes | Published |
| S01-02 | Original SDLC, source control, build, package and image tutorials | Published |
| S01-03 | Local health handler, tests, packaged ZIP and SHA-256 verification | Local validation recorded separately |
| S01-04 | CodeBuild success/failure and CloudWatch Logs lab | Foundational build success evidenced; original exercise and remaining checks pending |
| S01-05 | CodeArtifact dependency policy and package experiment | Planned |
| S01-06 | GitHub connection and CodePipeline source/build integration | Planned |
| S01-07 | Lambda test environment, smoke tests, approval, version/alias and rollback | Planned |
| S01-08 | Image Builder and alternative EC2/ECS release patterns | Planned |

[Domain 1 objectives](https://docs.aws.amazon.com/aws-certification/latest/devops-engineer-professional-02/devops-engineer-professional-02-domain1.html)

## Current sprint acceptance refinement — 2026-12-13

Before release integration, verify trusted artifact identity, negative build outcome, private storage and scoped access. See [supply chain design](domains/01-sdlc-automation/04-artifact-management.md). Regional, container, multi-account and governance exercises remain separately planned; no new cloud execution.

## Release validation refinement — 2026-12-14

Use the [progressive delivery design](domains/01-sdlc-automation/08-release-engineering-patterns.md#progressive-delivery-choosing-the-release-control-point) to refine S01-07/08: artifact identity, candidate readiness, minimum telemetry volume, stop/hold decisions, compatible data changes and verified rollback. The offline exercise is not a deployed controller; keep the independent CodeBuild lab first.

## Orchestration selection refinement — 2026-12-18

For S01-06, keep AWS-native source/build integration as the primary implementation path. [Compare orchestration alternatives](domains/01-sdlc-automation/05-codepipeline.md#selecting-the-cicd-control-plane); the optional Jenkins sandbox comparison is supplementary. Acceptance: same reviewed commit across agents, parallel independent checks, fail-closed packaging, archived checksum and no deployment. Jenkins/AWS execution awaits authorization; do not delay the first CodeBuild lab to provision a controller.

## Enterprise application track — 2026-12-28

The [enterprise reference portfolio](projects/enterprise-reference-architectures/README.md) adds E01–E08 as distinct acceptance scenarios within existing sprints. E01/E02 extend Sprint 01; E04 supports Sprint 02; E05/E06 support Sprint 03; E07 supports Sprint 04; E08 supports Sprint 05; E03 supports Sprint 06. Use the first existing CodeBuild lab before enabling release automation; test the E06 batch contract offline and retain synthetic data only. No new AWS account, region, organization policy or external repository is required for the review.
