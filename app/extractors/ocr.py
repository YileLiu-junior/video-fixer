import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import torch
from transformers import AutoModel, AutoTokenizer

from app.config import OCR_MODEL_PATH
from app.extractors.base import TextExtractor, TextSegment, TextSource
from app.services.video import extract_frames


class OCRExtractor(TextExtractor):
    """Extract on-screen text from video frames using DeepSeek-OCR."""

    def __init__(self, model_path: str = OCR_MODEL_PATH):
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._model_path = model_path
        self._model = None
        self._tokenizer = None

    def _load_model(self):
        if self._model is not None:
            return
        self._tokenizer = AutoTokenizer.from_pretrained(
            self._model_path, trust_remote_code=True
        )
        self._model = AutoModel.from_pretrained(
            self._model_path,
            _attn_implementation="flash_attention_2",
            trust_remote_code=True,
            use_safetensors=True,
        )
        self._model = self._model.eval().cuda().to(torch.bfloat16)

    def _ocr_frame(self, image_path: str, timestamp: float) -> TextSegment:
        self._load_model()
        prompt = "<image>\n<|grounding|>OCR this image."
        res = self._model.infer(
            self._tokenizer,
            prompt=prompt,
            image_file=image_path,
            output_path="",
            base_size=1024,
            image_size=640,
            crop_mode=True,
            save_results=False,
            test_compress=False,
        )
        text = res.strip() if isinstance(res, str) else str(res)
        return TextSegment(
            source=TextSource.OCR,
            text=text,
            timestamp_sec=timestamp,
            confidence=1.0,
        )

    async def extract(self, video_path: str) -> list[TextSegment]:
        """Extract text from video frames at 1fps, deduplicate consecutive duplicates."""
        frame_paths = await extract_frames(video_path, fps=1.0)

        loop = asyncio.get_running_loop()
        tasks = []
        for fp in frame_paths:
            stem = Path(fp).stem
            frame_index = int(stem.split("_")[1]) - 1
            timestamp = float(frame_index)
            tasks.append(
                loop.run_in_executor(self._executor, self._ocr_frame, fp, timestamp)
            )

        segments = await asyncio.gather(*tasks)

        merged: list[TextSegment] = []
        for seg in segments:
            if merged and merged[-1].text == seg.text:
                continue
            merged.append(seg)

        return merged
