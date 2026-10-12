CREATE DATABASE IF NOT EXISTS cirrodata_v013_fe_replay;
USE cirrodata_v013_fe_replay;
CREATE TABLE base_table (id INT, value INT) DUPLICATE KEY(id)
DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES("replication_num"="1");
INSERT INTO base_table VALUES (1, 10);
CREATE VIEW projection_view AS SELECT id, value FROM base_table;
SELECT id, value FROM projection_view ORDER BY id;
SHOW CREATE VIEW projection_view;
