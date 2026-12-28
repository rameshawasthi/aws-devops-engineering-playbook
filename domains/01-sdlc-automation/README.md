# Domain 1: SDLC Automation

Exam weight: 22%. [Official objectives](https://docs.aws.amazon.com/aws-certification/latest/devops-engineer-professional-02/devops-engineer-professional-02-domain1.html).

## Engineering scope

CI/CD pipelines; automated testing; artifact management; deployment strategies.

Project: Secure delivery pipeline.

## Tutorials and first lab

1. [CI/CD engineering](01-cicd-engineering.md)
2. [Git and source control](02-source-control.md)
3. [CodeBuild and logging](03-codebuild.md)
4. [Artifact management and secure supply chain](04-artifact-management.md)
5. [CodePipeline orchestration](05-codepipeline.md) — [tool selection and distributed Jenkins](05-codepipeline.md#selecting-the-cicd-control-plane)
6. [Code quality and CodeGuru](06-code-quality.md)
7. [EC2 Image Builder](07-image-builder.md)
8. [CodeBuild + CloudWatch lab](labs/01-codebuild-cloudwatch.md)

[Delivery platform](../../projects/01-cicd-delivery-platform/README.md)

## Applied engineering notes

- [Release engineering patterns](08-release-engineering-patterns.md) — deployment hooks, traffic routing, feature release, rollback and practical validation.

## Enterprise application scenarios

- [E01 — Secure release evidence factory](../../projects/enterprise-reference-architectures/01-release-evidence-factory.md)
- [E02 — Regional progressive release](../../projects/enterprise-reference-architectures/02-progressive-release.md)
