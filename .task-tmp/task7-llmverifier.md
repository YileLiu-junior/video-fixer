# Task 7: LLMVerifier 模块

## 工作目录
F:\Program Files\Video-fixer

## 项目上下文
视频审核系统的 LLM 复核模块，只对模糊、冲突、警告情况调用 LLM。系统使用 DeepSeek API 作为 LLM 后端。

## 依赖
- `app/services/` 目录已存在
- openai 库已安装（在 requirements.txt 中）
- `.env` 文件中应有 DEEPSEEK_API_KEY 配置
- 参考现有 `app/services/llm_judge.py`（如果有的话）中的 API 调用方式

## 需求

创建 `app/services/llm_verifier.py`：

```python
from dataclasses import dataclass

@dataclass
class LLMResult:
    status: str  # "pass" | "fail" | "warning" | "need_human_review"
    reasons: list[RuleHit]
    llm_called: bool

class LLMVerifier:
    def __init__(self, rules_dir: str = "knowledge/rules")
        # 加载规则摘要（只加载 rule_id、pattern、action，不加载完整数据）

    async def verify(
        self,
        segments: list,
        product_route: ProductRouteResult,
        rule_hits: list[RuleHit],
    ) -> LLMResult
        # 1. 构建结构化输入：
        #    - OCR 文本摘要（去重合并）
        #    - 产品归属信息（product_id, confidence, candidates）
        #    - 已命中规则列表（rule_id, detail, severity）
        #    - 相关产品规则摘要（rule_id, pattern, action）
        # 2. 调用 LLM（DeepSeek API）
        # 3. 解析 JSON 输出
        # 4. 如果 LLM 输出格式错误或证据不足 → need_human_review
```

## DeepSeek API 调用方式
参考项目现有代码风格。通常使用 openai 库，base_url 设为 DeepSeek 的 API 地址：
```python
import openai
client = openai.AsyncOpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com"
)
```

## LLM 系统提示要求
- LLM 不能引入规则库之外的审核标准
- LLM 不能替代规则引擎做主判断
- LLM 输出必须是 JSON 格式
- LLM 只能对 ambiguous/warning/conflict 给出判断
- 证据不足时必须输出 need_human_review

## LLM 输出格式
```json
{
  "status": "pass | fail | warning | need_human_review",
  "reasons": [
    {
      "rule_id": "string",
      "detail": "string"
    }
  ],
  "reasoning": "string"
}
```

## 验收
- 清晰正确的文本 → pass
- 模糊但无明确违规 → warning 或 pass
- 证据不足 → need_human_review
- LLM 输出格式错误时自动转为 need_human_review
