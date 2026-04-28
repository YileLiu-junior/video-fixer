import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class ProductRouteResult:
    product_id: str | None
    confidence: float
    matched_signals: list[str]
    ambiguous_candidates: list[str]


class ProductRouter:
    def __init__(self, products_path: str = "knowledge/rules/products.json"):
        self.products_path = Path(products_path)
        self.products = self._load_products(self.products_path)

    def route(self, all_text: str) -> ProductRouteResult:
        scored_products = [self._score_product(product, all_text) for product in self.products]
        scored_products.sort(key=lambda item: item["confidence"], reverse=True)

        if not scored_products:
            return ProductRouteResult(None, 0.0, [], [])

        best = scored_products[0]
        second = scored_products[1] if len(scored_products) > 1 else None

        ambiguous_candidates = self._ambiguous_candidates(best, second, scored_products)
        if ambiguous_candidates:
            matched_signals = self._collect_ambiguous_signals(scored_products, ambiguous_candidates)
            return ProductRouteResult(None, best["confidence"], matched_signals, ambiguous_candidates)

        if best["confidence"] < 0.2:
            return ProductRouteResult(None, best["confidence"], best["matched_signals"], [])

        if best["confidence"] > 0.6:
            return ProductRouteResult(best["product_id"], best["confidence"], best["matched_signals"], [])

        return ProductRouteResult(None, best["confidence"], best["matched_signals"], [])

    def _load_products(self, products_path: Path) -> list[dict[str, Any]]:
        with products_path.open("r", encoding="utf-8") as product_file:
            products_data = json.load(product_file)

        if isinstance(products_data, list):
            return products_data
        return products_data.get("products", [])

    def _score_product(self, product: dict[str, Any], all_text: str) -> dict[str, Any]:
        score = 0
        matched_signals: list[str] = []
        exclude_signals: list[str] = []

        full_name = product.get("full_name")
        if full_name and full_name in all_text:
            score += 50
            matched_signals.append(full_name)

        for alias in product.get("aliases", []):
            if alias and alias in all_text:
                score += 30
                matched_signals.append(alias)

        discriminators = product.get("discriminators", {})
        include_signals = discriminators.get("include", [])
        for signal in include_signals:
            if signal and signal in all_text:
                score += 15
                matched_signals.append(signal)

        for signal in discriminators.get("exclude", []):
            if signal and signal in all_text:
                score -= 20
                exclude_signals.append(signal)

        max_score = max(1, len(include_signals) * 15)
        confidence = max(0.0, min(1.0, score / max_score))

        return {
            "product_id": product.get("id"),
            "confidence": confidence,
            "matched_signals": self._dedupe(matched_signals),
            "exclude_signals": self._dedupe(exclude_signals),
        }

    def _ambiguous_candidates(
        self,
        best: dict[str, Any],
        second: dict[str, Any] | None,
        scored_products: list[dict[str, Any]],
    ) -> list[str]:
        candidates = [item for item in scored_products if item["confidence"] >= 0.2]
        signal_candidates = [item for item in scored_products if item["matched_signals"]]
        close_scores = second is not None and best["confidence"] - second["confidence"] < 0.15

        if not close_scores:
            return []

        return [item["product_id"] for item in candidates if item["product_id"]]

    def _collect_ambiguous_signals(
        self,
        scored_products: list[dict[str, Any]],
        ambiguous_candidates: list[str],
    ) -> list[str]:
        signals: list[str] = []
        for item in scored_products:
            if item["product_id"] in ambiguous_candidates:
                signals.extend(item["matched_signals"])
                signals.extend(item["exclude_signals"])
        return self._dedupe(signals)

    def _dedupe(self, values: list[str]) -> list[str]:
        return list(dict.fromkeys(values))
