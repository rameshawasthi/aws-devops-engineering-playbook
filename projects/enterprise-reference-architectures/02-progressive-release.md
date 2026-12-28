# E02 — Progressive service release with verifiable rollback

A fictional transport dispatch service exposes an API and has a legacy route-calculation application on EC2. Releases must stop on failed functional checks; new schema changes must not strand a previous revision. E01 supplies reviewed artifacts; use the [existing release engineering guide](../../domains/01-sdlc-automation/08-release-engineering-patterns.md) and [offline gate](../01-cicd-delivery-platform/examples/release_gate.py).

![AWS icons for a protected Lambda alias release and regional alarm feedback](../../architecture/diagrams/enterprise/regional-progressive-release.svg)

## Implementation increments

1–3. Review source, build once, run unit tests and stage a disposable masked database for migration/integration tests. Never copy secrets or customer data. Separate branch-specific pipelines/roles where they enforce environment boundaries, but promote the same verified artifact rather than rebuilding. CodePipeline coordinates; CodeBuild executes.
4. Place independent authorized approval before production and retain CloudTrail and execution IDs. Configure SAM/CloudFormation to publish immutable Lambda versions and manage alias deployment with CodeDeploy, e.g. SAM deployment preference Canary10Percent10Minutes; attach relevant CloudWatch alarms and validation hooks. The API integration targets the alias, not the unpublished latest version.
5–8. Use synthetic nonproduction requests and version-specific metrics; the weighted alias can temporarily invoke either version. An API Gateway REST API stage canary is a distinct mechanism: stage deployment percentage and stage-variable overrides can target different backends. Test routing and promotion/reset; do not double-weight traffic by accident.
9. On configured alarm or failed validation, stop and recover according to deployment group settings, then verify alias, smoke tests and data health. A generic API Gateway 5XX metric is not an exact 502 count; derive a status-specific log metric when required. Code rollback cannot undo destructive schema change.

| Workload variation | Release decision | Recovery |
|---|---|---|
| Legacy EC2 middleware | AppSpec lifecycle hooks prepare cache/license/prerequisites in suitable phase; ValidateService checks readiness. Associate ASG, target group and deployment group. | OneAtATime is a rollout choice, not a universal no-downtime guarantee; inspect revision convergence after concurrent scale-out. |
| Replacement EC2 fleet | Create green launch template/ASG; check healthy targets before listener switch. | Retain blue until authorized rollback window, drain requests. |
| ECS | Use ECS-native or CodeDeploy-controller blue/green contract, not mixed hooks. | Confirm image digest and service health; see canonical guide. |
| Beanstalk | Immutable deployment if replacement safety justifies additional capacity; external RDS lifecycle. | Restore previous version; never remove persistent DB with test environment. |
| Multiple Regions | Deploy one Region, then supported workflow/action checks settled alarms before next; regional artifact store. | STOP/HOLD on alarm, timeout, low evidence or incompatible data changes. |

Read-only inspection after approval, with variables and profile verified:

    aws lambda get-alias --function-name "$FUNCTION" --name live --region "$REGION"
    aws deploy get-deployment --deployment-id "$DEPLOYMENT_ID" --region "$REGION"
    aws cloudwatch describe-alarms --alarm-names "$RELEASE_ALARM" --region "$REGION"

Acceptance: approved exact artifact, successful candidate smoke test, observed exposure and health, deliberately failed nonproduction check blocks promotion, alias restored with known-good data path. Reject approval independently. Diagnose hook logs/target health, role permissions, alarm dimensions and missing-data behavior. For restored test DB check network, masked data and unconditional cleanup. Costs: parallel compute, snapshot restore, API/build/logs. Retire candidate resources only after rollback window; retain sanitized evidence. **No cloud deployment verified.**

References: [CodeDeploy configurations](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-configurations.html), [lifecycle hooks](https://docs.aws.amazon.com/codedeploy/latest/userguide/reference-appspec-file-structure-hooks.html), [SAM gradual deployments](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/automating-updates-to-serverless-apps.html), [API Gateway canary](https://docs.aws.amazon.com/apigateway/latest/developerguide/canary-release.html), [Beanstalk deployment policies](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/using-features.rolling-version-deploy.html).
