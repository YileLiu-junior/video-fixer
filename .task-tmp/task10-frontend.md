# Task 10: 更新前端

## 工作目录
F:\Program Files\Video-fixer

## 项目上下文
前端 HTML 模板需要适配 V2 输出格式，新增对 warning 和 need_human_review 状态的支持。

## V2 输出格式（由 review.py 返回）
```json
{
  "status": "pass | fail | warning | need_human_review",
  "product_id": "M5 | 85T | 80T Pro | unknown",
  "product_confidence": 0.95,
  "decision_source": "rule_engine | product_router | llm_verifier",
  "reasons": [
    {
      "rule_id": "85T_TERM_001",
      "type": "term_error",
      "severity": "high",
      "action": "fail",
      "detail": "描述",
      "matched_text": "原文",
      "correct_text": "正确写法",
      "timestamp_sec": 23.0,
      "source": "ocr"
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

## 需求
修改 `app/templates/index.html`：

1. **新增 warning 结果模板** — 橙色/黄色风格，显示警告内容
2. **新增 need_human_review 结果模板** — 紫色/灰色风格，显示需要人工审核
3. **所有结果模板显示**：
   - product_id 和 product_confidence
   - decision_source
   - 每条 reason 的 rule_id、type、severity、detail、matched_text
4. 保持原有 HTMX 交互方式
5. 保持原有 Tailwind 样式体系
6. 保持 "通过审核"（绿色）和 "未通过审核"（红色）现有样式不变

## 现有模板结构（参考）
- pass-result: ✅ 绿色风格
- fail-result: ❌ 红色风格  
- error-result: ⚠ 黄色风格（API 错误）

## 验收
- pass 状态显示绿色通过
- fail 状态显示红色拒绝+原因列表
- warning 状态显示橙色警告
- need_human_review 状态显示紫色需人工审核
- 所有模板显示 product_id、confidence、decision_source、rule_id
