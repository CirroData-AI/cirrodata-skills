# Doris Agent Context Pack

- Context pack version: `2026-11-09-v1.32-navigation-ranking-separation`
- Task type: `wrong_result_bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 66097/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-evolution-s4-20261116/nonregression-restart-v1/nine-case-workspace/runs/issue-64803-string-split-return/context-pack/snippets`

## Task

split_by_string with an empty input returns an empty array instead of one empty string.
SELECT split_by_string('', ',');
[]
['']

## Agent instructions

1. A patch may be proposed, but keep it minimal and validate with the selected tests before PR check.
2. Create or locate a minimal SQL reproduction before selecting a patch location.
3. Compare results with Nereids enabled and disabled.
4. Compare EXPLAIN plans and identify whether the wrong result is caused by FE planning or BE execution.
5. Do not modify optimizer rules until the wrong plan shape is confirmed.
6. Add a SQL regression case under regression-test/suites/ that fails before the fix and passes after it.

## Context budget

- Measurement: `serialized_context_files_json_entries`
- Included files: `11`
- Dropped files: `0`
- Snippet-trimmed files: `0`
- Direct-evidence filter active: `True`; weak context trimmed: `18595`

## Evidence gaps

- `changed_files` status=`missing`
  - No changed files were provided. Planning will be conservative.
- `route_or_pr_check` status=`missing`
  - No route/pr-check JSON was provided.
- `selected_tests` status=`missing`
  - No dynamic selected-tests plan was provided.
- `test_execution` status=`missing`
  - No test-execution-report.json was provided.
- `explain_nereids_on` status=`missing`
  - EXPLAIN with Nereids enabled is required.
- `explain_nereids_off` status=`missing`
  - Result/plan comparison with Nereids disabled is required.

## Test-to-production expansion

### Extracted SQL hints / suite signals
- `test_split_by_string`
- `fold_constant_string_arithmatic`
- `nereids_scalar_fn_Array`
- `test_array_functions_by_literal`
- `test_query_sys`
- `test_array_map`
- `load`

### Active semantic profiles
- `sql_correctness` weight=`high`
- `optimizer_planning` weight=`medium`
- `execution_engine` weight=`low`
- `performance` weight=`low`
- `load_ingestion` weight=`medium`
- `scalar_function_semantics` weight=`medium`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java`
   - Direct match from SQL/CBO hint; inspect rule semantics before patching.
2. `fe/fe-core/src/main/java/org/apache/doris/analysis/NativeInsertStmt.java`
   - Direct match from SQL/CBO hint; inspect rule semantics before patching.
3. `fe/fe-core/src/main/java/org/apache/doris/analysis/CastExpr.java`
   - Direct match from SQL/CBO hint; inspect rule semantics before patching.
4. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java`
   - Direct match from SQL/CBO hint; inspect rule semantics before patching.
5. `be/src/vec/functions/round.h`
   - Direct match from SQL/CBO hint; inspect rule semantics before patching.
6. `be/src/vec/aggregate_functions/aggregate_function_group_array_intersect.h`
   - Supporting implementation surface; read after direct rule candidates.

### Production candidate layers
#### direct_hint_match
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java` score=`165.0`
  - production expansion symbol terms: array, expression, function, literal, load, system | matched production symbols: visitExpressionWithEof, visitAlterSystemRenameComputeGroup, visitWithRemoteStorageSystem, visitLoad, visitTableValuedFunction, visitStar | direct SQL/CBO hint match: load
- `fe/fe-core/src/main/java/org/apache/doris/analysis/NativeInsertStmt.java` score=`157.5`
  - production expansion symbol terms: array, constant, fold, fold_constant, load | matched production symbols: isValuesOrConstantSelect, buildSlotToIndex, analyzeRow, getLoadType, foldConstant, getLoadId | direct SQL/CBO hint match: load
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CastExpr.java` score=`150.0`
  - production expansion symbol terms: fold, function, literal, load | matched production symbols: initBuiltins, createComplexTypeCastFunction, castTo, getStringValueForStreamLoad, setNotFold, isNotFold | direct SQL/CBO hint match: load
