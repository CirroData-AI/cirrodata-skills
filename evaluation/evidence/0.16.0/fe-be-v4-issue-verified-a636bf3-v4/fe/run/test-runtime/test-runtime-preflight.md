# Test Runtime Preflight

- Status: `ready`
- Repository: `/private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline`

## Checks

- `pass` jdk17 (required=true): java=/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin/java, major=17, output=openjdk version "17.0.18" 2026-01-20
OpenJDK Runtime Environment Homebrew (build 17.0.18+0)
OpenJDK 64-Bit Server VM Homebrew (build 17.0.18+0, mixed mode, sharing)
- `pass` regression_framework_jar (required=true): worktree_jars=[], external_candidate=/Users/kingstar158/workspace/doris/doris_4.0_fe_historical/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar, exists=True
- `pass` fe_build_artifact (required=true): path=/private/tmp/cirrodata-v016-test-review-riSKvV/runtime-validation/environment-retry-1/fe/build/doris-fe.after.jar, resolved=/private/tmp/cirrodata-v016-test-review-riSKvV/runtime-validation/fe/build/doris-fe.after.jar
- `pass` fe_deployed_artifact (required=true): path=/private/tmp/cirrodata-v016-test-review-riSKvV/runtime-validation/environment-retry-1/fe/runtime/fe/lib/doris-fe.jar, resolved=/private/tmp/cirrodata-v016-test-review-riSKvV/runtime-validation/fe/build/doris-fe.after.jar
- `pass` fe_artifact_hash (required=true): build_sha256=530c25702752db810cfb164752b6fad9b9900242d32422dff7b426b3081ca5cc, deployed_sha256=530c25702752db810cfb164752b6fad9b9900242d32422dff7b426b3081ca5cc
- `pass` fe_build_freshness (required=true): newest_source_mtime_ns=1792472504424289645, build_mtime_ns=1792475351314780454
- `pass` fe_node_version (required=true): version=doris-0.0.0--f8a40ad9
- `pass` fe_process_start_time (required=true): start_time=2026-10-20T13:53:31+08:00
- `pass` deployed_source_commit (required=true): source_commit=f8a40ad95cc9314d133f9ab50dc6e9d93bba7f53, deployed_source_commit=f8a40ad95cc9314d133f9ab50dc6e9d93bba7f53
- `pass` be_health (required=true): http_status=200, body={"status": "OK","msg": "To Be Added"}
- `pass` simple_sql (required=true): returncode=0, output=1
- `pass` udf_dependency_0 (required=true): path=/private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline/regression-test/suites/javaudf_p0/jars/java-udf-case-jar-with-dependencies.jar; build the suite's UDF artifact before running regression
- `pass` fe_live_nodes (required=true): 1 live fe nodes; Start the matching declared runtime and verify its ports.
- `pass` fe_inactive_nodes (required=true): 0 inactive registered fe nodes; Review inactive nodes before testing; multi-node UDF distribution may attempt SSH. Restart or remove only after confirming ownership.
- `pass` be_live_nodes (required=true): 1 live be nodes; Start the matching declared runtime and verify its ports.
- `pass` be_inactive_nodes (required=true): 0 inactive registered be nodes; Review inactive nodes before testing; multi-node UDF distribution may attempt SSH. Restart or remove only after confirming ownership.
- `pass` node_source_versions (required=true): expected=f8a40ad95cc9314d133f9ab50dc6e9d93bba7f53; observed=[('fe', 'doris-0.0.0--f8a40ad9', 'f8a40ad9'), ('be', 'doris-0.0.0--f8a40ad9', 'f8a40ad9')]; Deploy FE and BE from the same declared source baseline; retain source and artifact hashes.
