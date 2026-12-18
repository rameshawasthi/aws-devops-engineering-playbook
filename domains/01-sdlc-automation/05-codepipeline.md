# AWS CodePipeline: orchestrating releases

CodePipeline coordinates actions and stages. CodeBuild executes commands; CodePipeline decides when to execute each action and how to pass artifacts. GitHub via AWS CodeConnections is the proposed source. The source action's provider identifier may still be `CodeStarSourceConnection` even though the service is called CodeConnections.

```mermaid
flowchart LR
  G[GitHub main] --> C[CodeConnections source]
  C --> B[CodeBuild test/package]
  B --> S[Staging deploy]
  S --> V[Smoke tests]
  V --> A{Manual approval}
  A -- Approve --> P[Production-like sandbox deploy]
  A -- Reject --> X[Stop]
  P --> M[Health alarms]
  M -- Failure --> R[Rollback]
```

Start with source/build only; configure the CodeBuild project source and artifact types as `CODEPIPELINE` when integrated. A standalone GitHub CodeBuild project uses different source/artifact settings. Keep the first lab independent or create a separately configured project later. Keep artifact bucket private, encrypted and versioned; restrict source connection to the selected repository, pipeline role to the build project and artifact locations, and approval to an independent authorized identity. Avoid rebuilding on promotion; track the source revision and artifact checksum.

Read-only inspection once a pipeline exists:

```sh
aws codepipeline get-pipeline-state --name demo-delivery --region ap-northeast-1
aws codepipeline list-pipeline-executions --pipeline-name demo-delivery --region ap-northeast-1
```

Failure analysis: inspect the failed stage, action execution details, CodeBuild logs or deployment events. A manual approval rejection must block downstream deployment. Rollback is not implied by a pipeline failure; design deployment-specific rollback and verify service health. For cross-account releases, plan separate roles and KMS/S3 permissions. No pipeline has been provisioned yet.

