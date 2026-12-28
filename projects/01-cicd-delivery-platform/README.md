# Project 01 — Secure CI/CD Delivery Platform

Status: local prototype prepared; AWS architecture proposed. A separate user-run foundational build succeeded; this project's AWS execution remains pending. Fictional business: a retail order-tracking team needs auditable, repeatable releases and controlled rollback. The sample health endpoint is intentionally small so the project focuses on delivery engineering rather than application complexity.

## Target architecture (planned)

```mermaid
flowchart TD
  D[Developer] --> G[GitHub PR and review]
  G --> C[AWS CodeConnections]
  C --> P[CodePipeline]
  P --> B[CodeBuild: test and package]
  A[CodeArtifact - later dependencies] -.-> B
  B --> S[Private S3 artifact store]
  B --> L[CloudWatch build logs]
  S --> T[Staging Lambda version]
  P --> T
  T --> V[Smoke test]
  V --> Q{Manual release approval}
  Q -- Approved --> R[Production-like Lambda alias and CodeDeploy]
  Q -- Rejected --> X[Stop]
  R --> M[CloudWatch health alarms]
  M -- Breach --> K[Rollback to previous version]
  M -. later .-> E[EventBridge and SNS notification]
```

The diagram expresses a future design, not provisioned infrastructure. CodeDeploy with Lambda shifts alias traffic between versions; staging and production-like environments must have separate functions/roles or accounts. Use SAM/CloudFormation for deployment IaC in a later iteration. Source/build stage configuration, roles, artifact storage, deployment packaging, traffic alarms and smoke tests remain to be implemented and validated in AWS.

## Requirements

- Source change reviewed, traceable to immutable commit; tests prevent release on failure.
- Package once; store ZIP + SHA-256 in a protected artifact store, then promote the same code artifact. Track environment-specific configuration separately.
- Staging health check before authorized promotion. Production-like alias supports rollback. Record timestamps and measured results, not invented SLOs.
- Least-privilege roles, private artifacts, encryption, retention, no credentials in source/logs. Use a sandbox and approval before AWS spend.

## Iterations

| Increment | Scope | Acceptance | State |
|---|---|---|---|
| 0 | Python handler, tests, reproducible ZIP | Local tests and checksum | See validation |
| 1 | CodeBuild and CloudWatch Logs | Success/failure + log evidence | Foundational build success observed; original project pending |
| 2 | CodeArtifact | Controlled dependency and denied access tests | Planned |
| 3 | CodePipeline source/build | Trace commit to artifact, failed test blocks progression | Planned |
| 4 | SAM/CloudFormation and Lambda staging | Smoke test against test function, same artifact promotion | Planned |
| 5 | Approval, CodeDeploy canary, alarms | Verify rejection and automatic or manual rollback | Planned |
| 6 | EC2 Image Builder; EC2/ECS alternatives | Compare AMI/container release lifecycle | Planned |
| 7 | IaC, resilience, observability, event response, security | Extend across remaining domains | Planned |

## Architecture decisions

Choose a dependency-free Python Lambda-compatible handler for low setup overhead. A container path is valuable later but adds registry/runtime and networking costs. CodePipeline and CodeBuild teach AWS-native exam workflows; GitHub Actions and Jenkins are separate comparison exercises. The pipeline uses an AWS GitHub connection, not credentials stored in the repository. S3 holds release ZIPs; CodeArtifact is for library packages; ECR is for container images.

## Recovery and operations

Before release retain a known-good version and record the artifact checksum. Test a rejected approval and a harmless staging failure. Later configure CodeDeploy alarms and automatic rollback; confirm the alias returns to the previous version and smoke tests succeed. Do not claim a measured RTO/RPO until a recovery exercise is executed. For stateful systems, schema migrations require separate backwards-compatible recovery planning.

## Cost and cleanup

Review CodeBuild compute, S3 storage/requests, CodePipeline executions/actions, CloudWatch logs/alarms, Lambda requests/duration, CodeArtifact, KMS and later container/image costs. Prefer manual execution, limited log retention, and avoid persistent EC2/ALB/EKS in first increments. Delete only dedicated resources after validation, following each lab's cleanup. No deployment is authorized by this document.

[First lab](../../domains/01-sdlc-automation/labs/01-codebuild-cloudwatch.md) · [Local validation](validation.md) · [AWS CodeDeploy deployment configurations](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-configurations.html)

## Applied engineering extension backlog — 2026-12-11

These notes extend the delivery platform without expanding the first lab's cost or scope. All implementation and cloud validation below remain pending.

