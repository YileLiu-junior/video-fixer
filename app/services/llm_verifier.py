import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openai import AsyncOpenAI

from app.config import DEEPSEEK_API_BASE, DEEPSEEK_API_KEY, DEEPSEEK_MODEL
from app.services.product_router import ProductRouteResult
from app.services.rule_engine import RuleHit


ALLOWED_STATUSES = {"pass", "fail", "warning", "need_human_review"}

SYSTEM_PROMPT = """你是视频审核系统的 LLM 复核模块，只能处理规则引擎交给你的 ambiguous/warning/conflict 场景。

必须遵守：
1. 不能引入规则库之外的审核标准。
2. 不能替代规则引擎做主判断，只能基于输入中的 OCR、产品归属、已命中规则和规则摘要复核。
3. 只能对 ambiguous、warning、conflict 情况给出判断。
4. 证据不足、产品归属不清或无法确认规则证据时，必须输出 need_human_review。
5. 输出必须是严格 JSON，不要输出 Markdown、代码块或额外解释。

输出格式：
{
  "status": "pass | fail | warning | need_human_review",
  "reasons": [
    {"rule_id": "string", "detail": "string"}
  ],
  "reasoning": "string"
}
"""


@dataclass
class LLMResult:
    status: str
    reasons: list[RuleHit]
    llm_called: bool


