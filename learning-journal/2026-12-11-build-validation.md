# Build execution evidence — 2026-12-11 JST

## Observed outcome

The maintainer supplied console evidence from a user-executed AWS learning sandbox. A Java build with an S3 source archive completed successfully, build logs were visible in CodeBuild, and a JAR was present in the destination S3 bucket. This is hands-on foundational experience, not production experience or execution of this repository's Python application.

| Capability | Observed result |
|---|---|
| Source retrieval and buildspec discovery | Confirmed |
| Managed Linux container and Corretto 11 initialization | Confirmed |
| Build execution | Succeeded |
| CodeBuild log view | Accessible |
| S3 output | JAR object present |
| Direct CloudWatch stream, unit-test report and checksum | Not independently evidenced |
| Failed-build gate, recovery, security settings and cleanup | Pending |

The evidence is based on owner-supplied screenshots, not live account access. Raw screenshots, source code, account identifiers, resource names and training content are not included.

## Transfer to the independent delivery platform

The existing [Python build exercise](../domains/01-sdlc-automation/labs/01-codebuild-cloudwatch.md) remains pending in the intended personal sandbox. It will reproduce the capability with independently authored source, a reviewed Git revision, private artifacts and verified positive/negative outcomes. No new cloud resources were provisioned by this documentation change.

## Engineering lessons

- Separate source, build environment, runtime, build instructions, artifact output and diagnostic logs.
- Overall build success is not proof of individual test execution, artifact integrity, deployment or security compliance.
- A build failure can still be followed by an attempted artifact upload; downstream promotion must check successful build status and provenance.
- Keep artifact storage private. Use a dedicated CodeBuild role, scoped S3 and CloudWatch permissions, and explicit retention.

## Next evidence

Inspect the actual CloudWatch log stream and test summary, confirm cleanup in the learning environment, then reproduce success, failure and recovery against the original project after cost approval.
