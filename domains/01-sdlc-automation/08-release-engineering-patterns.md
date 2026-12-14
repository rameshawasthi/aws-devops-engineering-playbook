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

## Progressive delivery: choosing the release control point

**Design checkpoint — 2026-12-14.** A fictional warehouse dispatch API must keep shipment lookups available while a new route-estimation feature is introduced. The requirements are bounded user impact, traceable artifact identity, measurable health, a retained recovery target and backwards-compatible data. The current repository's Lambda-compatible order-status prototype is still the first cloud target; the container design is a later experiment. See the [protected artifact record](04-artifact-management.md#protected-release-manifest).

### Architecture decision: replacement and exposure are separate

| Strategy | What changes | Risk/capacity trade-off | Recovery |
|---|---|---|---|
| All-at-once | Update all instances, or switch a version pointer in one step | Little overlap for in-place updates; broad initial exposure; alias switching does not inherently stop compute | Redeploy previous revision or switch pointer |
| Rolling | Replace/update bounded batches of instances or tasks | Capacity may temporarily decrease, or require surge; versions must coexist | Stop further batches and restore known-good tasks/revision |
| Blue/green | Prepare a parallel revision or environment, then switch traffic | Extra capacity and shared-state compatibility; test before cutover | Return traffic while previous environment remains available |
| Canary | Expose candidate to a small share, observe, then promote | Limited initial exposure; representative telemetry needed | Stop promotion and restore traffic to stable target |
| Linear | Increase candidate traffic in fixed increments | Multiple observation opportunities; longer overlap | Stop and restore known-good routing |
| Feature flag | Change application behavior for a selected cohort | No second compute fleet necessarily; code and configuration must be compatible | Revert configuration; binary rollback is separate |

These techniques compose: a blue/green topology can use a canary or linear traffic shift. Replacing tasks in batches is not the same as weighted DNS across separate environments. No strategy promises zero downtime.

For a hypothetical six-worker fleet with one instance unavailable during update, five workers remain; at 45 requests/s of safe measured capacity per worker, the available capacity would be 225 requests/s. A peak requirement of 250 requests/s would not fit. Either add surge capacity, choose a different window or reduce batch size if possible. Treat capacity figures as assumptions until measured. Draining must respect long requests, connections, availability zones and application readiness.

**AWS mapping:** EC2 CodeDeploy deployment configurations constrain healthy hosts; the predefined OneAtATime and HalfAtATime configurations are not simple guarantees of success on every host. ECS-native ROLLING, BLUE_GREEN, CANARY and LINEAR are available; their lifecycle hook contract differs from CodeDeploy. In CodeDeploy ECS, a Network Load Balancer supports only its predefined ECSAllAtOnce configuration; do not generalize that limitation to native ECS. Lambda CodeDeploy operates on alias traffic, not EC2 host batches. Elastic Beanstalk rolling with an additional batch preserves capacity differently from ordinary rolling, while immutable deployment launches replacement instances. Choose the correct controller before selecting the policy.

### Container release and routing boundaries

![Original progressive delivery architecture](../../architecture/diagrams/progressive-delivery-control-plane.svg)

In the future ECS/CodeDeploy variant, use an HTTPS production listener and a separate restricted HTTPS test listener (for example 8443), with two target groups serving old and candidate tasks. The listener port is independent of the application container port (for example 9000). For Fargate with awsvpc networking use IP target groups, permit task ingress only from the ALB security group and limit test-listener ingress to approved tester sources. Provide the appropriate certificates, task execution role, task role, controller service role and registry access. When using a public ALB, do not call the test listener private merely because it has a different port. Configure network restrictions and authenticated test requests. Existing section 3 describes the CodeDeploy hook callback; do not duplicate it in another controller.

The controller owns the production routing change. Do not independently edit listener weights while it is deploying. With a manually managed ALB example, a forward action can assign stable/candidate weights, such as 95/5 initially, then 70/30 and finally 0/100 after gates pass. These are illustrative weights, not a predefined CodeDeploy schedule. Weighted ALB rules do not automatically transfer the failed target group's share to another healthy group; configure deployment alarms/rollback and verify actual routing. Stickiness and traffic size influence observed proportions.

A separate multi-environment alternative uses Route 53 weighted alias records for the same DNS name, unique set identifiers and stable/candidate weights. Weights are relative DNS response probabilities, not guaranteed HTTP request counts. Cached answers can continue routing to the former environment; if health evaluation is configured, zero-weight records can be considered when all positive-weight records are unhealthy. Never use a zero weight as a security boundary. Geographic DNS can choose a regional pilot endpoint, but resolver location and client subnet information make location approximate. Provide a default record and do not equate geographic routing with authenticated user authorization.

| Decision | Prefer |
|---|---|
| Same application, controlled request-level shift | ALB rule or supported deployment controller |
| Independent regional/environment endpoints | Route 53 routing, with caching and health considerations |
| Selected employees or tenants receive a feature | Application authorization plus context-aware feature flag |

### Feature release and data compatibility

Use an AppConfig configuration profile with feature variants and an application-provided, trusted cohort identifier. A stable default keeps the existing behavior for unmatched users. Retrieve and cache configuration using the supported agent/client approach; configure validation, rollout, monitoring and rollback. Use server-side authenticated attributes for cohort selection; never trust a user-supplied header as an authorization rule. Feature flags control behavior, not resource permissions. A flag change needs its own review, owner, expiry plan and observed propagation time; it is not necessarily instantaneous.

