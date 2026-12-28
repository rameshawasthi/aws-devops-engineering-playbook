# Project status

Updated: 2026-12-28 JST. Active sprint: 01 — SDLC Automation and CI/CD Engineering.

| Workstream | Status | Evidence / next step |
|---|---|---|
| Repository scaffolding and starter tutorials | Published | PR #1 merged; main commit 4611c61 |
| GitHub integration | Verified | Read/write access; review workflow enabled |
| Six applied domain notes | Published | PR #2 merged at e54ab10 |
| Original SVG and visual standard | Published | PR #3 merged at 2de9325 |
| Capability curriculum | Published (PR #4) | [Engineering curriculum](ENGINEERING-CURRICULUM.md) |
| Secure supply chain extension | Published design (PR #7 and #8) | [Artifact design](domains/01-sdlc-automation/04-artifact-management.md) |
| Progressive delivery extension | Published (PR #9) | [Release engineering](domains/01-sdlc-automation/08-release-engineering-patterns.md); local synthetic tests passed, AWS pending |
| CI/CD control plane selection | Published (PR #10, main 51da920) | [CodePipeline/Jenkins comparison](domains/01-sdlc-automation/05-codepipeline.md#selecting-the-cicd-control-plane); Jenkins runtime pending |
| Local application | Starter implemented | [Prior local validation](projects/01-cicd-delivery-platform/validation.md); user-run evidence pending |
| Foundational CodeBuild execution | Successful build evidenced | [Sanitized evidence](learning-journal/2026-12-11-build-validation.md) |
| Repository-specific CodeBuild + CloudWatch | Not executed | [First cloud lab](domains/01-sdlc-automation/labs/01-codebuild-cloudwatch.md), owner approval required |
| CodePipeline and deployment | Design only | Add secure artifact access, source triggers and release validation incrementally |
| IaC, resilience, monitoring, response, governance | Design notes | See domain indexes; implementation remains planned |
| Enterprise reference architectures | Proposed designs; local batch-contract example | [Eight scenarios](projects/enterprise-reference-architectures/README.md); owner review, AWS implementation and validation pending |
| AWS resources | No resources deployed by assistant | User-run sandbox cleanup/cost unconfirmed |

## Decisions and risks

- Preserve the seven published foundation tutorials; new notes extend them rather than replace them.
- The initial deployment target remains a Python Lambda-compatible sample. ECS, EC2 and regional release variants are future exercises.
- Tokyo is the proposed sandbox region; confirm account, quotas, pricing and permissions before provisioning.
- New diagrams and examples are illustrative. The control-plane SVG was rendered and inspected; no AWS or Jenkins installation, IAM policy validation, Mermaid rendering or cloud smoke-test result is asserted.
- Explicit approval required for merges, resource provisioning, destructive actions and account-level configuration.
- Keep third-party study resources and private learning history out of the public repository. No license, branch protection or Actions settings changed.