- `be/src/vec/aggregate_functions/aggregate_function_reader.cpp` score=`145.0`
  - production expansion path terms: function, functions | production expansion symbol terms: function, load | matched production symbols: register_aggregate_function_reader_load, register_aggregate_function_replace_reader_load | direct SQL/CBO hint match: load
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java` score=`142.5`
  - production expansion symbol terms: function, load, system | matched production symbols: visitWithRemoteStorageSystem, visitLoad, visitTableValuedFunction | direct SQL/CBO hint match: load
- `fe/fe-core/src/main/java/org/apache/doris/analysis/NullLiteral.java` score=`141.0`
  - production expansion path terms: literal | production expansion symbol terms: literal, load | matched production symbols: NullLiteral, create, compareLiteral, getStringValueForStreamLoad, read | direct SQL/CBO hint match: load
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ShowLoadStmt.java` score=`141.0`
  - production expansion path terms: load | production expansion symbol terms: array, load | matched production symbols: ShowLoadStmt, getOrderByPairs | direct SQL/CBO hint match: load
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ShowStreamLoadStmt.java` score=`141.0`
  - production expansion path terms: load | production expansion symbol terms: array, load | matched production symbols: ShowStreamLoadStmt, StreamLoadState, getOrderByPairs, getOrderByFinishTime, getState | direct SQL/CBO hint match: load
- `fe/fe-core/src/main/java/org/apache/doris/analysis/StructLiteral.java` score=`141.0`
  - production expansion path terms: literal | production expansion symbol terms: literal, load | matched production symbols: StructLiteral, getStringValueForStreamLoad, read, compareLiteral, convertTo | direct SQL/CBO hint match: load
- `fe/fe-core/src/main/java/org/apache/doris/analysis/UnifiedLoadStmt.java` score=`141.0`
  - production expansion path terms: load | production expansion symbol terms: load, mysql | matched production symbols: UnifiedLoadStmt, buildMysqlLoadStmt, buildBrokerLoadStmt | direct SQL/CBO hint match: load
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/LoadCommand.java` score=`141.0`
  - production expansion path terms: load | production expansion symbol terms: expression, load | matched production symbols: LoadCommand, completeQueryPlan, fillDeleteOnColumn, getUnquotedName, fillSinkBySourceCols, buildTvfQueryPlan | direct SQL/CBO hint match: load
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BulkLoadDataDesc.java` score=`141.0`
  - production expansion path terms: load | production expansion symbol terms: expression, load | matched production symbols: BulkLoadDataDesc, getColumnMappings, getPrecedingFilterExpr, getWhereExpr, getDeleteCondition, isLoadFromTable | direct SQL/CBO hint match: load

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java` score=`138.0`
  - production expansion path terms: constant, expression, fold | production expansion symbol terms: array, constant, expression, fold, function, literal | matched production symbols: FoldConstantRuleOnFE, evaluate, buildListeners, buildRules, rewrite, visitSlot | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/glue/translator/ExpressionTranslator.java` score=`133.5`
  - production expansion path terms: expression | production expansion symbol terms: array, array_map, expression, function, literal, scalar, scalar_function | matched production symbols: ExpressionTranslator, translate, visitArrayItemSlot, visitArrayItemReference, visitLiteral, visitNullLiteral | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnBE.java` score=`123.0`
  - production expansion path terms: constant, expression, fold | production expansion symbol terms: constant, expression, fold, literal | matched production symbols: FoldConstantRuleOnBE, buildRules, isEnableFoldByBe, foldByBE, replace, collectConst | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/OneRangePartitionEvaluator.java` score=`118.5`
  - production expansion path terms: expression | production expansion symbol terms: constant, expression, fold, function, literal | matched production symbols: evaluate, visit, evaluateChildrenThenThis, replaceExprRange, toNereidsLiterals, toSingleNereidsLiteral | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/AggScalarSubQueryToWindowFunction.java` score=`117.0`
  - production expansion path terms: function, scalar | production expansion symbol terms: expression, function, literal, scalar | matched production symbols: AggScalarSubQueryToWindowFunction, createWindowFunction, ExpressionIdenticalChecker, check, isSameChild, visit | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRule.java` score=`115.5`
  - production expansion path terms: constant, expression, fold | production expansion symbol terms: constant, expression, fold | matched production symbols: FoldConstantRule, buildRules, evaluate | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SplitMultiDistinct.java` score=`111.5`
  - production expansion path terms: split | production expansion symbol terms: expression, function, split | matched production symbols: SplitMultiDistinct, DistinctSplitContext, visitLogicalAggregate, constructConsumerAndReplaceGroupBy, isDistinctMultiColumns, constructProject | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/ArrayContainToArrayOverlap.java` score=`109.5`
  - production expansion path terms: array, expression | production expansion symbol terms: array, contains, expression | matched production symbols: ArrayContainToArrayOverlap, buildRules, rewrite, isValidArrayContains, canCovertToArrayOverlap | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/rollup/ContainDistinctFunctionRollupHandler.java` score=`104.0`
  - production expansion path terms: function | production expansion symbol terms: expression, function | matched production symbols: ContainDistinctFunctionRollupHandler, canRollup, doRollup, visitSlot, visit | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/DatetimeFunctionBinder.java` score=`103.5`
  - production expansion path terms: function | production expansion symbol terms: array, expression, function | matched production symbols: DatetimeFunctionBinder, isDatetimeFunction, isDatetimeArithmeticFunction, bind, processTimestampDiff, processDateAdd | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/CountLiteralRewrite.java` score=`103.5`
  - production expansion path terms: literal | production expansion symbol terms: expression, function, literal | matched production symbols: CountLiteralRewrite, rewriteCountLiteral, isCountLiteral, rewrite | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/MergePercentileToArray.java` score=`103.5`
  - production expansion path terms: array | production expansion symbol terms: array, expression, function | matched production symbols: MergePercentileToArray, getPercentileArrays, collectFuncMap, getExpression | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/ArrayContains.java` score=`87.0`
  - production expansion path terms: array, contains, functions, scalar | production expansion symbol terms: array, contains, expression, function, scalar, scalar_function | matched production symbols: ArrayContains, withChildren, accept, getSignatures | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/ArrayMap.java` score=`87.0`
  - production expansion path terms: array, array_map, functions, scalar | production expansion symbol terms: array, array_map, expression, function, scalar, scalar_function | matched production symbols: ArrayMap, withChildren, accept, getSignatures | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/ArrayReverseSplit.java` score=`87.0`
  - production expansion path terms: array, functions, scalar, split | production expansion symbol terms: array, expression, function, scalar, scalar_function, split | matched production symbols: ArrayReverseSplit, withChildren, accept, getImplSignature | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/ArraySplit.java` score=`87.0`
  - production expansion path terms: array, functions, scalar, split | production expansion symbol terms: array, expression, function, scalar, scalar_function, split | matched production symbols: ArraySplit, withChildren, accept, getImplSignature | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/ArrayWithConstant.java` score=`87.0`
  - production expansion path terms: array, constant, functions, scalar | production expansion symbol terms: array, constant, expression, function, scalar, scalar_function | matched production symbols: ArrayWithConstant, withChildren, accept, getSignatures | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SplitByString.java` score=`87.0`
  - production expansion path terms: functions, scalar, split, split_by_string | production expansion symbol terms: expression, function, scalar, scalar_function, split, split_by_string | matched production symbols: SplitByString, withChildren, accept, getSignatures | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/visitor/ScalarFunctionVisitor.java` score=`82.5`
  - production expansion path terms: function, scalar | production expansion symbol terms: array, array_map, constant, contains, function, scalar, split | matched production symbols: ScalarFunctionVisitor, visitAppendTrailingCharIfAbsent, visitArray, visitArrayApply, visitArrayAvg, visitArrayCompact | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/ArrayDistinct.java` score=`81.5`
  - production expansion path terms: array, functions, scalar | production expansion symbol terms: array, expression, function, scalar, scalar_function | matched production symbols: ArrayDistinct, withChildren, accept, getSignatures | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/ConvertTz.java` score=`75.0`
  - production expansion path terms: functions, scalar | production expansion symbol terms: constant, expression, function, literal, scalar, scalar_function | matched production symbols: ConvertTz, castDateTime, withChildren, getSignatures, accept, isMonotonic | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/Date.java` score=`75.0`
  - production expansion path terms: functions, scalar | production expansion symbol terms: constant, expression, function, literal, scalar, scalar_function | matched production symbols: Date, withChildren, getSignatures, accept, getMonotonicFunctionChildIndex, withConstantArgs | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/DateFormat.java` score=`75.0`
  - production expansion path terms: functions, scalar | production expansion symbol terms: constant, expression, function, literal, scalar, scalar_function | matched production symbols: DateFormat, withChildren, getSignatures, accept, isMonotonic, getMonotonicFunctionChildIndex | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/DateTrunc.java` score=`75.0`
  - production expansion path terms: functions, scalar | production expansion symbol terms: constant, expression, function, literal, scalar, scalar_function | matched production symbols: DateTrunc, withChildren, customSignature, accept, getMonotonicFunctionChildIndex, withConstantArgs | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/pipeline/common/data_gen_functions/vdata_gen_function_inf.h` score=`-65.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: VDataGenFunctionInf | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/common/data_gen_functions/vnumbers_tvf.cpp` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: function | matched production symbols: VDataGenFunctionInf | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/common/data_gen_functions/vnumbers_tvf.h` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: function | matched production symbols: VNumbersTVF | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/table_function_operator.cpp` score=`-64.0`
  - production expansion path terms: function | production expansion symbol terms: function, functions | matched production symbols: TableFunctionLocalState::init, TableFunctionLocalState::open, TableFunctionLocalState::_find_last_fn_eos_idx, TableFunctionLocalState::_roll_table_functions, TableFunctionLocalState::_is_inner_and_empty, TableFunctionLocalState::process_next_child_row | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/table_function_operator.h` score=`-71.5`
  - production expansion path terms: function | production expansion symbol terms: function | matched production symbols: TableFunctionOperatorX, TableFunctionLocalState, StatefulOperatorX | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/runtime/fold_constant_executor.cpp` score=`-58.0`
  - production expansion path terms: constant, fold | production expansion symbol terms: constant, fold | matched production symbols: FoldConstantExecutor::_prepare_and_open | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/runtime/fold_constant_executor.h` score=`-58.0`
  - production expansion path terms: constant, fold | production expansion symbol terms: constant, fold | matched production symbols: TFoldConstantParams, FoldConstantExecutor | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/runtime/user_function_cache.h` score=`-71.5`
  - production expansion path terms: function | production expansion symbol terms: function | matched production symbols: UserFunctionCacheEntry, UserFunctionCache | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/aggregate_functions/aggregate_function_approx_count_distinct.cpp` score=`-9.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: register_aggregate_function_approx_count_distinct | approx_count_distinct downgraded because task asks for exact count distinct | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_approx_count_distinct.h` score=`-9.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: AggregateFunctionApproxCountDistinctData, merge, AggregateFunctionApproxCountDistinct | approx_count_distinct downgraded because task asks for exact count distinct | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_approx_top.h` score=`-9.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: AggregateFunctionApproxTop | approx_count_distinct downgraded because task asks for exact count distinct | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_approx_top_k.cpp` score=`-9.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: register_aggregate_function_approx_top_k | approx_count_distinct downgraded because task asks for exact count distinct | BE aggregate function surface inferred from aggregate semantics

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/NativeInsertStmt.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CastExpr.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java`
- `be/src/vec/functions/round.h`
- `be/src/vec/aggregate_functions/aggregate_function_group_array_intersect.h`
- `be/src/vec/aggregate_functions/aggregate_function_group_array_intersect.cpp`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/Roaring64Map.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/FastByteArrayInputStream.java`

