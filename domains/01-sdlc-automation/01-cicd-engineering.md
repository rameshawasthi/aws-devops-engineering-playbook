# CI/CD engineering: from commit to release

## Why it exists

A fictional order-tracking team releases fixes manually. Different engineers build different packages, defects reach customers and rollback depends on memory. A pipeline makes release steps repeatable and creates an audit trail.

Continuous integration (CI) builds and tests frequent code changes. Continuous delivery keeps a tested release ready for deployment, commonly with a production approval. Continuous deployment automatically releases passing changes to production. The latter requires strong automated checks, observability and recovery.

```mermaid
flowchart LR
  G[Git change] --> T[Build and unit tests]
  T --> Q{Checks pass?}
  Q -- No --> F[Stop and report]
  Q -- Yes --> A[Versioned artifact]
  A --> S[Staging and smoke test]
  S --> P{Approval}
  P -- Reject --> F
  P -- Approve --> R[Release same artifact]
  R --> M[Monitor health]
  M -- Unhealthy --> B[Rollback to previous version]
```

## Separation of responsibilities

| Component | Responsibility |
|---|---|
| GitHub | Source history and reviewed changes |
| CodeBuild | Execute tests and produce build output |
| CodeArtifact | Store and resolve versioned dependency packages |
| S3 | Hold pipeline artifacts, such as ZIPs |
| CodePipeline | Coordinate stages and approvals |
| CodeDeploy | Manage supported deployment strategies |
| CloudWatch | Build logs and release health |

Build once, promote the same immutable artifact. Record source commit, checksum, test result and approved version. Rebuilding for production risks different dependencies or build output. A checksum detects corruption, not malicious substitution; use trusted storage, restricted writes and later signing.

## Practical start

Run `python3 -m unittest discover -s tests -v`, then `python3 scripts/package.py` and `python3 scripts/verify_artifact.py` from the repository root. No cloud deployment occurs. A failing test must stop the build before packaging. The first AWS lab exercises this gate.

## Trade-offs and interview scenario

AWS managed services reduce worker maintenance but couple orchestration to AWS. GitHub Actions integrates with GitHub and can use short-lived OIDC credentials; Jenkins allows customization but requires controller/worker maintenance. For a regulated team needing production approval, select continuous delivery with an independent approver, artifact integrity checks and rollback evidence. Avoid treating manual approval as a substitute for automated testing.

## References

- [DOP-C02 domain 1](https://docs.aws.amazon.com/aws-certification/latest/devops-engineer-professional-02/devops-engineer-professional-02-domain1.html)
- [CodePipeline concepts](https://docs.aws.amazon.com/codepipeline/latest/userguide/concepts-how-it-works.html)
- [CodeDeploy strategies](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-configurations.html)
