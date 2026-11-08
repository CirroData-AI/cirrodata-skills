# 增量复核批次（仅变化项）

既有批准保留，不要求重签。此页不是待填表格，也不会自动批准任何内容。
审查者只需确认本批支持哪些变化；可按案例或变化项说明驳回、证据不足或暂不判断。
系统负责登记精确哈希及选择范围；不需要人工复制 payload 哈希或填写 JSON。
确认只授权评估标签，不授权编辑、执行、运行成功或发布。人工结论仍可被后续证据修正。

冻结批次 SHA256：`6687b84a1a1c0f92009ece6bff682f847fd8540e1fad780f70dd635eac144028`。
变化项数量：134；未列出的既有判断无需再次确认。

## community-66024-v1

### context：fe/fe-core/src/main/java/org/apache/doris/cloud/CacheHotspotManager.java

变化项 `25b7507eac5a4190b18b132ed4381be54f06f8beaa22b2b89c758cecd269a07a`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "d849d11e8432f47ecb8e02b05d6e3792097ec709"
}
```

### context：samples/doris-demo/doris-source-demo/src/main/java/org/apache/doris/sdk/DorisReaderExample.java

变化项 `65bdb8357a57b353561d1555b34bd2fa670c348644c74aea26c9e1a585b7ea8c`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "03bebef58d87a18a9aca9cd0de88bd21a5b08ed0"
}
```

## community-68714-v1

### context：fe/fe-core/src/main/java/org/apache/doris/datasource/lance/source/LancePredicateConverter.java

变化项 `28e192affa233b129cb27d784ab11acdd8c383bccebf0794b307b7e7d86fcdd8`；准确基线 `5dbec55b399c2c4323f565bb2c6745cacb574416`。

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
  "blob_id": "784896eff0970848598d3dd301757367763cf38a"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnBE.java

变化项 `935a91902b2ba8102f6c24322969ebae0c1edce54c04d1426b83b98bcf9e2d89`；准确基线 `5dbec55b399c2c4323f565bb2c6745cacb574416`。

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
  "blob_id": "fb88caa081b6c5b3caafdf349d33af45289d73f3"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SimplifyInPredicate.java

变化项 `1a7c1d2952a4c1e4c758e4def240c38f9b2938b03a861aef60883522af2fc334`；准确基线 `5dbec55b399c2c4323f565bb2c6745cacb574416`。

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
  "blob_id": "b66db8e66f0d03b3d3b4c95c382410eb6d299c50"
}
```

## community-68722-v1

### case_decision

变化项 `be82e91af30487a62ccc26e2e2c00d264ef78cbc4578de8dc8c66057a60132e9`；准确基线 `5dbec55b399c2c4323f565bb2c6745cacb574416`。

原批准：
```json
"supports_responsibility_draft"
```

待判断：
```json
"evidence_insufficient"
```

## community-68749-v1

### context：fe/fe-core/src/main/java/org/apache/doris/catalog/DistributionInfo.java

变化项 `040f55144882e8d8d86514ccce29cb059d740a797f36b68cb22b3664a9501f1f`；准确基线 `5dbec55b399c2c4323f565bb2c6745cacb574416`。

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
  "blob_id": "955b692a2fcfa01fe9646ec9a869445073d5d8a7"
}
```

## community-69062-v1

### case_decision

变化项 `fb8a2898b28e7e891789e08fbb1d78825865b8127489dfc9ab4b6f97b56941b5`；准确基线 `5dbec55b399c2c4323f565bb2c6745cacb574416`。

原批准：
```json
"supports_responsibility_draft"
```

待判断：
```json
"evidence_insufficient"
```

## development-68716-41-v1

### case_decision

变化项 `91eb948bf1a58d40e618c95a8940bded75dcd8746739921def3e81240df3abd6`；准确基线 `5dbec55b399c2c4323f565bb2c6745cacb574416`。

原批准：
```json
"supports_responsibility_draft"
```

待判断：
```json
"evidence_insufficient"
```

## historical-auth-61631-v1

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/ExpressionRewrite.java

变化项 `de9230eab65bc6c605e9335c829ce5b16e3b1be7d47fadba8c81b7798c1dc277`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "e41ce5c39925d9c06dcba918c22ea9cb1b25530b"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/UserIdentity.java

变化项 `a22c36c73d7aca74395e3e13b6405bc2fb6640c8046839fc25a514f72502d53f`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "309e5d82ba79aee0e005e25632a998329c611a92"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/RangerDorisAccessControllerFactory.java

变化项 `55bba4cdd071182c26d23a5c2c6635d04d787f56e6eb008dd513d191d23f2496`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "28093ad7886ee7c2c9630655285e4a9d9efa123f"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/PrivBitSet.java

变化项 `4f03a3733544bfe95d477d31a80e0aca761b4b16f68e025996dcc1029dac507d`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "fdab4c1a63db7c09646a58d3ad32692236fa7dd1"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/catalog/authorizer/ranger/doris/RangerDorisResource.java

变化项 `d88d8d823464edf176f3c121c6d86f6072f91533cca786d3cb22cb8911c1a3c4`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "672c06ec2813dcbf803972bc6645a2a3829f04a0"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/CTEInline.java

