import json
from pathlib import Path
from typing import Any

from app.services.rule_engine import RuleHit


class ConflictChecker:
    def __init__(self, conflicts_path: str = "knowledge/rules/model_conflicts.json"):
        self.conflicts_path = Path(conflicts_path)
        self.conflicts = self._load_conflicts()

    def check(self, product_id: str, all_text: str, segments: list) -> list[RuleHit]:
        if not product_id or not all_text:
            return []

        hits: list[RuleHit] = []
        for rule in self.conflicts:
            if not rule.get("enabled", True) or rule.get("product_a") != product_id:
                continue

            for pattern in rule.get("conflict_patterns") or []:
                matched_text = self._find_pattern(all_text, pattern)
                if matched_text is None:
                    continue

                segment = self._find_segment(segments, matched_text, pattern)
                hits.append(self._make_hit(rule, product_id, matched_text, segment))

        return hits

    def _load_conflicts(self) -> list[dict[str, Any]]:
        if not self.conflicts_path.exists():
            return []

        rules = json.loads(self.conflicts_path.read_text(encoding="utf-8"))
        if not isinstance(rules, list):
            return []
        return [rule for rule in rules if isinstance(rule, dict)]

    def _find_pattern(self, text: str, pattern: str) -> str | None:
        for candidate in self._pattern_candidates(pattern):
            if candidate and candidate in text:
                return candidate
        return None

    def _pattern_candidates(self, pattern: str) -> list[str]:
        candidates = [pattern]
        repaired = self._repair_mojibake(pattern)
        if repaired and repaired != pattern:
            candidates.append(repaired)
        return candidates

    def _repair_mojibake(self, text: str) -> str | None:
        try:
            return text.encode("latin1").decode("gbk")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return None

    def _find_segment(self, segments: list, matched_text: str, original_pattern: str) -> Any | None:
        for segment in segments or []:
            segment_text = getattr(segment, "text", "") or ""
            if matched_text in segment_text or original_pattern in segment_text:
                return segment
        return None

    def _make_hit(
        self,
        rule: dict[str, Any],
        product_id: str,
        matched_text: str,
        segment: Any | None,
    ) -> RuleHit:
        product_b = rule.get("product_b") or "其他产品"
        explanation = rule.get("explanation") or "当前产品文本中出现其他产品独有卖点"
        detail = f"{product_id} 文本中出现 {product_b} 冲突卖点：\"{matched_text}\"。{explanation}"

        return RuleHit(
            rule_id=rule["rule_id"],
            rule_type="model_mismatch",
            severity=rule.get("severity", "high"),
            action=rule.get("action", "fail"),
            detail=detail,
            matched_text=matched_text,
            correct_text=rule.get("correct_text") or None,
            timestamp_sec=getattr(segment, "timestamp_sec", None),
            source=self._segment_source(segment),
            bbox=getattr(segment, "bbox", None),
        )

    def _segment_source(self, segment: Any | None) -> str:
        if segment is None:
            return "text"
        source = getattr(segment, "source", "")
        return getattr(source, "value", source) or ""
