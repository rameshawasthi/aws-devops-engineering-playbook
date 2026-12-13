# Secure build and artifact trust boundaries

Status: proposed design and acceptance tests; no cloud execution. This extends [artifact types](04-artifact-management.md), [build engineering](03-codebuild.md), [release engineering](08-release-engineering-patterns.md) and [the existing lab](labs/01-codebuild-cloudwatch.md). It does not replace them.

## Business problem and requirements

A fictional order-tracking team must ship the exact reviewed revision to a regulated production account. Build workers may reach approved dependencies and test services but cannot administer production. A release reviewer must be able to associate a deployed version with a source commit, successful tests, an immutable artifact identifier and the approval record. A failed permission, integrity or security check must stop promotion.

## Proposed architecture

```mermaid
flowchart TD
  G["Reviewed GitHub commit"] --> C["AWS CodeConnections"]
  subgraph A["Delivery account — Tokyo"]
    C --> P["CodePipeline"]
    P --> B
    subgraph V["Optional customer VPC"]
      B["CodeBuild — private subnet"]
      B --> EP["S3 gateway / required interface endpoints"]
      B -. approved public dependencies .-> N["NAT / controlled egress"]
    end
    EP --> S["S3 artifact store — ZIP and checksum"]
    EP --> E["ECR — future container path"]
    B --> L["CloudWatch Logs"]
    K["Customer-managed KMS key"] -. encrypt / decrypt .-> S
    R["Scoped build role"] -. authorization .-> B
    S --> T["Integrity and staging test gate"]
    E --> I["Image scan and digest gate"]
    I --> T
    T --> Q{"Release approval"}
  end
  subgraph D["Production account — future"]
    Q -- approved / assume role --> DR["Scoped deployment action role"]
    DR --> F["Versioned Lambda or future ECS release"]
  end
  DR -. read exact artifact .-> S
  DR -. key use .-> K
  Q -- rejected --> X["Stop"]
```

Logical flow only: the existing first lab is single-account and Lambda-compatible, not a deployed multi-account or container architecture. In CodePipeline the approved action consumes an artifact from the delivery account; the pipeline role assumes the destination action role. S3 and KMS authorize that role independently. Optional endpoints and NAT are selected for the actual build dependencies, not provisioned by default.

## Security decisions

| Boundary | Design | Why / trade-off |
|---|---|---|
| Source | Approved GitHub App connection, reviewed commit, restrict untrusted PR execution | Public repositories are readable but not automatically trusted. Verify revision and dependency provenance. |
| Network | Start with managed networking for the dependency-free lab; use private subnets for internal test resources | VPC-enabled builds use ENIs. Public endpoints need approved NAT or proxy connectivity; an internet gateway alone is insufficient. Endpoint-only designs require DNS, security-group and route checks for every dependency. |
| Runtime | Compatible AWS-managed image initially; custom image only for a defined toolchain requirement | Pin versions/digests where supported, patch custom images, minimize privileged builds, do not expose secrets to untrusted scripts. On-demand build containers are temporary; configured caches, logs and artifacts persist separately. |
| Storage | Private S3 for pipeline ZIP; ECR for OCI images; CodeArtifact for dependencies | Enable versioning/retention and scoped prefixes. CodePipeline uses KMS-backed S3 artifact encryption; choose a customer-managed symmetric key for cross-account use. |
| Access | Separate pipeline, build, deployment and runtime roles | Build may write its artifact, deployment may read the approved object, application runtime need not access pipeline storage. No broad admin policy. |
| Integrity | Record commit, S3 version ID or ECR digest, checksum and approval | Encryption protects confidentiality, not provenance. A checksum stored beside an artifact can be altered by the same writer; protect the expected hash independently or sign a manifest with a separately controlled signing identity. |

ECR tag immutability prevents overwriting protected tags, not deletion; use digest-based deployment and a lifecycle rule that retains known-good images. Basic scanning checks supported OS vulnerabilities; enhanced scanning integrates with Inspector. An explicit pipeline policy gate must evaluate scan findings; enabling scanning alone does not stop a deployment.

## Cross-account authorization example

For the future delivery-to-production handoff, use these authorization relationships (not complete policies):

| Principal | Required access | Scope |
|---|---|---|
| Delivery pipeline role | sts:AssumeRole | Exact production action role ARN |
| Production action role trust | Allow delivery pipeline role to assume | Exact trusted principal |
| Build role | s3:PutObject, required bucket metadata and read access; kms:GenerateDataKey and kms:Decrypt where needed | Designated object prefix and artifact key |
| Production action role | s3:GetObject / GetObjectVersion as required, kms:Decrypt and any action-specific key permissions | Approved artifact objects and exact key |
| Delivery bucket policy | Permit required cross-account action role operations | Relevant bucket/object ARNs |
| Delivery KMS key policy | Permit external account/role key use with corresponding IAM allow | Customer-managed symmetric key in artifact Region |

