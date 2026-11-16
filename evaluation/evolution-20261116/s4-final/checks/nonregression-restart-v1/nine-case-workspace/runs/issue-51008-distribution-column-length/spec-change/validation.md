# Validation Plan: ALTER TABLE MODIFY COLUMN changes the length of a DISTRIBUTED BY HASH column without rejection.
ALTER TABLE fastap_testbaseline_dynamic_partition_table_65 MODIFY COLUMN col_varchar VARCHAR(200);
modifying the distribution column succeeds
FE rejects modification of a distribution column while allowing a non-distribution control

## Required / Candidate Tests

- `No tests found in artifacts; test selection must be run before patch merge.`

## Required Checks

- Run regression evidence collection for top candidate Groovy suites.
- Run selected tests from diff after patching.
- Re-run patch planner after evidence changes to refresh patch gate.
- Generate a case card after investigation or patch validation.
