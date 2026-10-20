# Validation Plan: LOAD DATA LOCAL INFILE rejects a backtick-quoted reserved-word column in its SQL column list even though SELECT, INSERT, and a direct Stream Load columns header accept the quoted identifier.
Apache Doris 4.0.2; replay routing target remains branch-3.1 and does not claim runtime reproduction on 3.1
CREATE TABLE test_execute (id INT NOT NULL, `execute` VARCHAR(100), name VARCHAR(100)) UNIQUE KEY(id) DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES("replication_num"="1");
two comma-separated rows with id, execute, and name values
LOAD DATA LOCAL INFILE '/tmp/test.csv' INTO TABLE test_execute COLUMNS TERMINATED BY ',' LINES TERMINATED BY '\n' (id,`execute`,name);
SyntaxParseException reports mismatched input 'execute'
the quoted identifier is preserved and both rows load successfully

## Required / Candidate Tests

- `No tests found in artifacts; test selection must be run before patch merge.`

## Required Checks

- Run regression evidence collection for top candidate Groovy suites.
- Run selected tests from diff after patching.
- Re-run patch planner after evidence changes to refresh patch gate.
- Generate a case card after investigation or patch validation.