Scope actual CodePipeline action and deployment permissions according to AWS examples; some actions need additional operations. Check explicit denies, SCPs, boundaries and endpoint policies. A foreign role needs both a key-policy grant and its own account's IAM permission. An AWS-managed KMS key cannot be shared for this handoff. Use the key ARN, not a cross-account alias. Do not make the production runtime role a build administrator.

## Read-only inspection exercise

Prerequisites: owner-authorized sandbox, configured CLI identity, existing named resources, required read permissions. Substitute your own approved values. Do not run against company accounts. These commands do not provision resources; ordinary request charges may apply.

```bash
export AWS_REGION=ap-northeast-1
aws sts get-caller-identity
# Confirm the account before continuing.
aws s3api get-public-access-block --bucket "$ARTIFACT_BUCKET"
aws s3api get-bucket-encryption --bucket "$ARTIFACT_BUCKET"
aws s3api get-bucket-versioning --bucket "$ARTIFACT_BUCKET"
aws s3api head-object --bucket "$ARTIFACT_BUCKET" --key "$ARTIFACT_KEY"
aws kms describe-key --key-id "$ARTIFACT_KEY_ARN"
aws codebuild batch-get-projects --names "$BUILD_PROJECT" \
  --query 'projects[].{name:name,role:serviceRole,vpc:vpcConfig,image:environment.image}'
# Future container branch only, if ECR already exists:
aws ecr describe-images --repository-name "$ECR_REPO" \
  --query 'imageDetails[].{digest:imageDigest,tags:imageTags}'
```

Use distinct variable names: ARTIFACT_KEY is the S3 object key; ARTIFACT_KEY_ARN is the KMS key ARN. Inspect only sanitized fields, not full build environment variables or secrets. Read-only metadata checks do not prove effective write/decrypt permissions.

## Acceptance and troubleshooting

| Scenario | Expected result / first diagnostic |
|---|---|
| Reviewed source builds successfully | Record commit, build ID, object version and trusted expected checksum; verify via existing packaging lab |
| Unapproved role reads artifact | Denied; verify identity, bucket policy, explicit denies and CloudTrail S3 data events if configured |
| Authorized deploy role receives KMS denial | Check Region, key ARN/state, key policy and IAM; retain encryption, correct scoped permission |
| Build times out contacting private or public dependency | Check VPC DNS, ENI permissions, route tables, endpoint security groups, NAT and destination reachability |
| Image tag replacement | Immutable protected tag rejects duplicate push; use new tag/digest after review |
| Digest or trusted checksum differs | Block release and preserve audit evidence; investigate source/build provenance |
| Scan fails or findings exceed policy | Block promotion; remediate/rebuild and review a new digest |
| Approved release fails runtime smoke test | Restore known-good version using existing release recovery design; keep prior artifact and key usable |

Execute negative tests only after owner approval with dedicated disposable resources. No test output is asserted. Record actual results in the sanitized validation journal. For secrets use Secrets Manager or Parameter Store with narrowly scoped permissions; never log secret values.

## Project application and cost

Extend Project 01 after LAB-S01-01: add a release manifest and negative access tests, then secure CodePipeline source/build integration. Reuse the same ZIP for staging and production-like releases. A later EKS/GitOps branch can promote an ECR digest instead of rebuilding images. For Terraform delivery, protect saved plans as sensitive artifacts, bind approval to the exact plan and restrict the apply role.

Cost drivers: CodeBuild compute, S3 versions/requests, KMS keys/API calls, NAT hourly and processing charges, interface endpoint hourly/data charges, registry storage and Inspector scanning. Select only required services; compare regional rates before approval. Retain known-good artifacts for rollback, clean up dedicated sandbox resources after evidence collection, and never delete a shared encryption key. No AWS resources were created for this note.

## Official references

- [GitHub connections](https://docs.aws.amazon.com/codepipeline/latest/userguide/connections-github.html)
- [CodeBuild VPC networking](https://docs.aws.amazon.com/codebuild/latest/userguide/vpc-support.html)
- [CodeBuild VPC endpoints](https://docs.aws.amazon.com/codebuild/latest/userguide/use-vpc-endpoints-with-codebuild.html)
- [Build environment reference](https://docs.aws.amazon.com/codebuild/latest/userguide/build-env-ref.html)
- [CodePipeline artifact encryption](https://docs.aws.amazon.com/codepipeline/latest/userguide/S3-artifact-encryption.html)
- [Cross-account CodePipeline](https://docs.aws.amazon.com/codepipeline/latest/userguide/pipelines-create-cross-account.html)
- [S3 SSE-KMS permissions](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html)
- [ECR endpoint requirements](https://docs.aws.amazon.com/AmazonECR/latest/userguide/vpc-endpoints.html)
- [ECR immutability](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-tag-mutability.html)
- [ECR scanning](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-scanning.html)
