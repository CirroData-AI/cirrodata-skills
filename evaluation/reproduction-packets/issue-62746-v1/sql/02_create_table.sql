CREATE TABLE test_decimal_overflow (
  id INT NOT NULL,
  sid DECIMAL(10,0) NOT NULL
)
DUPLICATE KEY(id)
DISTRIBUTED BY HASH(id) BUCKETS 1
PROPERTIES ("replication_num" = "1");
