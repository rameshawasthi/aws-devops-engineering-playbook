# Release engineering: deployment gates and regional delivery

**Status:** design and study notes; AWS execution pending. Extends [CI/CD](01-cicd-engineering.md), [CodeBuild](03-codebuild.md) and [CodePipeline](05-codepipeline.md); does not repeat their foundations.

## Business requirement
A fictional subscription-billing service must release fixes without exposing all customers to an untested revision. Keep the artifact immutable, separate deployment configuration from code, and demonstrate rollback. The existing order-tracking prototype is our first sandbox target.

## Architecture

```mermaid
flowchart LR
  G[Reviewed source] --> B[Build and test]
  B --> A[Encrypted immutable artifact]
  A --> L[Lambda version and alias]
  A --> E[ECS replacement task set]
  A --> V[EC2 deployment group]
  L --> C[Canary and alarms]
  E --> T[Test listener and validation hook]
  V --> H[AppSpec and agent]
  C --> R{Health gate}
  T --> R
  H --> R
  R -- Pass --> P[Promote]
  R -- Fail --> X[Retain or restore known good]
```

## 1. EC2 release hooks and Auto Scaling
For an EC2/On-premises CodeDeploy deployment, include AppSpec, application files and scripts in the revision. The agent executes supported hooks such as BeforeInstall, AfterInstall, ApplicationStart and ValidateService. The Install event is reserved to CodeDeploy. The deployment group can target an Auto Scaling group (ASG), rather than a static list of instances. The service role orchestrates deployment; the instance profile permits artifact retrieval. Bake the agent into a managed AMI or install it through a supported bootstrap. CodeDeploy deploys a revision, not an AMI.

Example: a fictional invoice worker needs a different log level in QA and production. A hook can determine its environment using DEPLOYMENT_GROUP_NAME. Use AfterInstall when writing configuration alongside files installed in that release; validate before restart. A hook script fragment (not a complete application):

```bash
#!/usr/bin/env bash
set -euo pipefail
case "${DEPLOYMENT_GROUP_NAME:-}" in
  invoice-qa) level=DEBUG ;;
  invoice-prod) level=INFO ;;
  *) echo "Unknown deployment group" >&2; exit 1 ;;
esac
printf 'LOG_LEVEL=%s\n' "$level" > /opt/invoice/release.env
```

Prerequisites: directory exists with restricted ownership; deployment user can write it; service reads that file; validation verifies health. In-place deployment updates existing instances and may reduce serving capacity. Define minimum healthy hosts, load-balancer draining and automatic rollback before deployment. Immutable replacement using ASG instance refresh is an alternative.

## 2. Lambda gradual releases
SAM uses AutoPublishAlias and DeploymentPreference to create versioned releases and integrate with CodeDeploy. Example property fragment for a pre-existing function and alarm:

```yaml
AutoPublishAlias: live
DeploymentPreference:
  Type: Canary10Percent5Minutes
  Alarms:
    - !Ref AliasErrorsAlarm
```

Initial deployment creates the alias; gradual shifting applies on subsequent version changes. A small portion of traffic initially reaches the candidate; low request volume means the observed proportion may vary. Use alias/version-aware errors and latency, define missing-data handling, run smoke tests and configure rollback. A manual approval is not a substitute for traffic health checks.

## 3. ECS blue/green validation (CodeDeploy controller)
Two target groups represent the original and replacement task sets. A production listener serves blue; a restricted test listener reaches green. AfterAllowTestTraffic is the CodeDeploy hook after test traffic routing, before production traffic shifting. Tests run against the actual replacement, not just the build artifact. Returning an exception alone does not promptly report the lifecycle outcome. A hook Lambda must send Succeeded or Failed using PutLifecycleEventHookExecutionStatus with the event's deployment and hook execution IDs. A missing callback can time out. Enable automatic rollback on deployment failure.

Illustrative callback (assumes a preconfigured private test endpoint accessible from Lambda; a real test must verify application behavior and authentication):

```python
import boto3
import os
import urllib.request

def handler(event, context):
    status = "Failed"
    try:
        with urllib.request.urlopen(os.environ["TEST_HEALTH_URL"], timeout=5) as r:
            if r.status == 200 and r.read(1024) == b"ready":
                status = "Succeeded"
    except Exception:
        pass  # Emit a sanitized diagnostic in a real implementation.
    boto3.client("codedeploy").put_lifecycle_event_hook_execution_status(
        deploymentId=event["DeploymentId"],
        lifecycleEventHookExecutionId=event["LifecycleEventHookExecutionId"],
        status=status,
    )
```

Give the hook role only the required callback and logging permissions; restrict test listener access and validate timeouts. The ECS-native blue/green deployment controller is also available and has different lifecycle hook names and response contracts. Do not mix its hooks with CodeDeploy AppSpec.

## 4. Elastic Beanstalk release versus experimentation
Elastic Beanstalk can deploy an application bundle to separate environments and swap their CNAMEs for blue/green promotion. Traffic splitting is a temporary deployment strategy. Persistent A/B experiments need separate environments, controlled routing such as Route 53 weighted records, and experiment-level metrics. DNS caching can delay changes; a CNAME swap is not an instantaneous rollback guarantee.

## 5. Event-driven and cross-Region pipeline operations
If a CodeCommit push succeeds but an event-driven pipeline does not start, inspect EventBridge rule status, repository ARN, branch, target and target-role permission for StartPipelineExecution. If polling is selected instead, inspect polling settings. For our GitHub source, inspect CodeConnections authorization and configured branch or trigger. Avoid duplicate polling/event executions.

