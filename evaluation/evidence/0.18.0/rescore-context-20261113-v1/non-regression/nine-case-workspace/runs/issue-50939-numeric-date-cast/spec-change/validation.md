# Validation Plan: On branch-3.1, casting the fractional numeric value 1.01 to DATE incorrectly returns 2000-01-01. Invalid fractional numeric DATE input should return NULL while valid YYYYMMDD numeric casts remain supported.
SELECT CAST(1.01 AS DATE);
2000-01-01
NULL

## Required / Candidate Tests

- `No tests found in artifacts; test selection must be run before patch merge.`

## Required Checks

- Run regression evidence collection for top candidate Groovy suites.
- Run selected tests from diff after patching.
- Re-run patch planner after evidence changes to refresh patch gate.
- Generate a case card after investigation or patch validation.