变化项 `b90d8887a41eba87ec45687c39ba6d3790bb2e3de3099334140000f344317966`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "22ec72c99c5559d2cde4d22d95701030184d57af"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/processor/pre/PullUpSubqueryAliasToCTE.java

变化项 `3113d2a363b35992e98263506480d78d729c638e29979d051dea06a0bb810561`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "18ac63dc60084b19c01c04e7352d59af9835ddb4"
}
```

### responsibilities

变化项 `d2b1f3582761af2e27e9ce0aee8178a58a9444f20427bc3cca2aa136c1029c73`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

原批准：
```json
null
```

待判断：
```json
{
  "groups": [
    {
      "required_files": [
        "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/CheckPrivileges.java"
      ],
      "required_companions": [
        "fe/fe-core/src/main/java/org/apache/doris/catalog/authorizer/ranger/doris/RangerDorisAccessController.java",
        "fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/AccessControllerManager.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/jobs/executor/Rewriter.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/UserAuthentication.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/ColumnPruning.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/RewriteCteChildren.java"
      ]
    }
  ],
  "source_blobs": {
    "fe/fe-core/src/main/java/org/apache/doris/catalog/authorizer/ranger/doris/RangerDorisAccessController.java": "9ed9daa08f8604df6c025f3ea98e3ebe91ba7ce4",
    "fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/AccessControllerManager.java": "121d5a1f3949937f11017614ddb91a9ffd920d96",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/jobs/executor/Rewriter.java": "a814d903a3421784aa6c7ad843a98731705b2b48",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/UserAuthentication.java": "6bfe9efb3d4c1d90bcaffbdb94dbe99ccd6b8248",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/CheckPrivileges.java": "b65f7245ca7603827e2c9e925deaaaff257b96ec",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/ColumnPruning.java": "cc2eb7d2057dce85b25374781654f33137d67326",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/RewriteCteChildren.java": "31aeb0be1bafe7929456b32a7d18b9ba9b5eefc9"
  }
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/AnalyzeCTE.java

变化项 `2cf7dd4d4f768a3d0a338936163403c2a9ec42c522f217a60355b158c5ebfad4`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "4287e8ca7dea2cd17c460cfec1f361c7d6fd0c76"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/CascadesContext.java

变化项 `5f305011d550de65d0a69864b2e9a08c0d7a21c2a0cbd74982ee8007b6ad5299`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "6980765049f37b3473b02741d1a15b80a18a5830"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/catalog/authorizer/ranger/doris/RangerDorisPlugin.java

变化项 `0628ab78f51ecea9d72985c1e1ef5c1e99f9f1ae6090388c558ddb638e0fac3c`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "0da65aaeb7f097f707e4d99c74a77e64b7ee16a1"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/CTEContext.java

变化项 `d7bcb36e6408eef2c9e64d0c073d874174a74809d55a14591af4fb41ef2d4b50`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "f2266133b31baf4f32e3c1fd62c0e393aff10f91"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/cluster/ClusterNamespace.java

变化项 `209218401f7446d569e8ebcf6f157d08ce4536e3524d22dbdfd3c524d721db4f`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "85e63a579403a98460fb70b91a826d18370c0f68"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/StatementContext.java

变化项 `45778b18d2d4e7fa2f1a8415fd3aa9865c7c4d04971c53c736ad44cfcdbe4e41`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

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
  "blob_id": "c7d1d638ddebac5facc494304770b9835268f24d"
}
```

### case_decision

变化项 `0579f2b83cded48cdee1d834cda7caba44101783b3a3370fbd988b2297e10059`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

原批准：
```json
null
```

待判断：
```json
"supports_responsibility_draft"
```

### coverage:assistance

变化项 `bbabf13cc05c7de6e7d3efe9e26a3461b132c967c7d112f0b23eb243b081eb29`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

原批准：
```json
null
```

待判断：
```json
"autonomous"
```

## historical-auth-67345-v1

### case_decision

变化项 `ea1b9e427b53e6891cde86f54ca2eb8d53764aeb408f9ddeb1682e23a327ceaf`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

原批准：
```json
null
```

待判断：
```json
"supports_responsibility_draft"
```

### context：fe/fe-core/src/main/java/org/apache/doris/dictionary/Dictionary.java

变化项 `836a8da93d15635239b1cae1b35423644d9ff312bf713e3a2b1391a8c9d97fe1`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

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
  "blob_id": "09d790b6fded88ae7c07dcb67434081e41ef9f3f"
}
```

### coverage:assistance

变化项 `e77d8b8b3c3d5bd9ca615519fbf0613b27ab9747a62cc085fa1ab4c6d340cc59`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

原批准：
```json
null
```

待判断：
```json
"autonomous"
```

### context：fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/Role.java

变化项 `d8a1bac021a759c0f6fb3baf55b6c52ceb50e3f6663a2b82a065c3ac381cbeb8`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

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
  "blob_id": "36ea09ff11ea4b4afcb3612cc215c841efe7384f"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/RoleManager.java

