# AWS CodeBuild: repeatable builds and logs

CodeBuild provides managed build execution; a build project defines source, environment, service role, build commands, artifacts and logging. A `buildspec.yml` file describes execution. It does not itself orchestrate a release or host a running application.

```mermaid
flowchart LR
  S[Git source] --> B[CodeBuild environment]
  R[IAM service role] --> B
  B --> T[Unit test exit status]
  T -- Success --> Z[ZIP and SHA-256]
  Z --> A[Private S3 artifact]
  B --> L[CloudWatch Logs]
  T -- Failure --> F[Failed build]
```

Build phases can install tools, prepare the environment, run build/test commands and perform post-build work. This repository runs tests, packages and verifies the ZIP in the `build` phase using fail-fast shell commands. A failing test prevents new packaging. The AWS runtime/image must support Python 3.12 for the supplied buildspec; select a compatible managed Linux image, rather than assuming every image supports it.

```yaml
version: 0.2
phases:
  install:
    runtime-versions:
      python: 3.12
  build:
    commands:
      - python3 -m unittest discover -s tests -v && python3 scripts/package.py && python3 scripts/verify_artifact.py
artifacts:
  base-directory: dist
  files:
    - service.zip
    - service.zip.sha256
```

Use a dedicated role. For a precreated CloudWatch log group, permit creation of streams and publication of log events only to that group's streams. Add S3 access only for the designated artifact bucket/prefix; allow only the specific GitHub connection permissions if using it. Never give the build role blanket administrator privileges. Build logs can reveal secrets; do not echo tokens.

| Symptom | Investigation |
|---|---|
| Source download failure | Connection state, repository grant, branch/revision, IAM |
| Test failure | First failing assertion and exit status in logs |
| No CloudWatch log | Logging enabled, region, role and group/stream permissions |
| Artifact upload failure | S3 bucket/prefix policy, KMS policy if used, output path |

Costs: build compute duration/type, log ingestion and retention, S3 storage/requests and optional KMS. Use the smallest suitable on-demand image/compute, a short timeout, no webhook for the initial lab, and cleanup. See [pricing](https://aws.amazon.com/codebuild/pricing/).

Follow [lab 01](labs/01-codebuild-cloudwatch.md). References: [Buildspec](https://docs.aws.amazon.com/codebuild/latest/userguide/build-spec-ref.html), [Service roles](https://docs.aws.amazon.com/codebuild/latest/userguide/setting-up-service-role.html), [Monitoring](https://docs.aws.amazon.com/codebuild/latest/userguide/monitoring-builds.html).