For a regional rollout, define an artifact store in each action Region. Use Region-local packaging for Lambda code referenced by CloudFormation; the code bucket must be in the function Region. CodePipeline copies action artifacts; ordinary S3 CRR is not a substitute for its artifactStores configuration. Encrypt artifacts with the configured S3/KMS mechanism, restrict build and deploy roles, and distinguish KMS permissions from Secrets Manager secret storage. Managed CodeBuild reduces build-worker maintenance compared with self-managed Jenkins.

Read-only diagnostics after provisioning:

```bash
aws codepipeline get-pipeline-state --name demo-release --region ap-northeast-1
aws events list-targets-by-rule --rule demo-source-change --region ap-northeast-1
aws deploy get-deployment --deployment-id "$DEPLOYMENT_ID" --region ap-northeast-1
```

## Test and troubleshooting plan
| Failure | First check | Expected recovery |
|---|---|---|
| Commit but no build | Source trigger and connection | Exactly one execution for intended revision |
| Build passes but green fails | Test listener, hook logs, callback and IAM | Blue continues or rollback completes |
| EC2 hook fails | Agent, AppSpec paths, group name and revision permissions | Correct revision and repeat health checks |
| Remote deployment fails | Regional store, packaged template, encryption grants | Deploy verified same code to target Region |
| Alias alarm | Error/latency metrics, invocation routing | Restore last known-good version |

Next increment: complete LAB-S01-01, then add SAM alias tests; defer ECS/EC2 and multi-Region infrastructure until approved. Cost drivers: build minutes, deployment-related compute, ALB, S3, KMS, logs, alarms and regional transfer. Delete only dedicated test resources and retain evidence. No cloud tests claimed.

## Official references
- [CodeDeploy hooks](https://docs.aws.amazon.com/codedeploy/latest/userguide/reference-appspec-file-structure-hooks.html)
- [ECS validation deployment](https://docs.aws.amazon.com/codedeploy/latest/userguide/tutorial-ecs-deployment-with-hooks.html)
- [Lifecycle callback API](https://docs.aws.amazon.com/codedeploy/latest/APIReference/API_PutLifecycleEventHookExecutionStatus.html)
- [ECS native migration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/migrate-codedeploy-to-ecs-bluegreen.html)
- [SAM deployment preference](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-property-function-deploymentpreference.html)
- [Change detection](https://docs.aws.amazon.com/codepipeline/latest/userguide/change-detection-methods.html)
- [Cross-Region actions](https://docs.aws.amazon.com/codepipeline/latest/userguide/actions-create-cross-region.html)
- [Beanstalk environment swap](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/using-features.CNAMESwap.html)

## Coordinated release of independent components

A fictional maintenance scheduling platform has a background worker and an API. Validate both from a reviewed revision, run independent checks concurrently, then require a shared release decision. Keep output artifact names unique. Equal runOrder values within a CodePipeline stage allow concurrent actions; a greater value creates a dependency barrier. This differs from pipeline executionMode, which controls separate executions.

```mermaid
flowchart TD
  S[Reviewed revision] --> A[Worker checks]
  S --> B[API checks]
  A --> G[Combined evidence review]
  B --> G
  G --> C[Inspect infrastructure change set]
  C --> P{Approve exact revision}
  P -- Yes --> D[Execute change set and staged release]
  P -- No --> X[Stop]
  D --> H[Health validation and rollback decision]
```

Illustrative action ordering (not a full pipeline declaration):
| Action | Stage | runOrder | Output |
|---|---|---:|---|
| WorkerTests | Verify | 1 | WorkerEvidence |
| ApiTests | Verify | 1 | ApiEvidence |
| Integration | Verify | 2 | ReleaseEvidence |
| PreviewChanges | Prepare | 1 | Reviewed change set identifier |
| ReleaseApproval | Approve | 1 | Human decision |
| Apply and deploy | Release | 1 then 2 | Deployment evidence |

PR checks should bind to the specific revision and run again on updates; an informational badge or comment does not enforce a merge gate. For GitHub, use required status checks after owner approval of branch settings. Keep untrusted PR builds away from production credentials. External quality checks invoked by Lambda must report the CodePipeline job result; asynchronous checks need completion orchestration rather than treating HTTP acceptance as success. Use approved test targets only. For EC2, preserve old capacity during blue/green and explicitly define termination wait, cost and rollback limits. For ECS or Lambda use the respective hook contract already documented above. API Gateway SDK generation is a separate versioned publication action, not proof of API deployment success.

Read-only inspection: `aws codepipeline list-action-executions --pipeline-name "$PIPELINE" --region "$REGION"` (set authorized values). If downstream action never starts, inspect earlier action state, runOrder, artifact names and approval. If AllowTraffic fails, inspect listener and target health, routing, agent/hook callback as appropriate; do not force traffic to unhealthy targets. Validate failure of either branch, stale approval, and a successful release. Cost: concurrent build minutes and duplicate fleet capacity. Cleanup only dedicated test revisions and environments. No cloud execution claimed.

[Action declaration](https://docs.aws.amazon.com/codepipeline/latest/userguide/action-requirements.html) · [Pipeline execution behavior](https://docs.aws.amazon.com/codepipeline/latest/userguide/concepts-how-it-works.html).
