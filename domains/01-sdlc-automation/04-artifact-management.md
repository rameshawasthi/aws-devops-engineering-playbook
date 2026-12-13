# Artifact management: packages, ZIPs and images

An artifact is output produced by a build. A package repository serves versioned library dependencies (for example Python packages). A pipeline artifact store transfers build results between stages. A container registry holds images. An AMI is an EC2 launch image. These solve different problems.

```mermaid
flowchart LR
  U[Approved upstream packages] --> C[CodeArtifact repository]
  C --> B[CodeBuild]
  B --> S[S3 release ZIP]
  B -. future .-> E[ECR container image]
  I[Image Builder] -. future .-> M[AMI]
```

CodeArtifact groups repositories into domains. A repository can use upstream repositories or approved external connections. Manage dependency versions and package origins; an upstream proxy is not automatically a malware scanner. S3 is suitable for a ZIP and checksum; ECR is for OCI/container images. Use versioned or immutable identifiers, retention, encryption and scoped access.

For a company with shared Python libraries, use a centrally controlled repository rather than each build downloading arbitrary dependencies. Use CodeArtifact authentication through temporary credentials; the AWS role needs appropriate token, repository access and STS service bearer token permissions. Do not commit the generated token or package-manager configuration with credentials.

Example read-only inspection after a repository has been created and approved:

```sh
aws codeartifact list-repositories --region ap-northeast-1
aws codeartifact list-packages --domain demo-domain --repository demo-python --region ap-northeast-1
```

