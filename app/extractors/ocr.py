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

        segments: list[TextSegment] = []
        for item in result[0] or []:
            parsed = self._parse_ocr_item(item)
            if parsed is None:
                continue

            points, text, confidence = parsed
            if not text.strip():
                continue

            bbox = (points[0], points[1], points[4], points[5])
            segments.append(
                TextSegment(
                    source=TextSource.OCR,
                    text=text.strip(),
                    timestamp_sec=timestamp,
                    confidence=float(confidence),
                    bbox=bbox,
                )
            )

        return segments

    @staticmethod
    def _parse_ocr_item(item: Any) -> tuple[list[float], str, float] | None:
        if not isinstance(item, (list, tuple)) or len(item) < 2:
            return None

        raw_points, text_score = item[0], item[1]
        points = OCRExtractor._flatten_points(raw_points)
        if len(points) < 8:
            return None

        if not isinstance(text_score, (list, tuple)) or len(text_score) < 2:
            return None

        return points, str(text_score[0]), float(text_score[1])

    @staticmethod
    def _flatten_points(raw_points: Any) -> list[float]:
        if not isinstance(raw_points, (list, tuple)):
            return []

        if raw_points and isinstance(raw_points[0], (list, tuple)):
            return [float(value) for point in raw_points for value in point[:2]]

        return [float(value) for value in raw_points]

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
