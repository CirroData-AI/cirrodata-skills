CREATE DATABASE IF NOT EXISTS cirrodata_v013_load_replay;
USE cirrodata_v013_load_replay;
CREATE TABLE load_values (id INT, value VARCHAR(64)) DUPLICATE KEY(id)
DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES("replication_num"="1");
LOAD DATA LOCAL INFILE 'sample.csv' INTO TABLE load_values
COLUMNS TERMINATED BY '|' PROPERTIES("strict_mode"="true");
SELECT id, value, length(value) FROM load_values ORDER BY id;