### Deferred BE candidates
- `be/src/vec/aggregate_functions/aggregate_function_reader.cpp` score=`145.0`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: function, functions | production expansion symbol terms: function, load | matched production symbols: register_aggregate_function_reader_load, register_aggregate_function_replace_reader_load | direct SQL/CBO hint match: load
- `be/src/runtime/user_function_cache.cpp` score=`138.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: function | production expansion symbol terms: function, load, split | matched production symbols: UserFunctionCacheEntry, function_id, UserFunctionCache::instance, UserFunctionCache::init, UserFunctionCache::_load_entry_from_lib, UserFunctionCache::_load_cached_lib | direct SQL/CBO hint match: load
- `be/src/vec/sink/load_stream_map_pool.cpp` score=`138.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: load | production expansion symbol terms: contains, function, load | matched production symbols: LoadStreamMap::get_or_create, LoadStreamMap::at, LoadStreamMap::contains, LoadStreamMap::for_each, LoadStreamMap::for_each_st, LoadStreamMap::release | direct SQL/CBO hint match: load
- `be/src/runtime/exec_env.h` score=`132.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion symbol terms: function, load, system | matched production symbols: LoadPathMgr, NewLoadStreamMgr, LoadChannelMgr, LoadStreamMgr, LoadStreamMapPool, StreamLoadExecutor | direct SQL/CBO hint match: load
- `be/src/runtime/runtime_state.h` score=`132.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion symbol terms: function, load, mysql | matched production symbols: load_channel_profile, enable_function_pushdown, mysql_row_binary_format, load_dir, set_load_job_id, load_job_id | direct SQL/CBO hint match: load
- `be/src/runtime/load_stream.cpp` score=`131.0`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: load | production expansion symbol terms: function, load | matched production symbols: TabletStream::_run_in_heavy_work_pool, _load_id, LoadStream::init, LoadStream::_report_schema, LoadStream::_write_stream, LoadStream::_parse_header | direct SQL/CBO hint match: load
- `be/src/runtime/fragment_mgr.cpp` score=`125.0`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion symbol terms: function, load | matched production symbols: to_load_error_http_path, empty_function | direct SQL/CBO hint match: load
- `be/src/runtime/snapshot_loader.cpp` score=`125.0`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion symbol terms: function, load | matched production symbols: set_report_progress_callback, SnapshotHttpDownloader::_load_existing_files | direct SQL/CBO hint match: load
- `be/src/vec/exec/format/parquet/vparquet_column_reader.cpp` score=`125.0`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion symbol terms: load, scalar | matched production symbols: ScalarColumnReader::init, ScalarColumnReader::_skip_values, ScalarColumnReader::_try_load_dict_page | direct SQL/CBO hint match: load
- `be/src/exec/schema_scanner/schema_routine_load_job_scanner.cpp` score=`123.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: load | production expansion symbol terms: load | matched production symbols: SchemaScanner, SchemaRoutineLoadJobScanner::start, SchemaRoutineLoadJobScanner::get_next_block_internal, SchemaRoutineLoadJobScanner::_fill_block_impl | direct SQL/CBO hint match: load
- `be/src/exec/schema_scanner/schema_routine_load_job_scanner.h` score=`123.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: load | production expansion symbol terms: load | matched production symbols: SchemaRoutineLoadJobScanner | direct SQL/CBO hint match: load
- `be/src/runtime/load_channel.cpp` score=`123.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: load | production expansion symbol terms: load | matched production symbols: LoadChannel::_init_profile, LoadChannel::open, LoadChannel::_report_profile, LoadChannel::is_finished, LoadChannel::cancel | direct SQL/CBO hint match: load

## Context files

### 1. `be/src/vec/functions/function_string.h`
- score: `354.0` bucket=`primary` priority=`high` source=`root-cause+heuristic+rule-review-context`
- reason: Declarative production candidate from be_string_split_return_semantics. | BE execution/vectorized module inferred. | Read-only declarative review context from be_string_split_return_semantics. | Token overlap: bevectorized, bevectorized_functions, create, empty, function, functions, one, result, return, scalar | Exact identifier overlap: split_by_string | Exact identifier overlap: split_by_string (file content) | semantic path term:function
- matched terms: `bevectorized`, `bevectorized_functions`, `create`, `empty`, `function`, `functions`, `one`, `result`, `return`, `scalar`, `split`, `split_by_string`
- relevant symbols:
  - `class` `FunctionStrcmp` line=331
  - `function` `create` line=335
  - `function` `scalar_vector` line=371
  - `function` `vector_scalar` line=378
  - `class` `FunctionAutoPartitionName` line=393
  - `function` `create` line=396
  - `class` `FunctionSubstring` line=625
  - `function` `create` line=629
- snippets:
  - lines 313-349: matched class symbol FunctionStrcmp
  - lines 353-389: matched function symbol scalar_vector
  - lines 607-643: matched class symbol FunctionSubstring

### 2. `regression-test/suites/query_p0/sql_functions/string_functions/test_split_by_string.groovy`
- score: `328.0` bucket=`tests` priority=`high` source=`rule-test-candidate`
- reason: Executable declarative test candidate from be_string_split_return_semantics. | Token overlap: functions, groovy, query, query_p0, regression, regression_test_suites_query_p0_sql_functions_string_functions_test_split_by_string_groovy, split, split_by_string, sql, sql_functions | Exact identifier overlap: split_by_string | Exact identifier overlap: split_by_string (file content) | semantic path term:function | semantic path term:query | semantic path term:sql | test context preferred for active semantic profile
- matched terms: `functions`, `groovy`, `p0`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_string_functions_test_split_by_string_groovy`, `split`, `split_by_string`, `sql`, `sql_functions`, `string_functions`
- snippets:
  - lines 33-69: matched task/root-cause token
  - lines 90-126: matched task/root-cause token
  - lines 132-167: matched task/root-cause token

