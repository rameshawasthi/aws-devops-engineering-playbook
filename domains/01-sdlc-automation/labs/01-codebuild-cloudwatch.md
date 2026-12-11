# LAB-01 — CodeBuild and CloudWatch Logs

Status: **repository-specific exercise not executed on AWS**. A separate user-run sandbox demonstrated foundational build execution; see checkpoint below. Requires owner authorization before creating resources or starting a build. Use a personal sandbox only. Proposed region: Tokyo (`ap-northeast-1`). Verify current regional support, compute prices, account identity and budget. Never share account IDs, role ARNs, tokens or raw logs in public evidence.

## Objectives and prerequisites

Prove a successful build, a failing test gate, CloudWatch log delivery and artifact integrity. Requires repository access, a reviewed source commit, AWS console/CLI access through short-lived credentials and permission to create dedicated resources. First run the local quick start.

## Setup (console)

1. Confirm identity with `aws sts get-caller-identity`; do not publish its output. Select Tokyo in console/CLI.
2. Create a dedicated private S3 artifact bucket with Block Public Access, encryption, versioning and a short lifecycle policy; use a unique bucket name. Create `/aws/codebuild/playbook-s01-build` log group, set retention (e.g. 7 days). Review cost; budget alerts are not caps.
3. Create or select an AWS CodeConnections GitHub App connection authorized only for this repository, using the CodeBuild GitHub App documentation below. Confirm connection is available. This is distinct from the ChatGPT connector.
4. Create CodeBuild project `playbook-s01-build`: GitHub source, exact reviewed branch/commit, compatible managed Linux image supporting Python 3.12, smallest suitable on-demand compute, no privileged mode, no webhook, 10-minute timeout if supported. Use root `buildspec.yml`. Select private S3 artifact bucket/prefix and ZIP packaging, enable CloudWatch Logs to the dedicated group.
5. Use a dedicated service role trusted by CodeBuild. Scope the AWS connection permissions (`codeconnections:GetConnection`, `codeconnections:GetConnectionToken` per official guidance) to the connection ARN, log stream and PutLogEvents access to the specific log group, S3 permissions to the dedicated bucket and prefix, and KMS permissions to the artifact key if using a customer-managed key. Console-generated policy is a starting point; inspect and narrow it before the build. Do not use AdministratorAccess. Precreating the group avoids needing broad CreateLogGroup access.

## Run and inspect (after approval)

```sh
REGION=ap-northeast-1
PROJECT=playbook-s01-build
# Set COMMIT to the reviewed full commit SHA before executing.
: "${COMMIT:?Set COMMIT to the reviewed source commit SHA}"
BUILD_ID=$(aws codebuild start-build --project-name "$PROJECT"   --source-version "$COMMIT" --region "$REGION" --query 'build.id' --output text)
aws codebuild batch-get-builds --ids "$BUILD_ID" --region "$REGION"   --query 'builds[0].{status:buildStatus,revision:resolvedSourceVersion,logs:logs.deepLink,artifact:artifacts.location}'
aws logs tail /aws/codebuild/playbook-s01-build --since 15m --region "$REGION"
```

Poll build details or use console until terminal status. Expected: `SUCCEEDED`, tested commit matches, tests pass, packaging and verification messages appear. Open build log's CloudWatch link and download the outer S3 artifact, extract it, and run `sha256sum -c service.zip.sha256` in the extracted directory (or equivalent Python verification). Confirm `handler.py` is in the inner ZIP. Do not assume artifact creation proves a deployment.

## Negative test and recovery

On a separate temporary feature branch, add an intentionally failing unit test (no secrets). Manually start build against that branch's exact commit. Expected `FAILED` with assertion details; no newly packaged valid release should be promoted. CodeBuild can attempt artifact upload after build failure, so check the build status and not merely S3 object presence. Revert or discard the test-only branch; rerun known-good commit and confirm success. Never intentionally fail main.

| Evidence | Expected | Actual |
|---|---|---|
| Successful build | SUCCEEDED; matching revision | Pending |
| Failed test | FAILED; assertion in log | Pending |
| CloudWatch | Log stream present for each build | Pending |
| Artifact | ZIP checksum matches | Pending |
| Recovery | Known-good revision succeeds | Pending |
| Cleanup | Dedicated resources removed/retention checked | Pending |

## Troubleshooting and cleanup

Check connection grant, exact revision, image/runtime compatibility, IAM and log group region. If an artifact fails to upload, check S3 path, role and encryption policy. After evidence capture, stop active builds, delete only the dedicated project, empty versioned artifact bucket including old versions/delete markers, delete dedicated bucket and log group, remove dedicated role and connection only if not shared. Check AWS billing and resource inventory. Do not delete unrelated resources or shared connections.

