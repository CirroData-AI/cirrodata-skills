# Test Runtime Preflight

- Status: `environment_blocked`
- Repository: `/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory`

## Checks

- `pass` jdk17 (required=true): java=/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin/java, major=17, output=openjdk version "17.0.18" 2026-01-20
OpenJDK Runtime Environment Homebrew (build 17.0.18+0)
OpenJDK 64-Bit Server VM Homebrew (build 17.0.18+0, mixed mode, sharing)
- `pass` regression_framework_jar (required=true): worktree_jars=['/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar']
- `pass` be_build_artifact (required=true): path=/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/be/output/lib/doris_be, resolved=/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/be/output/lib/doris_be
- `failure` be_deployed_artifact (required=true): path=, resolved=
- `failure` be_artifact_hash (required=true): build_sha256=e818d6ac5d3a5426a8d2b85a70c3afb26604a83f8b766d6cb737788fadd714b1, deployed_sha256=
- `failure` be_build_freshness (required=true): newest_source_mtime_ns=1792398930290228097, build_mtime_ns=1792047956000000000
- `failure` be_health (required=true): <urlopen error [Errno 1] Operation not permitted>
- `failure` simple_sql (required=true): returncode=1, output=ERROR 2003 (HY000): Can't connect to MySQL server on '127.0.0.1:9030' (1)
