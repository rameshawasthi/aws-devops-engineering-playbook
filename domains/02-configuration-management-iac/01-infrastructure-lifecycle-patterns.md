# Infrastructure lifecycle: connectivity, account factory and storage operations

**Status:** proposed engineering patterns; no infrastructure provisioned.

## Business requirement
A fictional logistics platform needs a repeatable network edge, consistent account creation, disposable preview environments and predictable visibility of batch-produced files.

```mermaid
flowchart TB
  R[Reviewed infrastructure code] --> A[CloudFormation change set]
  R --> F[Control Tower AFT]
  A --> N[Dualstack ALB and private targets]
  A --> S[Dedicated preview bucket]
  S --> D[Authorized cleanup at stack deletion]
  F --> O[Governed workload account]
  U[External batch upload] --> B[Private S3 objects]
  E[Scheduled refresh] --> G[S3 File Gateway inventory]
  B --> G
  G --> C[SMB or NFS users]
```

## 1. IPv6 frontend with IPv4 backend
A dualstack ALB can accept IPv4 and IPv6 clients and forward to IPv4 targets. Assign IPv6 CIDRs to the VPC and ALB subnets, configure IPv6 routes appropriate to the scheme (internet-facing ALB requires public reachability), allow approved IPv6 ingress to the listener, and retain private application targets. DNS must resolve the required record types. A full IPv6 backend migration is not required.

CloudFormation property fragment, assuming existing subnet and security group parameters:
```yaml
Type: AWS::ElasticLoadBalancingV2::LoadBalancer
Properties:
  Type: application
  Scheme: internet-facing
  IpAddressType: dualstack
  Subnets: [!Ref PublicSubnetA, !Ref PublicSubnetB]
  SecurityGroups: [!Ref EdgeSecurityGroup]
```
Define HTTPS listener, certificate, target group and routes separately. Verify AAAA and A resolution and curl over both IP families from supported clients. If IPv6 fails, inspect subnet CIDRs, route tables, security group, DNS and client connectivity before changing backend addresses.

## 2. Account Factory for Terraform (AFT)
AFT automates account vending and customization on Control Tower. Its deployment inputs include optional feature flags; use documented configuration rather than inventing account request fields. The documented Enterprise Support option is `aft_feature_enterprise_support = true` for applicable environments. Check current support terms and AFT version before enabling: enrollment can affect billing and may require a management account support workflow. Do not apply this feature in the learning sandbox without explicit owner approval.

Review Terraform plan and versioned account requests; validate account provisioning, baseline controls and support enrollment separately. Troubleshoot failed provisioning via AFT execution logs, account status, role permissions and support eligibility. Do not confuse AWS Config conformance checks with purchasing or enrolling a support plan.

## 3. CloudFormation deletion and S3
DeletionPolicy controls whether CloudFormation attempts deletion or retains a resource. It does not force a nonempty S3 bucket to empty. Prefer Retain for valuable data. For explicitly disposable, stack-owned buckets, a Lambda-backed custom resource can clean up before bucket deletion: create dependency on the bucket, act on Delete only, verify exact allowlisted bucket identity, handle pagination, object versions and delete markers, and send the CloudFormation response on all code paths. Deny cleanup if ownership or authorization is uncertain; Object Lock and retention may prohibit deletion. No destructive cleanup code is supplied for shared buckets.

Read-only preview:
```bash
aws s3api list-object-versions --bucket "$APPROVED_PREVIEW_BUCKET" --max-items 20
aws cloudformation describe-stack-events --stack-name "$PREVIEW_STACK"
```
Test empty, nonempty, versioned and denied cases using disposable synthetic data. On failure inspect custom resource logs and stack events; do not remove protection to force deletion.

## 4. File Gateway cache inventory
A batch writer may place objects directly in S3; S3 File Gateway clients can see stale directory inventory until refresh. Schedule an EventBridge rule or Scheduler invoking a scoped Lambda/API call after the batch completes. RefreshCache is asynchronous and refreshes metadata, not all file contents. Record completion notification and verify a synthetic file appears through SMB/NFS. Do not assume the API request returning success means the directory is already updated.

Example (approved existing test file share only):
```bash
aws storagegateway refresh-cache --file-share-arn "$TEST_SHARE_ARN" --folder-list /reports --region ap-northeast-1
```
Grant storagegateway:RefreshCache for the intended share, check share/gateway health and avoid overlapping refreshes. Test one directory first; use completion events, retries and time limits. Replication or changing to Volume Gateway does not solve stale file inventory.

## Integration and operations
Sprint 02 will provision the first Lambda delivery resources with SAM/CloudFormation and validate change sets; the network edge, AFT and File Gateway are separate future exercises. Cost drivers include ALB hours/capacity, gateway host/storage, requests, account governance and support. Delete approved disposable resources; preserve state and valuable data.

## Official references
- [ALB configuration](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/application-load-balancers.html)
- [AFT feature options](https://docs.aws.amazon.com/controltower/latest/userguide/aft-feature-options.html)
- [S3 bucket resource](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-s3-bucket.html)
- [Custom resources](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/template-custom-resources.html)
- [RefreshCache API](https://docs.aws.amazon.com/storagegateway/latest/APIReference/API_RefreshCache.html)
- [Gateway monitoring](https://docs.aws.amazon.com/filegateway/latest/files3/monitoring-file-gateway.html)

## Governed self-service and stack recovery

A fictional engineering test platform provides approved isolated environments. Service Catalog publishes versioned products with launch constraints; service-managed StackSets distribute account baselines to selected OUs and Regions with automatic deployment. Control Tower lifecycle customization (CfCT or AFT according to the account workflow) manages account-specific baselines. These mechanisms complement rather than replace one another. Restrict direct provisioning paths and Region permissions if mandatory policy must be enforced.

```mermaid
flowchart LR
  R[Reviewed template] --> C[Catalog product version]
  C --> L[Scoped launch role]
  L --> E[Developer environment stack]
  O[Organization OU] --> S[Service-managed StackSet]
  S --> B[Member account baseline]
  E --> V[Change set and drift review]
  B --> V
```

Use nested stacks for reusable components and same-account/Region exports for shared network outputs; avoid coupling unrelated environments to an export that cannot be changed while imported. Review replacements before applying a change set. For instance bootstrap, cfn-init applies template metadata; cfn-hup can react to metadata changes when configured and running. Prefer immutable replacement where practical. For golden images publish approved regional AMI IDs through scoped Parameter Store paths; validate the image exists and is accessible in that Region before launch. Hybrid patching requires managed-node registration, agent/connectivity and approved maintenance windows.

Run `aws cloudformation describe-stack-events --stack-name "$STACK" --region "$REGION"` with authorized values. For UPDATE_ROLLBACK_FAILED, fix the blocking resource or permission first, then use ContinueUpdateRollback only with approval. Skipping eligible failed rollback resources is a last resort; reconcile their real state with the template before the next update. Do not skip blindly. Test an isolated failed update and document recovery; for StackSets inspect operation and stack-instance status, not only the parent result. Costs include provisioned resources, Config and patch infrastructure. Delete only disposable environments, respecting retention. No cloud exercise executed.

[Launch constraints](https://docs.aws.amazon.com/servicecatalog/latest/adminguide/constraints-launch.html) · [StackSet auto deployment](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/stacksets-orgs-manage-auto-deployment.html) · [Rollback recovery](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-updating-stacks-continueupdaterollback.html).
