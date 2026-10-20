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

suite("create_view_star_except_and_cast_to_sql") {
    // Check persisted nullability before the original query/golden sequence.
    sql "SET enable_nereids_planner=true"
    sql "SET enable_fallback_to_original_planner=false"
    sql "DROP VIEW IF EXISTS nullable_metadata_inferred"
    sql "DROP VIEW IF EXISTS nullable_metadata_named"
    try {
        sql "CREATE VIEW nullable_metadata_inferred AS SELECT CAST(CAST(NULL AS VARCHAR(512)) AS VARCHAR(512)) AS nullable_value, 1 AS fixed_value"
        sql "CREATE VIEW nullable_metadata_named(named_nullable, named_fixed) AS SELECT CAST(CAST(NULL AS VARCHAR(512)) AS VARCHAR(512)) AS nullable_value, 1 AS fixed_value"
        def inferredDescription = sql "DESC nullable_metadata_inferred"
        def namedDescription = sql "DESC nullable_metadata_named"
        assert inferredDescription.size() == 2
        assert namedDescription.size() == 2
        assert inferredDescription[0][0].toString() == "nullable_value"
        assert namedDescription[0][0].toString() == "named_nullable"
        assert inferredDescription[1][0].toString() == "fixed_value"
        assert namedDescription[1][0].toString() == "named_fixed"
        assert inferredDescription[0][1].toString().equalsIgnoreCase("varchar(512)")
        assert namedDescription[0][1].toString().equalsIgnoreCase("varchar(512)")
        assert inferredDescription[0][2].toString().equalsIgnoreCase("YES")
        assert namedDescription[0][2].toString().equalsIgnoreCase("YES")
        assert inferredDescription[1][2].toString().equalsIgnoreCase("NO")
        assert namedDescription[1][2].toString().equalsIgnoreCase("NO")
        qt_nullable_metadata_inferred "SELECT * FROM nullable_metadata_inferred"
        qt_nullable_metadata_named "SELECT * FROM nullable_metadata_named"
    } finally {
        sql "DROP VIEW IF EXISTS nullable_metadata_named"
        sql "DROP VIEW IF EXISTS nullable_metadata_inferred"
    }

    sql """
         DROP TABLE IF EXISTS mal_old_create_view
        """
    sql """
        create table mal_old_create_view(pk int, a int, b int) distributed by hash(pk) buckets 10
        properties('replication_num' = '1'); 
        """

    sql """
        insert into mal_old_create_view values(2,1,3),(1,1,2),(3,5,6),(6,null,6),(4,5,6);
     """
    sql "sync"
    sql "drop view if EXISTS v_mal_old_create_view"

    sql "create view v_mal_old_create_view as select * except(a) from mal_old_create_view"

    qt_test_select_star_except "select * from v_mal_old_create_view order by pk,b"
    qt_test_select_star_except_sql "show create view v_mal_old_create_view"

    sql "drop view if EXISTS v_mal_old_create_view2"

    sql "create view v_mal_old_create_view2 as select cast(cast(a as string) as time) from mal_old_create_view"
    qt_test_sql "show create view v_mal_old_create_view2"
    sql "select * from v_mal_old_create_view2"

}