References: [GitHub source](https://docs.aws.amazon.com/codepipeline/latest/userguide/connections-github.html), [CodeBuild action](https://docs.aws.amazon.com/codepipeline/latest/userguide/action-reference-CodeBuild.html), [Approvals](https://docs.aws.amazon.com/codepipeline/latest/userguide/approvals.html).

## Selecting the CI/CD control plane

**Status:** proposed engineering design; no AWS or Jenkins deployment validated.  
**Business problem:** a fictional platform team must deliver applications to AWS and validate monitoring configuration for a private VMware estate. It needs predictable delivery, access isolation, audit evidence and bounded operational overhead.

![Original diagram comparing AWS-managed and self-managed CI/CD control planes](../../architecture/diagrams/cicd-control-plane-selection.svg)

The diagram is an original schematic, not vendor artwork. The release contract is independent of the selected scheduler: review source, test the exact revision, retain an immutable artifact, validate staging, obtain authorization, promote and verify recovery.

| Decision dimension | CodePipeline with CodeBuild | Self-managed Jenkins |
|---|---|---|
| Control plane | AWS operates orchestration infrastructure | Team operates controller, plugins, upgrades and recovery |
| Execution | Separate action providers; CodeBuild runs commands | Agents execute jobs defined by the Jenkinsfile |
| Extensibility | AWS/partner integrations; custom action workers where needed | Plugins, shared libraries and custom agents |
| Identity | IAM service/action roles, scoped source connection | Jenkins authorization and credentials plus separate scoped cloud identities |
| Private network | Place build/action workers where routing and DNS permit | Place isolated agents near approved private targets |
| Reliability | Service-managed orchestration; dependencies still require monitoring | Capacity, queue, controller storage, backups and restore tests are team-owned |
| Cost | Pipeline type and action usage plus builds, artifacts, logs and networking | No Jenkins core license fee; compute, storage, backup, networking and engineering labor |

Select CodePipeline when AWS integration and reduced controller operations dominate. Select Jenkins when existing supported plugins, specialized build runtimes or heterogeneous deployment targets justify operating it. Network reachability alone does not mandate Jenkins: CodeBuild can also be configured for VPC access. A hybrid option is CodePipeline orchestration with an approved external worker. Compare support and security before choosing an integration.

### Native actions versus custom workers

A stage groups actions. Supported action categories include Source, Build, Test, Deploy, Approval and Invoke. CodePipeline itself is not the compiler or test runtime. Actions in one stage with the same `runOrder` are eligible to run in parallel; a higher `runOrder` waits for the earlier action group. Independent checks can use separate CodeBuild projects before one packaging action. Provider capacity and artifact dependencies still matter; this is not the same as concurrent pipeline executions.

| Example action | Provider | Run order within its stage |
|---|---|---:|
| Unit tests | CodeBuild | 1 |
| Syntax validation | CodeBuild | 1 |
| Package verified revision | CodeBuild | 2 |

For this example all three actions consume the same source artifact. The package action runs only once both mandatory checks succeed; the output is the release artifact. Configure separate projects/buildspec overrides only if needed; this playbook's existing buildspec combines tests and packaging for its first lab.

Prefer a supported action or CodeBuild script before registering a custom action type. An external worker uses `PollForJobs` and `AcknowledgeJob`, then processes the artifacts after the job is successfully claimed. If another worker claimed it, do not execute it again. Publish any required output and call `PutJobSuccessResult` without a continuation token only when finished; on failure call `PutJobFailureResult`. A success callback with a continuation token checkpoints ongoing work rather than completing the action. Apply idempotency to the external operation, bounded retries, timeout, restricted permissions and audit correlation. Some job APIs require wildcard resource scope; isolate the worker role and limit its actions and other resources according to the [permissions reference](https://docs.aws.amazon.com/codepipeline/latest/userguide/permissions-reference.html). Never log temporary artifact credentials. Separate worker permissions from the pipeline and deployment identities.

```mermaid
flowchart TD
  P[CodePipeline custom action] --> W[Authorized worker polls and acknowledges job]
  W --> T[Run approved external validation]
  T --> Q{Validation passed?}
  Q -- Yes --> A[Publish required output and report success]
  Q -- No --> F[Report failure and retain diagnostics]
  A --> N[Next pipeline stage]
  F --> S[Stop release and investigate]
```

### Practical comparison: same workload, different orchestrators

Use the existing Python starter rather than duplicating the application. First run these offline commands at the repository root (Python 3.10+):

```sh
python3 -m unittest discover -s tests -v
python3 scripts/package.py
python3 scripts/verify_artifact.py
```

For the AWS path, follow [LAB-S01-01](labs/01-codebuild-cloudwatch.md) first. Then configure a separate CodeBuild project with source and artifacts set to `CODEPIPELINE` and use the [existing buildspec](../../buildspec.yml). The pipeline source action must deliver the reviewed revision; the buildspec runs tests before packaging and emits `dist/service.zip` and its checksum (artifact paths relative to the build workspace). Record the source revision from the pipeline execution and compare the emitted SHA-256. Protect artifact storage and separate pipeline and build roles.

For Jenkins, use the distributed example below instead of maintaining a second copy of the application or a competing sequential Jenkinsfile. A pipeline failure must block downstream release; do not confuse local success with deployed validation.

### Enterprise applications

- **AWS delivery platform:** choose CodePipeline plus CodeBuild for the initial source/build increment. Keep staging and production promotion separate, with the previously designed release evidence and rollback controls.
- **Hybrid monitoring:** for a fictional VMware/AWS/OCVS monitoring environment, use a versioned Zabbix template and Grafana dashboard JSON. Validate syntax and schema, reject missing data sources, run inventory and metric checks against authorized non-production data, approve the exact version and import only to a test instance first. A private Jenkins agent is an option when custom runners or network access are needed; CodeBuild VPC access is an alternative where connectivity permits. Never store platform passwords or internal addresses in public examples. Keep previous validated exports and rehearse restoration before production promotion.

### Troubleshooting and acceptance

| Symptom | Investigate |
|---|---|
| Source action not triggered | Connection status, repository/branch filter, webhook or event delivery |
| CodePipeline access denied | Action role trust, IAM scope, S3 bucket and KMS key policies |
| Custom action stays in progress | Worker reachability, polling/acknowledgment, timeout, result API, correlation ID |
| Jenkins job queued or parallel branches run serially | Agent online status, matching labels, eligible executors and provisioning delay |
| Checkout verification fails | Expected SHA, SCM revision, branch movement and job configuration |
| Jenkins plugin fails after upgrade | Compatibility, security advisories, controlled upgrade and tested recovery |
| Different artifact hashes | Compare exact revision, runtime, dependencies and packaging determinism |
| Private target unreachable | DNS, routing, firewall, TLS trust and service authorization from the actual runner |

Acceptance: passing and failing runs on the same reviewed workload; no packaging after failed tests; inspectable execution logs and artifact checksum; no unauthorized deployment; restore a known-good configuration in the sandbox. These are planned checks, not observed outcomes.

Use short-lived credentials, least privilege, isolated agents, reviewed plugin allowlists, secure secret storage, controller backup and restore testing, and bounded log retention. Review pipeline, build, storage, encryption and private-network charges before provisioning. For Jenkins, include patching, backups, compute and operational labor. Clean up only dedicated lab resources after approval.


### Distributed Jenkins execution on EC2

A self-managed Jenkins installation can place the controller on an EC2 instance and distribute execution to static or dynamically provisioned agents. The controller owns scheduling, configuration and queue state; an agent supplies executors (concurrent execution slots). Labels match workloads to compatible agents. Prefer zero executors on the controller's built-in node and begin with one executor per isolated agent. An EC2 agent plugin can provision capacity on demand; it is optional and requires scoped provisioning permissions, a compatible image and connectivity. Protect controller storage and backups, restrict inbound connectivity and agent privileges, and monitor queue duration, agent availability and resource saturation. Additional agents improve execution capacity, not controller availability.

```mermaid
flowchart TD
  G[Reviewed Git revision] --> C[EC2 Jenkins controller - queue and scheduling]
  C --> U[Agent A - unit tests]
  C --> V[Agent B - independent syntax checks]
  U --> J{Both checks pass?}
  V --> J
  J -- Yes --> P[Agent - package verified revision]
  J -- No --> F[Stop and retain evidence]
```

Independent checks can execute concurrently when compatible executors are available. For instance, hypothetical checks lasting five, ten and eight minutes take 23 minutes sequentially or ten minutes ideally in parallel (about 56.5% shorter). Startup, checkout and queue time reduce the benefit; these durations are not benchmark results. Do not parallelize deployment with required checks.

| Term | Meaning |
|---|---|
| Node / agent | Execution environment / process that runs work on it |
| Executor | Concurrent work slot on a node |
| Label | Capability selector for eligible agents |
| Workspace | Job-local directory for checkout and outputs |
| Jenkinsfile | Version-controlled pipeline definition |
| Plugin / shared library | Integration extension / reusable pipeline logic |

#### Optional Jenkins sandbox exercise

Use the [version-controlled example Jenkinsfile](../../projects/01-cicd-delivery-platform/examples/Jenkinsfile), which is deliberately outside the repository root and never deploys. It runs independent unit and syntax checks, then packages once and archives both the ZIP and checksum. It fails closed if a checkout is not the expected full Git commit. It is reviewed against Declarative Pipeline syntax, not executed on a Jenkins controller.

1. With owner approval, configure a dedicated **trusted** Pipeline from SCM job using the example's exact path `projects/01-cicd-delivery-platform/examples/Jenkinsfile`. Pin/review the SCM configuration and Jenkinsfile revision before running. Disallow untrusted PR code on privileged agents; this job is not a security boundary against a malicious Jenkinsfile.
2. Prepare at least two isolated Linux agents with the label `python-lab`, each with Git, Python 3.10+ and an available executor. Use dedicated disposable workspaces; the example deletes its current workspace before each checkout. Configure maintained Pipeline, Git and credentials plugins as needed. Keep built-in controller executors at zero. No AWS credentials are needed for these checks.
3. Supply the full reviewed 40-character lowercase Git SHA as `EXPECTED_COMMIT` (on first setup, Jenkins may need to load the parameter definition before a parameterized run). Each agent checks out SCM and verifies its revision before executing repository commands. A changed/mismatched revision must fail rather than package a different commit.
4. Inspect stage start/end times and commit IDs. The two branches should overlap if two eligible executors are free. The Package stage is eligible only after both succeed. Confirm the archived ZIP and checksum exist; verify the checksum after retrieval.
5. In a dedicated disposable revision, introduce a harmless failing assertion, set the matching expected SHA, and verify Package is skipped and no new artifacts are archived. Separately supply a different or empty SHA to verify checkout rejection. These tests remain unexecuted in Jenkins.
6. Restrict artifact access and build retention. Jenkins build archives are useful lab evidence, not an immutable trusted production artifact repository or proof of authenticity. For deployment, publish to approved protected storage and bind approval to the exact version and trusted hash as described in [artifact management](04-artifact-management.md). Remove only dedicated lab jobs/agents and associated resources after approval.

For the fictional monitoring project, parallelize permitted Grafana JSON and Zabbix template checks before a non-production integration test. Compare VM inventory and metric semantics with authorized sources; valid JSON alone is not evidence of accurate monitoring. Record previous validated configuration, approval and restore evidence. Do not deploy or provision EC2 agents until security and cost are approved.

**Original interview scenario:** an AWS-first team must validate a configuration against a private system before promotion. Which control plane would you choose? Start with CodePipeline and VPC-enabled CodeBuild if connectivity and the required tooling fit; use Jenkins where existing plugin/runtime requirements justify its operational burden, or a custom action when a supported provider cannot meet the requirement. Explain execution isolation, revision verification, failure gating, release approval, auditability and cost—not only tool names.

### Official references

- [CodePipeline action types](https://docs.aws.amazon.com/codepipeline/latest/userguide/actions.html)
- [Action run order](https://docs.aws.amazon.com/codepipeline/latest/userguide/action-requirements.html)
- [CodeBuild action reference](https://docs.aws.amazon.com/codepipeline/latest/userguide/action-reference-CodeBuild.html)
- [CodeBuild VPC connectivity](https://docs.aws.amazon.com/codebuild/latest/userguide/vpc-support.html)
- [CodePipeline custom actions](https://docs.aws.amazon.com/codepipeline/latest/userguide/actions-create-custom-action.html)
- [CodePipeline IAM](https://docs.aws.amazon.com/codepipeline/latest/userguide/security_iam_service-with-iam.html)
- [CodePipeline pricing](https://aws.amazon.com/codepipeline/pricing/)
- [Jenkins Pipeline](https://www.jenkins.io/doc/book/pipeline/)
- [Jenkins agents](https://www.jenkins.io/doc/book/using/using-agents/)
- [Declarative Pipeline syntax](https://www.jenkins.io/doc/book/pipeline/syntax/)
- [Controller isolation](https://www.jenkins.io/doc/book/security/controller-isolation/)
- [Workspace cleanup](https://www.jenkins.io/doc/pipeline/steps/workflow-basic-steps/)
- [Archive artifacts](https://www.jenkins.io/doc/pipeline/steps/core/)
- [EC2 agent plugin](https://plugins.jenkins.io/ec2/)
- [Jenkins security](https://www.jenkins.io/doc/book/security/)
- [Jenkins architecture and scaling](https://www.jenkins.io/doc/book/architecting-for-scale/)
