// Licensed to the Apache Software Foundation (ASF) under one
// or more contributor license agreements.  See the NOTICE file
// distributed with this work for additional information
// regarding copyright ownership.  The ASF licenses this file
// to you under the Apache License, Version 2.0 (the
// "License"); you may not use this file except in compliance
// with the License.  You may obtain a copy of the License at
//
//   http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing,
// software distributed under the License is distributed on an
// "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
// KIND, either express or implied.  See the License for the
// specific language governing permissions and limitations
// under the License.

suite("test_mod") {
    def tableName = "test_mod"
    sql "set enable_fold_constant_by_be = false;"
    sql """DROP TABLE IF EXISTS `test_mod`"""
    sql """ CREATE TABLE `test_mod` (
        `k1` int NULL COMMENT "用户id",
        `k2` bigint COMMENT "数据灌入日期时间",
        `k3` int COMMENT "数据灌入日期时间")
        DUPLICATE KEY(`k1`) DISTRIBUTED BY HASH(`k1`)
        PROPERTIES ( "replication_num" = "1" ); """

    sql """ insert into `test_mod` values(1,2,3); """
    sql """ insert into `test_mod` values(-2147483648,4,-1); """
    sql """ insert into `test_mod` values(5,-9223372036854775808,-1); """

    qt_sql """
        SELECT * from test_mod order by 1;
    """

    sql "DROP TABLE IF EXISTS mod_int64_boundary"
    sql """CREATE TABLE mod_int64_boundary (
        id INT NOT NULL, a BIGINT NULL, b BIGINT NULL
    ) DUPLICATE KEY(id) DISTRIBUTED BY HASH(id) BUCKETS 1
    PROPERTIES ("replication_num" = "1")"""
    try {
        sql """INSERT INTO mod_int64_boundary VALUES
            (1, -9223372036854775808, -1), (2, 5, 2),
            (3, NULL, -1), (4, 5, 0), (5, 5, NULL),
            (6, -5, 2), (7, -9223372036854775808, 1), (8, 5, -1)"""
        sql "sync"
        qt_mod_int64_vector_vector """
            SELECT id, mod(a, b) FROM mod_int64_boundary ORDER BY id
        """
        qt_mod_int64_vector_constant """
            SELECT id, mod(a, CAST(-1 AS BIGINT)) FROM mod_int64_boundary ORDER BY id
        """
        qt_mod_int64_constant_vector """
            SELECT id, mod(CAST('-9223372036854775808' AS BIGINT), b)
            FROM mod_int64_boundary ORDER BY id
        """
        sql "set enable_fold_constant_by_be = true"
        qt_mod_int64_constant_constant """
            SELECT mod(CAST('-9223372036854775808' AS BIGINT), CAST(-1 AS BIGINT))
        """
        sql "set enable_fold_constant_by_be = false"
        // Nereids promotes these INT operands to BIGINT. This checks SQL
        // results, not the unchanged native INT implementation's overflow guard.
        qt_mod_promoted_int """
            SELECT k1, mod(k1, k3) FROM test_mod ORDER BY k1
        """
    } finally {
        sql "set enable_fold_constant_by_be = false"
        sql "DROP TABLE IF EXISTS mod_int64_boundary"
    }
    test {
        sql "select pmod(-9223372036854775808,-1); "
        exception "Division of minimal signed number by minus one is an undefined"
    }
}