class LLMVerifier:
    def __init__(self, rules_dir: str = "knowledge/rules"):
        self.rules_dir = Path(rules_dir)
        self.rule_summaries = self._load_rule_summaries()

    async def verify(
        self,
        segments: list,
        product_route: ProductRouteResult,
        rule_hits: list[RuleHit],
    ) -> LLMResult:
        if not self._needs_llm(product_route, rule_hits):
            return self._rule_only_result(rule_hits)

        if not DEEPSEEK_API_KEY:
            return self._human_review_result(
                "llm_config_missing",
                "DEEPSEEK_API_KEY is not configured; manual review required.",
                llm_called=False,
            )

        payload = self._build_payload(segments, product_route, rule_hits)
        client = AsyncOpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_API_BASE)

        try:
            response = await client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
                ],
                temperature=0.0,
                max_tokens=1200,
            )
        except Exception as exc:
            return self._human_review_result(
                "llm_call_failed",
                f"LLM verification failed: {exc}",
                llm_called=True,
            )

        content = response.choices[0].message.content or ""
        parsed = self._parse_json(content)
        if parsed is None:
            return self._human_review_result(
                "llm_format_error",
                "LLM response is not valid JSON; manual review required.",
                llm_called=True,
            )

        result = self._result_from_llm(parsed, rule_hits)
        if result is None:
            return self._human_review_result(
                "llm_format_error",
                "LLM JSON schema is invalid; manual review required.",
                llm_called=True,
            )
        return result

    def _load_rule_summaries(self) -> list[dict[str, Any]]:
        summaries: list[dict[str, Any]] = []
        index = self._load_rule_index()

        for rule_path in sorted(self.rules_dir.glob("*.json")):
            if rule_path.name in {"products.json", "rule_index.json"}:
                continue

            rules = json.loads(rule_path.read_text(encoding="utf-8"))
            if not isinstance(rules, list):
                continue

            for rule in rules:
                if not isinstance(rule, dict) or not rule.get("enabled", True):
                    continue

                rule_id = rule.get("rule_id")
                if not rule_id:
                    continue

                metadata = index.get(rule_id, {})
                merged = {**metadata, **rule}
                summaries.append(
                    {
                        "rule_id": rule_id,
                        "product_id": merged.get("product_id"),
                        "pattern": self._summarize_patterns(merged),
                        "action": merged.get("action"),
                    }
                )
        return summaries

    def _load_rule_index(self) -> dict[str, dict[str, Any]]:
        index_path = self.rules_dir / "rule_index.json"
        if not index_path.exists():
            return {}

        rules = json.loads(index_path.read_text(encoding="utf-8"))
        if not isinstance(rules, list):
            return {}
        return {
            rule["rule_id"]: rule
            for rule in rules
            if isinstance(rule, dict) and rule.get("rule_id")
        }

    def _summarize_patterns(self, rule: dict[str, Any]) -> list[str]:
        patterns: list[str] = []
        for key in (
            "wrong_patterns",
            "forbidden_patterns",
            "required_patterns",
            "allowed_patterns",
            "conflict_patterns",
        ):
            value = rule.get(key) or []
            if isinstance(value, list):
                patterns.extend(str(item) for item in value if item)
        return list(dict.fromkeys(patterns))

    def _needs_llm(self, product_route: ProductRouteResult, rule_hits: list[RuleHit]) -> bool:
        if product_route.product_id is None:
            return True
        if product_route.confidence < 0.7:
            return True
        if product_route.ambiguous_candidates:
            return True
        return any(
            hit.action in {"warn", "warning", "info"}
            or hit.rule_type in {"conflict", "model_mismatch", "missing"}
            for hit in rule_hits
        )

    def _rule_only_result(self, rule_hits: list[RuleHit]) -> LLMResult:
        if any(hit.action == "fail" for hit in rule_hits):
            return LLMResult("fail", rule_hits, False)
        if any(hit.action in {"warn", "warning"} for hit in rule_hits):
            return LLMResult("warning", rule_hits, False)
        return LLMResult("pass", rule_hits, False)

    def _build_payload(
        self,
        segments: list,
        product_route: ProductRouteResult,
        rule_hits: list[RuleHit],
    ) -> dict[str, Any]:
        return {
            "ocr_text_summary": self._merge_ocr_text(segments),
            "product_route": {
                "product_id": product_route.product_id,
                "confidence": product_route.confidence,
                "candidates": product_route.ambiguous_candidates,
                "matched_signals": product_route.matched_signals,
            },
            "rule_hits": [
                {
                    "rule_id": hit.rule_id,
                    "detail": hit.detail,
                    "severity": hit.severity,
                    "action": hit.action,
                    "matched_text": hit.matched_text,
                }
                for hit in rule_hits
            ],
            "related_rule_summaries": self._related_rule_summaries(product_route, rule_hits),
        }

    def _merge_ocr_text(self, segments: list) -> str:
        seen: set[str] = set()
        parts: list[str] = []
        for segment in segments:
            text = (getattr(segment, "text", "") or "").strip()
            if not text or text in seen:
                continue
            seen.add(text)
            parts.append(text)
        return "\n".join(parts)

    def _related_rule_summaries(
        self,
        product_route: ProductRouteResult,
        rule_hits: list[RuleHit],
    ) -> list[dict[str, Any]]:
        product_ids = {product_route.product_id, *product_route.ambiguous_candidates}
        product_ids.discard(None)
        hit_rule_ids = {hit.rule_id for hit in rule_hits}

        related = []
        for summary in self.rule_summaries:
            product_id = summary.get("product_id")
            if summary["rule_id"] in hit_rule_ids or product_id is None or product_id in product_ids:
                related.append(
                    {
                        "rule_id": summary["rule_id"],
                        "pattern": summary["pattern"],
                        "action": summary["action"],
                    }
                )
        return related

    def _parse_json(self, content: str) -> dict[str, Any] | None:
        content = content.strip()
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
        if json_match:
            content = json_match.group(1).strip()

        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            return None
        return parsed if isinstance(parsed, dict) else None

    def _result_from_llm(
        self,
        parsed: dict[str, Any],
        rule_hits: list[RuleHit],
    ) -> LLMResult | None:
        status = parsed.get("status")
        reasons = parsed.get("reasons")
        if status not in ALLOWED_STATUSES or not isinstance(reasons, list):
            return None

        rule_hit_by_id = {hit.rule_id: hit for hit in rule_hits}
        result_reasons: list[RuleHit] = []
        for reason in reasons:
            if not isinstance(reason, dict):
                return None
            rule_id = reason.get("rule_id")
            detail = reason.get("detail")
            if not isinstance(rule_id, str) or not isinstance(detail, str):
                return None
            result_reasons.append(self._reason_to_rule_hit(rule_id, detail, status, rule_hit_by_id))

        if status in {"fail", "warning", "need_human_review"} and not result_reasons:
            result_reasons.append(
                self._synthetic_hit(
                    "llm_insufficient_evidence" if status == "need_human_review" else "llm_verification",
                    parsed.get("reasoning") or "LLM verification requires attention.",
                    status,
                )
            )

        return LLMResult(status, result_reasons, True)

    def _reason_to_rule_hit(
        self,
        rule_id: str,
        detail: str,
        status: str,
        rule_hit_by_id: dict[str, RuleHit],
    ) -> RuleHit:
        existing = rule_hit_by_id.get(rule_id)
        if existing is None:
            return self._synthetic_hit(rule_id, detail, status)

        return RuleHit(
            rule_id=existing.rule_id,
            rule_type=existing.rule_type,
            severity=existing.severity,
            action=self._status_to_action(status, existing.action),
            detail=detail,
            matched_text=existing.matched_text,
            correct_text=existing.correct_text,
            timestamp_sec=existing.timestamp_sec,
            source="llm_verifier",
            bbox=existing.bbox,
        )

    def _human_review_result(self, rule_id: str, detail: str, llm_called: bool) -> LLMResult:
        return LLMResult(
            "need_human_review",
            [self._synthetic_hit(rule_id, detail, "need_human_review")],
            llm_called,
        )

    def _synthetic_hit(self, rule_id: str, detail: str, status: str) -> RuleHit:
        return RuleHit(
            rule_id=rule_id,
            rule_type="llm_verification",
            severity="medium",
            action=self._status_to_action(status),
            detail=detail,
            matched_text="",
            correct_text=None,
            timestamp_sec=None,
            source="llm_verifier",
            bbox=None,
        )

    def _status_to_action(self, status: str, default: str = "") -> str:
        if status == "fail":
            return "fail"
        if status == "warning":
            return "warn"
        if status == "need_human_review":
            return "review"
        return default or "pass"
