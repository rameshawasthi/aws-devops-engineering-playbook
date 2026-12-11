# Project status

Updated: 2026-12-11 (JST). Active sprint: 01 — SDLC Automation and CI/CD Engineering.

| Workstream | Status | Evidence / next step |
|---|---|---|
| Repository scaffolding | Prepared for review | Import through dedicated feature branch |
| GitHub integration | Verified | Repository read/write access restored; empty repository bootstrapped |
| Original tutorials | Draft | Review domain 1 documents |
| Local application | Implemented in starter | [Validation](projects/01-cicd-delivery-platform/validation.md) |
| CodeBuild + CloudWatch | Not executed | First cloud lab, owner approval required |
| CodePipeline and deployment | Design only | Implement incrementally after build validation |
| AWS resources | Not deployed | No cloud cost incurred by starter generation |
| PR and merge | Pending review | Owner review and explicit merge approval mandatory |

## Risks and decisions

- The repository was verified empty with default branch main; a minimal README bootstrap commit enables the feature-branch PR workflow. Do not overwrite existing work.
- Choose Python standard library to minimize setup and dependency risk. Proposed first target is Lambda, with EC2/ECS/EKS alternatives later.
- Tokyo (`ap-northeast-1`) is a proposed sandbox region; confirm service availability, quotas and pricing before provisioning.
- Avoid automatic deployments, broad IAM roles, public artifacts and untrusted PR execution with credentials.
- Source documents are private, unofficial reference material, never commit them or reuse exam questions.
- No license chosen, pending owner decision. No branch protection or Actions settings changed.
