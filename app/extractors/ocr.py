import asyncio
import os
import sys
import types
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import paddle

from app.extractors.base import TextExtractor, TextSegment, TextSource
from app.services.video import extract_frames


class OCRExtractor(TextExtractor):
    """Extract on-screen text from video frames using PaddleOCR."""

    _dll_directory_handles: list[Any] = []

    def __init__(self):
        self._add_paddle_dll_directories()
        self._disable_broken_modelscope_import()
        from paddleocr import PaddleOCR

        self._executor = ThreadPoolExecutor(max_workers=1)
        self.ocr = PaddleOCR(lang="ch", use_textline_orientation=True)

    @staticmethod
    def _disable_broken_modelscope_import() -> None:
        if "modelscope" in sys.modules:
            return

        modelscope_stub = types.ModuleType("modelscope")

        def snapshot_download(*args: Any, **kwargs: Any) -> None:
            raise RuntimeError("ModelScope is disabled; use another PaddleX model source.")

        modelscope_stub.snapshot_download = snapshot_download
        sys.modules["modelscope"] = modelscope_stub

    @staticmethod
    def _add_paddle_dll_directories() -> None:
        site_pkg = os.path.dirname(os.path.dirname(paddle.__file__))
        nvidia_dirs = [
            "nvidia/cuda_runtime/bin",
            "nvidia/cublas/bin",
            "nvidia/cudnn/bin",
            "nvidia/cusparse/bin",
            "nvidia/cusolver/bin",
            "nvidia/cufft/bin",
            "nvidia/curand/bin",
            "nvidia/nvjitlink/bin",
            "torch/lib",
        ]
        for directory in nvidia_dirs:
            path = os.path.join(site_pkg, directory)
            if os.path.exists(path):
                OCRExtractor._dll_directory_handles.append(os.add_dll_directory(path))
                os.environ["PATH"] = path + os.pathsep + os.environ.get("PATH", "")

    def _ocr_frame(self, image_path: str, timestamp: float) -> list[TextSegment]:
        result = self.ocr.ocr(image_path)
        if not result:
            return []

        page = result[0] if isinstance(result, (list, tuple)) else result
        if not isinstance(page, dict):
            return []

        rec_texts = page.get("rec_texts") or []
        rec_scores = page.get("rec_scores") or []
        rec_polys = page.get("rec_polys") or []

        segments: list[TextSegment] = []
        for i, text in enumerate(rec_texts):
            text = (text or "").strip()
            if not text:
                continue

            confidence = float(rec_scores[i]) if i < len(rec_scores) else 0.0
            bbox = self._poly_to_bbox(rec_polys[i]) if i < len(rec_polys) else None

            segments.append(
                TextSegment(
                    source=TextSource.OCR,
                    text=text,
                    timestamp_sec=timestamp,
                    confidence=confidence,
                    bbox=bbox,
                )
            )

        return segments

    @staticmethod
    def _poly_to_bbox(poly: Any) -> tuple[float, float, float, float] | None:
        """Convert 4-point polygon to (x1, y1, x2, y2) bounding box."""
        try:
            if hasattr(poly, "shape"):
                poly = poly.tolist()
            if len(poly) >= 4:
                xs = [p[0] for p in poly]
                ys = [p[1] for p in poly]
                return (min(xs), min(ys), max(xs), max(ys))
            if len(poly) == 4 and isinstance(poly[0], (int, float)):
                return (poly[0], poly[1], poly[2], poly[3])
        except (TypeError, IndexError, ValueError):
            pass
        return None

    @staticmethod
    def _timestamp_from_frame_path(frame_path: str) -> float:
        stem = Path(frame_path).stem
        frame_index = int(stem.split("_")[1]) - 1
        return float(frame_index)

    @staticmethod
    def _merge_segments(segments: list[TextSegment]) -> list[TextSegment]:
        merged: list[TextSegment] = []
        active_by_text: dict[str, TextSegment] = {}
        last_timestamp_by_text: dict[str, float] = {}

        for segment in segments:
            active = active_by_text.get(segment.text)
            last_timestamp = last_timestamp_by_text.get(segment.text)
            if (
                active
                and last_timestamp is not None
                and segment.timestamp_sec > last_timestamp
                and segment.timestamp_sec - last_timestamp <= 1.1
            ):
                active.duration_sec = segment.timestamp_sec - active.timestamp_sec
                active.confidence = max(active.confidence, segment.confidence)
                last_timestamp_by_text[segment.text] = segment.timestamp_sec
                continue

            merged.append(segment)
            active_by_text[segment.text] = segment
            last_timestamp_by_text[segment.text] = segment.timestamp_sec

        return merged

    async def extract(self, video_path: str) -> list[TextSegment]:
        """Extract text from video frames at 1fps and merge adjacent duplicates."""
        frame_paths = await extract_frames(video_path, fps=1.0)

        loop = asyncio.get_running_loop()
        tasks = [
            loop.run_in_executor(
                self._executor,
                self._ocr_frame,
                frame_path,
                self._timestamp_from_frame_path(frame_path),
            )
            for frame_path in frame_paths
        ]

        frame_segments = await asyncio.gather(*tasks)
        segments = [segment for group in frame_segments for segment in group]
        return self._merge_segments(segments)
