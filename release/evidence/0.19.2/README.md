# 0.19.2 Agent readiness and first-pass handoff candidate

The version-specific release policy is `0.19.2-agent-handoff/v1`. It checks the actual CLI on the Agent terminal PATH, installed Skill directories, automatic first-pass report and checksum persistence, and resumption from the saved investigation.

The frozen replay input inventory is in `evaluation/fragment-release-0.19.1.json` in the source repository. The release quality gate reuses its nine historical regressions and four fragment investigations. The candidate proof must identify the exact packaged wheel, manifest, archive, checksums and CI run. The four installed-wheel trials and the two approvals use the candidate's own `release/team-trial-plan.yaml`.

This directory records the candidate's verification scope. Its SHA256SUMS covers this note. The detached quality proof, trial results and role approvals are collected against the frozen release assets.
