# Task 5: ProductRouter 模块

## 工作目录
F:\Program Files\Video-fixer

## 项目上下文
视频审核系统的产品归属判断模块，是三层管线第二层的一部分。根据 OCR 文本判断视频所属产品。

## 依赖
- `knowledge/rules/products.json` 已创建
- `app/services/` 目录已存在

## 需求

创建 `app/services/product_router.py`：

```python
from dataclasses import dataclass

@dataclass
class ProductRouteResult:
    product_id: str | None  # 确定的产品ID，不确定时为 None
    confidence: float        # 0.0 - 1.0
    matched_signals: list[str]  # 命中的信号词
    ambiguous_candidates: list[str]  # 模糊候选列表

class ProductRouter:
    def __init__(self, products_path: str = "knowledge/rules/products.json")
        # 加载 products.json

    def route(self, all_text: str) -> ProductRouteResult
        # 对每个产品打分：
        #   - full_name 命中：+50 分
        #   - alias 命中：+30 分/个
        #   - discriminator.include 命中：+15 分/个
        #   - discriminator.exclude 命中：-20 分/个
        # 总分归一化到 0-1（除以最高可能分，即所有 include 都命中的总分）
        # confidence = max(0, min(1, normalized_score))
        # > 0.6 → 确定归属
        # 最高分与第二高分差距 < 0.15 → ambiguous
        # 所有分数 < 0.2 → unknown
```

## 测试用例
- "黑积木3.0 纯矿双饮" → M5, confidence > 0.6
- "反重力前置过滤器 15吨" → 85T, confidence > 0.6
- "全自动 反重力 定时清洗" → 80T Pro, confidence > 0.6
- 同时包含净水和前置卖点 → ambiguous
- 无产品相关文本 → unknown

## 验收
- 产品归属判断准确
- 模糊情况能正确识别为 ambiguous
- 未知情况返回 unknown