变化项 `8e8815ff74c8bc0ff966180c984ec0d629f36c74185d581a853ac9e84be9261e`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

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
  "blob_id": "e1351663b4a8fc0cdc90cf0693bdb3465175fc6c"
}
```

### responsibilities

变化项 `470c408dcdd9ddca8973009e32b5f4523b10cfca999d1b6bee1943c12ab23852`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

原批准：
```json
null
```

待判断：
```json
{
  "groups": [
    {
      "required_files": [
        "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ExplainDictionaryCommand.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowDictionariesCommand.java"
      ],
      "required_companions": [
        "fe/fe-core/src/main/java/org/apache/doris/dictionary/DictionaryManager.java",
        "fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/Auth.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/Command.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateDictionaryCommand.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/DropDictionaryCommand.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowCommand.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateDictionaryInfo.java",
        "fe/fe-core/src/main/java/org/apache/doris/qe/StmtExecutor.java"
      ]
    }
  ],
  "source_blobs": {
    "fe/fe-core/src/main/java/org/apache/doris/dictionary/DictionaryManager.java": "b389f4756c1efc4e6bb77f72c5d641a7e17e0c0e",
    "fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/Auth.java": "75fcced4f2a8258492ca02b5556512b4de0cc95a",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/Command.java": "b0f0b78d62af2b649b48ea9735dc821e311d32de",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateDictionaryCommand.java": "e09d3cf6da7032f9b83d24f10d580346f78366c6",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/DropDictionaryCommand.java": "3e7a564e58b6ecb19e2e4f60338f6351e9bca5bb",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ExplainDictionaryCommand.java": "c6a6fa449c727a94835154cf1e53e1b1833d0101",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowCommand.java": "39f91cfa544728ee4952b7ad3c5198296554ccac",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowDictionariesCommand.java": "a5b332ced4dbd262f03e9e528c39893d0d53ac89",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateDictionaryInfo.java": "9e18e41c2a08345ee33915641d47a7571f63e08c",
    "fe/fe-core/src/main/java/org/apache/doris/qe/StmtExecutor.java": "7645633095154a1d56aaffc65300dad8909cb734"
  }
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java

变化项 `f6b95367c60517d8863bcad9eed2f3be29f101ace3a9de0f235130e81f41edcc`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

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
  "blob_id": "b27aa93a45f68c33546c3ffcdf2300a1015335ff"
}
```

### context：fe/fe-connector/fe-connector-hms/src/main/java/org/apache/hadoop/hive/metastore/HiveMetaStoreClient.java

变化项 `aedc11dc34335eaa96c596f46f580302f5e763b177f6765824283b2c146a8c4b`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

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
  "blob_id": "ca5113a57d8deed5587ec0b46d3e98c33b9a96ef"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/qe/ConnectContext.java

变化项 `16a84fff6c7b39ba6608e845c680ebd2c7114adb375047d46c6fa7bf2c597e06`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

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
  "blob_id": "06e4a95316f0fd12ee13062801a0845084e8577a"
}
```

### context：fe/fe-common/src/main/java/org/apache/doris/common/PatternMatcher.java

变化项 `f4c671c3e571955f563e68214572806cd950400bfa8f9795bb0d15741733bab3`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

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
  "blob_id": "fddc6caa05597d77f5135462d42339bb653f520f"
}
```

## historical-storage-68715-v1

### case_decision

变化项 `c092e6f87e06e9def7419cc6f9b0831a89c93b5e71276a036a91ac3debbd5478`；准确基线 `0c29961f45ee976ef61c6a5dfe7b38b40a6ec131`。

原批准：
```json
null
```

待判断：
```json
"evidence_insufficient"
```

### coverage:assistance

变化项 `f0a05d7b98f06024179154d2a2ba9b17b5a7a7c14aad49675f07cca2093c2900`；准确基线 `0c29961f45ee976ef61c6a5dfe7b38b40a6ec131`。

原批准：
```json
null
```

待判断：
```json
"autonomous"
```

## issue-50939-numeric-date-cast

### context：be/src/gutil/strings/split.h

变化项 `d674c3792e4fa10e4d8e89c08d276d1c2ba8b510c0324c95bfccf9d694aaa53e`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "da91c90e764c6e31cd0a539f6b4cf3e6f3a11805"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteral.java

变化项 `be9fa9e479e5234aec5f18de1968b4a5c2a1445cbc42fbd4846287f31fbe5851`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "67659b0ac2f078ee80a960262082e48a1fd9e229"
}
```

### case_decision

变化项 `2b1ef4d71f6775816c1e054768e9f78ca5057ef92d8dc46652840cefbf5c94ae`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"supports_responsibility_draft"
```

### context：be/test/vec/exec/column_type_convert_test.cpp

变化项 `309cd3ae68c73f2e4dffdb2e1deb4abde5bdea65994a4dd704ab0c250ce1a672`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "bbc5a5b947c17cb7c56584a83997c1152f6314f3"
}
```

### coverage:assistance