For the warehouse API, introduce an optional route_estimate field without dropping the existing dispatch_window field. Deploy code that can read both, backfill data with an idempotent and resumable migration, validate old/new reads and writes, then remove obsolete structures only after rollback is no longer needed and approval is recorded. Test mixed-version data behavior, not only endpoint health. Switching a listener or alias does not undo database writes. Take appropriate backups, and plan data reconciliation or fail-forward when changes cannot be reversed safely.

### Release evidence and local decision exercise

Use per-revision metrics, an explicit evaluation window, minimum sample size, smoke tests and trusted artifact identity. Compare candidate to stable using error rate, latency percentiles and business correctness. Define thresholds from service objectives; never treat example values as production SLOs. In native ECS, the post-shift bake period retains both revisions after full traffic promotion, while the canary observation interval precedes full promotion. Check the terminology for the chosen controller.

The [offline gate example](../../projects/01-cicd-delivery-platform/examples/release_gate.py) is an original dependency-free Python exercise. Its synthetic policy holds for fewer than 200 requests, invalid/missing telemetry, and stops on a failed smoke test, unverified artifact, error rate above 2% or p95 above 350 ms. A pass only makes a candidate eligible for human approval. Run from the repository root:

```bash
python3 projects/01-cicd-delivery-platform/examples/release_gate.py -v
```

Six assistant-run local tests passed for the prepared example: healthy candidate, error regression, latency regression, small sample, invalid metrics and failed preconditions. This does not validate CloudWatch alarms, AWS deployment, actual request distribution, or user execution. It is a single-window demonstration; a real controller must handle multiple windows, stale metrics, concurrent deployments, baseline comparison, alert state, identity and idempotency. HOLD must block promotion and lead to a defined timeout/abort decision.

Read-only diagnostics after authorized provisioning (set all variables to approved resources and confirm the AWS account first):

```bash
aws sts get-caller-identity --region "$REGION"
aws ecs describe-services --cluster "$CLUSTER" --services "$SERVICE" --region "$REGION"
aws elbv2 describe-listeners --load-balancer-arn "$ALB_ARN" --region "$REGION"
aws elbv2 describe-target-health --target-group-arn "$CANDIDATE_TG" --region "$REGION"
aws cloudwatch describe-alarms --alarm-names "$RELEASE_ALARM" --region "$REGION"
aws route53 list-resource-record-sets --hosted-zone-id "$HOSTED_ZONE"
```

Do not publish raw output or identifiers. These commands were not executed against AWS.

| Symptom | Inspect | Recovery or acceptance |
|---|---|---|
| Batch drains too much capacity | Healthy targets per AZ, backlog, surge settings, deregistration delay | Halt and restore serving capacity |
| Candidate never becomes ready | Image digest, task events, health path/port, IAM and security groups | Fix and re-run isolated test |
| Test listener inaccessible | Listener protocol/certificate, security group, authorized path | Test only through the approved route |
| Candidate unexpectedly receives traffic | DNS cache, stickiness, rule weights, controller ownership | Observe revision distribution; invoke authorized stop/rollback |
| Alarm missing or insufficient data | Metric dimensions, sample volume, missing-data policy, controller alarm linkage | Hold; verify alarm and recovery with a synthetic fault |
| Application rollback fails | Previous revision retention, data schema, credentials and configuration | Recover known-good compatible state; investigate data separately |
| Pilot flag stale | Agent cache, profile/version, trusted context, default variant | Revert configuration and verify propagation |

**Acceptance and cleanup:** first reproduce the existing CodeBuild and artifact checks. Next stage the existing Lambda sample and verify positive and negative alias releases, including a low-traffic hold decision, alarm breach and observed return to the known-good version. Later, with explicit cost approval, create disposable ECS/ALB fixtures, validate candidate-only test access, record actual traffic and rollback, and remove test listeners, tasks, load balancer and other dedicated resources. Retain only sanitized evidence and approved artifacts; preserve required data and keys. Cost drivers include overlapping compute, ALB capacity and hours, registry storage/scans, DNS queries, alarms, logs and AppConfig retrieval/deployments. No cloud deployment or measured recovery target claimed.

### Additional official references
- [CodeDeploy deployment configurations](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-configurations.html)
- [ECS deployment controllers and strategies](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ecs_service-options.html)
- [ECS canary and bake time](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/canary-deployment.html)
- [CodeDeploy ECS listeners](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-groups-create-load-balancer-for-ecs.html)
- [ALB rule actions and weighted target groups](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/rule-action-types.html)
- [Route 53 weighted routing](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/routing-policy-weighted.html)
- [Route 53 geographic alias records](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/resource-record-sets-values-geo-alias.html)
- [AppConfig feature variants](https://docs.aws.amazon.com/appconfig/latest/userguide/appconfig-creating-multi-variant-feature-flags.html)
- [AppConfig monitoring and rollback](https://docs.aws.amazon.com/appconfig/latest/userguide/monitoring-deployments.html)
- [Elastic Beanstalk policies](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/using-features.rolling-version-deploy.html)
- [AWS DevOps guidance: compatible data changes](https://docs.aws.amazon.com/wellarchitected/latest/devops-guidance/dl.ads.5-ensure-backwards-compatibility-for-data-store-and-schema-changes.html)
