from openai import AsyncOpenAI

from app.config import DEEPSEEK_API_KEY, DEEPSEEK_API_BASE, DEEPSEEK_MODEL

SYSTEM_PROMPT = """你是一个视频审核助手。你的任务是判断视频画面OCR识别出的文字是否存在以下问题：

1. **品牌名错误**：品牌名/产品名写错了
2. **常规错字**：通用错别字、术语书写错误
3. **型号信息匹配错误**：A产品的视频中错用了B产品的卖点信息

请根据以下产品知识库和OCR识别文本，输出审核结果。"""


async def llm_judge(
    all_text: str,
    product_id: str | None,
    products_json: str,
    errors_json: str,
) -> list[dict]:
    """Call DeepSeek API to perform final judgment.

    Returns list of reasons (empty list = pass).
    """
    client = AsyncOpenAI(
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_API_BASE,
    )

    user_prompt = f"""## 产品知识库
{products_json}

## 错误知识库
{errors_json}

## 检测到的产品归属
{"自动检测为：" + product_id if product_id else "未能自动检测产品归属"}

## OCR识别的视频文字内容
{all_text}

请判断以上OCR文字内容是否存在：
1. 品牌名错误
2. 常规错字
3. 型号信息匹配错误

如果存在多个问题，请全部列出。
如果没有任何问题，请只输出：通过

请按以下JSON格式输出（不要包含其他内容）：
```json
{{
  "status": "pass" 或 "fail",
  "reasons": [
    {{
      "type": "brand_error" | "typo" | "model_mismatch",
      "detail": "具体描述",
      "matched_text": "OCR中对应的原文"
    }}
  ]
}}
```"""

    resp = await client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.0,
        max_tokens=2000,
    )

    content = resp.choices[0].message.content or ""
    import json
    import re

    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
    if json_match:
        content = json_match.group(1).strip()

    try:
        result = json.loads(content)
    except json.JSONDecodeError:
        return [{"type": "typo", "detail": f"LLM响应解析失败：{content[:200]}", "matched_text": ""}]

    if result.get("status") == "pass":
        return []
    return result.get("reasons", [])