### 3. `regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy`
- score: `316.0` bucket=`tests` priority=`high` source=`rule-test-candidate`
- reason: Executable declarative test candidate from be_string_split_return_semantics. | Token overlap: arithmatic, constant, expression, fold, fold_constant, fold_constant_string_arithmatic, groovy, nereids, nereids_p0, regression | Exact identifier overlap: split_by_string | Exact identifier overlap: split_by_string (file content) | semantic path term:nereids | test context preferred for active semantic profile
- matched terms: `arithmatic`, `constant`, `expression`, `fold`, `fold_constant`, `fold_constant_string_arithmatic`, `groovy`, `nereids`, `nereids_p0`, `p0`, `regression`, `regression_test_suites_nereids_p0_expression_fold_constant_fold_constant_string_arithmatic_groovy`
- snippets:
  - lines 14-36: matched task/root-cause token

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`
- score: `310.0` bucket=`primary` priority=`high` source=`root-cause`
- reason: Declarative production candidate from be_string_split_return_semantics. | Token overlap: array, compare, empty, expression, functions, input, literal, locate, nereids, split | Exact identifier overlap: split_by_string | Exact identifier overlap: split_by_string (file content) | semantic path term:exec | semantic path term:function | semantic path term:nereids
- matched terms: `array`, `compare`, `empty`, `expression`, `fe`, `functions`, `input`, `literal`, `locate`, `nereids`, `split`, `split_by_string`
- relevant symbols:
  - `method` `castStringLikeLiteral` line=64
  - `method` `concatVarchar` line=77
  - `method` `substringVarcharIntInt` line=119
  - `method` `lengthVarchar` line=128
  - `method` `lowerVarchar` line=136
  - `method` `upperVarchar` line=148
  - `method` `trimVarchar` line=203
  - `method` `trimVarcharVarchar` line=211
- snippets:
  - lines 46-82: matched method symbol castStringLikeLiteral
  - lines 101-137: matched method symbol substringVarcharIntInt
  - lines 185-221: matched method symbol trimVarchar

### 5. `regression-test/suites/mysql_fulltext_array_contains/load.groovy`
- score: `266.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: array, contains, fulltext, groovy, load, mysql, mysql_fulltext_array_contains, regression, regression_test_suites_mysql_fulltext_array_contains_load_groovy, split_by_string | Exact identifier overlap: split_by_string | Exact identifier overlap: split_by_string (file content) | semantic path term:load | semantic path term:mysql | semantic path term:sql
- matched terms: `array`, `contains`, `fulltext`, `groovy`, `load`, `mysql`, `mysql_fulltext_array_contains`, `regression`, `regression_test_suites_mysql_fulltext_array_contains_load_groovy`, `split_by_string`, `suites`
- snippets:
  - lines 14-37: matched task/root-cause token
  - lines 116-152: matched task/root-cause token
  - lines 153-189: matched task/root-cause token

### 6. `regression-test/suites/nereids_function_p0/scalar_function/Array.groovy`
- score: `266.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: array, array_map, function, groovy, nereids, nereids_function_p0, regression, regression_test_suites_nereids_function_p0_scalar_function_array_groovy, scalar, scalar_function | Exact identifier overlap: split_by_string | Exact identifier overlap: split_by_string (file content) | semantic path term:function | semantic path term:nereids | semantic path term:scalar
- matched terms: `array`, `array_map`, `function`, `groovy`, `nereids`, `nereids_function_p0`, `p0`, `regression`, `regression_test_suites_nereids_function_p0_scalar_function_array_groovy`, `scalar`, `scalar_function`, `split_by_string`
- snippets:
  - lines 14-36: matched task/root-cause token

### 7. `regression-test/suites/query_p0/sql_functions/array_functions/test_array_functions_by_literal.groovy`
- score: `266.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: array, array_functions, array_functions_by_literal, array_map, functions, groovy, literal, query, query_p0, regression | Exact identifier overlap: split_by_string | Exact identifier overlap: split_by_string (file content) | semantic path term:function | semantic path term:query | semantic path term:sql
- matched terms: `array`, `array_functions`, `array_functions_by_literal`, `array_map`, `functions`, `groovy`, `literal`, `p0`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_array_functions_test_array_functions_by_literal_groovy`
- snippets:
  - lines 14-36: matched task/root-cause token

### 8. `regression-test/suites/query_p0/sql_functions/array_functions/sql/q04.sql`
- score: `264.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: array, array_functions, functions, q04, query, query_p0, regression, regression_test_suites_query_p0_sql_functions_array_functions_sql_q04_sql, split_by_string, sql | Exact identifier overlap: split_by_string | Exact identifier overlap: split_by_string (file content) | semantic path term:function | semantic path term:query | semantic path term:sql
- matched terms: `array`, `array_functions`, `functions`, `p0`, `q04`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_array_functions_sql_q04_sql`, `split_by_string`, `sql`, `sql_functions`
- snippets:
  - lines 1-20: matched task/root-cause token
  - lines 52-72: matched task/root-cause token

### 9. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SplitByString.java`
- score: `260.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: expression, function, functions, nereids, scalar, scalar_function, split, split_by_string | Exact identifier overlap: split_by_string | Exact identifier overlap: split_by_string (file content) | semantic path term:function | semantic path term:nereids | semantic path term:scalar
- matched terms: `expression`, `fe`, `function`, `functions`, `nereids`, `scalar`, `scalar_function`, `split`, `split_by_string`
- relevant symbols:
  - `class` `SplitByString` line=38
  - `method` `withChildren` line=57
  - `method` `accept` line=63
  - `method` `getSignatures` line=68
- snippets:
  - lines 20-56: matched class symbol SplitByString

### 10. `regression-test/suites/nereids_p0/system/test_query_sys.groovy`
- score: `260.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: groovy, nereids, nereids_p0, query, query_sys, regression, regression_test_suites_nereids_p0_system_test_query_sys_groovy, split_by_string, suites, sys | Exact identifier overlap: split_by_string | Exact identifier overlap: split_by_string (file content) | semantic path term:nereids | semantic path term:query
- matched terms: `groovy`, `nereids`, `nereids_p0`, `p0`, `query`, `query_sys`, `regression`, `regression_test_suites_nereids_p0_system_test_query_sys_groovy`, `split_by_string`, `suites`, `sys`, `system`
- snippets:
  - lines 33-64: matched task/root-cause token

