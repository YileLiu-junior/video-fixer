from __future__ import annotations

from app.config import OCR_ENGINE
from app.extractors.base import TextExtractor


def get_text_extractor(engine: str | None = None) -> TextExtractor:
    selected_engine = (engine or OCR_ENGINE).strip().lower()

    if selected_engine in {"paddle", "paddleocr"}:
        from app.extractors.ocr import OCRExtractor

        return OCRExtractor()

    if selected_engine in {"aistudio_vl", "paddleocr_vl", "paddleocr-vl-1.5"}:
        from app.extractors.aistudio_vl import AistudioVLOCRExtractor

        return AistudioVLOCRExtractor()

    raise ValueError(
        f"Unsupported OCR_ENGINE={selected_engine!r}. "
        "Supported values: paddle, paddleocr, aistudio_vl."
    )