变化项 `94c9978cac6617dc0aa50bcee5f1aa88bebef9daa5c047df600e39c70e378332`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"autonomous"
```

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/LiteralExpr.java

变化项 `53e4d95fa8738429251a3fb8ebc907d54cf3c4697231fd5e03b03cef2049dd36`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "6f3ca405d95c2ed773f69ac0204abfa4502d1a07"
}
```

### context：be/src/vec/core/types.h

变化项 `3e5e5413f74717a0821da05242081543b4f9f4db6943a665d7a42008a7bfe267`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "f2cf96d9d0de8b73c94493de980610d30f2b7c5e"
}
```

### context：be/src/vec/functions/function_convert_tz.cpp

变化项 `2a751b10d83a036057398c36b22f67fd7838b580ed96eed2f34eab96e7fe50fe`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "f5e66f9b5553fc90e84327cb53e057cb6ead0998"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateV2Literal.java

变化项 `ff6790016f6dedda4bc91cc7f60ea1a1ac6c353220e242a6ac3181fa67fc5c43`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "1534d5518508fab2835196291743e075f6192fed"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/rewrite/EraseRedundantCastExpr.java

变化项 `370512c310bd29d1cee48767fe929c445dc10341bd386b65d6b1fd90a040133c`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "829562f783329d3ae09bef317616b88b27160273"
}
```

### context：samples/doris-demo/flink-demo-v1.1/src/main/java/org/apache/doris/demo/flink/converter/DateToStringConverter.java

变化项 `f10f8e96a9dfdab3be0cb215a3b3449001991349bf4da0825d0d303c7f46801e`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "fec014e53952cadcdaa963660f96844a56d8dc85"
}
```

### context：be/src/util/binary_cast.hpp

变化项 `30608b3faa4cefa00a363820c5855b6f01576a86db471167e96da13b2c53ae62`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "8a91ab3a57915206c4848f4f4766771d0d5fb3d2"
}
```

### context：be/src/vec/core/call_on_type_index.h

变化项 `0c682ed898225ae5b2de73cb4fcf5e8c6a6ae7183fbbc169febc9166120cb35e`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "e64e2003cb56435a4ebf913a7ef857206d614e07"
}
```

### context：be/src/vec/exec/format/column_type_convert.h

变化项 `e2c883f2df200b208928638cb501cbd73a61cccf79ec7e13197fb742c4d49513`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "ca82e0ecb5c60f70b292e4f9aed57edf04bc9e44"
}
```

### context：be/src/vec/data_types/data_type_date.cpp

变化项 `b3299e1d882d6b342f0451aaa6c5543411aff2d1a8cec2709baeec2bf8e4f051`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "da2b939ccfc69e34ba3113820e40081f64e63520"
}
```

### context：be/src/vec/functions/function_cast.cpp

变化项 `782305d03743c237e1bc82a391f323a098bd9da13c2c96354e908158bf398508`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "9a0ec0ad61a615459a0bd46c58d578cae64859ce"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/ConvertTz.java

变化项 `b4ea775301e3e2989e2c5a6f09590a99d500fe693f6660f32f872ee568d3e0c8`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "2dbd5cbd31b8a95e7dba975fd07f5850d5737c45"
}
```

### context：be/src/vec/functions/function_convert_tz.h

变化项 `cdba8bc1a11d4efedb52cbdfef800bf2b6b3f9767d3f9626f92b63f9c7173ff2`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "b570c6d3153909076de5ce61c73cbe721b934c35"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeV2Literal.java

变化项 `5c7080decede67269a5bfa2dd204c83fdfde741ed6c7901ba41268dfa2fa9f10`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "759c83c031bb46bfd1856ad7daf8d88ff3b1b9e4"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/check/CheckCast.java

变化项 `dba35139db30d900d68d8bcd6002d35041fb0d9b49891ef8c92c1ff3f596d1b2`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "35144b6e9b542a8671d21ed96dfe5f02e4489018"
}
```

### context：be/src/vec/exec/format/parquet/parquet_column_convert.h

变化项 `f14ac42a87369b32e9cade968525bf8db18cbfdee0774ecccbcb3f579abbb968`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "4bf8cbdbf8a652cea061176fc2422097c678d598"
}
```

### context：be/src/vec/data_types/convert_field_to_type.cpp

变化项 `cc21857d28bc0d708d3485f07137a2c00ad28d1939fb8644a5f77d32cd04d9fd`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "5a50b446b9b95b97a2f310342f26d94f5929a2af"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/DateLiteral.java