### 11. `be/src/vec/functions/round.h`
- score: `259.5` bucket=`primary` priority=`high` source=`heuristic+rule-review-context+test-to-production-expansion`
- reason: BE execution/vectorized module inferred. | Read-only declarative review context from be_string_split_return_semantics. | direct_hint_match. Inferred from selected tests / SQL hints. production expansion path terms: functions | production expansion symbol terms: function, load, scalar | matched production symbols: load, load1, store, FunctionRounding, create | direct SQL/CBO hint match: load | Token overlap: bevectorized, bevectorized_functions, create, function, functions, load, one, return, scalar | semantic path term:function | semantic symbol term:load
- matched terms: `bevectorized`, `bevectorized_functions`, `create`, `function`, `functions`, `load`, `no`, `one`, `return`, `scalar`
- relevant symbols:
  - `function` `prepare` line=83
  - `function` `load` line=261
  - `function` `load1` line=262
  - `function` `store` line=263
  - `function` `multiply` line=264
  - `function` `divide` line=265
  - `function` `prepare` line=271
  - `function` `apply` line=318
- snippets:
  - lines 65-101: matched function symbol prepare
  - lines 243-279: matched function symbol load
  - lines 300-336: matched function symbol apply

## Inline snippets

### 1. `be/src/vec/functions/function_string.h`
Lines 313-349: matched class symbol FunctionStrcmp
```text
  313:             int len_value = is_const ? len[0] : len[i];
  314: 
  315:             if (start_value > str_size || start_value < -str_size || str_size == 0 ||
  316:                 len_value <= 0) {
  317:                 StringOP::push_empty_string(i, res_chars, res_offsets);
  318:                 continue;
  319:             }
  320:             int fixed_pos = start_value - 1;
  321:             if (fixed_pos < 0) {
  322:                 fixed_pos = str_size + fixed_pos + 1;
  323:             }
  324:             size_t fixed_len = std::min(str_size - fixed_pos, len_value);
  325:             StringOP::push_value_string_reserved_and_allow_overflow(
  326:                     {str_data + fixed_pos, fixed_len}, i, res_chars, res_offsets);
  327:         }
  328:     }
  329: };
  330: 
  331: class FunctionStrcmp : public IFunction {
  332: public:
  333:     static constexpr auto name = "strcmp";
  334: 
  335:     static FunctionPtr create() { return std::make_shared<FunctionStrcmp>(); }
  336: 
  337:     String get_name() const override { return name; }
  338: 
  339:     size_t get_number_of_arguments() const override { return 2; }
  340: 
  341:     DataTypePtr get_return_type_impl(const DataTypes& arguments) const override {
  342:         return std::make_shared<DataTypeInt8>();
  343:     }
  344: 
  345:     Status execute_impl(FunctionContext* context, Block& block, const ColumnNumbers& arguments,
  346:                         size_t result, size_t input_rows_count) const override {
  347:         const auto& [arg0_column, arg0_const] =
  348:                 unpack_if_const(block.get_by_position(arguments[0]).column);
  349:         const auto& [arg1_column, arg1_const] =
```
Lines 353-389: matched function symbol scalar_vector
```text
  353: 
  354:         if (auto arg0 = check_and_get_column<ColumnString>(arg0_column.get())) {
  355:             if (auto arg1 = check_and_get_column<ColumnString>(arg1_column.get())) {
  356:                 if (arg0_const) {
  357:                     scalar_vector(arg0->get_data_at(0), *arg1, *result_column);
  358:                 } else if (arg1_const) {
  359:                     vector_scalar(*arg0, arg1->get_data_at(0), *result_column);
  360:                 } else {
  361:                     vector_vector(*arg0, *arg1, *result_column);
  362:                 }
  363:             }
  364:         }
  365: 
  366:         block.replace_by_position(result, std::move(result_column));
  367:         return Status::OK();
  368:     }
  369: 
  370: private:
  371:     static void scalar_vector(const StringRef str, const ColumnString& vec1, ColumnInt8& res) {
  372:         size_t size = vec1.size();
  373:         for (size_t i = 0; i < size; ++i) {
  374:             res.get_data()[i] = str.compare(vec1.get_data_at(i));
  375:         }
  376:     }
  377: 
  378:     static void vector_scalar(const ColumnString& vec0, const StringRef str, ColumnInt8& res) {
  379:         size_t size = vec0.size();
  380:         for (size_t i = 0; i < size; ++i) {
  381:             res.get_data()[i] = vec0.get_data_at(i).compare(str);
  382:         }
  383:     }
  384: 
  385:     static void vector_vector(const ColumnString& vec0, const ColumnString& vec1, ColumnInt8& res) {
  386:         size_t size = vec0.size();
  387:         for (size_t i = 0; i < size; ++i) {
  388:             res.get_data()[i] = vec0.get_data_at(i).compare(vec1.get_data_at(i));
  389:         }
```

### 2. `regression-test/suites/query_p0/sql_functions/string_functions/test_split_by_string.groovy`
Lines 33-69: matched task/root-cause token
```text
   33:     // split by string
   34:     qt_sql "select split_by_string('1,,2,3,,4,5,,abcde', ',,');"
   35:     qt_sql "select split_by_string('abcde','');"
   36:     qt_sql "select split_by_string('','');"
   37:     qt_sql "select split_by_string('',',');"
   38:     qt_sql "select split_by_string('','a');"
   39: 
   40:     qt_sql "select split_by_string('1,,2,3,,,,,,4,5, abcde', ',,');"
   41:     qt_sql "select split_by_string(',,,,',',,');"
   42:     qt_sql "select split_by_string('a,,b,,c',',,');"
   43:     qt_sql "select split_by_string('a,,b,,c,,',',,');"
   44:     qt_sql "select split_by_string(',,a,,b,,c,,',',,');"
   45:     qt_sql "select split_by_string('null',',');"
   46: 
   47:     def tableName1 = "test_split_by_char"
   48: 
   49:     sql """DROP TABLE IF EXISTS ${tableName1}"""
   50:     sql """ 
   51:             CREATE TABLE IF NOT EXISTS ${tableName1} (
   52:               `k1` int(11) NULL COMMENT "",
   53:               `v1` varchar(20) NULL COMMENT "",
   54:               `v2` varchar(1) NOT NULL COMMENT ""
   55:             ) ENGINE=OLAP
   56:             DUPLICATE KEY(`k1`)
   57:             DISTRIBUTED BY HASH(`k1`) BUCKETS 1
   58:             PROPERTIES (
   59:             "replication_allocation" = "tag.location.default: 1",
   60:             "storage_format" = "V2"
   61:             )
   62:         """
   63:     sql """ INSERT INTO ${tableName1} VALUES(1, 'abcde', '') """
   64:     sql """ INSERT INTO ${tableName1} VALUES(2, '12553', '') """
   65:     sql """ INSERT INTO ${tableName1} VALUES(3, '', '') """
   66:     sql """ INSERT INTO ${tableName1} VALUES(4, '', ',') """
   67:     sql """ INSERT INTO ${tableName1} VALUES(5, '', 'a') """
   68:     sql """ INSERT INTO ${tableName1} VALUES(6, 'a1b1c1d', '1') """
   69:     sql """ INSERT INTO ${tableName1} VALUES(7, ',,,', ',') """
```
Lines 90-126: matched task/root-cause token
```text
   90:             "replication_allocation" = "tag.location.default: 1",
   91:             "storage_format" = "V2"
   92:             )
   93:         """
   94:     sql """ INSERT INTO ${tableName2} VALUES(1, '1,,2,3,,4,5,,abcde', ',,') """
   95:     sql """ INSERT INTO ${tableName2} VALUES(2, 'abcde','') """
   96:     sql """ INSERT INTO ${tableName2} VALUES(3, '', '') """
   97:     sql """ INSERT INTO ${tableName2} VALUES(4, '', ',') """
   98:     sql """ INSERT INTO ${tableName2} VALUES(5, '', 'a') """
   99:     sql """ INSERT INTO ${tableName2} VALUES(6, '1,,2,3,,,,,,4,5,,abcde', ',,') """
  100:     sql """ INSERT INTO ${tableName2} VALUES(7, ',,,', ',') """
  101:     sql """ INSERT INTO ${tableName2} VALUES(8, 'a,b,c', ',') """
  102:     sql """ INSERT INTO ${tableName2} VALUES(9, 'a,b,c,', ',') """
  103:     sql """ INSERT INTO ${tableName2} VALUES(10, null, ',') """
  104: 
  105: 
  106:     qt_sql "SELECT *, split_by_string(v1, v2) FROM ${tableName2} ORDER BY k1"
  107: 
  108:     // Case where both of operator are column string is covered by above test. 
  109:     sql """DROP TABLE IF EXISTS test_split_by_string_2"""
  110:     sql """
  111:             CREATE TABLE IF NOT EXISTS test_split_by_string_2 (
  112:               `rid` INT NULL,
  113:               `str` TEXT NULL,
  114:               `vc`  VARCHAR(5) NULL,
  115:               `chr`   CHAR(5) NULL,
  116:               `txt` TEXT NULL
  117:             ) ENGINE=OLAP
  118:             DUPLICATE KEY(`rid`)
  119:             DISTRIBUTED BY HASH(`rid`) BUCKETS 1
  120:             PROPERTIES (
  121:             "replication_allocation" = "tag.location.default: 1",
  122:             "storage_format" = "V2"
  123:             )
  124:         """
  125:     sql """ INSERT INTO test_split_by_string_2 
  126:             VALUES (1, "", "", "", ""),
```

