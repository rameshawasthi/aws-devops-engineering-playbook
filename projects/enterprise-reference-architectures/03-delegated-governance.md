# E03 — Delegated governance and least-privilege onboarding

A fictional industrial group acquires subsidiaries. Workforce identities are centralized, application teams remain accountable for their resources, and a security team needs regional and organization-wide visibility. Extend [governance patterns](../../domains/06-security-and-compliance/01-multi-account-governance-patterns.md).

![AWS icons for organization, delegated Security Hub CSPM, GuardDuty and member accounts](../../architecture/diagrams/enterprise/delegated-security-governance.svg)

## Design and staged setup

1–2. Establish Organizations, OUs and Control Tower baseline. Account Factory Customization uses a reviewed Service Catalog product blueprint and trusted hub access role. Existing invited accounts need explicitly established access roles: the default OrganizationAccountAccessRole is not automatically created for an invitation. Confirm baseline and Region before enrollment and delegation.
3. In Security Hub CSPM central configuration use delegated administrator, home Region and linked Regions, and associate a policy enabling standards/controls with approved OUs or root. Local auto-enable is not the central-policy mechanism. Configure GuardDuty independently per relevant Region and protection plan (or supported organization declarative policy); sample findings validate routing.
4–6. Record applicable resources with Config; deploy rules/conformance packs and separately authorized remediation roles. Config aggregator provides compliance visibility, Security Hub CSPM provides findings, GuardDuty detects threat signals. Detective mechanisms are eventual; prevention needs the underlying API boundary.
7. External SAML IdP authenticates; SCIM provisions identities/groups; Identity Center permission sets authorize account access. Security staff get delegated account assignment; developers get workload assignments. Deprovision and consider session duration.

| Risk | Preventive boundary | Detective/response evidence |
|---|---|---|
| Unapproved services/geography | SCP allow at every ancestor; explicit deny prevails. RequestedRegion with tested global-service exceptions is not data residency enforcement. | Last-accessed evidence plus CloudTrail, review required dependencies. |
| Member root / production IAM | Test scoped principal exceptions with protected assumption path. SCP restricts member roots but not management account principals or service-linked roles. | Denied user, allowed break-glass path; IAM must separately grant actions. |
| Public or HTTP S3 access | Block Public Access; explicit bucket Deny for insecure transport, review service-to-service exceptions. | Config SSL-only rule; preserve existing bucket policy during remediation. |
| Unencrypted RDS / licensing | Approved encrypted templates and dedicated-host constraints. Dedicated Instance is not Dedicated Host. | Config detective encryption/tenancy checks; approved encrypted restore/migration, not assumed in-place encryption. |
| Public EC2 IP / IMDSv1 | Restrict EIP association and other public exposure paths; require IMDSv2 via supported launch/default/control settings. | Config detection; scoped modification/quarantine; avoid destructive auto-termination. |
| Secrets / temporary identities | Environment-specific role, secret and KMS policy; OIDC issuer/audience/subject conditions and scoped S3 access. | Verify unrelated identity denied; rotation, audit. |
| Client certificate trust | Regional API Gateway custom domain with versioned PEM truststore; disable default execute-api endpoint. | mTLS trusted/untrusted cert tests; separate app authorization. |
| Data discovery cost | Macie scope/classification approved by risk owner. | Record exclusions, schedule and findings; never blindly disable detection. |
| FinOps actions | Allow EC2 stop only on permitted tagged resources with supported condition keys. | Verify production denial, tag protection, approved nonprod operation. |

Never experiment on organization root; removing FullAWSAccess without a replacement can block all members. An SCP never grants an IAM permission.

Read-only checks under appropriate sandbox organization/member roles:

    aws organizations list-policies-for-target --target-id "$TEST_OU" --filter SERVICE_CONTROL_POLICY
    aws configservice describe-compliance-by-config-rule --region "$REGION"

Acceptance: disposable member receives intended policy/findings, only delegated role sees central findings, approved actions succeed and denied actions fail, global dependencies work, management recovery path verified. Missing findings: Region/recorder/enrollment/control status. Access denied: IAM, SCP ancestors, boundaries/session and resource policy. Costs: recordings/evaluations, findings/protection plans, Macie analysis, logs and KMS. Roll back staged policy with recovery access; remove test assignments/resources without affecting organization baseline. **Proposal, no account changes.**

References: [Security Hub central configuration](https://docs.aws.amazon.com/securityhub/latest/userguide/start-central-configuration.html), [GuardDuty organization policies](https://docs.aws.amazon.com/guardduty/latest/ug/guardduty-organization-policies.html), [SCP evaluation](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps_evaluation.html), [Account Factory Customization](https://docs.aws.amazon.com/controltower/latest/userguide/af-customization-page.html), [Config conformance packs](https://docs.aws.amazon.com/config/latest/developerguide/conformance-packs.html), [API Gateway mTLS](https://docs.aws.amazon.com/apigateway/latest/developerguide/rest-api-mutual-tls.html).
