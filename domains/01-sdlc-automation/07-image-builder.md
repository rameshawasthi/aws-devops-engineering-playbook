# EC2 Image Builder: immutable machine images

An Amazon Machine Image (AMI) is a reusable EC2 launch image. Image Builder automates image customization, testing and distribution. An image recipe identifies the base image and components; infrastructure configuration defines where the build runs; distribution configuration determines where the resulting image is made available. Image pipelines automate these operations.

```mermaid
flowchart LR
  B[Approved base AMI] --> R[Recipe and components]
  R --> I[Temporary build instance]
  I --> T[Security and functional tests]
  T -- Pass --> A[Versioned AMI]
  A --> D[Approved accounts/regions]
  D --> L[Launch template and ASG rollout]
  T -- Fail --> F[Investigate and stop]
```

A fictional enterprise maintains standardized Linux hosts. Bake patches and required agents into a tested AMI rather than configuring each server manually on boot. Immutable replacement improves repeatability, but AMI lifecycle and fleet rollout still need governance. Image Builder creates images; it does not automatically update every existing EC2 instance. Plan a launch-template update and a controlled Auto Scaling instance refresh. Retain the last known-good image and test recovery to it.

Later lab: verify region, approved base image and IAM, create a recipe and build/test components, review AMI ID and snapshot encryption, launch a temporary validation instance, test rollback and deregister only dedicated unused images after checking dependencies. Charges can include build instances, storage/snapshots, logging and distribution; no image build is authorized in this starter.

Reference: [EC2 Image Builder](https://docs.aws.amazon.com/imagebuilder/latest/userguide/what-is-image-builder.html) and [pricing](https://aws.amazon.com/image-builder/pricing/).
