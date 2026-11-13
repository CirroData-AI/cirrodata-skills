# Validation Plan: split_by_string with an empty input returns an empty array instead of one empty string.
SELECT split_by_string('', ',');
[]
['']

## Required / Candidate Tests

- `No tests found in artifacts; test selection must be run before patch merge.`

## Required Checks

- Run regression evidence collection for top candidate Groovy suites.
- Run selected tests from diff after patching.
- Re-run patch planner after evidence changes to refresh patch gate.
- Generate a case card after investigation or patch validation.
