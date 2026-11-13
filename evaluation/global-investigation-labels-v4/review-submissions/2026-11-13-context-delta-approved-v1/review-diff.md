# 增量复核批次（仅变化项）

既有批准保留，不要求重签。此页不是待填表格，也不会自动批准任何内容。
审查者只需确认本批支持哪些变化；可按案例或变化项说明驳回、证据不足或暂不判断。
系统负责登记精确哈希及选择范围；不需要人工复制 payload 哈希或填写 JSON。
确认只授权评估标签，不授权编辑、执行、运行成功或发布。人工结论仍可被后续证据修正。

冻结批次 SHA256：`3dcaaa86d1d1f7532136100d5e7075caf54fb58e8f763370caf562c47336b065`。
变化项数量：22；未列出的既有判断无需再次确认。

## historical-auth-61631-v1

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/processor/pre/PlanPreprocessor.java

变化项 `b34be3ba7842410e8c159983d301be9a66055be186946170e19d50adf4528118`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": true,
  "unrelated": false,
  "blob_id": "72858668bc512f199ac9a39181eabda2527fd451"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/RangerDataMaskPolicy.java

变化项 `92ada4edad54b61a1d1994bd4d4755b5667e6a6b46bfa610d180fc56dc0b2f98`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": true,
  "unrelated": false,
  "blob_id": "91010f80cb378f060f74fb4333622f3f6376aeca"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/catalog/authorizer/ranger/RangerAccessController.java

变化项 `b1483381a48bbd2b84faa8b7f20d28f67299bf1182e67d645e307e4c204a6c6d`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": true,
  "unrelated": false,
  "blob_id": "7a2779b43b1c6b49f732f538c41e4f15778709dc"
}
```

## historical-auth-67345-v1

### context：fe/fe-type/src/main/java/org/apache/doris/catalog/Type.java

变化项 `e6572ecb49fbcb999a5d94d022f04ef1d6e976aabd60bcb2dd58b86fdc52264e`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": true,
  "relevant": false,
  "unrelated": false,
  "blob_id": "38dcd8f359c180d39cc64b10aee4e319f6f55014"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DictionaryColumnDefinition.java

变化项 `2682b7e8eb7de66b14e85ac28fd82db9d5b66711c57d4199135a1562869f8e9e`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": true,
  "relevant": false,
  "unrelated": false,
  "blob_id": "93ad0cdd72428a4b9dc1e05927616d3e5b9f1bee"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/qe/ShowResultSetMetaData.java

变化项 `c51fc17d608bbd27d0767f10fef154d187db7c9ca0a4d856ef71bd4a96fd4a8a`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": true,
  "relevant": false,
  "unrelated": false,
  "blob_id": "988828e06efc5b155037f040ec861961a395590f"
}
```

## issue-51062-modulo-boundary

### context：regression-test/suites/correctness_p0/test_orderby_mod.groovy

变化项 `2f88cf46fb71f58cf01b720b46f915c1d3999ecfd53936b1bbf77af4e0d6727a`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": false,
  "unrelated": true,
  "blob_id": "2bcdee3d6d2d78bd0d797b9d49e9bda03895799f"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/pattern/generator/javaast/EnumDeclaration.java

变化项 `eb2ad28263934bdeabdc473a6b113d15e69c6bdce2bd1c49f7411087322cb416`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": false,
  "unrelated": true,
  "blob_id": "f648cd5a460c7095642523af2d6c554a00f6807c"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/pattern/generator/javaast/InterfaceDeclaration.java

变化项 `429b62da66bdfcdbca9f19481186e110141bcc15c4e7795389f06b740238ba70`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": false,
  "unrelated": true,
  "blob_id": "79b6d0910bd122c02e4ba95647097db4bd5dab0f"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/pattern/generator/javaast/ClassOrInterfaceModifier.java

变化项 `8bb4f3e2d537d7ae2b6c1f2f18a0e8a1b39946a25a8aeffcbb563d86a2b3c5bf`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": false,
  "unrelated": true,
  "blob_id": "5a78ab9bef4c5c393f1da65790acedf100ba1d2b"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/BinaryArithmetic.java

