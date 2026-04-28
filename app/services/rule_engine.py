import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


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
    def __init__(self, rules_dir: str = "knowledge/rules"):
        self.rules_dir = Path(rules_dir)
        self.rule_index: dict[str, dict[str, Any]] = {}
        self.rules_by_type: dict[str, list[dict[str, Any]]] = {}
        self._loaded = False

    def load_rules(self) -> None:
        self.rule_index = self._load_rule_index()
        self.rules_by_type = {}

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
                metadata = self.rule_index.get(rule_id, {})
                merged_rule = {**metadata, **rule}
                rule_type = merged_rule.get("rule_type")
                if not rule_id or not rule_type:
                    continue

                self.rules_by_type.setdefault(rule_type, []).append(merged_rule)

        self._loaded = True

    def evaluate(self, segments: list) -> list[RuleHit]:
        self._ensure_loaded()

        hits: list[RuleHit] = []
        for segment in segments:
            text = getattr(segment, "text", "") or ""
            if not text:
                continue
            hits.extend(self._evaluate_text_with_context(text, segment))

        all_text = "\n".join(getattr(segment, "text", "") or "" for segment in segments)
        hits.extend(self._evaluate_required_patterns(all_text))
        return hits

    def evaluate_text(self, text: str) -> list[RuleHit]:
        self._ensure_loaded()
        hits = self._evaluate_text_with_context(text or "", None)
        hits.extend(self._evaluate_required_patterns(text or ""))
        return hits

    @staticmethod
    def has_action(hits: list[RuleHit], actions: set[str]) -> bool:
        return any(hit.action in actions for hit in hits)

    def _load_rule_index(self) -> dict[str, dict[str, Any]]:
        index_path = self.rules_dir / "rule_index.json"
        if not index_path.exists():
            return {}

        index_rules = json.loads(index_path.read_text(encoding="utf-8"))
        if not isinstance(index_rules, list):
            return {}
        return {
            rule["rule_id"]: rule
            for rule in index_rules
            if isinstance(rule, dict) and rule.get("rule_id")
        }

    def _ensure_loaded(self) -> None:
        if not self._loaded:
            self.load_rules()

    def _evaluate_text_with_context(self, text: str, segment: Any | None) -> list[RuleHit]:
        hits: list[RuleHit] = []
        for rules in self.rules_by_type.values():
            for rule in rules:
                if rule.get("rule_type") in ("must_mention", "model_mismatch"):
                    continue

                patterns = self._match_patterns(rule)
                for pattern in patterns:
                    matched_text = self._find_match(text, pattern, rule.get("match_mode", "exact"))
                    if matched_text is None:
                        continue
                    hits.append(self._make_hit(rule, matched_text, segment))
        return hits

    def _evaluate_required_patterns(self, text: str) -> list[RuleHit]:
        hits: list[RuleHit] = []
        for rule in self.rules_by_type.get("must_mention", []):
            required_patterns = rule.get("required_patterns") or []
            if not required_patterns:
                continue

            has_required = any(
                self._find_match(text, pattern, rule.get("match_mode", "exact")) is not None
                for pattern in required_patterns
            )
            if has_required:
                continue

            detail = rule.get("explanation") or "Missing required mention"
            hits.append(
                RuleHit(
                    rule_id=rule["rule_id"],
                    rule_type="missing",
                    severity=rule.get("severity", "medium"),
                    action=rule.get("action", "warn"),
                    detail=detail,
                    matched_text="",
                    correct_text=rule.get("correct_text") or None,
                    timestamp_sec=None,
                    source="rule_engine",
                    bbox=None,
                )
            )
        return hits

    def _match_patterns(self, rule: dict[str, Any]) -> list[str]:
        patterns: list[str] = []
        patterns.extend(rule.get("wrong_patterns") or [])
        patterns.extend(rule.get("forbidden_patterns") or [])
        return list(dict.fromkeys(patterns))

    def _find_match(self, text: str, pattern: str, match_mode: str) -> str | None:
        if not pattern:
            return None
        if match_mode == "regex":
            match = re.search(pattern, text)
            return match.group(0) if match else None
        return pattern if pattern in text else None

    def _make_hit(self, rule: dict[str, Any], matched_text: str, segment: Any | None) -> RuleHit:
        return RuleHit(
            rule_id=rule["rule_id"],
            rule_type=rule.get("rule_type", ""),
            severity=rule.get("severity", ""),
            action=rule.get("action", ""),
            detail=rule.get("explanation") or f"Matched rule {rule['rule_id']}",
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
