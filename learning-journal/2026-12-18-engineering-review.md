# Engineering review — CI/CD control plane selection

Date: 2026-12-18 JST. Design and local assistant validation; not a user-run Jenkins or AWS lab.

## Deliverables and decisions

- Extend the [canonical CodePipeline tutorial](../domains/01-sdlc-automation/05-codepipeline.md#selecting-the-cicd-control-plane), rather than duplicating existing foundations.
- Compare managed orchestration, custom workers and self-managed distributed execution. Use the [original SVG](../architecture/diagrams/cicd-control-plane-selection.svg) as the high-level decision diagram.
- Use the [optional Jenkinsfile](../projects/01-cicd-delivery-platform/examples/Jenkinsfile) with clean dedicated workspaces, full revision verification, parallel tests/syntax checks and archived package evidence. The application and buildspec are unchanged.
- Connect the design to a fictional hybrid monitoring configuration workflow: independent checks, authorized non-production validation, approval and known-good restore. No actual environment information is included.

## Local validation (assistant-run)

| Check | Observed result |
|---|---|
| Existing app unit tests | 4 passed |
| Python syntax check | Passed |
| Existing offline release decision tests | 6 passed |
| Package and verify SHA-256 | Passed; consecutive builds identical |
| Intentionally failing test in disposable copy | Build command returned 1; ZIP absent |
| Modified ZIP | Verification rejected it |
| Extracted Jenkins checkout shell guard | Matching SHA accepted; wrong, empty and invalid SHA rejected in disposable Git repository |
| Buildspec | YAML parsed; build command exercised locally |
| SVG | Rendered with Inkscape and visually inspected; arrow/title overlap corrected |
| Jenkins and AWS | Not executed; Declarative Pipeline structure reviewed against official docs, not controller-linted |

The shell guard and Python commands are local checks, not proof of Jenkins pipeline behavior. No cloud resources were created, deployment performed, production outcome claimed, or resource cleanup asserted. No secrets or private course material included.

## Next steps

Complete the independent [CodeBuild lab](../domains/01-sdlc-automation/labs/01-codebuild-cloudwatch.md), including direct logs, negative build, trusted checksum and cleanup. Then source/build integration; Jenkins is an optional separate sandbox exercise. Confirm budget, access, plugin compatibility and exact revision before execution. Merge requires explicit owner approval.