变化项 `4092e01f00b1a65bdd94d8b2d5400cdb749c8bfdf4b5c9bb40b5cee0f7a2dda9`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": false,
  "unrelated": true,
  "blob_id": "54bfe60ad822d52f4471d8ffa45cb6fd72dde1e8"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ArithmeticFunctionBinder.java

变化项 `1313935b85c1d8b7cd8d6d5e22248daa327bfa9eca2b186189975bce92f4e206`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": false,
  "unrelated": true,
  "blob_id": "102637a2abcd4e3ed84aa34f5b8ef5825aacb51f"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/pattern/generator/javaast/ClassDeclaration.java

变化项 `2e91a3b9d01f0482aa25658324d63d5dc37727c15766f811aea52f5d19c02844`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": false,
  "unrelated": true,
  "blob_id": "f210e240146383465cb2c24621150d92f0b0b5aa"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/pattern/generator/JavaAstBuilder.java

变化项 `4863a811e9d27bdb1c62b8ed5317b618e62e135b4d6c67cae03b741c978bdb4f`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": false,
  "unrelated": true,
  "blob_id": "d632d7c0b21f085406ca726c01794ed7fa54f4da"
}
```

## issue-51168-create-view-analysis

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/OneRewriteRuleFactory.java

变化项 `3b14f6be04b65cfbacdd95cf4dca1830b5f2bdec42b836103fb19220015046d0`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": true,
  "relevant": false,
  "unrelated": false,
  "blob_id": "5ba245cf7ff3a3007900aa9c25203ac5eb5b0b86"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/OneAnalysisRuleFactory.java

变化项 `52048be0d7da7bc5d8256e29d84b36817f9b1a935c03f99f194aefd4936972c8`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": true,
  "relevant": false,
  "unrelated": false,
  "blob_id": "595c63181345ec68d25a43d04ec34ba4abb0d00b"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/AbstractPlan.java

变化项 `296366081bcdda0499fed6d1608d3c6e99967147c222fa9e82604c2736f2e469`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": true,
  "relevant": false,
  "unrelated": false,
  "blob_id": "5b08bdd2e5b034e467c466e90148145b75bb2b2b"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/AnalyzeCTE.java

变化项 `2cc230c528b9f112e899f37c56d30f4bda2858680b6a2bf15a58cc5cd52e35de`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": true,
  "relevant": false,
  "unrelated": false,
  "blob_id": "129b0860a74ee49aacd07ea37849d2fa1cb49431"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/jobs/executor/AbstractBatchJobExecutor.java

变化项 `7c29f7bf3bcece3a33d120cac8df09d7d5250cf947bf4aefe535243b19b81173`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": true,
  "relevant": false,
  "unrelated": false,
  "blob_id": "4eebf6ffc05f4b5b907024176d60989fc782b541"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/Command.java

变化项 `7475226a557642da09f044561a0cebcef0de6e07d2c0b3bd20c05a6ac40d7616`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": true,
  "relevant": false,
  "unrelated": false,
  "blob_id": "363adb63945cf1bba33345bfe62bb365e816da92"
}
```

## issue-51188-mysql-local-infile

### context：fe/fe-core/src/main/java/org/apache/doris/mysql/MysqlSerializer.java

变化项 `ff1693532908f8582e0c03808e5ac8bfb9a47737f6b7098cc778052d08ad0792`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": false,
  "unrelated": true,
  "blob_id": "a04f0e7d56ad47df17dc60a5b58895d85ae88cc5"
}
```

## issue-66419-mysql-load-reserved-identifier

### context：fe/fe-core/src/main/java/org/apache/doris/mysql/MysqlSerializer.java

变化项 `af7b6975b193c4d6cfd1670199814c2a09f5884f207a2020f1fbf68b864ae644`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "read_only": false,
  "relevant": false,
  "unrelated": true,
  "blob_id": "a04f0e7d56ad47df17dc60a5b58895d85ae88cc5"
}
```