变化项 `c5cd6d72774a7203eea40652e865e831a3c0834eb8f97391a941d3d2d1dd30c4`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "4ad13af1f8ca41877a8718c4b069e136de2c82a4"
}
```

### responsibilities

变化项 `e07f0008d371771766703071061ab9ce503734a3db634a1dfac261c565f49587`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "groups": [
    {
      "required_files": [
        "be/src/vec/functions/function_cast.h"
      ],
      "required_companions": [
        "be/src/vec/runtime/vdatetime_value.cpp",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Cast.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteral.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java",
        "regression-test/suites/correctness_p0/test_cast_date_decimal.groovy"
      ]
    }
  ],
  "source_blobs": {
    "be/src/vec/functions/function_cast.h": "2d051bf51b03c7afc293c96f7c8dad16b71d8fee",
    "be/src/vec/runtime/vdatetime_value.cpp": "ef6aa7e95eb38893f5db183c21fd3a37baeb8e40",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Cast.java": "127cdabb001d751216f853237937d0902ccefd67",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteral.java": "f94af016ba0a68b7e5f95b0c1b754b5dd7d41a1f",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java": "8a8ded537c8a0b04276eaf52823a5180ac66c4b9",
    "regression-test/suites/correctness_p0/test_cast_date_decimal.groovy": "0593116df11494e5be12f20ba7b282d0da4c7414"
  }
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/DateTimeExtractAndTransform.java

变化项 `6ceb888a98f4b9f320b4ca9b5db8f863c77cfe3dafe2a2f9a04f542f18790c65`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "f12985b3ffdbf013daeab0193c96cafa625488f6"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java

变化项 `5a8617f4a6b3c3170f99053ecc86c9fe8bf65716def3937f1b5e8dc1d8932954`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "d9b794707f9db661a6a3bc164ea91e5738a598e2"
}
```

## issue-51008-distribution-column-length

### context：pytest/lib/palo_client.py

变化项 `50fa48ac59b09a07f265eb66776af09120ef3c7c58df5fe974f3af52302ec2b9`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "3a7034fef5175373dfc925bd2bd30c8b826c0547"
}
```

## issue-51062-modulo-boundary

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/ArithmeticExpr.java

变化项 `a5d9748b52aa4e5661aabe0562abd358883eb29959d21c028d52b113aaef0359`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "a3405462b93c57f4a791d84d83d600230c6a208b"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java

变化项 `3cf44a035832e8b8556ff1b2c52c647aea43a8a220959782224ddd86305c6515`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "8a8ded537c8a0b04276eaf52823a5180ac66c4b9"
}
```

### context：be/src/vec/exec/format/parquet/parquet_column_convert.cpp

变化项 `aa91aae7f060398a499585d1d3014bb9f9a9d8319828be57b943d878ad385d06`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "226cf1be311836f7a5ae957aed1054f028053a8a"
}
```

### responsibilities

变化项 `6029897ca8bc1e82a3796cb91ea479b9c117b470913c808b142a3079ab8aac9a`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "groups": [
    {
      "required_files": [
        "be/src/vec/functions/modulo.cpp"
      ],
      "required_companions": [
        "be/src/vec/data_types/number_traits.h",
        "be/test/vec/function/function_arithmetic_test.cpp",
        "regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy"
      ]
    }
  ],
  "source_blobs": {
    "be/src/vec/data_types/number_traits.h": "76944461c7575357a843c08470a10acbd44c19d6",
    "be/src/vec/functions/modulo.cpp": "7a2dfc004efc7d62b2d31b71673608768bfa2d12",
    "be/test/vec/function/function_arithmetic_test.cpp": "fffd4bc498a1c375735f4fda0e00ff6097d147b5",
    "regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy": "027983ff749c8ff9ab3f75fc786d07c232b94fab"
  }
}
```

### context：be/src/vec/exec/format/parquet/parquet_column_convert.h

变化项 `17669c956937d02a089b5cc83ea3192b167b66b93ab7650c0eed9dc20472fde5`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "4bf8cbdbf8a652cea061176fc2422097c678d598"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/visitor/ExpressionVisitor.java

变化项 `215bf3128e3014de98917383154e064e475e46d2ee4a1e036b87e6f23eae4162`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "09284662cb5fa433a0a995f23374fef85e5bd27e"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SimplifyCastRule.java

变化项 `8838fdb4fc23bf53598d28f9e486833e7f88f290971b0d271b299c26e6fa9be7`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "cc044768056ab31e57d50eb4b85ab7fda0a476f1"
}
```

### case_decision

变化项 `d4acb29fa232ba77ae99a0fe85e9692603aa826c2dadb911749bbd1b748deb1b`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"supports_responsibility_draft"
```

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/AnalyticExpr.java

变化项 `0007ccd04258e7592a4bf5a950c854dab7c82ea33f8956196afc79314e4fbf03`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "92f303efdb08a06ee40db1d4b5d40357430a8117"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/SmallIntLiteral.java

变化项 `b27f1077fd526c9fc7c4b9af6546f45e23b3d10e94d46540e4f9fedf6cb1b5d5`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "e56fcf7569eb95c50a09a7aba1ffd4e59581cd80"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/LiteralExpr.java

