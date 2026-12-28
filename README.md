# AWS DevOps Engineering Playbook

**Maintainer:** Ramesh Awasthi | Infrastructure & Cloud Engineer  
**Scope:** AWS DevOps Professional (DOP-C02) and demonstrable cloud engineering skills.

An independently authored engineering portfolio for designing, implementing, validating and operating cloud delivery systems. This is a learning sandbox, not a claim of production deployment or certification.

## Start here

- [Engineering capability curriculum](ENGINEERING-CURRICULUM.md) — original domain map, practical outcomes and current service lifecycle guidance.
- [Engineering roadmap](ROADMAP.md) — sequenced projects and exit criteria.
- [Learning progress](LEARNING-PROGRESS.md) — public engineering evidence, not private training history.
- [Project status](PROJECT-STATUS.md) — delivery state, risks, validation and next actions.
- [Contributor and agent rules](AGENTS.md) | [Security](SECURITY.md) | [Changelog](CHANGELOG.md)
- [Sprint 01](projects/01-cicd-delivery-platform/README.md) | [First CodeBuild lab](domains/01-sdlc-automation/labs/01-codebuild-cloudwatch.md)

- [Protected release supply chain](domains/01-sdlc-automation/04-artifact-management.md#protected-supply-chain-delivery-boundary-and-release-evidence) — design and validation guide.

- [Progressive delivery and rollback engineering](domains/01-sdlc-automation/08-release-engineering-patterns.md#progressive-delivery-choosing-the-release-control-point) — strategy decisions, original architecture and offline release gate.

- [CI/CD control plane selection: CodePipeline and Jenkins](domains/01-sdlc-automation/05-codepipeline.md#selecting-the-cicd-control-plane) — custom actions, parallel quality gates and hybrid monitoring delivery; optional reviewed Jenkins example.

- [Enterprise reference architecture portfolio](projects/enterprise-reference-architectures/README.md) — eight proposed business scenarios with official AWS icon diagrams, implementation plans and failure tests.

## Exam-aligned curriculum

| Domain | Exam weight | Navigation |
|---|---:|---|
| 1. SDLC Automation | 22% | [Learning index](domains/01-sdlc-automation/README.md) |
| 2. Configuration Management and IaC | 17% | [Learning index](domains/02-configuration-management-iac/README.md) |
| 3. Resilient Cloud Solutions | 15% | [Learning index](domains/03-resilient-cloud-solutions/README.md) |
| 4. Monitoring and Logging | 15% | [Learning index](domains/04-monitoring-and-logging/README.md) |
| 5. Incident and Event Response | 14% | [Learning index](domains/05-incident-and-event-response/README.md) |
| 6. Security and Compliance | 17% | [Learning index](domains/06-security-and-compliance/README.md) |

## Engineering workflow

```mermaid
flowchart LR
  A[Study a concept] --> B[Author original tutorial]
  B --> C[Implement in sandbox]
  C --> D[Validate and document evidence]
  D --> E[Pull request review]
  E --> F[Owner-approved merge]
  D --> G[Investigate failure]
  G --> C
```

## Local quick start

Requires Python 3.10+; no third-party dependencies or AWS credentials.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/package.py
python3 scripts/verify_artifact.py
```

See [validation evidence](projects/01-cicd-delivery-platform/validation.md). No AWS resources are created by these commands. The AWS build specification is a starter, not an already-running cloud pipeline.

## Supplementary learning

[Fundamentals](fundamentals/README.md) · [Containers](containers/README.md) · [Architecture](architecture/README.md) · [Troubleshooting](troubleshooting/README.md) · [Interview preparation](interview-preparation/README.md) · [Engineering journal](learning-journal/README.md)

## Official references

- [AWS DOP-C02 exam guide](https://docs.aws.amazon.com/aws-certification/latest/devops-engineer-professional-02.html)
- [AWS Well-Architected Framework](https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html)

Original examples and documentation only. A repository-wide license is intentionally not selected; the owner must approve one before granting reuse rights.
