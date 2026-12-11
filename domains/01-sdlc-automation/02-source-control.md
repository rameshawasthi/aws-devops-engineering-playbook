# Source control and reviewed releases

Git is distributed version control. A commit records a snapshot and parent history; a branch names a moving line of commits. GitHub hosts repositories and pull requests. A PR lets a reviewer inspect a change before merging it.

```mermaid
flowchart LR
  A[Main commit] --> B[Feature branch]
  B --> C[Small commits]
  C --> D[Pull request and checks]
  D --> E[Owner-approved merge]
```

For a fictional API team, require reviews and passing tests on the main branch. Branch protection is a proposed owner-controlled configuration, not an applied setting. Do not expose cloud credentials to forked PRs. Prefer GitHub App connections or short-lived credentials over personal access keys.

```sh
git switch -c feature/sprint-01-example
git status
git diff
# Stage only files reviewed for secrets and proprietary material.
git add app/handler.py tests/test_handler.py
git diff --cached
git commit -m "feat: add health response validation"
git push -u origin feature/sprint-01-example
```

Use the GitHub UI to create a PR and inspect checks. Never merge before approval. If a published commit is defective, prefer a reviewed revert over rewriting shared history.

AWS CodeCommit is a managed Git option; AWS announced its return to general availability on 2025-11-24. GitHub is chosen here for portfolio visibility and collaboration. A separate AWS CodeConnections authorization is required for AWS pipeline access; ChatGPT GitHub access does not grant AWS access.

References: [AWS CodeCommit announcement](https://aws.amazon.com/blogs/devops/aws-codecommit-returns-to-general-availability/), [GitHub connections](https://docs.aws.amazon.com/codepipeline/latest/userguide/connections-github.html), [Git documentation](https://git-scm.com/docs).
