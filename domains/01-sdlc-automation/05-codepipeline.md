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
