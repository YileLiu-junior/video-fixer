# Task 6: ConflictChecker 模块

## 工作目录
F:\Program Files\Video-fixer

## 项目上下文
视频审核系统的冲突检查模块，检查当前产品文本中是否混入其他产品的独有卖点。

## 依赖
- `knowledge/rules/model_conflicts.json` 已创建
- `knowledge/rules/products.json` 已创建
- `app/services/` 目录已存在
- RuleEngine 中的 RuleHit 数据结构（app/services/rule_engine.py）

## 需求

创建 `app/services/conflict_checker.py`：

```python
class ConflictChecker:
    def __init__(self, conflicts_path: str = "knowledge/rules/model_conflicts.json")
        # 加载 model_conflicts.json

    def check(self, product_id: str, all_text: str, segments: list) -> list[RuleHit]
        # 查找 product_a == product_id 的冲突规则
        # 对每个冲突规则，检查 conflict_patterns 是否在 all_text 中出现
        # 命中 → 生成 model_mismatch 类型的 RuleHit
        # RuleHit 中的 detail 说明冲突内容
```

## model_conflicts.json 结构
每条冲突规则包含：
- rule_id, product_a, product_b, conflict_patterns, severity, action, explanation

注意 JSON 中的字段名是 product_a 和 product_b（不是 product_id），但也要有 rule_id、severity、action、explanation 等通用字段。

## 测试
- "85T 文本中出现 RO膜" → 命中冲突
- "M5 文本中出现 反重力" → 命中冲突
- "85T 纯正文本（无 M5 卖点）" → 无冲突

## 验收
- 冲突检测准确
- 无冲突时返回空列表
- RuleHit 格式正确