| Sequence | Capability | Acceptance criterion | Design note |
|---|---|---|---|
| 1 | CodeBuild and protected artifacts | Signed role access; successful and intentionally failed builds; verified checksum and logs | [Governance](../../domains/06-security-and-compliance/01-multi-account-governance-patterns.md) |
| 2 | Source integration and Lambda canary | Trace commit to artifact; failed health check restores known-good version | [Release engineering](../../domains/01-sdlc-automation/08-release-engineering-patterns.md) |
| 3 | Reusable infrastructure | Review change set; safe deletion and no unmanaged resources | [Infrastructure lifecycle](../../domains/02-configuration-management-iac/01-infrastructure-lifecycle-patterns.md) |
| 4 | Release health and resilience | Measure baseline latency and demonstrate controlled recovery | [Recovery](../../domains/03-resilient-cloud-solutions/01-failure-recovery-patterns.md) |
| 5 | Observability | Synthetic structured logs yield correct metrics and retained evidence | [Observability](../../domains/04-monitoring-and-logging/01-observability-patterns.md) |
| 6 | Event response | Synthetic failure routes to alert; approved remediation is idempotent | [Incident response](../../domains/05-incident-and-event-response/01-event-driven-remediation.md) |
| 7 | Cross-account and regional expansion | Least privilege, encrypted artifacts and separately tested recovery | [Governance](../../domains/06-security-and-compliance/01-multi-account-governance-patterns.md) |

ECS green validation, EC2 deployment hooks, Aurora, AFT, File Gateway and organization-level security remain separate later exercises; do not create their resources merely to complete the first sprint.


## Foundational build checkpoint

[Sanitized evidence](../../learning-journal/2026-12-11-build-validation.md) records transferable user-run build skills. The actual sandbox used Java and S3 source; our independent Python/GitHub implementation still requires its own cloud validation. Do not promote the original project's milestone to complete until its acceptance criteria pass.

## Protected release acceptance extension — 2026-12-13

See [protected supply chain](../../domains/01-sdlc-automation/04-artifact-management.md#protected-supply-chain-delivery-boundary-and-release-evidence). Before advancing to deployment, capture reviewed revision, build status, exact object version and trusted checksum; test a failed build and denied access. After LAB-S01-01, implement a protected release manifest that binds approval to the exact artifact version and trusted hash, then execute authorized negative permission and integrity tests. Later container release requires image digest, scan policy and retention of known-good images. Parallel checks must converge before approval. Cross-account action roles, VPC endpoints/NAT, regional recovery and organization controls are separate future increments. No cloud deployment or new test result asserted.

## Progressive delivery acceptance — 2026-12-14

[Release design](../../domains/01-sdlc-automation/08-release-engineering-patterns.md#progressive-delivery-choosing-the-release-control-point) · [Offline decision exercise](examples/release_gate.py). Run the example directly with Python from the repository root. Six assistant-run synthetic test methods passed. This is intentionally not connected to the existing application, buildspec or deployment workflow. For the future Lambda release require sufficient per-version health evidence, a deliberate failed check, proof of alias restoration and separate approval. For later ECS delivery compare native and CodeDeploy controllers, retain the previous revision through its rollback period, and test restricted test access and schema coexistence. No new AWS implementation asserted.

## Orchestration alternatives — 2026-12-18

[Decision guide](../../domains/01-sdlc-automation/05-codepipeline.md#selecting-the-cicd-control-plane) · [Optional Jenkinsfile](examples/Jenkinsfile) · [Review evidence](../../learning-journal/2026-12-18-engineering-review.md). Keep CodePipeline + CodeBuild as the first AWS implementation and Jenkins as a separate, optional comparison. The example uses isolated agents, verifies the exact Git revision at each checkout, fans out tests and syntax checks, then packages once and archives the ZIP and SHA-256. Validate a passing run, wrong-revision rejection, a failing test blocking packaging, parallel execution and retained artifact identity in an approved Jenkins sandbox. The hybrid monitoring configuration release is a fictional extension; check schema, data correctness and restoration against authorized non-production sources before any release. No new cloud or Jenkins execution has been observed.

## Enterprise extension (proposed)

Do not create a second delivery-platform implementation. Reuse this repository's application and staged lab; [E01](../enterprise-reference-architectures/01-release-evidence-factory.md) extends private builds and release evidence, [E02](../enterprise-reference-architectures/02-progressive-release.md) extends progressive regional rollout, and [E07](../enterprise-reference-architectures/07-hybrid-observability.md) adds a hybrid monitoring integration scenario. Each still requires measured sandbox acceptance and approval.
