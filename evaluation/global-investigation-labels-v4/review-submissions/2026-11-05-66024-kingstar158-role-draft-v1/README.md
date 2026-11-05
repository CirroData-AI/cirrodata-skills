# community-66024-v1：待本人确认的单例职责草案

原表“不据此追加结构化标签”的本意是：填表时尚无精确 payload，因此不能自动计入正式批准数量；不反对生成待本人核对哈希的草案。该解释来自本轮用户明确澄清，与支持源码职责的结论不矛盾。本轮仅授权规范化草案，不是精确 payload 的本人最终批准。

draft.json 只含一例，status=draft，human_approval=null，正式批准仍为零。
旧契约 unavailable、未运行验证、不计完整两臂定位成功及覆盖门槛限制均保留。
QueryStatsAction 与 databases-auth suite 保持 required_companions，不并入 read_only_context；
Tag.java 保持 unrelated_paths，原理由和全部 14 项分类逐字转录在 source_rationales/source_roles。
source-submission.md 与 source-pre-fill.md 按原字节归档；未修改旧表、旧清单、旧草案或旧汇总。

## 哈希边界

hashes.json 给出 draft.json 原始文件 SHA-256、规范化整包 SHA-256及单例 payload SHA-256。
规范化沿用 sort_keys=True、separators=(",",":")、默认 ensure_ascii=True、UTF-8、无尾换行；
未更换既有 payload_digest 口径。展示用 draft.json 是缩进/非 ASCII 转义 JSON，原始文件哈希因此另列。
“整包”在此明确指 draft.json 全文，不是整个目录或 ZIP；限制和确认解释均由整包哈希绑定。
inventory.json 则绑定本目录其余所有文件的原始字节，且不自包含。

## 独立重算（在本目录运行）

```python
import hashlib, json
from pathlib import Path
raw = Path("draft.json").read_bytes()
doc = json.loads(raw)
def canonical_sha(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(data).hexdigest()
print("bundle_file_sha256", hashlib.sha256(raw).hexdigest())
print("bundle_canonical_sha256", canonical_sha(doc))
print("payload_sha256", canonical_sha(doc["rows"][0]["payload"]))
```