变化项 `4976cb2727d78838e0d325aff6d5887c8922350decfe007bc5a953e1bfa10beb`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "6f3ca405d95c2ed773f69ac0204abfa4502d1a07"
}
```

### context：be/src/vec/functions/function_binary_arithmetic.h

变化项 `3c9d229ef789188d9134c0dbd6514695b306c14e3bb50a979dcdbeddc8f5e2eb`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "c20d27767cd01a2d95dd4e70a5754599e5ff9a09"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/BigIntLiteral.java

变化项 `f4b3657f41ca6d353b3142229ffd9cabab186c269d7d99eb4b4a7303417edbc8`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "1d703e8b0e1ae5bd26cd525ab18279b054b73d4a"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/IntLiteral.java

变化项 `133f6d330617f95aa42458d5cfdbac86dea8a15545dcf10b594acdcc95f5c90d`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "22180b378dcaddf20e848665c993260a0d26ae7e"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/IntegerLikeLiteral.java

变化项 `da389c9c65abb713b07a6a6f284fce423f24f9c04661ff05951531d78d3998f8`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "54456bd9493564065d86ab71a08581aab3746eba"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/NumericLiteralExpr.java

变化项 `46d8a1c42a03246358b68c6661214d2f94eb4f7b3c6bc23181b2fea3ce8206de`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "31cde22078f753147be51ab209542f5991cd7711"
}
```

### context：be/src/gutil/strings/split.h

变化项 `bf891d8818e7297ad59b8de92aa4ea6a90af6852c0fe02106406c5ef67c314ac`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "da91c90e764c6e31cd0a539f6b4cf3e6f3a11805"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/LargeIntLiteral.java

变化项 `0be7c762efdcff811b82890d84910942b3b289406e51e61289494558e3bd8ea0`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "d78da6ab66ea1a108ed5b22c1470d60e6ea9097d"
}
```

### context：be/test/vec/exec/column_type_convert_test.cpp

变化项 `12e548ec4f6a66d6d626fbe37ac047df65a0f5db39f4e456089b08c9656e516e`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "bbc5a5b947c17cb7c56584a83997c1152f6314f3"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/Pmod.java

变化项 `41b001bb8df8d385357f96ed05b69cdb53e7439a7ed38dc43968006621534378`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "cbd685dce37573daa66d9086784f7d0c2b721a56"
}
```

### coverage:assistance

变化项 `678275c46cccdcb57282242bb86ca815015e7183000b333a9c21c8700a7d6a89`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"autonomous"
```

### context：be/src/vec/exec/format/column_type_convert.cpp

变化项 `5bd75d2b74a0d04c5543d2cd10b6c150cd23851f57c27b671b112052f8fd8a44`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "cdaa28d2ad6830cd102b19a41c52908939f39cb3"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java

变化项 `784af6f178e63d3a6b441c2e923452320e3d33c5183689ba21fc7b40ebbf1695`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "d152cfe1217d59b4f012002c164d08416e358078"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/rewrite/RewriteImplicitCastRule.java

变化项 `720df795823c9f77b952f9548292b950d5a6a402d7e91b118d265fb5131c1df9`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "2d0e76d6e6ec1bd57714de4cbc432dec2704a19d"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/TinyIntLiteral.java

变化项 `607a839cfc3dea9fcb70278af1de6962a74d6f7d93b4fc142b1f4ba9829068c7`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "08d46c0e5ca69af2ec7adfbb759ce5ea2d856b47"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/LargeIntLiteral.java

变化项 `31a2fdcf01e44a671dd0501b683ab27eb8b2496e767afffafaf06da4f12bece8`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "87bfc5c094fc48173eb12916a136b9c640e81bda"
}
```

### context：be/src/util/pretty_printer.h

变化项 `69d924568e0281dfb6af66d6d6e899e0c0e14a430a8d14ba199c9bb8e42231ec`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "5e0d6fdfc9e6a653522b140aed63110b653e028e"
}
```

### context：be/src/vec/exec/format/column_type_convert.h

变化项 `4035c8750eddf7306a9fc177e5940f10bc5f45de6ead81dae70f7fd9d5ff5243`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "ca82e0ecb5c60f70b292e4f9aed57edf04bc9e44"
}
```

## issue-51168-create-view-analysis

### context：fe/fe-core/src/main/java/org/apache/doris/qe/ConnectContext.java

变化项 `3bd1fcca314a7a91ae29f744db1b595949e2203a1cf42e576c7af326062b3c17`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "f8a1678bf4225541dd4cdf4d5162ecc4f63a9453"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/util/Utils.java

变化项 `463113a6ec73c0d277c83681b4d05f086f1331b164b8e3bd182661fdcd8a0e81`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "0040c35992bdff261bfe2de1732885941d1ac159"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/StatementContext.java

变化项 `dbb1d5adb09705a97db0459800385786cd24dfb6e4941a8876d0dba80e393efe`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "41a9944edabd65f322949624e891cef65e36cfca"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalSubQueryAlias.java

变化项 `1fc3d910ab251110b06f477152b3e4bf8666b4f4da1cf92f79c22d9fe532e355`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "e019d0e308405389230e405b65c815e727cd4f55"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalPlan.java

变化项 `10582af37e59defd75bfb4896a3ed4d4f44dfb10bdf58939a0937d7512b142d1`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "93031c7d15069aae0b0afd04fae6f750312db50f"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateViewInfo.java

变化项 `14aa88196831bee8e7bde42f9cdeec0b2e2d2ac2f6c5108c7575a91fa57fa1f7`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "d0605753ae986f3ed9e74d9c8d6a71a39d116a63"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/CreateViewStmt.java

