# Test Runtime Preflight

- Status: `ready`
- Repository: `/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41`

## Checks

- `pass` jdk17 (required=true): java=/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin/java, major=17, output=openjdk version "17.0.18" 2026-01-20
OpenJDK Runtime Environment Homebrew (build 17.0.18+0)
OpenJDK 64-Bit Server VM Homebrew (build 17.0.18+0, mixed mode, sharing)
- `pass` regression_framework_jar (required=true): worktree_jars=[], external_candidate=/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar, exists=True
- `pass` fe_build_artifact (required=true): path=/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/runtime-v6-validation/doris-fe-candidate.jar, resolved=/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/runtime-v6-validation/doris-fe-candidate.jar
- `pass` fe_deployed_artifact (required=true): path=/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/runtime-v6-validation/runtime/fe/lib/doris-fe.jar, resolved=/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/runtime-v6-validation/runtime/fe/lib/doris-fe.jar
- `pass` fe_artifact_hash (required=true): build_sha256=5c5ac1bc1b2cb5e07c44a9977c2d72b0e1ffb802efd54bec962e0763386fc68a, deployed_sha256=5c5ac1bc1b2cb5e07c44a9977c2d72b0e1ffb802efd54bec962e0763386fc68a
- `pass` fe_build_freshness (required=true): newest_source_mtime_ns=1793327008823987769, build_mtime_ns=1793327659590983712
- `pass` fe_node_version (required=true): version=doris-4.1.4.1-rc02-5dbec55b
- `pass` fe_process_start_time (required=true): start_time=2026-10-30T05:47:21.984510+00:00
- `pass` deployed_source_commit (required=true): source_commit=5dbec55b399c2c4323f565bb2c6745cacb574416, deployed_source_commit=5dbec55b399c2c4323f565bb2c6745cacb574416
- `pass` be_health (required=true): http_status=200, body={"status": "OK","msg": "OK"}
- `pass` simple_sql (required=true): returncode=0, output=1
- `pass` fe_live_nodes (required=true): 1 live fe nodes; Start the matching declared runtime and verify its ports.
- `pass` fe_inactive_nodes (required=true): 0 inactive registered fe nodes; Review inactive nodes before testing; multi-node UDF distribution may attempt SSH. Restart or remove only after confirming ownership.
- `pass` be_live_nodes (required=true): 1 live be nodes; Start the matching declared runtime and verify its ports.
- `pass` be_inactive_nodes (required=true): 0 inactive registered be nodes; Review inactive nodes before testing; multi-node UDF distribution may attempt SSH. Restart or remove only after confirming ownership.
- `pass` node_source_versions (required=true): expected=5dbec55b; observed=[('fe', 'doris-4.1.4.1-rc02-5dbec55b', '5dbec55b'), ('be', 'doris-4.1.4.1-rc02-5dbec55b', '5dbec55b')]; Deploy FE and BE from the same declared source baseline; retain source and artifact hashes.
