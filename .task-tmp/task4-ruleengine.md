# Task 4: RuleEngine 模块

## 工作目录
F:\Program Files\Video-fixer

## 项目上下文
视频审核系统的规则引擎，是三层审核管线第一层。负责加载 JSON 规则文件，对 OCR 文本执行匹配，输出 RuleHit。

## 依赖
- `knowledge/rules/` 目录已创建（包含 products.json, brand_errors.json, term_errors.json, forbidden_claims.json, must_mentions.json, model_conflicts.json, rule_index.json）
- `app/services/` 目录已存在
- TextSegment 定义在现有代码中（参考 `app/extractors/ocr.py`）

## 需求

创建 `app/services/rule_engine.py`：

```python
from dataclasses import dataclass

@dataclass
class RuleHit:
    rule_id: str
    rule_type: str
    severity: str
    action: str
    detail: str
    matched_text: str
    correct_text: str | None
    timestamp_sec: float | None
    source: str
    bbox: tuple | None

class RuleEngine:
    def __init__(self, rules_dir: str = "knowledge/rules")
        # 构造函数只初始化，不加载

    def load_rules(self) -> None
        # 加载 knowledge/rules/ 下所有 JSON 规则文件
        # 解析 rule_index.json 获取所有规则的元信息
        # 按 rule_type 分类存储
        # 跳过 enabled=false 的规则

    def evaluate(self, segments: list) -> list[RuleHit]
        # 对 segments 的 text 执行所有启用的规则匹配
        # exact match: pattern in text
        # regex match: re.search(pattern, text)
        # wrong_patterns 匹配 → 命中
        # forbidden_patterns 匹配 → 命中
        # required_patterns 检查 → required_patterns 中有任一未出现 → 生成 missing 类型的 hit
        # 每个命中记录对应的 timestamp_sec、source、bbox（从 segment 中取）

    def evaluate_text(self, text: str) -> list[RuleHit]
        # 对纯文本执行匹配（无时间戳信息）

    @staticmethod
    def has_action(hits: list[RuleHit], actions: set[str]) -> bool
        # 检查命中的规则是否包含指定的 action
```

## 规则文件结构
- brand_errors.json → rule_type = "brand_error"，匹配 wrong_patterns
- term_errors.json → rule_type = "term_error"，匹配 wrong_patterns
- forbidden_claims.json → rule_type = "forbidden_claim"，匹配 forbidden_patterns
- must_mentions.json → rule_type = "must_mention"，检查 required_patterns
- model_conflicts.json → rule_type = "model_mismatch"，匹配 conflict_patterns（存储在 wrong_patterns 或 forbidden_patterns）

## 匹配逻辑
- exact match（match_mode="exact"）：pattern in text 即可
- regex match（match_mode="regex"）：re.search(pattern, text)
- must_mention 类型检查 required_patterns：至少出现一个即算通过；全部未出现 → 命中

## 验收
- 可以加载所有规则文件
- 已知错误文本命中对应的 rule_id
- 无错误文本无命中
- evaluate_text 和 evaluate 两个接口都可用