变化项 `7efe84156d20679e2e45e8f860c515712e5256bb7fc403e20e17fe82f20b81d3`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "682c553943995d46a6feec4cf57a38558d232535"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/catalog/Env.java

变化项 `d4d48504be4b7726765aead049c89edd5b84487810be1b21eff272b82620de47`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "e28a88c8a6ee20bfa4ed9ea0f8adc77ad3b80c67"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateViewCommand.java

变化项 `b22cd4ec05a2a7272d80f060bb242a79edcd05853bde138efdfc14048e6bf0f5`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "2f597a1a85e5e06ab0c98483667a688e5c5d34d6"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/common/FeNameFormat.java

变化项 `a63f033954252633cdfa4bf4396e44e48294b71a75a4e40d53fd2b835dfbaaca`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "c3422fb7f1c5be7ce605e3800e645bf0a84033b8"
}
```

### responsibilities

变化项 `741cd841275bd8ca5c261d6ac3328809374a6501c0ead92e14cecd759982aae5`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "groups": [
    {
      "required_files": [
        "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java"
      ],
      "required_companions": [
        "fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java"
      ]
    }
  ],
  "source_blobs": {
    "fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java": "12c206dc0845a78c6db4c64fccf85a85850d2347",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java": "c6f057f46d7f08eabd892ef2065e9300c3b7c005",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java": "c575bed5cc7c40d1a5d371426a2348dc5b5984fd"
  }
}
```

### case_decision

变化项 `b772bbfc4af7c520dad7da8664ddbe208bb750c43ade22ab2392767abbbb9861`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"supports_responsibility_draft"
```

### coverage:assistance

变化项 `669040eaf6a9780541413483bf219c6c40bbbed984735962dc004083fefce34b`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"autonomous"
```

### context：fe/fe-core/src/main/java/org/apache/doris/common/util/Util.java

变化项 `e99b8b1e205100dee52d3268b61f1373b4bcf234f92aad9e21e0ecc318a343d0`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "6bade4db43bcc855eb956ec1f0f013ac8f6b1663"
}
```

## issue-51188-mysql-local-infile

### context：fe/fe-core/src/main/java/org/apache/doris/load/LoadExprTransformUtils.java

变化项 `658836cd8ac54f09c572f311e56ad1ab28fb711bd3cc579c8a010927d8d23c4b`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "e8498b0aff7fd332634cbfbdc4d4d29556ae0352"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/common/proc/LoadProcDir.java

变化项 `75b9f57e4df721adac0e4f4aaa92da097b199a3e0d0789b39b123ed5bf15fd2f`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "8201c0176e07760629d6ccc6424937f84bc60b65"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/LoadColumnsInfo.java

变化项 `228ace27cfdb0cf89501f288357aca6e7d7362b940334d9aef3e3e25f01f4670`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "26fc24578230396832135d60a394a89a760e671f"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BulkLoadDataDesc.java

变化项 `5774e2fcae1f6356183e311fe19c85239aa81b4da3d20ad9a7f66791dd6b130a`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "7d87d878fb8f90d5d81ab803ac0f7980109179fc"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManager.java

变化项 `7fe1d0aa82f764f1f6c8b6ffb76ec55e828abec25bc5f8f03637c07ea7dd2111`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "c35e898ad05b33bd897503339e21a3387bce388d"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManagerAdapter.java

变化项 `8ba9f6171f91c8cd57c7a51e30b57baf9b2d6912e96a3f6b8047070a770fec2f`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "4191f4d5dddeb8750ed21c71ded8d86d035b6758"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/UnifiedLoadStmt.java

变化项 `02fe3aa48213ba2e7f2cebf88d2b5f295cb49f4019419bee61992eaa6db597c3`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "996a3334b4daf94b34a897e5fe6b54a1d577c39b"
}
```

## issue-60213-cloud-restore-state

### case_decision

变化项 `9f0424a687c187ad21c22fd417620fef43561604402c0a64b44fece039a292b8`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
"supports_responsibility_draft"
```

待判断：
```json
"evidence_insufficient"
```

## issue-64803-string-split-return

### responsibilities

变化项 `65dee581ee638850f6fd2d23cdae09e8d54d60f1a9b95da52bd52c1c0b58f11b`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
{
  "groups": [
    {
      "required_files": [
        "be/src/vec/functions/function_string.h",
        "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java"
      ],
      "required_companions": [
        "regression-test/data/query_p0/sql_functions/string_functions/test_split_by_string.out",
        "regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy",
        "regression-test/suites/query_p0/sql_functions/string_functions/test_split_by_string.groovy"
      ]
    }
  ],
  "source_blobs": {
    "be/src/vec/functions/function_string.h": "094fe6a7fbb0ab64b1f6ddfbc8afb108581d8791",
    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java": "3d14895868e5a1ffef42a6fccd9824bb4c073787",
    "regression-test/data/query_p0/sql_functions/string_functions/test_split_by_string.out": "0a335392197c669f363b98d59d567230e99ffe7e",
    "regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy": "148532db541dc5029843173e08e9b952d42d29c7",
    "regression-test/suites/query_p0/sql_functions/string_functions/test_split_by_string.groovy": "6b7f32b5aae1b174c540e41d3ef1db3d72327a71"
  }
}
```

