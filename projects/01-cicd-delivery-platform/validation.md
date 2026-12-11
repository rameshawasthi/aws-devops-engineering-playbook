# Validation evidence — starter generation

Date: 2026-12-11 (JST). Executed locally by the assistant in an isolated environment; not by the maintainer and not in AWS CodeBuild. Python 3.13.5. The buildspec's shell command was run locally, not the complete managed AWS build lifecycle.

| Check | Observed result |
|---|---|
| Unit tests | 4 passed |
| ZIP layout | `handler.py` only; archive integrity check passed |
| SHA-256 verification | Passed |
| Repeat packaging | Identical SHA-256 across consecutive builds |
| Negative test | Intentional failed assertion in disposable copy; command returned 1; no ZIP created |
| Tamper test | Altered ZIP rejected; nonzero exit 1 |
| Buildspec | YAML parsed; build command executed locally |
| Relative Markdown links | 35 targets resolved at validation time |

Artifact SHA-256: `d4ea85d5699eb0f6e68835791298a131b915f4371aea8470903dab8c332f0bb9`

## Reproduce

```sh
python3 -m unittest discover -s tests -v
python3 scripts/package.py
python3 scripts/verify_artifact.py
```

The checksum establishes local integrity, not a signature or proof of source provenance. No AWS build, deployment, rollback, cloud IAM policy, Mermaid rendering, GitHub Actions check or GitHub PR was executed/verified. The owner should reproduce these checks and complete the AWS lab before marking it validated.
