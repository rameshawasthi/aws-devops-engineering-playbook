# Multi-account governance, encryption and secure delivery

**Status:** architecture and illustrative policy fragments only; no live IAM or compliance changes. Extends the [repository security policy](../../SECURITY.md).

## Business requirement
A fictional SaaS provider separates build, application, audit and recovery accounts. It requires temporary credentials, restricted artifacts, account-wide controls, patch evidence and independently recoverable copies of essential data.

```mermaid
flowchart TB
  I[External IdP] --> C[IAM Identity Center]
  C --> P[Account permission sets and ABAC]
  P --> W[Workload accounts]
  A[Security audit role] --> STS[AssumeRole]
  STS --> R[Member read-only roles]
  O[Organizations SCP] -. Permission ceiling .-> W
  O -. Permission ceiling .-> R
  G[Config and Firewall Manager] --> W
  G --> N[Central notifications]
  B[Build service role] --> S[Encrypted private artifact bucket]
  S --> D[Regional delivery and recovery copies]
```

## 1. Temporary identity, cross-account roles and ABAC
A source identity needs sts:AssumeRole permission for the destination role, and the destination role must trust that source principal. The role permissions determine permitted resource actions, subject to applicable boundaries, SCPs and explicit denies. Use IAM Identity Center for workforce access, external IdP groups assigned to accounts and permission sets, MFA and temporary sessions. Cognito is primarily for application identities, not the default AWS workforce administrator mechanism.

For an audit Lambda, use a dedicated security account where practical. Its execution role can assume only allowlisted member AuditReader roles. Each member role trusts the exact central role and allows only EC2 DescribeSecurityGroups and DescribeSecurityGroupRules (these describe actions require Resource "*" in the member account). Paginate all approved Regions/accounts, handle inaccessible accounts explicitly and never log temporary credentials.

### Reference design: multi-account network posture inventory

![Original multi-account network posture inventory architecture](../../architecture/diagrams/multi-account-network-posture-inventory.svg)

A fictional fulfillment and analytics platform runs scheduled read-only inventories from a dedicated security tooling account. EventBridge Scheduler invokes the collector, which assumes each allowlisted NetworkInventoryReader role and uses the temporary session to call EC2 Describe APIs. The collector stores sanitized, encrypted reports in a private S3 bucket. The management account remains a governance boundary, not a workload host. Record incomplete scans explicitly and never publish session credentials. This is a proposed design, not an executed lab.

The diagram is independently authored with custom symbols; it does not reproduce course graphics or claim to be an official AWS diagram. The illustrative role names in this figure are independent of the generic trust-policy example below.

