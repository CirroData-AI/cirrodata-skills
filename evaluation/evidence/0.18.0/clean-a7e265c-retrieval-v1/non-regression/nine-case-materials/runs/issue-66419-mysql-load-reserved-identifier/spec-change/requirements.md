# Requirements: LOAD DATA LOCAL INFILE rejects a backtick-quoted reserved-word column in its SQL column list even though SELECT, INSERT, and a direct Stream Load columns header accept the quoted identifier.
Apache Doris 4.0.2; replay routing target remains branch-3.1 and does not claim runtime reproduction on 3.1
CREATE TABLE test_execute (id INT NOT NULL, `execute` VARCHAR(100), name VARCHAR(100)) UNIQUE KEY(id) DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES("replication_num"="1");
two comma-separated rows with id, execute, and name values
LOAD DATA LOCAL INFILE '/tmp/test.csv' INTO TABLE test_execute COLUMNS TERMINATED BY ',' LINES TERMINATED BY '\n' (id,`execute`,name);
SyntaxParseException reports mismatched input 'execute'
the quoted identifier is preserved and both rows load successfully

## Requirements

- The change SHALL preserve SQL correctness and existing compatibility unless the proposal explicitly says otherwise.
- The change SHALL include regression validation or a documented reason why local validation is not possible.
- The change SHALL keep patching blocked when reproduction evidence is missing or only `not_reproduced`.
- Imported issue/CI evidence SHALL be reviewed by a human before patch merge.

## Evidence Gate

- `reproduced` or `imported_from_issue` evidence can allow a patch plan with human review.
- `not_reproduced`, `environment_missing`, or `unknown` keeps the change in investigation mode for wrong-result issues.