### context：regression-test/suites/load_p0/stream_load/test_array_with_func_load.groovy

变化项 `17be755f5af84b6f29fe196035b92e3058bc429cfb25385d5ed65fa5224981c3`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "44e12a14fb293937aa18fb81e3a9077ada3fc8f2"
}
```

### coverage:assistance

变化项 `49ad87c864c0d8bd6e095513ca8607e2a07c4ba1d82df260f475a016cad5f60c`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"autonomous"
```

### case_decision

变化项 `4af87ee93adfe43685135b326ecfb72931644c388594958f13573b3942e391d8`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"supports_responsibility_draft"
```

### context：regression-test/suites/query_p0/sql_functions/array_functions/sql/q04.sql

变化项 `a25e27fbb97f671f000430a89479726d135e3ce87385cada9701e2b97dba1a93`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "0e26d95d0606a6cecefdfae52af90ac94f21c455"
}
```

### context：fe_plugins/sparksql-converter/src/main/java/org/apache/doris/plugin/dialect/spark/SparkSql3FnCallTransformers.java

变化项 `57668a6ebf5ad5b4b8aaae3813246dc679c3620e4c949e1c10452652355f1508`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "fad1c787ead12d96a9ff3304c5abec0362aba73a"
}
```

### context：regression-test/suites/nereids_p0/system/test_query_sys.groovy

变化项 `2ee1863544ba4028604bff8a3d8e2d06c277ff0e7015118ee4aa4591b04a949c`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "81b41fe76cff0b0f20a37d4f07483bd889d48c89"
}
```

### context：regression-test/suites/mysql_fulltext_array_contains/load.groovy

变化项 `c75f3fb2a857d191c6ec77abb12e2957075c7d6a8c13b5c4bcf2dde2375b0a0f`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "4e94553259b782d5ee6c9adcbbd7d225232a0c47"
}
```

### context：regression-test/suites/function_p0/test_array_map.groovy

变化项 `b9f0fe9b62d58a114896591e5246959afa52f4bb88ceb3fc4cff1d75f3f4e3f0`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "10274b56ed7325db3b6340e327e173cf682ae877"
}
```

### context：regression-test/suites/mv_p0/test_dup_mv_expr_priority/test_dup_mv_expr_priority.groovy

变化项 `0f6ff952ab2aabfd1d9040fd1d9280b236cc415b2caa5657780d7a28e289adf0`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "ad051d1977ebc1a811862864d83d8f90bbe18b51"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SplitByString.java

变化项 `f0064f8080e55845a4d050f4b0c6a95e8c4283560898b5c5248f5a6ed66b0f5c`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "a6cdf778cf934b6bb749a388f4f59b1978da6603"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/catalog/BuiltinScalarFunctions.java

变化项 `c7d52afcaaa6ba03fdcd34a4ed9bcd7047c2c0b10b90be854f85af93ba174860`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "4d6cdc8fc38f821e425dd810c18d22ae53e4229b"
}
```

## issue-64828-integer-division-boundary

### case_decision

变化项 `6e1dbd058919b3a3dfc70ab39c4a0f5ea08dc2a3c5bd57c413d60ba48e35d32a`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
"supports_responsibility_draft"
```

待判断：
```json
"evidence_insufficient"
```

## issue-66419-mysql-load-reserved-identifier

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/UnifiedLoadStmt.java

变化项 `4a40fbd3308d32efe1ef5e6fb603ed79b77d6c99c315040197199b92a450abdd`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "996a3334b4daf94b34a897e5fe6b54a1d577c39b"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/analysis/LoadColumnsInfo.java

变化项 `5c67bd81957af2494d86159049fdef3c3d354a6ebc0d484ddf42e38a7ad33e9a`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "26fc24578230396832135d60a394a89a760e671f"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BulkLoadDataDesc.java

变化项 `2f745b06d5807b88bd1069f8dc8db05dc7d088101d869775ecac461bdb11b929`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "7d87d878fb8f90d5d81ab803ac0f7980109179fc"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManager.java

变化项 `af304a222f8df55cfa4b17146257264c7a9646a913503796052dd005aeae496d`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "c35e898ad05b33bd897503339e21a3387bce388d"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/load/LoadExprTransformUtils.java

变化项 `0d90ca7d174d048890e90fdebd9375b6cd35d5d5a1679ce9966f8ad6e9ab6685`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "e8498b0aff7fd332634cbfbdc4d4d29556ae0352"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/common/proc/LoadProcDir.java

变化项 `85b396e2c8bcfab388124bd2727eda58895047ba0333433da43841fe555fce86`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "8201c0176e07760629d6ccc6424937f84bc60b65"
}
```

### context：fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManagerAdapter.java

变化项 `1963f90fa3e76e8b2ac23ce7daffd224bc6878640cf379779d5c11cf3769a6a6`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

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
  "blob_id": "4191f4d5dddeb8750ed21c71ded8d86d035b6758"
}
```
