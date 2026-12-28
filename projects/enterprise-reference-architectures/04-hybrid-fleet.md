# E04 — Governed image and hybrid fleet lifecycle

A fictional factory runs cloud autoscaling workers and on-premises/other-cloud application VMs. Platform engineers must replace stateless servers with tested images and apply approved in-place settings to long-lived servers. Apply [infrastructure lifecycle](../../domains/02-configuration-management-iac/01-infrastructure-lifecycle-patterns.md) and [Image Builder](../../domains/01-sdlc-automation/07-image-builder.md).

![AWS icons showing CloudFormation, Image Builder, launch lifecycle and hybrid Systems Manager](../../architecture/diagrams/enterprise/governed-hybrid-fleet.svg)

## Numbered flow

1. Review CloudFormation change sets. Nested stacks compose dependencies; StackSets distribute across authorized accounts/Regions. Do not assume cross-Regional order; orchestrate dependencies explicitly. A custom resource provider handles Create/Update/Delete idempotently and sends required JSON response to the presigned ResponseURL before timeout, not merely a Lambda return. Do not log URL. For UPDATE_ROLLBACK_FAILED resolve blocking resource/permission, continue rollback; skip resources only as last resort and reconcile drift.
2. Image Builder recipe/components, build/test infrastructure and distribution settings create tested AMIs. Verify AMI sharing/copy and encrypted snapshot/key access for destination accounts/Regions. Sharing Image Builder resources through RAM alone is not AMI sharing. Keep known-good image.
3. Distribution can create a launch template version referencing new AMI. Pin intended version after approval. Template version update does not automatically replace existing instances; use controlled instance refresh or CloudFormation rolling update. For ECS EC2 use ECS-optimized AMI, ECS_CLUSTER configuration, instance role, connectivity and verified agent. Recover deleted AMI from viable trusted source before updating ASG.
4. Configure rolling updates with resource signals, adequate pause and minimum healthy capacity. cfn-signal reflects real bootstrap/health exit status, not merely VM launched.
5. Service Catalog governed self-service uses reviewed product and scoped launch role. Restrict direct API bypass; Config/drift detection identifies changes. StackSets can deploy scheduled nondestructive EBS candidate tagging jobs. Observe detach timestamps, not volume creation time; tag for human review, not auto-delete.
6–7. Systems Manager: EC2 profile for cloud nodes; hybrid activation and agent for on-premises/other-cloud VMs. Verify outbound connectivity and endpoint/DNS availability. Use Session Manager and audited access instead of inbound SSH when appropriate. State Manager applies desired configuration; Patch Manager baselines, maintenance windows and explicit reboot approval control patching. For Windows domain join, check DNS/AD reachability and scoped association role. CloudFormation metadata + cfn-init/cfn-hup is another option; amended user data need not rerun on existing instances.

## Practical ASG CloudFormation fragment

    UpdatePolicy:
      AutoScalingRollingUpdate:
        MinInstancesInService: 1
        MaxBatchSize: 1
        PauseTime: PT15M
        WaitOnResourceSignals: true

Illustrative values only, apply as ASG resource attribute after capacity/health/timeout review. Configure appropriate resource signals including CreationPolicy for initial creation if applicable. Suspend interfering scaling processes if needed. Verify rollback. For a long-lived VM prefer managed desired configuration over arbitrary user-data changes.

Acceptance: reviewed image ID, template version, bootstrap signals, patch compliance and approved reboot; simulate failed signal, expired activation, missing role and failed association. Test restored previous version with healthy service. Read-only: aws cloudformation describe-stack-events --stack-name "$STACK" --region "$REGION"; aws ssm describe-instance-information --region "$REGION". Verify authorized account first.

Troubleshooting: callback timeout → provider logs, ResponseURL egress; missing signal → bootstrap and pause; disconnected node → agent, role, DNS/firewalls; failed refresh → health/quota. Costs: builds, snapshots, extra instance capacity, SSM features, endpoints and directory. Remove only dedicated test activation/nodes, stale test AMIs after reference checks and snapshots after retention review. **Design only.**

References: [custom resource response](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/crpg-ref.html), [UpdatePolicy](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-attribute-updatepolicy.html), [Image Builder templates](https://docs.aws.amazon.com/imagebuilder/latest/userguide/dist-using-launch-template.html), [SSM hybrid activation](https://docs.aws.amazon.com/systems-manager/latest/userguide/activations.html), [State Manager](https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-state.html), [ASG refresh](https://docs.aws.amazon.com/autoscaling/ec2/userguide/asg-instance-refresh.html).