### 3. `regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("fold_constant_string_arithmatic") {
   19:     sql "set enable_nereids_planner=true"
   20:     sql "set enable_fallback_to_original_planner=false"
   21:     sql "set enable_fold_constant_by_be=false"
   22: 
   23:     // append_trailing_char_if_absent
   24:     testFoldConst("select append_trailing_char_if_absent('', '!')")
   25:     testFoldConst("select append_trailing_char_if_absent(12345, '!')")
   26:     testFoldConst("select append_trailing_char_if_absent('a','c')")
   27:     testFoldConst("select append_trailing_char_if_absent('ac','c')")
   28:     testFoldConst("select append_trailing_char_if_absent(cast('a' as string), cast('c' as string))")
   29:     testFoldConst("select append_trailing_char_if_absent(cast('ac' as string), cast('c' as string))")
   30:     testFoldConst("select append_trailing_char_if_absent('hello!', '!')")
   31: //    testFoldConst("select append_trailing_char_if_absent('hello', '😊')")
   32: //    testFoldConst("select append_trailing_char_if_absent('hello😊', '😊')")
   33: //    testFoldConst("select append_trailing_char_if_absent('hello😊', '(ಥ _ ಥ)')")
   34:     testFoldConst("select append_trailing_char_if_absent('hello', ' ')")
   35:     testFoldConst("select append_trailing_char_if_absent('hello', '')")
   36:     testFoldConst("select append_trailing_char_if_absent('hello', '?')")
```

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`
Lines 46-82: matched method symbol castStringLikeLiteral
```text
   46: import java.io.UnsupportedEncodingException;
   47: import java.net.MalformedURLException;
   48: import java.net.URI;
   49: import java.net.URISyntaxException;
   50: import java.net.URLDecoder;
   51: import java.net.URLEncoder;
   52: import java.nio.charset.StandardCharsets;
   53: import java.security.MessageDigest;
   54: import java.security.NoSuchAlgorithmException;
   55: import java.util.ArrayList;
   56: import java.util.List;
   57: import java.util.regex.Pattern;
   58: 
   59: /**
   60:  * executable functions:
   61:  * concat
   62:  */
   63: public class StringArithmetic {
   64:     private static Literal castStringLikeLiteral(StringLikeLiteral first, String value) {
   65:         if (first instanceof StringLiteral) {
   66:             return new StringLiteral(value);
   67:         } else if (first instanceof VarcharLiteral) {
   68:             return new VarcharLiteral(value);
   69:         }
   70:         throw new AnalysisException("Unsupported string literal type: " + first.getClass().getSimpleName());
   71:     }
   72: 
   73:     /**
   74:      * Executable arithmetic functions concat
   75:      */
   76:     @ExecFunction(name = "concat")
   77:     public static Expression concatVarchar(StringLikeLiteral... values) {
   78:         final StringBuilder sb = new StringBuilder();
   79:         for (StringLikeLiteral value : values) {
   80:             sb.append(value.getValue());
   81:         }
   82:         return castStringLikeLiteral(values[0], sb.toString());
```
Lines 101-137: matched method symbol substringVarcharIntInt
```text
  101:         if (third <= 0) {
  102:             return "";
  103:         } else if ((third + leftIndex) > stringLength) {
  104:             rightIndex = stringLength;
  105:         } else {
  106:             rightIndex = third + leftIndex;
  107:         }
  108:         // at here leftIndex and rightIndex can not be exceeding boundary
  109:         int finalLeftIndex = first.offsetByCodePoints(0, (int) leftIndex);
  110:         int finalRightIndex = first.offsetByCodePoints(0, (int) rightIndex);
  111:         // left index and right index are in integer range because of definition, so we can safely cast it to int
  112:         return first.substring(finalLeftIndex, finalRightIndex);
  113:     }
  114: 
  115:     /**
  116:      * Executable arithmetic functions substring
  117:      */
  118:     @ExecFunction(name = "substring")
  119:     public static Expression substringVarcharIntInt(StringLikeLiteral first,
  120:                                                         IntegerLiteral second, IntegerLiteral third) {
  121:         return castStringLikeLiteral(first, substringImpl(first.getValue(), second.getValue(), third.getValue()));
  122:     }
  123: 
  124:     /**
  125:      * Executable arithmetic functions length
  126:      */
  127:     @ExecFunction(name = "length")
  128:     public static Expression lengthVarchar(StringLikeLiteral first) {
  129:         return new IntegerLiteral(first.getValue().getBytes(StandardCharsets.UTF_8).length);
  130:     }
  131: 
  132:     /**
  133:      * Executable arithmetic functions Lower
  134:      */
  135:     @ExecFunction(name = "lower")
  136:     public static Expression lowerVarchar(StringLikeLiteral first) {
  137:         StringBuilder result = new StringBuilder(first.getValue().length());
```

