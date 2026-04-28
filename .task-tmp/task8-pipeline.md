# Task 8: 重写 Review Pipeline

## 工作目录
F:\Program Files\Video-fixer

## 项目上下文
视频审核系统的核心管线。需要组装三层审核：RuleEngine → ProductRouter+ConflictChecker → LLMVerifier。

## 依赖（全部已创建）
- `app/services/text_normalizer.py` — TextNormalizer
- `app/services/rule_engine.py` — RuleEngine, RuleHit
- `app/services/product_router.py` — ProductRouter, ProductRouteResult
- `app/services/conflict_checker.py` — ConflictChecker
- `app/services/llm_verifier.py` — LLMVerifier, LLMResult
- `app/extractors/ocr.py` — OCRExtractor（当前的，后续替换为 PaddleOCR）

## 需求

重写 `app/services/review.py`，实现 `run_review()`：

```python
async def run_review(video_path: str) -> dict:
    # Step 0: OCR 提取
    segments = await OCRExtractor().extract(video_path)

    # Step 0.5: 文本归一化
    normalizer = TextNormalizer()
    segments = normalizer.normalize_segments(segments)
    all_text = "\n".join(s.text for s in segments if s.text.strip())

    # Step 1: RuleEngine
    rule_engine = RuleEngine()
    rule_engine.load_rules()
    rule_hits = rule_engine.evaluate(segments)

    # critical/high → 直接 fail
    if any(h.action == "fail" for h in rule_hits if h.severity in ("critical", "high")):
        return build_response("fail", None, rule_hits, "rule_engine")

    # Step 2: ProductRouter + ConflictChecker
    router = ProductRouter()
    product_result = router.route(all_text)
    conflict_checker = ConflictChecker()
    conflict_hits = conflict_checker.check(product_result.product_id, all_text, segments)
    rule_hits.extend(conflict_hits)

    if any(h.action == "fail" for h in conflict_hits if h.severity in ("critical", "high")):
        return build_response("fail", product_result.product_id, rule_hits, "product_router")

    # Step 3: 决策是否调 LLM
    needs_llm = (
        product_result.product_id is None
        or product_result.confidence < 0.7
        or any(h.action in ("warn", "info") for h in rule_hits)
        or bool(conflict_hits)
    )

    if not needs_llm:
        status = "fail" if rule_hits else "pass"
        return build_response(status, product_result.product_id, rule_hits, "rule_engine")

    # Step 4: LLM 复核
    llm_result = await LLMVerifier().verify(segments, product_result, rule_hits)
    return build_response(
        llm_result.status,
        product_result.product_id,
        llm_result.reasons,
        "llm_verifier" if llm_result.llm_called else "rule_engine"
    )
```

辅助函数：
```python
def build_response(status, product_id, reasons, decision_source) -> dict:
    # 按 V2 输出格式构造响应
    # {
    #   "status": "pass | fail | warning | need_human_review",
    #   "product_id": "M5 | 85T | 80T Pro | unknown",
    #   "product_confidence": 0.95,
    #   "decision_source": "rule_engine | product_router | llm_verifier",
    #   "reasons": [每个 RuleHit 转 dict],
    #   "debug": { "matched_rules_count": len(reasons), "llm_called": False, "ambiguous": False, "product_candidates": [] }
    # }
```

## V2 输出格式
```json
{
  "status": "pass | fail | warning | need_human_review",
  "product_id": "M5 | 85T | 80T Pro | unknown",
  "product_confidence": 0.95,
  "decision_source": "rule_engine | product_router | llm_verifier | human_review",
  "reasons": [
    {
      "rule_id": "85T_TERM_001",
      "type": "term_error",
      "severity": "high",
      "action": "fail",
      "detail": "术语错误描述",
      "matched_text": "活塞碟片滤芯",
      "correct_text": "活鳃叠片滤芯",
      "timestamp_sec": 23.0,
      "source": "ocr",
      "bbox": [120, 340, 480, 390]
    }
  ],
  "debug": {
    "matched_rules_count": 0,
    "llm_called": false,
    "ambiguous": false,
    "product_candidates": []
  }
}
```

## 要求
- 保留对现有 API 的兼容性（前端可能依赖旧字段）
- 函数签名不变：`async def run_review(video_path: str) -> dict`
- 删除旧的 `_merge_segments` 函数（用 TextNormalizer 替代）
- 删除旧的 import（rule_matcher, llm_judge, knowledge.loader）
- 添加必要的 import（TextNormalizer, RuleEngine, ProductRouter, ConflictChecker, LLMVerifier）

## 验收
- run_review 能成功调用所有模块
- 输出格式符合 V2 规范
- critical/high 规则命中时直接 fail
- 产品归属明确且无警告时跳过 LLM
