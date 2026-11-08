# #51062 测试角色修订（供回执第 4 节签字）

- 将 `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy` 从 required_files 改列 required_companions。
- required_files 仅剩 `be/src/vec/functions/modulo.cpp`（生产缺陷职责）。
- required_companions 现为：number_traits.h、function_arithmetic_test.cpp、test_mod.groovy（核对证据，不计生产 top-5）。
- 规范化新哈希（json.dumps sort_keys, separators=(',',':'), ensure_ascii）：
  `69d3cd49bed151a7fdc12fa09806e31e67bf9a5ec9690d4e0923e4f1652a7304`
- 原 pending-v4 密封件与旧哈希 `9b73dfdf9c551f88d3cac9f4093145e1aff959465fca7a5ec0faf2efe34dc9a1` 不变；本目录为包外修订件。
