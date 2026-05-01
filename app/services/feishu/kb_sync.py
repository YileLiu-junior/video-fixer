from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config import BASE_DIR


def sync_knowledge_from_doc(doc_payload: dict, base_dir: Path = BASE_DIR) -> dict:
    """Parse mock Feishu document data and merge it into local knowledge files."""
    content = doc_payload.get("content", doc_payload)
    if isinstance(content, str):
        content = json.loads(content)

    knowledge_dir = base_dir / "knowledge"
    wiki_products_dir = knowledge_dir / "wiki" / "products"
    rules_dir = knowledge_dir / "rules"
    cases_dir = knowledge_dir / "cases"

    wiki_products_dir.mkdir(parents=True, exist_ok=True)
    rules_dir.mkdir(parents=True, exist_ok=True)
    cases_dir.mkdir(parents=True, exist_ok=True)

    products = _parse_products(content)
    forbidden_rules = _parse_forbidden_terms(content)
    must_mention_rules = _parse_must_mentions(content)
    delete_rules = _parse_delete_items(content)
    term_error_rules = _parse_term_errors(content)
    cases = _parse_error_cases(content)

    for product in products:
        _write_product_wiki(wiki_products_dir, product)

    _merge_list_json(rules_dir / "feishu_products.json", products, "id")
    _merge_list_json(
        rules_dir / "feishu_forbidden_claims.json", forbidden_rules, "rule_id"
    )
    _merge_list_json(rules_dir / "feishu_must_mentions.json", must_mention_rules, "rule_id")
    _merge_list_json(rules_dir / "feishu_delete_items.json", delete_rules, "rule_id")
    _merge_list_json(rules_dir / "feishu_term_errors.json", term_error_rules, "rule_id")
    _merge_list_json(cases_dir / "feishu_error_video_cases.json", cases, "case_id")

    return {
        "products": len(products),
        "rules": (
            len(forbidden_rules)
            + len(must_mention_rules)
            + len(delete_rules)
            + len(term_error_rules)
        ),
        "cases": len(cases),
        "files": {
            "wiki_products": str(wiki_products_dir),
            "rules": str(rules_dir),
            "cases": str(cases_dir),
        },
    }


def _parse_products(content: dict[str, Any]) -> list[dict]:
    products = []
    for item in content.get("products", []):
        product_id = item.get("id") or item.get("product_id") or item.get("name")
        if not product_id:
            continue
        products.append(
            {
                "id": product_id,
                "full_name": item.get("name", product_id),
                "aliases": item.get("aliases", []),
                "key_selling_points": item.get("selling_points", []),
                "exclusive_selling_points": item.get("exclusive_selling_points", []),
                "source": "feishu_mock",
            }
        )
    return products


def _parse_forbidden_terms(content: dict[str, Any]) -> list[dict]:
    rules = []
    for index, item in enumerate(content.get("forbidden_terms", []), start=1):
        product_id = item.get("product_id")
        term = item.get("term", "")
        if not term:
            continue
        rules.append(
            _rule(
                rule_id=f"feishu_forbidden_{product_id or 'common'}_{index}",
                product_id=product_id,
                rule_type="forbidden_claim",
                forbidden_patterns=[term],
                explanation=item.get("suggestion", "Forbidden term from Feishu."),
                severity="high",
                action="fail",
            )
        )
    return rules


def _parse_must_mentions(content: dict[str, Any]) -> list[dict]:
    rules = []
    for product in content.get("products", []):
        product_id = product.get("id") or product.get("product_id") or product.get("name")
        required = product.get("must_mentions", [])
        if not product_id or not required:
            continue
        rules.append(
            _rule(
                rule_id=f"feishu_must_mention_{product_id}",
                product_id=product_id,
                rule_type="must_mention",
                required_patterns=required,
                explanation="Must mention items from Feishu.",
                severity="medium",
                action="warn",
            )
        )
    return rules


def _parse_delete_items(content: dict[str, Any]) -> list[dict]:
    rules = []
    for product in content.get("products", []):
        product_id = product.get("id") or product.get("product_id") or product.get("name")
        delete_items = product.get("delete_items", [])
        if not product_id or not delete_items:
            continue
        rules.append(
            _rule(
                rule_id=f"feishu_delete_item_{product_id}",
                product_id=product_id,
                rule_type="delete_item",
                forbidden_patterns=delete_items,
                explanation="Items marked for deletion in Feishu.",
                severity="high",
                action="fail",
            )
        )
    return rules


def _parse_term_errors(content: dict[str, Any]) -> list[dict]:
    rules = []
    for index, item in enumerate(content.get("term_errors", []), start=1):
        product_id = item.get("product_id")
        wrong = item.get("wrong", "")
        correct = item.get("correct", "")
        if not wrong:
            continue
        rules.append(
            _rule(
                rule_id=f"feishu_term_error_{product_id or 'common'}_{index}",
                product_id=product_id,
                rule_type="term_error",
                correct_text=correct,
                wrong_patterns=[wrong],
                explanation="Easy-confusion term from Feishu.",
                severity="high",
                action="fail",
            )
        )
    return rules


def _parse_error_cases(content: dict[str, Any]) -> list[dict]:
    cases = []
    for index, item in enumerate(content.get("error_video_cases", []), start=1):
        case_id = item.get("case_id") or f"FEISHU_CASE_{index:03d}"
        cases.append(
            {
                "case_id": case_id,
                "product_id": item.get("product_id", "unknown"),
                "description": item.get("description", ""),
                "video_url": item.get("video_url", ""),
                "expected_status": item.get("expected_status", "failed"),
                "source": "feishu_mock",
            }
        )
    return cases


def _rule(
    rule_id: str,
    product_id: str | None,
    rule_type: str,
    correct_text: str = "",
    wrong_patterns: list[str] | None = None,
    forbidden_patterns: list[str] | None = None,
    required_patterns: list[str] | None = None,
    allowed_patterns: list[str] | None = None,
    explanation: str = "",
    severity: str = "medium",
    action: str = "warn",
) -> dict:
    return {
        "rule_id": rule_id,
        "product_id": product_id,
        "rule_type": rule_type,
        "correct_text": correct_text,
        "wrong_patterns": wrong_patterns or [],
        "forbidden_patterns": forbidden_patterns or [],
        "required_patterns": required_patterns or [],
        "allowed_patterns": allowed_patterns or [],
        "match_mode": "exact",
        "severity": severity,
        "action": action,
        "explanation": explanation,
        "enabled": True,
        "source": "feishu_mock",
    }


def _write_product_wiki(directory: Path, product: dict) -> None:
    path = directory / f"feishu_{_safe_filename(product['id'])}.md"
    selling_points = "\n".join(
        f"- {point}" for point in product.get("key_selling_points", [])
    )
    text = (
        f"# {product['full_name']}\n\n"
        f"- Product ID: {product['id']}\n"
        f"- Source: Feishu mock\n\n"
        "## Selling Points\n\n"
        f"{selling_points or '- None'}\n"
    )
    path.write_text(text, encoding="utf-8")


def _merge_list_json(path: Path, incoming: list[dict], key: str) -> None:
    existing = _read_json_list(path)
    merged = {str(item.get(key)): item for item in existing if item.get(key)}
    for item in incoming:
        item_key = item.get(key)
        if item_key:
            merged[str(item_key)] = item
    path.write_text(
        json.dumps(list(merged.values()), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _read_json_list(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def _safe_filename(value: str) -> str:
    return value.replace("/", "_").replace("\\", "_").replace(" ", "_")