### 5. `regression-test/suites/mysql_fulltext_array_contains/load.groovy`
Lines 14-37: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("load") {
   19:     def test_basic_tables=["articles_uk_array", "articles_dk_array"]
   20:     def test_fulltext_tables=["fulltext_t1_uk_array", "fulltext_t1_dk_array"]
   21: 
   22:     def test_join_tables_t1=["join_t1_uk_array", "join_t1_dk_array"]
   23:     def test_join_tables_t2=["join_t2_uk_array", "join_t2_dk_array"]
   24: 
   25:     def test_large_records_tables_1=["large_records_t1_uk_array", "large_records_t1_dk_array"]
   26:     def test_large_records_tables_2=["large_records_t2_uk_array", "large_records_t2_dk_array"]
   27:     def test_large_records_tables_3=["large_records_t3_uk_array", "large_records_t3_dk_array"]
   28:     def test_large_records_tables_4=["large_records_t4_uk_array", "large_records_t4_dk_array"]
   29: 
   30:     for (String table in test_basic_tables) {
   31:         sql """ DROP TABLE IF EXISTS $table """
   32:     }
   33: 
   34:     for (String table in test_basic_tables) {
   35:         sql new File("""${context.file.parent}/ddl/${table}.sql""").text
   36:     }
   37: 
```
Lines 116-152: matched task/root-cause token
```text
  116:             // you can skip db declaration, because a default db has already been
  117:             // specified in ${DORIS_HOME}/conf/regression-conf.groovy
  118:             // db 'regression_test'
  119:             table tableName
  120: 
  121:             // default label is UUID:
  122:             // set 'label' UUID.randomUUID().toString()
  123: 
  124:             // default column_separator is specify in doris fe config, usually is '\t'.
  125:             // this line change to ','
  126:             set 'column_separator', ','
  127:             set 'timeout', '72000'
  128:             set 'columns', 'FTS_DOC_ID,a,tmpb,b=split_by_string(tmpb,\'\t\')'
  129:             // relate to ${DORIS_HOME}/regression-test/data/demo/streamload_input.csv.
  130:             // also, you can stream load a http stream, e.g. http://xxx/some.csv
  131:             file 'fts_input_data1.csv'
  132:             time 10000 // limit inflight 10s
  133: 
  134:             // stream load action will check result, include Success status, and NumberTotalRows == NumberLoadedRows
  135: 
  136:             // if declared a check callback, the default check condition will ignore.
  137:             // So you must check all condition
  138:             check { result, exception, startTime, endTime ->
  139:                 if (exception != null) {
  140:                     throw exception
  141:                 }
  142:                 log.info("Stream load result: ${result}".toString())
  143:                 def json = parseJson(result)
  144:                 assertEquals("success", json.Status.toLowerCase())
  145:                 assertEquals(json.NumberTotalRows, json.NumberLoadedRows)
  146:                 assertTrue(json.NumberLoadedRows > 0 && json.LoadBytes > 0)
  147:             }
  148:         }
  149:     }
  150: 
  151:     for (String tableName in test_large_records_tables_2) {
  152:         streamLoad {
```

### 6. `regression-test/suites/nereids_function_p0/scalar_function/Array.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("nereids_scalar_fn_Array") {
   19:     sql 'use regression_test_nereids_function_p0'
   20:     sql 'set enable_nereids_planner=true'
   21:     sql 'set enable_fallback_to_original_planner=false'
   22: 
   23:     // array avg
   24:     order_qt_sql_array_avg_Double "select array_avg(kadbl) from fn_test"
   25:     order_qt_sql_array_avg_Double_notnull "select array_avg(kadbl) from fn_test_not_nullable"
   26:     order_qt_sql_array_avg_Float "select array_avg(kafloat) from fn_test"
   27:     order_qt_sql_array_avg_Float_notnull "select array_avg(kafloat) from fn_test_not_nullable"
   28:     order_qt_sql_array_avg_LargeInt "select array_avg(kalint) from fn_test"
   29:     order_qt_sql_array_avg_LargeInt_notnull "select array_avg(kalint) from fn_test_not_nullable"
   30:     order_qt_sql_array_avg_BigInt "select array_avg(kabint) from fn_test"
   31:     order_qt_sql_array_avg_BigInt_notnull "select array_avg(kabint) from fn_test_not_nullable"
   32:     order_qt_sql_array_avg_SmallInt "select array_avg(kasint) from fn_test"
   33:     order_qt_sql_array_avg_SmallInt_notnull "select array_avg(kasint) from fn_test_not_nullable"
   34:     order_qt_sql_array_avg_Integer "select array_avg(kaint) from fn_test"
   35:     order_qt_sql_array_avg_Integer_notnull "select array_avg(kaint) from fn_test_not_nullable"
   36:     order_qt_sql_array_avg_TinyInt "select array_avg(katint) from fn_test"
```

### 7. `regression-test/suites/query_p0/sql_functions/array_functions/test_array_functions_by_literal.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_array_functions_by_literal") {
   19:         // array function
   20:         // array_nested function
   21:         qt_sql "select a from (select array(1, 1, 2, 2, 2, 2) as a) t"
   22: 
   23:     // array with decimal and other types
   24:     qt_sql_1 """select array(1.0,2.0,null, null,2.0);"""
   25:     qt_sql_1 """select array('a',2.0,null, null,2.0);"""
   26:     qt_sql_1 """select array(1,2.0,null, null,2.0);"""
   27:     qt_sql_2 """select array_sort(array(1.0,2.0,null, null,2.0));"""
   28:     qt_sql_3 """select array_min(array(1.0,2.0,null, null,2.0));"""
   29:     qt_sql_4 """select array_max(array(1.0,2.0,null, null,2.0));"""
   30:     qt_sql_5 """select array_avg(array(1.0,2.0,null, null,2.0));"""
   31:     qt_sql_6 """select array_sum(array(1.0,2.0,null, null,2.0));"""
   32:     qt_sql_7 """select array_product(array(1.0,2.0,null, null,2.0));"""
   33:     qt_sql_8 """select array_distinct(array(1.0,2.0,null, null,2.0));"""
   34:     qt_sql_9 """select array_intersect(array(1.0,2.0,null, null,2.0), array(1.0,2.0,null, null,2.0));"""
   35:     qt_sql_10 """select array_except(array(1.0,2.0,null, null,2.0), array(1.0,2.0,null, null,2.0));"""
   36:     qt_sql_11 """select array_union(array(1.0,2.0,null, null,2.0), array(1.0,2.0,null, null,2.0));"""
```

### 8. `regression-test/suites/query_p0/sql_functions/array_functions/sql/q04.sql`
Lines 1-20: matched task/root-cause token
```text
    1: DROP TABLE IF EXISTS ads_pi_cuser_all_info;
    2: CREATE TABLE IF NOT EXISTS ads_pi_cuser_all_info (
    3:                                        `corp_id` varchar(64) NOT NULL COMMENT '机构ID',
    4:                                        `staff_id` varchar(64) NOT NULL COMMENT '客户经理ID',
    5:                                        `external_user_id` varchar(64) NOT NULL COMMENT '外部联系人ID',
    6:                                        `is_deleted` int(11) REPLACE_IF_NOT_NULL NULL COMMENT '删除好友标识',
    7:                                        `main_id` largeint(40) REPLACE_IF_NOT_NULL NULL COMMENT '用户main_id',
    8:                                        `birthday` varchar(32) REPLACE_IF_NOT_NULL NULL COMMENT '客户生日',
    9:                                        `gender` tinyint(4) REPLACE_IF_NOT_NULL NULL COMMENT '用户性别',
   10:                                        `avater` text REPLACE_IF_NOT_NULL NULL COMMENT '用户头像地址',
   11:                                        `name` text REPLACE_IF_NOT_NULL NULL COMMENT '用户姓名',
   12:                                        `remark_name` text REPLACE_IF_NOT_NULL NULL COMMENT '客户经理备注姓名',
   13:                                        `type` tinyint(4) REPLACE_IF_NOT_NULL NULL,
   14:                                        `client_number` varchar(64) REPLACE_IF_NOT_NULL NULL COMMENT '上一次行为码',
   15:                                        `M0000001` int(11) SUM NOT NULL DEFAULT "0" COMMENT '预设用例分值，1000000取余',
   16:                                        `M0000002` int(11) SUM NOT NULL DEFAULT "0" COMMENT '预设用例分值，1000000取余',
   17:                                        `M0000003` int(11) SUM NOT NULL DEFAULT "0" COMMENT '预设用例分值，1000000取余',
   18:                                        `M0000004` int(11) SUM NOT NULL DEFAULT "0" COMMENT '预设用例分值，1000000取余',
   19:                                        `M0000005` int(11) SUM NOT NULL DEFAULT "0" COMMENT '预设用例分值，1000000取余',
   20:                                        `M0000006` int(11) SUM NOT NULL DEFAULT "0" COMMENT '预设用例分值，1000000取余',
```
Lines 52-72: matched task/root-cause token
```text
   52: "disable_auto_compaction" = "false",
   53: "enable_single_replica_compaction" = "false"
   54: );
   55: 
   56: INSERT INTO ads_pi_cuser_all_info
   57: (corp_id, staff_id, external_user_id, is_deleted, main_id, birthday, gender, avater, name, remark_name, `type`, client_number, M0000001, M0000002, M0000003, M0000004, M0000005, M0000006, M0000007, M0000008, M0000009, M0000010, M0000011, M0000012, M0000013, M0000014, M0000015, M0000016, M0000017, M0000018, M0000019, M0000020, product_reach_times, common_reach_times, last_action, qw_tag_ids, stgy_tag_ids, last_reached_task_id, last_reached_task_score, current_max_score_mode)
   58: VALUES('ww36b98e83f52f6bcc', '0af73fc236bf444aadc801cd4c416539', 'wmfvPXDAAA7OrmzTSkEVRkphuGx3hSVA', 0, '1604732822185627669', '', 2, 'http://wx.qlogo.cn/mmhead/9M0PhLTmTIeHGOibG2yxg90drr4nhu6NuJ5O4J9bskXicNShwsiaukk6g/0', 'mate20.0410q', 'mate20.0410q', 1, '', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, NULL, '45,34,22', NULL, '275', 0, NULL);
   59: INSERT INTO ads_pi_cuser_all_info
   60: (corp_id, staff_id, external_user_id, is_deleted, main_id, birthday, gender, avater, name, remark_name, `type`, client_number, M0000001, M0000002, M0000003, M0000004, M0000005, M0000006, M0000007, M0000008, M0000009, M0000010, M0000011, M0000012, M0000013, M0000014, M0000015, M0000016, M0000017, M0000018, M0000019, M0000020, product_reach_times, common_reach_times, last_action, qw_tag_ids, stgy_tag_ids, last_reached_task_id, last_reached_task_score, current_max_score_mode)
   61: VALUES('ww36b98e83f52f6bcc', '0af73fc236bf444aadc801cd4c416539', 'wmfvPXDAAAHCcW-cFR5U2yPG5zfAS4rg', 0, '1600777478614724671', '', 0, 'http://wx.qlogo.cn/mmhead/Q3auHgzwzM43qyI9vM4Q8jYrdl7ia8FakbibeTWnSmTVu7QjtxHLJib2g/0', 'iPhoneXS', 'iPhoneXS', 1, '', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, NULL, NULL, '56,34,35', NULL, NULL, NULL);
   62: INSERT INTO ads_pi_cuser_all_info
   63: (corp_id, staff_id, external_user_id, is_deleted, main_id, birthday, gender, avater, name, remark_name, `type`, client_number, M0000001, M0000002, M0000003, M0000004, M0000005, M0000006, M0000007, M0000008, M0000009, M0000010, M0000011, M0000012, M0000013, M0000014, M0000015, M0000016, M0000017, M0000018, M0000019, M0000020, product_reach_times, common_reach_times, last_action, qw_tag_ids, stgy_tag_ids, last_reached_task_id, last_reached_task_score, current_max_score_mode)
   64: VALUES('ww36b98e83f52f6bcc1', '0af73fc236bf444aadc801cd4c416539', 'wmfvPXDAAA7OrmzTSkEVRkphuGx3hSVA', 0, '1604732822185627669', '', 2, 'http://wx.qlogo.cn/mmhead/9M0PhLTmTIeHGOibG2yxg90drr4nhu6NuJ5O4J9bskXicNShwsiaukk6g/0', 'mate20.0410q', 'mate20.0410q', 1, '', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, NULL, NULL, '45,34', '275', 0, NULL);
   65: INSERT INTO ads_pi_cuser_all_info
   66: (corp_id, staff_id, external_user_id, is_deleted, main_id, birthday, gender, avater, name, remark_name, `type`, client_number, M0000001, M0000002, M0000003, M0000004, M0000005, M0000006, M0000007, M0000008, M0000009, M0000010, M0000011, M0000012, M0000013, M0000014, M0000015, M0000016, M0000017, M0000018, M0000019, M0000020, product_reach_times, common_reach_times, last_action, qw_tag_ids, stgy_tag_ids, last_reached_task_id, last_reached_task_score, current_max_score_mode)
   67: VALUES('ww36b98e83f52f6bcc2', '0af73fc236bf444aadc801cd4c416539', 'wmfvPXDAAAHCcW-cFR5U2yPG5zfAS4rg', 0, '1600777478614724671', '', 0, 'http://wx.qlogo.cn/mmhead/Q3auHgzwzM43qyI9vM4Q8jYrdl7ia8FakbibeTWnSmTVu7QjtxHLJib2g/0', 'iPhoneXS', 'iPhoneXS', 1, '', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, NULL, NULL, '22,25,34', NULL, NULL, NULL);
   68: 
   69: 
   70: select stgy_tag_ids from ads_pi_cuser_all_info WHERE arrays_overlap(split_by_string(stgy_tag_ids,','),['23','22']);
   71: 
   72: select * from ads_pi_cuser_all_info WHERE arrays_overlap(split_by_string(stgy_tag_ids,','),['23','22']) and arrays_overlap(split_by_string(stgy_tag_ids,','),['35']);
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
