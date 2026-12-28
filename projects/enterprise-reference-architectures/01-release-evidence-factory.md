# E01 — Secure release evidence factory

A fictional logistics group has a central platform team and isolated application accounts. It must publish a package once, prove which revision was tested, and let private runtimes consume approved software without giving developers production credentials. Extend [artifact security](../../domains/01-sdlc-automation/04-artifact-management.md), [CodePipeline](../../domains/01-sdlc-automation/05-codepipeline.md) and [Sprint 01](../01-cicd-delivery-platform/README.md); reuse the existing Python starter.

![AWS icons showing tooling account, protected artifact stores and private ECS consumption](../../architecture/diagrams/enterprise/release-evidence-factory.svg)

## Numbered flow and build order

1. Protect main with independent review and passing checks; identify the immutable commit. Use GitHub with a narrowly authorized CodeConnections connection. For CodeCommit workloads, restrict direct writes to protected refs with supported action/condition combinations. Repository and trusted session tags can support ABAC, but cover alternate write paths and tag mutation. CodeCommit became available to new customers again in November 2025.
2. CodePipeline schedules a CodeBuild action with a separate build role. Add a second test action at higher runOrder when compiled output is its input; independent actions sharing runOrder can run concurrently. Publishing a report is not a pass gate unless the command fails the action.
3. Pull pinned packages through a CodeArtifact domain/repository using scoped domain/repository access and a temporary authorization token. For private builds configure CodeArtifact API/repositories interface endpoints and S3 gateway endpoint attached to applicable route tables for package assets. Verify DNS, security groups, endpoint policies and egress to other required services. On-premises publishers can use the certificate-based IAM Roles Anywhere credential helper, or reviewed OIDC federation where appropriate, before obtaining a CodeArtifact token. The VPC S3 gateway endpoint does not serve the data center.
4. Store ZIP, checksum, revision and execution evidence securely. Configure direct S3 export of raw CodeBuild test reports rather than relying on the 30-day CodeBuild report lifetime. Set a separate approved S3 retention/lifecycle rule; checksum proves integrity, not authenticity.
5. If delivering containers, pin and scan a custom build image for specialized toolchains; grant ECR token plus scoped layer upload/PutImage rights. Publish runtime image with immutable tag and record digest. Keep known-good digest; build environment and runtime image are separate.
6. Private ECS uses its task execution role for image pulls, distinct from the application task role. ECR API/DKR interface endpoints and S3 gateway endpoint cover current Fargate Linux and EC2 image pulls; plan Logs/Secrets endpoints as applicable.
7. Restrict cross-account ECR repository policy and consumer identity permissions. Test from actual target account and runner. If source continuity requires a Git mirror, separately protect service configuration, approvals and permissions; refs alone do not restore them.
8. For encrypted cross-account ZIP artifacts require tooling-owned customer-managed KMS key, S3 bucket policy, assumed action role and appropriate IAM permissions. Scope PassRole to the intended execution role and service. Store deployment secrets in Secrets Manager/Parameter Store with scoped KMS access; never print them. Keep independent approval/audit evidence, not only SNS notification.

## Practical checks (approved sandbox only)

At repository root reproduce the existing local tests and package verification. With variables set to approved values and correct account/profile, read:

    aws sts get-caller-identity
    aws codebuild list-report-groups --region "$REGION"
    aws ecr describe-images --repository-name "$REPOSITORY" --region "$REGION"

Configure private endpoints only after approval. For ECR publishing use get-login-password piped to Docker login, not stored AWS keys. Test a deliberately failing assertion, unauthorized package/read or decrypt request, and mismatched digest. Verify correct revision, action result, raw report, trusted manifest, retained object version and approved target's successful digest pull.

| Symptom | Inspect |
|---|---|
| Token denied | Domain/repository policy, identity policy, sts:GetServiceBearerToken, timeout |
| Package download stalls | Endpoint private DNS/SG, S3 route and endpoint policies |
| Cross-account decrypt fails | Customer key policy, role identity, object version |
| ECS CannotPullContainerError | Execution role, repository policy, ECR API/DKR and S3 path |
| Report missing after 30 days | Export configuration, S3 access, retention |

Security: temporary identities, separate roles, reviewed branch, bounded artifact access, no static keys; OIDC trust restricts issuer, audience and subject. Costs: build, endpoints, storage, KMS, registry and runtime. Rollback selects a previously verified artifact. Clean only dedicated sandbox tasks/build projects/endpoints and unneeded test artifacts, preserving evidence. **Design only.**

References: [CodeCommit history](https://docs.aws.amazon.com/codecommit/latest/userguide/history.html), [branch restrictions](https://docs.aws.amazon.com/codecommit/latest/userguide/how-to-conditional-branch.html), [CodeArtifact VPC](https://docs.aws.amazon.com/codeartifact/latest/ug/vpc-endpoints.html), [token auth](https://docs.aws.amazon.com/codeartifact/latest/ug/tokens-authentication.html), [IAM Roles Anywhere](https://docs.aws.amazon.com/rolesanywhere/latest/userguide/introduction.html), [CodeBuild reports](https://docs.aws.amazon.com/codebuild/latest/userguide/test-reporting.html), [ECR endpoints](https://docs.aws.amazon.com/AmazonECR/latest/userguide/vpc-endpoints.html), [cross-account pipeline](https://docs.aws.amazon.com/codepipeline/latest/userguide/pipelines-create-cross-account.html).
