# Code quality and Amazon CodeGuru

Code review identifies defects and maintainability issues before release; profiling measures runtime behavior. Amazon CodeGuru Reviewer historically automated recommendations for source code, while CodeGuru Profiler analyzes runtime performance. Do not confuse either with unit testing or dependency scanning.

AWS states that new CodeGuru Reviewer repository associations are unavailable from November 7, 2025. The new project therefore does not depend on it. Use reviewed PRs, unit tests, and later a selected static analyzer and dependency scanner. Evaluate current tool availability and licensing before adoption.

```mermaid
flowchart LR
  P[Pull request] --> U[Unit tests]
  P --> S[Static analysis - planned]
  P --> R[Human review]
  U --> G{Required checks}
  S --> G
  R --> G
  G -- Pass --> M[Owner-approved merge]
```

Enterprise scenario: a financial application must prevent risky changes. Define security and correctness gates, document exceptions with expiry, and avoid relying solely on a code quality score. Test the gate by introducing a harmless failed assertion on an isolated branch. Do not send proprietary code to a scanner without authorization.

References: [CodeGuru Reviewer availability notice](https://aws.amazon.com/codeguru/reviewer/faqs/), [CodeGuru Profiler](https://aws.amazon.com/codeguru/profiler/faqs/).
