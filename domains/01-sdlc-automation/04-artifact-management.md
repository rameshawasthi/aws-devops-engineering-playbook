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

VPC-enabled CodeBuild does not receive a public IP on its build network interface. A route to an internet gateway alone is insufficient for public IPv4 endpoints; use authorized NAT egress where necessary. Private endpoints only cover the services they expose. For private ECR image operations, evaluate ECR API/Docker endpoints and S3 layer access, plus DNS, logs and other dependencies. Verify the actual source-fetch mechanism separately; do not assume connecting CodeBuild to a VPC makes GitHub private. Prefer managed build images for the initial exercise. A custom image needs its own patch, scan, dependency and provenance process; a persistent cache can introduce untrusted content.

S3 default encryption protects new objects at rest, but it does not establish authorization or integrity. For cross-account CodePipeline artifact access configure a customer-managed KMS key in the artifact Region, scoped S3 bucket permissions, destination role trust and permissions, and appropriate KMS key policy plus identity permissions. The pipeline role assumes the target action role; the service that actually retrieves artifacts must be authorized too. A write using SSE-KMS typically requires GenerateDataKey; multipart upload can require Decrypt as well. Never grant public access to resolve a denied build. Separate read, write, approve and deploy permissions. Use CodeArtifact origin controls and pinned dependencies where applicable.

For ECR use digest references for release identity, immutable tags (consider exclusions explicitly), and Inspector enhanced scanning where enabled. A scan result is input to a gate, not a gate itself; define allowed severity, exceptions and handling of pending/failed scans. A checksum detects mismatch relative to a trusted expected value; it is not a signature or proof of authorship. Do not treat S3 ETag as a universal MD5: multipart and SSE-KMS are counterexamples. Record commit, build ID, object version/digest, checksum and test outcome in a protected release record.

### Read-only implementation example
Use existing authorized resources and a configured Region; these commands do not provision anything.
```bash
: "${REGION:?Set approved Region}"
: "${BUILD_PROJECT:?Set approved project}"
: "${ARTIFACT_BUCKET:?Set approved bucket}"
aws codebuild batch-get-projects --names "$BUILD_PROJECT" --region "$REGION" \
  --query 'projects[].{role:serviceRole,vpc:vpcConfig,image:environment.image}'
aws s3api get-public-access-block --bucket "$ARTIFACT_BUCKET" --region "$REGION"
aws s3api get-bucket-encryption --bucket "$ARTIFACT_BUCKET" --region "$REGION"
aws s3api get-bucket-versioning --bucket "$ARTIFACT_BUCKET" --region "$REGION"
```
When using an approved ECR repository, inspect imageDigest with describe-images and compare it to the trusted release record. Do not print credentials or full environment variables. If an S3 request fails, distinguish endpoint connectivity from identity/bucket policy denial and KMS denial; check Region and exact object version before widening permissions.

### Acceptance and operating cost
1. Reproduce existing Python build, download the exact artifact version and verify SHA-256 against the trusted record.
2. Deliberately fail a test, then prove that promotion is blocked even if files exist.
3. Test an unauthorized reader and a mismatched digest; both must fail. Later test cross-account decrypt and image scan gates in separately approved fixtures.
4. Retain sanitized evidence, remove only test-owned resources after review, and preserve required audit data.

Cost drivers: build time, NAT/endpoint hourly and data charges, storage/version retention, KMS calls and keys, logs, scans and image transfer. Do not provision a VPC, extra account or ECR just to finish the initial ZIP build. The cross-account and container routes are future extensions.

Official references: [CodeBuild VPC](https://docs.aws.amazon.com/codebuild/latest/userguide/vpc-support.html), [cross-account pipeline](https://docs.aws.amazon.com/codepipeline/latest/userguide/pipelines-create-cross-account.html), [ECR immutability](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-tag-mutability.html), [enhanced scanning](https://docs.aws.amazon.com/inspector/latest/user/ecr-integration.html), [S3 checksums](https://docs.aws.amazon.com/AmazonS3/latest/userguide/checking-object-integrity-upload.html).
