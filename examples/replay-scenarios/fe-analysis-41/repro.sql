CREATE DATABASE cirrodata_v0141_fe_replay;
USE cirrodata_v0141_fe_replay;
CREATE VIEW nullable_outputs AS SELECT CAST(NULL AS VARCHAR(512)) AS nullable_value, 1 AS nonnull_value;
DESC nullable_outputs;
SELECT * FROM nullable_outputs;
CREATE VIEW named_outputs (renamed, nonnull_value) AS SELECT CAST(NULL AS VARCHAR(512)), 1;
DESC named_outputs;
SELECT * FROM named_outputs;
