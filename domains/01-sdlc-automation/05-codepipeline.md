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

A stage groups actions. Actions invoke providers for source, build, test, deployment, approval or other supported categories. CodePipeline itself is not the compiler or test runtime. Prefer a supported action or CodeBuild script before creating a custom action type. When an external system cannot be integrated that way, a custom job worker can poll for jobs, acknowledge a job, process the input artifacts, publish the required output artifacts and report success or failure to the pipeline. Design idempotency around a job/execution identifier, bounded retries, timeout, restricted permissions and auditable status. Do not report success until the external operation actually succeeds. Separate worker privileges from pipeline and deployment privileges.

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

For the AWS path, follow [LAB-S01-01](labs/01-codebuild-cloudwatch.md) first. Then integrate the repository's existing buildspec with a dedicated source/build pipeline and a scoped role. For the Jenkins path, use this illustrative declarative Jenkinsfile on a dedicated non-production agent labeled python-lab, with Python 3.10+ installed and Pipeline plugins configured. It runs validation only; no AWS credentials or deployments are required.

```groovy
pipeline {
    agent { label 'python-lab' }
    options { timeout(time: 15, unit: 'MINUTES') }
    stages {
        stage('Test') {
            steps { sh 'python3 -m unittest discover -s tests -v' }
        }
        stage('Package') {
            steps {
                sh 'python3 scripts/package.py'
                sh 'python3 scripts/verify_artifact.py'
            }
        }
    }
}
```

Configure a Pipeline from SCM with an isolated agent and reviewed source. The example is not installed in the repository and has not been run in Jenkins. Capture the same commit ID, command exit status and artifact checksum in both platforms; a deliberate failing test in a disposable branch must prevent packaging. Do not treat a successful local command as a cloud or Jenkins validation. For production, persist output to a protected artifact store and use an independent release identity and approval; follow [artifact management](04-artifact-management.md).

### Enterprise applications

- **AWS delivery platform:** choose CodePipeline plus CodeBuild for the initial source/build increment. Keep staging and production promotion separate, with the previously designed release evidence and rollback controls.
- **Hybrid monitoring:** for a fictional VMware/AWS/OCVS monitoring environment, use a versioned Zabbix template and Grafana dashboard JSON. Validate syntax and schema, reject missing data sources, run inventory and metric checks against authorized non-production data, approve the exact version and import only to a test instance first. A private Jenkins agent is an option when custom runners or network access are needed; CodeBuild VPC access is an alternative where connectivity permits. Never store platform passwords or internal addresses in public examples. Keep previous validated exports and rehearse restoration before production promotion.

### Troubleshooting and acceptance

| Symptom | Investigate |
|---|---|
| Source action not triggered | Connection status, repository/branch filter, webhook or event delivery |
| CodePipeline access denied | Action role trust, IAM scope, S3 bucket and KMS key policies |
| Custom action stays in progress | Worker reachability, polling/acknowledgment, timeout, result API, correlation ID |
| Jenkins job queued | Agent online status, matching label, executors and capacity |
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

Independent checks can execute concurrently when compatible executors are available. For example, hypothetical checks lasting six and four minutes take ten minutes sequentially, or approximately six minutes in parallel, excluding scheduling, checkout and startup overhead. Do not parallelize a deployment with its prerequisite checks. The following alternative to the earlier sequential example demonstrates fan-out/fan-in without deploying resources.

```groovy
pipeline {
    agent none
    options { timeout(time: 15, unit: 'MINUTES') }
    stages {
        stage('Independent checks') {
            parallel {
                stage('Unit tests') {
                    agent { label 'python-lab' }
                    steps { sh 'python3 -m unittest discover -s tests -v' }
                }
                stage('Syntax validation') {
                    agent { label 'python-lab' }
                    steps { sh 'python3 -m compileall -q app scripts tests' }
                }
            }
        }
        stage('Package') {
            agent { label 'python-lab' }
            steps {
                sh 'python3 scripts/package.py'
                sh 'python3 scripts/verify_artifact.py'
            }
        }
    }
}
```

Use a Pipeline from SCM pinned to the same reviewed revision with default checkout enabled, two available Linux agents labeled python-lab and Python 3.10+. Capture checked-out commit IDs and timestamps for each branch. Verify overlap, then introduce a failing check in a disposable branch and confirm Package is skipped. If the branches appear sequential, inspect matching labels, busy executors, provisioning time and queue state. In a hybrid monitoring scenario, independent dashboard JSON and template syntax checks can run on separate isolated agents before a shared integration test and approval. This example is illustrative, not a Jenkins-validated run. Do not provision EC2 agents without cost and security approval.

References: [Jenkins agents](https://www.jenkins.io/doc/book/using/using-agents/), [Declarative Pipeline syntax](https://www.jenkins.io/doc/book/pipeline/syntax/), [Controller isolation](https://www.jenkins.io/doc/book/security/controller-isolation/), [EC2 agent plugin](https://plugins.jenkins.io/ec2/).

### Official references

- [CodePipeline action types](https://docs.aws.amazon.com/codepipeline/latest/userguide/actions.html)
- [CodePipeline custom actions](https://docs.aws.amazon.com/codepipeline/latest/userguide/actions-create-custom-action.html)
- [CodePipeline IAM](https://docs.aws.amazon.com/codepipeline/latest/userguide/security_iam_service-with-iam.html)
- [CodePipeline pricing](https://aws.amazon.com/codepipeline/pricing/)
- [Jenkins Pipeline](https://www.jenkins.io/doc/book/pipeline/)
- [Jenkins agents](https://www.jenkins.io/doc/book/using/using-agents/)
- [Jenkins security](https://www.jenkins.io/doc/book/security/)
- [Jenkins architecture and scaling](https://www.jenkins.io/doc/book/architecting-for-scale/)
