# Selected Test Execution Report

- Runner version: `2026-09-16-v3.1-regression-lifecycle-evidence`
- Repo dir: `/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/fe-baseline`
- Selected tests file: `/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/formal-review-v3/fe/runs/v016-fe-nullable-review-v3/selected-tests-runtime.json`
- Tiers requested: fast, medium, heavy
- Dry run: `false`
- Timeout seconds: 600

## Summary

- status: `failed`
- total_candidates: `2`
- total_executed: `2`
- passed: `0`
- failed: `2`
- timeout: `0`
- skipped: `0`
- missing_command: `0`
- duration_sec: `5.22`
- failure_types:
  - test_assertion_failure: 2

## Issue reproduction

- Status: `not_provided`

## Execution environment

- JAVA_HOME: `/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home`
- java: `/usr/bin/java`
- javac: `/usr/bin/javac`
- mvn: `/opt/homebrew/Homebrew/bin/mvn`
- python3: `/usr/bin/python3`
- cmake: `/opt/homebrew/Homebrew/bin/cmake`
- ninja: `/opt/homebrew/Homebrew/bin/ninja`
- ccache: `/opt/homebrew/Homebrew/bin/ccache`
- java_version: `openjdk version "17.0.18" 2026-01-20 | OpenJDK Runtime Environment Homebrew (build 17.0.18+0) | OpenJDK 64-Bit Server VM Homebrew (build 17.0.18+0, mixed mode, sharing)`
- mvn_version: `Apache Maven 3.9.9 (8e8579a9e76f7d015ee5ec7bfcdc97d260186937) | Maven home: /opt/homebrew/Homebrew/Cellar/maven/3.9.9/libexec | Java version: 17.0.18, vendor: Homebrew, runtime: /opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home`
- python3_version: `Python 3.9.6`
- cmake_version: `cmake version 4.0.2 |  | CMake suite maintained and supported by Kitware (kitware.com/cmake).`
- ninja_version: `1.13.2`
- ccache_version: `ccache version 4.11.2 | Features: file-storage http-storage redis+unix-storage redis-storage | `
- env_overrides: `{"JAVA_HOME": "/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home", "PATH": "/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin:/opt/homebrew/Homebrew/opt/mysql-client/bin:/opt/homebrew/Homebrew/opt/gnu-getopt/bin:/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin:/opt/homebrew/Homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin", "MAKEFLAGS": "", "MAKEOVERRIDES": ""}`

## Results

### 1. `FAILED` medium: `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`

- Type: `regression`
- Return code: `1`
- Duration: `2.81` sec
- Log: `/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/formal-review-v3/fe/runs/v016-fe-nullable-review-v3/test-runs/logs/001_medium_regression-test_suites_ddl_p0_test_create_view_nereids.groovy.log`
- Selector score: `80.0` confidence=`high`
- Selection reasons: patch_manifest_required_test; Explicit runtime command binding to frozen, hash-checked current Candidate suite and matching isolated nodes.
- Command: `/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin/java --add-opens=java.base/java.nio=ALL-UNNAMED --add-opens=java.base/java.lang=ALL-UNNAMED -DDORIS_HOME=/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/fe-baseline -DLOG_PATH=/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/runtime-validation/fe/runner-logs -Dfile.encoding=UTF-8 -Dlogback.configurationFile=/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/fe-baseline/regression-test/conf/logback.xml -jar /Users/kingstar158/workspace/doris/doris_4.0_fe_historical/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar -cf /private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/runtime-validation/fe/regression-conf.groovy -d ddl_p0 -s test_create_view_nereids`
- Failure type: `test_assertion_failure`
- Top errors:
  - `2026-10-19 17:16:08.725 WARN [main] (Config.groovy:1134) - Fetch server config 'random_add_cluster_keys_for_mow' failed, jdbcUrl: jdbc:mysql://127.0.0.1:59330/regression_test?useLocalSessionState=true&allowLoadLocalInfile=true&zeroDateTimeBehavior=round&verifyServerCertificate=false&useSSL=true&requireSSL=false&enabledTLSProtocols=TLSv1.2&connectTimeout=5000&socketTimeout=1800000&tcpKeepAlive=true`
  - `2026-10-19 17:16:10.429 ERROR [suite-thread-1] (ScriptContext.groovy:122) - Run test_create_view_nereids in /private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/runtime-validation/fe/frozen-test/regression-test/suites/ddl_p0/test_create_view_nereids.groovy failed`
  - `2026-10-19 17:16:10.452 INFO [main] (RegressionTest.groovy:433) - Failure suites:`
  - `2026-10-19 17:16:10.452 INFO [main] (RegressionTest.groovy:509) - Some suites failed.`
  - `2026-10-19 17:16:10.452 INFO [main] (RegressionTest.groovy:447) - Test 1 suites, failed 1 suites, fatal 0 scripts, skipped 0 scripts`