References: [Create project](https://docs.aws.amazon.com/codebuild/latest/userguide/create-project.html), [GitHub App connection](https://docs.aws.amazon.com/codebuild/latest/userguide/connections-github-app.html), [Build details](https://docs.aws.amazon.com/codebuild/latest/userguide/view-build-details.html), [Buildspec](https://docs.aws.amazon.com/codebuild/latest/userguide/build-spec-ref.html), [Pricing](https://aws.amazon.com/codebuild/pricing/).


## Build execution and evidence interpretation

A fictional order-status service needs a traceable package before any release is authorized. The following is the intended independent build architecture, not a diagram of the external training environment.

```mermaid
flowchart LR
  G[Reviewed Git revision] --> C[CodeBuild managed container]
  R[Dedicated IAM service role] -. Scoped permissions .-> C
  C --> T[Run tests]
  T --> Q{Tests pass?}
  Q -- Yes --> P[Package and verify SHA-256]
  P --> S[Private S3 artifact store]
  Q -- No --> X[Mark build failed]
  C --> L[CloudWatch log stream]
  L --> O[Engineer investigates phase and exit code]
  S --> V{Successful build and matching checksum?}
  V -- Yes --> N[Eligible for future release]
  V -- No --> X
```

### Runtime and build phases

A managed image contains an operating system and supported tools; the runtime selection chooses the language version inside that environment. The buildspec defines commands. For Java, Maven's pom.xml describes project dependencies, plugins and build metadata; a JAR is a packaged Java archive. For this repository, the root buildspec runs Python tests and creates a ZIP instead. Do not assume a Java build tested this Python application.

CodeBuild manages submission, queueing, provisioning and source download before executing buildspec phases (install, pre_build, build and post_build). Artifact upload and finalization follow. A successful INSTALL phase may contain no custom commands. Read the test summary and exit status rather than infer coverage from the phase name.

### Read-only evidence collection

After an authorized build, use an existing build ID, actual Region and permitted operator credentials. These commands are examples, not executed by this documentation change.

```bash
: "${BUILD_ID:?Set an existing authorized build ID}"
: "${REGION:?Set the build Region}"
aws codebuild batch-get-builds --ids "$BUILD_ID" --region "$REGION" \
  --query 'builds[0].{status:buildStatus,phases:phases[*].{phase:phaseType,status:phaseStatus,seconds:durationInSeconds},logs:logs.{group:groupName,stream:streamName},artifact:artifacts.location}'
```

Open the returned CloudWatch log group/stream in the console, or use:

```bash
: "${LOG_GROUP:?Set the observed group name}"
: "${LOG_STREAM:?Set the observed stream name}"
aws logs get-log-events --log-group-name "$LOG_GROUP" \
  --log-stream-name "$LOG_STREAM" --region "$REGION" --limit 50
```

Inspect the complete relevant test and packaging messages. Do not publish raw output. For a dedicated authorized bucket, check `aws s3api get-public-access-block --bucket "$ARTIFACT_BUCKET"` and `aws s3api get-bucket-encryption --bucket "$ARTIFACT_BUCKET"` after setting the bucket variable. These settings do not alone prove least privilege; inspect IAM and bucket policy as well. Keep all four Block Public Access controls enabled; authorized role-based access does not require public access.

| Symptom | Investigation | Expected correction |
|---|---|---|
| Source download fails | Source revision, permissions, region, object key or connection | Retrieve exact reviewed source |
| Runtime initialization fails | Image and runtime compatibility | Select supported image/runtime combination |
| Build command fails | First failed command and exit status | Fix code or build configuration and rerun |
| Logs unavailable | Logging status, region, role permissions, group/stream | Verify actual log delivery |
| Artifact absent or rejected | Output path, S3 access, encryption, build status, checksum | Rebuild verified artifact; do not promote failed build |

AWS documents that artifact upload is attempted even after BUILD failure. Gate release on successful status, trusted revision and checksum; a file existing in S3 is insufficient. See [phase transitions](https://docs.aws.amazon.com/codebuild/latest/userguide/view-build-details-phases.html), [runtime matrix](https://docs.aws.amazon.com/codebuild/latest/userguide/available-runtimes.html), [CloudWatch monitoring](https://docs.aws.amazon.com/codebuild/latest/userguide/monitoring-builds.html), [S3 public access controls](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html), and [troubleshooting](https://docs.aws.amazon.com/codebuild/latest/userguide/troubleshooting.html).

## Foundational execution checkpoint

A user-run learning sandbox demonstrated a successful build, visible CodeBuild logs and a stored Java artifact. See the [sanitized engineering evidence](../../../learning-journal/2026-12-11-build-validation.md). This is separate from the repository-specific Python lab and does not close its acceptance criteria above. Direct CloudWatch stream verification, test report, failed-build gate, checksum and cleanup remain open.
