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
