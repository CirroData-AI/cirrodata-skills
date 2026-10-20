# Validation Plan: Nereids CREATE VIEW nullable CAST NULL projection metadata is persisted as NOT NULL for both inferred and explicitly named columns. CREATE VIEW v_nullable AS SELECT CAST(NULL AS VARCHAR(512)) AS name; DESC v_nullable; CREATE VIEW v_named(name) AS SELECT CAST(NULL AS VARCHAR(512)) AS name; DESC v_named; Both name columns have Null=No on the historical failed baseline. Both name columns must have Null=Yes and type varchar(512); nonnullable expressions remain NOT NULL.

## Required / Candidate Tests

- `No tests found in artifacts; test selection must be run before patch merge.`

## Required Checks

- Run regression evidence collection for top candidate Groovy suites.
- Run selected tests from diff after patching.
- Re-run patch planner after evidence changes to refresh patch gate.
- Generate a case card after investigation or patch validation.