Example destination trust policy using fictional account ID and role:
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"AWS": "arn:aws:iam::111122223333:role/CentralAudit"},
    "Action": "sts:AssumeRole"
  }]
}
```
Source identity policy must separately allow sts:AssumeRole on the exact member role ARN. For ABAC, map IdP attributes into session principal tags and use a permission-set policy condition comparing resource and principal tags. Example condition fragment for supported EC2 actions:
```json
{
  "StringEquals": {
    "ec2:ResourceTag/Team": "${aws:PrincipalTag/Team}"
  }
}
```
Enforce tag-on-create and restrict unauthorized changes to authorization tags; otherwise users can escalate privileges. Check action-specific condition-key support. Test matching, nonmatching and missing tags.

## 2. Organization guardrails and compliance
An SCP limits available permissions; it never grants access. A targeted explicit deny on audit-role modification, with an exception for a trusted administrator role using aws:PrincipalArn, can protect member-account roles. Test in a sandbox OU first; the trusted administrator still needs IAM permission. SCPs do not restrict management account principals or service-linked roles. A permissions boundary on the protected role itself does not stop other identities changing that role.

AWS Config records/evaluates supported resources. Use scoped required-tags and EC2 instance-profile rules with appropriate SSM Automation remediation. Recheck the missing state before writing a safe default; preserve an existing explicit choice and do not replace a valid profile. Remediation is reactive rather than a synchronous creation guardrail. Grant scoped PassRole only if needed.

For centrally mandated WAF, configure Firewall Manager administrator and prerequisites (Organizations/Config), select supported resources/Regions and automatic remediation policy. WAF handles web requests; GuardDuty detects threats; Config evaluates settings. They are not substitutes.

For S3 Block Public Access monitoring, deploy organization conformance packs or centralized event/compliance collection; protect recorders, rule/notification paths and central topic permissions. If the requirement is notification only, do not automatically modify bucket behavior. Distinguish four Block Public Access flags from effective public access. An aggregator provides visibility, not enforcement. GuardDuty findings can complement, not replace, exact configuration checks.

## 3. Encryption and secure artifacts
Private S3 access from CodeBuild uses its service role and signed requests; scope s3:GetObject to the approved artifact prefix, and kms:Decrypt if SSE-KMS is used. No hardcoded keys. Private EC2 instances can access S3 through a gateway endpoint and instance profile without internet/NAT; verify route table association, endpoint/bucket policies, DNS and other dependencies.

For shared encrypted AMIs, use a customer-managed key and encrypted snapshots, share the AMI with approved target accounts, and permit appropriate key use/grant creation for the target Auto Scaling service-linked role. Default AWS-managed EBS keys cannot be shared cross-account in this way. Restrict key policy and grants to intended roles/actions. Image Builder distribution remains a later extension.

For KMS rotation compliance, creation date is not evidence of last rotation. Automatic/on-demand rotation eligibility depends on key type. Use rotation history where supported (ListKeyRotations) and a governed migration record for manual key replacement; a custom periodic Config evaluation can flag overdue evidence and trigger notifications. Never delete old keys merely because aliases moved; historic ciphertext may still require them.

## 4. Replication and recovery
```mermaid
flowchart LR
  A[Source account versioned bucket] --> R[Source replication rule]
  R --> S[S3 assumes source replication role]
  S --> B[Destination account versioned bucket]
  K[Source and destination KMS policy] --> S
  D[Destination bucket policy] --> B
  B --> V[Independent restore test]