- Suspected files:
  - `IndyInterface.java:321`
  - `NativeMethodAccessorImpl.java:77`
  - `DelegatingMethodAccessorImpl.java:43`
  - `Method.java:569`
  - `CachedMethod.java:343`
  - `MetaMethod.java:328`
  - `MetaClassImpl.java:1333`
  - `MetaClassImpl.java:1088`
- Hints:
  - Compare expected/actual output and confirm whether the test data or query plan changed.

### 2. `FAILED` medium: `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`

- Type: `regression`
- Return code: `1`
- Duration: `2.41` sec
- Log: `/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/formal-review-v3/fe/runs/v016-fe-nullable-review-v3/test-runs/logs/002_medium_regression-test_suites_view_p0_create_view_star_except_and_cast_to_sql.groovy.log`
- Selector score: `80.0` confidence=`high`
- Selection reasons: patch_manifest_required_test; Explicit runtime command binding to frozen, hash-checked current Candidate suite and matching isolated nodes.
- Command: `/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin/java --add-opens=java.base/java.nio=ALL-UNNAMED --add-opens=java.base/java.lang=ALL-UNNAMED -DDORIS_HOME=/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/fe-baseline -DLOG_PATH=/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/runtime-validation/fe/runner-logs -Dfile.encoding=UTF-8 -Dlogback.configurationFile=/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/fe-baseline/regression-test/conf/logback.xml -jar /Users/kingstar158/workspace/doris/doris_4.0_fe_historical/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar -cf /private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/runtime-validation/fe/regression-conf.groovy -d view_p0 -s create_view_star_except_and_cast_to_sql`
- Failure type: `test_assertion_failure`
- Top errors:
  - `2026-10-19 17:16:11.514 WARN [main] (Config.groovy:1134) - Fetch server config 'random_add_cluster_keys_for_mow' failed, jdbcUrl: jdbc:mysql://127.0.0.1:59330/regression_test?useLocalSessionState=true&allowLoadLocalInfile=true&zeroDateTimeBehavior=round&verifyServerCertificate=false&useSSL=true&requireSSL=false&enabledTLSProtocols=TLSv1.2&connectTimeout=5000&socketTimeout=1800000&tcpKeepAlive=true`
  - `2026-10-19 17:16:12.855 ERROR [suite-thread-1] (ScriptContext.groovy:122) - Run create_view_star_except_and_cast_to_sql in /private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/runtime-validation/fe/frozen-test/regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy failed`
  - `2026-10-19 17:16:12.871 INFO [main] (RegressionTest.groovy:433) - Failure suites:`
  - `2026-10-19 17:16:12.872 INFO [main] (RegressionTest.groovy:509) - Some suites failed.`
  - `2026-10-19 17:16:12.872 INFO [main] (RegressionTest.groovy:447) - Test 1 suites, failed 1 suites, fatal 0 scripts, skipped 0 scripts`
- Suspected files:
  - `IndyInterface.java:321`
  - `NativeMethodAccessorImpl.java:77`
  - `DelegatingMethodAccessorImpl.java:43`
  - `Method.java:569`
  - `CachedMethod.java:343`
  - `MetaMethod.java:328`
  - `MetaClassImpl.java:1333`
  - `MetaClassImpl.java:1088`
- Hints:
  - Compare expected/actual output and confirm whether the test data or query plan changed.