The initial health handler has no external dependencies, so CodeArtifact is deliberately not required for lab 01. In a later lab, create a fictional package, use an approved upstream or internal publishing workflow, pin its version, test a denied dependency, and delete only dedicated resources. Costs include package storage, requests and data transfer. [CodeArtifact concepts](https://docs.aws.amazon.com/codeartifact/latest/ug/codeartifact-concepts.html) and [pricing](https://aws.amazon.com/codeartifact/pricing/).

## Protected supply chain: delivery boundary and release evidence

**Design checkpoint (2026-12-13):** reviewed concepts; no new AWS implementation. A fictional equipment-maintenance API must distribute exactly the tested package to a separately controlled release account. Start with the existing dependency-free Python ZIP; container delivery is a later alternative, not an additional deployment of the same ZIP.

![Original protected release supply chain](../../architecture/diagrams/protected-release-supply-chain.svg)

### Trust boundaries
| Boundary | Required control | Failure check |
|---|---|---|
| Source | Reviewed commit, authorized CodeConnections for GitHub pipeline source, required per-commit checks | Connection status and resolved revision |
| Build | Dedicated role, managed image or maintained approved custom image, no privileged mode unless required | Runtime, image provenance, permissions |
| Network | Private subnets for internal dependencies; approved egress or appropriate service endpoints | DNS, routes, security groups, endpoint policy |
| Storage | Private S3, versioned object, configured encryption; ECR digest and immutable release tags | Bucket policy, key access, object version, image digest |
| Promotion | Independent approval, expected test result, trusted artifact identity, scoped deploy role | Reject missing or mismatched evidence |

VPC-enabled CodeBuild does not receive a public IP on its build network interface. A route to an internet gateway alone is insufficient for public IPv4 endpoints; use authorized NAT egress where necessary. Private endpoints only cover the services they expose. For private ECR image operations, evaluate ECR API/Docker endpoints and S3 layer access, plus DNS, logs and other dependencies. Verify the actual source-fetch mechanism separately; do not assume connecting CodeBuild to a VPC makes GitHub private. Prefer managed build images for the initial exercise. A custom image needs its own patch, scan, dependency and provenance process; a persistent cache can introduce untrusted content. Pin supported tool and image versions, protect secrets from untrusted build scripts, and remember that logs, caches and artifacts can outlive the temporary build container. An explicitly configured approved proxy is another public-egress option; managed networking remains the starting point for the dependency-free lab.

S3 default encryption protects new objects at rest, but it does not establish authorization or integrity. For cross-account CodePipeline artifact access configure a customer-managed KMS key in the artifact Region, scoped S3 bucket permissions, destination role trust and permissions, and appropriate KMS key policy plus identity permissions. The pipeline role assumes the target action role; the service that actually retrieves artifacts must be authorized too. A write using SSE-KMS typically requires GenerateDataKey; multipart upload can require Decrypt as well. Never grant public access to resolve a denied build. Separate read, write, approve and deploy permissions. Use CodeArtifact origin controls and pinned dependencies where applicable.

### Cross-account authorization matrix

The following is an action-dependent permission design, not a complete deployable IAM policy. The future equipment-maintenance release uses separate delivery and release accounts.

| Authorization point | Minimum purpose | Resource boundary |
|---|---|---|
| Delivery pipeline role | `sts:AssumeRole` | Exact release-account action role ARN |
| Release action role trust | Trust delivery pipeline role | Exact source principal |
| Build role | Required S3 reads/writes and bucket metadata; `kms:GenerateDataKey` and `kms:Decrypt` where needed | Approved source/output prefixes and artifact key |
| Release action role | `s3:GetObject` or `s3:GetObjectVersion`, `kms:Decrypt`, action-specific deployment operations | Approved artifact version and deployment target |
| Delivery bucket policy | Authorize necessary cross-account object and bucket operations | Intended release role and artifact prefix |
| Delivery KMS key policy | Permit needed external key operations, paired with external IAM permission | Customer-managed symmetric key in artifact Region |

Configure the full customer-managed key ARN rather than relying on an alias or key ID for cross-account actions. Verify the actual artifact-consuming service principal and action-specific permissions; this matrix is not exhaustive. Check explicit denies, SCPs, permission boundaries and endpoint policies. Keep the application runtime role separate from release administration. See [cross-account key authorization](https://docs.aws.amazon.com/kms/latest/developerguide/key-policy-modifying-external-accounts.html), [pipeline encryption](https://docs.aws.amazon.com/codepipeline/latest/userguide/S3-artifact-encryption.html) and [SSE-KMS permissions](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html).

For ECR use digest references for release identity, immutable tags (consider exclusions explicitly), and Inspector enhanced scanning where enabled. A scan result is input to a gate, not a gate itself; define allowed severity, exceptions and handling of pending/failed scans. A checksum detects mismatch relative to a trusted expected value; it is not a signature or proof of authorship. Do not treat S3 ETag as a universal MD5: multipart and SSE-KMS are counterexamples. Record commit, build ID, object version/digest, checksum and test outcome in a protected release record. Tag immutability prevents replacement of protected tags, not deletion or archival; preserve rollback images with controlled deletion permissions and lifecycle settings. Basic ECR scanning covers supported OS vulnerabilities; enhanced scanning adds supported language-package vulnerabilities. Use the appropriate findings API rather than assuming `describe-images` contains scan results. For the current basic scanner, use `describe-image-scan-findings`.

### Protected release manifest

A release manifest associates the reviewed source with the exact bytes eligible for promotion. A checksum beside the artifact can be replaced by the same compromised writer; keep the trusted expected hash in an independently controlled record or use a signed manifest with a separately authorized signing identity. Approval must bind to that record, not just a mutable name.

Illustrative record schema (placeholders only; no actual build evidence):

```json
{
  "schemaVersion": 1,
  "sourceCommit": "<reviewed-commit-sha>",
  "buildId": "<successful-build-id>",
  "artifact": {
    "type": "s3-zip",
    "bucket": "<approved-bucket>",
    "key": "<release-object-key>",
    "versionId": "<immutable-object-version>",
    "sha256": "<trusted-64-character-hex-digest>"
  },
  "testEvidenceRef": "<protected-test-report-reference>",
  "approvalRef": "<release-approval-record-reference>"
}
```

The existing packaging scripts are unchanged. This schema is a proposed next increment, not an implemented signature or release validator. For the future ECR path replace the S3 fields with the approved registry/repository and image digest; record scan policy and evaluation evidence. For Terraform, protect saved plans as sensitive artifacts and authorize apply only for the reviewed exact plan.

### Read-only implementation example
Use existing authorized personal-sandbox resources and read permissions. Set the Region and variables explicitly. Confirm the caller account before proceeding; never use company accounts or publish identifiers. These commands do not provision anything; normal request charges may apply.
```bash
: "${REGION:?Set approved Region}"
: "${BUILD_PROJECT:?Set approved project}"
: "${ARTIFACT_BUCKET:?Set approved bucket}"
aws sts get-caller-identity --region "$REGION"
# Stop unless the returned account is your approved sandbox.
aws codebuild batch-get-projects --names "$BUILD_PROJECT" --region "$REGION" \
  --query 'projects[].{role:serviceRole,vpc:vpcConfig,image:environment.image}'
aws s3api get-public-access-block --bucket "$ARTIFACT_BUCKET" --region "$REGION"
aws s3api get-bucket-encryption --bucket "$ARTIFACT_BUCKET" --region "$REGION"
aws s3api get-bucket-versioning --bucket "$ARTIFACT_BUCKET" --region "$REGION"
```
After confirming the expected object version and key ARN from the trusted record, inspect only the relevant metadata:

```bash
: "${ARTIFACT_KEY:?Set approved object key}"
: "${ARTIFACT_VERSION:?Set expected object version}"
: "${ARTIFACT_KEY_ARN:?Set approved KMS key ARN}"
aws s3api head-object --bucket "$ARTIFACT_BUCKET" \
  --key "$ARTIFACT_KEY" --version-id "$ARTIFACT_VERSION" --region "$REGION" \
  --query '{version:VersionId,encryption:ServerSideEncryption,key:SSEKMSKeyId,size:ContentLength}'
aws kms describe-key --key-id "$ARTIFACT_KEY_ARN" --region "$REGION" \
  --query 'KeyMetadata.{state:KeyState,enabled:Enabled,usage:KeyUsage}'
```

The KMS query is for an SSE-KMS artifact only. Object metadata does not prove successful decryption or a matching trusted checksum. Download and hash the exact version in the authorized lab before accepting it. For the future container path, set `ECR_REPO` and `IMAGE_DIGEST` to approved values:

```bash
aws ecr describe-images --repository-name "$ECR_REPO" \
  --image-ids imageDigest="$IMAGE_DIGEST" --region "$REGION" \
  --query 'imageDetails[].{digest:imageDigest,tags:imageTags}'
```

Do not print credentials or full environment variables. Use [HeadObject](https://docs.aws.amazon.com/AmazonS3/latest/API/API_HeadObject.html) and the service-specific findings API for any subsequent checks. CLI examples remain unexecuted.

### Troubleshooting and negative validation

| Scenario | Investigation and required result |
|---|---|
| Private build timeout | Check DNS, ENI permissions, routes, endpoint security groups and policy, NAT or proxy; do not broaden access blindly |
| Unauthorized artifact reader | Verify identity, bucket policy and explicit denies; read must be denied. Inspect CloudTrail S3 data events if configured |
| KMS access denied | Confirm key ARN, Region, state, identity policy and key policy; fix only scoped permissions |
| Existing immutable tag pushed again | Reject overwrite; publish a new reviewed version instead |
| Artifact version/hash/digest differs | Stop promotion; preserve evidence and investigate provenance |
| Scan incomplete or exceeds release policy | Stop promotion pending approved findings review; rebuild and re-evaluate as needed |
| Post-release smoke test fails | Restore the known-good version using the [release recovery design](08-release-engineering-patterns.md); retain required artifact and encryption key |

Execute negative tests only with owner approval on dedicated fixtures. Never disable encryption or public-access protection to bypass failure. Use Secrets Manager or scoped Parameter Store access for secrets, and never log secret values.

### Acceptance and operating cost
1. Reproduce existing Python build, download the exact artifact version and verify SHA-256 against the trusted record.
2. Deliberately fail a test, then prove that promotion is blocked even if files exist.
3. Test an unauthorized reader and a mismatched digest; both must fail. Later test cross-account decrypt and image scan gates in separately approved fixtures.
4. Retain sanitized evidence, remove only test-owned resources after review, and preserve required audit data.

Cost drivers: build time, NAT/endpoint hourly and data charges, storage/version retention, KMS calls and keys, logs, scans and image transfer. Do not provision a VPC, extra account or ECR just to finish the initial ZIP build. The cross-account and container routes are future extensions.

Additional official references: [GitHub connections](https://docs.aws.amazon.com/codepipeline/latest/userguide/connections-github.html), [CodeBuild environment](https://docs.aws.amazon.com/codebuild/latest/userguide/build-env-ref.html), [ECR lifecycle](https://docs.aws.amazon.com/AmazonECR/latest/userguide/LifecyclePolicies.html), [ECR scanning](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-scanning.html).

Official references: [CodeBuild VPC](https://docs.aws.amazon.com/codebuild/latest/userguide/vpc-support.html), [cross-account pipeline](https://docs.aws.amazon.com/codepipeline/latest/userguide/pipelines-create-cross-account.html), [ECR immutability](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-tag-mutability.html), [enhanced scanning](https://docs.aws.amazon.com/inspector/latest/user/ecr-integration.html), [S3 checksums](https://docs.aws.amazon.com/AmazonS3/latest/userguide/checking-object-integrity-upload.html).