```
Enable versioning on both buckets. Source role trusts S3 and reads object versions; source bucket owns replication configuration. Destination bucket policy grants the source replication role required replication actions. For SSE-KMS select encrypted objects in the rule, permit source decrypt and destination encrypt with appropriate customer-managed destination key and policies. Existing objects require Batch Replication or separate migration. Replication is not a complete backup: test recovery, isolation, retention, delete-marker behavior and optional Object Lock separately.

Read-only checks (approved account and bucket):
```bash
aws sts get-caller-identity
aws s3api get-bucket-versioning --bucket "$TEST_BUCKET"
aws s3api get-bucket-replication --bucket "$TEST_BUCKET"
aws ec2 describe-security-groups --region ap-northeast-1
```

## 5. Patch governance
Patch baseline defines approved/rejected patches; AWS-RunPatchBaseline scans or installs on managed nodes; maintenance windows or Quick Setup patch policies define recurring execution. Supported Linux custom patch sources must include needed default and internal repositories; validate OS version, package signing and reachability. Stage dev before production, assess reboot impact, retain backup/rollback plan and inspect compliance after installation. Do not confuse a predefined baseline name with an executable SSM document.

## Evidence and troubleshooting
| Issue | Check | Acceptance |
|---|---|---|
| AssumeRole denied | Source policy, destination trust, SCP, boundary | Intended reader can inspect only authorized accounts |
| ABAC allows wrong team | Session tags, resource tags, action conditions | Other-team access denied |
| Missing compliance notification | Recorder, regional rule, topic and remediation permissions | Synthetic violation creates central alert |
| KMS denied | Key policy, grants, role and Region | Approved artifact or AMI decrypt works |
| Replication pending/failed | Versioning, source role, destination policy, KMS and metrics | New test object arrives; restore validated |
| Patch noncompliance | Managed-node status, baseline, repositories, schedule | Scan/install evidence and health verified |

Sprint 01 applies secure build roles and artifact controls first. Sprint 06 later adds audit, ABAC, organization controls, patching and replication. No organization policy, KMS grant or billable resource changes without approval. Costs include Config evaluations, WAF/Firewall Manager, KMS, storage/replication/transfer, logging and compute. Clean up only dedicated fixtures; preserve required data and audit evidence.

## Official references
- [Cross-account evaluation](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic-cross-account.html)
- [Identity Center ABAC](https://docs.aws.amazon.com/singlesignon/latest/userguide/abac.html)
- [SCPs](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html)
- [Firewall Manager prerequisites](https://docs.aws.amazon.com/waf/latest/developerguide/fms-prereq.html)
- [Config conformance packs](https://docs.aws.amazon.com/config/latest/developerguide/conformance-packs.html)
- [KMS rotation](https://docs.aws.amazon.com/kms/latest/developerguide/rotate-keys.html)
- [ASG encrypted volume keys](https://docs.aws.amazon.com/autoscaling/ec2/userguide/key-policy-requirements-EBS-encryption.html)
- [S3 gateway endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html)
- [Replication requirements](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication-requirements.html)
- [Encrypted object replication](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication-config-for-kms-objects.html)
- [Alternative patch sources](https://docs.aws.amazon.com/systems-manager/latest/userguide/patch-manager-alternative-source-repository.html)

## Verification of organization-wide controls

A fictional equipment service requires a reviewable evidence baseline for storage encryption, access and vulnerabilities. Use organization Config rules or conformance packs for evaluations, StackSets/Control Tower for recorder onboarding, and aggregation for visibility. Confirm recording is enabled in target accounts and Regions before relying on organization rules; a missing evaluation is not compliant. SCPs limit member-account authority but do not enable recorders or grant permissions. Protect audit resources without unintentionally blocking approved team-owned controls. Validate on a sandbox OU; no organization changes authorized.

For CloudFormation deployment, scope iam:PassRole to a specific service role and service, as well as the permitted stack operations and template paths. Once assigned, a stack service role may be used by later authorized stack operators even without their own PassRole; restrict who can operate those stacks. For S3 encryption policies distinguish default at-rest encryption from mandated customer-managed KMS keys. Inspect EBS encryption separately; existing unencrypted volumes require planned migration, not an in-place toggle.

Inspector coverage is not synonymous with OS login auditing. Current EC2 scanning supports hybrid agent-based and eligible agentless approaches; when agent-based coverage fails, verify SSM registration, agent, identity and endpoint connectivity. For login events collect authorized OS audit logs separately. For hardcoded credentials stop use, revoke/rotate according to incident procedure, remove them from code and assess history exposure. Never assume deletion from HEAD removes prior exposure.

Read-only check: `aws configservice describe-configuration-recorder-status --region "$REGION"` and `aws inspector2 list-coverage --region "$REGION"` with scoped authorized identity. For EC2 S3 AccessDenied, inspect instance profile, S3 policy, endpoint policy, KMS key and explicit denies; for overlapping VPC CIDRs evaluate PrivateLink service exposure instead of overlapping routed peering. For release storage controls see [protected supply chain](../01-sdlc-automation/04-artifact-management.md#protected-supply-chain-delivery-boundary-and-release-evidence).

Test missing recorder, denied role, synthetic noncompliance and alert delivery; remediation is a separate approved step. Costs include Config recording/evaluations, Inspector scanning, log retention and endpoint charges. No cloud controls executed.

[Config concepts](https://docs.aws.amazon.com/config/latest/developerguide/config-concepts.html) · [Organization conformance pack prerequisites](https://docs.aws.amazon.com/config/latest/developerguide/conformance-pack-organization-apis.html) · [Inspector EC2 scanning](https://docs.aws.amazon.com/inspector/latest/user/scanning-ec2.html).
